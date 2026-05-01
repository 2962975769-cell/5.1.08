#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单元测试：日志系统
"""

import unittest
import logging
from pathlib import Path
import sys
import tempfile
import shutil

project_root = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(project_root))

from core.logger import (
    setup_logger,
    get_logger,
    log_execution,
    LogLevel
)


class TestLogger(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_setup_logger_default(self):
        logger = setup_logger(log_to_file=False)
        
        self.assertIsNotNone(logger)
        self.assertEqual(logger.name, "wardrobe_system")
        self.assertEqual(logger.level, logging.INFO)
    
    def test_setup_logger_with_file(self):
        temp_log_dir = Path(self.temp_dir) / "logs"
        
        logger = setup_logger(
            log_to_file=True,
            log_dir=temp_log_dir
        )
        
        self.assertIsNotNone(logger)
        self.assertTrue(temp_log_dir.exists())
        
        handlers = logger.handlers
        self.assertGreater(len(handlers), 0)
    
    def test_get_logger_singleton(self):
        setup_logger(log_to_file=False)
        
        logger1 = get_logger()
        logger2 = get_logger()
        
        self.assertIs(logger1, logger2)
    
    def test_get_logger_with_name(self):
        setup_logger(log_to_file=False)
        
        logger1 = get_logger("test_module1")
        logger2 = get_logger("test_module2")
        
        self.assertIsNotNone(logger1)
        self.assertIsNotNone(logger2)
        self.assertNotEqual(logger1.name, logger2.name)
    
    def test_log_level_enum(self):
        self.assertEqual(LogLevel.DEBUG.value, logging.DEBUG)
        self.assertEqual(LogLevel.INFO.value, logging.INFO)
        self.assertEqual(LogLevel.WARNING.value, logging.WARNING)
        self.assertEqual(LogLevel.ERROR.value, logging.ERROR)
        self.assertEqual(LogLevel.CRITICAL.value, logging.CRITICAL)
    
    def test_log_execution_decorator(self):
        setup_logger(log_to_file=False)
        
        execution_count = []
        
        @log_execution(level=LogLevel.DEBUG)
        def test_function(arg1, arg2=None):
            execution_count.append(1)
            return "test_result"
        
        result = test_function("value1", arg2="value2")
        
        self.assertEqual(result, "test_result")
        self.assertEqual(len(execution_count), 1)
    
    def test_log_execution_decorator_exception(self):
        setup_logger(log_to_file=False)
        
        @log_execution(level=LogLevel.DEBUG)
        def test_function_raises():
            raise ValueError("测试错误")
        
        with self.assertRaises(ValueError):
            test_function_raises()
    
    def test_custom_log_format(self):
        custom_format = "%(levelname)s - %(message)s"
        
        logger = setup_logger(
            log_to_file=False,
            log_format=custom_format
        )
        
        self.assertIsNotNone(logger)
    
    def test_logger_names(self):
        setup_logger(log_to_file=False)
        
        test_cases = [
            ("database", "database"),
            ("image_processing", "image_processing"),
            ("weather", "weather"),
            ("recommendation", "recommendation"),
            ("gui", "gui"),
        ]
        
        for name, expected in test_cases:
            logger = get_logger(name)
            self.assertEqual(logger.name, expected)
    
    def test_logger_debug_level(self):
        logger = setup_logger(
            log_level=LogLevel.DEBUG,
            log_to_file=False
        )
        
        self.assertEqual(logger.level, logging.DEBUG)
        self.assertTrue(logger.isEnabledFor(logging.DEBUG))
        self.assertTrue(logger.isEnabledFor(logging.INFO))
        self.assertTrue(logger.isEnabledFor(logging.WARNING))
        self.assertTrue(logger.isEnabledFor(logging.ERROR))
    
    def test_logger_error_level(self):
        logger = setup_logger(
            log_level=LogLevel.ERROR,
            log_to_file=False
        )
        
        self.assertEqual(logger.level, logging.ERROR)
        self.assertFalse(logger.isEnabledFor(logging.DEBUG))
        self.assertFalse(logger.isEnabledFor(logging.INFO))
        self.assertFalse(logger.isEnabledFor(logging.WARNING))
        self.assertTrue(logger.isEnabledFor(logging.ERROR))
    
    def test_multiple_logger_setups(self):
        logger1 = setup_logger(
            name="test1",
            log_to_file=False
        )
        
        logger2 = setup_logger(
            name="test2",
            log_to_file=False
        )
        
        self.assertIs(logger1, logger2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
