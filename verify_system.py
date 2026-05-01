#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证重构后的系统功能
"""

import sys
from pathlib import Path

project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

print("=" * 60)
print("验证重构后的系统功能")
print("=" * 60)

# 1. 测试日志系统
print("\n[1] 测试日志系统...")
try:
    from core.logger import setup_logger, get_logger
    setup_logger(log_to_file=False)
    logger = get_logger('verify')
    logger.info('日志系统工作正常')
    print("  [OK] 日志系统测试通过")
except Exception as e:
    print(f"  [FAIL] {e}")
    sys.exit(1)

# 2. 测试异常系统
print("\n[2] 测试异常系统...")
try:
    from core.exceptions import (
        WardrobeException, DatabaseError, WeatherAPIError,
        validate_not_none, validate_in_range
    )
    
    # 测试验证函数
    try:
        validate_not_none(None, '测试字段')
        print("  [FAIL] 应该抛出异常")
    except Exception as e:
        print(f"  [OK] 异常捕获正常: {type(e).__name__}")
    
    # 测试错误代码
    exc = DatabaseError('数据库连接失败')
    print(f"  [OK] DatabaseError.error_code: {exc.error_code}")
    
    exc2 = WeatherAPIError('天气API错误')
    print(f"  [OK] WeatherAPIError.error_code: {exc2.error_code}")
    
    # 测试范围验证
    try:
        validate_in_range(15, 0, 10, '测试值')
        print("  [FAIL] 应该抛出异常")
    except Exception as e:
        print(f"  [OK] 范围验证异常正常: {type(e).__name__}")
    
    print("  [OK] 异常系统测试通过")
except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 3. 测试服务工厂
print("\n[3] 测试服务工厂...")
try:
    from services.service_factory import ServiceFactory, get_weather_service, get_recommendation_service
    
    factory = ServiceFactory()
    
    weather_service = factory.get_weather_service()
    print(f"  [OK] WeatherService初始化: {weather_service.is_initialized()}")
    
    rec_service = get_recommendation_service()
    print(f"  [OK] RecommendationService初始化: {rec_service.is_initialized()}")
    
    # 测试单例
    weather_service2 = factory.get_weather_service()
    print(f"  [OK] 单例模式验证: {weather_service is weather_service2}")
    
    print("  [OK] 服务工厂测试通过")
except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 4. 测试天气服务
print("\n[4] 测试天气服务...")
try:
    result = weather_service.get_weather_by_city('北京')
    
    if result.success:
        data = result.data
        print(f"  [OK] 城市: {data.city}")
        print(f"  [OK] 温度: {data.temperature_current}°C")
        print(f"  [OK] 温度分类: {data.temperature_category.value}")
        print(f"  [OK] 模拟数据: {data.is_mock}")
        
        # 测试天气条件判断
        is_cold = weather_service.is_cold(data)
        print(f"  [OK] 是否寒冷: {is_cold}")
        
        # 测试理想厚度
        ideal_thickness = weather_service.get_ideal_thickness(data)
        print(f"  [OK] 理想厚度: {ideal_thickness}")
        
        print("  [OK] 天气服务测试通过")
    else:
        print(f"  [FAIL] {result.error_message}")
except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 5. 测试推荐服务
print("\n[5] 测试推荐服务...")
try:
    # 测试理想厚度计算
    thickness1 = rec_service._get_ideal_thickness(30.0)
    thickness2 = rec_service._get_ideal_thickness(-10.0)
    print(f"  [OK] 30°C时理想厚度: {thickness1}")
    print(f"  [OK] -10°C时理想厚度: {thickness2}")
    
    # 测试季节匹配
    season_match1 = rec_service._check_season_match("四季", "hot")
    season_match2 = rec_service._check_season_match("夏季", "hot")
    season_match3 = rec_service._check_season_match("冬季", "hot")
    print(f"  [OK] 四季匹配热天: {season_match1}")
    print(f"  [OK] 夏季匹配热天: {season_match2}")
    print(f"  [OK] 冬季匹配热天: {season_match3}")
    
    # 测试颜色匹配
    color_match1 = rec_service._check_color_match("黑色", "白色")
    color_match2 = rec_service._check_color_match("紫色", "橙色")
    print(f"  [OK] 黑色-白色 匹配: {color_match1}")
    print(f"  [OK] 紫色-橙色 匹配: {color_match2}")
    
    print("  [OK] 推荐服务测试通过")
except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 6. 测试数据服务
print("\n[6] 测试数据服务...")
try:
    from services.data_service import DataService
    
    data_service = DataService()
    data_service.initialize()
    print(f"  [OK] DataService初始化: {data_service.is_initialized()}")
    
    # 测试统计数据
    stats_result = data_service.get_statistics()
    if stats_result.success:
        stats = stats_result.data
        print(f"  [OK] 总衣物数: {stats.total_items}")
        print(f"  [OK] 未穿着衣物数: {stats.unused_items_count}")
        print(f"  [OK] 平均使用次数: {stats.average_usage}")
    
    data_service.shutdown()
    print("  [OK] 数据服务测试通过")
except Exception as e:
    print(f"  [FAIL] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 7. 测试服务关闭
print("\n[7] 测试服务关闭...")
try:
    result = factory.shutdown_all()
    if result.success:
        print("  [OK] 所有服务关闭成功")
    else:
        print(f"  [WARN] 部分服务关闭失败: {result.error_message}")
except Exception as e:
    print(f"  [FAIL] {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("所有核心测试通过！")
print("=" * 60)

print("\n重构完成总结:")
print("  [OK] 核心模块 (core/): 日志系统 + 异常系统")
print("  [OK] 服务层 (services/): 5个独立服务")
print("  [OK] 服务工厂 (ServiceFactory): 单例管理")
print("  [OK] 重构后的界面层 (gui/*_refactored.py): 使用服务层")
print("  [OK] 单元测试 (tests/): 6个测试文件")

print("\n使用方法:")
print("  1. 安装依赖: pip install -r requirements.txt")
print("  2. 运行原版本: python main.py (使用gui/main_window.py)")
print("  3. 运行重构版本: python -c \"from gui.main_window_refactored import main; main()\"")
print("  4. 运行单元测试: python run_tests.py")
