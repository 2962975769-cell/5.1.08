#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据分析组件（重构版）
使用统一工具类、消除魔法数字、优化异常处理
"""

from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QScrollArea, QFrame, QGridLayout, QMessageBox
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont

import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

from config import config
from database.models import ClothingItem
from services import ServiceResult, WardrobeStatistics
from core import get_logger, log_exception, WardrobeException, DatabaseError, ValidationError

from .constants import ui_constants, style_constants, category_mappings
from .ui_utils import CategoryUtils, ChartUtils
from .style_manager import style_manager

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False


class AnalyticsCanvas(FigureCanvas):
    def __init__(self, parent=None):
        self.fig = Figure(
            figsize=(ui_constants.ANALYTICS_CANVAS_WIDTH, ui_constants.ANALYTICS_CANVAS_HEIGHT),
            dpi=ui_constants.ANALYTICS_CANVAS_DPI
        )
        super(AnalyticsCanvas, self).__init__(self.fig)
        self.setParent(parent)
        self._logger = get_logger("AnalyticsCanvas")
    
    def plot_category_distribution(self, category_counts: Dict[str, int]) -> None:
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        
        if not category_counts:
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=14)
            self.draw()
            return
        
        labels = [CategoryUtils.to_chinese(k) for k in category_counts.keys()]
        sizes = list(category_counts.values())
        
        colors = style_manager.get_chart_colors()
        
        wedges, texts, autotexts = ax.pie(
            sizes,
            labels=labels,
            autopct='%1.1f%%',
            colors=colors[:len(labels)],
            startangle=90,
            shadow=True
        )
        
        ax.set_title('衣物分类分布', fontsize=14, fontweight='bold')
        ax.axis('equal')
        
        self.fig.tight_layout()
        self.draw()
        self._logger.debug("Category distribution plot updated")
    
    def plot_color_distribution(self, color_counts: Dict[str, int]) -> None:
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        
        if not color_counts:
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=14)
            self.draw()
            return
        
        colors_list = list(color_counts.keys())
        counts = list(color_counts.values())
        
        bar_colors = [style_manager.get_color_hex(c) for c in colors_list]
        
        bars = ax.bar(
            colors_list,
            counts,
            color=bar_colors,
            edgecolor=style_constants.COLOR_TEXT_BLACK
        )
        
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.,
                height,
                f'{int(height)}',
                ha='center',
                va='bottom'
            )
        
        ax.set_title('衣物颜色分布', fontsize=14, fontweight='bold')
        ax.set_xlabel('颜色')
        ax.set_ylabel('数量')
        ax.tick_params(axis='x', rotation=45)
        
        self.fig.tight_layout()
        self.draw()
        self._logger.debug("Color distribution plot updated")
    
    def plot_usage_distribution(self, items: List[ClothingItem]) -> None:
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        
        if not items:
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=14)
            self.draw()
            return
        
        usage_counts = [item.usage_count for item in items]
        
        distributions = []
        labels = []
        for i, (lower, upper, label) in enumerate(category_mappings.USAGE_BINS):
            count = sum(1 for c in usage_counts if lower <= c < upper)
            distributions.append(count)
            labels.append(label)
        
        colors = [style_manager.get_usage_bin_color(i) for i in range(len(labels))]
        
        bars = ax.bar(
            labels,
            distributions,
            color=colors,
            edgecolor=style_constants.COLOR_TEXT_BLACK
        )
        
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.,
                height,
                f'{int(height)}',
                ha='center',
                va='bottom'
            )
        
        ax.set_title('衣物使用频率分布', fontsize=14, fontweight='bold')
        ax.set_xlabel('穿着次数区间')
        ax.set_ylabel('衣物数量')
        ax.tick_params(axis='x', rotation=45)
        
        self.fig.tight_layout()
        self.draw()
        self._logger.debug("Usage distribution plot updated")
    
    def plot_category_usage(self, items: List[ClothingItem]) -> None:
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        
        if not items:
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=14)
            self.draw()
            return
        
        category_usage = {}
        for item in items:
            cat = item.category
            if cat not in category_usage:
                category_usage[cat] = []
            category_usage[cat].append(item.usage_count)
        
        categories = []
        avg_usage = []
        max_usage = []
        min_usage = []
        
        for cat, counts in category_usage.items():
            if counts:
                categories.append(CategoryUtils.to_chinese(cat))
                avg_usage.append(sum(counts) / len(counts))
                max_usage.append(max(counts))
                min_usage.append(min(counts))
        
        x = range(len(categories))
        width = 0.35
        
        ax.bar(
            [i - width/2 for i in x],
            avg_usage,
            width,
            label='平均次数',
            color=style_manager.get_color('primary_blue')
        )
        ax.bar(
            [i + width/2 for i in x],
            max_usage,
            width,
            label='最高次数',
            color=style_manager.get_color('danger_red'),
            alpha=0.5
        )
        
        ax.set_title('各分类衣物使用情况', fontsize=14, fontweight='bold')
        ax.set_xlabel('分类')
        ax.set_ylabel('穿着次数')
        ax.set_xticks(x)
        ax.set_xticklabels(categories)
        ax.legend()
        
        self.fig.tight_layout()
        self.draw()
        self._logger.debug("Category usage plot updated")


class AnalyticsWidget(QWidget):
    STAT_CARD_COLORS = [
        style_constants.COLOR_PRIMARY_BLUE,
        style_constants.COLOR_DANGER_RED,
        style_constants.COLOR_SUCCESS_GREEN,
        style_constants.COLOR_PURPLE
    ]
    
    def __init__(self, data_service, parent=None):
        super().__init__(parent)
        
        self._logger = get_logger("AnalyticsWidget")
        self._data_service = data_service
        
        self._init_ui()
        self.refresh_data()
    
    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        
        stats_group = QGroupBox("衣橱概览")
        stats_layout = QGridLayout(stats_group)
        
        self.total_items_label = self._create_stat_card("总衣物数", "0", 0)
        stats_layout.addWidget(self.total_items_label, 0, 0)
        
        self.unused_items_label = self._create_stat_card("未穿着", "0", 1)
        stats_layout.addWidget(self.unused_items_label, 0, 1)
        
        self.avg_usage_label = self._create_stat_card("平均穿着", "0", 2)
        stats_layout.addWidget(self.avg_usage_label, 0, 2)
        
        self.category_count_label = self._create_stat_card("分类数", "0", 3)
        stats_layout.addWidget(self.category_count_label, 0, 3)
        
        layout.addWidget(stats_group)
        
        tabs_layout = QVBoxLayout()
        
        chart1_group = QGroupBox("分类分布")
        chart1_layout = QVBoxLayout(chart1_group)
        self.category_chart = AnalyticsCanvas(self)
        chart1_layout.addWidget(self.category_chart)
        tabs_layout.addWidget(chart1_group)
        
        chart2_group = QGroupBox("颜色分布")
        chart2_layout = QVBoxLayout(chart2_group)
        self.color_chart = AnalyticsCanvas(self)
        chart2_layout.addWidget(self.color_chart)
        tabs_layout.addWidget(chart2_group)
        
        chart3_group = QGroupBox("使用频率分布")
        chart3_layout = QVBoxLayout(chart3_group)
        self.usage_chart = AnalyticsCanvas(self)
        chart3_layout.addWidget(self.usage_chart)
        tabs_layout.addWidget(chart3_group)
        
        chart4_group = QGroupBox("分类使用对比")
        chart4_layout = QVBoxLayout(chart4_group)
        self.category_usage_chart = AnalyticsCanvas(self)
        chart4_layout.addWidget(self.category_usage_chart)
        tabs_layout.addWidget(chart4_group)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        
        scroll_content = QWidget()
        scroll_content.setLayout(tabs_layout)
        scroll.setWidget(scroll_content)
        
        layout.addWidget(scroll)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        refresh_btn = QPushButton("刷新数据")
        refresh_btn.clicked.connect(self.refresh_data)
        btn_layout.addWidget(refresh_btn)
        
        self.show_unused_btn = QPushButton("查看未穿着衣物")
        self.show_unused_btn.clicked.connect(self._show_unused_items)
        btn_layout.addWidget(self.show_unused_btn)
        
        layout.addLayout(btn_layout)
    
    def _create_stat_card(self, title: str, value: str, color_index: int) -> QFrame:
        frame = QFrame()
        frame.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        frame.setLineWidth(2)
        frame.setMinimumHeight(80)
        
        color = self.STAT_CARD_COLORS[color_index % len(self.STAT_CARD_COLORS)]
        
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {color};
                border-radius: 8px;
            }}
        """)
        
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(10, 10, 10, 10)
        
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: white; font-size: 12px;")
        layout.addWidget(title_label)
        
        value_label = QLabel(value)
        value_label.setAlignment(Qt.AlignCenter)
        value_label.setStyleSheet("color: white; font-size: 24px; font-weight: bold;")
        layout.addWidget(value_label)
        
        return frame
    
    def _update_stat_card(self, frame: QFrame, new_value: str) -> None:
        for label in frame.findChildren(QLabel):
            style = label.styleSheet()
            if "font-size: 24px" in style:
                label.setText(new_value)
                break
    
    def refresh_data(self) -> None:
        try:
            if not self._data_service:
                raise RuntimeError("数据服务不可用")
            
            self._logger.info("Refreshing analytics data")
            
            stats_result = self._data_service.get_statistics()
            
            if not stats_result.success:
                self._logger.warning(f"Failed to get statistics: {stats_result.error_message}")
                QMessageBox.warning(self, "提示", f"获取统计数据失败: {stats_result.error_message}")
                return
            
            stats = stats_result.data
            
            self._update_stat_card(self.total_items_label, str(stats.total_items))
            self._update_stat_card(self.unused_items_label, str(stats.unused_items_count))
            self._update_stat_card(self.avg_usage_label, f"{stats.average_usage:.1f}")
            self._update_stat_card(self.category_count_label, str(len(stats.category_counts)))
            
            self.category_chart.plot_category_distribution(stats.category_counts)
            self.color_chart.plot_color_distribution(stats.color_counts)
            
            items_result = self._data_service.get_all_clothing_items()
            
            if items_result.success:
                all_items = items_result.data
                
                self.usage_chart.plot_usage_distribution(all_items)
                self.category_usage_chart.plot_category_usage(all_items)
            
            self._logger.info("Analytics data refreshed")
            
        except DatabaseError as e:
            self._logger.error(f"Database error refreshing analytics: {e}")
            log_exception(e)
            QMessageBox.warning(self, "数据库错误", f"刷新数据失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to refresh data: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"刷新数据失败: {str(e)}")
    
    def _show_unused_items(self) -> None:
        try:
            if not self._data_service:
                raise RuntimeError("数据服务不可用")
            
            stats_result = self._data_service.get_statistics()
            
            if not stats_result.success:
                QMessageBox.warning(self, "错误", f"获取数据失败: {stats_result.error_message}")
                return
            
            stats = stats_result.data
            unused_items = stats.unused_items
            
            if not unused_items:
                QMessageBox.information(
                    self, "信息",
                    "太棒了！没有未穿着的衣物，你的衣橱利用率很高！"
                )
                return
            
            item_names = [f"• {item.name} ({item.color})" for item in unused_items]
            items_text = "\n".join(item_names)
            
            QMessageBox.information(
                self,
                f"未穿着的衣物 ({len(unused_items)}件)",
                f"以下衣物尚未被穿着过，建议多搭配使用：\n\n{items_text}\n\n"
                f"建议：可以尝试在穿搭推荐中选择这些衣物，提高衣橱利用率！"
            )
            
        except DatabaseError as e:
            self._logger.error(f"Database error showing unused items: {e}")
            log_exception(e)
            QMessageBox.warning(self, "数据库错误", f"操作失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to show unused items: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"操作失败: {str(e)}")
