# -*- coding: utf-8 -*-
import pandas as pd
from colorama import Fore
from datetime import datetime
from utils.helpers import input_request, print_df
from utils.config import BORDER2

class RecommendationManager:
    def __init__(self, data_manager):
        self.data_manager = data_manager
    
    def get_user_borrow_history(self, reader_id):
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            return None, "读者不存在"
        
        history = reader.reader_history
        borrow_history = history[history["action"] == "借书"].copy()
        return borrow_history, ""
    
    def get_user_preferred_categories(self, reader_id):
        borrow_history, msg = self.get_user_borrow_history(reader_id)
        if borrow_history is None:
            return [], msg
        
        if borrow_history.empty:
            return [], "该读者暂无借阅记录"
        
        isbns = borrow_history["isbn"].unique()
        books = self.data_manager.get_books()
        user_books = books[books["isbn"].isin(isbns)]
        
        category_counts = {}
        for _, book in user_books.iterrows():
            cat_id = str(book["category_id"])
            if cat_id:
                category_counts[cat_id] = category_counts.get(cat_id, 0) + 1
        
        sorted_cats = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        return sorted_cats, ""
    
    def recommend_by_category(self, reader_id, top_n=10):
        preferred_cats, msg = self.get_user_preferred_categories(reader_id)
        if not preferred_cats:
            return pd.DataFrame(), msg
        
        all_books = self.data_manager.get_books()
        reader = self.data_manager.get_reader_by_id(reader_id)
        
        borrowed_isbns = set()
        if reader:
            borrow_history = reader.reader_history
            borrowed_isbns = set(borrow_history[borrow_history["action"] == "借书"]["isbn"])
        
        recommended_books = []
        for cat_id, count in preferred_cats:
            cat_books = all_books[all_books["category_id"] == cat_id].copy()
            cat_books = cat_books[~cat_books["isbn"].isin(borrowed_isbns)]
            cat_books = cat_books[cat_books["total_number"] > 0]
            
            for _, book in cat_books.iterrows():
                recommended_books.append({
                    "isbn": book["isbn"],
                    "title": book["title"],
                    "author": book["author"],
                    "category_id": cat_id,
                    "category_name": self.data_manager.get_category_name(cat_id),
                    "preference_score": count,
                    "available": book["total_number"]
                })
        
        if not recommended_books:
            return pd.DataFrame(), "该分类下暂无可推荐的图书"
        
        df = pd.DataFrame(recommended_books)
        df = df.sort_values("preference_score", ascending=False).head(top_n)
        return df, ""
    
    def recommend_popular_books(self, top_n=10):
        popular = self.data_manager.get_popular_books(top_n=top_n)
        if popular.empty:
            return pd.DataFrame(), "暂无借阅数据，无法推荐热门图书"
        
        books = self.data_manager.get_books()
        result = []
        for _, row in popular.iterrows():
            book = books[books["isbn"] == row["isbn"]]
            if not book.empty:
                book = book.iloc[0]
                result.append({
                    "isbn": row["isbn"],
                    "title": row["title"],
                    "author": book.get("author", ""),
                    "category_name": self.data_manager.get_category_name(book.get("category_id", "")),
                    "borrow_count": row["borrow_count"],
                    "available": book.get("total_number", 0)
                })
        
        return pd.DataFrame(result), ""
    
    def get_recommendations_for_reader(self, reader_id, by_category=True, by_popular=True, top_n=10):
        recommendations = {
            "by_category": None,
            "by_popular": None
        }
        
        if by_category:
            cat_rec, cat_msg = self.recommend_by_category(reader_id, top_n)
            recommendations["by_category"] = (cat_rec, cat_msg)
        
        if by_popular:
            pop_rec, pop_msg = self.recommend_popular_books(top_n)
            recommendations["by_popular"] = (pop_rec, pop_msg)
        
        return recommendations
    
    def display_recommendations(self, reader_id):
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            print(Fore.RED + "【读者不存在】")
            return
        
        print(BORDER2)
        print(Fore.GREEN + f"【为读者 {reader.name}({reader.reader_id}) 推荐图书】")
        print(BORDER2)
        
        recs = self.get_recommendations_for_reader(reader_id, top_n=10)
        
        cat_rec, cat_msg = recs["by_category"]
        pop_rec, pop_msg = recs["by_popular"]
        
        if not cat_rec.empty:
            print(Fore.GREEN + "\n【根据您的借阅偏好推荐（同类图书）：】")
            display = cat_rec[["isbn", "title", "author", "category_name", "available"]].copy()
            display.columns = ["ISBN", "书名", "作者", "分类", "可借册数"]
            display.index = range(1, len(display) + 1)
            display.index.name = "序号"
            print(display)
        else:
            print(Fore.YELLOW + f"\n【同类图书推荐：{cat_msg}】")
        
        if not pop_rec.empty:
            print(Fore.GREEN + "\n【热门图书推荐：】")
            display = pop_rec[["isbn", "title", "author", "category_name", "borrow_count", "available"]].copy()
            display.columns = ["ISBN", "书名", "作者", "分类", "借阅次数", "可借册数"]
            display.index = range(1, len(display) + 1)
            display.index.name = "序号"
            print(display)
        else:
            print(Fore.YELLOW + f"\n【热门图书推荐：{pop_msg}】")
    
    def recommendation_menu(self):
        while True:
            print(BORDER2)
            print(Fore.GREEN + "【图书推荐系统】")
            print(BORDER2)
            print("[1] 为指定读者推荐图书")
            print("[2] 查看热门图书排行榜")
            print("[3] 查看读者借阅偏好分析")
            print("[0] 返回上一级")
            print(BORDER2)
            
            choice = input_request("请选择：")
            
            if choice == "0":
                break
            elif choice == "1":
                reader_id = input_request("请输入读者借书号，退出请按【0】：")
                if reader_id != "0":
                    self.display_recommendations(reader_id)
            elif choice == "2":
                self.show_popular_books()
            elif choice == "3":
                self.show_reader_preference()
            else:
                print(Fore.RED + "【无效选择】")
    
    def show_popular_books(self):
        print(BORDER2)
        print(Fore.GREEN + "【热门图书排行榜】")
        print(BORDER2)
        
        popular, msg = self.recommend_popular_books(top_n=20)
        if popular.empty:
            print(Fore.YELLOW + f"【{msg}】")
            return
        
        display = popular[["isbn", "title", "author", "category_name", "borrow_count", "available"]].copy()
        display.columns = ["ISBN", "书名", "作者", "分类", "借阅次数", "可借册数"]
        display.index = range(1, len(display) + 1)
        display.index.name = "序号"
        print(display)
    
    def show_reader_preference(self):
        print(BORDER2)
        print(Fore.GREEN + "【读者借阅偏好分析】")
        print(BORDER2)
        
        reader_id = input_request("请输入读者借书号，退出请按【0】：")
        if reader_id == "0":
            return
        
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            print(Fore.RED + "【读者不存在】")
            return
        
        preferred_cats, msg = self.get_user_preferred_categories(reader_id)
        if not preferred_cats:
            print(Fore.YELLOW + f"【{msg}】")
            return
        
        print(Fore.GREEN + f"\n【读者 {reader.name} 的借阅偏好（按借阅次数排序）：】")
        
        data = []
        for cat_id, count in preferred_cats:
            cat_name = self.data_manager.get_category_name(cat_id)
            cat_books = self.data_manager.get_books_by_category(cat_id)
            available = len(cat_books[cat_books["total_number"] > 0])
            data.append({
                "分类ID": cat_id,
                "分类名称": cat_name,
                "借阅次数": count,
                "该分类可借图书数": available
            })
        
        df = pd.DataFrame(data)
        df.index = range(1, len(df) + 1)
        df.index.name = "序号"
        print(df)
