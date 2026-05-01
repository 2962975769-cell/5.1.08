#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
智能个人衣橱管理系统 - 快速测试脚本
"""

import sys
import os
import io
from pathlib import Path

project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

def test_imports():
    print("=" * 60)
    print("测试1: 模块导入测试")
    print("=" * 60)
    
    try:
        from config import config
        print("[OK] 配置模块导入成功")
    except Exception as e:
        print(f"[FAIL] 配置模块导入失败: {e}")
        return False
    
    try:
        from database.models import ClothingItem, Outfit
        print("[OK] 数据模型模块导入成功")
    except Exception as e:
        print(f"[FAIL] 数据模型模块导入失败: {e}")
        return False
    
    try:
        from database.db_manager import DatabaseManager
        print("[OK] 数据库管理模块导入成功")
    except Exception as e:
        print(f"[FAIL] 数据库管理模块导入失败: {e}")
        return False
    
    try:
        from image_processing.clothing_processor import ClothingProcessor
        print("[OK] 图像处理模块导入成功")
    except Exception as e:
        print(f"[FAIL] 图像处理模块导入失败: {e}")
        return False
    
    try:
        from image_processing.color_classifier import ColorClassifier
        print("[OK] 颜色分类模块导入成功")
    except Exception as e:
        print(f"[FAIL] 颜色分类模块导入失败: {e}")
        return False
    
    try:
        from weather.weather_api import WeatherAPI
        print("[OK] 天气API模块导入成功")
    except Exception as e:
        print(f"[FAIL] 天气API模块导入失败: {e}")
        return False
    
    try:
        from recommendation.outfit_recommender import OutfitRecommender, OutfitCandidate
        print("[OK] 推荐算法模块导入成功")
    except Exception as e:
        print(f"[FAIL] 推荐算法模块导入失败: {e}")
        return False
    
    try:
        from gui.main_window import MainWindow
        print("[OK] GUI主窗口模块导入成功")
    except Exception as e:
        print(f"[FAIL] GUI主窗口模块导入失败: {e}")
        return False
    
    print("\n所有模块导入成功！")
    return True

def test_database():
    print("\n" + "=" * 60)
    print("测试2: 数据库功能测试")
    print("=" * 60)
    
    try:
        from database.db_manager import DatabaseManager
        from database.models import ClothingItem, Outfit
        from datetime import datetime
        
        db = DatabaseManager()
        
        item = ClothingItem(
            name="测试白色衬衫",
            category="top",
            sub_category="衬衫",
            color="白色",
            brand="测试品牌",
            purchase_date=datetime.now(),
            price=199.0,
            image_path="",
            season="四季",
            thickness=2,
            tags=["测试", "衬衫"],
            notes="这是一个测试衣物"
        )
        
        item_id = db.add_clothing_item(item)
        print(f"[OK] 添加衣物成功，ID: {item_id}")
        
        retrieved = db.get_clothing_item(item_id)
        if retrieved and retrieved.name == "测试白色衬衫":
            print("[OK] 查询衣物成功")
        else:
            print("[FAIL] 查询衣物失败")
            return False
        
        all_items = db.get_all_clothing_items()
        print(f"[OK] 获取所有衣物成功，共 {len(all_items)} 件")
        
        stats = db.get_statistics()
        print(f"[OK] 统计数据获取成功：")
        print(f"    总件数: {stats['total_items']}")
        print(f"    分类统计: {stats['category_counts']}")
        
        success = db.delete_clothing_item(item_id)
        if success:
            print("[OK] 删除测试衣物成功")
        else:
            print("[!] 删除测试衣物失败（可能已被删除）")
        
        db.close()
        return True
        
    except Exception as e:
        print(f"[FAIL] 数据库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_weather_api():
    print("\n" + "=" * 60)
    print("测试3: 天气API测试")
    print("=" * 60)
    
    try:
        from weather.weather_api import WeatherAPI
        
        weather_api = WeatherAPI()
        
        print("测试北京天气...")
        success, data = weather_api.get_weather_by_city("北京")
        
        if success:
            print(f"[OK] 获取天气成功")
            print(f"    城市: {data.get('city', '未知')}")
            print(f"    温度: {data['temperature']['current']}C")
            print(f"    天气: {data['weather']['description']}")
            print(f"    温度分类: {data['temperature']['category']}")
            print(f"    穿衣建议: {data['clothing_suggestion']['notes']}")
            
            if data.get('is_mock'):
                print("    [提示] 使用模拟数据（API Key未配置）")
            
            return True
        else:
            print("[FAIL] 获取天气失败")
            return False
            
    except Exception as e:
        print(f"[FAIL] 天气API测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_configuration():
    print("\n" + "=" * 60)
    print("测试4: 配置检查")
    print("=" * 60)
    
    try:
        from config import config, Config
        
        print(f"[OK] 数据目录: {config.data_dir}")
        print(f"[OK] 图片目录: {config.images_dir}")
        print(f"[OK] 数据库路径: {config.db_path}")
        
        print(f"[OK] 衣物分类数: {len(config.CLOTHING_CATEGORIES)}")
        print(f"[OK] 颜色列表数: {len(config.CLOTHING_COLORS)}")
        print(f"[OK] 场景类型数: {len(config.SCENE_TYPES)}")
        print(f"[OK] 温度区间数: {len(config.TEMPERATURE_RANGES)}")
        
        print(f"[OK] 推荐权重配置:")
        for factor, weight in config.RECOMMENDATION_WEIGHTS.items():
            print(f"    {factor}: {weight}")
        
        return True
        
    except Exception as e:
        print(f"[FAIL] 配置检查失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("\n" + "=" * 60)
    print("    智能个人衣橱管理系统 - 快速测试")
    print("=" * 60)
    
    results = []
    
    results.append(test_imports())
    results.append(test_database())
    results.append(test_weather_api())
    results.append(test_configuration())
    
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    passed = sum(1 for r in results if r)
    total = len(results)
    
    print(f"\n通过: {passed}/{total} 项测试")
    
    if passed == total:
        print("\n[OK] 所有测试通过！系统基本功能正常。")
        print("\n使用说明：")
        print("  1. 安装依赖: pip install -r requirements.txt")
        print("  2. 运行系统: python main.py")
        print("  3. 配置天气API（可选）：编辑 config.py 中的 WEATHER_API_KEY")
    else:
        print(f"\n[FAIL] 有 {total - passed} 项测试失败，请检查错误信息。")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
