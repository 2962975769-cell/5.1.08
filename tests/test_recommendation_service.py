#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单元测试：推荐算法
"""

import unittest
from pathlib import Path
import sys
from datetime import datetime

project_root = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(project_root))

from core.logger import setup_logger
from database.models import ClothingItem
from services.recommendation_service import (
    RecommendationService,
    RecommendedOutfit,
    OutfitScore,
    SceneType
)
from config import config


class TestRecommendationService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup_logger(log_to_file=False)
    
    def setUp(self):
        self.service = RecommendationService()
        self.service.initialize()
    
    def tearDown(self):
        self.service.shutdown()
    
    def _create_test_item(
        self,
        category: str,
        sub_category: str,
        color: str,
        thickness: int = 3,
        usage_count: int = 0,
        last_worn_days_ago: int = None
    ) -> ClothingItem:
        last_worn_date = None
        if last_worn_days_ago is not None:
            from datetime import timedelta
            last_worn_date = datetime.now() - timedelta(days=last_worn_days_ago)
        
        return ClothingItem(
            id=1,
            name=f"测试{category}",
            category=category,
            sub_category=sub_category,
            color=color,
            brand="测试品牌",
            purchase_date=datetime.now(),
            price=100.0,
            image_path="",
            season="四季",
            thickness=thickness,
            usage_count=usage_count,
            last_worn_date=last_worn_date,
            tags=[],
            notes=""
        )
    
    def test_service_initialization(self):
        self.assertTrue(self.service.is_initialized())
    
    def test_get_ideal_thickness_hot(self):
        thickness = self.service._get_ideal_thickness(30.0)
        self.assertEqual(thickness, 1)
    
    def test_get_ideal_thickness_warm(self):
        thickness = self.service._get_ideal_thickness(20.0)
        self.assertEqual(thickness, 2)
    
    def test_get_ideal_thickness_cool(self):
        thickness = self.service._get_ideal_thickness(12.0)
        self.assertEqual(thickness, 3)
    
    def test_get_ideal_thickness_cold(self):
        thickness = self.service._get_ideal_thickness(-5.0)
        self.assertEqual(thickness, 4)
    
    def test_get_ideal_thickness_freeze(self):
        thickness = self.service._get_ideal_thickness(-20.0)
        self.assertEqual(thickness, 5)
    
    def test_check_season_match_all_season(self):
        result = self.service._check_season_match("四季", "hot")
        self.assertTrue(result)
    
    def test_check_season_match_summer_in_hot(self):
        result = self.service._check_season_match("夏季", "hot")
        self.assertTrue(result)
    
    def test_check_season_match_winter_in_hot(self):
        result = self.service._check_season_match("冬季", "hot")
        self.assertFalse(result)
    
    def test_check_color_match_same_color(self):
        result = self.service._check_color_match("黑色", "黑色")
        self.assertTrue(result)
    
    def test_check_color_match_compatible(self):
        result = self.service._check_color_match("黑色", "白色")
        self.assertTrue(result)
    
    def test_check_color_match_incompatible(self):
        result = self.service._check_color_match("紫色", "橙色")
        self.assertFalse(result)
    
    def test_calculate_usage_score_unused(self):
        item = self._create_test_item("top", "衬衫", "白色", usage_count=0)
        score = self.service._calculate_usage_score([item])
        self.assertEqual(score, 1.0)
    
    def test_calculate_usage_score_few_uses(self):
        item = self._create_test_item("top", "衬衫", "白色", usage_count=3)
        score = self.service._calculate_usage_score([item])
        self.assertGreater(score, 0.5)
        self.assertLess(score, 1.0)
    
    def test_calculate_usage_score_many_uses(self):
        item = self._create_test_item("top", "衬衫", "白色", usage_count=20)
        score = self.service._calculate_usage_score([item])
        self.assertLess(score, 0.5)
    
    def test_calculate_recency_score_never_worn(self):
        item = self._create_test_item("top", "衬衫", "白色", last_worn_days_ago=None)
        score = self.service._calculate_recency_score([item])
        self.assertEqual(score, 1.0)
    
    def test_calculate_recency_score_long_ago(self):
        item = self._create_test_item("top", "衬衫", "白色", last_worn_days_ago=14)
        score = self.service._calculate_recency_score([item])
        self.assertEqual(score, 1.0)
    
    def test_calculate_recency_score_recent(self):
        item = self._create_test_item("top", "衬衫", "白色", last_worn_days_ago=1)
        score = self.service._calculate_recency_score([item])
        self.assertLess(score, 0.5)
    
    def test_generate_recommendations_no_items(self):
        weather_data = {
            "temperature": {"current": 20.0, "category": "warm"},
            "weather": {"id": 800}
        }
        
        result = self.service.generate_recommendations(
            items=[],
            scene="casual",
            weather_data=weather_data,
            num_recommendations=3
        )
        
        self.assertFalse(result.success)
    
    def test_generate_recommendations_invalid_scene(self):
        item = self._create_test_item("top", "衬衫", "白色")
        
        weather_data = {
            "temperature": {"current": 20.0, "category": "warm"},
            "weather": {"id": 800}
        }
        
        result = self.service.generate_recommendations(
            items=[item],
            scene="invalid_scene",
            weather_data=weather_data,
            num_recommendations=3
        )
        
        self.assertFalse(result.success)
    
    def test_generate_recommendations_basic(self):
        items = [
            self._create_test_item("top", "衬衫", "白色", thickness=2),
            self._create_test_item("bottom", "牛仔裤", "蓝色", thickness=2),
            self._create_test_item("shoes", "运动鞋", "白色", thickness=2)
        ]
        
        weather_data = {
            "temperature": {"current": 22.0, "category": "warm"},
            "weather": {"id": 800}
        }
        
        result = self.service.generate_recommendations(
            items=items,
            scene="casual",
            weather_data=weather_data,
            num_recommendations=3
        )
        
        self.assertTrue(result.success)
        recommendations = result.data
        self.assertGreater(len(recommendations), 0)
        
        for rec in recommendations:
            self.assertIsNotNone(rec.scores)
            self.assertIsNotNone(rec.recommendation_reason)
    
    def test_calculate_scene_score_business(self):
        outfit = RecommendedOutfit(
            top=self._create_test_item("top", "衬衫", "白色"),
            bottom=self._create_test_item("bottom", "西裤", "黑色"),
            shoes=self._create_test_item("shoes", "皮鞋", "黑色")
        )
        
        scene_config = {
            "weight": {
                "top": ["衬衫"],
                "bottom": ["西裤"],
                "shoes": ["皮鞋"],
                "colors": ["黑色", "白色"]
            }
        }
        
        score = self.service._calculate_scene_score(outfit, scene_config)
        self.assertGreater(score, 0.7)
    
    def test_calculate_temperature_score(self):
        items = [
            self._create_test_item("top", "衬衫", "白色", thickness=1),
            self._create_test_item("bottom", "牛仔裤", "蓝色", thickness=1)
        ]
        
        score = self.service._calculate_temperature_score(
            items=items,
            temperature=28.0,
            temp_category="hot",
            is_raining=False
        )
        
        self.assertGreater(score, 0.5)
    
    def test_calculate_color_score_good(self):
        outfit = RecommendedOutfit(
            top=self._create_test_item("top", "衬衫", "白色"),
            bottom=self._create_test_item("bottom", "牛仔裤", "蓝色"),
            shoes=self._create_test_item("shoes", "皮鞋", "黑色")
        )
        
        score = self.service._calculate_color_score(outfit)
        self.assertGreater(score, 0.0)
    
    def test_calculate_color_score_monochrome(self):
        outfit = RecommendedOutfit(
            top=self._create_test_item("top", "衬衫", "黑色"),
            bottom=self._create_test_item("bottom", "西裤", "黑色"),
            shoes=self._create_test_item("shoes", "皮鞋", "黑色")
        )
        
        score = self.service._calculate_color_score(outfit)
        self.assertGreater(score, 0.0)
    
    def test_validate_outfit_empty(self):
        outfit = RecommendedOutfit()
        valid, issues = self.service.validate_outfit(outfit)
        
        self.assertFalse(valid)
        self.assertGreater(len(issues), 0)
    
    def test_validate_outfit_valid(self):
        outfit = RecommendedOutfit(
            top=self._create_test_item("top", "衬衫", "白色"),
            bottom=self._create_test_item("bottom", "牛仔裤", "蓝色")
        )
        
        valid, issues = self.service.validate_outfit(outfit)
        self.assertTrue(valid)
    
    def test_get_outfit_details(self):
        item = self._create_test_item("top", "衬衫", "白色")
        item.id = 123
        
        outfit = RecommendedOutfit(
            top=item,
            scene="casual"
        )
        outfit.scores = OutfitScore(
            scene_match=0.8,
            temperature_match=0.7,
            color_match=0.9,
            usage_frequency=0.5,
            last_worn=0.6,
            total_score=0.74
        )
        outfit.recommendation_reason = "测试推荐理由"
        
        details = self.service.get_outfit_details(outfit)
        
        self.assertEqual(details["top"]["id"], 123)
        self.assertEqual(details["top"]["name"], "测试top")
        self.assertEqual(details["scene"], "casual")
        self.assertGreater(details["score"], 0.0)
        self.assertEqual(details["reason"], "测试推荐理由")


if __name__ == "__main__":
    unittest.main(verbosity=2)
