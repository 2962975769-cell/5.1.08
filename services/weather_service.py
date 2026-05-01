from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import random
import json

from .base_service import BaseService, ServiceResult
from config import config
from core import (
    get_logger,
    WeatherAPIError,
    WeatherNetworkError,
    WeatherAuthError,
    WeatherDataError,
    ConfigurationError,
    ValidationError,
    validate_not_empty,
    validate_in_range,
    log_exception
)

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class WeatherCondition(Enum):
    UNKNOWN = 0
    CLEAR = 1
    CLOUDY = 2
    RAIN = 3
    SNOW = 4
    THUNDERSTORM = 5
    DRIZZLE = 6
    ATMOSPHERE = 7


class TemperatureCategory(Enum):
    HOT = "hot"
    WARM = "warm"
    COOL = "cool"
    COLD = "cold"


@dataclass
class ClothingSuggestion:
    layers: list = field(default_factory=list)
    materials: list = field(default_factory=list)
    thickness: int = 3
    need_rain_gear: bool = False
    need_sun_protection: bool = False
    notes: str = ""


@dataclass
class WeatherData:
    city: str
    country: str
    timestamp: datetime
    
    temperature_current: float
    temperature_feels_like: float
    temperature_min: float
    temperature_max: float
    temperature_category: TemperatureCategory
    
    weather_id: int
    weather_main: str
    weather_description: str
    weather_icon: str
    weather_condition: WeatherCondition
    
    humidity: int
    pressure: int
    wind_speed: float
    cloud_coverage: int
    
    sunrise: Optional[datetime]
    sunset: Optional[datetime]
    
    clothing_suggestion: ClothingSuggestion
    
    is_mock: bool = False


