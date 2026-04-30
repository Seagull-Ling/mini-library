import pandas as pd
import sqlite3
import os
import shutil

OLD_DIR = os.path.join(os.path.dirname(__file__), 'code')
NEW_DIR = os.path.join(os.path.dirname(__file__), 'data')

def ensure_new_dir():
    if not os.path.exists(NEW_DIR):
        os.makedirs(NEW_DIR)

def migrate_accounts():
    old_db = os.path.join(OLD_DIR, 'library.db')
    new_file = os.path.join(NEW_DIR, '账号信息.xlsx')
    
    if os.path.exists(new_file):
        print('账号信息文件已存在，跳过迁移')
        return
    
    if os.path.exists(old_db):
        conn = sqlite3.connect(old_db)
        try:
            df = pd.read_sql('SELECT * FROM Meta', conn)
            if not df.empty:
                with pd.ExcelWriter(new_file) as writer:
                    df.to_excel(writer, sheet_name='账号', index=False)
                print('账号信息已从SQLite迁移到Excel')
            else:
                print('SQLite中没有账号数据，使用默认值')
        except Exception as e:
            print(f'迁移账号信息出错: {e}')
        finally:
            conn.close()
    else:
        print('未找到旧的SQLite数据库，使用默认账号设置')

def migrate_library():
    old_file = os.path.join(OLD_DIR, '图书馆信息.xlsx')
    new_file = os.path.join(NEW_DIR, '图书馆信息.xlsx')
    
    if os.path.exists(new_file):
        print('图书馆信息文件已存在，跳过迁移')
        return
    
    if os.path.exists(old_file):
        shutil.copy2(old_file, new_file)
        print('图书馆信息已迁移')
    else:
        print('未找到旧的图书馆信息文件，将创建新文件')

def migrate_history():
    old_file = os.path.join(OLD_DIR, '借阅记录.xlsx')
    new_file = os.path.join(NEW_DIR, '借阅记录.xlsx')
    
    if os.path.exists(new_file):
        print('借阅记录文件已存在，跳过迁移')
        return
    
    if os.path.exists(old_file):
        shutil.copy2(old_file, new_file)
        print('借阅记录已迁移')
    else:
        print('未找到旧的借阅记录文件，将创建新文件')

def verify_migration():
    print('\n=== 验证迁移结果 ===')
    
    account_file = os.path.join(NEW_DIR, '账号信息.xlsx')
    library_file = os.path.join(NEW_DIR, '图书馆信息.xlsx')
    history_file = os.path.join(NEW_DIR, '借阅记录.xlsx')
    
    if os.path.exists(account_file):
        df = pd.read_excel(account_file, sheet_name='账号')
        print(f'账号信息: {len(df)} 条记录')
        print(df)
    
    if os.path.exists(library_file):
        xls = pd.ExcelFile(library_file)
        print(f'\n图书馆信息 - Sheets: {xls.sheet_names}')
        for sheet in xls.sheet_names:
            df = pd.read_excel(xls, sheet_name=sheet)
            print(f'  - {sheet}: {len(df)} 条记录')
    
    if os.path.exists(history_file):
        df = pd.read_excel(history_file, sheet_name='借阅记录')
        print(f'\n借阅记录: {len(df)} 条记录')

if __name__ == '__main__':
    print('=== 开始数据迁移 ===\n')
    ensure_new_dir()
    migrate_accounts()
    migrate_library()
    migrate_history()
    verify_migration()
    print('\n=== 迁移完成 ===')
