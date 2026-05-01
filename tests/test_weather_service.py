#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单元测试：天气服务
"""

import unittest
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.absolute()
sys.path.insert(0, str(project_root))

from core.logger import setup_logger
from services.weather_service import (
    WeatherService,
    WeatherCondition,
    TemperatureCategory,
    ClothingSuggestion,
    WeatherData
)
from config import config


class TestWeatherService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        setup_logger(log_to_file=False)
    
    def setUp(self):
        self.service = WeatherService()
        self.service.initialize()
    
    def tearDown(self):
        self.service.shutdown()
    
    def test_service_initialization(self):
        self.assertTrue(self.service.is_initialized())
    
    def test_get_weather_condition_rain(self):
        condition = self.service._get_weather_condition(500)
        self.assertEqual(condition, WeatherCondition.RAIN)
    
    def test_get_weather_condition_clear(self):
        condition = self.service._get_weather_condition(800)
        self.assertEqual(condition, WeatherCondition.CLEAR)
    
    def test_get_weather_condition_cloudy(self):
        condition = self.service._get_weather_condition(803)
        self.assertEqual(condition, WeatherCondition.CLOUDY)
    
    def test_get_weather_condition_snow(self):
        condition = self.service._get_weather_condition(601)
        self.assertEqual(condition, WeatherCondition.SNOW)
    
    def test_get_weather_condition_thunderstorm(self):
        condition = self.service._get_weather_condition(200)
        self.assertEqual(condition, WeatherCondition.THUNDERSTORM)
    
    def test_get_weather_condition_drizzle(self):
        condition = self.service._get_weather_condition(300)
        self.assertEqual(condition, WeatherCondition.DRIZZLE)
    
    def test_get_weather_condition_atmosphere(self):
        condition = self.service._get_weather_condition(701)
        self.assertEqual(condition, WeatherCondition.ATMOSPHERE)
    
    def test_get_temperature_category_hot(self):
        category = self.service._get_temperature_category(30.0)
        self.assertEqual(category, TemperatureCategory.HOT)
    
    def test_get_temperature_category_warm(self):
        category = self.service._get_temperature_category(20.0)
        self.assertEqual(category, TemperatureCategory.WARM)
    
    def test_get_temperature_category_cool(self):
        category = self.service._get_temperature_category(10.0)
        self.assertEqual(category, TemperatureCategory.COOL)
    
    def test_get_temperature_category_cold(self):
        category = self.service._get_temperature_category(-5.0)
        self.assertEqual(category, TemperatureCategory.COLD)
    
    def test_generate_clothing_suggestion_hot(self):
        suggestion = self.service._generate_clothing_suggestion(
            temp=30.0,
            weather_id=800,
            humidity=50
        )
        
        self.assertIsInstance(suggestion, ClothingSuggestion)
        self.assertEqual(suggestion.thickness, 1)
        self.assertIn("炎热", suggestion.notes)
    
    def test_generate_clothing_suggestion_cold(self):
        suggestion = self.service._generate_clothing_suggestion(
            temp=-5.0,
            weather_id=800,
            humidity=50
        )
        
        self.assertEqual(suggestion.thickness, 4)
        self.assertIn("寒冷", suggestion.notes)
    
    def test_generate_clothing_suggestion_rain(self):
        suggestion = self.service._generate_clothing_suggestion(
            temp=20.0,
            weather_id=500,
            humidity=70
        )
        
        self.assertTrue(suggestion.need_rain_gear)
        self.assertIn("降水", suggestion.notes)
    
    def test_generate_clothing_suggestion_clear(self):
        suggestion = self.service._generate_clothing_suggestion(
            temp=25.0,
            weather_id=800,
            humidity=50
        )
        
        self.assertTrue(suggestion.need_sun_protection)
    
    def test_generate_clothing_suggestion_high_humidity(self):
        suggestion = self.service._generate_clothing_suggestion(
            temp=25.0,
            weather_id=800,
            humidity=80
        )
        
        self.assertIn("湿度", suggestion.notes)
    
    def test_get_ideal_thickness_hot(self):
        weather_data = WeatherData(
            city="北京",
            country="CN",
            timestamp=0,
            temperature_current=30.0,
            temperature_feels_like=32.0,
            temperature_min=25.0,
            temperature_max=35.0,
            temperature_category=TemperatureCategory.HOT,
            weather_id=800,
            weather_main="Clear",
            weather_description="晴朗",
            weather_icon="01d",
            weather_condition=WeatherCondition.CLEAR,
            humidity=50,
            pressure=1013,
            wind_speed=2.5,
            cloud_coverage=0,
            sunrise=None,
            sunset=None,
            clothing_suggestion=ClothingSuggestion()
        )
        
        thickness = self.service.get_ideal_thickness(weather_data)
        self.assertEqual(thickness, 1)
    
    def test_get_ideal_thickness_cold(self):
        weather_data = WeatherData(
            city="北京",
            country="CN",
            timestamp=0,
            temperature_current=-10.0,
            temperature_feels_like=-15.0,
            temperature_min=-15.0,
            temperature_max=-5.0,
            temperature_category=TemperatureCategory.COLD,
            weather_id=800,
            weather_main="Clear",
            weather_description="晴朗",
            weather_icon="01d",
            weather_condition=WeatherCondition.CLEAR,
            humidity=50,
            pressure=1013,
            wind_speed=2.5,
            cloud_coverage=0,
            sunrise=None,
            sunset=None,
            clothing_suggestion=ClothingSuggestion()
        )
        
        thickness = self.service.get_ideal_thickness(weather_data)
        self.assertEqual(thickness, 5)
    
    def test_is_raining_rain(self):
        weather_data = WeatherData(
            city="北京",
            country="CN",
            timestamp=0,
            temperature_current=20.0,
            temperature_feels_like=20.0,
            temperature_min=15.0,
            temperature_max=25.0,
            temperature_category=TemperatureCategory.WARM,
            weather_id=500,
            weather_main="Rain",
            weather_description="小雨",
            weather_icon="10d",
            weather_condition=WeatherCondition.RAIN,
            humidity=80,
            pressure=1013,
            wind_speed=2.5,
            cloud_coverage=90,
            sunrise=None,
            sunset=None,
            clothing_suggestion=ClothingSuggestion()
        )
        
        self.assertTrue(self.service.is_raining(weather_data))
    
    def test_is_raining_clear(self):
        weather_data = WeatherData(
            city="北京",
            country="CN",
            timestamp=0,
            temperature_current=20.0,
            temperature_feels_like=20.0,
            temperature_min=15.0,
            temperature_max=25.0,
            temperature_category=TemperatureCategory.WARM,
            weather_id=800,
            weather_main="Clear",
            weather_description="晴朗",
            weather_icon="01d",
            weather_condition=WeatherCondition.CLEAR,
            humidity=50,
            pressure=1013,
            wind_speed=2.5,
            cloud_coverage=0,
            sunrise=None,
            sunset=None,
            clothing_suggestion=ClothingSuggestion()
        )
        
        self.assertFalse(self.service.is_raining(weather_data))
    
    def test_is_snowing(self):
        weather_data = WeatherData(
            city="北京",
            country="CN",
            timestamp=0,
            temperature_current=-5.0,
            temperature_feels_like=-10.0,
            temperature_min=-10.0,
            temperature_max=0.0,
            temperature_category=TemperatureCategory.COLD,
            weather_id=601,
            weather_main="Snow",
            weather_description="中雪",
            weather_icon="13d",
            weather_condition=WeatherCondition.SNOW,
            humidity=80,
            pressure=1013,
            wind_speed=2.5,
            cloud_coverage=100,
            sunrise=None,
            sunset=None,
            clothing_suggestion=ClothingSuggestion()
        )
        
        self.assertTrue(self.service.is_snowing(weather_data))
    
    def test_is_cold(self):
        weather_data = WeatherData(
            city="北京",
            country="CN",
            timestamp=0,
            temperature_current=5.0,
            temperature_feels_like=0.0,
            temperature_min=-2.0,
            temperature_max=8.0,
            temperature_category=TemperatureCategory.COOL,
            weather_id=800,
            weather_main="Clear",
            weather_description="晴朗",
            weather_icon="01d",
            weather_condition=WeatherCondition.CLEAR,
            humidity=50,
            pressure=1013,
            wind_speed=2.5,
            cloud_coverage=0,
            sunrise=None,
            sunset=None,
            clothing_suggestion=ClothingSuggestion()
        )
        
        self.assertTrue(self.service.is_cold(weather_data))
    
    def test_is_hot(self):
        weather_data = WeatherData(
            city="北京",
            country="CN",
            timestamp=0,
            temperature_current=28.0,
            temperature_feels_like=32.0,
            temperature_min=25.0,
            temperature_max=35.0,
            temperature_category=TemperatureCategory.HOT,
            weather_id=800,
            weather_main="Clear",
            weather_description="晴朗",
            weather_icon="01d",
            weather_condition=WeatherCondition.CLEAR,
            humidity=50,
            pressure=1013,
            wind_speed=2.5,
            cloud_coverage=0,
            sunrise=None,
            sunset=None,
            clothing_suggestion=ClothingSuggestion()
        )
        
        self.assertTrue(self.service.is_hot(weather_data))
    
    def test_mock_weather_by_city(self):
        result = self.service.get_weather_by_city("北京")
        
        self.assertTrue(result.success)
        weather_data = result.data
        
        self.assertIsNotNone(weather_data)
        self.assertEqual(weather_data.city, "北京")
        self.assertIsInstance(weather_data.temperature_current, float)
        self.assertIsInstance(weather_data.temperature_category, TemperatureCategory)
        self.assertTrue(weather_data.is_mock)
    
    def test_mock_weather_by_coords(self):
        result = self.service.get_weather_by_coords(39.9, 116.4)
        
        self.assertTrue(result.success)
        weather_data = result.data
        
        self.assertIsNotNone(weather_data)
        self.assertIsInstance(weather_data.temperature_current, float)
        self.assertTrue(weather_data.is_mock)


if __name__ == "__main__":
    unittest.main(verbosity=2)
