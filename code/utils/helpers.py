# -*- coding: utf-8 -*-
import re
from datetime import datetime
import pandas as pd
from colorama import Fore

def input_request(instruction):
    user_input = input(instruction)
    while user_input == "":
        user_input = input(instruction)
    return user_input.strip()

def input_confirm(instruction, choices=["1", "0"], default=None):
    instruction = instruction + f"\n请输入 [{','.join(choices)}]:"
    while True:
        choice = input(instruction).strip()
        if choice in choices:
            return choice
        if default is not None:
            return default
        print(Fore.YELLOW + f"【请输入有效的选项：{', '.join(choices)}】")

def validate_isbn(isbn):
    if (len(isbn) == 10 and re.search(r'^(\d{9})(\d|X)$', isbn)) or \
       (len(isbn) == 13 and re.search(r'^(\d{12})(\d)$', isbn)):
        return True
    return False

def validate_date(date_str, format="%Y-%m-%d"):
    try:
        datetime.strptime(date_str, format)
        return True
    except ValueError:
        return False

def format_date(dt):
    if isinstance(dt, str):
        try:
            dt = pd.Timestamp(dt)
        except:
            return dt
    if isinstance(dt, pd.Timestamp):
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(dt, datetime):
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    return str(dt)

def get_current_timestamp():
    return pd.Timestamp(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))

def calculate_overdue_days(checkout_date, return_days, actual_return_date=None):
    """
    计算逾期天数
    checkout_date: 借书日期 (pd.Timestamp)
    return_days: 应还天数 (int)
    actual_return_date: 实际还书日期 (pd.Timestamp)，如果为None则使用当前日期
    """
    if actual_return_date is None:
        actual_return_date = pd.Timestamp(datetime.now())
    
    due_date = checkout_date + pd.Timedelta(days=return_days)
    overdue_days = (actual_return_date - due_date).days
    
    return max(0, overdue_days)

def print_df(df, max_rows=50):
    if df.empty:
        print(Fore.YELLOW + "【无数据】")
        return
    
    display_df = df.copy()
    display_df.index = range(1, len(display_df) + 1)
    display_df.index.name = "序号"
    
    if len(display_df) > max_rows:
        print(display_df.head(max_rows))
        print(Fore.YELLOW + f"【共{len(display_df)}条记录，已省略{len(display_df)-max_rows}条】")
    else:
        print(display_df)

def print_menu(title, options, show_exit=True):
    print(BORDER2)
    print(Fore.GREEN + f"【{title}】")
    print(BORDER2)
    for i, option in enumerate(options, 1):
        print(f"[{i}] {option}")
    if show_exit:
        print("[0] 返回/退出")
    print(BORDER2)

BORDER2 = "-" * 120
