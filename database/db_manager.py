import sqlite3
from typing import List, Optional, Dict, Any
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .models import ClothingItem, Outfit
from config import config

class DatabaseManager:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or config.db_path
        self._init_database()
    
    def _init_database(self):
        with self._get_connection() as conn:
            self._create_tables(conn)
    
    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _create_tables(self, conn: sqlite3.Connection):
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clothing_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                sub_category TEXT,
                color TEXT NOT NULL,
                brand TEXT,
                purchase_date DATE,
                price REAL DEFAULT 0.0,
                image_path TEXT,
                season TEXT DEFAULT '四季',
                thickness INTEGER DEFAULT 3,
                usage_count INTEGER DEFAULT 0,
                last_worn_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                tags TEXT,
                notes TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS outfits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                scene TEXT DEFAULT 'casual',
                top_item_id INTEGER,
                bottom_item_id INTEGER,
                outerwear_item_id INTEGER,
                shoes_item_id INTEGER,
                accessories_ids TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                worn_count INTEGER DEFAULT 0,
                last_worn_date DATE,
                rating INTEGER DEFAULT 0,
                notes TEXT,
                FOREIGN KEY (top_item_id) REFERENCES clothing_items (id),
                FOREIGN KEY (bottom_item_id) REFERENCES clothing_items (id),
                FOREIGN KEY (outerwear_item_id) REFERENCES clothing_items (id),
                FOREIGN KEY (shoes_item_id) REFERENCES clothing_items (id)
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_clothing_category 
            ON clothing_items (category)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_clothing_color 
            ON clothing_items (color)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_clothing_season 
            ON clothing_items (season)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_outfit_scene 
            ON outfits (scene)
        ''')
    
    def add_clothing_item(self, item: ClothingItem) -> int:
        item_dict = item.to_dict()
        item_dict.pop('id', None)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            columns = ', '.join(item_dict.keys())
            placeholders = ', '.join(['?' for _ in item_dict])
            values = list(item_dict.values())
            
            cursor.execute(
                f'INSERT INTO clothing_items ({columns}) VALUES ({placeholders})',
                values
            )
            return cursor.lastrowid
    
    def update_clothing_item(self, item: ClothingItem) -> bool:
        if not item.id:
            return False
        
        item_dict = item.to_dict()
        item_dict.pop('id', None)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            set_clause = ', '.join([f'{k} = ?' for k in item_dict.keys()])
            values = list(item_dict.values()) + [item.id]
            
            cursor.execute(
                f'UPDATE clothing_items SET {set_clause} WHERE id = ?',
                values
            )
            return cursor.rowcount > 0
    
    def delete_clothing_item(self, item_id: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM clothing_items WHERE id = ?', [item_id])
            return cursor.rowcount > 0
    
    def get_clothing_item(self, item_id: int) -> Optional[ClothingItem]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM clothing_items WHERE id = ?', [item_id])
            row = cursor.fetchone()
            if row:
                return ClothingItem.from_dict(dict(row))
            return None
    
    def get_all_clothing_items(self, category: Optional[str] = None) -> List[ClothingItem]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if category:
                cursor.execute(
                    'SELECT * FROM clothing_items WHERE category = ? ORDER BY created_at DESC',
                    [category]
                )
            else:
                cursor.execute('SELECT * FROM clothing_items ORDER BY created_at DESC')
            
            return [ClothingItem.from_dict(dict(row)) for row in cursor.fetchall()]
    
    def get_clothing_by_filters(self, filters: Dict[str, Any]) -> List[ClothingItem]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            conditions = []
            values = []
            
            for key, value in filters.items():
                if key == 'tags':
                    conditions.append('tags LIKE ?')
                    values.append(f'%{value}%')
                elif key == 'season':
                    conditions.append('(season = ? OR season = ?)')
                    values.extend([value, '四季'])
                elif isinstance(value, list):
                    placeholders = ', '.join(['?' for _ in value])
                    conditions.append(f'{key} IN ({placeholders})')
                    values.extend(value)
                else:
                    conditions.append(f'{key} = ?')
                    values.append(value)
            
            if conditions:
                where_clause = ' AND '.join(conditions)
                cursor.execute(
                    f'SELECT * FROM clothing_items WHERE {where_clause} ORDER BY created_at DESC',
                    values
                )
            else:
                cursor.execute('SELECT * FROM clothing_items ORDER BY created_at DESC')
            
            return [ClothingItem.from_dict(dict(row)) for row in cursor.fetchall()]
    
    def add_outfit(self, outfit: Outfit) -> int:
        outfit_dict = outfit.to_dict()
        outfit_dict.pop('id', None)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            columns = ', '.join(outfit_dict.keys())
            placeholders = ', '.join(['?' for _ in outfit_dict])
            values = list(outfit_dict.values())
            
            cursor.execute(
                f'INSERT INTO outfits ({columns}) VALUES ({placeholders})',
                values
            )
            return cursor.lastrowid
    
    def update_outfit(self, outfit: Outfit) -> bool:
        if not outfit.id:
            return False
        
        outfit_dict = outfit.to_dict()
        outfit_dict.pop('id', None)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            set_clause = ', '.join([f'{k} = ?' for k in outfit_dict.keys()])
            values = list(outfit_dict.values()) + [outfit.id]
            
            cursor.execute(
                f'UPDATE outfits SET {set_clause} WHERE id = ?',
                values
            )
            return cursor.rowcount > 0
    
    def delete_outfit(self, outfit_id: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM outfits WHERE id = ?', [outfit_id])
            return cursor.rowcount > 0
    
    def get_outfit(self, outfit_id: int) -> Optional[Outfit]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM outfits WHERE id = ?', [outfit_id])
            row = cursor.fetchone()
            if row:
                return Outfit.from_dict(dict(row))
            return None
    
    def get_all_outfits(self, scene: Optional[str] = None) -> List[Outfit]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if scene:
                cursor.execute(
                    'SELECT * FROM outfits WHERE scene = ? ORDER BY created_at DESC',
                    [scene]
                )
            else:
                cursor.execute('SELECT * FROM outfits ORDER BY created_at DESC')
            
            return [Outfit.from_dict(dict(row)) for row in cursor.fetchall()]
    
    def increment_usage(self, item_id: int, date: Optional[datetime] = None) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            date_str = date.strftime('%Y-%m-%d') if date else datetime.now().strftime('%Y-%m-%d')
            
            cursor.execute('''
                UPDATE clothing_items 
                SET usage_count = usage_count + 1, last_worn_date = ? 
                WHERE id = ?
            ''', [date_str, item_id])
            
            return cursor.rowcount > 0
    
    def get_statistics(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) as count FROM clothing_items')
            total_items = cursor.fetchone()['count']
            
            cursor.execute('''
                SELECT category, COUNT(*) as count 
                FROM clothing_items 
                GROUP BY category
            ''')
            category_counts = {row['category']: row['count'] for row in cursor.fetchall()}
            
            cursor.execute('''
                SELECT color, COUNT(*) as count 
                FROM clothing_items 
                GROUP BY color
            ''')
            color_counts = {row['color']: row['count'] for row in cursor.fetchall()}
            
            cursor.execute('''
                SELECT AVG(usage_count) as avg_usage 
                FROM clothing_items
            ''')
            avg_usage = cursor.fetchone()['avg_usage'] or 0
            
            cursor.execute('''
                SELECT * FROM clothing_items 
                WHERE usage_count = 0
            ''')
            unused_items = [ClothingItem.from_dict(dict(row)) for row in cursor.fetchall()]
            
            return {
                'total_items': total_items,
                'category_counts': category_counts,
                'color_counts': color_counts,
                'average_usage': round(avg_usage, 2),
                'unused_items_count': len(unused_items),
                'unused_items': unused_items
            }
    
    def close(self):
        pass
