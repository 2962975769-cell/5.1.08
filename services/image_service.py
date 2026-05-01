from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any, NamedTuple
from dataclasses import dataclass
from enum import Enum
import numpy as np

from .base_service import BaseService, ServiceResult
from config import config
from core import (
    get_logger,
    ImageProcessingError,
    ImageLoadError,
    ImageSegmentationError,
    ColorClassificationError,
    ValidationError,
    validate_file_exists,
    validate_not_none,
    log_exception
)

try:
    import cv2
    HAS_OPENCV = True
except ImportError:
    HAS_OPENCV = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class SegmentationMethod(Enum):
    GRABCUT = "grabcut"
    THRESHOLD = "threshold"
    AUTO = "auto"


@dataclass
class ColorResult:
    dominant_color: str
    color_palette: List[Tuple[str, float]]
    color_confidence: float


@dataclass
class ImageProcessingResult:
    original_path: str
    processed_path: Optional[str]
    original_size: Tuple[int, int]
    processed_size: Tuple[int, int]
    has_alpha_channel: bool
    color_info: Optional[ColorResult]
    image_array: Optional[np.ndarray]


class ImageService(BaseService):
    def __init__(self):
        super().__init__("ImageService")
        self._resize_width = config.IMAGE_PROCESSING["resize_width"]
        self._resize_height = config.IMAGE_PROCESSING["resize_height"]
        self._bg_threshold = config.IMAGE_PROCESSING["bg_threshold"]
        self._margin = config.IMAGE_PROCESSING["margin"]
        self._color_ranges = self._init_color_ranges()
    
    def _do_initialize(self) -> ServiceResult[bool]:
        if not HAS_OPENCV:
            self._logger.warning("OpenCV not available. Some image processing will be limited.")
        if not HAS_PIL:
            self._logger.warning("PIL not available. Image format conversion will be limited.")
        
        return ServiceResult.ok(True)
    
    def _do_shutdown(self) -> ServiceResult[bool]:
        return ServiceResult.ok(True)
    
    def _init_color_ranges(self) -> Dict[str, Any]:
        return {
            "黑色": [(0, 0, 0, 180, 255, 40)],
            "白色": [(0, 0, 200, 180, 30, 255)],
            "灰色": [(0, 0, 40, 180, 30, 200)],
            "红色": [
                (0, 50, 50, 10, 255, 255),
                (170, 50, 50, 180, 255, 255)
            ],
            "蓝色": [(100, 50, 50, 130, 255, 255)],
            "绿色": [(35, 50, 50, 85, 255, 255)],
            "黄色": [(20, 50, 50, 35, 255, 255)],
            "橙色": [(10, 50, 50, 20, 255, 255)],
            "紫色": [(130, 50, 50, 170, 255, 255)],
            "粉色": [(150, 30, 200, 180, 255, 255)],
            "棕色": [(10, 50, 50, 25, 255, 150)],
            "米色": [(0, 20, 180, 30, 80, 255)]
        }
    
    def load_image(self, image_path: str) -> ServiceResult[np.ndarray]:
        self._check_initialized()
        
        try:
            validate_file_exists(image_path, "图像文件")
            
            if not HAS_OPENCV:
                raise ImageProcessingError(
                    message="OpenCV未安装，无法加载图像",
                    detail={"required": "opencv-python"}
                )
            
            img = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
            if img is None:
                raise ImageLoadError(
                    message=f"无法加载图像: {image_path}",
                    detail={"path": image_path}
                )
            
            self._logger.debug(f"Successfully loaded image: {image_path}, shape: {img.shape}")
            return ServiceResult.ok(img)
            
        except ValidationError:
            raise
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def resize_image(
        self,
        img: np.ndarray,
        target_width: Optional[int] = None,
        target_height: Optional[int] = None,
        maintain_aspect: bool = True
    ) -> ServiceResult[np.ndarray]:
        self._check_initialized()
        
        try:
            validate_not_none(img, "图像数据")
            
            width = target_width or self._resize_width
            height = target_height or self._resize_height
            
            if not maintain_aspect:
                resized = cv2.resize(img, (width, height), interpolation=cv2.INTER_AREA)
                return ServiceResult.ok(resized)
            
            h, w = img.shape[:2]
            target_ratio = width / height
            current_ratio = w / h
            
            if current_ratio > target_ratio:
                new_width = width
                new_height = int(new_width / current_ratio)
            else:
                new_height = height
                new_width = int(new_height * current_ratio)
            
            resized = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_AREA)
            
            result = self._pad_to_target_size(resized, width, height)
            
            self._logger.debug(f"Resized image from {img.shape[:2]} to {result.shape[:2]}")
            return ServiceResult.ok(result)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def _pad_to_target_size(
        self,
        img: np.ndarray,
        target_width: int,
        target_height: int
    ) -> np.ndarray:
        h, w = img.shape[:2]
        
        channels = 4 if (len(img.shape) == 3 and img.shape[2] == 4) else 3
        
        result = np.zeros((target_height, target_width, channels), dtype=np.uint8)
        
        if channels == 4:
            result[:, :, 3] = 0
        
        y_offset = (target_height - h) // 2
        x_offset = (target_width - w) // 2
        
        if channels == 4:
            result[y_offset:y_offset+h, x_offset:x_offset+w] = img
        else:
            if len(img.shape) == 2:
                img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            result[y_offset:y_offset+h, x_offset:x_offset+w] = img
        
        return result
    
    def remove_background(
        self,
        img: np.ndarray,
        method: SegmentationMethod = SegmentationMethod.AUTO
    ) -> ServiceResult[np.ndarray]:
        self._check_initialized()
        
        try:
            validate_not_none(img, "图像数据")
            
            if len(img.shape) == 3 and img.shape[2] == 4:
                self._logger.debug("Image already has alpha channel")
                return ServiceResult.ok(img)
            
            if method == SegmentationMethod.GRABCUT:
                result = self._segment_grabcut(img)
            elif method == SegmentationMethod.THRESHOLD:
                result = self._segment_threshold(img)
            else:
                result = self._segment_auto(img)
            
            self._logger.debug(f"Background removed using {method.value}")
            return ServiceResult.ok(result)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def _segment_threshold(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        _, binary = cv2.threshold(
            gray, self._bg_threshold, 255, cv2.THRESH_BINARY_INV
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
        
        result = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
        result[:, :, 3] = mask
        
        return result
    
    def _segment_grabcut(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        
        rect = (
            self._margin,
            self._margin,
            w - 2 * self._margin,
            h - 2 * self._margin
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
            self._logger.warning(f"GrabCut failed: {e}, falling back to threshold")
            return self._segment_threshold(img)
    
    def _segment_auto(self, img: np.ndarray) -> np.ndarray:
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
            total_area = img.shape[0] * img.shape[1]
            
            if contour_area > total_area * 0.1:
                mask = np.zeros_like(fg_mask)
                cv2.drawContours(mask, [largest_contour], 0, 255, -1)
                
                result = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
                result[:, :, 3] = mask
                
                return result
        
        return self._segment_threshold(img)
    
    def classify_color(self, img: np.ndarray) -> ServiceResult[ColorResult]:
        self._check_initialized()
        
        try:
            validate_not_none(img, "图像数据")
            
            mask = self._extract_foreground_mask(img)
            
            if len(img.shape) == 3 and img.shape[2] == 4:
                img_bgr = img[:, :, :3]
            else:
                img_bgr = img
            
            pixels = img_bgr[mask]
            
            if len(pixels) == 0:
                self._logger.warning("No foreground pixels found, defaulting to white")
                return ServiceResult.ok(
                    ColorResult(
                        dominant_color="白色",
                        color_palette=[("白色", 1.0)],
                        color_confidence=0.5
                    )
                )
            
            dominant_kmeans = self._classify_by_kmeans(pixels, k=3)
            dominant_hist = self._classify_by_histogram(img_bgr, mask)
            
            if dominant_kmeans == dominant_hist:
                dominant = dominant_kmeans
                confidence = 0.9
            else:
                dominant_k5 = self._classify_by_kmeans(pixels, k=5)
                if dominant_k5 == dominant_kmeans or dominant_k5 == dominant_hist:
                    dominant = dominant_k5
                    confidence = 0.7
                else:
                    dominant = dominant_kmeans
                    confidence = 0.5
            
            palette = self._extract_color_palette(pixels, num_colors=5)
            
            result = ColorResult(
                dominant_color=dominant,
                color_palette=palette,
                color_confidence=confidence
            )
            
            self._logger.debug(f"Color classified: {dominant}, confidence: {confidence}")
            return ServiceResult.ok(result)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
    
    def _extract_foreground_mask(self, img: np.ndarray) -> np.ndarray:
        if len(img.shape) == 3 and img.shape[2] == 4:
            alpha = img[:, :, 3]
            return alpha > 0
        
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, binary = cv2.threshold(gray, self._bg_threshold, 255, cv2.THRESH_BINARY_INV)
        return binary > 0
    
    def _classify_by_kmeans(self, pixels: np.ndarray, k: int = 3) -> str:
        pixels_float = pixels.reshape(-1, 3).astype(np.float32)
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(
            pixels_float, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
        )
        
        from collections import Counter
        label_counts = Counter(labels.flatten())
        dominant_label = max(label_counts, key=label_counts.get)
        dominant_color = centers[dominant_label].astype(np.uint8)
        
        return self._hsv_classify(dominant_color)
    
    def _classify_by_histogram(self, img: np.ndarray, mask: np.ndarray) -> str:
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        color_scores = {}
        
        for color_name in config.CLOTHING_COLORS:
            if color_name == "红色":
                ranges = [
                    (np.array([0, 50, 50]), np.array([10, 255, 255])),
                    (np.array([170, 50, 50]), np.array([180, 255, 255]))
                ]
                total_count = 0
                for lower, upper in ranges:
                    mask_color = cv2.inRange(hsv, lower, upper)
                    masked = cv2.bitwise_and(
                        mask_color.astype(np.uint8),
                        mask_color.astype(np.uint8),
                        mask=mask.astype(np.uint8)
                    )
                    total_count += cv2.countNonZero(masked)
                color_scores[color_name] = total_count
            else:
                ranges = self._color_ranges.get(color_name)
                if ranges:
                    if isinstance(ranges[0], tuple):
                        lower = np.array(ranges[0][:3])
                        upper = np.array(ranges[0][3:])
                    else:
                        lower = np.array(ranges[:3])
                        upper = np.array(ranges[3:])
                    
                    mask_color = cv2.inRange(hsv, lower, upper)
                    masked = cv2.bitwise_and(
                        mask_color.astype(np.uint8),
                        mask_color.astype(np.uint8),
                        mask=mask.astype(np.uint8)
                    )
                    color_scores[color_name] = cv2.countNonZero(masked)
                else:
                    color_scores[color_name] = 0
        
        if sum(color_scores.values()) == 0:
            return "白色"
        
        return max(color_scores, key=color_scores.get)
    
    def _hsv_classify(self, bgr: np.ndarray) -> str:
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
        
        return "灰色"
    
    def _extract_color_palette(self, pixels: np.ndarray, num_colors: int = 5) -> List[Tuple[str, float]]:
        from collections import Counter
        
        pixels_float = pixels.reshape(-1, 3).astype(np.float32)
        
        unique_pixels = np.unique(pixels_float, axis=0)
        actual_k = min(num_colors, len(unique_pixels))
        actual_k = max(actual_k, 1)
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
        _, labels, centers = cv2.kmeans(
            pixels_float, actual_k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS
        )
        
        label_counts = Counter(labels.flatten())
        total_pixels = sum(label_counts.values())
        
        palette = []
        for label, count in label_counts.most_common(num_colors):
            color_bgr = centers[label].astype(np.uint8)
            color_name = self._hsv_classify(color_bgr)
            percentage = count / total_pixels
            palette.append((color_name, percentage))
        
        return palette
    
    def process_image_file(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        remove_background: bool = True,
        classify_color: bool = True,
        resize: bool = True
    ) -> ServiceResult[ImageProcessingResult]:
        self._check_initialized()
        
        try:
            load_result = self.load_image(input_path)
            if not load_result.success:
                return ServiceResult.fail(
                    error_message=load_result.error_message,
                    error_code=load_result.error_code,
                    detail=load_result.detail
                )
            
            img = load_result.data
            original_size = img.shape[:2]
            
            if resize:
                resize_result = self.resize_image(img)
                if not resize_result.success:
                    return ServiceResult.from_exception(Exception(resize_result.error_message))
                img = resize_result.data
            
            color_info = None
            if classify_color:
                color_result = self.classify_color(img)
                if color_result.success:
                    color_info = color_result.data
            
            if remove_background:
                seg_result = self.remove_background(img, SegmentationMethod.AUTO)
                if not seg_result.success:
                    self._logger.warning(f"Background removal failed: {seg_result.error_message}")
                else:
                    img = seg_result.data
            
            has_alpha = len(img.shape) == 3 and img.shape[2] == 4
            processed_size = img.shape[:2]
            
            final_output_path = None
            if output_path:
                output_path_obj = Path(output_path)
                output_path_obj.parent.mkdir(parents=True, exist_ok=True)
                
                cv2.imwrite(str(output_path_obj), img)
                final_output_path = str(output_path_obj)
                self._logger.info(f"Processed image saved to: {final_output_path}")
            
            result = ImageProcessingResult(
                original_path=input_path,
                processed_path=final_output_path,
                original_size=original_size,
                processed_size=processed_size,
                has_alpha_channel=has_alpha,
                color_info=color_info,
                image_array=img
            )
            
            return ServiceResult.ok(result)
            
        except Exception as e:
            log_exception(e)
            return ServiceResult.from_exception(e)
