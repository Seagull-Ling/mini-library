# -*- coding: utf-8 -*-
import os
import pandas as pd
from datetime import datetime
from colorama import Fore
from utils.config import (
    EXCEL_FILES,
    READERS_SCHEMA, READERS_DISPLAY,
    BOOKS_SCHEMA, BOOKS_DISPLAY,
    HISTORY_SCHEMA, HISTORY_DISPLAY,
    CATEGORIES_SCHEMA, CATEGORIES_DISPLAY,
    POINTS_SCHEMA, POINTS_DISPLAY,
    META_SCHEMA,
    DEFAULT_CATEGORIES,
    BORROW_CONFIG,
    POINTS_CONFIG
)
from models.reader import Reader
from models.book import Book
from models.category import Category

class DataManager:
    def __init__(self, base_path):
        self.base_path = base_path
        self.meta_data = None
        self.readers_df = None
        self.books_df = None
        self.history_df = None
        self.categories_df = None
        self.points_df = None
        
        self.readers_cache = {}
        self.books_cache = {}
        
        self.load_all_data()
    
    def get_file_path(self, file_key):
        return os.path.join(self.base_path, EXCEL_FILES[file_key])
    
    def load_all_data(self):
        self.load_meta()
        self.load_categories()
        self.load_readers()
        self.load_books()
        self.load_history()
        self.load_points()
    
    def load_meta(self):
        file_path = self.get_file_path("meta")
        if os.path.exists(file_path):
            self.meta_data = pd.read_excel(file_path, sheet_name=0, 
                                           dtype={"institution": str, "password": str, "administrator": str})
            if "status" not in self.meta_data.columns:
                self.meta_data["status"] = 0
            if not self.meta_data.empty:
                for col in ["institution", "password", "administrator"]:
                    if col in self.meta_data.columns:
                        self.meta_data[col] = self.meta_data[col].astype(str).replace("nan", "")
        else:
            self.meta_data = pd.DataFrame(columns=META_SCHEMA)
            default_meta = {
                "institution": "我的图书馆",
                "password": "123456",
                "administrator": "admin123",
                "student_days": BORROW_CONFIG["student_days"],
                "teacher_days": BORROW_CONFIG["teacher_days"],
                "status": 0
            }
            self.meta_data = pd.DataFrame([default_meta], columns=META_SCHEMA)
            self.save_meta()
    
    def load_readers(self):
        file_path = self.get_file_path("library")
        if os.path.exists(file_path):
            try:
                readers = pd.read_excel(file_path, sheet_name="读者", 
                                        dtype={"借书号": str, "借书额度": int})
                if len(readers.columns) >= 6:
                    columns = READERS_SCHEMA[:6].copy()
                    if "积分" in readers.columns or len(readers.columns) > 6:
                        columns.append("points")
                    readers.columns = columns
                else:
                    readers.columns = READERS_SCHEMA[:len(readers.columns)]
                
                if "points" not in readers.columns:
                    readers["points"] = 100
                
                self.readers_df = readers
            except:
                self.readers_df = pd.DataFrame(columns=READERS_SCHEMA)
        else:
            self.readers_df = pd.DataFrame(columns=READERS_SCHEMA)
    
    def load_books(self):
        file_path = self.get_file_path("library")
        if os.path.exists(file_path):
            try:
                books = pd.read_excel(file_path, sheet_name="书籍", 
                                      dtype={"ISBN": str, "馆藏本数": int, "书籍位置": str})
                if len(books.columns) >= 12:
                    columns = BOOKS_SCHEMA[:12].copy()
                    if "分类ID" in books.columns or len(books.columns) > 12:
                        columns.append("category_id")
                    books.columns = columns
                else:
                    books.columns = BOOKS_SCHEMA[:len(books.columns)]
                
                if "category_id" not in books.columns:
                    books["category_id"] = ""
                
                self.books_df = books
            except:
                self.books_df = pd.DataFrame(columns=BOOKS_SCHEMA)
        else:
            self.books_df = pd.DataFrame(columns=BOOKS_SCHEMA)
    
    def load_history(self):
        file_path = self.get_file_path("history")
        if os.path.exists(file_path):
            try:
                history = pd.read_excel(file_path, sheet_name=0, 
                                        dtype={"ISBN": str, "借书号": str, "还书期限": int})
                if len(history.columns) >= 9:
                    columns = HISTORY_SCHEMA[:9].copy()
                    if "积分变动" in history.columns or len(history.columns) > 9:
                        columns.append("points_change")
                    history.columns = columns
                else:
                    history.columns = HISTORY_SCHEMA[:len(history.columns)]
                
                if "points_change" not in history.columns:
                    history["points_change"] = 0
                
                history["date_time"] = history["date_time"].apply(
                    lambda dt: pd.Timestamp(dt) if not pd.isna(dt) else dt
                )
                self.history_df = history
            except:
                self.history_df = pd.DataFrame(columns=HISTORY_SCHEMA)
        else:
            self.history_df = pd.DataFrame(columns=HISTORY_SCHEMA)
    
    def load_categories(self):
        file_path = self.get_file_path("categories")
        if os.path.exists(file_path):
            try:
                self.categories_df = pd.read_excel(file_path, sheet_name=0, dtype={"分类ID": str, "父分类ID": str})
                self.categories_df.columns = CATEGORIES_SCHEMA
            except:
                self.categories_df = pd.DataFrame(DEFAULT_CATEGORIES, columns=CATEGORIES_SCHEMA)
                self.save_categories()
        else:
            self.categories_df = pd.DataFrame(DEFAULT_CATEGORIES, columns=CATEGORIES_SCHEMA)
            self.save_categories()
    
    def load_points(self):
        file_path = self.get_file_path("points")
        if os.path.exists(file_path):
            try:
                self.points_df = pd.read_excel(file_path, sheet_name=0, dtype={"记录ID": str, "借书号": str})
                self.points_df.columns = POINTS_SCHEMA
                self.points_df["date_time"] = self.points_df["date_time"].apply(
                    lambda dt: pd.Timestamp(dt) if not pd.isna(dt) else dt
                )
            except:
                self.points_df = pd.DataFrame(columns=POINTS_SCHEMA)
        else:
            self.points_df = pd.DataFrame(columns=POINTS_SCHEMA)
    
    def save_meta(self):
        file_path = self.get_file_path("meta")
        self.meta_data.to_excel(file_path, sheet_name="配置", index=False)
    
    def save_readers(self):
        file_path = self.get_file_path("library")
        readers_copy = self.readers_df.copy(deep=True)
        readers_copy.columns = READERS_DISPLAY
        
        books_copy = self.books_df.copy(deep=True)
        books_copy.columns = BOOKS_DISPLAY
        
        with pd.ExcelWriter(file_path) as writer:
            readers_copy.to_excel(writer, sheet_name="读者", index=False)
            books_copy.to_excel(writer, sheet_name="书籍", index=False)
    
    def save_books(self):
        self.save_readers()
    
    def save_history(self):
        file_path = self.get_file_path("history")
        history_copy = self.history_df.copy(deep=True)
        history_copy.columns = HISTORY_DISPLAY
        history_copy.to_excel(file_path, sheet_name="借阅记录", index=False)
    
    def save_categories(self):
        file_path = self.get_file_path("categories")
        categories_copy = self.categories_df.copy(deep=True)
        categories_copy.columns = CATEGORIES_DISPLAY
        categories_copy.to_excel(file_path, sheet_name="分类", index=False)
    
    def save_points(self):
        file_path = self.get_file_path("points")
        points_copy = self.points_df.copy(deep=True)
        points_copy.columns = POINTS_DISPLAY
        points_copy.to_excel(file_path, sheet_name="积分记录", index=False)
    
    def get_meta(self):
        if self.meta_data.empty:
            return None
        row = self.meta_data.iloc[0].copy()
        for col in ["institution", "password", "administrator"]:
            if col in row.index:
                val = row[col]
                if pd.isna(val):
                    row[col] = ""
                else:
                    row[col] = str(val)
        return row
    
    def update_meta(self, key, value):
        if not self.meta_data.empty:
            if key in ["institution", "password", "administrator"]:
                value = str(value)
            self.meta_data.loc[0, key] = value
            self.save_meta()
    
    def get_readers(self):
        return self.readers_df.copy()
    
    def get_books(self):
        return self.books_df.copy()
    
    def get_history(self):
        return self.history_df.copy()
    
    def get_categories(self):
        return self.categories_df.copy()
    
    def get_points_history(self):
        return self.points_df.copy()
    
    def get_reader_by_id(self, reader_id, force=False):
        reader_id = str(reader_id)
        if reader_id not in self.readers_df["reader_id"].values:
            return None
        if reader_id not in self.readers_cache or force:
            reader_row = self.readers_df[self.readers_df["reader_id"] == reader_id].iloc[0]
            self.readers_cache[reader_id] = Reader(reader_row, self)
        return self.readers_cache[reader_id]
    
    def get_book_by_isbn(self, isbn, force=False):
        isbn = str(isbn)
        if isbn not in self.books_df["isbn"].values:
            return None
        if isbn not in self.books_cache or force:
            book_row = self.books_df[self.books_df["isbn"] == isbn].iloc[0]
            self.books_cache[isbn] = Book(book_row, self)
        return self.books_cache[isbn]
    
    def get_category_by_id(self, category_id):
        if not category_id:
            return None
        category_id = str(category_id)
        if category_id not in self.categories_df["category_id"].values:
            return None
        category_row = self.categories_df[self.categories_df["category_id"] == category_id].iloc[0]
        return Category(category_row)
    
    def get_category_name(self, category_id):
        category = self.get_category_by_id(category_id)
        return category.category_name if category else "未分类"
    
    def add_reader(self, reader_data):
        if "reader_id" in reader_data and reader_data["reader_id"] in self.readers_df["reader_id"].values:
            return False, "读者ID已存在"
        
        if "points" not in reader_data:
            reader_data["points"] = 100
        
        new_reader = pd.DataFrame([reader_data], columns=READERS_SCHEMA)
        self.readers_df = pd.concat([self.readers_df, new_reader], ignore_index=True)
        self.save_readers()
        self.readers_cache.pop(str(reader_data.get("reader_id", "")), None)
        return True, "读者添加成功"
    
    def add_book(self, book_data):
        if "isbn" in book_data and book_data["isbn"] in self.books_df["isbn"].values:
            return False, "ISBN已存在"
        
        if "category_id" not in book_data:
            book_data["category_id"] = ""
        
        new_book = pd.DataFrame([book_data], columns=BOOKS_SCHEMA)
        self.books_df = pd.concat([self.books_df, new_book], ignore_index=True)
        self.save_books()
        self.books_cache.pop(str(book_data.get("isbn", "")), None)
        return True, "图书添加成功"
    
    def add_history_record(self, record_data):
        if "points_change" not in record_data:
            record_data["points_change"] = 0
        
        new_record = pd.DataFrame([record_data], columns=HISTORY_SCHEMA)
        self.history_df = pd.concat([new_record, self.history_df], ignore_index=True)
        self.save_history()
        return True
    
    def add_category(self, category_data):
        if "category_id" in category_data and category_data["category_id"] in self.categories_df["category_id"].values:
            return False, "分类ID已存在"
        
        new_category = pd.DataFrame([category_data], columns=CATEGORIES_SCHEMA)
        self.categories_df = pd.concat([self.categories_df, new_category], ignore_index=True)
        self.save_categories()
        return True, "分类添加成功"
    
    def update_book_category(self, isbn, category_id):
        isbn = str(isbn)
        if isbn not in self.books_df["isbn"].values:
            return False, "图书不存在"
        
        if category_id and category_id not in self.categories_df["category_id"].values:
            return False, "分类不存在"
        
        idx = self.books_df[self.books_df["isbn"] == isbn].index
        self.books_df.loc[idx, "category_id"] = category_id
        self.save_books()
        self.books_cache.pop(isbn, None)
        return True, "分类更新成功"
    
    def update_book_total_number(self, isbn, total_number):
        isbn = str(isbn)
        if isbn not in self.books_df["isbn"].values:
            return False, "图书不存在"
        
        idx = self.books_df[self.books_df["isbn"] == isbn].index
        self.books_df.loc[idx, "total_number"] = total_number
        self.save_books()
        self.books_cache.pop(isbn, None)
        return True, "馆藏数量更新成功"
    
    def update_reader_points(self, reader_id, points_change, action, description):
        reader_id = str(reader_id)
        if reader_id not in self.readers_df["reader_id"].values:
            return None
        
        idx = self.readers_df[self.readers_df["reader_id"] == reader_id].index
        current_points = int(self.readers_df.loc[idx, "points"].iloc[0])
        new_points = max(0, current_points + points_change)
        self.readers_df.loc[idx, "points"] = new_points
        self.save_readers()
        
        record_id = "P{:08d}".format(len(self.points_df) + 1)
        new_record = {
            "record_id": record_id,
            "reader_id": reader_id,
            "date_time": pd.Timestamp(datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
            "action": action,
            "points_change": points_change,
            "description": description
        }
        record_df = pd.DataFrame([new_record], columns=POINTS_SCHEMA)
        self.points_df = pd.concat([record_df, self.points_df], ignore_index=True)
        self.save_points()
        
        self.readers_cache.pop(reader_id, None)
        return new_points
    
    def get_points_history_by_reader(self, reader_id):
        reader_id = str(reader_id)
        return self.points_df[self.points_df["reader_id"] == reader_id].copy()
    
    def get_books_by_category(self, category_id):
        category_id = str(category_id)
        return self.books_df[self.books_df["category_id"] == category_id].copy()
    
    def get_popular_books(self, top_n=20):
        history = self.history_df[self.history_df["action"] == "借书"]
        if history.empty:
            return pd.DataFrame()
        
        popular = history.groupby(["isbn", "title"])["reader_id"].count()
        popular = popular.sort_values(ascending=False).head(top_n)
        popular = pd.DataFrame(popular).reset_index()
        popular.columns = ["isbn", "title", "borrow_count"]
        return popular
    
    def update_category(self, category_id, category_data):
        category_id = str(category_id)
        if category_id not in self.categories_df["category_id"].values:
            return False, "分类不存在"
        
        idx = self.categories_df[self.categories_df["category_id"] == category_id].index
        for key, value in category_data.items():
            if key in CATEGORIES_SCHEMA and key != "category_id":
                self.categories_df.loc[idx, key] = value
        
        self.save_categories()
        return True, "分类更新成功"
    
    def delete_category(self, category_id):
        category_id = str(category_id)
        if category_id not in self.categories_df["category_id"].values:
            return False, "分类不存在"
        
        books_in_category = self.books_df[self.books_df["category_id"] == category_id]
        if not books_in_category.empty:
            return False, f"分类下有{len(books_in_category)}本图书，无法删除"
        
        self.categories_df = self.categories_df[self.categories_df["category_id"] != category_id]
        self.save_categories()
        return True, "分类删除成功"
    
    def update_reader_access(self, reader_id, access):
        reader_id = str(reader_id)
        if reader_id not in self.readers_df["reader_id"].values:
            return False, "读者不存在"
        
        idx = self.readers_df[self.readers_df["reader_id"] == reader_id].index
        self.readers_df.loc[idx, "access"] = access
        self.save_readers()
        self.readers_cache.pop(reader_id, None)
        return True, "权限更新成功"
    
    def get_books_stats_by_category(self):
        if self.books_df.empty:
            return pd.DataFrame()
        
        stats = []
        for _, cat_row in self.categories_df.iterrows():
            cat_id = cat_row["category_id"]
            cat_books = self.books_df[self.books_df["category_id"] == cat_id]
            stats.append({
                "category_id": cat_id,
                "category_name": cat_row["category_name"],
                "book_count": len(cat_books),
                "total_copies": cat_books["total_number"].sum() if not cat_books.empty else 0
            })
        
        uncategorized = self.books_df[self.books_df["category_id"] == ""]
        if not uncategorized.empty:
            stats.append({
                "category_id": "",
                "category_name": "未分类",
                "book_count": len(uncategorized),
                "total_copies": uncategorized["total_number"].sum()
            })
        
        return pd.DataFrame(stats)
