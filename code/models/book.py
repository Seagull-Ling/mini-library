# -*- coding: utf-8 -*-
from collections import deque
import numpy as np
import pandas as pd
from colorama import Fore

class Book:
    def __init__(self, book_info, data_manager):
        self.isbn = str(book_info["isbn"])
        self.title = book_info["title"]
        self.author = book_info["author"]
        self.publisher = book_info["publisher"]
        self.publish_date = book_info["publish_date"]
        self.page_number = book_info["page_number"]
        self.price = book_info["price"]
        self.subject = book_info["subject"]
        self.total_number = int(book_info["total_number"])
        self.call_no = book_info["call_no"]
        self.summary = book_info["summary"]
        self.location = book_info["location"]
        self.category_id = str(book_info.get("category_id", ""))
        
        self.data_manager = data_manager
        
        self.book_history = None
        self.checked_book_number = None
        self.avaliable_number = None
        
        self.update_data()
    
    def update_data(self):
        history_df = self.data_manager.get_history()
        self.book_history = history_df[history_df["isbn"] == self.isbn].copy()
        self.checked_book_number = self.book_history[self.book_history["action"] == "借书"].shape[0]
        self.avaliable_number = self.cal_avaliable_number()
    
    def cal_avaliable_number(self):
        record = self.book_history.copy()
        if record.empty:
            return self.total_number
        
        record = record.sort_values("date_time")
        action_dic = {"借书": -1, "还书": 1, "丢书": 1}
        result = self.total_number
        actions = record["action"]
        for action in actions:
            if action in action_dic:
                result += action_dic[action]
        return max(0, result)
    
    def loose_book(self):
        self.total_number -= 1
        self.data_manager.update_book_total_number(self.isbn, self.total_number)
        self.update_data()
    
    def print_info(self, limit=None):
        category_name = self.data_manager.get_category_name(self.category_id)
        
        print("ISBN：{}\n".format(self.isbn) +
              "标题：{}\n".format(self.title) +
              "作者：{}\n".format(self.author) +
              "出版社：{}\n".format(self.publisher) +
              "出版日期：{}\n".format(self.publish_date) +
              "价格：{}\n".format(self.price) +
              "分类：{} ({})\n".format(category_name, self.category_id) +
              "位置：【{}】\n".format(self.location) +
              "馆藏本数：{}\n".format(self.total_number) +
              "剩余本数：{}".format(self.avaliable_number))
        
        record = self.book_history.copy()
        if not record.empty:
            record.index = np.arange(1, len(record) + 1)
            record = record.loc[:limit, ["date_time", "unit", "reader_name", "reader_id", "action"]]
            record.columns = ["时间", "单位", "读者ID", "读者", "动作"]
            if not len(record):
                print(Fore.YELLOW + "【本书暂无借阅记录。】")
            elif not limit:
                print(record)
            else:
                print(record.head(limit))
                if limit < len(self.book_history):
                    print("借阅记录太长已被省略，请至“管理各类信息”中查询完整借阅记录。")
        else:
            print(Fore.YELLOW + "【本书暂无借阅记录。】")
    
    def can_borrow(self):
        return self.avaliable_number > 0
    
    def get_category_info(self):
        return self.data_manager.get_category_by_id(self.category_id)
