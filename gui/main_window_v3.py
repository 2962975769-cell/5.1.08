#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
智能衣橱主窗口（完全重构版）
使用服务层架构、统一工具类、优化异常处理
"""

import sys
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QListWidget, QListWidgetItem,
    QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit, QTextEdit,
    QFileDialog, QMessageBox, QGroupBox, QFormLayout, QSplitter,
    QFrame, QScrollArea, QCheckBox, QDateEdit, QProgressBar,
    QStatusBar, QToolBar, QAction, QMenu
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QTimer
from PyQt5.QtGui import QPixmap, QImage, QIcon, QFont, QColor

from config import config
from database.models import ClothingItem, Outfit

from services import (
    ServiceFactory,
    get_data_service,
    get_weather_service,
    get_recommendation_service,
    get_image_service,
    ServiceResult,
    RecommendedOutfit
)

from core import (
    get_logger,
    log_exception,
    WardrobeException,
    ValidationError,
    DatabaseError,
    WeatherAPIError,
    ImageProcessingError
)

from .virtual_tryon_refactored import VirtualTryOnWidget
from .analytics_refactored import AnalyticsWidget
from .constants import ui_constants, style_constants, category_mappings
from .ui_utils import (
    ImageLoader,
    StringUtils,
    CategoryUtils,
    FilterUtils
)
from .style_manager import style_manager
from .ui_business_service import (
    UIBusinessService,
    get_ui_business_service,
    WeatherDisplayData,
    OutfitSaveRequest
)


class ClothingCard(QFrame):
    def __init__(self, item: ClothingItem, parent=None):
        super().__init__(parent)
        self.item = item
        self._logger = get_logger("ClothingCard")
        self._init_ui()
    
    def _init_ui(self):
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setLineWidth(2)
        self.setMinimumSize(
            ui_constants.CLOTHING_CARD_MIN_WIDTH,
            ui_constants.CLOTHING_CARD_MIN_HEIGHT
        )
        self.setMaximumSize(
            ui_constants.CLOTHING_CARD_MAX_WIDTH,
            ui_constants.CLOTHING_CARD_MAX_HEIGHT
        )
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            ui_constants.CLOTHING_CARD_LAYOUT_MARGIN,
            ui_constants.CLOTHING_CARD_LAYOUT_MARGIN,
            ui_constants.CLOTHING_CARD_LAYOUT_MARGIN,
            ui_constants.CLOTHING_CARD_LAYOUT_MARGIN
        )
        layout.setSpacing(ui_constants.CLOTHING_CARD_LAYOUT_SPACING)
        
        self.image_label = QLabel()
        self.image_label.setMinimumSize(
            ui_constants.CLOTHING_CARD_IMAGE_SIZE,
            ui_constants.CLOTHING_CARD_IMAGE_SIZE
        )
        self.image_label.setAlignment(Qt.AlignCenter)
        style_manager.apply_style(self.image_label, 'image_label_default')
        layout.addWidget(self.image_label)
        
        self.name_label = QLabel(self.item.name)
        self.name_label.setAlignment(Qt.AlignCenter)
        font = self.name_label.font()
        font.setBold(True)
        self.name_label.setFont(font)
        layout.addWidget(self.name_label)
        
        self.color_label = QLabel(f"颜色: {self.item.color}")
        self.color_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.color_label)
        
        self.category_label = QLabel(f"分类: {self.item.sub_category}")
        self.category_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.category_label)
        
        self.usage_label = QLabel(f"穿着次数: {self.item.usage_count}")
        self.usage_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.usage_label)
        
        self._load_image()
    
    def _load_image(self):
        ImageLoader.load_to_label(
            self.image_label,
            self.item.image_path,
            ui_constants.CLOTHING_CARD_IMAGE_SIZE,
            ui_constants.CLOTHING_CARD_IMAGE_SIZE,
            default_text="无图片",
            error_text="加载失败"
        )


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self._logger = get_logger("MainWindow")
        self._factory = ServiceFactory()
        self._ui_business_service = get_ui_business_service()
        
        self._data_service: Optional[Any] = None
        self._weather_service: Optional[Any] = None
        self._recommendation_service: Optional[Any] = None
        self._image_service: Optional[Any] = None
        
        self._current_weather_data: Optional[WeatherDisplayData] = None
        self._current_weather_dict: Optional[Dict[str, Any]] = None
        self._selected_city = "北京"
        self._selected_image_path: Optional[str] = None
        
        self._init_services()
        self._init_ui()
        self._load_initial_data()
    
    def _init_services(self) -> None:
        try:
            self._logger.info("Initializing services...")
            
            self._data_service = get_data_service()
            self._logger.info("Data service initialized")
            
            self._weather_service = get_weather_service()
            self._logger.info("Weather service initialized")
            
            self._recommendation_service = get_recommendation_service()
            self._logger.info("Recommendation service initialized")
            
            self._image_service = get_image_service()
            self._logger.info("Image service initialized")
            
            self._ui_business_service.set_services(
                weather_service=self._weather_service,
                recommendation_service=self._recommendation_service,
                data_service=self._data_service,
                image_service=self._image_service
            )
            
        except DatabaseError as e:
            self._logger.error(f"Database service initialization failed: {e}")
            log_exception(e)
            QMessageBox.critical(self, "数据库错误", f"数据库服务初始化失败: {e.message}")
            
        except WardrobeException as e:
            self._logger.error(f"Service initialization failed: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"服务初始化失败: {e.message}")
            
        except Exception as e:
            self._logger.error(f"Unexpected error during service initialization: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"服务初始化失败: {str(e)}")
    
    def _init_ui(self) -> None:
        self.setWindowTitle("智能个人衣橱管理系统")
        self.setMinimumSize(
            ui_constants.WINDOW_MIN_WIDTH,
            ui_constants.WINDOW_MIN_HEIGHT
        )
        
        self._create_menu_bar()
        self._create_tool_bar()
        self._create_status_bar()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        self._create_weather_section(main_layout)
        
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        
        self._create_wardrobe_tab()
        self._create_add_item_tab()
        self._create_recommendation_tab()
        self._create_virtual_tryon_tab()
        self._create_analytics_tab()
        self._create_outfits_tab()
        
        main_layout.addWidget(self.tabs)
        
        self._logger.info("UI initialized")
    
    def _create_menu_bar(self) -> None:
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("文件(&F)")
        
        import_action = QAction("导入衣物图片(&I)", self)
        import_action.triggered.connect(self._import_image)
        file_menu.addAction(import_action)
        
        export_action = QAction("导出衣橱数据(&E)", self)
        export_action.triggered.connect(self._export_data)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出(&X)", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        help_menu = menubar.addMenu("帮助(&H)")
        
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _create_tool_bar(self) -> None:
        toolbar = self.addToolBar("主工具栏")
        toolbar.setMovable(False)
        
        add_action = QAction(QIcon(), "添加衣物", self)
        add_action.triggered.connect(lambda: self.tabs.setCurrentIndex(1))
        toolbar.addAction(add_action)
        
        refresh_action = QAction(QIcon(), "刷新", self)
        refresh_action.triggered.connect(self._refresh_all)
        toolbar.addAction(refresh_action)
    
    def _create_status_bar(self) -> None:
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("就绪")
    
    def _create_weather_section(self, parent_layout: QVBoxLayout) -> None:
        weather_group = QGroupBox("今日天气")
        weather_layout = QHBoxLayout(weather_group)
        weather_layout.setSpacing(20)
        
        city_label = QLabel("城市:")
        weather_layout.addWidget(city_label)
        
        self.city_combo = QComboBox()
        self.city_combo.addItems(category_mappings.CITIES)
        self.city_combo.setCurrentText(self._selected_city)
        self.city_combo.currentTextChanged.connect(self._on_city_changed)
        weather_layout.addWidget(self.city_combo)
        
        weather_layout.addWidget(QLabel("|"))
        
        self.weather_temp_label = QLabel("温度: --°C")
        self.weather_temp_label.setStyleSheet(
            style_manager.get_style('temperature_label')
        )
        weather_layout.addWidget(self.weather_temp_label)
        
        self.weather_desc_label = QLabel("天气: --")
        weather_layout.addWidget(self.weather_desc_label)
        
        self.weather_suggestion_label = QLabel("")
        self.weather_suggestion_label.setStyleSheet(
            style_manager.get_style('suggestion_label')
        )
        weather_layout.addWidget(self.weather_suggestion_label)
        
        refresh_weather_btn = QPushButton("刷新天气")
        refresh_weather_btn.clicked.connect(self._refresh_weather)
        weather_layout.addWidget(refresh_weather_btn)
        
        weather_layout.addStretch()
        
        parent_layout.addWidget(weather_group)
    
    def _create_wardrobe_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        filter_group = QGroupBox("筛选")
        filter_layout = QHBoxLayout(filter_group)
        
        filter_layout.addWidget(QLabel("分类:"))
        self.wardrobe_category_combo = QComboBox()
        self.wardrobe_category_combo.addItems(["全部", "上衣", "下装", "外套", "鞋子", "配饰"])
        self.wardrobe_category_combo.currentIndexChanged.connect(self._filter_wardrobe)
        filter_layout.addWidget(self.wardrobe_category_combo)
        
        filter_layout.addWidget(QLabel("颜色:"))
        self.wardrobe_color_combo = QComboBox()
        self.wardrobe_color_combo.addItems(["全部"] + config.CLOTHING_COLORS)
        self.wardrobe_color_combo.currentIndexChanged.connect(self._filter_wardrobe)
        filter_layout.addWidget(self.wardrobe_color_combo)
        
        filter_layout.addStretch()
        
        layout.addWidget(filter_group)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        self.wardrobe_content = QWidget()
        self.wardrobe_layout = QVBoxLayout(self.wardrobe_content)
        
        scroll.setWidget(self.wardrobe_content)
        layout.addWidget(scroll)
        
        self.tabs.addTab(tab, "我的衣橱")
    
    def _create_add_item_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        form_group = QGroupBox("衣物信息")
        form_layout = QFormLayout(form_group)
        
        self.add_name_edit = QLineEdit()
        form_layout.addRow("名称:", self.add_name_edit)
        
        self.add_category_combo = QComboBox()
        categories = list(config.CLOTHING_CATEGORIES.keys())
        self.add_category_combo.addItems(categories)
        self.add_category_combo.currentTextChanged.connect(self._update_sub_categories)
        form_layout.addRow("大分类:", self.add_category_combo)
        
        self.add_sub_category_combo = QComboBox()
        form_layout.addRow("子分类:", self.add_sub_category_combo)
        
        self.add_color_combo = QComboBox()
        self.add_color_combo.addItems(config.CLOTHING_COLORS)
        form_layout.addRow("颜色:", self.add_color_combo)
        
        self.add_auto_color_btn = QPushButton("自动识别颜色")
        self.add_auto_color_btn.clicked.connect(self._auto_detect_color)
        form_layout.addRow("", self.add_auto_color_btn)
        
        self.add_brand_edit = QLineEdit()
        form_layout.addRow("品牌:", self.add_brand_edit)
        
        self.add_price_spin = QDoubleSpinBox()
        self.add_price_spin.setRange(
            ui_constants.PRICE_SPIN_MIN,
            ui_constants.PRICE_SPIN_MAX
        )
        self.add_price_spin.setDecimals(ui_constants.PRICE_SPIN_DECIMALS)
        form_layout.addRow("价格:", self.add_price_spin)
        
        self.add_purchase_date = QDateEdit()
        self.add_purchase_date.setCalendarPopup(True)
        self.add_purchase_date.setDate(datetime.now())
        form_layout.addRow("购买日期:", self.add_purchase_date)
        
        self.add_season_combo = QComboBox()
        self.add_season_combo.addItems(category_mappings.SEASONS)
        form_layout.addRow("季节:", self.add_season_combo)
        
        self.add_thickness_spin = QSpinBox()
        self.add_thickness_spin.setRange(
            ui_constants.THICKNESS_SPIN_MIN,
            ui_constants.THICKNESS_SPIN_MAX
        )
        self.add_thickness_spin.setValue(ui_constants.THICKNESS_SPIN_DEFAULT)
        self.add_thickness_spin.setToolTip("1=很薄, 2=薄, 3=适中, 4=厚, 5=很厚")
        form_layout.addRow("厚度(1-5):", self.add_thickness_spin)
        
        self.add_tags_edit = QLineEdit()
        self.add_tags_edit.setPlaceholderText("用逗号分隔多个标签")
        form_layout.addRow("标签:", self.add_tags_edit)
        
        self.add_notes_edit = QTextEdit()
        self.add_notes_edit.setMaximumHeight(100)
        form_layout.addRow("备注:", self.add_notes_edit)
        
        layout.addWidget(form_group)
        
        image_group = QGroupBox("图片")
        image_layout = QHBoxLayout(image_group)
        
        self.add_image_preview = QLabel("点击选择图片")
        self.add_image_preview.setMinimumSize(
            ui_constants.IMAGE_PREVIEW_WIDTH,
            ui_constants.IMAGE_PREVIEW_HEIGHT
        )
        self.add_image_preview.setAlignment(Qt.AlignCenter)
        style_manager.apply_style(self.add_image_preview, 'image_preview_default')
        self.add_image_preview.setCursor(Qt.PointingHandCursor)
        self.add_image_preview.mousePressEvent = self._select_image
        image_layout.addWidget(self.add_image_preview)
        
        options_group = QGroupBox("处理选项")
        options_layout = QVBoxLayout(options_group)
        
        self.add_remove_bg_check = QCheckBox("自动去除背景")
        self.add_remove_bg_check.setChecked(True)
        options_layout.addWidget(self.add_remove_bg_check)
        
        options_layout.addStretch()
        image_layout.addWidget(options_group)
        
        layout.addWidget(image_group)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.add_clear_btn = QPushButton("清空")
        self.add_clear_btn.clicked.connect(self._clear_add_form)
        btn_layout.addWidget(self.add_clear_btn)
        
        self.add_save_btn = QPushButton("保存")
        self.add_save_btn.clicked.connect(self._save_clothing_item)
        btn_layout.addWidget(self.add_save_btn)
        
        layout.addLayout(btn_layout)
        
        self._update_sub_categories("top")
        
        self.tabs.addTab(tab, "添加衣物")
    
    def _create_recommendation_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        settings_group = QGroupBox("推荐设置")
        settings_layout = QHBoxLayout(settings_group)
        
        settings_layout.addWidget(QLabel("场景:"))
        self.rec_scene_combo = QComboBox()
        for scene_key, scene_data in config.SCENE_TYPES.items():
            self.rec_scene_combo.addItem(scene_data["name"], scene_key)
        settings_layout.addWidget(self.rec_scene_combo)
        
        settings_layout.addWidget(QLabel("推荐数量:"))
        self.rec_count_spin = QSpinBox()
        self.rec_count_spin.setRange(
            ui_constants.RECOMMENDATION_COUNT_MIN,
            ui_constants.RECOMMENDATION_COUNT_MAX
        )
        self.rec_count_spin.setValue(ui_constants.RECOMMENDATION_COUNT_DEFAULT)
        settings_layout.addWidget(self.rec_count_spin)
        
        self.rec_btn = QPushButton("生成推荐")
        self.rec_btn.clicked.connect(self._generate_recommendations)
        settings_layout.addWidget(self.rec_btn)
        
        settings_layout.addStretch()
        
        layout.addWidget(settings_group)
        
        self.rec_results_area = QScrollArea()
        self.rec_results_area.setWidgetResizable(True)
        
        self.rec_results_content = QWidget()
        self.rec_results_layout = QVBoxLayout(self.rec_results_content)
        
        self.rec_results_area.setWidget(self.rec_results_content)
        layout.addWidget(self.rec_results_area)
        
        self.tabs.addTab(tab, "穿搭推荐")
    
    def _create_virtual_tryon_tab(self) -> None:
        self.virtual_tryon = VirtualTryOnWidget(self._data_service, self._image_service)
        self.tabs.addTab(self.virtual_tryon, "虚拟试衣")
    
    def _create_analytics_tab(self) -> None:
        self.analytics = AnalyticsWidget(self._data_service)
        self.tabs.addTab(self.analytics, "数据分析")
    
    def _create_outfits_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        toolbar_layout = QHBoxLayout()
        toolbar_layout.addWidget(QLabel("保存的穿搭组合:"))
        toolbar_layout.addStretch()
        
        self.refresh_outfits_btn = QPushButton("刷新")
        self.refresh_outfits_btn.clicked.connect(self._load_outfits)
        toolbar_layout.addWidget(self.refresh_outfits_btn)
        
        layout.addLayout(toolbar_layout)
        
        self.outfits_list = QListWidget()
        self.outfits_list.itemSelectionChanged.connect(self._on_outfit_selected)
        layout.addWidget(self.outfits_list)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.delete_outfit_btn = QPushButton("删除选中穿搭")
        self.delete_outfit_btn.clicked.connect(self._delete_selected_outfit)
        btn_layout.addWidget(self.delete_outfit_btn)
        
        layout.addLayout(btn_layout)
        
        self.tabs.addTab(tab, "我的穿搭")
    
    def _load_initial_data(self) -> None:
        self._refresh_weather()
        self._load_wardrobe()
        self._load_outfits()
    
    def _refresh_weather(self) -> None:
        city = self.city_combo.currentText()
        self.statusbar.showMessage(f"正在获取{city}的天气信息...")
        self._logger.info(f"Refreshing weather for city: {city}")
        
        try:
            if not self._weather_service:
                raise RuntimeError("天气服务未初始化")
            
            result = self._ui_business_service.get_weather_display_data(city)
            
            if not result.success:
                self._logger.warning(f"Failed to get weather: {result.error_message}")
                self.statusbar.showMessage(
                    f"获取天气信息失败: {result.error_message}",
                    ui_constants.STATUS_MESSAGE_DURATION_SHORT
                )
                return
            
            weather_data = result.data
            self._current_weather_data = weather_data
            self._current_weather_dict = self._ui_business_service.convert_weather_to_dict(weather_data)
            
            temp = weather_data.temperature_current
            desc = weather_data.weather_description
            suggestion = weather_data.clothing_suggestion
            
            self.weather_temp_label.setText(f"温度: {temp}°C")
            self.weather_desc_label.setText(f"天气: {desc}")
            
            truncated_suggestion = StringUtils.truncate_text(
                suggestion,
                ui_constants.SUGGESTION_TEXT_MAX_LENGTH
            )
            self.weather_suggestion_label.setText(truncated_suggestion)
            
            if weather_data.is_mock:
                self.statusbar.showMessage(
                    f"使用模拟天气数据 ({city})",
                    ui_constants.STATUS_MESSAGE_DURATION_MEDIUM
                )
            else:
                self.statusbar.showMessage(
                    f"已获取{city}的天气信息",
                    ui_constants.STATUS_MESSAGE_DURATION_SHORT
                )
            
            self._logger.info(f"Weather refreshed: {temp}°C, {desc}")
            
        except WeatherAPIError as e:
            self._logger.error(f"Weather API error: {e}")
            log_exception(e)
            self.statusbar.showMessage(
                f"天气服务错误: {e.message}",
                ui_constants.STATUS_MESSAGE_DURATION_MEDIUM
            )
            
        except ValidationError as e:
            self._logger.error(f"Validation error in weather refresh: {e}")
            self.statusbar.showMessage(
                f"数据验证错误: {e.message}",
                ui_constants.STATUS_MESSAGE_DURATION_SHORT
            )
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error in weather refresh: {e}")
            self.statusbar.showMessage(
                f"系统错误: {str(e)}",
                ui_constants.STATUS_MESSAGE_DURATION_SHORT
            )
            
        except Exception as e:
            self._logger.error(f"Unexpected error in weather refresh: {e}")
            log_exception(e)
            self.statusbar.showMessage(
                f"获取天气信息失败: {str(e)}",
                ui_constants.STATUS_MESSAGE_DURATION_SHORT
            )
    
    def _on_city_changed(self, city: str) -> None:
        self._selected_city = city
        self._refresh_weather()
    
    def _load_wardrobe(self) -> None:
        for i in reversed(range(self.wardrobe_layout.count())):
            self.wardrobe_layout.itemAt(i).widget().setParent(None)
        
        try:
            if not self._data_service:
                raise RuntimeError("数据服务未初始化")
            
            category_text = self.wardrobe_category_combo.currentText()
            color_text = self.wardrobe_color_combo.currentText()
            
            result = self._ui_business_service.get_filtered_clothing(
                category_text,
                color_text
            )
            
            if not result.success:
                self._logger.warning(f"Failed to load wardrobe: {result.error_message}")
                items = []
            else:
                items = result.data
            
            if not items:
                no_items_label = QLabel("衣橱为空，快去添加衣物吧！")
                no_items_label.setAlignment(Qt.AlignCenter)
                style_manager.apply_style(no_items_label, 'no_items_label')
                self.wardrobe_layout.addWidget(no_items_label)
                return
            
            row_layout = None
            for i, item in enumerate(items):
                if i % ui_constants.WARDROBE_ITEMS_PER_ROW == 0:
                    if row_layout:
                        self.wardrobe_layout.addLayout(row_layout)
                    row_layout = QHBoxLayout()
                
                card = ClothingCard(item)
                row_layout.addWidget(card)
            
            if row_layout:
                self.wardrobe_layout.addLayout(row_layout)
            
            self.wardrobe_layout.addStretch()
            
            self._logger.debug(f"Loaded {len(items)} clothing items")
            
        except DatabaseError as e:
            self._logger.error(f"Database error loading wardrobe: {e}")
            log_exception(e)
            
        except ValidationError as e:
            self._logger.error(f"Validation error loading wardrobe: {e}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error loading wardrobe: {e}")
            
        except Exception as e:
            self._logger.error(f"Failed to load wardrobe: {e}")
            log_exception(e)
    
    def _filter_wardrobe(self) -> None:
        self._load_wardrobe()
    
    def _update_sub_categories(self, category: str) -> None:
        self.add_sub_category_combo.clear()
        sub_categories = config.CLOTHING_CATEGORIES.get(category, [])
        self.add_sub_category_combo.addItems(sub_categories)
    
    def _select_image(self, event) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择衣物图片", "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        
        if file_path:
            self._selected_image_path = file_path
            
            ImageLoader.load_to_label(
                self.add_image_preview,
                file_path,
                ui_constants.IMAGE_PREVIEW_SCALE_WIDTH,
                ui_constants.IMAGE_PREVIEW_SCALE_HEIGHT,
                default_text="点击选择图片",
                error_text="加载失败"
            )
            
            style_manager.apply_style(self.add_image_preview, 'image_preview_loaded')
            
            self._logger.info(f"Selected image: {file_path}")
    
    def _auto_detect_color(self) -> None:
        if not self._selected_image_path:
            QMessageBox.warning(self, "提示", "请先选择图片")
            return
        
        try:
            if not self._image_service:
                raise RuntimeError("图像服务未初始化")
            
            self.statusbar.showMessage("正在识别颜色...")
            
            result = self._ui_business_service.auto_detect_color(self._selected_image_path)
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"颜色识别失败: {result.error_message}")
                return
            
            dominant_color = result.data
            
            index = self.add_color_combo.findText(dominant_color)
            if index >= 0:
                self.add_color_combo.setCurrentIndex(index)
            
            self.statusbar.showMessage(
                f"自动识别颜色: {dominant_color}",
                ui_constants.STATUS_MESSAGE_DURATION_SHORT
            )
            self._logger.info(f"Auto-detected color: {dominant_color}")
            
        except ImageProcessingError as e:
            self._logger.error(f"Image processing error: {e}")
            log_exception(e)
            QMessageBox.warning(self, "图像处理错误", f"颜色识别失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error in color detection: {e}")
            QMessageBox.warning(self, "错误", f"数据验证错误: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error in color detection: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Color detection failed: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"颜色识别失败: {str(e)}")
    
    def _clear_add_form(self) -> None:
        self.add_name_edit.clear()
        self.add_brand_edit.clear()
        self.add_price_spin.setValue(ui_constants.PRICE_SPIN_MIN)
        self.add_tags_edit.clear()
        self.add_notes_edit.clear()
        self.add_thickness_spin.setValue(ui_constants.THICKNESS_SPIN_DEFAULT)
        self.add_purchase_date.setDate(datetime.now())
        self.add_image_preview.setText("点击选择图片")
        style_manager.apply_style(self.add_image_preview, 'image_preview_default')
        self._selected_image_path = None
        
        self._logger.debug("Add form cleared")
    
    def _save_clothing_item(self) -> None:
        name = self.add_name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入衣物名称")
            return
        
        if not self._selected_image_path:
            QMessageBox.warning(self, "提示", "请选择衣物图片")
            return
        
        try:
            if not self._data_service or not self._image_service:
                raise RuntimeError("服务未初始化")
            
            self.statusbar.showMessage("正在保存衣物...")
            
            item_data = {
                "name": name,
                "category": self.add_category_combo.currentText(),
                "sub_category": self.add_sub_category_combo.currentText(),
                "color": self.add_color_combo.currentText(),
                "brand": self.add_brand_edit.text().strip(),
                "purchase_date": self.add_purchase_date.date().toPyDate(),
                "price": self.add_price_spin.value(),
                "season": self.add_season_combo.currentText(),
                "thickness": self.add_thickness_spin.value(),
                "tags": self.add_tags_edit.text().strip(),
                "notes": self.add_notes_edit.toPlainText().strip()
            }
            
            remove_bg = self.add_remove_bg_check.isChecked()
            
            result = self._ui_business_service.process_and_save_clothing_item(
                item_data,
                self._selected_image_path,
                remove_background=remove_bg
            )
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"保存失败: {result.error_message}")
                return
            
            saved_item = result.data
            self._logger.info(f"Clothing item saved: {name}, ID: {saved_item.id}")
            
            QMessageBox.information(self, "成功", f"衣物 \"{name}\" 添加成功！")
            self._clear_add_form()
            self._load_wardrobe()
            
            if hasattr(self, 'virtual_tryon'):
                self.virtual_tryon.refresh_items()
            if hasattr(self, 'analytics'):
                self.analytics.refresh_data()
            
            self.statusbar.showMessage("衣物保存成功", ui_constants.STATUS_MESSAGE_DURATION_SHORT)
            
        except DatabaseError as e:
            self._logger.error(f"Database error saving item: {e}")
            log_exception(e)
            QMessageBox.critical(self, "数据库错误", f"保存失败: {e.message}")
            
        except ImageProcessingError as e:
            self._logger.error(f"Image processing error: {e}")
            log_exception(e)
            QMessageBox.critical(self, "图像处理错误", f"保存失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error saving item: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error saving item: {e}")
            QMessageBox.critical(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to save clothing item: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")
    
    def _generate_recommendations(self) -> None:
        if not self._current_weather_dict:
            QMessageBox.warning(self, "提示", "请先获取天气信息")
            return
        
        try:
            if not self._data_service or not self._recommendation_service:
                raise RuntimeError("服务未初始化")
            
            scene_key = self.rec_scene_combo.currentData()
            num_recommendations = self.rec_count_spin.value()
            
            self.statusbar.showMessage("正在生成穿搭推荐...")
            self._logger.info(f"Generating recommendations for scene: {scene_key}")
            
            rec_result = self._ui_business_service.generate_recommendations(
                scene_key=scene_key,
                weather_dict=self._current_weather_dict,
                num_recommendations=num_recommendations
            )
            
            if not rec_result.success:
                QMessageBox.warning(self, "错误", f"生成推荐失败: {rec_result.error_message}")
                return
            
            candidates = rec_result.data
            
            for i in reversed(range(self.rec_results_layout.count())):
                self.rec_results_layout.itemAt(i).widget().setParent(None)
            
            if not candidates:
                no_rec_label = QLabel("无法生成推荐，请检查衣橱内容")
                no_rec_label.setAlignment(Qt.AlignCenter)
                self.rec_results_layout.addWidget(no_rec_label)
                self.statusbar.showMessage("无法生成推荐")
                return
            
            for i, candidate in enumerate(candidates):
                self._add_recommendation_card(i, candidate)
            
            self.rec_results_layout.addStretch()
            self.statusbar.showMessage(
                f"已生成 {len(candidates)} 个推荐方案",
                ui_constants.STATUS_MESSAGE_DURATION_SHORT
            )
            self._logger.info(f"Generated {len(candidates)} recommendations")
            
        except WardrobeException as e:
            self._logger.error(f"Wardrobe error generating recommendations: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"生成推荐失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            QMessageBox.critical(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to generate recommendations: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"生成推荐失败: {str(e)}")
    
    def _add_recommendation_card(self, index: int, candidate: RecommendedOutfit) -> None:
        group = QGroupBox(f"推荐方案 #{index+1} (评分: {candidate.scores.total_score:.2f})")
        style_manager.apply_style(group, 'recommendation_group')
        
        layout = QVBoxLayout(group)
        
        reason_label = QLabel(f"推荐理由: {candidate.recommendation_reason}")
        reason_label.setWordWrap(True)
        style_manager.apply_style(reason_label, 'reason_label')
        layout.addWidget(reason_label)
        
        scores_group = QGroupBox("评分详情")
        scores_group.setStyleSheet("QGroupBox { font-weight: normal; }")
        scores_layout = QHBoxLayout(scores_group)
        
        for factor, score in [
            ("scene_match", candidate.scores.scene_match),
            ("temperature_match", candidate.scores.temperature_match),
            ("color_match", candidate.scores.color_match),
            ("usage_frequency", candidate.scores.usage_frequency),
            ("last_worn", candidate.scores.last_worn)
        ]:
            factor_name = CategoryUtils.get_factor_name(factor)
            factor_label = QLabel(f"{factor_name}: {score:.2f}")
            scores_layout.addWidget(factor_label)
        
        scores_layout.addStretch()
        layout.addWidget(scores_group)
        
        items_layout = QHBoxLayout()
        
        for item_type, item in [
            ("上衣", candidate.top),
            ("下装", candidate.bottom),
            ("外套", candidate.outerwear),
            ("鞋子", candidate.shoes)
        ]:
            if item:
                item_group = self._create_item_display_group(item_type, item)
                items_layout.addWidget(item_group)
        
        if candidate.accessories:
            acc_group = QGroupBox("配饰")
            acc_group.setStyleSheet("QGroupBox { font-weight: normal; }")
            acc_layout = QVBoxLayout(acc_group)
            
            for acc in candidate.accessories:
                acc_label = QLabel(f"• {acc.name} ({acc.color})")
                acc_layout.addWidget(acc_label)
            
            items_layout.addWidget(acc_group)
        
        items_layout.addStretch()
        layout.addLayout(items_layout)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        save_btn = QPushButton("保存此穿搭")
        save_btn.clicked.connect(
            lambda checked, c=candidate: self._save_outfit(c)
        )
        btn_layout.addWidget(save_btn)
        
        wear_btn = QPushButton("标记为已穿着")
        wear_btn.clicked.connect(
            lambda checked, c=candidate: self._mark_outfit_worn(c)
        )
        btn_layout.addWidget(wear_btn)
        
        layout.addLayout(btn_layout)
        
        self.rec_results_layout.addWidget(group)
    
    def _create_item_display_group(self, item_type: str, item: ClothingItem) -> QGroupBox:
        item_group = QGroupBox(item_type)
        item_group.setStyleSheet("QGroupBox { font-weight: normal; }")
        item_layout = QVBoxLayout(item_group)
        
        img_label = QLabel()
        if item.image_path and Path(item.image_path).exists():
            ImageLoader.load_to_label(
                img_label,
                item.image_path,
                ui_constants.RECOMMENDATION_ITEM_IMAGE_WIDTH,
                ui_constants.RECOMMENDATION_ITEM_IMAGE_HEIGHT
            )
        img_label.setAlignment(Qt.AlignCenter)
        item_layout.addWidget(img_label)
        
        name_label = QLabel(item.name)
        name_label.setAlignment(Qt.AlignCenter)
        item_layout.addWidget(name_label)
        
        color_label = QLabel(f"{item.color} - {item.sub_category}")
        color_label.setAlignment(Qt.AlignCenter)
        color_label.setStyleSheet("color: #666; font-size: 11px;")
        item_layout.addWidget(color_label)
        
        return item_group
    
    def _save_outfit(self, candidate: RecommendedOutfit) -> None:
        try:
            if not self._data_service:
                raise RuntimeError("数据服务未初始化")
            
            scene_key = self.rec_scene_combo.currentData()
            scene_name = config.SCENE_TYPES.get(scene_key, {}).get("name", "自定义")
            
            request = OutfitSaveRequest(
                candidate=candidate,
                scene_key=scene_key,
                scene_name=scene_name
            )
            
            result = self._ui_business_service.save_outfit(request)
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"保存失败: {result.error_message}")
                return
            
            outfit_id = result.data
            self._logger.info(f"Outfit saved: ID {outfit_id}")
            
            QMessageBox.information(self, "成功", f"穿搭已保存 (ID: {outfit_id})")
            self._load_outfits()
            
        except DatabaseError as e:
            self._logger.error(f"Database error saving outfit: {e}")
            log_exception(e)
            QMessageBox.warning(self, "数据库错误", f"保存失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error saving outfit: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error saving outfit: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to save outfit: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"保存失败: {str(e)}")
    
    def _mark_outfit_worn(self, candidate: RecommendedOutfit) -> None:
        try:
            if not self._data_service:
                raise RuntimeError("数据服务未初始化")
            
            result = self._ui_business_service.mark_outfit_as_worn(candidate)
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"标记失败: {result.error_message}")
                return
            
            marked_count = result.data
            self._logger.info(f"Marked {marked_count} items as worn")
            
            QMessageBox.information(self, "成功", f"已标记 {marked_count} 件衣物为已穿着")
            self._load_wardrobe()
            self.analytics.refresh_data()
            
        except DatabaseError as e:
            self._logger.error(f"Database error marking outfit: {e}")
            log_exception(e)
            QMessageBox.warning(self, "数据库错误", f"标记失败: {e.message}")
            
        except ValidationError as e:
            self._logger.error(f"Validation error: {e}")
            QMessageBox.warning(self, "错误", f"数据验证失败: {e.message}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error: {e}")
            QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
            
        except Exception as e:
            self._logger.error(f"Failed to mark outfit as worn: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"标记失败: {str(e)}")
    
    def _load_outfits(self) -> None:
        self.outfits_list.clear()
        
        try:
            if not self._data_service:
                raise RuntimeError("数据服务未初始化")
            
            result = self._ui_business_service.get_formatted_outfit_list()
            
            if not result.success:
                self._logger.warning(f"Failed to load outfits: {result.error_message}")
                outfits = []
            else:
                outfits = result.data
            
            if not outfits:
                item = QListWidgetItem("暂无保存的穿搭")
                item.setFlags(Qt.NoItemFlags)
                self.outfits_list.addItem(item)
                return
            
            for outfit_data in outfits:
                text = outfit_data["display_text"]
                item = QListWidgetItem(text)
                item.setData(Qt.UserRole, outfit_data["id"])
                self.outfits_list.addItem(item)
            
            self._logger.debug(f"Loaded {len(outfits)} outfits")
            
        except DatabaseError as e:
            self._logger.error(f"Database error loading outfits: {e}")
            log_exception(e)
            
        except ValidationError as e:
            self._logger.error(f"Validation error loading outfits: {e}")
            
        except RuntimeError as e:
            self._logger.error(f"Runtime error loading outfits: {e}")
            
        except Exception as e:
            self._logger.error(f"Failed to load outfits: {e}")
            log_exception(e)
    
    def _on_outfit_selected(self) -> None:
        pass
    
    def _delete_selected_outfit(self) -> None:
        current_item = self.outfits_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "提示", "请先选择要删除的穿搭")
            return
        
        outfit_id = current_item.data(Qt.UserRole)
        if not outfit_id:
            return
        
        reply = QMessageBox.question(
            self, "确认删除",
            "确定要删除这个穿搭组合吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                if not self._data_service:
                    raise RuntimeError("数据服务未初始化")
                
                result = self._data_service.delete_outfit(outfit_id)
                
                if result.success:
                    self._load_outfits()
                    self.statusbar.showMessage(
                        "穿搭已删除",
                        ui_constants.STATUS_MESSAGE_DURATION_SHORT
                    )
                    self._logger.info(f"Outfit deleted: ID {outfit_id}")
                else:
                    QMessageBox.warning(self, "错误", f"删除失败: {result.error_message}")
                    
            except DatabaseError as e:
                self._logger.error(f"Database error deleting outfit: {e}")
                log_exception(e)
                QMessageBox.warning(self, "数据库错误", f"删除失败: {e.message}")
                
            except RuntimeError as e:
                self._logger.error(f"Runtime error deleting outfit: {e}")
                QMessageBox.warning(self, "错误", f"系统错误: {str(e)}")
                
            except Exception as e:
                self._logger.error(f"Failed to delete outfit: {e}")
                log_exception(e)
                QMessageBox.warning(self, "错误", f"删除失败: {str(e)}")
    
    def _import_image(self) -> None:
        self.tabs.setCurrentIndex(1)
    
    def _export_data(self) -> None:
        QMessageBox.information(self, "提示", "导出功能开发中...")
    
    def _show_about(self) -> None:
        QMessageBox.about(
            self, "关于智能衣橱",
            """
            <h3>智能个人衣橱管理与穿搭推荐系统</h3>
            <p>版本: 3.0.0 (完全重构版)</p>
            <p>功能特点:</p>
            <ul>
                <li>• 服务层架构，业务逻辑与UI彻底解耦</li>
                <li>• 统一工具类，消除魔法数字</li>
                <li>• 样式管理系统，统一UI样式</li>
                <li>• 优化异常处理，针对性局部捕获</li>
                <li>• OpenCV图像自动抠图与分类</li>
                <li>• SQLite数据持久化存储</li>
                <li>• 场景化穿搭推荐算法</li>
                <li>• 实时天气API集成</li>
                <li>• 虚拟试衣预览</li>
                <li>• 衣物使用频率分析</li>
                <li>• 全局日志与异常处理</li>
            </ul>
            """
        )
    
    def _refresh_all(self) -> None:
        self._load_wardrobe()
        self._load_outfits()
        self._refresh_weather()
        self.analytics.refresh_data()
    
    def closeEvent(self, event) -> None:
        self._logger.info("Application closing, shutting down services...")
        
        try:
            factory = ServiceFactory()
            result = factory.shutdown_all()
            
            if not result.success:
                self._logger.warning(f"Some services failed to shutdown: {result.error_message}")
            else:
                self._logger.info("All services shut down successfully")
                
        except Exception as e:
            self._logger.error(f"Error during shutdown: {e}")
            log_exception(e)
        
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    from core import setup_logger
    setup_logger()
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
