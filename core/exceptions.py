import traceback
from typing import Optional, Any, Dict, Callable, TypeVar
from functools import wraps

from .logger import get_logger

T = TypeVar('T')

class WardrobeException(Exception):
    error_code: str = "E0000"
    message: str = "系统内部错误"
    
    def __init__(self, message: Optional[str] = None, detail: Optional[Dict[str, Any]] = None):
        if message:
            self.message = message
        self.detail = detail or {}
        super().__init__(self.message)
    
    def __str__(self) -> str:
        base_str = f"[{self.error_code}] {self.message}"
        if self.detail:
            base_str += f" | Details: {self.detail}"
        return base_str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_code": self.error_code,
            "message": self.message,
            "detail": self.detail
        }

class ConfigurationError(WardrobeException):
    error_code = "E0001"
    message = "配置错误"

class ValidationError(WardrobeException):
    error_code = "E0002"
    message = "数据验证失败"

class DatabaseError(WardrobeException):
    error_code = "E0101"
    message = "数据库操作错误"

class DatabaseConnectionError(DatabaseError):
    error_code = "E0102"
    message = "数据库连接失败"

class DatabaseQueryError(DatabaseError):
    error_code = "E0103"
    message = "数据库查询错误"

class ImageProcessingError(WardrobeException):
    error_code = "E0201"
    message = "图像处理错误"

class ImageLoadError(ImageProcessingError):
    error_code = "E0202"
    message = "图像加载失败"

class ImageSegmentationError(ImageProcessingError):
    error_code = "E0203"
    message = "图像分割失败"

class ColorClassificationError(ImageProcessingError):
    error_code = "E0204"
    message = "颜色分类失败"

class WeatherAPIError(WardrobeException):
    error_code = "E0301"
    message = "天气API调用失败"

class WeatherNetworkError(WeatherAPIError):
    error_code = "E0302"
    message = "天气API网络连接失败"

class WeatherAuthError(WeatherAPIError):
    error_code = "E0303"
    message = "天气API认证失败"

class WeatherDataError(WeatherAPIError):
    error_code = "E0304"
    message = "天气数据解析失败"

class RecommendationError(WardrobeException):
    error_code = "E0401"
    message = "推荐算法错误"

class InsufficientDataError(RecommendationError):
    error_code = "E0402"
    message = "数据不足，无法生成推荐"

class InvalidSceneError(RecommendationError):
    error_code = "E0403"
    message = "无效的场景类型"

class ServiceUnavailableError(WardrobeException):
    error_code = "E0501"
    message = "服务暂时不可用"

class OutOfMemoryError(ServiceUnavailableError):
    error_code = "E0502"
    message = "内存不足"

def log_exception(
    exception: Exception,
    logger_name: Optional[str] = None,
    level: str = "error"
) -> None:
    logger = get_logger(logger_name)
    
    log_func = getattr(logger, level, logger.error)
    
    if isinstance(exception, WardrobeException):
        log_func(f"WardrobeException: {exception}")
        if exception.detail:
            log_func(f"Exception details: {exception.detail}")
    else:
        log_func(f"Unhandled exception: {type(exception).__name__}: {exception}")
    
    logger.debug("Stack trace:", exc_info=True)

def handle_exception(
    exception: Exception,
    logger_name: Optional[str] = None,
    reraise: bool = True,
    default_return: Any = None
) -> Any:
    log_exception(exception, logger_name)
    
    if reraise:
        if isinstance(exception, WardrobeException):
            raise
        else:
            raise WardrobeException(
                message=str(exception),
                detail={"original_error": type(exception).__name__}
            ) from exception
    
    return default_return

def service_exception_handler(
    logger_name: Optional[str] = None,
    default_return: Any = None
):
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                return handle_exception(
                    e,
                    logger_name=logger_name or func.__module__,
                    reraise=False,
                    default_return=default_return
                )
        return wrapper
    return decorator

def validate_not_none(value: Any, field_name: str) -> None:
    if value is None:
        raise ValidationError(
            message=f"{field_name} 不能为空",
            detail={"field": field_name}
        )

def validate_in_range(value: float, min_val: float, max_val: float, field_name: str) -> None:
    if not (min_val <= value <= max_val):
        raise ValidationError(
            message=f"{field_name} 必须在 [{min_val}, {max_val}] 范围内",
            detail={"field": field_name, "value": value, "min": min_val, "max": max_val}
        )

def validate_not_empty(value: str, field_name: str) -> None:
    if not value or not value.strip():
        raise ValidationError(
            message=f"{field_name} 不能为空或空白",
            detail={"field": field_name}
        )

def validate_file_exists(file_path: str, field_name: str) -> None:
    from pathlib import Path
    
    path = Path(file_path)
    if not path.exists():
        raise ValidationError(
            message=f"{field_name} 文件不存在: {file_path}",
            detail={"field": field_name, "path": file_path}
        )
    
    if not path.is_file():
        raise ValidationError(
            message=f"{field_name} 不是文件: {file_path}",
            detail={"field": field_name, "path": file_path}
        )
