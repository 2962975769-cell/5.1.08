#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
运行所有单元测试
"""

import unittest
import sys
from pathlib import Path

project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))


def run_all_tests():
    loader = unittest.TestLoader()
    tests_dir = project_root / "tests"
    
    suite = unittest.TestSuite()
    
    test_files = [
        "test_logger.py",
        "test_exceptions.py",
        "test_service_factory.py",
        "test_weather_service.py",
        "test_data_service.py",
        "test_recommendation_service.py"
    ]
    
    for test_file in test_files:
        test_path = tests_dir / test_file
        if test_path.exists():
            try:
                module_name = f"tests.{test_file.replace('.py', '')}"
                module = __import__(module_name, fromlist=[''])
                suite.addTests(loader.loadTestsFromModule(module))
                print(f"Loaded tests from: {test_file}")
            except Exception as e:
                print(f"Warning: Could not load tests from {test_file}: {e}")
    
    print("\n" + "=" * 60)
    print("运行所有单元测试")
    print("=" * 60 + "\n")
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    print(f"\n运行测试数: {result.testsRun}")
    print(f"失败数: {len(result.failures)}")
    print(f"错误数: {len(result.errors)}")
    
    if result.failures:
        print("\n失败的测试:")
        for test, traceback_str in result.failures:
            print(f"  - {test}")
            print(f"    {traceback_str[:200]}...")
    
    if result.errors:
        print("\n错误的测试:")
        for test, traceback_str in result.errors:
            print(f"  - {test}")
    
    if result.wasSuccessful():
        print("\n✓ 所有测试通过!")
        return 0
    else:
        print("\n✗ 部分测试失败!")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
