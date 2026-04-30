# -*- coding: utf-8 -*-
import re
import sys
import os
import traceback
import platform
from collections import deque
from datetime import datetime
from getpass import getpass
import numpy as np
import pandas as pd
from colorama import Fore, Back, Style, init
from ctypes import windll, byref, c_bool, c_wchar_p, wintypes

init(autoreset=True)

STDOUT = -12
hdl = windll.kernel32.GetStdHandle(STDOUT)

bufsize = wintypes._COORD(121, 300)
windll.kernel32.SetConsoleScreenBufferSize(hdl, bufsize)

rect = wintypes.SMALL_RECT(0, 0, 120, 40)
windll.kernel32.SetConsoleWindowInfo(hdl, c_bool(True), byref(rect))

windll.kernel32.SetConsoleTitleW(c_wchar_p("图书馆管理系统"))

pd.set_option('display.unicode.east_asian_width', True)
pd.set_option('display.unicode.ambiguous_as_wide', True)
pd.set_option('display.expand_frame_repr', False)
pd.set_option('display.width', 120)
pd.set_option('display.max_colwidth', 20)
pd.set_option('display.max_row', 500)

BORDER1 = "=" * 120
BORDER2 = "-" * 120

logger = None
data_manager = None
category_manager = None
recommendation_manager = None
points_manager = None
batch_manager = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.config import (
    EXCEL_FILES, READERS_SCHEMA, BOOKS_SCHEMA, 
    HISTORY_SCHEMA, CATEGORIES_SCHEMA, POINTS_SCHEMA,
    DEFAULT_CATEGORIES, POINTS_CONFIG, BORROW_CONFIG
)
from utils.helpers import input_request, input_confirm, validate_isbn, format_date, get_current_timestamp
from managers.data_manager import DataManager
from managers.category_manager import CategoryManager
from managers.recommendation_manager import RecommendationManager
from managers.points_manager import PointsManager
from managers.batch_manager import BatchManager

data_manager = None
category_manager = None
recommendation_manager = None
points_manager = None
batch_manager = None
logger = None

def _create_logger(logger_name):
    import logging
    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)
    
    log_path = "./{}.log".format(logger_name)
    fh = logging.FileHandler(log_path, mode='a', encoding='gbk')
    fh.setLevel(logging.INFO)
    
    fmt = "%(asctime)s %(levelname)s - %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(fmt, datefmt)
    
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    return logger

def get_project_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def prepare_files():
    global logger
    bundle_dir = get_project_path()
    
    if getattr(sys, 'frozen', False):
        logger.info("软件当前运行在用户模式！")
    else:
        logger.info("软件当前运行在开发者模式！")
    
    version_file = os.path.join(bundle_dir, "VERSION.txt")
    if os.path.exists(version_file):
        with open(version_file, "r") as file:
            VERSION = file.read()
        logger.info("软件版本：" + VERSION)
    
    logger.info("软件运行目录：" + bundle_dir)
    windows_version = platform.platform()
    bits = platform.architecture()[0]
    logger.info("系统版本：" + windows_version + ", " + bits)

def initialize_system():
    global data_manager, category_manager, recommendation_manager, points_manager, batch_manager
    
    project_path = get_project_path()
    data_manager = DataManager(project_path)
    category_manager = CategoryManager(data_manager)
    recommendation_manager = RecommendationManager(data_manager)
    points_manager = PointsManager(data_manager)
    batch_manager = BatchManager(data_manager, points_manager)
    
    meta = data_manager.get_meta()
    if meta is not None and meta.get("status", 0) == 0:
        print("【软件初始化】，请按提示输入相应内容！")
        institution = input("设置【学校/机构名称】：")
        password = input("设置【登陆密码】：")
        administrator = input("设置【管理员密码】：")
        
        data_manager.update_meta("institution", institution)
        data_manager.update_meta("password", password)
        data_manager.update_meta("administrator", administrator)
        data_manager.update_meta("student_days", BORROW_CONFIG["student_days"])
        data_manager.update_meta("teacher_days", BORROW_CONFIG["teacher_days"])
        data_manager.update_meta("status", 1)

