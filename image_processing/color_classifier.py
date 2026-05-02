import cv2
import numpy as np
from typing import Tuple, Dict, List, Optional
from collections import Counter

from config import config

class ColorClassifier:
    def __init__(self):
        self.color_ranges = self._init_color_ranges()
        self.color_names = config.CLOTHING_COLORS
    
    def _init_color_ranges(self) -> Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int]]]:
        return {
            "黑色": [(0, 0, 0), (180, 255, 40)],
            "白色": [(0, 0, 200), (180, 30, 255)],
            "灰色": [(0, 0, 40), (180, 30, 200)],
            "红色": [
                [(0, 50, 50), (10, 255, 255)],
                [(170, 50, 50), (180, 255, 255)]
            ],
            "蓝色": [(100, 50, 50), (130, 255, 255)],
            "绿色": [(35, 50, 50), (85, 255, 255)],
            "黄色": [(20, 50, 50), (35, 255, 255)],
            "橙色": [(10, 50, 50), (20, 255, 255)],
            "紫色": [(130, 50, 50), (170, 255, 255)],
            "粉色": [(150, 30, 200), (180, 255, 255)],
            "棕色": [(10, 50, 50), (25, 255, 150)],
            "米色": [(0, 20, 180), (30, 80, 255)]
        }
    
    def extract_foreground(self, img: np.ndarray) -> np.ndarray:
        if len(img.shape) == 3 and img.shape[2] == 4:
            alpha = img[:, :, 3]
            mask = alpha > 0
            return mask
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, 240, 255, cv2.THRESH_BINARY_INV)
        return binary > 0
    
    def get_dominant_color_kmeans(self, img: np.ndarray, k: int = 3) -> str:
        mask = self.extract_foreground(img)
        
        if len(img.shape) == 3 and img.shape[2] == 4:
            img_bgr = img[:, :, :3]
        else:
            img_bgr = img
        
        pixels = img_bgr[mask]
        
        if len(pixels) == 0:
            return "白色"
        
        pixels = pixels.reshape(-1, 3).astype(np.float32)
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(
            pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
        )
        
        label_counts = Counter(labels.flatten())
        
        dominant_label = max(label_counts, key=label_counts.get)
        dominant_color = centers[dominant_label].astype(np.uint8)
        
        return self._classify_color(dominant_color)
    
    def get_dominant_color_histogram(self, img: np.ndarray) -> str:
        mask = self.extract_foreground(img)
        
        if len(img.shape) == 3 and img.shape[2] == 4:
            img_bgr = img[:, :, :3]
        else:
            img_bgr = img
        
        hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
        
        color_scores = {}
        
        for color_name in self.color_names:
            if color_name == "红色":
                ranges = [
                    (self.color_ranges[color_name][0][0], self.color_ranges[color_name][0][1]),
                    (self.color_ranges[color_name][1][0], self.color_ranges[color_name][1][1])
                ]
                total_count = 0
                for lower, upper in ranges:
                    mask_color = cv2.inRange(hsv, np.array(lower), np.array(upper))
                    masked = cv2.bitwise_and(mask_color.astype(np.uint8), 
                                             mask_color.astype(np.uint8), 
                                             mask=mask.astype(np.uint8))
                    total_count += cv2.countNonZero(masked)
                color_scores[color_name] = total_count
            else:
                if color_name in self.color_ranges:
                    lower, upper = self.color_ranges[color_name]
                    mask_color = cv2.inRange(hsv, np.array(lower), np.array(upper))
                    masked = cv2.bitwise_and(mask_color.astype(np.uint8), 
                                             mask_color.astype(np.uint8), 
                                             mask=mask.astype(np.uint8))
                    color_scores[color_name] = cv2.countNonZero(masked)
                else:
                    color_scores[color_name] = 0
        
        if sum(color_scores.values()) == 0:
            return "白色"
        
        return max(color_scores, key=color_scores.get)
    
    def _classify_color(self, bgr: np.ndarray) -> str:
        hsv = cv2.cvtColor(np.array([[bgr]], dtype=np.uint8), cv2.COLOR_BGR2HSV)[0][0]
        
        h, s, v = hsv
        
        if v < 40:
            return "黑色"
        
        if s < 30 and v > 200:
            return "白色"
        
        if s < 30:
            return "灰色"
        
        if (0 <= h <= 10) or (170 <= h <= 180):
            if s < 150 and v > 200:
                return "粉色"
            return "红色"
        
        if 100 <= h <= 130:
            return "蓝色"
        
        if 35 <= h <= 85:
            return "绿色"
        
        if 20 <= h <= 35:
            if v < 150:
                return "棕色"
            return "黄色"
        
        if 10 <= h <= 20:
            return "橙色"
        
        if 130 <= h <= 170:
            return "紫色"
        
        if 150 <= h <= 180 and s < 100:
            return "粉色"
        
        if 0 <= h <= 30 and s < 80 and v > 180:
            return "米色"
        
        if 10 <= h <= 25 and v < 150:
            return "棕色"
        
        return "灰色"
    
    def get_dominant_color(self, img: np.ndarray, method: str = "combined") -> str:
        if method == "kmeans":
            return self.get_dominant_color_kmeans(img)
        elif method == "histogram":
            return self.get_dominant_color_histogram(img)
        else:
            color1 = self.get_dominant_color_kmeans(img, k=3)
            color2 = self.get_dominant_color_histogram(img)
            
            if color1 == color2:
                return color1
            
            color1_k5 = self.get_dominant_color_kmeans(img, k=5)
            if color1_k5 == color1 or color1_k5 == color2:
                return color1_k5
            
            return color1
    
    def get_color_palette(self, img: np.ndarray, num_colors: int = 5) -> List[Tuple[str, float]]:
        mask = self.extract_foreground(img)
        
        if len(img.shape) == 3 and img.shape[2] == 4:
            img_bgr = img[:, :, :3]
        else:
            img_bgr = img
        
        pixels = img_bgr[mask]
        
        if len(pixels) == 0:
            return [("白色", 1.0)]
        
        pixels = pixels.reshape(-1, 3).astype(np.float32)
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(
            pixels, min(num_colors, len(np.unique(pixels, axis=0))), 
            None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
        )
        
        label_counts = Counter(labels.flatten())
        total_pixels = sum(label_counts.values())
        
        palette = []
        for label, count in label_counts.most_common(num_colors):
            color_bgr = centers[label].astype(np.uint8)
            color_name = self._classify_color(color_bgr)
            percentage = count / total_pixels
            palette.append((color_name, percentage))
        
        return palette
    
    def classify_image_file(self, image_path: str) -> Tuple[str, List[Tuple[str, float]]]:
        from .clothing_processor import ClothingProcessor
        
        processor = ClothingProcessor()
        img = processor.load_image(image_path)
        
        if img is None:
            return "白色", [("白色", 1.0)]
        
        processed = processor.remove_background(img, method="auto")
        dominant_color = self.get_dominant_color(processed)
        palette = self.get_color_palette(processed)
        
        return dominant_color, palette
