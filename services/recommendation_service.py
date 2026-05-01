from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from collections import Counter

from .base_service import BaseService, ServiceResult
from config import config
from core import (
    get_logger,
    RecommendationError,
    InsufficientDataError,
    InvalidSceneError,
    ValidationError,
    validate_not_none,
    validate_in_range,
    log_exception
)

from database.models import ClothingItem, Outfit


class SceneType(Enum):
    BUSINESS = "business"
    CASUAL = "casual"
    SPORTS = "sports"
    DATE = "date"
    FORMAL = "formal"


@dataclass
class OutfitScore:
    scene_match: float = 0.0
    temperature_match: float = 0.0
    color_match: float = 0.0
    usage_frequency: float = 0.0
    last_worn: float = 0.0
    total_score: float = 0.0


@dataclass
class RecommendedOutfit:
    top: Optional[ClothingItem] = None
    bottom: Optional[ClothingItem] = None
    outerwear: Optional[ClothingItem] = None
    shoes: Optional[ClothingItem] = None
    accessories: List[ClothingItem] = field(default_factory=list)
    scores: OutfitScore = field(default_factory=OutfitScore)
    recommendation_reason: str = ""
    scene: str = ""


class RecommendationService(BaseService):
    def __init__(self):
        super().__init__("RecommendationService")
        self._weights = config.RECOMMENDATION_WEIGHTS
    
    def _do_initialize(self) -> ServiceResult[bool]:
        self._logger.info("RecommendationService initialized")
        return ServiceResult.ok(True)
    
    def _do_shutdown(self) -> ServiceResult[bool]:
        return ServiceResult.ok(True)
    
    def generate_recommendations(
        self,
        items: List[ClothingItem],
        scene: str,
        weather_data: Dict[str, Any],
        num_recommendations: int = 3
    ) -> ServiceResult[List[RecommendedOutfit]]:
        self._check_initialized()
        
        try:
            validate_not_none(items, "衣物列表")
            validate_not_none(weather_data, "天气数据")
            validate_in_range(num_recommendations, 1, 10, "推荐数量")
            
            if scene not in config.SCENE_TYPES:
                raise InvalidSceneError(
                    message=f"无效的场景类型: {scene}",
                    detail={"available_scenes": list(config.SCENE_TYPES.keys())}
                )
            
            if not items:
                raise InsufficientDataError(
                    message="没有可用的衣物数据",
                    detail={"item_count": 0}
                )
            
            self._logger.info(f"Generating {num_recommendations} recommendations for scene: {scene}")
            
            temperature = weather_data.get("temperature", {}).get("current", 15)
            temp_category = weather_data.get("temperature", {}).get("category", "cool")
            weather_id = weather_data.get("weather", {}).get("id", 800)
            is_raining = 200 <= weather_id < 600
            
            candidates = self._generate_candidates(
                items, scene, temperature, temp_category, is_raining
            )
            
            candidates.sort(key=lambda x: x.scores.total_score, reverse=True)
            
            result = candidates[:num_recommendations]
            
            self._logger.info(f"Generated {len(result)} recommendations")
            return ServiceResult.ok(result)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def _generate_candidates(
        self,
        items: List[ClothingItem],
        scene: str,
        temperature: float,
        temp_category: str,
        is_raining: bool
    ) -> List[RecommendedOutfit]:
        tops = [i for i in items if i.category == "top"]
        bottoms = [i for i in items if i.category == "bottom"]
        outerwears = [i for i in items if i.category == "outerwear"]
        shoes = [i for i in items if i.category == "shoes"]
        accessories = [i for i in items if i.category == "accessories"]
        
        if not tops:
            tops = [None]
        if not bottoms:
            bottoms = [None]
        if not shoes:
            shoes = [None]
        
        candidates = []
        
        need_outerwear = temperature < 15 or is_raining
        if need_outerwear and not outerwears:
            outerwears = [None]
        elif not need_outerwear:
            outerwears = [None]
        
        scene_config = config.SCENE_TYPES.get(scene, config.SCENE_TYPES["casual"])
        
        for top in tops:
            for bottom in bottoms:
                for outerwear in outerwears:
                    for shoe in shoes:
                        candidate = RecommendedOutfit(
                            top=top,
                            bottom=bottom,
                            outerwear=outerwear,
                            shoes=shoe,
                            scene=scene
                        )
                        
                        scores = self._calculate_scores(
                            candidate, scene_config, temperature, temp_category, is_raining
                        )
                        
                        candidate.scores = scores
                        candidate.recommendation_reason = self._generate_reason(
                            candidate, scores, scene_config, is_raining
                        )
                        
                        if accessories:
                            candidate.accessories = self._find_matching_accessories(
                                candidate, accessories, scene_config
                            )[:2]
                        
                        candidates.append(candidate)
        
        return candidates
    
    def _calculate_scores(
        self,
        outfit: RecommendedOutfit,
        scene_config: Dict,
        temperature: float,
        temp_category: str,
        is_raining: bool
    ) -> OutfitScore:
        scores = OutfitScore()
        
        items_to_score = []
        if outfit.top:
            items_to_score.append(outfit.top)
        if outfit.bottom:
            items_to_score.append(outfit.bottom)
        if outfit.outerwear:
            items_to_score.append(outfit.outerwear)
        if outfit.shoes:
            items_to_score.append(outfit.shoes)
        
        if not items_to_score:
            return scores
        
        scores.scene_match = self._calculate_scene_score(outfit, scene_config)
        scores.temperature_match = self._calculate_temperature_score(
            items_to_score, temperature, temp_category, is_raining
        )
        scores.color_match = self._calculate_color_score(outfit)
        scores.usage_frequency = self._calculate_usage_score(items_to_score)
        scores.last_worn = self._calculate_recency_score(items_to_score)
        
        scores.total_score = sum(
            getattr(scores, factor) * self._weights.get(factor, 0)
            for factor in ["scene_match", "temperature_match", "color_match", "usage_frequency", "last_worn"]
        )
        
        return scores
    
    def _calculate_scene_score(
        self,
        outfit: RecommendedOutfit,
        scene_config: Dict
    ) -> float:
        scene_score = 0.0
        scene_count = 0
        
        preferred_tops = scene_config["weight"].get("top", [])
        preferred_bottoms = scene_config["weight"].get("bottom", [])
        preferred_shoes = scene_config["weight"].get("shoes", [])
        preferred_colors = scene_config["weight"].get("colors", [])
        
        if outfit.top:
            scene_count += 1
            if outfit.top.sub_category in preferred_tops:
                scene_score += 1.0
            elif preferred_tops:
                scene_score += 0.3
            else:
                scene_score += 0.5
            
            if outfit.top.color in preferred_colors:
                scene_score += 0.5
        
        if outfit.bottom:
            scene_count += 1
            if outfit.bottom.sub_category in preferred_bottoms:
                scene_score += 1.0
            elif preferred_bottoms:
                scene_score += 0.3
            else:
                scene_score += 0.5
            
            if outfit.bottom.color in preferred_colors:
                scene_score += 0.5
        
        if outfit.outerwear:
            scene_count += 1
            if outfit.outerwear.color in preferred_colors:
                scene_score += 0.5
            else:
                scene_score += 0.3
        
        if outfit.shoes:
            scene_count += 1
            if outfit.shoes.sub_category in preferred_shoes:
                scene_score += 1.0
            elif preferred_shoes:
                scene_score += 0.3
            else:
                scene_score += 0.5
            
            if outfit.shoes.color in preferred_colors:
                scene_score += 0.5
        
        max_possible = scene_count * 1.5 if preferred_colors else scene_count * 1.0
        return scene_score / max(max_possible, 1)
    
    def _calculate_temperature_score(
        self,
        items: List[ClothingItem],
        temperature: float,
        temp_category: str,
        is_raining: bool
    ) -> float:
        temp_score = 0.0
        temp_count = 0
        
        ideal_thickness = self._get_ideal_thickness(temperature)
        
        for item in items:
            temp_count += 1
            thickness_diff = abs(item.thickness - ideal_thickness)
            temp_score += max(0, 1.0 - thickness_diff * 0.25)
            
            if self._check_season_match(item.season, temp_category):
                temp_score += 0.3
        
        if is_raining:
            for item in items:
                if item.category == "shoes":
                    if item.sub_category in ["靴子", "皮鞋"]:
                        temp_score += 0.5
                    else:
                        temp_score -= 0.2
        
        max_possible = temp_count * 1.3 + (0.5 if is_raining else 0)
        return temp_score / max(max_possible, 1)
    
    def _calculate_color_score(self, outfit: RecommendedOutfit) -> float:
        color_score = 0.0
        color_count = 0
        
        colors = []
        if outfit.top:
            colors.append(outfit.top.color)
        if outfit.bottom:
            colors.append(outfit.bottom.color)
        if outfit.outerwear:
            colors.append(outfit.outerwear.color)
        if outfit.shoes:
            colors.append(outfit.shoes.color)
        
        if len(colors) >= 2:
            for i in range(len(colors)):
                for j in range(i + 1, len(colors)):
                    color_count += 1
                    if self._check_color_match(colors[i], colors[j]):
                        color_score += 1.0
                    else:
                        color_score += 0.2
        
        unique_colors = len(set(colors))
        if 2 <= unique_colors <= 3:
            color_score += 0.5
            color_count += 0.5
        elif unique_colors == 1:
            color_score += 0.3
            color_count += 0.5
        
        return color_score / max(color_count, 1)
    
    def _calculate_usage_score(self, items: List[ClothingItem]) -> float:
        usage_score = 0.0
        usage_count = 0
        
        for item in items:
            usage_count += 1
            if item.usage_count == 0:
                usage_score += 1.0
            elif item.usage_count <= 5:
                usage_score += 0.8
            elif item.usage_count <= 15:
                usage_score += 0.5
            else:
                usage_score += 0.2
        
        return usage_score / max(usage_count, 1)
    
    def _calculate_recency_score(self, items: List[ClothingItem]) -> float:
        recency_score = 0.0
        recency_count = 0
        
        for item in items:
            recency_count += 1
            if item.last_worn_date is None:
                recency_score += 1.0
            else:
                days_since = (datetime.now() - item.last_worn_date).days
                if days_since >= 14:
                    recency_score += 1.0
                elif days_since >= 7:
                    recency_score += 0.7
                elif days_since >= 3:
                    recency_score += 0.4
                else:
                    recency_score += 0.1
        
        return recency_score / max(recency_count, 1)
    
    def _get_ideal_thickness(self, temperature: float) -> int:
        if temperature >= 25:
            return 1
        elif temperature >= 18:
            return 2
        elif temperature >= 10:
            return 3
        elif temperature >= 0:
            return 4
        else:
            return 5
    
    def _check_season_match(self, season: str, temp_category: str) -> bool:
        if season == "四季":
            return True
        
        season_map = {
            "hot": ["夏季", "春秋"],
            "warm": ["春季", "秋季", "四季"],
            "cool": ["秋季", "冬季", "春秋"],
            "cold": ["冬季", "深秋", "深冬"]
        }
        
        return season in season_map.get(temp_category, ["四季"])
    
    def _check_color_match(self, color1: str, color2: str) -> bool:
        if color1 == color2:
            return True
        
        pairings = config.COLOR_PAIRINGS.get(color1, [])
        if color2 in pairings:
            return True
        
        pairings2 = config.COLOR_PAIRINGS.get(color2, [])
        if color1 in pairings2:
            return True
        
        return False
    
    def _find_matching_accessories(
        self,
        outfit: RecommendedOutfit,
        accessories: List[ClothingItem],
        scene_config: Dict
    ) -> List[ClothingItem]:
        colors = []
        
        if outfit.top:
            colors.append(outfit.top.color)
        if outfit.bottom:
            colors.append(outfit.bottom.color)
        if outfit.outerwear:
            colors.append(outfit.outerwear.color)
        if outfit.shoes:
            colors.append(outfit.shoes.color)
        
        scored_accessories = []
        
        for accessory in accessories:
            score = 0.0
            
            for color in colors:
                if self._check_color_match(accessory.color, color):
                    score += 1.0
            
            if accessory.usage_count == 0:
                score += 0.5
            
            if score > 0:
                scored_accessories.append((accessory, score))
        
        scored_accessories.sort(key=lambda x: x[1], reverse=True)
        return [item for item, score in scored_accessories]
    
    def _generate_reason(
        self,
        outfit: RecommendedOutfit,
        scores: OutfitScore,
        scene_config: Dict,
        is_raining: bool
    ) -> str:
        reasons = []
        
        if scores.scene_match >= 0.7:
            reasons.append(f"非常适合{scene_config['name']}场合")
        elif scores.scene_match >= 0.5:
            reasons.append(f"适合{scene_config['name']}场合")
        
        if scores.temperature_match >= 0.7:
            reasons.append("温度舒适度高")
        
        if scores.color_match >= 0.7:
            reasons.append("色彩搭配协调")
        elif scores.color_match >= 0.5:
            reasons.append("颜色搭配尚可")
        
        if scores.usage_frequency >= 0.7:
            reasons.append("建议多穿着，提高利用率")
        
        if scores.last_worn >= 0.7:
            reasons.append("较久未穿，可以轮换")
        
        if is_raining:
            reasons.append("建议携带雨具")
        
        if not reasons:
            reasons.append("基础搭配组合")
        
        return "，".join(reasons)
    
    def get_outfit_details(self, outfit: RecommendedOutfit) -> Dict[str, Any]:
        return {
            "top": {
                "id": outfit.top.id if outfit.top else None,
                "name": outfit.top.name if outfit.top else "无",
                "color": outfit.top.color if outfit.top else "",
                "sub_category": outfit.top.sub_category if outfit.top else ""
            },
            "bottom": {
                "id": outfit.bottom.id if outfit.bottom else None,
                "name": outfit.bottom.name if outfit.bottom else "无",
                "color": outfit.bottom.color if outfit.bottom else "",
                "sub_category": outfit.bottom.sub_category if outfit.bottom else ""
            },
            "outerwear": {
                "id": outfit.outerwear.id if outfit.outerwear else None,
                "name": outfit.outerwear.name if outfit.outerwear else "无",
                "color": outfit.outerwear.color if outfit.outerwear else "",
                "sub_category": outfit.outerwear.sub_category if outfit.outerwear else ""
            },
            "shoes": {
                "id": outfit.shoes.id if outfit.shoes else None,
                "name": outfit.shoes.name if outfit.shoes else "无",
                "color": outfit.shoes.color if outfit.shoes else "",
                "sub_category": outfit.shoes.sub_category if outfit.shoes else ""
            },
            "accessories": [
                {
                    "id": acc.id,
                    "name": acc.name,
                    "color": acc.color
                }
                for acc in outfit.accessories
            ],
            "score": round(outfit.scores.total_score, 3),
            "scores": {
                "scene_match": round(outfit.scores.scene_match, 3),
                "temperature_match": round(outfit.scores.temperature_match, 3),
                "color_match": round(outfit.scores.color_match, 3),
                "usage_frequency": round(outfit.scores.usage_frequency, 3),
                "last_worn": round(outfit.scores.last_worn, 3)
            },
            "reason": outfit.recommendation_reason,
            "scene": outfit.scene
        }
    
    def validate_outfit(self, outfit: RecommendedOutfit) -> Tuple[bool, List[str]]:
        issues = []
        
        items_count = sum(1 for item in [outfit.top, outfit.bottom, outfit.shoes] if item)
        if items_count == 0:
            issues.append("穿搭组合为空")
        
        if outfit.top and outfit.bottom:
            if not self._check_color_match(outfit.top.color, outfit.bottom.color):
                issues.append(f"上衣({outfit.top.color})与下装({outfit.bottom.color})颜色搭配可能不协调")
        
        return len(issues) == 0, issues
