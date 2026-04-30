# -*- coding: utf-8 -*-
import pandas as pd
from colorama import Fore
from utils.helpers import input_request, input_confirm, print_df
from utils.config import BORDER2, CATEGORIES_DISPLAY

class CategoryManager:
    def __init__(self, data_manager):
        self.data_manager = data_manager
    
    def show_categories(self):
        categories = self.data_manager.get_categories()
        if categories.empty:
            print(Fore.YELLOW + "【暂无分类数据】")
            return
        
        display = categories.copy()
        display.columns = CATEGORIES_DISPLAY
        display.index = range(1, len(display) + 1)
        display.index.name = "序号"
        print(display)
    
    def show_category_stats(self):
        stats = self.data_manager.get_books_stats_by_category()
        if stats.empty:
            print(Fore.YELLOW + "【暂无统计数据】")
            return
        
        display = stats.copy()
        display.columns = ["分类ID", "分类名称", "图书种数", "总册数"]
        display.index = range(1, len(display) + 1)
        display.index.name = "序号"
        print(display)
    
    def add_category(self):
        print(BORDER2)
        print(Fore.YELLOW + "【添加图书分类】")
        print(BORDER2)
        
        category_id = input_request("请输入分类ID（如001），退出请按【0】：")
        if category_id == "0":
            return
        
        category = self.data_manager.get_category_by_id(category_id)
        if category:
            print(Fore.RED + f"【分类ID {category_id} 已存在】")
            return
        
        category_name = input_request("请输入分类名称：")
        description = input("请输入分类描述（可空）：")
        parent_id = input("请输入父分类ID（可空）：")
        
        category_data = {
            "category_id": category_id,
            "category_name": category_name,
            "description": description,
            "parent_id": parent_id
        }
        
        success, msg = self.data_manager.add_category(category_data)
        if success:
            print(Fore.GREEN + f"【{msg}】")
        else:
            print(Fore.RED + f"【{msg}】")
    
    def edit_category(self):
        print(BORDER2)
        print(Fore.YELLOW + "【编辑图书分类】")
        print(BORDER2)
        
        self.show_categories()
        print(BORDER2)
        
        category_id = input_request("请输入要编辑的分类ID，退出请按【0】：")
        if category_id == "0":
            return
        
        category = self.data_manager.get_category_by_id(category_id)
        if not category:
            print(Fore.RED + "【分类不存在】")
            return
        
        print(f"\n当前分类信息：")
        print(f"分类ID：{category.category_id}")
        print(f"分类名称：{category.category_name}")
        print(f"描述：{category.description}")
        print(f"父分类ID：{category.parent_id}")
        print(BORDER2)
        
        new_name = input(f"请输入新的分类名称（当前：{category.category_name}，回车保持不变）：")
        new_desc = input(f"请输入新的描述（当前：{category.description}，回车保持不变）：")
        new_parent = input(f"请输入新的父分类ID（当前：{category.parent_id}，回车保持不变）：")
        
        update_data = {}
        if new_name:
            update_data["category_name"] = new_name
        if new_desc:
            update_data["description"] = new_desc
        if new_parent:
            update_data["parent_id"] = new_parent
        
        if not update_data:
            print(Fore.YELLOW + "【未做任何修改】")
            return
        
        success, msg = self.data_manager.update_category(category_id, update_data)
        if success:
            print(Fore.GREEN + f"【{msg}】")
        else:
            print(Fore.RED + f"【{msg}】")
    
    def delete_category(self):
        print(BORDER2)
        print(Fore.YELLOW + "【删除图书分类】")
        print(BORDER2)
        
        self.show_categories()
        print(BORDER2)
        
        category_id = input_request("请输入要删除的分类ID，退出请按【0】：")
        if category_id == "0":
            return
        
        category = self.data_manager.get_category_by_id(category_id)
        if not category:
            print(Fore.RED + "【分类不存在】")
            return
        
        books_in_category = self.data_manager.get_books_by_category(category_id)
        if not books_in_category.empty:
            print(Fore.RED + f"【该分类下有{len(books_in_category)}本图书，请先移除分类再删除】")
            return
        
        confirm = input_confirm(f"确认删除分类【{category.category_name}】？", ["1", "0"])
        if confirm == "1":
            success, msg = self.data_manager.delete_category(category_id)
            if success:
                print(Fore.GREEN + f"【{msg}】")
            else:
                print(Fore.RED + f"【{msg}】")
    
    def assign_category_to_book(self):
        print(BORDER2)
        print(Fore.YELLOW + "【为图书分配分类】")
        print(BORDER2)
        
        self.show_categories()
        print(BORDER2)
        
        isbn = input_request("请输入图书ISBN，退出请按【0】：")
        if isbn == "0":
            return
        
        book = self.data_manager.get_book_by_isbn(isbn)
        if not book:
            print(Fore.RED + "【图书不存在】")
            return
        
        print(f"\n当前图书信息：")
        book.print_info(limit=0)
        print(BORDER2)
        
        category_id = input_request("请输入分类ID，设置为未分类请直接回车，退出请按【0】：")
        if category_id == "0":
            return
        
        if category_id and not self.data_manager.get_category_by_id(category_id):
            print(Fore.RED + "【分类不存在】")
            return
        
        success, msg = self.data_manager.update_book_category(isbn, category_id)
        if success:
            category_name = self.data_manager.get_category_name(category_id) if category_id else "未分类"
            print(Fore.GREEN + f"【图书分类已更新为：{category_name}】")
        else:
            print(Fore.RED + f"【{msg}】")
    
    def query_books_by_category(self):
        print(BORDER2)
        print(Fore.YELLOW + "【按分类查询图书】")
        print(BORDER2)
        
        self.show_categories()
        print(BORDER2)
        
        category_id = input_request("请输入分类ID，查询所有图书请直接回车，退出请按【0】：")
        if category_id == "0":
            return
        
        if category_id:
            books = self.data_manager.get_books_by_category(category_id)
            category_name = self.data_manager.get_category_name(category_id)
        else:
            books = self.data_manager.get_books()
            category_name = "所有图书"
        
        print(Fore.GREEN + f"\n【{category_name}】下的图书：")
        
        if books.empty:
            print(Fore.YELLOW + "【暂无图书】")
            return
        
        display = books[["isbn", "title", "author", "publisher", "total_number", "location"]].copy()
        display.columns = ["ISBN", "书名", "作者", "出版社", "馆藏册数", "位置"]
        display.index = range(1, len(display) + 1)
        display.index.name = "序号"
        print(display)
    
    def category_menu(self):
        while True:
            print(BORDER2)
            print(Fore.GREEN + "【图书分类管理】")
            print(BORDER2)
            print("[1] 查看所有分类")
            print("[2] 查看分类统计")
            print("[3] 添加分类")
            print("[4] 编辑分类")
            print("[5] 删除分类")
            print("[6] 为图书分配分类")
            print("[7] 按分类查询图书")
            print("[0] 返回上一级")
            print(BORDER2)
            
            choice = input_request("请选择：")
            
            if choice == "0":
                break
            elif choice == "1":
                self.show_categories()
            elif choice == "2":
                self.show_category_stats()
            elif choice == "3":
                self.add_category()
            elif choice == "4":
                self.edit_category()
            elif choice == "5":
                self.delete_category()
            elif choice == "6":
                self.assign_category_to_book()
            elif choice == "7":
                self.query_books_by_category()
            else:
                print(Fore.RED + "【无效选择】")
