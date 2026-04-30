# -*- coding: utf-8 -*-
from collections import deque
from datetime import datetime
import numpy as np
import pandas as pd
from colorama import Fore

class Reader:
    def __init__(self, reader_info, data_manager):
        self.reader_id = str(reader_info["reader_id"])
        self.name = reader_info["name"]
        self.gender = reader_info["gender"]
        self.unit = reader_info["unit"]
        self.access = reader_info["access"]
        self.quota = int(reader_info["quota"])
        self.points = int(reader_info.get("points", 100))
        
        self.data_manager = data_manager
        
        self.reader_history = None
        self.checked_book_number = None
        self._unreturned_record = None
        self.unreturned_book_number = None
        self.due_record = None
        self.due_count = None
        
        self.update_data()
    
    def update_data(self):
        history_df = self.data_manager.get_history()
        self.reader_history = history_df[history_df["reader_id"] == self.reader_id].copy()
        self.checked_book_number = self.reader_history[self.reader_history["action"] == "借书"].shape[0]
        self._unreturned_record = self._get_unreturned_record()
        self.unreturned_book_number = self._unreturned_record.shape[0]
        self.due_record = self.cal_due_record()
        self.due_count = self.due_record.shape[0]
        
        readers_df = self.data_manager.get_readers()
        if not readers_df[readers_df["reader_id"] == self.reader_id].empty:
            reader_row = readers_df[readers_df["reader_id"] == self.reader_id].iloc[0]
            self.points = int(reader_row.get("points", 100))
    
    def _get_unreturned_record(self):
        record = self.reader_history.copy()
        if record.empty:
            return pd.DataFrame()
        
        record = record.sort_values("date_time")
        index_list = []
        groups = record.groupby("isbn")
        for _, group in groups:
            queue = deque([])
            for i in group.index:
                if group.loc[i, "action"] == "借书":
                    queue.append(i)
                elif group.loc[i, "action"] == "还书":
                    if queue:
                        queue.popleft()
            index_list += queue
        return record.loc[index_list] if index_list else pd.DataFrame()
    
    def cal_due_record(self):
        if self.unreturned_book_number > 0:
            record = self._unreturned_record.copy()
            record["return_day_obj"] = record["return_day"].apply(lambda day: pd.Timedelta(days=day))
            record["return_date"] = record["date_time"] + record["return_day_obj"]
            return record[record["return_date"] < datetime.now()]
        return pd.DataFrame()
    
    def print_info(self, limit=None):
        print("借书号：{}\n".format(self.reader_id) +
              "姓名：{}\n".format(self.name) +
              "性别：{}\n".format(self.gender) +
              "单位：{}\n".format(self.unit) +
              "借书权限：{}\n".format(self.access) +
              "借书额度：{}\n".format(self.quota) +
              "当前积分：{}\n".format(self.points) +
              "未还本数：{}\n".format(self.unreturned_book_number) +
              "过期本数：{}".format(self.due_count))
        
        record = self.reader_history.copy()
        if not record.empty:
            record.index = np.arange(1, len(record) + 1)
            record = record.loc[:limit, ["date_time", "action", "isbn", "title"]]
            record.columns = ["时间", "动作", "ISBN", "标题"]
            if not len(record):
                print(Fore.YELLOW + "【该读者暂无借阅记录。】")
            elif not limit:
                print(record)
            else:
                print(record.head(limit))
                if limit < len(self.reader_history):
                    print("借阅记录太长已被省略，请至“管理各类信息”中查询完整借阅记录。")
        else:
            print(Fore.YELLOW + "【该读者暂无借阅记录。】")
    
    def get_points_history(self):
        return self.data_manager.get_points_history_by_reader(self.reader_id)
    
    def add_points(self, points_change, action, description):
        self.points = self.data_manager.update_reader_points(self.reader_id, points_change, action, description)
        return self.points
    
    def can_borrow(self):
        if self.access != "开通":
            return False, "读者没有开通借书权限！"
        if self.unreturned_book_number >= self.quota:
            return False, "读者借阅书目数量超过借书额度！"
        if self.due_count > 0:
            return False, "读者有过期书籍，请还书后再借！"
        return True, ""
    
    def get_overdue_books(self):
        return self.due_record.copy()
