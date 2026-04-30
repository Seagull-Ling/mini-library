import pandas as pd
import os
from datetime import datetime
from collections import deque
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
LIBRARY_FILE = os.path.join(DATA_DIR, '图书馆信息.xlsx')
HISTORY_FILE = os.path.join(DATA_DIR, '借阅记录.xlsx')
ACCOUNT_FILE = os.path.join(DATA_DIR, '账号信息.xlsx')

def ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

def init_accounts():
    if not os.path.exists(ACCOUNT_FILE):
        df = pd.DataFrame({
            'status': [1],
            'institution': ['测试图书馆'],
            'password': ['123456'],
            'administrator': ['admin123'],
            'student_days': [15],
            'teacher_days': [30]
        })
        with pd.ExcelWriter(ACCOUNT_FILE) as writer:
            df.to_excel(writer, sheet_name='账号', index=False)

def get_accounts():
    if not os.path.exists(ACCOUNT_FILE):
        init_accounts()
    df = pd.read_excel(ACCOUNT_FILE, sheet_name='账号')
    return df.iloc[0]

def save_accounts(accounts):
    df = pd.DataFrame([accounts])
    with pd.ExcelWriter(ACCOUNT_FILE) as writer:
        df.to_excel(writer, sheet_name='账号', index=False)

def init_library_data():
    if not os.path.exists(LIBRARY_FILE):
        readers = pd.DataFrame(columns=['借书号', '姓名', '性别', '单位', '借书权限', '借书额度'])
        books = pd.DataFrame(columns=['ISBN', '书籍名称', '作者', '出版社', '出版日期', '页数', '价格', '主题', '馆藏本数', '索书号', '内容简介', '书籍位置'])
        with pd.ExcelWriter(LIBRARY_FILE) as writer:
            readers.to_excel(writer, sheet_name='读者', index=False)
            books.to_excel(writer, sheet_name='书籍', index=False)

def init_history_data():
    if not os.path.exists(HISTORY_FILE):
        history = pd.DataFrame(columns=['时间', '单位', '姓名', '借书号', '动作', 'ISBN', '书名', '书籍位置', '还书期限'])
        with pd.ExcelWriter(HISTORY_FILE) as writer:
            history.to_excel(writer, sheet_name='借阅记录', index=False)

def load_readers():
    if not os.path.exists(LIBRARY_FILE):
        init_library_data()
    df = pd.read_excel(LIBRARY_FILE, sheet_name='读者', dtype={'借书号': str, '借书额度': int})
    df.columns = ['reader_id', 'name', 'gender', 'unit', 'access', 'quota']
    return df

def load_books():
    if not os.path.exists(LIBRARY_FILE):
        init_library_data()
    df = pd.read_excel(LIBRARY_FILE, sheet_name='书籍', dtype={'ISBN': str, '馆藏本数': int, '书籍位置': str})
    df.columns = ['isbn', 'title', 'author', 'publisher', 'publish_date', 'page_number', 'price', 'subject', 'total_number', 'call_no', 'summary', 'location']
    return df

def load_history():
    if not os.path.exists(HISTORY_FILE):
        init_history_data()
    df = pd.read_excel(HISTORY_FILE, sheet_name='借阅记录', dtype={'ISBN': str, '借书号': str, '还书期限': int})
    df.columns = ['date_time', 'unit', 'reader_name', 'reader_id', 'action', 'isbn', 'title', 'location', 'return_day']
    df['date_time'] = df['date_time'].apply(lambda x: pd.Timestamp(x) if pd.notna(x) else x)
    return df

def save_readers(readers_df):
    readers_copy = readers_df.copy(deep=True)
    readers_copy.columns = ['借书号', '姓名', '性别', '单位', '借书权限', '借书额度']
    books_df = load_books()
    books_copy = books_df.copy(deep=True)
    books_copy.columns = ['ISBN', '书籍名称', '作者', '出版社', '出版日期', '页数', '价格', '主题', '馆藏本数', '索书号', '内容简介', '书籍位置']
    
    with pd.ExcelWriter(LIBRARY_FILE) as writer:
        readers_copy.to_excel(writer, sheet_name='读者', index=False)
        books_copy.to_excel(writer, sheet_name='书籍', index=False)

