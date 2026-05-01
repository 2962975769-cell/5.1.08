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

from core import get_logger, log_exception, WardrobeException, ValidationError

from .virtual_tryon_refactored import VirtualTryOnWidget
from .analytics_refactored import AnalyticsWidget


class ClothingCard(QFrame):
    def __init__(self, item: ClothingItem, parent=None):
        super().__init__(parent)
        self.item = item
        self._logger = get_logger("ClothingCard")
        self._init_ui()
    
    def _init_ui(self):
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setLineWidth(2)
        self.setMinimumSize(150, 200)
        self.setMaximumSize(200, 280)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        self.image_label = QLabel()
        self.image_label.setMinimumSize(140, 140)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet("background-color: #f0f0f0; border: 1px solid #ccc;")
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
        try:
            if self.item.image_path and Path(self.item.image_path).exists():
                pixmap = QPixmap(self.item.image_path)
                if not pixmap.isNull():
                    scaled = pixmap.scaled(
                        130, 130, Qt.KeepAspectRatio, Qt.SmoothTransformation
                    )
                    self.image_label.setPixmap(scaled)
                    return
            
            self.image_label.setText("无图片")
        except Exception as e:
            self._logger.error(f"Failed to load image: {e}")
            self.image_label.setText("加载失败")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self._logger = get_logger("MainWindow")
        self._factory = ServiceFactory()
        
        self._data_service: Optional[Any] = None
        self._weather_service: Optional[Any] = None
        self._recommendation_service: Optional[Any] = None
        self._image_service: Optional[Any] = None
        
        self._current_weather: Optional[Dict[str, Any]] = None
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
            
        except Exception as e:
            self._logger.error(f"Service initialization failed: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"服务初始化失败: {e}")
    
    def _init_ui(self) -> None:
        self.setWindowTitle("智能个人衣橱管理系统")
        self.setMinimumSize(1400, 900)
        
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
        self.city_combo.addItems(["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "南京"])
        self.city_combo.setCurrentText(self._selected_city)
        self.city_combo.currentTextChanged.connect(self._on_city_changed)
        weather_layout.addWidget(self.city_combo)
        
        weather_layout.addWidget(QLabel("|"))
        
        self.weather_temp_label = QLabel("温度: --°C")
        self.weather_temp_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        weather_layout.addWidget(self.weather_temp_label)
        
        self.weather_desc_label = QLabel("天气: --")
        weather_layout.addWidget(self.weather_desc_label)
        
        self.weather_suggestion_label = QLabel("")
        self.weather_suggestion_label.setStyleSheet("color: #666;")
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
        self.add_price_spin.setRange(0, 100000)
        self.add_price_spin.setDecimals(2)
        form_layout.addRow("价格:", self.add_price_spin)
        
        self.add_purchase_date = QDateEdit()
        self.add_purchase_date.setCalendarPopup(True)
        self.add_purchase_date.setDate(datetime.now())
        form_layout.addRow("购买日期:", self.add_purchase_date)
        
        self.add_season_combo = QComboBox()
        self.add_season_combo.addItems(["四季", "春季", "夏季", "秋季", "冬季"])
        form_layout.addRow("季节:", self.add_season_combo)
        
        self.add_thickness_spin = QSpinBox()
        self.add_thickness_spin.setRange(1, 5)
        self.add_thickness_spin.setValue(3)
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
        self.add_image_preview.setMinimumSize(300, 400)
        self.add_image_preview.setAlignment(Qt.AlignCenter)
        self.add_image_preview.setStyleSheet("background-color: #f0f0f0; border: 2px dashed #999;")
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
        self.rec_count_spin.setRange(1, 10)
        self.rec_count_spin.setValue(3)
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
                raise RuntimeError("Weather service not initialized")
            
            result = self._weather_service.get_weather_by_city(city)
            
            if not result.success:
                self._logger.warning(f"Failed to get weather: {result.error_message}")
                self.statusbar.showMessage(f"获取天气信息失败: {result.error_message}", 3000)
                return
            
            weather_data = result.data
            
            weather_dict = {
                "city": weather_data.city,
                "temperature": {
                    "current": weather_data.temperature_current,
                    "category": weather_data.temperature_category.value
                },
                "weather": {
                    "id": weather_data.weather_id,
                    "description": weather_data.weather_description
                },
                "clothing_suggestion": {
                    "notes": weather_data.clothing_suggestion.notes
                },
                "is_mock": weather_data.is_mock
            }
            
            self._current_weather = weather_dict
            
            temp = weather_data.temperature_current
            desc = weather_data.weather_description
            suggestion = weather_data.clothing_suggestion.notes
            
            self.weather_temp_label.setText(f"温度: {temp}°C")
            self.weather_desc_label.setText(f"天气: {desc}")
            self.weather_suggestion_label.setText(suggestion[:50] + "..." if len(suggestion) > 50 else suggestion)
            
            if weather_data.is_mock:
                self.statusbar.showMessage(f"使用模拟天气数据 ({city})", 5000)
            else:
                self.statusbar.showMessage(f"已获取{city}的天气信息", 3000)
            
            self._logger.info(f"Weather refreshed: {temp}°C, {desc}")
            
        except Exception as e:
            self._logger.error(f"Weather refresh failed: {e}")
            log_exception(e)
            self.statusbar.showMessage(f"获取天气信息失败: {e}", 3000)
    
    def _on_city_changed(self, city: str) -> None:
        self._selected_city = city
        self._refresh_weather()
    
    def _load_wardrobe(self) -> None:
        for i in reversed(range(self.wardrobe_layout.count())):
            self.wardrobe_layout.itemAt(i).widget().setParent(None)
        
        try:
            if not self._data_service:
                raise RuntimeError("Data service not initialized")
            
            filters = {}
            
            category_text = self.wardrobe_category_combo.currentText()
            category_map = {
                "上衣": "top",
                "下装": "bottom",
                "外套": "outerwear",
                "鞋子": "shoes",
                "配饰": "accessories"
            }
            if category_text in category_map:
                filters["category"] = category_map[category_text]
            
            color_text = self.wardrobe_color_combo.currentText()
            if color_text != "全部":
                filters["color"] = color_text
            
            if filters:
                result = self._data_service.get_clothing_by_filters(filters)
            else:
                result = self._data_service.get_all_clothing_items()
            
            if not result.success:
                self._logger.warning(f"Failed to load wardrobe: {result.error_message}")
                items = []
            else:
                items = result.data
            
            if not items:
                no_items_label = QLabel("衣橱为空，快去添加衣物吧！")
                no_items_label.setAlignment(Qt.AlignCenter)
                no_items_label.setStyleSheet("font-size: 16px; color: #999; padding: 50px;")
                self.wardrobe_layout.addWidget(no_items_label)
                return
            
            row_layout = None
            for i, item in enumerate(items):
                if i % 5 == 0:
                    if row_layout:
                        self.wardrobe_layout.addLayout(row_layout)
                    row_layout = QHBoxLayout()
                
                card = ClothingCard(item)
                row_layout.addWidget(card)
            
            if row_layout:
                self.wardrobe_layout.addLayout(row_layout)
            
            self.wardrobe_layout.addStretch()
            
            self._logger.debug(f"Loaded {len(items)} clothing items")
            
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
            pixmap = QPixmap(file_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    280, 380, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                self.add_image_preview.setPixmap(scaled)
                self.add_image_preview.setStyleSheet("border: 1px solid #ccc;")
            
            self._logger.info(f"Selected image: {file_path}")
    
    def _auto_detect_color(self) -> None:
        if not self._selected_image_path:
            QMessageBox.warning(self, "提示", "请先选择图片")
            return
        
        try:
            if not self._image_service:
                raise RuntimeError("Image service not initialized")
            
            self.statusbar.showMessage("正在识别颜色...")
            
            result = self._image_service.process_image_file(
                self._selected_image_path,
                output_path=None,
                remove_background=False,
                classify_color=True,
                resize=True
            )
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"颜色识别失败: {result.error_message}")
                return
            
            processed_result = result.data
            if processed_result.color_info:
                dominant_color = processed_result.color_info.dominant_color
                
                index = self.add_color_combo.findText(dominant_color)
                if index >= 0:
                    self.add_color_combo.setCurrentIndex(index)
                
                self.statusbar.showMessage(f"自动识别颜色: {dominant_color}", 3000)
                self._logger.info(f"Auto-detected color: {dominant_color}")
            
        except Exception as e:
            self._logger.error(f"Color detection failed: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"颜色识别失败: {e}")
    
    def _clear_add_form(self) -> None:
        self.add_name_edit.clear()
        self.add_brand_edit.clear()
        self.add_price_spin.setValue(0)
        self.add_tags_edit.clear()
        self.add_notes_edit.clear()
        self.add_thickness_spin.setValue(3)
        self.add_purchase_date.setDate(datetime.now())
        self.add_image_preview.setText("点击选择图片")
        self.add_image_preview.setStyleSheet("background-color: #f0f0f0; border: 2px dashed #999;")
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
                raise RuntimeError("Services not initialized")
            
            self.statusbar.showMessage("正在保存衣物...")
            
            image_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{name}.png"
            output_path = config.images_dir / image_filename
            
            remove_bg = self.add_remove_bg_check.isChecked()
            
            process_result = self._image_service.process_image_file(
                self._selected_image_path,
                output_path=str(output_path),
                remove_background=remove_bg,
                classify_color=False,
                resize=True
            )
            
            if not process_result.success:
                QMessageBox.warning(self, "错误", f"图像处理失败: {process_result.error_message}")
                return
            
            tags_str = self.add_tags_edit.text().strip()
            tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else []
            
            purchase_date = self.add_purchase_date.date().toPyDate()
            
            item = ClothingItem(
                name=name,
                category=self.add_category_combo.currentText(),
                sub_category=self.add_sub_category_combo.currentText(),
                color=self.add_color_combo.currentText(),
                brand=self.add_brand_edit.text().strip(),
                purchase_date=purchase_date,
                price=self.add_price_spin.value(),
                image_path=str(output_path),
                season=self.add_season_combo.currentText(),
                thickness=self.add_thickness_spin.value(),
                tags=tags,
                notes=self.add_notes_edit.toPlainText().strip()
            )
            
            add_result = self._data_service.add_clothing_item(item)
            
            if not add_result.success:
                QMessageBox.warning(self, "错误", f"保存失败: {add_result.error_message}")
                return
            
            item_id = add_result.data
            item.id = item_id
            
            self._logger.info(f"Clothing item saved: {name}, ID: {item_id}")
            
            QMessageBox.information(self, "成功", f"衣物 \"{name}\" 添加成功！")
            self._clear_add_form()
            self._load_wardrobe()
            
            if hasattr(self, 'virtual_tryon'):
                self.virtual_tryon.refresh_items()
            if hasattr(self, 'analytics'):
                self.analytics.refresh_data()
            
            self.statusbar.showMessage("衣物保存成功", 3000)
            
        except Exception as e:
            self._logger.error(f"Failed to save clothing item: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"保存失败: {e}")
    
    def _generate_recommendations(self) -> None:
        if not self._current_weather:
            QMessageBox.warning(self, "提示", "请先获取天气信息")
            return
        
        try:
            if not self._data_service or not self._recommendation_service:
                raise RuntimeError("Services not initialized")
            
            scene_key = self.rec_scene_combo.currentData()
            num_recommendations = self.rec_count_spin.value()
            
            items_result = self._data_service.get_all_clothing_items()
            
            if not items_result.success:
                QMessageBox.warning(self, "错误", f"获取衣物数据失败: {items_result.error_message}")
                return
            
            all_items = items_result.data
            
            if not all_items:
                QMessageBox.warning(self, "提示", "衣橱为空，请先添加衣物")
                return
            
            self.statusbar.showMessage("正在生成穿搭推荐...")
            self._logger.info(f"Generating recommendations for scene: {scene_key}")
            
            rec_result = self._recommendation_service.generate_recommendations(
                items=all_items,
                scene=scene_key,
                weather_data=self._current_weather,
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
                group = QGroupBox(f"推荐方案 #{i+1} (评分: {candidate.scores.total_score:.2f})")
                group.setStyleSheet("""
                    QGroupBox {
                        font-weight: bold;
                        border: 2px solid #3498db;
                        border-radius: 8px;
                        margin-top: 10px;
                        padding-top: 10px;
                    }
                    QGroupBox::title {
                        subcontrol-origin: margin;
                        left: 10px;
                        padding: 0 3px 0 3px;
                    }
                """)
                
                layout = QVBoxLayout(group)
                
                reason_label = QLabel(f"推荐理由: {candidate.recommendation_reason}")
                reason_label.setWordWrap(True)
                reason_label.setStyleSheet("color: #666; font-weight: normal;")
                layout.addWidget(reason_label)
                
                scores_group = QGroupBox("评分详情")
                scores_group.setStyleSheet("QGroupBox { font-weight: normal; }")
                scores_layout = QHBoxLayout(scores_group)
                
                factor_names = {
                    "scene_match": "场景匹配",
                    "temperature_match": "温度匹配",
                    "color_match": "颜色搭配",
                    "usage_frequency": "使用频率",
                    "last_worn": "最近穿着"
                }
                
                for factor, score in [
                    ("scene_match", candidate.scores.scene_match),
                    ("temperature_match", candidate.scores.temperature_match),
                    ("color_match", candidate.scores.color_match),
                    ("usage_frequency", candidate.scores.usage_frequency),
                    ("last_worn", candidate.scores.last_worn)
                ]:
                    factor_label = QLabel(f"{factor_names.get(factor, factor)}: {score:.2f}")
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
                        item_group = QGroupBox(item_type)
                        item_group.setStyleSheet("QGroupBox { font-weight: normal; }")
                        item_layout = QVBoxLayout(item_group)
                        
                        img_label = QLabel()
                        if item.image_path and Path(item.image_path).exists():
                            pixmap = QPixmap(item.image_path)
                            if not pixmap.isNull():
                                scaled = pixmap.scaled(100, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                                img_label.setPixmap(scaled)
                        img_label.setAlignment(Qt.AlignCenter)
                        item_layout.addWidget(img_label)
                        
                        name_label = QLabel(item.name)
                        name_label.setAlignment(Qt.AlignCenter)
                        item_layout.addWidget(name_label)
                        
                        color_label = QLabel(f"{item.color} - {item.sub_category}")
                        color_label.setAlignment(Qt.AlignCenter)
                        color_label.setStyleSheet("color: #666; font-size: 11px;")
                        item_layout.addWidget(color_label)
                        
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
            
            self.rec_results_layout.addStretch()
            self.statusbar.showMessage(f"已生成 {len(candidates)} 个推荐方案", 3000)
            self._logger.info(f"Generated {len(candidates)} recommendations")
            
        except Exception as e:
            self._logger.error(f"Failed to generate recommendations: {e}")
            log_exception(e)
            QMessageBox.critical(self, "错误", f"生成推荐失败: {e}")
    
    def _save_outfit(self, candidate: RecommendedOutfit) -> None:
        try:
            if not self._data_service:
                raise RuntimeError("Data service not initialized")
            
            scene_key = self.rec_scene_combo.currentData()
            scene_name = config.SCENE_TYPES.get(scene_key, {}).get("name", "自定义")
            
            name_parts = []
            if candidate.top:
                name_parts.append(candidate.top.name)
            if candidate.bottom:
                name_parts.append(candidate.bottom.name)
            
            outfit_name = f"{scene_name}穿搭 - {' + '.join(name_parts[:2])}" if name_parts else f"{scene_name}穿搭"
            
            accessories_ids = [acc.id for acc in candidate.accessories if acc.id]
            
            outfit = Outfit(
                name=outfit_name,
                scene=scene_key,
                top_item_id=candidate.top.id if candidate.top and candidate.top.id else None,
                bottom_item_id=candidate.bottom.id if candidate.bottom and candidate.bottom.id else None,
                outerwear_item_id=candidate.outerwear.id if candidate.outerwear and candidate.outerwear.id else None,
                shoes_item_id=candidate.shoes.id if candidate.shoes and candidate.shoes.id else None,
                accessories_ids=accessories_ids,
                rating=round(candidate.scores.total_score * 5)
            )
            
            result = self._data_service.add_outfit(outfit)
            
            if not result.success:
                QMessageBox.warning(self, "错误", f"保存失败: {result.error_message}")
                return
            
            outfit_id = result.data
            self._logger.info(f"Outfit saved: ID {outfit_id}")
            
            QMessageBox.information(self, "成功", f"穿搭已保存 (ID: {outfit_id})")
            self._load_outfits()
            
        except Exception as e:
            self._logger.error(f"Failed to save outfit: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"保存失败: {e}")
    
    def _mark_outfit_worn(self, candidate: RecommendedOutfit) -> None:
        try:
            if not self._data_service:
                raise RuntimeError("Data service not initialized")
            
            today = datetime.now()
            marked = 0
            
            for item in [candidate.top, candidate.bottom, candidate.outerwear, candidate.shoes]:
                if item and item.id:
                    result = self._data_service.increment_usage(item.id, today)
                    if result.success:
                        marked += 1
            
            for acc in candidate.accessories:
                if acc.id:
                    result = self._data_service.increment_usage(acc.id, today)
                    if result.success:
                        marked += 1
            
            self._logger.info(f"Marked {marked} items as worn")
            
            QMessageBox.information(self, "成功", f"已标记 {marked} 件衣物为已穿着")
            self._load_wardrobe()
            self.analytics.refresh_data()
            
        except Exception as e:
            self._logger.error(f"Failed to mark outfit as worn: {e}")
            log_exception(e)
            QMessageBox.warning(self, "错误", f"标记失败: {e}")
    
    def _load_outfits(self) -> None:
        self.outfits_list.clear()
        
        try:
            if not self._data_service:
                raise RuntimeError("Data service not initialized")
            
            result = self._data_service.get_all_outfits()
            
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
            
            for outfit in outfits:
                scene_name = config.SCENE_TYPES.get(outfit.scene, {}).get("name", "自定义")
                text = f"[{scene_name}] {outfit.name} (穿着次数: {outfit.worn_count})"
                item = QListWidgetItem(text)
                item.setData(Qt.UserRole, outfit.id)
                self.outfits_list.addItem(item)
            
            self._logger.debug(f"Loaded {len(outfits)} outfits")
            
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
                    raise RuntimeError("Data service not initialized")
                
                result = self._data_service.delete_outfit(outfit_id)
                
                if result.success:
                    self._load_outfits()
                    self.statusbar.showMessage("穿搭已删除", 3000)
                    self._logger.info(f"Outfit deleted: ID {outfit_id}")
                else:
                    QMessageBox.warning(self, "错误", f"删除失败: {result.error_message}")
                    
            except Exception as e:
                self._logger.error(f"Failed to delete outfit: {e}")
                log_exception(e)
                QMessageBox.warning(self, "错误", f"删除失败: {e}")
    
    def _import_image(self) -> None:
        self.tabs.setCurrentIndex(1)
    
    def _export_data(self) -> None:
        QMessageBox.information(self, "提示", "导出功能开发中...")
    
    def _show_about(self) -> None:
        QMessageBox.about(
            self, "关于智能衣橱",
            """
            <h3>智能个人衣橱管理与穿搭推荐系统</h3>
            <p>版本: 2.0.0 (重构版)</p>
            <p>功能特点:</p>
            <ul>
                <li>• 服务层架构，业务逻辑与UI彻底解耦</li>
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
