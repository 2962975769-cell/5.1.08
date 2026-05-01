from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum

class ClothingCategory(Enum):
    TOP = "top"
    BOTTOM = "bottom"
    OUTERWEAR = "outerwear"
    SHOES = "shoes"
    ACCESSORIES = "accessories"

@dataclass
class ClothingItem:
    id: Optional[int] = None
    name: str = ""
    category: str = "top"
    sub_category: str = ""
    color: str = "黑色"
    brand: str = ""
    purchase_date: Optional[datetime] = None
    price: float = 0.0
    image_path: str = ""
    season: str = "四季"
    thickness: int = 3
    usage_count: int = 0
    last_worn_date: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    tags: List[str] = field(default_factory=list)
    notes: str = ""
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'sub_category': self.sub_category,
            'color': self.color,
            'brand': self.brand,
            'purchase_date': self.purchase_date.strftime('%Y-%m-%d') if self.purchase_date else None,
            'price': self.price,
            'image_path': self.image_path,
            'season': self.season,
            'thickness': self.thickness,
            'usage_count': self.usage_count,
            'last_worn_date': self.last_worn_date.strftime('%Y-%m-%d') if self.last_worn_date else None,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'tags': ','.join(self.tags) if self.tags else '',
            'notes': self.notes
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ClothingItem':
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            category=data.get('category', 'top'),
            sub_category=data.get('sub_category', ''),
            color=data.get('color', '黑色'),
            brand=data.get('brand', ''),
            purchase_date=datetime.strptime(data['purchase_date'], '%Y-%m-%d') if data.get('purchase_date') else None,
            price=data.get('price', 0.0),
            image_path=data.get('image_path', ''),
            season=data.get('season', '四季'),
            thickness=data.get('thickness', 3),
            usage_count=data.get('usage_count', 0),
            last_worn_date=datetime.strptime(data['last_worn_date'], '%Y-%m-%d') if data.get('last_worn_date') else None,
            created_at=datetime.strptime(data['created_at'], '%Y-%m-%d %H:%M:%S') if data.get('created_at') else datetime.now(),
            tags=data['tags'].split(',') if data.get('tags') else [],
            notes=data.get('notes', '')
        )

@dataclass
class Outfit:
    id: Optional[int] = None
    name: str = ""
    scene: str = "casual"
    top_item_id: Optional[int] = None
    bottom_item_id: Optional[int] = None
    outerwear_item_id: Optional[int] = None
    shoes_item_id: Optional[int] = None
    accessories_ids: List[int] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    worn_count: int = 0
    last_worn_date: Optional[datetime] = None
    rating: int = 0
    notes: str = ""
    
    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'scene': self.scene,
            'top_item_id': self.top_item_id,
            'bottom_item_id': self.bottom_item_id,
            'outerwear_item_id': self.outerwear_item_id,
            'shoes_item_id': self.shoes_item_id,
            'accessories_ids': ','.join(map(str, self.accessories_ids)) if self.accessories_ids else '',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'worn_count': self.worn_count,
            'last_worn_date': self.last_worn_date.strftime('%Y-%m-%d') if self.last_worn_date else None,
            'rating': self.rating,
            'notes': self.notes
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Outfit':
        accessories_str = data.get('accessories_ids', '')
        accessories_ids = list(map(int, accessories_str.split(','))) if accessories_str else []
        
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            scene=data.get('scene', 'casual'),
            top_item_id=data.get('top_item_id'),
            bottom_item_id=data.get('bottom_item_id'),
            outerwear_item_id=data.get('outerwear_item_id'),
            shoes_item_id=data.get('shoes_item_id'),
            accessories_ids=accessories_ids,
            created_at=datetime.strptime(data['created_at'], '%Y-%m-%d %H:%M:%S') if data.get('created_at') else datetime.now(),
            worn_count=data.get('worn_count', 0),
            last_worn_date=datetime.strptime(data['last_worn_date'], '%Y-%m-%d') if data.get('last_worn_date') else None,
            rating=data.get('rating', 0),
            notes=data.get('notes', '')
        )
