#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
UI工具类
提供图片加载、样式应用、字符串处理等通用功能
"""

from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

from PyQt5.QtWidgets import QLabel
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap

from config import config
from .constants import ui_constants, style_constants, category_mappings
from core import get_logger


class ImageLoader:
    _logger = get_logger("ImageLoader")
    
    @classmethod
    def load_pixmap(
        cls,
        image_path: str,
        width: int,
        height: int,
        keep_aspect_ratio: bool = True
    ) -> Optional[QPixmap]:
        if not image_path or not Path(image_path).exists():
            return None
        
        try:
            pixmap = QPixmap(image_path)
            if pixmap.isNull():
                cls._logger.warning(f"Failed to load image (null pixmap): {image_path}")
                return None
            
            if keep_aspect_ratio:
                scaled = pixmap.scaled(
                    width, height,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
            else:
                scaled = pixmap.scaled(
                    width, height,
                    Qt.IgnoreAspectRatio,
                    Qt.SmoothTransformation
                )
            
            return scaled
            
        except Exception as e:
            cls._logger.error(f"Failed to load image {image_path}: {e}")
            return None
    
    @classmethod
    def load_to_label(
        cls,
        label: QLabel,
        image_path: str,
        width: int,
        height: int,
        default_text: str = "无图片",
        error_text: str = "加载失败"
    ) -> None:
        pixmap = cls.load_pixmap(image_path, width, height)
        
        if pixmap is not None:
            label.setPixmap(pixmap)
            label.setStyleSheet("")
        else:
            label.setText(default_text if image_path else error_text)
    
    @classmethod
    def generate_image_filename(cls, name: str) -> str:
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        safe_name = "".join(c if c.isalnum() or c in "-_ " else "_" for c in name)
        safe_name = safe_name.strip() or "unnamed"
        return f"{timestamp}_{safe_name}.png"
    
    @classmethod
    def generate_output_path(cls, name: str) -> Path:
        filename = cls.generate_image_filename(name)
        return config.images_dir / filename


class StringUtils:
    @staticmethod
    def parse_tags(tags_str: str) -> List[str]:
        if not tags_str or not tags_str.strip():
            return []
        return [t.strip() for t in tags_str.split(",") if t.strip()]
    
    @staticmethod
    def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
        if len(text) <= max_length:
            return text
        return text[:max_length] + suffix
    
    @staticmethod
    def generate_outfit_name(
        scene_name: str,
        items: List[Any],
        max_items: int = 2
    ) -> str:
        name_parts = []
        for item in items:
            if item and hasattr(item, 'name') and item.name:
                name_parts.append(item.name)
        
        if name_parts:
            joined = " + ".join(name_parts[:max_items])
            return f"{scene_name}穿搭 - {joined}"
        return f"{scene_name}穿搭"


class CategoryUtils:
    @staticmethod
    def to_english(chinese_name: str) -> str:
        return category_mappings.CHINESE_TO_ENGLISH.get(chinese_name, chinese_name)
    
    @staticmethod
    def to_chinese(english_name: str) -> str:
        return category_mappings.ENGLISH_TO_CHINESE.get(english_name, english_name)
    
    @staticmethod
    def translate_all(chinese_names: List[str]) -> Dict[str, str]:
        return {name: CategoryUtils.to_english(name) for name in chinese_names}
    
    @staticmethod
    def get_factor_name(factor_key: str) -> str:
        return category_mappings.RECOMMENDATION_FACTOR_NAMES.get(factor_key, factor_key)


class FilterUtils:
    @staticmethod
    def build_filters(
        category_text: str,
        color_text: str,
        include_all: bool = True
    ) -> Dict[str, str]:
        filters = {}
        
        if category_text and category_text != "全部":
            english_category = CategoryUtils.to_english(category_text)
            if english_category != category_text:
                filters["category"] = english_category
        
        if color_text and color_text != "全部":
            filters["color"] = color_text
        
        return filters


class ChartUtils:
    @staticmethod
    def get_usage_bin(count: int) -> str:
        for lower, upper, label in category_mappings.USAGE_BINS:
            if lower <= count < upper:
                return label
        return "未知"
    
    @staticmethod
    def get_chart_color(index: int) -> str:
        colors = style_constants.CHART_COLORS
        return colors[index % len(colors)]
    
    @staticmethod
    def get_color_hex(color_name: str) -> str:
        return style_constants.CHART_COLOR_MAP.get(color_name, "#808080")
    
    @staticmethod
    def get_usage_bin_color(bin_index: int) -> str:
        colors = style_constants.USAGE_BIN_COLORS
        return colors[bin_index % len(colors)]