def retrieve_reader_book(option="reader", limit=5):
    global logger
    obj = None
    
    if option == "reader":
        print(BORDER2)
        reader_id = input_request("输入读者借书号，按0退出：")
        logger.info("输入读者借书号 - {}".format(reader_id))
        while not data_manager.get_reader_by_id(reader_id) and reader_id != "0":
            reader_id = input_request("读者借书号不存在。\n输入读者借书号，按0退出：")
        if reader_id != "0":
            obj = data_manager.get_reader_by_id(reader_id)
            obj.print_info(limit)
    
    if option == "book":
        print(BORDER2)
        isbn = input_request("输入ISBN号，按0退出：")
        logger.info("输入ISBN号 - {}".format(isbn))
        while not data_manager.get_book_by_isbn(isbn) and isbn != "0":
            isbn = input_request("ISBN不存在。\n输入ISBN号，按0退出：")
        if isbn != "0":
            obj = data_manager.get_book_by_isbn(isbn)
            obj.print_info(limit)
    
    return obj

def summary():
    books_df = data_manager.get_books()
    readers_df = data_manager.get_readers()
    
    book_number_unique = len(books_df)
    book_number = books_df["total_number"].sum() if not books_df.empty else 0
    reader_number = len(readers_df)
    return book_number_unique, book_number, reader_number

def insert_history_record(reader, book, action, return_day=0, points_change=0):
    record_data = {
        "date_time": get_current_timestamp(),
        "unit": reader.unit,
        "reader_name": reader.name,
        "reader_id": reader.reader_id,
        "action": action,
        "isbn": book.isbn,
        "title": book.title,
        "location": book.location,
        "return_day": return_day,
        "points_change": points_change
    }
    data_manager.add_history_record(record_data)

def check_out_book(reader, book):
    if reader.access != "开通":
        print(Fore.RED + "【借书失败：读者没有开通借书权限！】")
        return False
    if reader.unreturned_book_number >= reader.quota:
        print(Fore.RED + "【借书失败：读者借阅书目数量超过借书额度！】")
        return False
    if reader.due_count > 0:
        print(BORDER2)
        print(Fore.RED + "【借书失败：读者有过期书籍，请还书后再借！】")
        temp = reader.due_record.copy()
        temp = temp[["date_time", "action", "isbn", "title", "return_date"]]
        temp.columns = ["借书时间", "动作", "ISBN", "书籍", "应还书时间"]
        print("过期书籍信息如下：")
        print(temp)
        return False
    
    if book.avaliable_number <= 0:
        print(Fore.RED + "【借书失败：该书馆藏本数不足！】")
        return False
    
    meta = data_manager.get_meta()
    if reader.unit not in ["教师", "老师"]:
        return_day = int(meta["student_days"])
    else:
        return_day = int(meta["teacher_days"])
    
    points_change = POINTS_CONFIG["borrow"]
    
    insert_history_record(reader, book, "借书", return_day, points_change)
    points_manager.add_borrow_points(reader.reader_id)
    reader.update_data()
    book.update_data()
    
    print(Fore.GREEN + f"【借书成功！获得{points_change}积分】")
    return True

def return_book(reader, book):
    if reader._unreturned_record.shape[0] == 0:
        print(Fore.RED + "【读者没有借书记录！】")
        return False
    if book.isbn not in reader._unreturned_record["isbn"].values:
        print(Fore.RED + "【读者未借阅该书籍！】")
        return False
    
    borrow_records = reader._unreturned_record[reader._unreturned_record["isbn"] == book.isbn]
    if borrow_records.empty:
        print(Fore.RED + "【找不到借书记录！】")
        return False
    
    meta = data_manager.get_meta()
    if reader.unit not in ["教师", "老师"]:
        return_days = int(meta["student_days"])
    else:
        return_days = int(meta["teacher_days"])
    
    borrow_record = borrow_records.iloc[0]
    checkout_date = borrow_record["date_time"]
    
    from utils.helpers import calculate_overdue_days
    overdue_days = calculate_overdue_days(checkout_date, return_days)
    
    if overdue_days > 0:
        points_change = POINTS_CONFIG["overdue_per_day"] * overdue_days
        points_change = max(points_change, -POINTS_CONFIG["max_overdue_deduction"])
        description = f"逾期{overdue_days}天还书"
        print(Fore.YELLOW + f"【逾期{overdue_days}天，将扣除{abs(points_change)}积分】")
    else:
        points_change = POINTS_CONFIG["return_on_time"]
        description = "按时还书"
        print(Fore.GREEN + f"【按时还书，获得{points_change}积分】")
    
    insert_history_record(reader, book, "还书", 0, points_change)
    data_manager.update_reader_points(reader.reader_id, points_change, "还书", description)
    reader.update_data()
    book.update_data()
    
    print(Fore.GREEN + "【还书成功！】")
    return True

