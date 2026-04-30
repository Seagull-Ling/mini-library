# -*- coding: utf-8 -*-
import pandas as pd
from colorama import Fore
from datetime import datetime
from utils.helpers import input_request, print_df
from utils.config import BORDER2, POINTS_CONFIG

class PointsManager:
    def __init__(self, data_manager):
        self.data_manager = data_manager
    
    def get_reader_points(self, reader_id):
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            return None, "读者不存在"
        return reader.points, ""
    
    def add_borrow_points(self, reader_id):
        points_change = POINTS_CONFIG["borrow"]
        description = "借书加分"
        new_points = self.data_manager.update_reader_points(
            reader_id, points_change, "借书", description
        )
        return new_points, points_change
    
    def add_return_on_time_points(self, reader_id):
        points_change = POINTS_CONFIG["return_on_time"]
        description = "按时还书加分"
        new_points = self.data_manager.update_reader_points(
            reader_id, points_change, "还书", description
        )
        return new_points, points_change
    
    def deduct_overdue_points(self, reader_id, overdue_days):
        per_day = POINTS_CONFIG["overdue_per_day"]
        max_deduct = POINTS_CONFIG["max_overdue_deduction"]
        
        total_deduct = per_day * overdue_days
        total_deduct = max(total_deduct, -max_deduct)
        
        description = f"逾期{overdue_days}天扣分"
        new_points = self.data_manager.update_reader_points(
            reader_id, total_deduct, "逾期", description
        )
        return new_points, total_deduct
    
    def deduct_lost_book_points(self, reader_id):
        points_change = POINTS_CONFIG["lost_book"]
        description = "丢失书籍扣分"
        new_points = self.data_manager.update_reader_points(
            reader_id, points_change, "丢书", description
        )
        return new_points, points_change
    
    def get_points_history(self, reader_id, limit=50):
        history = self.data_manager.get_points_history_by_reader(reader_id)
        if history.empty:
            return pd.DataFrame(), "该读者暂无积分记录"
        
        history = history.head(limit)
        return history, ""
    
    def display_reader_points(self, reader_id):
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            print(Fore.RED + "【读者不存在】")
            return
        
        print(BORDER2)
        print(Fore.GREEN + f"【读者 {reader.name}({reader.reader_id}) 积分信息】")
        print(BORDER2)
        
        print(f"当前积分：{reader.points}")
        
        history, msg = self.get_points_history(reader_id, limit=20)
        print(Fore.GREEN + "\n【最近积分变动记录】")
        
        if history.empty:
            print(Fore.YELLOW + f"【{msg}】")
            return
        
        display = history[["date_time", "action", "points_change", "description"]].copy()
        display.columns = ["时间", "操作", "积分变动", "说明"]
        display.index = range(1, len(display) + 1)
        display.index.name = "序号"
        print(display)
    
    def points_ranking(self, top_n=20):
        readers = self.data_manager.get_readers()
        if readers.empty:
            print(Fore.YELLOW + "【暂无读者数据】")
            return
        
        ranking = readers[["reader_id", "name", "unit", "points"]].copy()
        ranking = ranking.sort_values("points", ascending=False).head(top_n)
        
        print(BORDER2)
        print(Fore.GREEN + f"【积分排行榜（前{top_n}名）】")
        print(BORDER2)
        
        display = ranking.copy()
        display.columns = ["借书号", "姓名", "单位", "积分"]
        display.index = range(1, len(display) + 1)
        display.index.name = "排名"
        print(display)
    
    def manual_adjust_points(self):
        print(BORDER2)
        print(Fore.YELLOW + "【手动调整积分】")
        print(BORDER2)
        
        reader_id = input_request("请输入读者借书号，退出请按【0】：")
        if reader_id == "0":
            return
        
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            print(Fore.RED + "【读者不存在】")
            return
        
        print(f"\n当前读者：{reader.name}({reader.reader_id})")
        print(f"当前积分：{reader.points}")
        print(BORDER2)
        
        points_change_str = input("请输入积分变动值（正数加分，负数扣分）：")
        try:
            points_change = int(points_change_str)
        except ValueError:
            print(Fore.RED + "【请输入有效的数字】")
            return
        
        description = input("请输入调整说明：")
        if not description:
            description = "手动调整"
        
        new_points = self.data_manager.update_reader_points(
            reader_id, points_change, "手动调整", description
        )
        
        print(Fore.GREEN + f"【积分调整成功！变动：{points_change:+d}，当前积分：{new_points}】")
    
    def points_menu(self):
        while True:
            print(BORDER2)
            print(Fore.GREEN + "【读者积分系统】")
            print(BORDER2)
            print("[1] 查询读者积分")
            print("[2] 查看积分排行榜")
            print("[3] 手动调整积分（管理员）")
            print("[0] 返回上一级")
            print(BORDER2)
            
            choice = input_request("请选择：")
            
            if choice == "0":
                break
            elif choice == "1":
                reader_id = input_request("请输入读者借书号，退出请按【0】：")
                if reader_id != "0":
                    self.display_reader_points(reader_id)
            elif choice == "2":
                top_n_str = input("请输入显示排名数（默认20）：")
                try:
                    top_n = int(top_n_str) if top_n_str else 20
                except ValueError:
                    top_n = 20
                self.points_ranking(top_n=top_n)
            elif choice == "3":
                self.manual_adjust_points()
            else:
                print(Fore.RED + "【无效选择】")
