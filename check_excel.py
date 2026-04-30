import pandas as pd
import sqlite3

print('=== 图书馆信息.xlsx ===')
xls = pd.ExcelFile('d:/TREA/mini-library/code/图书馆信息.xlsx')
print('Sheet names:', xls.sheet_names)

for sheet in xls.sheet_names:
    df = pd.read_excel(xls, sheet_name=sheet)
    print(f'\n--- {sheet} ---')
    print('Columns:', df.columns.tolist())
    print('Shape:', df.shape)
    print(df.head())

print('\n\n=== 借阅记录.xlsx ===')
xls2 = pd.ExcelFile('d:/TREA/mini-library/code/借阅记录.xlsx')
print('Sheet names:', xls2.sheet_names)

for sheet in xls2.sheet_names:
    df = pd.read_excel(xls2, sheet_name=sheet)
    print(f'\n--- {sheet} ---')
    print('Columns:', df.columns.tolist())
    print('Shape:', df.shape)
    print(df.head())

print('\n\n=== library.db ===')
conn = sqlite3.connect('d:/TREA/mini-library/code/library.db')
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print('Tables:', [t[0] for t in tables])

for table in tables:
    table_name = table[0]
    print(f'\n--- {table_name} ---')
    df = pd.read_sql(f"SELECT * FROM {table_name}", conn)
    print('Columns:', df.columns.tolist())
    print('Shape:', df.shape)
    print(df)

conn.close()
