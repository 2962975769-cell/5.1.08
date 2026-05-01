import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
from enum import Enum

class LogLevel(Enum):
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL

_logger_instance: Optional[logging.Logger] = None

def setup_logger(
    name: str = "wardrobe_system",
    log_level: LogLevel = LogLevel.INFO,
    log_to_file: bool = True,
    log_dir: Optional[Path] = None,
    log_format: Optional[str] = None
) -> logging.Logger:
    global _logger_instance
    
    if _logger_instance is not None:
        return _logger_instance
    
    logger = logging.getLogger(name)
    logger.setLevel(log_level.value)
    
    if log_format is None:
        log_format = (
            "%(asctime)s | %(levelname)-8s | %(name)s | "
            "%(module)s:%(lineno)d | %(message)s"
        )
    
    formatter = logging.Formatter(log_format, datefmt="%Y-%m-%d %H:%M:%S")
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level.value)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    if log_to_file:
        if log_dir is None:
            log_dir = Path(__file__).parent.parent / "logs"
        
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / f"wardrobe_{datetime.now().strftime('%Y%m%d')}.log"
        
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(log_level.value)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    _logger_instance = logger
    
    logger.info(f"Logger initialized. Log file: {log_file if log_to_file else 'None'}")
    
    return logger

def get_logger(name: Optional[str] = None) -> logging.Logger:
    global _logger_instance
    
    if _logger_instance is None:
        _logger_instance = setup_logger()
    
    if name:
        return logging.getLogger(name)
    
    return _logger_instance

def log_execution(logger_name: Optional[str] = None, level: LogLevel = LogLevel.DEBUG):
    def decorator(func):
        import functools
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(logger_name or func.__module__)
            logger.log(
                level.value,
                f"Entering {func.__name__} with args={args}, kwargs={kwargs}"
            )
            
            try:
                result = func(*args, **kwargs)
                logger.log(
                    level.value,
                    f"Exiting {func.__name__} with result type: {type(result).__name__}"
                )
                return result
            except Exception as e:
                logger.error(
                    f"Exception in {func.__name__}: {type(e).__name__}: {e}",
                    exc_info=True
                )
                raise
        
        return wrapper
    return decorator
