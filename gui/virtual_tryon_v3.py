#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
虚拟试衣组件（重构版）
使用统一工具类、消除魔法数字、优化异常处理
"""

from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QListWidget, QListWidgetItem, QGroupBox,
    QScrollArea, QSplitter, QFrame, QSlider, QCheckBox,
    QMessageBox, QSpinBox
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QImage, QPainter, QColor, QPen, QBrush

from config import config
from database.models import ClothingItem, Outfit
from services import ServiceResult
from core import (
    get_logger,
    log_exception,
    WardrobeException,
    DatabaseError,
    ValidationError
)

from .constants import ui_constants, style_constants, category_mappings
from .ui_utils import ImageLoader, CategoryUtils
from .style_manager import style_manager


class TryOnCanvas(QFrame):
    SLOT_NAMES = {
        "top": "上衣",
        "bottom": "下装",
        "outerwear": "外套",
        "shoes": "鞋子"
    }
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._logger = get_logger("TryOnCanvas")
        
        self.setMinimumSize(
            ui_constants.VIRTUAL_TRYON_CANVAS_WIDTH,
            ui_constants.VIRTUAL_TRYON_CANVAS_HEIGHT
        )
        style_manager.apply_style(self, 'canvas_background')
        
        self.top_item: Optional[ClothingItem] = None
        self.bottom_item: Optional[ClothingItem] = None
        self.outerwear_item: Optional[ClothingItem] = None
        self.shoes_item: Optional[ClothingItem] = None
        
        self.top_offset_x = 0
        self.top_offset_y = ui_constants.VIRTUAL_TRYON_OFFSET_TOP_Y
        self.bottom_offset_x = 0
        self.bottom_offset_y = ui_constants.VIRTUAL_TRYON_OFFSET_BOTTOM_Y
        self.outerwear_offset_x = 0
        self.outerwear_offset_y = ui_constants.VIRTUAL_TRYON_OFFSET_OUTERWEAR_Y
        self.shoes_offset_x = 0
        self.shoes_offset_y = ui_constants.VIRTUAL_TRYON_OFFSET_SHOES_Y
        
        self.scale_factor = ui_constants.VIRTUAL_TRYON_DEFAULT_SCALE
    
    def set_top(self, item: Optional[ClothingItem]) -> None:
        self.top_item = item
        self.update()
    
    def set_bottom(self, item: Optional[ClothingItem]) -> None:
        self.bottom_item = item
        self.update()
    
    def set_outerwear(self, item: Optional[ClothingItem]) -> None:
        self.outerwear_item = item
        self.update()
    
    def set_shoes(self, item: Optional[ClothingItem]) -> None:
        self.shoes_item = item
        self.update()
    
    def set_scale(self, scale: float) -> None:
        self.scale_factor = scale
        self.update()
    
    def clear_all(self) -> None:
        self.top_item = None
        self.bottom_item = None
        self.outerwear_item = None
        self.shoes_item = None
        self.update()
    
    def get_current_items(self) -> Dict[str, Optional[ClothingItem]]:
        return {
            "top": self.top_item,
            "bottom": self.bottom_item,
            "outerwear": self.outerwear_item,
            "shoes": self.shoes_item
        }
    
    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        self._draw_body_outline(painter)
        
        if self.outerwear_item:
            self._draw_item(painter, self.outerwear_item, self.outerwear_offset_x, self.outerwear_offset_y, 0.8)
        
        if self.top_item:
            self._draw_item(painter, self.top_item, self.top_offset_x, self.top_offset_y, 0.7)
        
        if self.bottom_item:
            self._draw_item(painter, self.bottom_item, self.bottom_offset_x, self.bottom_offset_y, 0.9)
        
        if self.shoes_item:
            self._draw_item(painter, self.shoes_item, self.shoes_offset_x, self.shoes_offset_y, 0.6)
        
        painter.end()
    
    def _draw_body_outline(self, painter: QPainter) -> None:
        center_x = self.width() // 2
        center_y = self.height() // 2
        
        pen = QPen(QColor(200, 200, 200), 2, Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        
        painter.drawEllipse(
            center_x - ui_constants.BODY_OUTLINE_HEAD_RADIUS,
            ui_constants.BODY_OUTLINE_HEAD_Y,
            ui_constants.BODY_OUTLINE_HEAD_RADIUS * 2,
            ui_constants.BODY_OUTLINE_HEAD_RADIUS * 2
        )
        painter.drawLine(
            center_x,
            ui_constants.BODY_OUTLINE_TORSO_START_Y,
            center_x,
            ui_constants.BODY_OUTLINE_TORSO_END_Y
        )
        painter.drawLine(
            center_x,
            ui_constants.BODY_OUTLINE_TORSO_START_Y + 20,
            center_x - ui_constants.BODY_OUTLINE_ARM_LENGTH,
            ui_constants.BODY_OUTLINE_TORSO_START_Y + 120
        )
        painter.drawLine(
            center_x,
            ui_constants.BODY_OUTLINE_TORSO_START_Y + 20,
            center_x + ui_constants.BODY_OUTLINE_ARM_LENGTH,
            ui_constants.BODY_OUTLINE_TORSO_START_Y + 120
        )
        painter.drawLine(
            center_x,
            ui_constants.BODY_OUTLINE_TORSO_END_Y,
            center_x - ui_constants.BODY_OUTLINE_LEG_WIDTH,
            ui_constants.BODY_OUTLINE_TORSO_END_Y + ui_constants.BODY_OUTLINE_LEG_LENGTH
        )
        painter.drawLine(
            center_x,
            ui_constants.BODY_OUTLINE_TORSO_END_Y,
            center_x + ui_constants.BODY_OUTLINE_LEG_WIDTH,
            ui_constants.BODY_OUTLINE_TORSO_END_Y + ui_constants.BODY_OUTLINE_LEG_LENGTH
        )
    
    def _draw_item(
        self,
        painter: QPainter,
        item: ClothingItem,
        offset_x: int,
        offset_y: int,
        scale_multiplier: float
    ) -> None:
        if not item.image_path or not Path(item.image_path).exists():
            return
        
        try:
            pixmap = QPixmap(item.image_path)
            if pixmap.isNull():
                return
            
            center_x = self.width() // 2
            target_width = int(200 * self.scale_factor * scale_multiplier)
            target_height = int(250 * self.scale_factor * scale_multiplier)
            
            scaled = pixmap.scaled(
                target_width, target_height,
                Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            
            x = center_x - scaled.width() // 2 + offset_x
            y = offset_y
            
            painter.drawPixmap(x, y, scaled)
            
        except Exception as e:
            self._logger.error(f"Failed to draw item: {e}")


class VirtualTryOnWidget(QWidget):
    SCALE_MIN = 50
    SCALE_MAX = 150
    SCALE_DEFAULT = 100
    SCALE_TICK_INTERVAL = 10
    
    def __init__(self, data_service, image_service, parent=None):
        super().__init__(parent)
        
        self._logger = get_logger("VirtualTryOnWidget")
        self._data_service = data_service
        self._image_service = image_service
        
        self._current_outfit_items: Dict[str, Optional[ClothingItem]] = {
            "top": None,
            "bottom": None,
            "outerwear": None,
            "shoes": None
        }
        
        self._init_ui()
        self.refresh_items()
    
    def _init_ui(self) -> None:
        layout = QHBoxLayout(self)
        
        left_group = QGroupBox("衣物选择")
        left_layout = QVBoxLayout(left_group)
        
        category_label = QLabel("选择分类:")
        left_layout.addWidget(category_label)
        
        self.category_combo = QComboBox()
        self.category_combo.addItems(["上衣", "下装", "外套", "鞋子"])
        self.category_combo.currentTextChanged.connect(self._on_category_changed)
        left_layout.addWidget(self.category_combo)
        
        self.items_list = QListWidget()
        self.items_list.setViewMode(QListWidget.IconMode)
        self.items_list.setIconSize(QSize(
            ui_constants.VIRTUAL_TRYON_ITEM_ICON_SIZE,
            ui_constants.VIRTUAL_TRYON_ITEM_ICON_SIZE + 20
        ))
        self.items_list.setResizeMode(QListWidget.Adjust)
        self.items_list.setMovement(QListWidget.Static)
        self.items_list.setSpacing(10)
        self.items_list.setMinimumWidth(ui_constants.VIRTUAL_TRYON_ITEM_LIST_WIDTH)
        left_layout.addWidget(self.items_list)
        
        add_buttons_layout = QHBoxLayout()
        
        self.add_top_btn = QPushButton("设为上衣")
        self.add_top_btn.clicked.connect(lambda: self._add_to_tryon("top"))
        add_buttons_layout.addWidget(self.add_top_btn)
        
        self.add_bottom_btn = QPushButton("设为下装")
        self.add_bottom_btn.clicked.connect(lambda: self._add_to_tryon("bottom"))
        add_buttons_layout.addWidget(self.add_bottom_btn)
        
        left_layout.addLayout(add_buttons_layout)
        
        add_buttons_layout2 = QHBoxLayout()
        
        self.add_outerwear_btn = QPushButton("设为外套")
        self.add_outerwear_btn.clicked.connect(lambda: self._add_to_tryon("outerwear"))
        add_buttons_layout2.addWidget(self.add_outerwear_btn)
        
        self.add_shoes_btn = QPushButton("设为鞋子")
        self.add_shoes_btn.clicked.connect(lambda: self._add_to_tryon("shoes"))
        add_buttons_layout2.addWidget(self.add_shoes_btn)
        
        left_layout.addLayout(add_buttons_layout2)
        
        layout.addWidget(left_group)
        
        center_group = QGroupBox("虚拟试衣")
        center_layout = QVBoxLayout(center_group)
        
        self.tryon_canvas = TryOnCanvas()
        center_layout.addWidget(self.tryon_canvas)
        
        controls_layout = QHBoxLayout()
        
        controls_layout.addWidget(QLabel("缩放:"))
        
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(self.SCALE_MIN, self.SCALE_MAX)
        self.scale_slider.setValue(self.SCALE_DEFAULT)
        self.scale_slider.setTickInterval(self.SCALE_TICK_INTERVAL)
        self.scale_slider.setTickPosition(QSlider.TicksBelow)
        self.scale_slider.valueChanged.connect(self._on_scale_changed)
        controls_layout.addWidget(self.scale_slider)
        
        self.scale_label = QLabel(f"{self.SCALE_DEFAULT}%")
        controls_layout.addWidget(self.scale_label)
        
        controls_layout.addStretch()
        
        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(self._clear_tryon)
        controls_layout.addWidget(self.clear_btn)
        
        center_layout.addLayout(controls_layout)
        
        layout.addWidget(center_group, stretch=1)
        
        right_group = QGroupBox("当前搭配")
        right_layout = QVBoxLayout(right_group)
        
        self.current_items_label = QLabel("当前搭配:")
        right_layout.addWidget(self.current_items_label)
        
        self.current_items_list = QListWidget()
        self.current_items_list.setMinimumHeight(200)
        right_layout.addWidget(self.current_items_list)
        
        remove_layout = QHBoxLayout()
        
        self.remove_top_btn = QPushButton("移除上衣")
        self.remove_top_btn.clicked.connect(lambda: self._remove_from_tryon("top"))
        remove_layout.addWidget(self.remove_top_btn)
        
        self.remove_bottom_btn = QPushButton("移除下装")
        self.remove_bottom_btn.clicked.connect(lambda: self._remove_from_tryon("bottom"))
        remove_layout.addWidget(self.remove_bottom_btn)
        
        right_layout.addLayout(remove_layout)
        
        remove_layout2 = QHBoxLayout()
        
        self.remove_outerwear_btn = QPushButton("移除外套")
        self.remove_outerwear_btn.clicked.connect(lambda: self._remove_from_tryon("outerwear"))
        remove_layout2.addWidget(self.remove_outerwear_btn)
        
        self.remove_shoes_btn = QPushButton("移除鞋子")
        self.remove_shoes_btn.clicked.connect(lambda: self._remove_from_tryon("shoes"))
        remove_layout2.addWidget(self.remove_shoes_btn)
        
        right_layout.addLayout(remove_layout2)
        
        right_layout.addStretch()
        
        actions_group = QGroupBox("操作")
        actions_layout = QVBoxLayout(actions_group)
        
        self.save_outfit_btn = QPushButton("保存当前搭配")
        self.save_outfit_btn.clicked.connect(self._save_current_outfit)
        actions_layout.addWidget(self.save_outfit_btn)
        
        self.mark_worn_btn = QPushButton("标记为已穿着")
        self.mark_worn_btn.clicked.connect(self._mark_as_worn)
        actions_layout.addWidget(self.mark_worn_btn)
        
        right_layout.addWidget(actions_group)
        
        layout.addWidget(right_group)
    
    def refresh_items(self) -> None:
        category_text = self.category_combo.currentText()
        category = CategoryUtils.to_english(category_text)
        
        self.items_list.clear()
        
        try:
            if not self._data_service:
                raise RuntimeError("数据服务不可用")
            
            result = self._data_service.get_all_clothing_items(category)
            
            if not result.success:
                self._logger.warning(f"Failed to get items: {result.error_message}")
                return
            
            items = result.data
            
            for item in items:
                list_item = QListWidgetItem()
                list_item.setText(item.name)
                list_item.setData(Qt.UserRole, item.id)
                
                if item.image_path and Path(item.image_path).exists():
                    pixmap = QPixmap(item.image_path)
                    if not pixmap.isNull():
                        icon = QIcon(pixmap.scaled(
                            ui_constants.VIRTUAL_TRYON_ITEM_ICON_SIZE,
                            ui_constants.VIRTUAL_TRYON_ITEM_ICON_SIZE + 20,
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        ))
                        list_item.setIcon(icon)
                
                list_item.setToolTip(f"{item.name}\n颜色: {item.color}\n穿着次数: {item.usage_count}")
                
                self.items_list.addItem(list_item)
            
            self._logger.debug(f"Refreshed {len(items)} items for category: {category}")
            
        except DatabaseError as e:
            self._logger.error(f"Database error refreshing items: {e}")
            log_exception(e)
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            
        except Exception as e:
            self._logger.error(f"Failed to refresh items: {e}")
            log_exception(e)
    
    def _on_category_changed(self, text: str) -> None:
        self.refresh_items()
    
    def _on_scale_changed(self, value: int) -> None:
        scale = value / 100.0
        self.tryon_canvas.set_scale(scale)
        self.scale_label.setText(f"{value}%")
    
    def _add_to_tryon(self, slot: str) -> None:
        current_item = self.items_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "提示", "请先选择一件衣物")
            return
        
        item_id = current_item.data(Qt.UserRole)
        
        try:
            if not self._data_service:
                raise RuntimeError("数据服务不可用")
            
            result = self._data_service.get_clothing_item(item_id)
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"获取衣物数据失败: {result.error_message}")
                return
            
            item = result.data
            if not item:
                QMessageBox.warning(self, "错误", "衣物不存在")
                return
            
            self._current_outfit_items[slot] = item
            
            if slot == "top":
                self.tryon_canvas.set_top(item)
            elif slot == "bottom":
                self.tryon_canvas.set_bottom(item)
            elif slot == "outerwear":
                self.tryon_canvas.set_outerwear(item)
            elif slot == "shoes":
                self.tryon_canvas.set_shoes(item)
            
            self._update_current_items_list()
            self._logger.info(f"Added item to tryon: {item.name} as {slot}")
            
        except DatabaseError as e:
            self._logger.error(f"Database error adding to tryon: {e}")
            log_exception(e)
            QMessageBox.warning(self, "数据库错误", f"操作失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to add to tryon: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"操作失败: {str(e)}")
    
    def _remove_from_tryon(self, slot: str) -> None:
        self._current_outfit_items[slot] = None
        
        if slot == "top":
            self.tryon_canvas.set_top(None)
        elif slot == "bottom":
            self.tryon_canvas.set_bottom(None)
        elif slot == "outerwear":
            self.tryon_canvas.set_outerwear(None)
        elif slot == "shoes":
            self.tryon_canvas.set_shoes(None)
        
        self._update_current_items_list()
        self._logger.info(f"Removed item from tryon: {slot}")
    
    def _clear_tryon(self) -> None:
        self._current_outfit_items = {
            "top": None,
            "bottom": None,
            "outerwear": None,
            "shoes": None
        }
        self.tryon_canvas.clear_all()
        self._update_current_items_list()
        self._logger.info("Cleared tryon")
    
    def _update_current_items_list(self) -> None:
        self.current_items_list.clear()
        
        for slot, item in self._current_outfit_items.items():
            if item:
                slot_name = CategoryUtils.to_chinese(slot) if CategoryUtils.to_chinese(slot) != slot else TryOnCanvas.SLOT_NAMES.get(slot, slot)
                text = f"[{slot_name}] {item.name} ({item.color})"
                list_item = QListWidgetItem(text)
                list_item.setData(Qt.UserRole, item.id)
                self.current_items_list.addItem(list_item)
    
    def _save_current_outfit(self) -> None:
        items = self._current_outfit_items
        
        if not any(items.values()):
            QMessageBox.warning(self, "提示", "请先选择至少一件衣物")
            return
        
        try:
            if not self._data_service:
                raise RuntimeError("数据服务不可用")
            
            outfit_name = StringUtils.generate_outfit_name(
                "虚拟试衣",
                [items["top"], items["bottom"]],
                max_items=2
            )
            
            outfit = Outfit(
                name=outfit_name,
                scene="casual",
                top_item_id=items["top"].id if items["top"] and items["top"].id else None,
                bottom_item_id=items["bottom"].id if items["bottom"] and items["bottom"].id else None,
                outerwear_item_id=items["outerwear"].id if items["outerwear"] and items["outerwear"].id else None,
                shoes_item_id=items["shoes"].id if items["shoes"] and items["shoes"].id else None,
                accessories_ids=[],
                rating=3
            )
            
            result = self._data_service.add_outfit(outfit)
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"保存失败: {result.error_message}")
                return
            
            outfit_id = result.data
            self._logger.info(f"Saved outfit: ID {outfit_id}")
            
            QMessageBox.information(self, "成功", f"穿搭已保存 (ID: {outfit_id})")
            
        except DatabaseError as e:
            self._logger.error(f"Database error saving outfit: {e}")
            log_exception(e)
            QMessageBox.warning(self, "数据库错误", f"保存失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to save outfit: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"保存失败: {str(e)}")
    
    def _mark_as_worn(self) -> None:
        items = self._current_outfit_items
        
        if not any(items.values()):
            QMessageBox.warning(self, "提示", "请先选择至少一件衣物")
            return
        
        try:
            if not self._data_service:
                raise RuntimeError("数据服务不可用")
            
            today = datetime.now()
            marked = 0
            
            for slot, item in items.items():
                if item and item.id:
                    result = self._data_service.increment_usage(item.id, today)
                    if result.success:
                        marked += 1
            
            self._logger.info(f"Marked {marked} items as worn")
            
            QMessageBox.information(self, "成功", f"已标记 {marked} 件衣物为已穿着")
            self.refresh_items()
            
        except DatabaseError as e:
            self._logger.error(f"Database error marking as worn: {e}")
            log_exception(e)
            QMessageBox.warning(self, "数据库错误", f"标记失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to mark as worn: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"标记失败: {str(e)}")
