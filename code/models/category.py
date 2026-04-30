# -*- coding: utf-8 -*-
import pandas as pd

class Category:
    def __init__(self, category_info):
        self.category_id = str(category_info["category_id"])
        self.category_name = category_info["category_name"]
        self.description = category_info["description"]
        self.parent_id = str(category_info.get("parent_id", ""))
    
    def to_dict(self):
        return {
            "category_id": self.category_id,
            "category_name": self.category_name,
            "description": self.description,
            "parent_id": self.parent_id
        }
    
    def is_valid(self):
        return self.category_id and self.category_name