def info_summary():
    book_number_unique, book_number, reader_number = summary()
    meta = data_manager.get_meta()
    if meta is not None:
        supposed_return_days_students = meta.get("student_days", BORROW_CONFIG["student_days"])
        supposed_return_days_teachers = meta.get("teacher_days", BORROW_CONFIG["teacher_days"])
    else:
        supposed_return_days_students = BORROW_CONFIG["student_days"]
        supposed_return_days_teachers = BORROW_CONFIG["teacher_days"]
    
    print("图书馆现存图书【{}】种，共计图书【{}】册，注册读者【{}】人。".format(book_number_unique, book_number, reader_number))
    print("学生借书期限【{}】天，教师借书期限【{}】天。".format(supposed_return_days_students, supposed_return_days_teachers))
    print(BORDER2)
    
    history_df = data_manager.get_history()
    
    if not history_df.empty:
        record = history_df.copy()
        record.index = np.arange(1, len(record) + 1)
        
        today = record.loc[:, ["date_time", "reader_id", "unit", "reader_name", "action", "title"]]
        today = today[today["date_time"] >= pd.Timestamp(datetime.today().date())]
        today.columns = ["时间", "借书号", "单位", "读者", "动作", "书籍"]
        today = today.head(15)
        
        popular_book = (record[record["action"] == "借书"].groupby(["isbn", "title", "location"])["reader_id"]
                            .count()
                            .sort_values(ascending=False)
                            .iloc[:20, ])
        popular_book = pd.DataFrame(popular_book).reset_index()
        popular_book.columns = ["ISBN", "标题", "位置", "借阅次数"]
        popular_book.index = np.arange(1, min(20, len(popular_book)) + 1)
        
        good_reader = (record[record["action"] == "借书"].groupby(["reader_id", "reader_name", "unit"])["isbn"]
                           .count()
                           .sort_values(ascending=False)
                           .iloc[:20, ])
        good_reader = pd.DataFrame(good_reader).reset_index()
        good_reader.columns = ["借书号", "姓名", "单位", "借阅次数"]
        good_reader.index = np.arange(1, min(20, len(good_reader)) + 1)
        
        due_reader = record
        due_reader = due_reader.sort_values("date_time")
        index_list = []
        groups = due_reader.groupby(["reader_id", "isbn"])
        for _, group in groups:
            queue = deque([])
            for i in group.index:
                if group.loc[i, "action"] == "借书":
                    queue.append(i)
                else:
                    try:
                        queue.popleft()
                    except:
                        logger.error("借书记录错误！")
            index_list += queue
        due_reader = due_reader.loc[index_list]
        
        if due_reader.shape[0] > 0:
            due_reader["return_day_obj"] = due_reader["return_day"].apply(lambda day: pd.Timedelta(days=day))
            due_reader["return_date"] = due_reader["date_time"] + due_reader["return_day_obj"]
            due_reader = due_reader[due_reader["return_date"] < datetime.now()]
            due_reader = due_reader[["date_time", "reader_id", "unit", "reader_name", "title", "isbn", "return_date"]]
            due_reader.columns = ["借书时间", "借书号", "单位", "读者", "书籍", "ISBN", "应还书时间"]
            due_reader.index = np.arange(1, len(due_reader) + 1)
        else:
            due_reader = pd.DataFrame()
        
        print(Fore.GREEN + "最受欢迎的20本图书：")
        if not popular_book.empty:
            print(popular_book)
        else:
            print("暂无借阅记录。\n")
        print(BORDER2)
        
        print(Fore.GREEN + "最勤奋的20位读者：")
        if not good_reader.empty:
            print(good_reader)
        else:
            print("暂无借阅记录。\n")
        
        print(BORDER2)
        print(Fore.RED + "过期未还书的读者：")
        if not due_reader.empty:
            print(due_reader)
        else:
            print("无过期未还书的读者。\n")
        print(BORDER2)
        
        print(Fore.YELLOW + "今日最近15条借阅记录（查看详细借阅记录请打开【借阅记录.xlsx】文件查询）：")
        if not today.empty:
            print(today)
        else:
            print("无今日借阅记录。\n")
    else:
        print(Fore.YELLOW + "【暂无借阅记录】")

