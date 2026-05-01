#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
UI常量定义
消除魔法数字，集中管理所有UI相关的常量
"""

from typing import Dict, List, Tuple


class UIConstants:
    WINDOW_MIN_WIDTH = 1400
    WINDOW_MIN_HEIGHT = 900
    
    CLOTHING_CARD_MIN_WIDTH = 150
    CLOTHING_CARD_MIN_HEIGHT = 200
    CLOTHING_CARD_MAX_WIDTH = 200
    CLOTHING_CARD_MAX_HEIGHT = 280
    CLOTHING_CARD_IMAGE_SIZE = 130
    CLOTHING_CARD_LAYOUT_MARGIN = 5
    CLOTHING_CARD_LAYOUT_SPACING = 5
    
    IMAGE_PREVIEW_WIDTH = 300
    IMAGE_PREVIEW_HEIGHT = 400
    IMAGE_PREVIEW_SCALE_WIDTH = 280
    IMAGE_PREVIEW_SCALE_HEIGHT = 380
    
    RECOMMENDATION_ITEM_IMAGE_WIDTH = 100
    RECOMMENDATION_ITEM_IMAGE_HEIGHT = 120
    
    VIRTUAL_TRYON_CANVAS_WIDTH = 400
    VIRTUAL_TRYON_CANVAS_HEIGHT = 600
    VIRTUAL_TRYON_ITEM_LIST_WIDTH = 300
    VIRTUAL_TRYON_ITEM_ICON_SIZE = 80
    
    VIRTUAL_TRYON_OFFSET_TOP_Y = 50
    VIRTUAL_TRYON_OFFSET_BOTTOM_Y = 200
    VIRTUAL_TRYON_OFFSET_OUTERWEAR_Y = 40
    VIRTUAL_TRYON_OFFSET_SHOES_Y = 450
    VIRTUAL_TRYON_DEFAULT_SCALE = 1.0
    
    ANALYTICS_CANVAS_WIDTH = 10
    ANALYTICS_CANVAS_HEIGHT = 8
    ANALYTICS_CANVAS_DPI = 100
    
    STATUS_MESSAGE_DURATION_SHORT = 3000
    STATUS_MESSAGE_DURATION_MEDIUM = 5000
    STATUS_MESSAGE_DURATION_LONG = 10000
    
    WARDROBE_ITEMS_PER_ROW = 5
    
    PRICE_SPIN_MIN = 0
    PRICE_SPIN_MAX = 100000
    PRICE_SPIN_DECIMALS = 2
    
    THICKNESS_SPIN_MIN = 1
    THICKNESS_SPIN_MAX = 5
    THICKNESS_SPIN_DEFAULT = 3
    
    RECOMMENDATION_COUNT_MIN = 1
    RECOMMENDATION_COUNT_MAX = 10
    RECOMMENDATION_COUNT_DEFAULT = 3
    
    SUGGESTION_TEXT_MAX_LENGTH = 50
    
    BODY_OUTLINE_HEAD_RADIUS = 40
    BODY_OUTLINE_HEAD_Y = 20
    BODY_OUTLINE_TORSO_START_Y = 100
    BODY_OUTLINE_TORSO_END_Y = 300
    BODY_OUTLINE_ARM_LENGTH = 100
    BODY_OUTLINE_LEG_LENGTH = 200
    BODY_OUTLINE_LEG_WIDTH = 60


class StyleConstants:
    COLOR_LIGHT_GRAY = "#f0f0f0"
    COLOR_MEDIUM_GRAY = "#999999"
    COLOR_DARK_GRAY = "#666666"
    COLOR_BORDER_GRAY = "#cccccc"
    COLOR_TEXT_BLACK = "#333333"
    
    COLOR_PRIMARY_BLUE = "#3498db"
    COLOR_SUCCESS_GREEN = "#2ecc71"
    COLOR_DANGER_RED = "#e74c3c"
    COLOR_WARNING_ORANGE = "#f39c12"
    COLOR_INFO_CYAN = "#1abc9c"
    COLOR_PURPLE = "#9b59b6"
    
    COLOR_WHITE = "#FFFFFF"
    COLOR_BLACK = "#000000"
    
    STYLE_IMAGE_PREVIEW_DEFAULT = f"background-color: {COLOR_LIGHT_GRAY}; border: 2px dashed {COLOR_MEDIUM_GRAY};"
    STYLE_IMAGE_PREVIEW_LOADED = f"border: 1px solid {COLOR_BORDER_GRAY};"
    STYLE_IMAGE_LABEL_DEFAULT = f"background-color: {COLOR_LIGHT_GRAY}; border: 1px solid {COLOR_BORDER_GRAY};"
    
    STYLE_CANVAS_BACKGROUND = f"background-color: #f5f5f5; border: 1px solid {COLOR_BORDER_GRAY};"
    
    STYLE_RECOMMENDATION_GROUP = f"""
        QGroupBox {{
            font-weight: bold;
            border: 2px solid {COLOR_PRIMARY_BLUE};
            border-radius: 8px;
            margin-top: 10px;
            padding-top: 10px;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 3px 0 3px;
        }}
    """
    
    STYLE_NO_ITEMS_LABEL = f"font-size: 16px; color: {COLOR_MEDIUM_GRAY}; padding: 50px;"
    
    STYLE_TEMPERATURE_LABEL = "font-size: 14px; font-weight: bold;"
    STYLE_SUGGESTION_LABEL = f"color: {COLOR_DARK_GRAY};"
    STYLE_REASON_LABEL = f"color: {COLOR_DARK_GRAY}; font-weight: normal;"
    
    CHART_COLORS = [
        COLOR_PRIMARY_BLUE,
        COLOR_SUCCESS_GREEN,
        COLOR_DANGER_RED,
        COLOR_WARNING_ORANGE,
        COLOR_PURPLE,
        COLOR_INFO_CYAN
    ]
    
    CHART_COLOR_MAP = {
        "黑色": "#000000",
        "白色": "#FFFFFF",
        "灰色": "#808080",
        "红色": "#FF0000",
        "蓝色": "#0000FF",
        "绿色": "#008000",
        "黄色": "#FFFF00",
        "橙色": "#FFA500",
        "紫色": "#800080",
        "粉色": "#FFC0CB",
        "棕色": "#A52A2A",
        "米色": "#F5F5DC"
    }
    
    USAGE_BIN_COLORS = [
        COLOR_DANGER_RED,
        "#e67e22",
        COLOR_WARNING_ORANGE,
        "#27ae60",
        COLOR_SUCCESS_GREEN,
        COLOR_INFO_CYAN
    ]


class CategoryMappings:
    CHINESE_TO_ENGLISH = {
        "上衣": "top",
        "下装": "bottom",
        "外套": "outerwear",
        "鞋子": "shoes",
        "配饰": "accessories"
    }
    
    ENGLISH_TO_CHINESE = {
        "top": "上衣",
        "bottom": "下装",
        "outerwear": "外套",
        "shoes": "鞋子",
        "accessories": "配饰"
    }
    
    RECOMMENDATION_FACTOR_NAMES = {
        "scene_match": "场景匹配",
        "temperature_match": "温度匹配",
        "color_match": "颜色搭配",
        "usage_frequency": "使用频率",
        "last_worn": "最近穿着"
    }
    
    USAGE_BINS = [
        (0, 1, "0次"),
        (1, 5, "1-4次"),
        (5, 10, "5-9次"),
        (10, 20, "10-19次"),
        (20, 50, "20-49次"),
        (50, float('inf'), "50次以上")
    ]
    
    CITIES = [
        "北京", "上海", "广州", "深圳", "杭州",
        "成都", "武汉", "南京"
    ]
    
    SEASONS = ["四季", "春季", "夏季", "秋季", "冬季"]


ui_constants = UIConstants()
style_constants = StyleConstants()
category_mappings = CategoryMappings()
