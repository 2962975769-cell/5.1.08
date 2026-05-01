# 智能个人衣橱管理与穿搭推荐系统配置文件
import os
from pathlib import Path

class Config:
    def __init__(self):
        self.base_dir = Path(__file__).parent.absolute()
        
        self.data_dir = self.base_dir / "data"
        self.images_dir = self.data_dir / "images"
        self.db_path = self.data_dir / "wardrobe.db"
        
        self.assets_dir = self.base_dir / "assets"
        
        self._init_directories()
    
    def _init_directories(self):
        for directory in [self.data_dir, self.images_dir, self.assets_dir]:
            directory.mkdir(parents=True, exist_ok=True)
    
    WEATHER_API_KEY = "YOUR_API_KEY_HERE"
    WEATHER_API_URL = "http://api.openweathermap.org/data/2.5/weather"
    WEATHER_API_UNITS = "metric"
    
    IMAGE_PROCESSING = {
        "resize_width": 400,
        "resize_height": 500,
        "bg_threshold": 240,
        "margin": 10
    }
    
    CLOTHING_CATEGORIES = {
        "top": ["T恤", "衬衫", "卫衣", "毛衣", "外套", "羽绒服", "西装外套"],
        "bottom": ["牛仔裤", "休闲裤", "西裤", "运动裤", "裙子"],
        "outerwear": ["夹克", "风衣", "大衣", "羽绒服"],
        "shoes": ["运动鞋", "皮鞋", "休闲鞋", "靴子", "凉鞋"],
        "accessories": ["帽子", "围巾", "领带", "腰带", "手表", "包包"]
    }
    
    CLOTHING_COLORS = [
        "黑色", "白色", "灰色", "红色", "蓝色", "绿色",
        "黄色", "橙色", "紫色", "粉色", "棕色", "米色"
    ]
    
    SCENE_TYPES = {
        "business": {
            "name": "商务",
            "weight": {
                "top": ["西装外套", "衬衫"],
                "bottom": ["西裤", "裙子"],
                "shoes": ["皮鞋"],
                "colors": ["黑色", "灰色", "白色", "蓝色", "棕色"]
            }
        },
        "casual": {
            "name": "休闲",
            "weight": {
                "top": ["T恤", "卫衣", "毛衣", "衬衫"],
                "bottom": ["牛仔裤", "休闲裤", "运动裤"],
                "shoes": ["运动鞋", "休闲鞋", "凉鞋"],
                "colors": ["蓝色", "白色", "黑色", "灰色", "红色", "绿色", "黄色"]
            }
        },
        "sports": {
            "name": "运动",
            "weight": {
                "top": ["T恤", "卫衣"],
                "bottom": ["运动裤"],
                "shoes": ["运动鞋"],
                "colors": ["黑色", "白色", "灰色", "红色", "蓝色", "绿色"]
            }
        },
        "date": {
            "name": "约会",
            "weight": {
                "top": ["衬衫", "毛衣", "T恤"],
                "bottom": ["牛仔裤", "休闲裤", "裙子"],
                "shoes": ["皮鞋", "休闲鞋"],
                "colors": ["白色", "蓝色", "粉色", "红色", "米色"]
            }
        },
        "formal": {
            "name": "正式",
            "weight": {
                "top": ["西装外套", "衬衫"],
                "bottom": ["西裤"],
                "shoes": ["皮鞋"],
                "colors": ["黑色", "灰色", "蓝色", "白色"]
            }
        }
    }
    
    TEMPERATURE_RANGES = {
        "hot": (25, 50),
        "warm": (15, 25),
        "cool": (5, 15),
        "cold": (-10, 5)
    }
    
    RECOMMENDATION_WEIGHTS = {
        "scene_match": 0.35,
        "temperature_match": 0.30,
        "color_match": 0.20,
        "usage_frequency": 0.10,
        "last_worn": 0.05
    }
    
    COLOR_PAIRINGS = {
        "黑色": ["白色", "灰色", "红色", "蓝色", "粉色", "米色"],
        "白色": ["黑色", "灰色", "红色", "蓝色", "绿色", "粉色", "黄色"],
        "灰色": ["黑色", "白色", "红色", "蓝色", "绿色", "紫色"],
        "红色": ["黑色", "白色", "灰色", "蓝色", "绿色", "米色"],
        "蓝色": ["白色", "黑色", "灰色", "红色", "黄色", "粉色"],
        "绿色": ["白色", "黑色", "灰色", "红色", "黄色", "米色"],
        "黄色": ["黑色", "白色", "蓝色", "绿色", "灰色"],
        "橙色": ["黑色", "白色", "蓝色", "灰色"],
        "紫色": ["黑色", "白色", "灰色", "粉色"],
        "粉色": ["黑色", "白色", "蓝色", "紫色", "灰色"],
        "棕色": ["黑色", "白色", "米色", "红色"],
        "米色": ["黑色", "白色", "棕色", "红色", "绿色"]
    }

config = Config()
