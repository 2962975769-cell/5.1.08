#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单元测试：异常系统
"""

import unittest
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(project_root))

from core.exceptions import (
    WardrobeException,
    DatabaseError,
    DatabaseConnectionError,
    DatabaseQueryError,
    ImageProcessingError,
    ImageLoadError,
    ImageSegmentationError,
    ColorClassificationError,
    WeatherAPIError,
    WeatherNetworkError,
    WeatherAuthError,
    WeatherDataError,
    RecommendationError,
    InsufficientDataError,
    InvalidSceneError,
    ConfigurationError,
    ValidationError,
    ServiceUnavailableError,
    validate_not_none,
    validate_in_range,
    validate_not_empty,
    validate_file_exists,
    log_exception,
    handle_exception
)
from core.logger import get_logger, setup_logger


class TestExceptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup_logger(log_to_file=False)
    
    def test_wardrobe_exception_base(self):
        exc = WardrobeException("测试错误消息")
        self.assertEqual(exc.message, "测试错误消息")
        self.assertEqual(exc.error_code, "E0000")
        self.assertEqual(str(exc), "[E0000] 测试错误消息")
    
    def test_wardrobe_exception_with_detail(self):
        exc = WardrobeException("测试错误", detail={"key": "value"})
        self.assertEqual(exc.detail["key"], "value")
        self.assertIn("key", str(exc))
    
    def test_wardrobe_exception_to_dict(self):
        exc = WardrobeException("测试", detail={"test": 123})
        result = exc.to_dict()
        self.assertEqual(result["error_code"], "E0000")
        self.assertEqual(result["message"], "测试")
        self.assertEqual(result["detail"]["test"], 123)
    
    def test_database_error_hierarchy(self):
        conn_error = DatabaseConnectionError("连接失败")
        query_error = DatabaseQueryError("查询失败")
        
        self.assertIsInstance(conn_error, DatabaseError)
        self.assertIsInstance(query_error, DatabaseError)
        self.assertEqual(conn_error.error_code, "E0102")
        self.assertEqual(query_error.error_code, "E0103")
    
    def test_image_error_hierarchy(self):
        load_error = ImageLoadError("加载失败")
        seg_error = ImageSegmentationError("分割失败")
        color_error = ColorClassificationError("分类失败")
        
        self.assertIsInstance(load_error, ImageProcessingError)
        self.assertIsInstance(seg_error, ImageProcessingError)
        self.assertIsInstance(color_error, ImageProcessingError)
    
    def test_weather_error_hierarchy(self):
        network_error = WeatherNetworkError("网络错误")
        auth_error = WeatherAuthError("认证失败")
        data_error = WeatherDataError("数据解析失败")
        
        self.assertIsInstance(network_error, WeatherAPIError)
        self.assertIsInstance(auth_error, WeatherAPIError)
        self.assertIsInstance(data_error, WeatherAPIError)
    
    def test_recommendation_error_hierarchy(self):
        data_error = InsufficientDataError("数据不足")
        scene_error = InvalidSceneError("无效场景")
        
        self.assertIsInstance(data_error, RecommendationError)
        self.assertIsInstance(scene_error, RecommendationError)
    
    def test_validate_not_none_with_none(self):
        with self.assertRaises(ValidationError) as context:
            validate_not_none(None, "测试字段")
        
        self.assertIn("测试字段", context.exception.message)
        self.assertEqual(context.exception.error_code, "E0002")
    
    def test_validate_not_none_with_value(self):
        try:
            validate_not_none("value", "测试字段")
        except ValidationError:
            self.fail("validate_not_none raised ValidationError unexpectedly")
    
    def test_validate_in_range_valid(self):
        try:
            validate_in_range(5, 0, 10, "测试值")
        except ValidationError:
            self.fail("validate_in_range raised ValidationError unexpectedly")
    
    def test_validate_in_range_invalid_low(self):
        with self.assertRaises(ValidationError) as context:
            validate_in_range(-1, 0, 10, "测试值")
        
        self.assertEqual(context.exception.error_code, "E0002")
    
    def test_validate_in_range_invalid_high(self):
        with self.assertRaises(ValidationError) as context:
            validate_in_range(11, 0, 10, "测试值")
        
        self.assertEqual(context.exception.error_code, "E0002")
    
    def test_validate_not_empty_with_empty(self):
        test_cases = ["", "   ", None]
        
        for case in test_cases:
            with self.assertRaises(ValidationError):
                validate_not_empty(case, "测试字段")
    
    def test_validate_not_empty_with_value(self):
        try:
            validate_not_empty("  test  ", "测试字段")
        except ValidationError:
            self.fail("validate_not_empty raised ValidationError unexpectedly")
    
    def test_log_exception(self):
        logger = get_logger("test_exception")
        
        try:
            exc = ValueError("测试异常")
            log_exception(exc, "test_exception")
        except Exception as e:
            self.fail(f"log_exception raised exception: {e}")
    
    def test_handle_exception_reraise(self):
        exc = ValueError("测试")
        
        with self.assertRaises(WardrobeException):
            handle_exception(exc, reraise=True)
    
    def test_handle_exception_no_reraise(self):
        exc = ValueError("测试")
        
        result = handle_exception(exc, reraise=False, default_return="test_value")
        
        self.assertEqual(result, "test_value")
    
    def test_exception_chain(self):
        original_exc = ValueError("原始错误")
        
        try:
            try:
                raise original_exc
            except Exception as e:
                handle_exception(e, reraise=True)
        except WardrobeException as exc:
            self.assertIsNotNone(exc.__cause__)
            self.assertEqual(exc.error_code, "E0000")
    
    def test_configuration_error(self):
        exc = ConfigurationError("配置错误")
        self.assertEqual(exc.error_code, "E0001")
    
    def test_service_unavailable_error(self):
        exc = ServiceUnavailableError("服务不可用")
        self.assertEqual(exc.error_code, "E0501")


if __name__ == "__main__":
    unittest.main(verbosity=2)