def save_books(books_df):
    readers_df = load_readers()
    readers_copy = readers_df.copy(deep=True)
    readers_copy.columns = ['借书号', '姓名', '性别', '单位', '借书权限', '借书额度']
    
    books_copy = books_df.copy(deep=True)
    books_copy.columns = ['ISBN', '书籍名称', '作者', '出版社', '出版日期', '页数', '价格', '主题', '馆藏本数', '索书号', '内容简介', '书籍位置']
    
    with pd.ExcelWriter(LIBRARY_FILE) as writer:
        readers_copy.to_excel(writer, sheet_name='读者', index=False)
        books_copy.to_excel(writer, sheet_name='书籍', index=False)

def save_history(history_df):
    history_copy = history_df.copy(deep=True)
    history_copy.columns = ['时间', '单位', '姓名', '借书号', '动作', 'ISBN', '书名', '书籍位置', '还书期限']
    with pd.ExcelWriter(HISTORY_FILE) as writer:
        history_copy.to_excel(writer, sheet_name='借阅记录', index=False)

def _sanitize_dict(d):
    import math
    result = {}
    for k, v in d.items():
        if isinstance(v, (np.int32, np.int64, np.integer)):
            result[k] = int(v)
        elif isinstance(v, (np.float32, np.float64, np.floating)):
            if math.isnan(v):
                result[k] = None
            elif v.is_integer():
                result[k] = int(v)
            else:
                result[k] = float(v)
        elif v is None or (isinstance(v, float) and math.isnan(v)):
            result[k] = None
        elif isinstance(v, float) and v.is_integer():
            result[k] = int(v)
        elif isinstance(v, (pd.Timestamp, pd.Timedelta)):
            result[k] = str(v)
        else:
            result[k] = v
    return result

def get_reader_by_id(reader_id):
    readers_df = load_readers()
    if reader_id not in readers_df['reader_id'].values:
        return None
    return _sanitize_dict(readers_df[readers_df['reader_id'] == reader_id].iloc[0].to_dict())

def get_book_by_isbn(isbn):
    books_df = load_books()
    if isbn not in books_df['isbn'].values:
        return None
    return _sanitize_dict(books_df[books_df['isbn'] == isbn].iloc[0].to_dict())

def search_books(keyword):
    books_df = load_books()
    if keyword:
        mask = (
            books_df['isbn'].astype(str).str.contains(keyword, case=False, na=False) |
            books_df['title'].astype(str).str.contains(keyword, case=False, na=False) |
            books_df['author'].astype(str).str.contains(keyword, case=False, na=False)
        )
        result = books_df[mask]
    else:
        result = books_df
    books_list = [_sanitize_dict(row) for row in result.to_dict('records')]
    for book in books_list:
        book['available'] = get_book_available(book['isbn'])
    return books_list

def search_readers(keyword):
    readers_df = load_readers()
    if keyword:
        mask = (
            readers_df['reader_id'].astype(str).str.contains(keyword, case=False, na=False) |
            readers_df['name'].astype(str).str.contains(keyword, case=False, na=False)
        )
        result = readers_df[mask]
    else:
        result = readers_df
    return [_sanitize_dict(row) for row in result.to_dict('records')]

def add_book(book_data):
    books_df = load_books()
    new_book = pd.DataFrame([book_data])
    books_df = pd.concat([books_df, new_book], ignore_index=True)
    save_books(books_df)
    return True

def add_reader(reader_data):
    readers_df = load_readers()
    new_reader = pd.DataFrame([reader_data])
    readers_df = pd.concat([readers_df, new_reader], ignore_index=True)
    save_readers(readers_df)
    return True

def update_reader_access(reader_id, access):
    readers_df = load_readers()
    idx = readers_df[readers_df['reader_id'] == reader_id].index
    if len(idx) > 0:
        readers_df.loc[idx[0], 'access'] = access
        save_readers(readers_df)
        return True
    return False

def get_book_available(isbn):
    books_df = load_books()
    history_df = load_history()
    
    book = books_df[books_df['isbn'] == isbn]
    if book.empty:
        return 0
    
    total = book.iloc[0]['total_number']
    book_history = history_df[history_df['isbn'] == isbn].copy()
    book_history = book_history.sort_values('date_time')
    
    action_dic = {"借书": -1, "还书": 1, "丢书": 1}
    result = total
    for action in book_history['action']:
        result += action_dic.get(action, 0)
    return result