def book_info_entry_single(isbn):
    from spider import getinfo_guotu1, getinfo_guotu2, getinfo_douban
    
    book_schema = BOOKS_SCHEMA
    data = {col: "" for col in book_schema}
    
    if not validate_isbn(isbn):
        print(Fore.RED + "【{}为错误的ISBN码，应为[9位纯数字+'X'结尾]或[10位纯数字]或[13位纯数字]，请检查输入设备。】".format(isbn))
        return None
    
    data["isbn"] = isbn
    
    total_number = input("本数：")
    if total_number == "0":
        return None
    if not total_number.isdigit():
        print(Fore.RED + "非数字！请重新输入！")
        return None
    data["total_number"] = int(total_number)
    
    location = input("位置：")
    if location == "0":
        return None
    data["location"] = location
    
    if isbn in set(data_manager.get_books()["isbn"].values):
        book_existed = data_manager.get_book_by_isbn(isbn)
        print(Fore.RED + "【书目已存在于数据库中】，信息如下：")
        print("书籍名称:", book_existed.title)
        print("馆藏本数:", book_existed.total_number)
        print("书籍位置:", book_existed.location)
        print(BORDER2)
        confirm = input_request(("【是否与现存书目信息合并？】"
                                 "\n现存书目将增加【{}】本，书籍位置依然为【{}】？"
                                 "\n确认请按【1】，取消请按【0】\n").format(data["total_number"], book_existed.location))
        while confirm != "1" and confirm != "0":
            confirm = input_request("确认请按【1】，取消请按【0】\n")
        if confirm == "1":
            data["total_number"] += book_existed.total_number
            data["status"] = "merge"
            return data
        else:
            return None
    
    spider_functions = [getinfo_guotu1, getinfo_guotu2, getinfo_douban]
    spider_names = ["国图1", "国图2", "豆瓣"]
    
    status = False
    book_info = None
    for spider, name in zip(spider_functions, spider_names):
        logger.info("从{}获取书籍信息 - {}".format(name, isbn))
        try:
            status, book_info = spider(isbn, data, 5)
            if status:
                book_info["status"] = True
                book_info["source"] = name
                break
        except:
            continue
    
    if not status or book_info is None:
        book_info = data.copy()
        book_info["status"] = False
        book_info["source"] = None
    
    return book_info

