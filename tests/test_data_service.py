#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单元测试：数据服务
"""

import unittest
from pathlib import Path
import sys
from datetime import datetime

project_root = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(project_root))

from core.logger import setup_logger
from database.models import ClothingItem, Outfit
from services.data_service import DataService, WardrobeStatistics


class TestDataService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup_logger(log_to_file=False)
    
    def setUp(self):
        self.service = DataService()
        self.service.initialize()
    
    def tearDown(self):
        self.service.shutdown()
    
    def _create_test_clothing_item(self, name: str = "测试衣物") -> ClothingItem:
        return ClothingItem(
            name=name,
            category="top",
            sub_category="衬衫",
            color="白色",
            brand="测试品牌",
            purchase_date=datetime.now(),
            price=100.0,
            image_path="",
            season="四季",
            thickness=3,
            tags=["测试"],
            notes="测试备注"
        )
    
    def _create_test_outfit(self, name: str = "测试穿搭") -> Outfit:
        return Outfit(
            name=name,
            scene="casual",
            top_item_id=None,
            bottom_item_id=None,
            outerwear_item_id=None,
            shoes_item_id=None,
            accessories_ids=[],
            rating=3
        )
    
    def test_service_initialization(self):
        self.assertTrue(self.service.is_initialized())
    
    def test_add_clothing_item(self):
        item = self._create_test_clothing_item()
        
        result = self.service.add_clothing_item(item)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.data)
        self.assertGreater(result.data, 0)
        
        item.id = result.data
    
    def test_get_clothing_item(self):
        item = self._create_test_clothing_item()
        add_result = self.service.add_clothing_item(item)
        item_id = add_result.data
        
        result = self.service.get_clothing_item(item_id)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.data)
        self.assertEqual(result.data.name, "测试衣物")
        self.assertEqual(result.data.id, item_id)
    
    def test_get_clothing_item_not_found(self):
        result = self.service.get_clothing_item(999999)
        
        self.assertTrue(result.success)
        self.assertIsNone(result.data)
    
    def test_update_clothing_item(self):
        item = self._create_test_clothing_item()
        add_result = self.service.add_clothing_item(item)
        item_id = add_result.data
        item.id = item_id
        
        item.name = "更新后的名称"
        result = self.service.update_clothing_item(item)
        
        self.assertTrue(result.success)
        
        get_result = self.service.get_clothing_item(item_id)
        self.assertEqual(get_result.data.name, "更新后的名称")
    
    def test_delete_clothing_item(self):
        item = self._create_test_clothing_item()
        add_result = self.service.add_clothing_item(item)
        item_id = add_result.data
        
        result = self.service.delete_clothing_item(item_id)
        
        self.assertTrue(result.success)
        
        get_result = self.service.get_clothing_item(item_id)
        self.assertIsNone(get_result.data)
    
    def test_get_all_clothing_items(self):
        item1 = self._create_test_clothing_item("测试衣物1")
        item2 = self._create_test_clothing_item("测试衣物2")
        
        self.service.add_clothing_item(item1)
        self.service.add_clothing_item(item2)
        
        result = self.service.get_all_clothing_items()
        
        self.assertTrue(result.success)
        self.assertGreaterEqual(len(result.data), 2)
    
    def test_get_all_clothing_items_by_category(self):
        item = self._create_test_clothing_item()
        item.category = "shoes"
        item.sub_category = "运动鞋"
        self.service.add_clothing_item(item)
        
        result = self.service.get_all_clothing_items(category="shoes")
        
        self.assertTrue(result.success)
        for item in result.data:
            self.assertEqual(item.category, "shoes")
    
    def test_get_clothing_by_filters(self):
        item = self._create_test_clothing_item("蓝色衬衫")
        item.color = "蓝色"
        item.category = "top"
        self.service.add_clothing_item(item)
        
        result = self.service.get_clothing_by_filters({
            "category": "top",
            "color": "蓝色"
        })
        
        self.assertTrue(result.success)
    
    def test_increment_usage(self):
        item = self._create_test_clothing_item()
        add_result = self.service.add_clothing_item(item)
        item_id = add_result.data
        
        get_result1 = self.service.get_clothing_item(item_id)
        initial_count = get_result1.data.usage_count
        
        result = self.service.increment_usage(item_id)
        
        self.assertTrue(result.success)
        
        get_result2 = self.service.get_clothing_item(item_id)
        self.assertEqual(get_result2.data.usage_count, initial_count + 1)
    
    def test_get_statistics(self):
        result = self.service.get_statistics()
        
        self.assertTrue(result.success)
        self.assertIsInstance(result.data, WardrobeStatistics)
        
        stats = result.data
        self.assertIsInstance(stats.total_items, int)
        self.assertIsInstance(stats.category_counts, dict)
        self.assertIsInstance(stats.color_counts, dict)
        self.assertIsInstance(stats.average_usage, float)
        self.assertIsInstance(stats.unused_items_count, int)
    
    def test_add_outfit(self):
        outfit = self._create_test_outfit()
        
        result = self.service.add_outfit(outfit)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.data)
        self.assertGreater(result.data, 0)
    
    def test_get_outfit(self):
        outfit = self._create_test_outfit()
        add_result = self.service.add_outfit(outfit)
        outfit_id = add_result.data
        
        result = self.service.get_outfit(outfit_id)
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.data)
        self.assertEqual(result.data.name, "测试穿搭")
    
    def test_get_all_outfits(self):
        outfit1 = self._create_test_outfit("测试穿搭1")
        outfit2 = self._create_test_outfit("测试穿搭2")
        
        self.service.add_outfit(outfit1)
        self.service.add_outfit(outfit2)
        
        result = self.service.get_all_outfits()
        
        self.assertTrue(result.success)
        self.assertGreaterEqual(len(result.data), 2)
    
    def test_update_outfit(self):
        outfit = self._create_test_outfit()
        add_result = self.service.add_outfit(outfit)
        outfit_id = add_result.data
        outfit.id = outfit_id
        
        outfit.name = "更新后的穿搭名称"
        result = self.service.update_outfit(outfit)
        
        self.assertTrue(result.success)
        
        get_result = self.service.get_outfit(outfit_id)
        self.assertEqual(get_result.data.name, "更新后的穿搭名称")
    
    def test_delete_outfit(self):
        outfit = self._create_test_outfit()
        add_result = self.service.add_outfit(outfit)
        outfit_id = add_result.data
        
        result = self.service.delete_outfit(outfit_id)
        
        self.assertTrue(result.success)
        
        get_result = self.service.get_outfit(outfit_id)
        self.assertIsNone(get_result.data)
    
    def test_get_items_by_category(self):
        item1 = self._create_test_clothing_item("测试上衣")
        item1.category = "top"
        self.service.add_clothing_item(item1)
        
        item2 = self._create_test_clothing_item("测试鞋子")
        item2.category = "shoes"
        self.service.add_clothing_item(item2)
        
        result = self.service.get_items_by_category(["top", "shoes"])
        
        self.assertTrue(result.success)
        self.assertIn("top", result.data)
        self.assertIn("shoes", result.data)
    
    def test_search_clothing(self):
        item = self._create_test_clothing_item("特殊搜索测试衣物")
        item.brand = "特殊品牌"
        item.tags = ["特殊标签"]
        self.service.add_clothing_item(item)
        
        result = self.service.search_clothing("特殊")
        
        self.assertTrue(result.success)
        self.assertGreater(len(result.data), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
