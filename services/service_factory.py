from typing import Dict, Type, Optional, Any, TypeVar
from threading import Lock
from dataclasses import dataclass
from datetime import datetime

from .base_service import BaseService, ServiceResult
from .image_service import ImageService
from .weather_service import WeatherService
from .recommendation_service import RecommendationService
from .data_service import DataService
from core import get_logger, log_exception, WardrobeException

T = TypeVar('T', bound=BaseService)


class ServiceFactory:
    _instance: Optional['ServiceFactory'] = None
    _lock: Lock = Lock()
    
    def __new__(cls) -> 'ServiceFactory':
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._logger = get_logger("ServiceFactory")
        self._services: Dict[str, BaseService] = {}
        self._service_types: Dict[str, Type[BaseService]] = {
            "image": ImageService,
            "weather": WeatherService,
            "recommendation": RecommendationService,
            "data": DataService
        }
        self._initialized = True
        self._logger.info("ServiceFactory initialized")
    
    def get_service(self, service_name: str) -> BaseService:
        if service_name in self._services:
            return self._services[service_name]
        
        if service_name not in self._service_types:
            raise ValueError(f"Unknown service: {service_name}")
        
        service_type = self._service_types[service_name]
        service = service_type()
        
        init_result = service.initialize()
        if not init_result.success:
            self._logger.error(f"Failed to initialize service {service_name}: {init_result.error_message}")
            raise WardrobeException(
                message=f"服务初始化失败: {service_name}",
                detail={"error": init_result.error_message}
            )
        
        self._services[service_name] = service
        self._logger.info(f"Service '{service_name}' created and initialized")
        
        return service
    
    def get_image_service(self) -> ImageService:
        return self.get_service("image")  # type: ignore
    
    def get_weather_service(self) -> WeatherService:
        return self.get_service("weather")  # type: ignore
    
    def get_recommendation_service(self) -> RecommendationService:
        return self.get_service("recommendation")  # type: ignore
    
    def get_data_service(self) -> DataService:
        return self.get_service("data")  # type: ignore
    
    def register_service(self, service_name: str, service_type: Type[BaseService]) -> None:
        self._service_types[service_name] = service_type
        self._logger.info(f"Service type '{service_name}' registered")
    
    def shutdown_all(self) -> ServiceResult[bool]:
        self._logger.info("Shutting down all services...")
        
        errors = []
        for name, service in self._services.items():
            try:
                result = service.shutdown()
                if not result.success:
                    errors.append(f"{name}: {result.error_message}")
            except Exception as e:
                errors.append(f"{name}: {str(e)}")
                log_exception(e)
        
        self._services.clear()
        
        if errors:
            return ServiceResult.fail(
                error_message="部分服务关闭失败",
                detail={"errors": errors}
            )
        
        self._logger.info("All services shut down successfully")
        return ServiceResult.ok(True)
    
    def is_service_initialized(self, service_name: str) -> bool:
        return service_name in self._services
    
    def get_initialized_services(self) -> Dict[str, BaseService]:
        return self._services.copy()


def get_service(service_name: str) -> BaseService:
    factory = ServiceFactory()
    return factory.get_service(service_name)


def get_image_service() -> ImageService:
    factory = ServiceFactory()
    return factory.get_image_service()


def get_weather_service() -> WeatherService:
    factory = ServiceFactory()
    return factory.get_weather_service()


def get_recommendation_service() -> RecommendationService:
    factory = ServiceFactory()
    return factory.get_recommendation_service()


def get_data_service() -> DataService:
    factory = ServiceFactory()
    return factory.get_data_service()