def admin_menu():
    global logger
    print(BORDER1)
    
    meta = data_manager.get_meta()
    password_admin = meta["administrator"] if meta is not None else "admin123"
    
    password = getpass(prompt="请输入【管理员密码】！退出请按【0】\n密码（隐藏）:")
    while password != "0" and password != password_admin:
        print(Fore.RED + "【密码错误！】")
        password = getpass(prompt="请输入密码！退出请按【0】\n密码（隐藏）:")
    if password == "0":
        return
    
    instruction = ("\n【管理员】请按指示进行相关操作："
                   "\n单本录入图书请按【1】"
                   "\n图书分类管理请按【2】"
                   "\n图书推荐系统请按【3】"
                   "\n读者积分系统请按【4】"
                   "\n批量处理功能请按【5】"
                   "\n新学年重置读者信息请按【6】"
                   "\n自动生成借书号请按【7】"
                   "\n修改读者权限请按【8】"
                   "\n读者丢失书籍请按【9】"
                   "\n设置借书期限请按【10】"
                   "\n重置密码及登录信息请按【11】"
                   "\n查看统计信息请按【12】"
                   "\n查询书目完整信息请按【13】"
                   "\n查询读者完整信息请按【14】"
                   "\n退出管理员菜单请按【0】\n")
    choice = input_request(BORDER1 + instruction)
    
    while choice != "0":
        
        if choice == "1":
            logger.info("单本录入图书")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：单本录入图书】")
            print(BORDER1)
            
            isbn = input_request("输入ISBN，按0退出\nISBN：")
            while isbn != "0":
                book_info = book_info_entry_single(isbn)
                if book_info:
                    if book_info.get("status") == "merge":
                        books_df = data_manager.get_books()
                        idx = books_df[books_df["isbn"] == isbn].index
                        books_df.loc[idx, "total_number"] = book_info["total_number"]
                        data_manager.books_df = books_df
                        data_manager.save_books()
                    else:
                        book_data = {col: book_info.get(col, "") for col in BOOKS_SCHEMA}
                        success, msg = data_manager.add_book(book_data)
                        if success:
                            print(BORDER2)
                            if book_info.get("status"):
                                print(Fore.GREEN + "联网数据获得成功，数据源：{}".format(book_info.get("source")))
                            else:
                                print(Fore.RED + "联网数据获得失败，请打开“图书馆信息.xlsx”文件手动添加书籍信息。")
                        else:
                            print(Fore.RED + f"【{msg}】")
                    
                    print(BORDER2)
                    book = data_manager.get_book_by_isbn(isbn, force=True)
                    if book:
                        book.print_info()
                    print(BORDER2)
                isbn = input_request("输入ISBN，按0退出\nISBN：")
        
        elif choice == "2":
            logger.info("图书分类管理")
            category_manager.category_menu()
        
        elif choice == "3":
            logger.info("图书推荐系统")
            recommendation_manager.recommendation_menu()
        
        elif choice == "4":
            logger.info("读者积分系统")
            points_manager.points_menu()
        
        elif choice == "5":
            logger.info("批量处理功能")
            batch_manager.batch_menu()
        
        elif choice == "6":
            logger.info("新学年重置读者信息")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：新学年重置读者信息】")
            print(BORDER1)
            print(Fore.RED + "！！请认真阅读以下说明！！")
            confirm = "999"
            while confirm != "1" and confirm != "0":
                confirm = input_request(("如果您在使用该软件默认的读者借书号命名规则，那么在每一学年初，由于班级年级变更，"
                                         "\n需要重置读者信息方能使用。如果您在使用其他借书号命名规则，则【无需】使用此功能。"
                                         "\n该操作将【删除】所有借阅记录，并且【自动生成借书号】，但【不会】影响书籍信息。"
                                         "\n请确认【已经完成】以下操作，否则请按【0】退出："
                                         "\n  （1）更新【图书馆信息.xlsx】中的读者信息，如添加新读者，更新班级信息等。"
                                         "\n  （2）如有需要，手动备份【借阅记录.xlsx】文件，即复制该文件至其它位置。"
                                         "\n  （3）完成以上两步之后，重新启动软件，再次进入该功能，按【1】完成操作。"
                                         "\n确认操作请按【1】，取消请按【0】"))
            if confirm == "1":
                data_manager.history_df = pd.DataFrame(columns=HISTORY_SCHEMA)
                data_manager.save_history()
                reader_id_generater()
                print(Fore.GREEN + "【新学年重置软件生成!】")
                return True
        
        elif choice == "7":
            logger.info("自动生成借书号")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：自动生成借书号】")
            print(BORDER1)
            reader_id_generater()
            print(Fore.GREEN + "【读者借书号成功生成!】")
            return True
        
        elif choice == "8":
            logger.info("修改读者权限")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：修改读者权限】")
            reader = retrieve_reader_book("reader")
            if reader:
                request = input_request(("\n开通读者借书权限请按【1】"
                                         "\n暂停读者借书权限请按【2】"
                                         "\n退出请按【0】\n"))
                while request not in ["1", "2", "0"]:
                    request = input_request(("\n开通读者借书权限请按【1】"
                                             "\n暂停读者借书权限请按【2】"
                                             "\n退出请按【0】\n"))
                if request == "1":
                    data_manager.update_reader_access(reader.reader_id, "开通")
                    reader = data_manager.get_reader_by_id(reader.reader_id, force=True)
                    print(BORDER2)
                    reader.print_info(5)
                    print(Fore.GREEN + "【读者权限修改成功！】")
                    input("请按回车键返回。")
                elif request == "2":
                    data_manager.update_reader_access(reader.reader_id, "暂停")
                    reader = data_manager.get_reader_by_id(reader.reader_id, force=True)
                    print(BORDER2)
                    reader.print_info(5)
                    print(Fore.GREEN + "【读者权限修改成功！】")
                    input("请按回车键返回。")
        
        elif choice == "9":
            logger.info("读者丢失书籍")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：读者丢失书籍】")
            reader = retrieve_reader_book("reader")
            if reader:
                if reader._unreturned_record.shape[0] == 0:
                    print(Fore.RED + "【读者没有借书记录！】")
                else:
                    print(BORDER2)
                    print(Fore.YELLOW + "【读者所借书籍：】")
                    unreturned_record = reader._unreturned_record.copy()
                    unreturned_record.index = np.arange(1, len(unreturned_record) + 1)
                    unreturned_record.index.name = "序号"
                    unreturned_record = unreturned_record.loc[:, ["date_time", "action", "isbn", "title"]]
                    unreturned_record.columns = ["时间", "动作", "ISBN", "标题"]
                    print(unreturned_record)
                    print(BORDER2)
                    index = input("请输入丢失条目序号（数字），退出请按【0】：")
                    while not index.isdigit() or index != "0":
                        if not index.isdigit():
                            print(Fore.YELLOW + "【请确认输入数字！】")
                            index = input("请输入丢失条目序号（数字），退出请按【0】：")
                        elif int(index) > unreturned_record.shape[0] or int(index) < 0:
                            print(Fore.YELLOW + "【请确认序号在列表格中！】")
                            index = input("请输入丢失条目序号（数字），退出请按【0】：")
                        else:
                            break
                    if index == "0":
                        continue
                    
                    isbn = unreturned_record.loc[int(index), "ISBN"]
                    book = data_manager.get_book_by_isbn(isbn)
                    if book:
                        insert_history_record(reader, book, "丢书")
                        book.loose_book()
                        data_manager.update_reader_access(reader.reader_id, "丢书")
                        points_manager.deduct_lost_book_points(reader.reader_id)
                        
                        reader.update_data()
                        book.update_data()
                        
                        print(BORDER2)
                        print(Fore.GREEN + "【设置丢失书籍成功！】")
                        print(Fore.RED + "【丢失书籍，借书权限将被暂停，积分已扣除！】")
        
        elif choice == "10":
            logger.info("设置借书期限")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：设置借书期限】")
            print(BORDER1)
            student_days = input("【学生】借书期限（天）：")
            teacher_days = input("【教师】借书期限（天）：")
            confirm = "999"
            while confirm != "1" and confirm != "0":
                confirm = input_request(("该操作将设置读者借书期限，但【不会】影响书籍信息、读者信息和借阅记录。"
                                         "\n确认请按【1】，取消请按【0】"))
            if confirm == "1":
                try:
                    data_manager.update_meta("student_days", int(student_days))
                    data_manager.update_meta("teacher_days", int(teacher_days))
                    print(Fore.GREEN + "【读者借书期限设置成功！】")
                except ValueError:
                    print(Fore.RED + "【请输入有效的数字！】")
        
        elif choice == "11":
            logger.info("重置密码及登录信息")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：重置密码及登录信息】")
            print(BORDER1)
            confirm = "999"
            while confirm != "1" and confirm != "0":
                confirm = input_request(("该操作将重置软件登录信息及密码，但【不会】影响书籍信息、读者信息和借阅记录。"
                                         "\n确认请按【1】，取消请按【0】"))
            if confirm == "1":
                print(BORDER2)
                data_manager.update_meta("status", 0)
                print(Fore.GREEN + "【密码及登录信息重置成功!】")
                return True
        
        elif choice == "12":
            logger.info("查看统计信息")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：查看统计信息】")
            print(BORDER1)
            info_summary()
            input("请按回车键返回。")
        
        elif choice == "13":
            logger.info("查询书目完整信息")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：查询书目完整信息】")
            retrieve_reader_book("book", None)
            input("请按回车键返回。")
        
        elif choice == "14":
            logger.info("查询读者完整信息")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：查询读者完整信息】")
            retrieve_reader_book("reader", None)
            input("请按回车键返回。")
        
        else:
            logger.warn("错误代码")
            print(Fore.RED + "【错误代码，请重新输！】")
        
        choice = input_request(BORDER1 + instruction)

