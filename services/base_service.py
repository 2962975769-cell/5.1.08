from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Generic, TypeVar, Optional, Dict, Any
from datetime import datetime

from core import get_logger, WardrobeException, log_exception

T = TypeVar('T')

@dataclass
class ServiceResult(Generic[T]):
    success: bool = True
    data: Optional[T] = None
    error_message: str = ""
    error_code: str = ""
    detail: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "data": self.data,
            "error_message": self.error_message,
            "error_code": self.error_code,
            "detail": self.detail,
            "timestamp": self.timestamp.isoformat()
        }
    
    @classmethod
    def ok(cls, data: T = None) -> 'ServiceResult[T]':
        return cls(success=True, data=data)
    
    @classmethod
    def fail(cls, error_message: str, error_code: str = "", detail: Dict[str, Any] = None) -> 'ServiceResult[T]':
        return cls(
            success=False,
            error_message=error_message,
            error_code=error_code,
            detail=detail or {}
        )
    
    @classmethod
    def from_exception(cls, exception: Exception) -> 'ServiceResult[T]':
        if isinstance(exception, WardrobeException):
            return cls.fail(
                error_message=exception.message,
                error_code=exception.error_code,
                detail=exception.detail
            )
        else:
            return cls.fail(
                error_message=str(exception),
                error_code="E0000",
                detail={"original_error": type(exception).__name__}
            )

class BaseService(ABC):
    def __init__(self, service_name: Optional[str] = None):
        self._service_name = service_name or self.__class__.__name__
        self._logger = get_logger(self._service_name)
        self._initialized = False
    
    @property
    def logger(self):
        return self._logger
    
    @property
    def service_name(self):
        return self._service_name
    
    def initialize(self) -> ServiceResult[bool]:
        try:
            self._logger.info(f"Initializing {self._service_name}...")
            result = self._do_initialize()
            self._initialized = result.success
            self._logger.info(f"{self._service_name} initialized successfully: {result.success}")
            return result
        except Exception as e:
            self._logger.error(f"Failed to initialize {self._service_name}: {e}")
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    @abstractmethod
    def _do_initialize(self) -> ServiceResult[bool]:
        pass
    
    def shutdown(self) -> ServiceResult[bool]:
        try:
            self._logger.info(f"Shutting down {self._service_name}...")
            result = self._do_shutdown()
            self._initialized = False
            self._logger.info(f"{self._service_name} shut down successfully")
            return result
        except Exception as e:
            self._logger.error(f"Failed to shut down {self._service_name}: {e}")
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    @abstractmethod
    def _do_shutdown(self) -> ServiceResult[bool]:
        pass
    
    def is_initialized(self) -> bool:
        return self._initialized
    
    def _check_initialized(self) -> None:
        if not self._initialized:
            raise RuntimeError(f"Service {self._service_name} is not initialized")
