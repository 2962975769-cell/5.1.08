#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
样式管理类
统一管理UI组件的样式配置
"""

from typing import Dict, Optional
from .constants import style_constants


class StyleManager:
    _instance: Optional['StyleManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_styles()
        return cls._instance
    
    def _init_styles(self):
        self._colors = {
            'light_gray': style_constants.COLOR_LIGHT_GRAY,
            'medium_gray': style_constants.COLOR_MEDIUM_GRAY,
            'dark_gray': style_constants.COLOR_DARK_GRAY,
            'border_gray': style_constants.COLOR_BORDER_GRAY,
            'text_black': style_constants.COLOR_TEXT_BLACK,
            'primary_blue': style_constants.COLOR_PRIMARY_BLUE,
            'success_green': style_constants.COLOR_SUCCESS_GREEN,
            'danger_red': style_constants.COLOR_DANGER_RED,
            'warning_orange': style_constants.COLOR_WARNING_ORANGE,
            'info_cyan': style_constants.COLOR_INFO_CYAN,
            'purple': style_constants.COLOR_PURPLE,
            'white': style_constants.COLOR_WHITE,
            'black': style_constants.COLOR_BLACK,
        }
        
        self._styles = {
            'image_preview_default': style_constants.STYLE_IMAGE_PREVIEW_DEFAULT,
            'image_preview_loaded': style_constants.STYLE_IMAGE_PREVIEW_LOADED,
            'image_label_default': style_constants.STYLE_IMAGE_LABEL_DEFAULT,
            'canvas_background': style_constants.STYLE_CANVAS_BACKGROUND,
            'recommendation_group': style_constants.STYLE_RECOMMENDATION_GROUP,
            'no_items_label': style_constants.STYLE_NO_ITEMS_LABEL,
            'temperature_label': style_constants.STYLE_TEMPERATURE_LABEL,
            'suggestion_label': style_constants.STYLE_SUGGESTION_LABEL,
            'reason_label': style_constants.STYLE_REASON_LABEL,
        }
    
    def get_color(self, color_name: str) -> str:
        return self._colors.get(color_name, style_constants.COLOR_MEDIUM_GRAY)
    
    def get_style(self, style_name: str) -> str:
        return self._styles.get(style_name, "")
    
    def apply_style(self, widget, style_name: str) -> None:
        style = self.get_style(style_name)
        if style:
            widget.setStyleSheet(style)
    
    def get_chart_colors(self) -> list:
        return list(style_constants.CHART_COLORS)
    
    def get_color_hex(self, color_name: str) -> str:
        return style_constants.CHART_COLOR_MAP.get(color_name, "#808080")
    
    def get_usage_bin_color(self, bin_index: int) -> str:
        colors = style_constants.USAGE_BIN_COLORS
        return colors[bin_index % len(colors)]
    
    def build_bordered_style(
        self,
        background_color: str = None,
        border_color: str = None,
        border_width: int = 1,
        border_style: str = "solid",
        radius: int = 0
    ) -> str:
        parts = []
        if background_color:
            parts.append(f"background-color: {background_color};")
        if border_color:
            parts.append(f"border: {border_width}px {border_style} {border_color};")
        if radius > 0:
            parts.append(f"border-radius: {radius}px;")
        return " ".join(parts)
    
    def build_label_style(
        self,
        font_size: int = None,
        font_weight: str = None,
        color: str = None,
        alignment: str = None
    ) -> str:
        parts = []
        if font_size:
            parts.append(f"font-size: {font_size}px;")
        if font_weight:
            parts.append(f"font-weight: {font_weight};")
        if color:
            parts.append(f"color: {color};")
        return " ".join(parts)
    
    def build_group_box_style(self, border_color: str, title_padding: int = 10) -> str:
        return f"""
            QGroupBox {{
                font-weight: bold;
                border: 2px solid {border_color};
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: {title_padding}px;
                padding: 0 3px 0 3px;
            }}
        """


style_manager = StyleManager()
