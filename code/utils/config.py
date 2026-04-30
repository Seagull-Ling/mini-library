# -*- coding: utf-8 -*-
import os
from colorama import Fore, Back, Style, init

init(autoreset=True)

BORDER1 = "=" * 120
BORDER2 = "-" * 120

EXCEL_FILES = {
    "meta": "系统配置.xlsx",
    "library": "图书馆信息.xlsx",
    "history": "借阅记录.xlsx",
    "categories": "图书分类.xlsx",
    "points": "积分记录.xlsx"
}

READERS_SCHEMA = ["reader_id", "name", "gender", "unit", "access", "quota", "points"]
READERS_DISPLAY = ["借书号", "姓名", "性别", "单位", "借书权限", "借书额度", "积分"]

BOOKS_SCHEMA = ["isbn", "title", "author", "publisher", "publish_date", "page_number",
                "price", "subject", "total_number", "call_no", "summary", "location", "category_id"]
BOOKS_DISPLAY = ["ISBN", "书籍名称", "作者", "出版社", "出版日期", "页数",
                 "价格", "主题", "馆藏本数", "索书号", "内容简介", "书籍位置", "分类ID"]

HISTORY_SCHEMA = ["date_time", "unit", "reader_name", "reader_id",
                   "action", "isbn", "title", "location", "return_day", "points_change"]
HISTORY_DISPLAY = ["时间", "单位", "姓名", "借书号", "动作", "ISBN", "书名", "书籍位置", "还书期限", "积分变动"]

CATEGORIES_SCHEMA = ["category_id", "category_name", "description", "parent_id"]
CATEGORIES_DISPLAY = ["分类ID", "分类名称", "描述", "父分类ID"]

POINTS_SCHEMA = ["record_id", "reader_id", "date_time", "action", "points_change", "description"]
POINTS_DISPLAY = ["记录ID", "借书号", "时间", "操作", "积分变动", "描述"]

META_SCHEMA = ["institution", "password", "administrator", "student_days", "teacher_days", "status"]

POINTS_CONFIG = {
    "borrow": 10,
    "return_on_time": 5,
    "overdue_per_day": -2,
    "lost_book": -50,
    "max_overdue_deduction": 30
}

BORROW_CONFIG = {
    "student_days": 15,
    "teacher_days": 30
}

DEFAULT_CATEGORIES = [
    {"category_id": "001", "category_name": "文学", "description": "文学类书籍", "parent_id": ""},
    {"category_id": "002", "category_name": "科技", "description": "科学技术类书籍", "parent_id": ""},
    {"category_id": "003", "category_name": "历史", "description": "历史类书籍", "parent_id": ""},
    {"category_id": "004", "category_name": "哲学", "description": "哲学类书籍", "parent_id": ""},
    {"category_id": "005", "category_name": "经济", "description": "经济管理类书籍", "parent_id": ""},
    {"category_id": "006", "category_name": "艺术", "description": "艺术类书籍", "parent_id": ""},
    {"category_id": "007", "category_name": "教育", "description": "教育类书籍", "parent_id": ""},
    {"category_id": "008", "category_name": "其他", "description": "其他类书籍", "parent_id": ""}
]

def get_project_path():
    if hasattr(os, 'frozen'):
        return os.path.dirname(os.path.abspath(__file__))
    else:
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def get_data_path():
    return get_project_path()