def get_reader_unreturned(reader_id):
    history_df = load_history()
    reader_history = history_df[history_df['reader_id'] == reader_id].copy()
    reader_history = reader_history.sort_values('date_time')
    
    index_list = []
    groups = reader_history.groupby('isbn')
    for _, group in groups:
        queue = deque([])
        for i in group.index:
            if group.loc[i, 'action'] == '借书':
                queue.append(i)
            else:
                if queue:
                    queue.popleft()
        index_list += queue
    
    return reader_history.loc[index_list] if index_list else pd.DataFrame()

def get_reader_due(reader_id, student_days=15, teacher_days=30):
    unreturned = get_reader_unreturned(reader_id)
    if unreturned.empty:
        return pd.DataFrame()
    
    reader = get_reader_by_id(reader_id)
    if not reader:
        return pd.DataFrame()
    
    if reader['unit'] in ['教师', '老师']:
        return_days = teacher_days
    else:
        return_days = student_days
    
    unreturned['return_day_obj'] = unreturned['return_day'].apply(lambda day: pd.Timedelta(str(day) + ' days'))
    unreturned['return_date'] = unreturned['date_time'] + unreturned['return_day_obj']
    
    return unreturned[unreturned['return_date'] < datetime.now()]

def check_out(reader_id, isbn):
    accounts = get_accounts()
    student_days = accounts['student_days']
    teacher_days = accounts['teacher_days']
    
    reader = get_reader_by_id(reader_id)
    if not reader:
        return False, '读者不存在'
    
    if reader['access'] != '开通':
        return False, '读者没有开通借书权限'
    
    unreturned = get_reader_unreturned(reader_id)
    if len(unreturned) >= reader['quota']:
        return False, '读者借阅书目数量超过借书额度'
    
    due = get_reader_due(reader_id, student_days, teacher_days)
    if len(due) > 0:
        return False, '读者有过期书籍，请还书后再借'
    
    book = get_book_by_isbn(isbn)
    if not book:
        return False, '书籍不存在'
    
    available = get_book_available(isbn)
    if available <= 0:
        return False, '该书馆藏本数不足'
    
    if reader['unit'] in ['教师', '老师']:
        return_day = teacher_days
    else:
        return_day = student_days
    
    history_df = load_history()
    record = {
        'date_time': pd.Timestamp(datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        'unit': reader['unit'],
        'reader_name': reader['name'],
        'reader_id': reader['reader_id'],
        'action': '借书',
        'isbn': book['isbn'],
        'title': book['title'],
        'location': book['location'],
        'return_day': return_day
    }
    new_record = pd.DataFrame([record])
    history_df = pd.concat([new_record, history_df], ignore_index=True)
    save_history(history_df)
    
    return True, '借书成功'

def return_book(reader_id, isbn):
    accounts = get_accounts()
    student_days = accounts['student_days']
    teacher_days = accounts['teacher_days']
    
    reader = get_reader_by_id(reader_id)
    if not reader:
        return False, '读者不存在'
    
    unreturned = get_reader_unreturned(reader_id)
    if isbn not in unreturned['isbn'].values:
        return False, '读者未借阅该书籍'
    
    book = get_book_by_isbn(isbn)
    if not book:
        return False, '书籍不存在'
    
    if reader['unit'] in ['教师', '老师']:
        return_day = teacher_days
    else:
        return_day = student_days
    
    history_df = load_history()
    record = {
        'date_time': pd.Timestamp(datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        'unit': reader['unit'],
        'reader_name': reader['name'],
        'reader_id': reader['reader_id'],
        'action': '还书',
        'isbn': book['isbn'],
        'title': book['title'],
        'location': book['location'],
        'return_day': return_day
    }
    new_record = pd.DataFrame([record])
    history_df = pd.concat([new_record, history_df], ignore_index=True)
    save_history(history_df)
    
    return True, '还书成功'

def loose_book(reader_id, isbn):
    accounts = get_accounts()
    student_days = accounts['student_days']
    teacher_days = accounts['teacher_days']
    
    reader = get_reader_by_id(reader_id)
    if not reader:
        return False, '读者不存在'
    
    unreturned = get_reader_unreturned(reader_id)
    if isbn not in unreturned['isbn'].values:
        return False, '读者未借阅该书籍'
    
    book = get_book_by_isbn(isbn)
    if not book:
        return False, '书籍不存在'
    
    books_df = load_books()
    idx = books_df[books_df['isbn'] == isbn].index
    if len(idx) > 0:
        books_df.loc[idx[0], 'total_number'] -= 1
        save_books(books_df)
    
    if reader['unit'] in ['教师', '老师']:
        return_day = teacher_days
    else:
        return_day = student_days
    
    history_df = load_history()
    record = {
        'date_time': pd.Timestamp(datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        'unit': reader['unit'],
        'reader_name': reader['name'],
        'reader_id': reader['reader_id'],
        'action': '丢书',
        'isbn': book['isbn'],
        'title': book['title'],
        'location': book['location'],
        'return_day': return_day
    }
    new_record = pd.DataFrame([record])
    history_df = pd.concat([new_record, history_df], ignore_index=True)
    save_history(history_df)
    
    update_reader_access(reader_id, '丢书')
    
    return True, '丢书登记成功'

def get_statistics():
    accounts = get_accounts()
    readers_df = load_readers()
    books_df = load_books()
    history_df = load_history()
    
    book_number_unique = len(books_df)
    book_number = books_df['total_number'].sum() if not books_df.empty else 0
    reader_number = len(readers_df)
    
    total_available = 0
    for isbn in books_df['isbn']:
        total_available += get_book_available(isbn)
    total_borrowed = book_number - total_available
    
    today = pd.Timestamp(datetime.today().date())
    today_records = history_df[history_df['date_time'] >= today]
    today_borrowed = len(today_records[today_records['action'] == '借书'])
    today_returned = len(today_records[today_records['action'] == '还书'])
    
    popular_books = pd.DataFrame()
    if not history_df.empty:
        borrow_records = history_df[history_df['action'] == '借书']
        if not borrow_records.empty:
            popular_books = (borrow_records.groupby(['isbn', 'title', 'location'])['reader_id']
                           .count()
                           .sort_values(ascending=False)
                           .reset_index())
            popular_books.columns = ['isbn', 'title', 'location', 'borrow_count']
    
    top_readers = pd.DataFrame()
    if not history_df.empty:
        borrow_records = history_df[history_df['action'] == '借书']
        if not borrow_records.empty:
            top_readers = (borrow_records.groupby(['reader_id', 'reader_name', 'unit'])['isbn']
                          .count()
                          .sort_values(ascending=False)
                          .reset_index())
            top_readers.columns = ['reader_id', 'reader_name', 'unit', 'borrow_count']
    
    due_readers = []
    for reader_id in readers_df['reader_id']:
        due = get_reader_due(reader_id, accounts['student_days'], accounts['teacher_days'])
        if not due.empty:
            for _, row in due.iterrows():
                due_readers.append({
                    'reader_id': reader_id,
                    'reader_name': row['reader_name'],
                    'unit': row['unit'],
                    'isbn': row['isbn'],
                    'title': row['title'],
                    'borrow_date': row['date_time'].strftime('%Y-%m-%d %H:%M:%S') if pd.notna(row['date_time']) else '',
                    'due_date': row['return_date'].strftime('%Y-%m-%d %H:%M:%S') if pd.notna(row.get('return_date')) else ''
                })
    
    borrow_trend = []
    if not history_df.empty:
        history_df['date'] = history_df['date_time'].dt.date
        borrow_records = history_df[history_df['action'] == '借书']
        if not borrow_records.empty:
            trend = borrow_records.groupby('date').size().sort_index()
            for date, count in trend.items():
                borrow_trend.append({
                    'date': str(date),
                    'count': count
                })
    
    return {
        'book_number_unique': book_number_unique,
        'book_number': int(book_number),
        'reader_number': reader_number,
        'total_borrowed': int(total_borrowed),
        'total_available': int(total_available),
        'today_borrowed': int(today_borrowed),
        'today_returned': int(today_returned),
        'popular_books': [_sanitize_dict(row) for row in popular_books.to_dict('records')] if not popular_books.empty else [],
        'top_readers': [_sanitize_dict(row) for row in top_readers.to_dict('records')] if not top_readers.empty else [],
        'due_readers': due_readers,
        'borrow_trend': borrow_trend,
        'student_days': int(accounts['student_days']),
        'teacher_days': int(accounts['teacher_days']),
        'institution': accounts['institution']
    }

ensure_data_dir()
init_accounts()
init_library_data()
init_history_data()
