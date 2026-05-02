from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
import random

from config import config
from database.models import ClothingItem, Outfit
from database.db_manager import DatabaseManager

@dataclass
class OutfitCandidate:
    top: Optional[ClothingItem] = None
    bottom: Optional[ClothingItem] = None
    outerwear: Optional[ClothingItem] = None
    shoes: Optional[ClothingItem] = None
    accessories: List[ClothingItem] = field(default_factory=list)
    score: float = 0.0
    scores: Dict[str, float] = field(default_factory=dict)
    recommendation_reason: str = ""

class OutfitRecommender:
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db = db_manager or DatabaseManager()
        self.weights = config.RECOMMENDATION_WEIGHTS
    
    def recommend_outfits(
        self,
        scene: str,
        weather_data: Dict[str, Any],
        num_recommendations: int = 3
    ) -> List[OutfitCandidate]:
        temperature = weather_data.get("temperature", {}).get("current", 15)
        temp_category = weather_data.get("temperature", {}).get("category", "cool")
        is_raining = 200 <= weather_data.get("weather", {}).get("id", 800) < 600
        
        all_items = self.db.get_all_clothing_items()
        
        candidates = self._generate_outfit_candidates(
            all_items, scene, temperature, temp_category, is_raining
        )
        
        candidates.sort(key=lambda x: x.score, reverse=True)
        
        return candidates[:num_recommendations]
    
    def _generate_outfit_candidates(
        self,
        items: List[ClothingItem],
        scene: str,
        temperature: float,
        temp_category: str,
        is_raining: bool
    ) -> List[OutfitCandidate]:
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
                        candidate = OutfitCandidate(
                            top=top,
                            bottom=bottom,
                            outerwear=outerwear,
                            shoes=shoe,
                            accessories=[]
                        )
                        
                        scores = self._calculate_scores(
                            candidate, scene_config, temperature, temp_category, is_raining
                        )
                        
                        candidate.scores = scores
                        candidate.score = sum(
                            scores[factor] * self.weights[factor] 
                            for factor in self.weights
                        )
                        
                        candidate.recommendation_reason = self._generate_reason(
                            candidate, scores, scene_config, is_raining
                        )
                        
                        candidates.append(candidate)
        
        if accessories:
            for candidate in candidates:
                matching_accessories = self._find_matching_accessories(
                    candidate, accessories, scene_config
                )
                candidate.accessories = matching_accessories[:2]
        
        return candidates
    
    def _calculate_scores(
        self,
        candidate: OutfitCandidate,
        scene_config: Dict,
        temperature: float,
        temp_category: str,
        is_raining: bool
    ) -> Dict[str, float]:
        scores = {
            "scene_match": 0.0,
            "temperature_match": 0.0,
            "color_match": 0.0,
            "usage_frequency": 0.0,
            "last_worn": 0.0
        }
        
        items_to_score = []
        if candidate.top:
            items_to_score.append(candidate.top)
        if candidate.bottom:
            items_to_score.append(candidate.bottom)
        if candidate.outerwear:
            items_to_score.append(candidate.outerwear)
        if candidate.shoes:
            items_to_score.append(candidate.shoes)
        
        if not items_to_score:
            return scores
        
        scene_score = 0.0
        scene_count = 0
        
        preferred_tops = scene_config["weight"].get("top", [])
        preferred_bottoms = scene_config["weight"].get("bottom", [])
        preferred_shoes = scene_config["weight"].get("shoes", [])
        preferred_colors = scene_config["weight"].get("colors", [])
        
        if candidate.top:
            scene_count += 1
            if candidate.top.sub_category in preferred_tops:
                scene_score += 1.0
            elif preferred_tops:
                scene_score += 0.3
            else:
                scene_score += 0.5
            
            if candidate.top.color in preferred_colors:
                scene_score += 0.5
        
        if candidate.bottom:
            scene_count += 1
            if candidate.bottom.sub_category in preferred_bottoms:
                scene_score += 1.0
            elif preferred_bottoms:
                scene_score += 0.3
            else:
                scene_score += 0.5
            
            if candidate.bottom.color in preferred_colors:
                scene_score += 0.5
        
        if candidate.outerwear:
            scene_count += 1
            if candidate.outerwear.color in preferred_colors:
                scene_score += 0.5
            else:
                scene_score += 0.3
        
        if candidate.shoes:
            scene_count += 1
            if candidate.shoes.sub_category in preferred_shoes:
                scene_score += 1.0
            elif preferred_shoes:
                scene_score += 0.3
            else:
                scene_score += 0.5
            
            if candidate.shoes.color in preferred_colors:
                scene_score += 0.5
        
        max_possible = scene_count * 1.5 if preferred_colors else scene_count * 1.0
        scores["scene_match"] = scene_score / max(max_possible, 1)
        
        temp_score = 0.0
        temp_count = 0
        
        ideal_thickness = self._get_ideal_thickness(temperature)
        
        for item in items_to_score:
            temp_count += 1
            thickness_diff = abs(item.thickness - ideal_thickness)
            temp_score += max(0, 1.0 - thickness_diff * 0.25)
            
            if self._check_season_match(item.season, temp_category):
                temp_score += 0.3
        
        if is_raining:
            if candidate.shoes:
                if candidate.shoes.sub_category in ["靴子", "皮鞋"]:
                    temp_score += 0.5
                else:
                    temp_score -= 0.2
        
        scores["temperature_match"] = temp_score / max(temp_count * 1.3 + (0.5 if is_raining else 0), 1)
        
        color_score = 0.0
        color_count = 0
        
        colors = []
        if candidate.top:
            colors.append(candidate.top.color)
        if candidate.bottom:
            colors.append(candidate.bottom.color)
        if candidate.outerwear:
            colors.append(candidate.outerwear.color)
        if candidate.shoes:
            colors.append(candidate.shoes.color)
        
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
        
        scores["color_match"] = color_score / max(color_count, 1)
        
        usage_score = 0.0
        usage_count = 0
        
        for item in items_to_score:
            usage_count += 1
            if item.usage_count == 0:
                usage_score += 1.0
            elif item.usage_count <= 5:
                usage_score += 0.8
            elif item.usage_count <= 15:
                usage_score += 0.5
            else:
                usage_score += 0.2
        
        scores["usage_frequency"] = usage_score / max(usage_count, 1)
        
        recency_score = 0.0
        recency_count = 0
        
        for item in items_to_score:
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
        
        scores["last_worn"] = recency_score / max(recency_count, 1)
        
        return scores
    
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
        candidate: OutfitCandidate,
        accessories: List[ClothingItem],
        scene_config: Dict
    ) -> List[ClothingItem]:
        matching = []
        colors = []
        
        if candidate.top:
            colors.append(candidate.top.color)
        if candidate.bottom:
            colors.append(candidate.bottom.color)
        if candidate.outerwear:
            colors.append(candidate.outerwear.color)
        if candidate.shoes:
            colors.append(candidate.shoes.color)
        
        for accessory in accessories:
            score = 0.0
            
            for color in colors:
                if self._check_color_match(accessory.color, color):
                    score += 1.0
            
            if accessory.usage_count == 0:
                score += 0.5
            
            if score > 0:
                matching.append((accessory, score))
        
        matching.sort(key=lambda x: x[1], reverse=True)
        return [item for item, score in matching]
    
    def _generate_reason(
        self,
        candidate: OutfitCandidate,
        scores: Dict[str, float],
        scene_config: Dict,
        is_raining: bool
    ) -> str:
        reasons = []
        
        if scores["scene_match"] >= 0.7:
            reasons.append(f"非常适合{scene_config['name']}场合")
        elif scores["scene_match"] >= 0.5:
            reasons.append(f"适合{scene_config['name']}场合")
        
        if scores["temperature_match"] >= 0.7:
            reasons.append("温度舒适度高")
        
        if scores["color_match"] >= 0.7:
            reasons.append("色彩搭配协调")
        elif scores["color_match"] >= 0.5:
            reasons.append("颜色搭配尚可")
        
        if scores["usage_frequency"] >= 0.7:
            reasons.append("建议多穿着，提高利用率")
        
        if scores["last_worn"] >= 0.7:
            reasons.append("较久未穿，可以轮换")
        
        if is_raining:
            reasons.append("建议携带雨具")
        
        if not reasons:
            reasons.append("基础搭配组合")
        
        return "，".join(reasons)
    
    def get_outfit_details(self, candidate: OutfitCandidate) -> Dict[str, Any]:
        return {
            "top": {
                "id": candidate.top.id if candidate.top else None,
                "name": candidate.top.name if candidate.top else "无",
                "color": candidate.top.color if candidate.top else "",
                "sub_category": candidate.top.sub_category if candidate.top else ""
            },
            "bottom": {
                "id": candidate.bottom.id if candidate.bottom else None,
                "name": candidate.bottom.name if candidate.bottom else "无",
                "color": candidate.bottom.color if candidate.bottom else "",
                "sub_category": candidate.bottom.sub_category if candidate.bottom else ""
            },
            "outerwear": {
                "id": candidate.outerwear.id if candidate.outerwear else None,
                "name": candidate.outerwear.name if candidate.outerwear else "无",
                "color": candidate.outerwear.color if candidate.outerwear else "",
                "sub_category": candidate.outerwear.sub_category if candidate.outerwear else ""
            },
            "shoes": {
                "id": candidate.shoes.id if candidate.shoes else None,
                "name": candidate.shoes.name if candidate.shoes else "无",
                "color": candidate.shoes.color if candidate.shoes else "",
                "sub_category": candidate.shoes.sub_category if candidate.shoes else ""
            },
            "accessories": [
                {
                    "id": acc.id,
                    "name": acc.name,
                    "color": acc.color
                }
                for acc in candidate.accessories
            ],
            "score": round(candidate.score, 3),
            "scores": {k: round(v, 3) for k, v in candidate.scores.items()},
            "reason": candidate.recommendation_reason
        }
