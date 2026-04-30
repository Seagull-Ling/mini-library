# -*- coding: utf-8 -*-
import os
import pandas as pd
from collections import deque
from datetime import datetime
from colorama import Fore
from utils.helpers import input_request, input_confirm, validate_isbn
from utils.config import BORDER2, READERS_SCHEMA, BOOKS_SCHEMA, POINTS_CONFIG

class BatchManager:
    def __init__(self, data_manager, points_manager):
        self.data_manager = data_manager
        self.points_manager = points_manager
    
    def import_books_from_excel(self, file_path):
        if not os.path.exists(file_path):
            return [], f"文件不存在：{file_path}"
        
        try:
            df = pd.read_excel(file_path, dtype={"ISBN": str, "馆藏本数": int})
        except Exception as e:
            return [], f"读取文件失败：{str(e)}"
        
        if df.empty:
            return [], "Excel文件中没有数据"
        
        expected_columns = ["ISBN", "书籍名称", "作者", "出版社", "出版日期", "页数", 
                           "价格", "主题", "馆藏本数", "索书号", "内容简介", "书籍位置", "分类ID"]
        
        if len(df.columns) < 12:
            return [], f"Excel列数不足，期望至少12列，实际{len(df.columns)}列"
        
        df.columns = BOOKS_SCHEMA[:len(df.columns)]
        
        success_list = []
        fail_list = []
        
        for idx, row in df.iterrows():
            isbn = str(row["isbn"]) if pd.notna(row["isbn"]) else ""
            
            if not isbn:
                fail_list.append({"row": idx + 1, "reason": "ISBN为空"})
                continue
            
            if not validate_isbn(isbn):
                fail_list.append({"row": idx + 1, "isbn": isbn, "reason": "ISBN格式错误"})
                continue
            
            if isbn in self.data_manager.get_books()["isbn"].values:
                fail_list.append({"row": idx + 1, "isbn": isbn, "reason": "ISBN已存在"})
                continue
            
            book_data = {
                "isbn": isbn,
                "title": str(row.get("title", "")) if pd.notna(row.get("title")) else "",
                "author": str(row.get("author", "")) if pd.notna(row.get("author")) else "",
                "publisher": str(row.get("publisher", "")) if pd.notna(row.get("publisher")) else "",
                "publish_date": row.get("publish_date", "") if pd.notna(row.get("publish_date")) else "",
                "page_number": int(row["page_number"]) if pd.notna(row.get("page_number")) else 0,
                "price": float(row["price"]) if pd.notna(row.get("price")) else 0.0,
                "subject": str(row.get("subject", "")) if pd.notna(row.get("subject")) else "",
                "total_number": int(row["total_number"]) if pd.notna(row.get("total_number")) else 1,
                "call_no": str(row.get("call_no", "")) if pd.notna(row.get("call_no")) else "",
                "summary": str(row.get("summary", "")) if pd.notna(row.get("summary")) else "",
                "location": str(row.get("location", "")) if pd.notna(row.get("location")) else "",
                "category_id": str(row.get("category_id", "")) if pd.notna(row.get("category_id")) else ""
            }
            
            success, msg = self.data_manager.add_book(book_data)
            if success:
                success_list.append({"row": idx + 1, "isbn": isbn, "title": book_data["title"]})
            else:
                fail_list.append({"row": idx + 1, "isbn": isbn, "reason": msg})
        
        return success_list, fail_list
    
    def import_readers_from_excel(self, file_path):
        if not os.path.exists(file_path):
            return [], f"文件不存在：{file_path}"
        
        try:
            df = pd.read_excel(file_path, dtype={"借书号": str, "借书额度": int})
        except Exception as e:
            return [], f"读取文件失败：{str(e)}"
        
        if df.empty:
            return [], "Excel文件中没有数据"
        
        if len(df.columns) < 6:
            return [], f"Excel列数不足，期望至少6列，实际{len(df.columns)}列"
        
        df.columns = READERS_SCHEMA[:len(df.columns)]
        
        success_list = []
        fail_list = []
        
        for idx, row in df.iterrows():
            reader_id = str(row["reader_id"]) if pd.notna(row["reader_id"]) else ""
            
            if not reader_id:
                fail_list.append({"row": idx + 1, "reason": "借书号为空"})
                continue
            
            if reader_id in self.data_manager.get_readers()["reader_id"].values:
                fail_list.append({"row": idx + 1, "reader_id": reader_id, "reason": "借书号已存在"})
                continue
            
            reader_data = {
                "reader_id": reader_id,
                "name": str(row.get("name", "")) if pd.notna(row.get("name")) else "",
                "gender": str(row.get("gender", "")) if pd.notna(row.get("gender")) else "",
                "unit": str(row.get("unit", "")) if pd.notna(row.get("unit")) else "",
                "access": str(row.get("access", "开通")) if pd.notna(row.get("access")) else "开通",
                "quota": int(row["quota"]) if pd.notna(row.get("quota")) else 5,
                "points": int(row.get("points", 100)) if pd.notna(row.get("points")) else 100
            }
            
            success, msg = self.data_manager.add_reader(reader_data)
            if success:
                success_list.append({"row": idx + 1, "reader_id": reader_id, "name": reader_data["name"]})
            else:
                fail_list.append({"row": idx + 1, "reader_id": reader_id, "reason": msg})
        
        return success_list, fail_list
    
    def batch_borrow(self, reader_id, isbn_list):
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            return [], "读者不存在"
        
        can_borrow, reason = reader.can_borrow()
        if not can_borrow:
            return [], reason
        
        meta = self.data_manager.get_meta()
        if reader.unit in ["教师", "老师"]:
            return_days = int(meta["teacher_days"])
        else:
            return_days = int(meta["student_days"])
        
        success_list = []
        fail_list = []
        
        for isbn in isbn_list:
            if reader.unreturned_book_number >= reader.quota:
                fail_list.append({"isbn": isbn, "reason": "已达到借书额度上限"})
                continue
            
            book = self.data_manager.get_book_by_isbn(isbn)
            if not book:
                fail_list.append({"isbn": isbn, "reason": "图书不存在"})
                continue
            
            if not book.can_borrow():
                fail_list.append({"isbn": isbn, "reason": "图书库存不足"})
                continue
            
            record_data = {
                "date_time": pd.Timestamp(datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                "unit": reader.unit,
                "reader_name": reader.name,
                "reader_id": reader.reader_id,
                "action": "借书",
                "isbn": book.isbn,
                "title": book.title,
                "location": book.location,
                "return_day": return_days,
                "points_change": POINTS_CONFIG["borrow"]
            }
            
            self.data_manager.add_history_record(record_data)
            self.points_manager.add_borrow_points(reader_id)
            reader.update_data()
            book.update_data()
            
            success_list.append({"isbn": isbn, "title": book.title})
        
        return success_list, fail_list
    
    def batch_return(self, reader_id, isbn_list):
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            return [], "读者不存在"
        
        if reader._unreturned_record.empty:
            return [], "该读者没有未还书籍"
        
        unreturned_isbns = set(reader._unreturned_record["isbn"].values)
        
        meta = self.data_manager.get_meta()
        if reader.unit in ["教师", "老师"]:
            return_days = int(meta["teacher_days"])
        else:
            return_days = int(meta["student_days"])
        
        success_list = []
        fail_list = []
        
        for isbn in isbn_list:
            if isbn not in unreturned_isbns:
                fail_list.append({"isbn": isbn, "reason": "读者未借阅该图书"})
                continue
            
            book = self.data_manager.get_book_by_isbn(isbn)
            if not book:
                fail_list.append({"isbn": isbn, "reason": "图书不存在"})
                continue
            
            borrow_records = reader._unreturned_record[reader._unreturned_record["isbn"] == isbn]
            if borrow_records.empty:
                fail_list.append({"isbn": isbn, "reason": "找不到借书记录"})
                continue
            
            borrow_record = borrow_records.iloc[0]
            checkout_date = borrow_record["date_time"]
            
            from utils.helpers import calculate_overdue_days
            overdue_days = calculate_overdue_days(checkout_date, return_days)
            
            points_change = 0
            if overdue_days > 0:
                points_change = POINTS_CONFIG["overdue_per_day"] * overdue_days
                points_change = max(points_change, -POINTS_CONFIG["max_overdue_deduction"])
                description = f"逾期{overdue_days}天还书"
            else:
                points_change = POINTS_CONFIG["return_on_time"]
                description = "按时还书"
            
            record_data = {
                "date_time": pd.Timestamp(datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
                "unit": reader.unit,
                "reader_name": reader.name,
                "reader_id": reader.reader_id,
                "action": "还书",
                "isbn": book.isbn,
                "title": book.title,
                "location": book.location,
                "return_day": 0,
                "points_change": points_change
            }
            
            self.data_manager.add_history_record(record_data)
            self.data_manager.update_reader_points(
                reader_id, points_change, "还书", description
            )
            reader.update_data()
            book.update_data()
            
            if overdue_days > 0:
                success_list.append({"isbn": isbn, "title": book.title, "overdue": overdue_days, "points": points_change})
            else:
                success_list.append({"isbn": isbn, "title": book.title, "overdue": 0, "points": points_change})
        
        return success_list, fail_list
    
    def batch_update_book_category(self, isbn_list, category_id):
        if category_id and not self.data_manager.get_category_by_id(category_id):
            return [], "分类不存在"
        
        success_list = []
        fail_list = []
        
        for isbn in isbn_list:
            book = self.data_manager.get_book_by_isbn(isbn)
            if not book:
                fail_list.append({"isbn": isbn, "reason": "图书不存在"})
                continue
            
            success, msg = self.data_manager.update_book_category(isbn, category_id)
            if success:
                success_list.append({"isbn": isbn, "title": book.title})
            else:
                fail_list.append({"isbn": isbn, "reason": msg})
        
        return success_list, fail_list
    
    def batch_update_reader_access(self, reader_id_list, access):
        if access not in ["开通", "暂停", "丢书"]:
            return [], "无效的权限值"
        
        success_list = []
        fail_list = []
        
        for reader_id in reader_id_list:
            reader = self.data_manager.get_reader_by_id(reader_id)
            if not reader:
                fail_list.append({"reader_id": reader_id, "reason": "读者不存在"})
                continue
            
            success, msg = self.data_manager.update_reader_access(reader_id, access)
            if success:
                success_list.append({"reader_id": reader_id, "name": reader.name})
            else:
                fail_list.append({"reader_id": reader_id, "reason": msg})
        
        return success_list, fail_list
    
    def batch_menu(self):
        while True:
            print(BORDER2)
            print(Fore.GREEN + "【批量处理功能】")
            print(BORDER2)
            print("[1] 批量导入图书")
            print("[2] 批量导入读者")
            print("[3] 批量借书")
            print("[4] 批量还书")
            print("[5] 批量更新图书分类")
            print("[6] 批量更新读者权限")
            print("[0] 返回上一级")
            print(BORDER2)
            
            choice = input_request("请选择：")
            
            if choice == "0":
                break
            elif choice == "1":
                self.import_books_ui()
            elif choice == "2":
                self.import_readers_ui()
            elif choice == "3":
                self.batch_borrow_ui()
            elif choice == "4":
                self.batch_return_ui()
            elif choice == "5":
                self.batch_update_category_ui()
            elif choice == "6":
                self.batch_update_access_ui()
            else:
                print(Fore.RED + "【无效选择】")
    
    def import_books_ui(self):
        print(BORDER2)
        print(Fore.YELLOW + "【批量导入图书】")
        print(BORDER2)
        print("Excel文件格式要求：")
        print("列：ISBN, 书籍名称, 作者, 出版社, 出版日期, 页数, 价格, 主题, 馆藏本数, 索书号, 内容简介, 书籍位置, 分类ID(可选)")
        print(BORDER2)
        
        file_path = input_request("请输入Excel文件路径（绝对路径），退出请按【0】：")
        if file_path == "0":
            return
        
        if not os.path.isabs(file_path):
            file_path = os.path.join(os.getcwd(), file_path)
        
        print(f"正在导入文件：{file_path}...")
        success, fail = self.import_books_from_excel(file_path)
        
        if isinstance(fail, str):
            print(Fore.RED + f"【导入失败：{fail}】")
            return
        
        print(Fore.GREEN + f"\n导入完成！成功：{len(success)} 条，失败：{len(fail)} 条")
        
        if success:
            print(Fore.GREEN + "\n成功导入的图书：")
            for item in success:
                print(f"  行{item['row']}: {item['isbn']} - {item['title']}")
        
        if fail:
            print(Fore.RED + "\n导入失败的记录：")
            for item in fail:
                isbn = item.get('isbn', 'N/A')
                print(f"  行{item['row']}: ISBN={isbn} - {item['reason']}")
    
    def import_readers_ui(self):
        print(BORDER2)
        print(Fore.YELLOW + "【批量导入读者】")
        print(BORDER2)
        print("Excel文件格式要求：")
        print("列：借书号, 姓名, 性别, 单位, 借书权限, 借书额度, 积分(可选)")
        print(BORDER2)
        
        file_path = input_request("请输入Excel文件路径（绝对路径），退出请按【0】：")
        if file_path == "0":
            return
        
        if not os.path.isabs(file_path):
            file_path = os.path.join(os.getcwd(), file_path)
        
        print(f"正在导入文件：{file_path}...")
        success, fail = self.import_readers_from_excel(file_path)
        
        if isinstance(fail, str):
            print(Fore.RED + f"【导入失败：{fail}】")
            return
        
        print(Fore.GREEN + f"\n导入完成！成功：{len(success)} 条，失败：{len(fail)} 条")
        
        if success:
            print(Fore.GREEN + "\n成功导入的读者：")
            for item in success:
                print(f"  行{item['row']}: {item['reader_id']} - {item['name']}")
        
        if fail:
            print(Fore.RED + "\n导入失败的记录：")
            for item in fail:
                reader_id = item.get('reader_id', 'N/A')
                print(f"  行{item['row']}: 借书号={reader_id} - {item['reason']}")
    
    def batch_borrow_ui(self):
        print(BORDER2)
        print(Fore.YELLOW + "【批量借书】")
        print(BORDER2)
        
        reader_id = input_request("请输入读者借书号，退出请按【0】：")
        if reader_id == "0":
            return
        
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            print(Fore.RED + "【读者不存在】")
            return
        
        print(f"读者：{reader.name}({reader.reader_id})")
        print(f"当前未还：{reader.unreturned_book_number}/{reader.quota}")
        print(BORDER2)
        
        print("请输入图书ISBN，多个ISBN用逗号分隔，例如：9787111123456,9787111123457")
        isbn_input = input_request("ISBN列表：")
        isbn_list = [isbn.strip() for isbn in isbn_input.split(",") if isbn.strip()]
        
        if not isbn_list:
            print(Fore.YELLOW + "【未输入任何ISBN】")
            return
        
        print(f"正在批量借书...")
        success, fail = self.batch_borrow(reader_id, isbn_list)
        
        if isinstance(fail, str):
            print(Fore.RED + f"【批量借书失败：{fail}】")
            return
        
        print(Fore.GREEN + f"\n批量借书完成！成功：{len(success)} 本，失败：{len(fail)} 本")
        
        if success:
            print(Fore.GREEN + "\n成功借出的图书：")
            for item in success:
                print(f"  {item['isbn']} - {item['title']}")
        
        if fail:
            print(Fore.RED + "\n借出失败的图书：")
            for item in fail:
                print(f"  {item['isbn']} - {item['reason']}")
    
    def batch_return_ui(self):
        print(BORDER2)
        print(Fore.YELLOW + "【批量还书】")
        print(BORDER2)
        
        reader_id = input_request("请输入读者借书号，退出请按【0】：")
        if reader_id == "0":
            return
        
        reader = self.data_manager.get_reader_by_id(reader_id)
        if not reader:
            print(Fore.RED + "【读者不存在】")
            return
        
        print(f"读者：{reader.name}({reader.reader_id})")
        
        if reader._unreturned_record.empty:
            print(Fore.YELLOW + "【该读者没有未还书籍】")
            return
        
        print(Fore.GREEN + "\n未还书籍列表：")
        unreturned = reader._unreturned_record[["isbn", "title", "date_time"]].copy()
        unreturned.columns = ["ISBN", "书名", "借书时间"]
        unreturned.index = range(1, len(unreturned) + 1)
        unreturned.index.name = "序号"
        print(unreturned)
        print(BORDER2)
        
        print("请输入图书ISBN，多个ISBN用逗号分隔，全部还书请输入【all】")
        isbn_input = input_request("ISBN列表：")
        
        if isbn_input.lower() == "all":
            isbn_list = list(reader._unreturned_record["isbn"].values)
        else:
            isbn_list = [isbn.strip() for isbn in isbn_input.split(",") if isbn.strip()]
        
        if not isbn_list:
            print(Fore.YELLOW + "【未输入任何ISBN】")
            return
        
        print(f"正在批量还书...")
        success, fail = self.batch_return(reader_id, isbn_list)
        
        if isinstance(fail, str):
            print(Fore.RED + f"【批量还书失败：{fail}】")
            return
        
        print(Fore.GREEN + f"\n批量还书完成！成功：{len(success)} 本，失败：{len(fail)} 本")
        
        if success:
            print(Fore.GREEN + "\n成功归还的图书：")
            for item in success:
                if item['overdue'] > 0:
                    print(f"  {item['isbn']} - {item['title']} (逾期{item['overdue']}天，积分{item['points']})")
                else:
                    print(f"  {item['isbn']} - {item['title']} (按时归还，积分+{item['points']})")
        
        if fail:
            print(Fore.RED + "\n归还失败的图书：")
            for item in fail:
                print(f"  {item['isbn']} - {item['reason']}")
    
    def batch_update_category_ui(self):
        print(BORDER2)
        print(Fore.YELLOW + "【批量更新图书分类】")
        print(BORDER2)
        
        from managers.category_manager import CategoryManager
        cat_manager = CategoryManager(self.data_manager)
        cat_manager.show_categories()
        print(BORDER2)
        
        category_id = input_request("请输入目标分类ID，设为未分类请直接回车，退出请按【0】：")
        if category_id == "0":
            return
        
        if category_id and not self.data_manager.get_category_by_id(category_id):
            print(Fore.RED + "【分类不存在】")
            return
        
        print("请输入图书ISBN，多个ISBN用逗号分隔")
        isbn_input = input_request("ISBN列表：")
        isbn_list = [isbn.strip() for isbn in isbn_input.split(",") if isbn.strip()]
        
        if not isbn_list:
            print(Fore.YELLOW + "【未输入任何ISBN】")
            return
        
        print(f"正在批量更新分类...")
        success, fail = self.batch_update_book_category(isbn_list, category_id)
        
        print(Fore.GREEN + f"\n更新完成！成功：{len(success)} 本，失败：{len(fail)} 本")
        
        if success:
            print(Fore.GREEN + "\n成功更新的图书：")
            for item in success:
                print(f"  {item['isbn']} - {item['title']}")
        
        if fail:
            print(Fore.RED + "\n更新失败的图书：")
            for item in fail:
                print(f"  {item['isbn']} - {item['reason']}")
    
    def batch_update_access_ui(self):
        print(BORDER2)
        print(Fore.YELLOW + "【批量更新读者权限】")
        print(BORDER2)
        
        print("权限选项：[1] 开通, [2] 暂停")
        access_choice = input_request("请选择目标权限，退出请按【0】：")
        
        if access_choice == "0":
            return
        elif access_choice == "1":
            access = "开通"
        elif access_choice == "2":
            access = "暂停"
        else:
            print(Fore.RED + "【无效选择】")
            return
        
        print("请输入读者借书号，多个借书号用逗号分隔")
        reader_input = input_request("借书号列表：")
        reader_list = [rid.strip() for rid in reader_input.split(",") if rid.strip()]
        
        if not reader_list:
            print(Fore.YELLOW + "【未输入任何借书号】")
            return
        
        print(f"正在批量更新权限...")
        success, fail = self.batch_update_reader_access(reader_list, access)
        
        print(Fore.GREEN + f"\n更新完成！成功：{len(success)} 人，失败：{len(fail)} 人")
        
        if success:
            print(Fore.GREEN + "\n成功更新的读者：")
            for item in success:
                print(f"  {item['reader_id']} - {item['name']}")
        
        if fail:
            print(Fore.RED + "\n更新失败的读者：")
            for item in fail:
                print(f"  {item['reader_id']} - {item['reason']}")
