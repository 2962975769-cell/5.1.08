import cv2
import numpy as np
from pathlib import Path
from typing import Tuple, Optional, Dict, Any
from PIL import Image
import io

from config import config

class ClothingProcessor:
    def __init__(self):
        self.resize_width = config.IMAGE_PROCESSING["resize_width"]
        self.resize_height = config.IMAGE_PROCESSING["resize_height"]
        self.bg_threshold = config.IMAGE_PROCESSING["bg_threshold"]
        self.margin = config.IMAGE_PROCESSING["margin"]
    
    def load_image(self, image_path: str) -> Optional[np.ndarray]:
        try:
            img = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
            if img is None:
                return None
            return img
        except Exception as e:
            print(f"Error loading image: {e}")
            return None
    
    def resize_image(self, img: np.ndarray, maintain_aspect: bool = True) -> np.ndarray:
        if maintain_aspect:
            h, w = img.shape[:2]
            target_ratio = self.resize_width / self.resize_height
            current_ratio = w / h
            
            if current_ratio > target_ratio:
                new_width = self.resize_width
                new_height = int(new_width / current_ratio)
            else:
                new_height = self.resize_height
                new_width = int(new_height * current_ratio)
            
            resized = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
            
            result = np.zeros((self.resize_height, self.resize_width, 3), dtype=np.uint8)
            if len(resized.shape) == 3 and resized.shape[2] == 4:
                result = np.zeros((self.resize_height, self.resize_width, 4), dtype=np.uint8)
            
            y_offset = (self.resize_height - new_height) // 2
            x_offset = (self.resize_width - new_width) // 2
            
            if len(resized.shape) == 3 and resized.shape[2] == 4:
                result[y_offset:y_offset+new_height, x_offset:x_offset+new_width] = resized
            else:
                if len(resized.shape) == 2:
                    resized = cv2.cvtColor(resized, cv2.COLOR_GRAY2BGR)
                result[y_offset:y_offset+new_height, x_offset:x_offset+new_width] = resized
            
            return result
        else:
            return cv2.resize(img, (self.resize_width, self.resize_height), interpolation=cv2.INTER_AREA)
    
    def remove_background(self, img: np.ndarray, method: str = "grabcut") -> np.ndarray:
        if len(img.shape) == 3 and img.shape[2] == 4:
            return img
        
        if method == "grabcut":
            return self._grabcut_segmentation(img)
        elif method == "threshold":
            return self._threshold_segmentation(img)
        elif method == "auto":
            result = self._auto_segmentation(img)
            if result is not None:
                return result
            return self._threshold_segmentation(img)
        else:
            return self._threshold_segmentation(img)
    
    def _threshold_segmentation(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        _, binary = cv2.threshold(
            gray, self.bg_threshold, 255, cv2.THRESH_BINARY_INV
        )
        
        kernel = np.ones((5, 5), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        
        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            mask = np.zeros_like(gray)
            cv2.drawContours(mask, [largest_contour], 0, 255, -1)
        else:
            mask = binary
        
        alpha = mask
        result = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
        result[:, :, 3] = alpha
        
        return result
    
    def _grabcut_segmentation(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        
        rect = (
            self.margin,
            self.margin,
            w - 2 * self.margin,
            h - 2 * self.margin
        )
        
        mask = np.zeros(img.shape[:2], np.uint8)
        bgdModel = np.zeros((1, 65), np.float64)
        fgdModel = np.zeros((1, 65), np.float64)
        
        try:
            cv2.grabCut(
                img, mask, rect, bgdModel, fgdModel, 5, cv2.GC_INIT_WITH_RECT
            )
            
            mask2 = np.where((mask == 2) | (mask == 0), 0, 1).astype('uint8')
            
            result = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
            result[:, :, 3] = mask2 * 255
            
            return result
        except Exception as e:
            print(f"GrabCut error: {e}")
            return self._threshold_segmentation(img)
    
    def _auto_segmentation(self, img: np.ndarray) -> Optional[np.ndarray]:
        h, w = img.shape[:2]
        
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        lower_white = np.array([0, 0, 200])
        upper_white = np.array([180, 30, 255])
        
        bg_mask = cv2.inRange(hsv, lower_white, upper_white)
        
        fg_mask = cv2.bitwise_not(bg_mask)
        
        kernel = np.ones((5, 5), np.uint8)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
        
        contours, _ = cv2.findContours(
            fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            contour_area = cv2.contourArea(largest_contour)
            total_area = h * w
            
            if contour_area > total_area * 0.1:
                mask = np.zeros_like(fg_mask)
                cv2.drawContours(mask, [largest_contour], 0, 255, -1)
                
                result = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
                result[:, :, 3] = mask
                
                return result
        
        return None
    
    def process_image(self, image_path: str, output_path: Optional[str] = None, 
                      remove_bg: bool = True) -> Tuple[bool, Dict[str, Any]]:
        img = self.load_image(image_path)
        if img is None:
            return False, {"error": "Failed to load image"}
        
        resized = self.resize_image(img)
        
        if remove_bg:
            processed = self.remove_background(resized, method="auto")
        else:
            if len(resized.shape) == 3 and resized.shape[2] == 4:
                processed = resized
            else:
                processed = cv2.cvtColor(resized, cv2.COLOR_BGR2BGRA)
        
        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            cv2.imwrite(str(output_path), processed)
        
        info = {
            "original_size": img.shape[:2],
            "processed_size": processed.shape[:2],
            "has_alpha": processed.shape[2] == 4 if len(processed.shape) > 2 else False,
            "image": processed
        }
        
        return True, info
    
    def pil_to_cv2(self, pil_image: Image.Image) -> np.ndarray:
        if pil_image.mode == 'RGBA':
            return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGBA2BGRA)
        elif pil_image.mode == 'RGB':
            return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        else:
            return cv2.cvtColor(np.array(pil_image), cv2.COLOR_GRAY2BGR)
    
    def cv2_to_pil(self, cv2_image: np.ndarray) -> Image.Image:
        if len(cv2_image.shape) == 3 and cv2_image.shape[2] == 4:
            return Image.fromarray(cv2.cvtColor(cv2_image, cv2.COLOR_BGRA2RGBA))
        elif len(cv2_image.shape) == 3:
            return Image.fromarray(cv2.cvtColor(cv2_image, cv2.COLOR_BGR2RGB))
        else:
            return Image.fromarray(cv2_image)
    
    def create_thumbnail(self, image_path: str, size: Tuple[int, int] = (100, 125)) -> Image.Image:
        img = self.load_image(image_path)
        if img is None:
            return Image.new('RGBA', size, (255, 255, 255, 0))
        
        resized = self.resize_image(img)
        if len(resized.shape) == 3 and resized.shape[2] == 4:
            thumbnail = cv2.resize(resized, size, interpolation=cv2.INTER_AREA)
            return Image.fromarray(cv2.cvtColor(thumbnail, cv2.COLOR_BGRA2RGBA))
        else:
            thumbnail = cv2.resize(resized, size, interpolation=cv2.INTER_AREA)
            return Image.fromarray(cv2.cvtColor(thumbnail, cv2.COLOR_BGR2RGB))
