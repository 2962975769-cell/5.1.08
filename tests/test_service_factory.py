#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单元测试：服务工厂
"""

import unittest
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(project_root))

from core.logger import setup_logger
from services.service_factory import (
    ServiceFactory,
    get_service,
    get_image_service,
    get_weather_service,
    get_recommendation_service,
    get_data_service
)
from services.base_service import BaseService, ServiceResult


class TestServiceFactory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup_logger(log_to_file=False)
    
    def setUp(self):
        ServiceFactory._instance = None
    
    def test_singleton_pattern(self):
        factory1 = ServiceFactory()
        factory2 = ServiceFactory()
        
        self.assertIs(factory1, factory2)
    
    def test_get_service_initialization(self):
        factory = ServiceFactory()
        
        weather_service = factory.get_weather_service()
        
        self.assertIsNotNone(weather_service)
        self.assertTrue(weather_service.is_initialized())
    
    def test_get_service_same_instance(self):
        factory = ServiceFactory()
        
        service1 = factory.get_weather_service()
        service2 = factory.get_weather_service()
        
        self.assertIs(service1, service2)
    
    def test_get_weather_service_function(self):
        service = get_weather_service()
        
        self.assertIsNotNone(service)
        self.assertTrue(service.is_initialized())
    
    def test_get_recommendation_service_function(self):
        service = get_recommendation_service()
        
        self.assertIsNotNone(service)
        self.assertTrue(service.is_initialized())
    
    def test_get_data_service_function(self):
        service = get_data_service()
        
        self.assertIsNotNone(service)
        self.assertTrue(service.is_initialized())
    
    def test_get_service_function(self):
        service = get_service("weather")
        
        self.assertIsNotNone(service)
        self.assertTrue(service.is_initialized())
    
    def test_get_unknown_service(self):
        factory = ServiceFactory()
        
        with self.assertRaises(ValueError):
            factory.get_service("unknown_service")
    
    def test_register_service(self):
        class MockService(BaseService):
            def __init__(self):
                super().__init__("MockService")
            
            def _do_initialize(self) -> ServiceResult:
                return ServiceResult.ok(True)
            
            def _do_shutdown(self) -> ServiceResult:
                return ServiceResult.ok(True)
        
        factory = ServiceFactory()
        factory.register_service("mock", MockService)
        
        self.assertIn("mock", factory._service_types)
    
    def test_shutdown_all(self):
        factory = ServiceFactory()
        
        weather_service = factory.get_weather_service()
        recommendation_service = factory.get_recommendation_service()
        
        self.assertTrue(weather_service.is_initialized())
        self.assertTrue(recommendation_service.is_initialized())
        
        result = factory.shutdown_all()
        
        self.assertTrue(result.success)
        self.assertEqual(len(factory._services), 0)
    
    def test_get_initialized_services(self):
        factory = ServiceFactory()
        
        self.assertEqual(len(factory.get_initialized_services()), 0)
        
        factory.get_weather_service()
        
        initialized = factory.get_initialized_services()
        self.assertEqual(len(initialized), 1)
        self.assertIn("weather", initialized)
    
    def test_is_service_initialized(self):
        factory = ServiceFactory()
        
        self.assertFalse(factory.is_service_initialized("weather"))
        
        factory.get_weather_service()
        
        self.assertTrue(factory.is_service_initialized("weather"))
    
    def test_multiple_service_types(self):
        factory = ServiceFactory()
        
        weather_service = factory.get_weather_service()
        data_service = factory.get_data_service()
        
        self.assertIsNotNone(weather_service)
        self.assertIsNotNone(data_service)
        self.assertIsNot(weather_service, data_service)
        
        initialized = factory.get_initialized_services()
        self.assertEqual(len(initialized), 2)
    
    def test_service_result_ok(self):
        result = ServiceResult.ok(data="test_data")
        
        self.assertTrue(result.success)
        self.assertEqual(result.data, "test_data")
        self.assertEqual(result.error_message, "")
    
    def test_service_result_fail(self):
        result = ServiceResult.fail(
            error_message="测试错误",
            error_code="E1234",
            detail={"key": "value"}
        )
        
        self.assertFalse(result.success)
        self.assertEqual(result.error_message, "测试错误")
        self.assertEqual(result.error_code, "E1234")
        self.assertEqual(result.detail["key"], "value")
    
    def test_service_result_to_dict(self):
        result = ServiceResult.ok(data={"test": 123})
        result_dict = result.to_dict()
        
        self.assertTrue(result_dict["success"])
        self.assertEqual(result_dict["data"]["test"], 123)
        self.assertIn("timestamp", result_dict)
    
    def test_service_result_from_exception(self):
        try:
            raise ValueError("测试异常")
        except ValueError as e:
            result = ServiceResult.from_exception(e)
        
        self.assertFalse(result.success)
        self.assertIn("测试异常", result.error_message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
