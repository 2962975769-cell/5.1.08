from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .base_service import BaseService, ServiceResult
from config import config
from core import (
    get_logger,
    DatabaseError,
    DatabaseConnectionError,
    DatabaseQueryError,
    ValidationError,
    validate_not_none,
    validate_not_empty,
    log_exception
)

from database.db_manager import DatabaseManager
from database.models import ClothingItem, Outfit


@dataclass
class WardrobeStatistics:
    total_items: int
    category_counts: Dict[str, int]
    color_counts: Dict[str, int]
    average_usage: float
    unused_items_count: int
    unused_items: List[ClothingItem]


class DataService(BaseService):
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        super().__init__("DataService")
        self._db = db_manager or DatabaseManager()
    
    def _do_initialize(self) -> ServiceResult[bool]:
        self._logger.info("DataService initialized")
        return ServiceResult.ok(True)
    
    def _do_shutdown(self) -> ServiceResult[bool]:
        try:
            self._db.close()
            self._logger.info("Database connection closed")
            return ServiceResult.ok(True)
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def add_clothing_item(self, item: ClothingItem) -> ServiceResult[int]:
        self._check_initialized()
        
        try:
            validate_not_none(item, "衣物数据")
            validate_not_empty(item.name, "衣物名称")
            
            item_id = self._db.add_clothing_item(item)
            self._logger.info(f"Added clothing item: {item.name}, ID: {item_id}")
            return ServiceResult.ok(item_id)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def update_clothing_item(self, item: ClothingItem) -> ServiceResult[bool]:
        self._check_initialized()
        
        try:
            validate_not_none(item, "衣物数据")
            validate_not_none(item.id, "衣物ID")
            
            success = self._db.update_clothing_item(item)
            if success:
                self._logger.info(f"Updated clothing item ID: {item.id}")
            return ServiceResult.ok(success)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def delete_clothing_item(self, item_id: int) -> ServiceResult[bool]:
        self._check_initialized()
        
        try:
            validate_not_none(item_id, "衣物ID")
            
            success = self._db.delete_clothing_item(item_id)
            if success:
                self._logger.info(f"Deleted clothing item ID: {item_id}")
            return ServiceResult.ok(success)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_clothing_item(self, item_id: int) -> ServiceResult[Optional[ClothingItem]]:
        self._check_initialized()
        
        try:
            validate_not_none(item_id, "衣物ID")
            
            item = self._db.get_clothing_item(item_id)
            return ServiceResult.ok(item)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_all_clothing_items(
        self,
        category: Optional[str] = None
    ) -> ServiceResult[List[ClothingItem]]:
        self._check_initialized()
        
        try:
            items = self._db.get_all_clothing_items(category)
            self._logger.debug(f"Retrieved {len(items)} clothing items")
            return ServiceResult.ok(items)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_clothing_by_filters(
        self,
        filters: Dict[str, Any]
    ) -> ServiceResult[List[ClothingItem]]:
        self._check_initialized()
        
        try:
            validate_not_none(filters, "筛选条件")
            
            items = self._db.get_clothing_by_filters(filters)
            self._logger.debug(f"Retrieved {len(items)} items with filters: {filters}")
            return ServiceResult.ok(items)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def increment_usage(
        self,
        item_id: int,
        date: Optional[datetime] = None
    ) -> ServiceResult[bool]:
        self._check_initialized()
        
        try:
            validate_not_none(item_id, "衣物ID")
            
            success = self._db.increment_usage(item_id, date)
            if success:
                self._logger.info(f"Incremented usage for item ID: {item_id}")
            return ServiceResult.ok(success)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_statistics(self) -> ServiceResult[WardrobeStatistics]:
        self._check_initialized()
        
        try:
            stats = self._db.get_statistics()
            
            result = WardrobeStatistics(
                total_items=stats["total_items"],
                category_counts=stats["category_counts"],
                color_counts=stats["color_counts"],
                average_usage=stats["average_usage"],
                unused_items_count=stats["unused_items_count"],
                unused_items=stats["unused_items"]
            )
            
            self._logger.info(f"Statistics retrieved: total items={result.total_items}")
            return ServiceResult.ok(result)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def add_outfit(self, outfit: Outfit) -> ServiceResult[int]:
        self._check_initialized()
        
        try:
            validate_not_none(outfit, "穿搭数据")
            
            outfit_id = self._db.add_outfit(outfit)
            self._logger.info(f"Added outfit: {outfit.name}, ID: {outfit_id}")
            return ServiceResult.ok(outfit_id)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def update_outfit(self, outfit: Outfit) -> ServiceResult[bool]:
        self._check_initialized()
        
        try:
            validate_not_none(outfit, "穿搭数据")
            validate_not_none(outfit.id, "穿搭ID")
            
            success = self._db.update_outfit(outfit)
            if success:
                self._logger.info(f"Updated outfit ID: {outfit.id}")
            return ServiceResult.ok(success)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def delete_outfit(self, outfit_id: int) -> ServiceResult[bool]:
        self._check_initialized()
        
        try:
            validate_not_none(outfit_id, "穿搭ID")
            
            success = self._db.delete_outfit(outfit_id)
            if success:
                self._logger.info(f"Deleted outfit ID: {outfit_id}")
            return ServiceResult.ok(success)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_outfit(self, outfit_id: int) -> ServiceResult[Optional[Outfit]]:
        self._check_initialized()
        
        try:
            validate_not_none(outfit_id, "穿搭ID")
            
            outfit = self._db.get_outfit(outfit_id)
            return ServiceResult.ok(outfit)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_all_outfits(
        self,
        scene: Optional[str] = None
    ) -> ServiceResult[List[Outfit]]:
        self._check_initialized()
        
        try:
            outfits = self._db.get_all_outfits(scene)
            self._logger.debug(f"Retrieved {len(outfits)} outfits")
            return ServiceResult.ok(outfits)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def get_items_by_category(
        self,
        categories: List[str]
    ) -> ServiceResult[Dict[str, List[ClothingItem]]]:
        self._check_initialized()
        
        try:
            result = {}
            for category in categories:
                items = self._db.get_all_clothing_items(category)
                result[category] = items
            
            return ServiceResult.ok(result)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def search_clothing(
        self,
        keyword: str,
        search_in_name: bool = True,
        search_in_brand: bool = True,
        search_in_tags: bool = True
    ) -> ServiceResult[List[ClothingItem]]:
        self._check_initialized()
        
        try:
            all_items = self._db.get_all_clothing_items()
            results = []
            
            keyword_lower = keyword.lower()
            
            for item in all_items:
                match = False
                
                if search_in_name and keyword_lower in item.name.lower():
                    match = True
                
                if search_in_brand and item.brand and keyword_lower in item.brand.lower():
                    match = True
                
                if search_in_tags and item.tags:
                    if any(keyword_lower in tag.lower() for tag in item.tags):
                        match = True
                
                if match:
                    results.append(item)
            
            self._logger.debug(f"Search for '{keyword}' returned {len(results)} items")
            return ServiceResult.ok(results)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def mark_outfit_worn(
        self,
        outfit: Outfit,
        date: Optional[datetime] = None
    ) -> ServiceResult[int]:
        self._check_initialized()
        
        try:
            validate_not_none(outfit, "穿搭数据")
            
            marked_count = 0
            item_ids = []
            
            if outfit.top_item_id:
                item_ids.append(outfit.top_item_id)
            if outfit.bottom_item_id:
                item_ids.append(outfit.bottom_item_id)
            if outfit.outerwear_item_id:
                item_ids.append(outfit.outerwear_item_id)
            if outfit.shoes_item_id:
                item_ids.append(outfit.shoes_item_id)
            
            for acc_id in outfit.accessories_ids:
                if acc_id:
                    item_ids.append(acc_id)
            
            for item_id in item_ids:
                if item_id:
                    success = self._db.increment_usage(item_id, date)
                    if success:
                        marked_count += 1
            
            outfit.worn_count += 1
            outfit.last_worn_date = date or datetime.now()
            self._db.update_outfit(outfit)
            
            self._logger.info(f"Marked {marked_count} items as worn from outfit ID: {outfit.id}")
            return ServiceResult.ok(marked_count)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