def reader_id_generater():
    grade = {
        "一": "1",
        "二": "2",
        "三": "3",
        "四": "4",
        "五": "5",
        "六": "6",
        "七": "7",
        "八": "8",
        "九": "9"
    }
    class_num = {
        "年级": "0",
        "甲": "1",
        "乙": "2",
        "丙": "3",
        "丁": "4",
        "一": "1",
        "二": "2",
        "三": "3",
        "四": "4",
        "五": "5",
        "六": "6",
        "七": "7",
        "八": "8",
        "九": "9"
    }
    readers_df = data_manager.get_readers()
    groups = readers_df.groupby("unit")
    for unit, group in groups:
        unit = unit.strip()
        if unit in set(["教师", "老师"]):
            readers_df.iloc[group.index, 0] = ["{:04d}".format(teacher_id)
                                               for teacher_id in range(1, group.index.shape[0] + 1)]
        else:
            grade_id = grade.get(unit[0], None)
            if grade_id:
                class_id = "0"
                for class_name in class_num:
                    if class_name in unit[1:]:
                        class_id = class_num[class_name]
                        break
                readers_df.iloc[group.index, 0] = ["{}{}{:02d}".format(grade_id, class_id, student_id)
                                                   for student_id in range(1, group.index.shape[0] + 1)]
    data_manager.readers_df = readers_df
    data_manager.save_readers()

