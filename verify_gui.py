#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证GUI层重构
测试新的工具类、服务层和UI组件
"""

import sys
import importlib.util
from pathlib import Path

project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

print("=" * 60)
print("验证GUI层重构")
print("=" * 60)


def load_module_from_file(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {file_path}")
    
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_constants():
    print("\n[1] 测试常量定义 (constants.py)...")
    try:
        gui_dir = project_root / "gui"
        constants_module = load_module_from_file("gui.constants", gui_dir / "constants.py")
        
        ui_constants = constants_module.ui_constants
        style_constants = constants_module.style_constants
        category_mappings = constants_module.category_mappings
        
        assert ui_constants.WINDOW_MIN_WIDTH == 1400
        assert ui_constants.WINDOW_MIN_HEIGHT == 900
        assert ui_constants.THICKNESS_SPIN_DEFAULT == 3
        assert ui_constants.RECOMMENDATION_COUNT_DEFAULT == 3
        
        assert style_constants.COLOR_PRIMARY_BLUE == "#3498db"
        assert style_constants.COLOR_SUCCESS_GREEN == "#2ecc71"
        
        assert category_mappings.CHINESE_TO_ENGLISH["上衣"] == "top"
        assert category_mappings.ENGLISH_TO_CHINESE["bottom"] == "下装"
        
        print("  [OK] 常量定义测试通过")
        return True
    except Exception as e:
        print(f"  [FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_ui_utils():
    print("\n[2] 测试UI工具类 (ui_utils.py)...")
    try:
        gui_dir = project_root / "gui"
        utils_module = load_module_from_file("gui.ui_utils", gui_dir / "ui_utils.py")
        
        StringUtils = utils_module.StringUtils
        CategoryUtils = utils_module.CategoryUtils
        FilterUtils = utils_module.FilterUtils
        
        assert StringUtils.parse_tags("tag1, tag2, tag3") == ["tag1", "tag2", "tag3"]
        assert StringUtils.parse_tags("") == []
        
        assert StringUtils.truncate_text("这是一段很长的文本", 5) == "这是一段很长的文本..."
        assert StringUtils.truncate_text("短文本", 10) == "短文本"
        
        assert CategoryUtils.to_english("上衣") == "top"
        assert CategoryUtils.to_chinese("bottom") == "下装"
        
        assert CategoryUtils.get_factor_name("scene_match") == "场景匹配"
        assert CategoryUtils.get_factor_name("temperature_match") == "温度匹配"
        
        filters = FilterUtils.build_filters("上衣", "黑色")
        assert filters["category"] == "top"
        assert filters["color"] == "黑色"
        
        filters_all = FilterUtils.build_filters("全部", "全部")
        assert filters_all == {}
        
        print("  [OK] UI工具类测试通过")
        return True
    except Exception as e:
        print(f"  [FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_style_manager():
    print("\n[3] 测试样式管理器 (style_manager.py)...")
    try:
        gui_dir = project_root / "gui"
        style_module = load_module_from_file("gui.style_manager", gui_dir / "style_manager.py")
        
        style_manager = style_module.style_manager
        StyleManager = style_module.StyleManager
        
        assert style_manager.get_color('primary_blue') == "#3498db"
        assert style_manager.get_color('danger_red') == "#e74c3c"
        
        style = style_manager.get_style('image_preview_default')
        assert "background-color" in style
        
        assert len(style_manager.get_chart_colors()) > 0
        assert style_manager.get_color_hex("黑色") == "#000000"
        assert style_manager.get_color_hex("白色") == "#FFFFFF"
        
        custom_style = style_manager.build_bordered_style(
            background_color="#f0f0f0",
            border_color="#ccc",
            border_width=1,
            radius=5
        )
        assert "background-color" in custom_style
        assert "border-radius" in custom_style
        
        print("  [OK] 样式管理器测试通过")
        return True
    except Exception as e:
        print(f"  [FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_string_utils_generate_outfit_name():
    print("\n[4] 测试穿搭名称生成...")
    try:
        gui_dir = project_root / "gui"
        utils_module = load_module_from_file("gui.ui_utils", gui_dir / "ui_utils.py")
        StringUtils = utils_module.StringUtils
        
        class MockItem:
            def __init__(self, name):
                self.name = name
        
        item1 = MockItem("白色衬衫")
        item2 = MockItem("黑色西裤")
        
        name = StringUtils.generate_outfit_name("商务", [item1, item2])
        assert "商务穿搭" in name
        assert "白色衬衫" in name
        
        name2 = StringUtils.generate_outfit_name("休闲", [])
        assert name2 == "休闲穿搭"
        
        print("  [OK] 穿搭名称生成测试通过")
        return True
    except Exception as e:
        print(f"  [FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_image_loader_generate_filename():
    print("\n[5] 测试图片文件名生成...")
    try:
        gui_dir = project_root / "gui"
        utils_module = load_module_from_file("gui.ui_utils", gui_dir / "ui_utils.py")
        ImageLoader = utils_module.ImageLoader
        
        filename = ImageLoader.generate_image_filename("测试衣物")
        assert ".png" in filename
        assert len(filename) > 10
        
        filename2 = ImageLoader.generate_image_filename("")
        assert "unnamed" in filename2
        
        print("  [OK] 图片文件名生成测试通过")
        return True
    except Exception as e:
        print(f"  [FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def test_category_mappings():
    print("\n[6] 测试分类映射...")
    try:
        gui_dir = project_root / "gui"
        constants_module = load_module_from_file("gui.constants", gui_dir / "constants.py")
        category_mappings = constants_module.category_mappings
        
        assert "北京" in category_mappings.CITIES
        assert "上海" in category_mappings.CITIES
        
        assert "四季" in category_mappings.SEASONS
        assert "夏季" in category_mappings.SEASONS
        
        assert len(category_mappings.USAGE_BINS) == 6
        assert category_mappings.USAGE_BINS[0][2] == "0次"
        assert category_mappings.USAGE_BINS[1][2] == "1-4次"
        
        print("  [OK] 分类映射测试通过")
        return True
    except Exception as e:
        print(f"  [FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    tests = [
        test_constants,
        test_ui_utils,
        test_style_manager,
        test_string_utils_generate_outfit_name,
        test_image_loader_generate_filename,
        test_category_mappings
    ]
    
    results = []
    for test_func in tests:
        results.append(test_func())
    
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"\n通过: {passed}/{total}")
    
    if passed == total:
        print("\n[OK] 所有GUI层重构测试通过!")
        return 0
    else:
        print(f"\n[FAIL] {total - passed} 个测试失败!")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
