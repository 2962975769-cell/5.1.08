#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
UI业务逻辑服务层
负责处理UI层中的业务逻辑，与服务层交互
"""

from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config import config
from services import (
    WeatherService,
    RecommendationService,
    DataService,
    ImageService,
    ServiceResult,
    RecommendedOutfit
)
from database.models import ClothingItem, Outfit
from core import get_logger, log_exception, ValidationError
from .ui_utils import ImageLoader, StringUtils, CategoryUtils, FilterUtils
from .constants import ui_constants, category_mappings


@dataclass
class WeatherDisplayData:
    city: str
    temperature_current: float
    temperature_category: str
    weather_description: str
    clothing_suggestion: str
    is_mock: bool
    ideal_thickness: int
    is_cold: bool


@dataclass
class OutfitSaveRequest:
    candidate: RecommendedOutfit
    scene_key: str
    scene_name: str


class UIBusinessService:
    _logger = get_logger("UIBusinessService")
    
    def __init__(
        self,
        weather_service: Optional[WeatherService] = None,
        recommendation_service: Optional[RecommendationService] = None,
        data_service: Optional[DataService] = None,
        image_service: Optional[ImageService] = None
    ):
        self._weather_service = weather_service
        self._recommendation_service = recommendation_service
        self._data_service = data_service
        self._image_service = image_service
    
    def set_services(
        self,
        weather_service: Optional[WeatherService] = None,
        recommendation_service: Optional[RecommendationService] = None,
        data_service: Optional[DataService] = None,
        image_service: Optional[ImageService] = None
    ) -> None:
        if weather_service:
            self._weather_service = weather_service
        if recommendation_service:
            self._recommendation_service = recommendation_service
        if data_service:
            self._data_service = data_service
        if image_service:
            self._image_service = image_service
    
    def get_weather_display_data(self, city: str) -> ServiceResult[WeatherDisplayData]:
        if not self._weather_service:
            return ServiceResult.fail(
                error_message="天气服务未初始化",
                error_code="UI001"
            )
        
        try:
            result = self._weather_service.get_weather_by_city(city)
            if not result.success:
                return ServiceResult.fail(
                    error_message=result.error_message,
                    error_code=result.error_code,
                    detail=result.detail
                )
            
            weather_data = result.data
            
            ideal_thickness = self._weather_service.get_ideal_thickness(weather_data)
            is_cold = self._weather_service.is_cold(weather_data)
            
            display_data = WeatherDisplayData(
                city=weather_data.city,
                temperature_current=weather_data.temperature_current,
                temperature_category=weather_data.temperature_category.value,
                weather_description=weather_data.weather_description,
                clothing_suggestion=weather_data.clothing_suggestion.notes,
                is_mock=weather_data.is_mock,
                ideal_thickness=ideal_thickness,
                is_cold=is_cold
            )
            
            return ServiceResult.ok(display_data)
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"获取天气数据失败: {e}",
                error_code="UI002"
            )
    
    def convert_weather_to_dict(self, display_data: WeatherDisplayData) -> Dict[str, Any]:
        return {
            "city": display_data.city,
            "temperature": {
                "current": display_data.temperature_current,
                "category": display_data.temperature_category
            },
            "weather": {
                "id": 0,
                "description": display_data.weather_description
            },
            "clothing_suggestion": {
                "notes": display_data.clothing_suggestion
            },
            "is_mock": display_data.is_mock
        }
    
    def generate_recommendations(
        self,
        scene_key: str,
        weather_dict: Dict[str, Any],
        num_recommendations: int = ui_constants.RECOMMENDATION_COUNT_DEFAULT
    ) -> ServiceResult[List[RecommendedOutfit]]:
        if not self._data_service or not self._recommendation_service:
            return ServiceResult.fail(
                error_message="服务未初始化",
                error_code="UI003"
            )
        
        try:
            items_result = self._data_service.get_all_clothing_items()
            if not items_result.success:
                return ServiceResult.fail(
                    error_message=f"获取衣物数据失败: {items_result.error_message}",
                    error_code=items_result.error_code
                )
            
            all_items = items_result.data
            if not all_items:
                return ServiceResult.fail(
                    error_message="衣橱为空，请先添加衣物",
                    error_code="UI004"
                )
            
            rec_result = self._recommendation_service.generate_recommendations(
                items=all_items,
                scene=scene_key,
                weather_data=weather_dict,
                num_recommendations=num_recommendations
            )
            
            return rec_result
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"生成推荐失败: {e}",
                error_code="UI005"
            )
    
    def save_outfit(self, request: OutfitSaveRequest) -> ServiceResult[int]:
        if not self._data_service:
            return ServiceResult.fail(
                error_message="数据服务未初始化",
                error_code="UI006"
            )
        
        try:
            candidate = request.candidate
            
            outfit_name = StringUtils.generate_outfit_name(
                request.scene_name,
                [candidate.top, candidate.bottom],
                max_items=2
            )
            
            accessories_ids = [
                acc.id for acc in candidate.accessories 
                if hasattr(acc, 'id') and acc.id
            ]
            
            outfit = Outfit(
                name=outfit_name,
                scene=request.scene_key,
                top_item_id=self._get_item_id(candidate.top),
                bottom_item_id=self._get_item_id(candidate.bottom),
                outerwear_item_id=self._get_item_id(candidate.outerwear),
                shoes_item_id=self._get_item_id(candidate.shoes),
                accessories_ids=accessories_ids,
                rating=round(candidate.scores.total_score * 5)
            )
            
            return self._data_service.add_outfit(outfit)
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"保存穿搭失败: {e}",
                error_code="UI007"
            )
    
    def _get_item_id(self, item: Optional[Any]) -> Optional[int]:
        if item is None:
            return None
        if hasattr(item, 'id') and item.id:
            return item.id
        return None
    
    def mark_outfit_as_worn(self, candidate: RecommendedOutfit) -> ServiceResult[int]:
        if not self._data_service:
            return ServiceResult.fail(
                error_message="数据服务未初始化",
                error_code="UI008"
            )
        
        try:
            today = datetime.now()
            marked_count = 0
            
            items_to_mark = [
                candidate.top,
                candidate.bottom,
                candidate.outerwear,
                candidate.shoes
            ]
            items_to_mark.extend(candidate.accessories)
            
            for item in items_to_mark:
                if item and hasattr(item, 'id') and item.id:
                    result = self._data_service.increment_usage(item.id, today)
                    if result.success:
                        marked_count += 1
            
            self._logger.info(f"Marked {marked_count} items as worn")
            return ServiceResult.ok(marked_count)
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"标记已穿着失败: {e}",
                error_code="UI009"
            )
    
    def process_and_save_clothing_item(
        self,
        item_data: Dict[str, Any],
        image_path: str,
        remove_background: bool = True
    ) -> ServiceResult[ClothingItem]:
        if not self._data_service or not self._image_service:
            return ServiceResult.fail(
                error_message="服务未初始化",
                error_code="UI010"
            )
        
        try:
            output_path = ImageLoader.generate_output_path(item_data.get("name", "unnamed"))
            
            process_result = self._image_service.process_image_file(
                image_path,
                output_path=str(output_path),
                remove_background=remove_background,
                classify_color=False,
                resize=True
            )
            
            if not process_result.success:
                return ServiceResult.fail(
                    error_message=f"图像处理失败: {process_result.error_message}",
                    error_code=process_result.error_code
                )
            
            tags_str = item_data.get("tags", "")
            tags = StringUtils.parse_tags(tags_str)
            
            item = ClothingItem(
                name=item_data.get("name", ""),
                category=item_data.get("category", ""),
                sub_category=item_data.get("sub_category", ""),
                color=item_data.get("color", ""),
                brand=item_data.get("brand", ""),
                purchase_date=item_data.get("purchase_date", datetime.now().date()),
                price=item_data.get("price", 0.0),
                image_path=str(output_path),
                season=item_data.get("season", "四季"),
                thickness=item_data.get("thickness", ui_constants.THICKNESS_SPIN_DEFAULT),
                tags=tags,
                notes=item_data.get("notes", "")
            )
            
            add_result = self._data_service.add_clothing_item(item)
            
            if not add_result.success:
                return ServiceResult.fail(
                    error_message=f"保存失败: {add_result.error_message}",
                    error_code=add_result.error_code
                )
            
            item.id = add_result.data
            return ServiceResult.ok(item)
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"保存衣物失败: {e}",
                error_code="UI011"
            )
    
    def auto_detect_color(self, image_path: str) -> ServiceResult[str]:
        if not self._image_service:
            return ServiceResult.fail(
                error_message="图像服务未初始化",
                error_code="UI012"
            )
        
        try:
            result = self._image_service.process_image_file(
                image_path,
                output_path=None,
                remove_background=False,
                classify_color=True,
                resize=True
            )
            
            if not result.success:
                return ServiceResult.fail(
                    error_message=result.error_message,
                    error_code=result.error_code
                )
            
            processed_result = result.data
            if processed_result.color_info:
                dominant_color = processed_result.color_info.dominant_color
                return ServiceResult.ok(dominant_color)
            
            return ServiceResult.fail(
                error_message="无法识别颜色",
                error_code="UI013"
            )
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"颜色识别失败: {e}",
                error_code="UI014"
            )
    
    def get_filtered_clothing(
        self,
        category_text: str,
        color_text: str
    ) -> ServiceResult[List[ClothingItem]]:
        if not self._data_service:
            return ServiceResult.fail(
                error_message="数据服务未初始化",
                error_code="UI015"
            )
        
        try:
            filters = FilterUtils.build_filters(category_text, color_text)
            
            if filters:
                return self._data_service.get_clothing_by_filters(filters)
            else:
                return self._data_service.get_all_clothing_items()
                
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"获取衣物列表失败: {e}",
                error_code="UI016"
            )
    
    def get_formatted_outfit_list(self) -> ServiceResult[List[Dict[str, Any]]]:
        if not self._data_service:
            return ServiceResult.fail(
                error_message="数据服务未初始化",
                error_code="UI017"
            )
        
        try:
            result = self._data_service.get_all_outfits()
            if not result.success:
                return result
            
            outfits = result.data
            formatted_list = []
            
            for outfit in outfits:
                scene_name = config.SCENE_TYPES.get(
                    outfit.scene, {}
                ).get("name", "自定义")
                
                formatted_list.append({
                    "id": outfit.id,
                    "display_text": f"[{scene_name}] {outfit.name} (穿着次数: {outfit.worn_count})",
                    "scene_name": scene_name,
                    "outfit": outfit
                })
            
            return ServiceResult.ok(formatted_list)
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.fail(
                error_message=f"获取穿搭列表失败: {e}",
                error_code="UI018"
            )


_ui_business_service: Optional[UIBusinessService] = None


def get_ui_business_service() -> UIBusinessService:
    global _ui_business_service
    if _ui_business_service is None:
        _ui_business_service = UIBusinessService()
    return _ui_business_service