class WeatherService(BaseService):
    def __init__(self, api_key: Optional[str] = None):
        super().__init__("WeatherService")
        self._api_key = api_key or config.WEATHER_API_KEY
        self._base_url = config.WEATHER_API_URL
        self._units = config.WEATHER_API_UNITS
        self._use_mock = self._api_key == "YOUR_API_KEY_HERE"
    
    def _do_initialize(self) -> ServiceResult[bool]:
        if self._use_mock:
            self._logger.warning("Using mock weather data (API key not configured)")
        else:
            if not HAS_REQUESTS:
                raise ConfigurationError(
                    message="requests库未安装，无法调用天气API",
                    detail={"required": "requests"}
                )
        
        return ServiceResult.ok(True)
    
    def _do_shutdown(self) -> ServiceResult[bool]:
        return ServiceResult.ok(True)
    
    def get_weather_by_city(
        self,
        city_name: str,
        country_code: str = "CN"
    ) -> ServiceResult[WeatherData]:
        self._check_initialized()
        
        try:
            validate_not_empty(city_name, "城市名称")
            
            if self._use_mock:
                return self._get_mock_weather(city_name)
            
            if not HAS_REQUESTS:
                raise WeatherNetworkError(
                    message="requests库未安装",
                    detail={"required": "requests"}
                )
            
            params = {
                "q": f"{city_name},{country_code}",
                "appid": self._api_key,
                "units": self._units,
                "lang": "zh_cn"
            }
            
            self._logger.info(f"Fetching weather for city: {city_name}")
            
            try:
                response = requests.get(
                    self._base_url,
                    params=params,
                    timeout=10
                )
                
                if response.status_code == 401:
                    raise WeatherAuthError(
                        message="API认证失败，请检查API Key",
                        detail={"status_code": 401}
                    )
                
                if response.status_code != 200:
                    raise WeatherAPIError(
                        message=f"API返回错误状态码: {response.status_code}",
                        detail={"status_code": response.status_code, "response": response.text}
                    )
                
                data = response.json()
                self._logger.debug(f"Weather API response received for {city_name}")
                
                return self._parse_weather_response(data, is_mock=False)
                
            except requests.exceptions.Timeout:
                raise WeatherNetworkError(
                    message="天气API请求超时",
                    detail={"timeout_seconds": 10}
                )
            except requests.exceptions.ConnectionError:
                raise WeatherNetworkError(
                    message="无法连接到天气API服务器"
                )
            except requests.exceptions.RequestException as e:
                raise WeatherNetworkError(
                    message=f"天气API请求失败: {str(e)}"
                )
                
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_weather_by_coords(
        self,
        latitude: float,
        longitude: float
    ) -> ServiceResult[WeatherData]:
        self._check_initialized()
        
        try:
            validate_in_range(latitude, -90.0, 90.0, "纬度")
            validate_in_range(longitude, -180.0, 180.0, "经度")
            
            if self._use_mock:
                return self._get_mock_weather(f"{latitude},{longitude}")
            
            params = {
                "lat": latitude,
                "lon": longitude,
                "appid": self._api_key,
                "units": self._units,
                "lang": "zh_cn"
            }
            
            self._logger.info(f"Fetching weather for coords: {latitude}, {longitude}")
            
            response = requests.get(
                self._base_url,
                params=params,
                timeout=10
            )
            
            if response.status_code != 200:
                raise WeatherAPIError(
                    message=f"API返回错误状态码: {response.status_code}"
                )
            
            data = response.json()
            return self._parse_weather_response(data, is_mock=False)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def _parse_weather_response(
        self,
        data: Dict[str, Any],
        is_mock: bool = False
    ) -> ServiceResult[WeatherData]:
        try:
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
            
            temp_category = self._get_temperature_category(temp)
            weather_condition = self._get_weather_condition(weather_id)
            
            sunrise = sys.get("sunrise")
            sunset = sys.get("sunset")
            
            clothing_suggestion = self._generate_clothing_suggestion(
                temp, weather_id, humidity
            )
            
            result = WeatherData(
                city=data.get("name", "未知城市"),
                country=sys.get("country", ""),
                timestamp=datetime.now(),
                temperature_current=round(temp, 1),
                temperature_feels_like=round(feels_like, 1),
                temperature_min=round(temp_min, 1),
                temperature_max=round(temp_max, 1),
                temperature_category=temp_category,
                weather_id=weather_id,
                weather_main=weather_main,
                weather_description=weather_description,
                weather_icon=weather_icon,
                weather_condition=weather_condition,
                humidity=humidity,
                pressure=pressure,
                wind_speed=wind_speed,
                cloud_coverage=cloud_coverage,
                sunrise=datetime.fromtimestamp(sunrise) if sunrise else None,
                sunset=datetime.fromtimestamp(sunset) if sunset else None,
                clothing_suggestion=clothing_suggestion,
                is_mock=is_mock
            )
            
            return ServiceResult.ok(result)
            
        except Exception as e:
            raise WeatherDataError(
                message=f"天气数据解析失败",
                detail={"error": str(e)}
            ) from e
    
    def _get_temperature_category(self, temp: float) -> TemperatureCategory:
        for category, (min_temp, max_temp) in config.TEMPERATURE_RANGES.items():
            if min_temp <= temp < max_temp:
                return TemperatureCategory(category)
        return TemperatureCategory.COOL
    
    def _get_weather_condition(self, weather_id: int) -> WeatherCondition:
        if 200 <= weather_id < 300:
            return WeatherCondition.THUNDERSTORM
        elif 300 <= weather_id < 400:
            return WeatherCondition.DRIZZLE
        elif 500 <= weather_id < 600:
            return WeatherCondition.RAIN
        elif 600 <= weather_id < 700:
            return WeatherCondition.SNOW
        elif 700 <= weather_id < 800:
            return WeatherCondition.ATMOSPHERE
        elif weather_id == 800:
            return WeatherCondition.CLEAR
        elif 800 < weather_id < 900:
            return WeatherCondition.CLOUDY
        else:
            return WeatherCondition.UNKNOWN
    
    def _generate_clothing_suggestion(
        self,
        temp: float,
        weather_id: int,
        humidity: int
    ) -> ClothingSuggestion:
        suggestion = ClothingSuggestion()
        
        is_raining = 200 <= weather_id < 600
        is_clear = weather_id == 800
        
        if is_raining:
            suggestion.need_rain_gear = True
        
        if is_clear:
            suggestion.need_sun_protection = True
        
        if temp >= 25:
            suggestion.thickness = 1
            suggestion.layers = ["单层"]
            suggestion.materials = ["棉麻", "雪纺", "真丝", "透气速干"]
            suggestion.notes = "天气炎热，选择轻薄透气的衣物。"
        elif 15 <= temp < 25:
            suggestion.thickness = 2
            suggestion.layers = ["单层或薄外套"]
            suggestion.materials = ["棉", "针织", "薄羊毛"]
            suggestion.notes = "气候宜人，可搭配薄外套。"
        elif 5 <= temp < 15:
            suggestion.thickness = 3
            suggestion.layers = ["内搭 + 外套", "两件套"]
            suggestion.materials = ["羊毛", "厚棉", "混纺"]
            suggestion.notes = "天气较凉，建议叠穿，方便随时增减。"
        else:
            suggestion.thickness = 4
            suggestion.layers = ["多层穿搭", "保暖内衣 + 毛衣 + 厚外套"]
            suggestion.materials = ["羽绒", "羊毛", "羊绒", "厚呢料"]
            suggestion.notes = "天气寒冷，注意保暖，选择保暖性好的材质。"
        
        if is_raining:
            suggestion.notes += " 今日有降水，建议携带雨具。"
        
        if humidity > 70:
            suggestion.notes += " 空气湿度较高，选择透气性好的衣物。"
        
        return suggestion
    
    def _get_mock_weather(self, location: str) -> ServiceResult[WeatherData]:
        self._logger.info(f"Generating mock weather for: {location}")
        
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
        
        random.seed(hash(location) % (2 ** 32))
        
        temp = base_temp + (random.randint(0, temp_range) - temp_range / 2)
        feels_like = temp + (random.randint(0, 4) - 2)
        
        weather_types = [
            (800, "Clear", "晴朗", "01d"),
            (801, "Clouds", "多云", "02d"),
            (803, "Clouds", "阴", "04d"),
            (500, "Rain", "小雨", "10d"),
        ]
        
        weather_index = random.randint(0, len(weather_types) - 1)
        weather_id, weather_main, weather_desc, weather_icon = weather_types[weather_index]
        
        humidity = 50 + random.randint(0, 30)
        
        mock_data = {
            "name": location if len(location) < 20 else "当前位置",
            "sys": {"country": "CN", "sunrise": int(datetime.now().replace(hour=6, minute=30).timestamp()),
                     "sunset": int(datetime.now().replace(hour=17, minute=30).timestamp())},
            "main": {
                "temp": temp,
                "feels_like": feels_like,
                "temp_min": temp - 3,
                "temp_max": temp + 5,
                "humidity": humidity,
                "pressure": 1013
            },
            "weather": [{"id": weather_id, "main": weather_main, "description": weather_desc, "icon": weather_icon}],
            "wind": {"speed": 2.5},
            "clouds": {"all": 40 if weather_id >= 800 else 75}
        }
        
        return self._parse_weather_response(mock_data, is_mock=True)
    
    def is_raining(self, weather_data: WeatherData) -> bool:
        return weather_data.weather_condition in [
            WeatherCondition.RAIN,
            WeatherCondition.DRIZZLE,
            WeatherCondition.THUNDERSTORM
        ]
    
    def is_snowing(self, weather_data: WeatherData) -> bool:
        return weather_data.weather_condition == WeatherCondition.SNOW
    
    def is_cold(self, weather_data: WeatherData) -> bool:
        return weather_data.temperature_category in [
            TemperatureCategory.COLD,
            TemperatureCategory.COOL
        ]
    
    def is_hot(self, weather_data: WeatherData) -> bool:
        return weather_data.temperature_category in [
            TemperatureCategory.HOT,
            TemperatureCategory.WARM
        ]
    
    def get_ideal_thickness(self, weather_data: WeatherData) -> int:
        temp = weather_data.temperature_current
        
        if temp >= 25:
            return 1
        elif temp >= 18:
            return 2
        elif temp >= 10:
            return 3
        elif temp >= 0:
            return 4
        else:
            return 5