def main():
    global logger
    meta = data_manager.get_meta()
    if meta is None:
        print(Fore.RED + "【系统配置加载失败】")
        return
    
    institution = meta.get("institution", "我的图书馆")
    password_main = meta.get("password", "123456")
    password_admin = meta.get("administrator", "admin123")
    supposed_return_days_students = meta.get("student_days", BORROW_CONFIG["student_days"])
    supposed_return_days_teachers = meta.get("teacher_days", BORROW_CONFIG["teacher_days"])
    
    print(BORDER1)
    print("欢迎进入{}图书馆管理系统！".format(institution))
    print(BORDER1)
    
    password = getpass(prompt="请输入密码！退出请按【0】\n密码（隐藏）:")
    while password != "0" and password != password_main:
        print(Fore.RED + "【密码错误！】")
        password = getpass(prompt="请输入密码！退出请按【0】\n密码（隐藏）:")
    if password == "0":
        return
    
    print(BORDER1)
    print(Fore.GREEN + "【密码正确，欢迎使用！】")
    print(BORDER2)
    
    book_number_unique, book_number, reader_number = summary()
    print("图书馆现存图书【{}】种，共计图书【{}】册，注册读者【{}】人。".format(book_number_unique, book_number, reader_number))
    print("学生借书期限【{}】天，教师借书期限【{}】天。".format(supposed_return_days_students, supposed_return_days_teachers))
    
    instruction = ("\n请按指示进行相关操作："
                   "\n借书请按【1】"
                   "\n还书请按【2】"
                   "\n查询书目信息请按【3】"
                   "\n查询读者信息请按【4】"
                   "\n图书推荐请按【5】"
                   "\n积分查询请按【6】"
                   "\n管理各类信息请按【7】"
                   "\n帮助请按【8】"
                   "\n退出请按【0】\n")
    choice = input_request(BORDER1 + instruction)
    while choice != "0":
        
        if choice == "1":
            logger.info("借书")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：借书】")
            reader = retrieve_reader_book("reader")
            while reader:
                if reader.access != "开通":
                    print(Fore.RED + "【读者没有开通借书权限！】")
                else:
                    book = retrieve_reader_book("book")
                    if book:
                        check_out_book(reader, book)
                print(BORDER1)
                print(Fore.YELLOW + "【当前操作：借书】")
                reader = retrieve_reader_book("reader")
        
        elif choice == "2":
            logger.info("还书")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：还书】")
            reader = retrieve_reader_book("reader")
            while reader:
                if reader._unreturned_record.empty:
                    print(Fore.RED + "【该读者没有未还书籍】")
                else:
                    book = retrieve_reader_book("book")
                    if book:
                        return_book(reader, book)
                print(BORDER1)
                print(Fore.YELLOW + "【当前操作：还书】")
                reader = retrieve_reader_book("reader")
        
        elif choice == "3":
            logger.info("查询书目信息")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：查询书目信息】")
            book = retrieve_reader_book("book")
            while book:
                print(BORDER1)
                print(Fore.YELLOW + "【当前操作：查询书目信息】")
                book = retrieve_reader_book("book")
        
        elif choice == "4":
            logger.info("查询读者信息")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：查询读者信息】")
            reader = retrieve_reader_book("reader")
            while reader:
                print(BORDER1)
                print(Fore.YELLOW + "【当前操作：查询读者信息】")
                reader = retrieve_reader_book("reader")
        
        elif choice == "5":
            logger.info("图书推荐")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：图书推荐】")
            reader_id = input_request("请输入读者借书号，退出请按【0】：")
            if reader_id != "0":
                recommendation_manager.display_recommendations(reader_id)
        
        elif choice == "6":
            logger.info("积分查询")
            print(BORDER1)
            print(Fore.YELLOW + "【当前操作：积分查询】")
            reader_id = input_request("请输入读者借书号，退出请按【0】：")
            if reader_id != "0":
                points_manager.display_reader_points(reader_id)
        
        elif choice == "7":
            logger.info("管理各类信息")
            if admin_menu():
                input("【请点击回车键后重新打开软件！】")
                return
        
        elif choice == "8":
            logger.info("帮助")
            print(BORDER2)
            print(("感谢使用此套图书管理系统！"
                   "\n软件版本：2.0（模块化升级版）"
                   "\n新增功能："
                   "\n  - 图书分类管理：支持图书分类、按分类查询统计"
                   "\n  - 图书推荐系统：根据历史借阅推荐同类书、热门书"
                   "\n  - 读者积分系统：借书/按时还书加分，逾期扣分"
                   "\n  - 批量处理功能：批量导入图书读者、批量借书还书、批量修改"
                   "\n数据存储：全部使用Excel文件，无需数据库"
                   "\n联系方式：如需寻求帮助，请检查日志文件【library.log】"))
            input("请按回车键返回。")
        
        else:
            logger.warn("代码错误")
            print(Fore.RED + "【错误代码，请重新输！】")
        
        choice = input_request(BORDER1 + instruction)

if __name__ == '__main__':
    logger = _create_logger("library")
    logger.info("=" * 80)
    
    try:
        prepare_files()
    except Exception as e:
        logger.error("准备系统文件错误\n" + "".join(traceback.format_exception(*sys.exc_info())))
    
    try:
        logger.info("初始化系统")
        initialize_system()
    except Exception as e:
        logger.error("系统初始化错误\n" + "".join(traceback.format_exception(*sys.exc_info())))
        input(f"系统初始化失败：{str(e)}")
        sys.exit(1)
    
    try:
        logger.info("启动主程序")
        main()
    except Exception as e:
        logger.error("\n" + "".join(traceback.format_exception(*sys.exc_info())))
        input((BORDER1 + "\n软件运行出现错误，请检查确认【借阅记录.xlsx】和【图书馆信息.xlsx】文件保持关闭状态。"
                         f"\n错误信息：{str(e)}"
                         "\n如果问题持续无法解决，请检查日志文件。"))
