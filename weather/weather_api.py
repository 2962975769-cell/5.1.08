import requests
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
import json

from config import config

class WeatherAPI:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or config.WEATHER_API_KEY
        self.base_url = config.WEATHER_API_URL
        self.units = config.WEATHER_API_UNITS
    
    def get_weather_by_city(self, city_name: str, country_code: str = "CN") -> Tuple[bool, Dict[str, Any]]:
        if self.api_key == "YOUR_API_KEY_HERE":
            return self._get_mock_weather(city_name)
        
        params = {
            "q": f"{city_name},{country_code}",
            "appid": self.api_key,
            "units": self.units,
            "lang": "zh_cn"
        }
        
        try:
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            return True, self._parse_weather_data(data)
            
        except requests.exceptions.RequestException as e:
            print(f"Weather API request failed: {e}")
            return self._get_mock_weather(city_name)
    
    def get_weather_by_coords(self, lat: float, lon: float) -> Tuple[bool, Dict[str, Any]]:
        if self.api_key == "YOUR_API_KEY_HERE":
            return self._get_mock_weather("当前位置")
        
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.api_key,
            "units": self.units,
            "lang": "zh_cn"
        }
        
        try:
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            return True, self._parse_weather_data(data)
            
        except requests.exceptions.RequestException as e:
            print(f"Weather API request failed: {e}")
            return self._get_mock_weather("当前位置")
    
    def _parse_weather_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        main = data.get("main", {})
        weather = data.get("weather", [{}])[0]
        wind = data.get("wind", {})
        clouds = data.get("clouds", {})
        sys = data.get("sys", {})
        
        temp = main.get("temp", 0)
        feels_like = main.get("feels_like", temp)
        temp_min = main.get("temp_min", temp)
        temp_max = main.get("temp_max", temp)
        
        humidity = main.get("humidity", 50)
        pressure = main.get("pressure", 1013)
        wind_speed = wind.get("speed", 0)
        cloud_coverage = clouds.get("all", 0)
        
        weather_id = weather.get("id", 800)
        weather_main = weather.get("main", "Clear")
        weather_description = weather.get("description", "晴朗")
        weather_icon = weather.get("icon", "01d")
        
        sunrise = sys.get("sunrise")
        sunset = sys.get("sunset")
        
        temp_category = self._get_temperature_category(temp)
        clothing_suggestion = self._get_clothing_suggestion(temp, weather_id, humidity)
        
        return {
            "city": data.get("name", "未知城市"),
            "country": sys.get("country", ""),
            "timestamp": datetime.now().isoformat(),
            "temperature": {
                "current": round(temp, 1),
                "feels_like": round(feels_like, 1),
                "min": round(temp_min, 1),
                "max": round(temp_max, 1),
                "category": temp_category
            },
            "weather": {
                "id": weather_id,
                "main": weather_main,
                "description": weather_description,
                "icon": weather_icon
            },
            "atmosphere": {
                "humidity": humidity,
                "pressure": pressure,
                "wind_speed": wind_speed,
                "cloud_coverage": cloud_coverage
            },
            "sun": {
                "sunrise": datetime.fromtimestamp(sunrise).isoformat() if sunrise else None,
                "sunset": datetime.fromtimestamp(sunset).isoformat() if sunset else None
            },
            "clothing_suggestion": clothing_suggestion
        }
    
    def _get_temperature_category(self, temp: float) -> str:
        for category, (min_temp, max_temp) in config.TEMPERATURE_RANGES.items():
            if min_temp <= temp < max_temp:
                return category
        return "cool"
    
    def _get_clothing_suggestion(self, temp: float, weather_id: int, humidity: int) -> Dict[str, Any]:
        suggestions = {
            "layers": [],
            "materials": [],
            "thickness": 3,
            "need_rain_gear": False,
            "need_sun_protection": False,
            "notes": ""
        }
        
        if 200 <= weather_id < 600:
            suggestions["need_rain_gear"] = True
            suggestions["notes"] += "今日有降水，建议携带雨具。"
        
        if weather_id >= 800 and weather_id < 804:
            suggestions["need_sun_protection"] = True
        
        if temp >= 25:
            suggestions["thickness"] = 1
            suggestions["layers"] = ["单层"]
            suggestions["materials"] = ["棉麻", "雪纺", "真丝", "透气速干"]
            suggestions["notes"] += "天气炎热，选择轻薄透气的衣物。"
        
        elif 15 <= temp < 25:
            suggestions["thickness"] = 2
            suggestions["layers"] = ["单层或薄外套"]
            suggestions["materials"] = ["棉", "针织", "薄羊毛"]
            suggestions["notes"] += "气候宜人，可搭配薄外套。"
        
        elif 5 <= temp < 15:
            suggestions["thickness"] = 3
            suggestions["layers"] = ["内搭 + 外套", "两件套"]
            suggestions["materials"] = ["羊毛", "厚棉", "混纺"]
            suggestions["notes"] += "天气较凉，建议叠穿，方便随时增减。"
        
        else:
            suggestions["thickness"] = 4
            suggestions["layers"] = ["多层穿搭", "保暖内衣 + 毛衣 + 厚外套"]
            suggestions["materials"] = ["羽绒", "羊毛", "羊绒", "厚呢料"]
            suggestions["notes"] += "天气寒冷，注意保暖，选择保暖性好的材质。"
        
        if humidity > 70:
            suggestions["notes"] += " 空气湿度较高，选择透气性好的衣物。"
        
        return suggestions
    
    def _get_mock_weather(self, city_name: str) -> Tuple[bool, Dict[str, Any]]:
        now = datetime.now()
        month = now.month
        
        if month in [12, 1, 2]:
            base_temp = 5
            temp_range = 8
        elif month in [3, 4, 5]:
            base_temp = 18
            temp_range = 12
        elif month in [6, 7, 8]:
            base_temp = 28
            temp_range = 8
        else:
            base_temp = 15
            temp_range = 10
        
        temp = base_temp + (hash(city_name) % temp_range) - temp_range / 2
        feels_like = temp + (hash(city_name) % 4) - 2
        
        weather_types = [
            (800, "Clear", "晴朗", "01d"),
            (801, "Clouds", "多云", "02d"),
            (803, "Clouds", "阴", "04d"),
            (500, "Rain", "小雨", "10d"),
        ]
        
        weather_index = hash(city_name) % len(weather_types)
        weather_id, weather_main, weather_desc, weather_icon = weather_types[weather_index]
        
        humidity = 50 + (hash(city_name) % 30)
        
        temp_category = self._get_temperature_category(temp)
        clothing_suggestion = self._get_clothing_suggestion(temp, weather_id, humidity)
        
        mock_data = {
            "city": city_name,
            "country": "CN",
            "timestamp": datetime.now().isoformat(),
            "temperature": {
                "current": round(temp, 1),
                "feels_like": round(feels_like, 1),
                "min": round(temp - 3, 1),
                "max": round(temp + 5, 1),
                "category": temp_category
            },
            "weather": {
                "id": weather_id,
                "main": weather_main,
                "description": weather_desc,
                "icon": weather_icon
            },
            "atmosphere": {
                "humidity": humidity,
                "pressure": 1013,
                "wind_speed": 2.5,
                "cloud_coverage": 40 if weather_id >= 800 else 75
            },
            "sun": {
                "sunrise": "2024-01-01T06:30:00",
                "sunset": "2024-01-01T17:30:00"
            },
            "clothing_suggestion": clothing_suggestion,
            "is_mock": True
        }
        
        return True, mock_data
    
    def is_raining(self, weather_data: Dict[str, Any]) -> bool:
        weather_id = weather_data.get("weather", {}).get("id", 800)
        return 200 <= weather_id < 600
    
    def is_snowing(self, weather_data: Dict[str, Any]) -> bool:
        weather_id = weather_data.get("weather", {}).get("id", 800)
        return 600 <= weather_id < 700
    
    def is_cold(self, weather_data: Dict[str, Any]) -> bool:
        temp = weather_data.get("temperature", {}).get("current", 15)
        return temp < 10
    
    def is_hot(self, weather_data: Dict[str, Any]) -> bool:
        temp = weather_data.get("temperature", {}).get("current", 15)
        return temp >= 25
