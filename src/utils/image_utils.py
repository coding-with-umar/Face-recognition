"""
Image utility functions for face recognition system.
"""
import cv2
import numpy as np
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


def resize_image(image: np.ndarray, max_size: Tuple[int, int] = None, 
                 target_size: Tuple[int, int] = None) -> np.ndarray:
    """
    Resize image while maintaining aspect ratio.
    
    Args:
        image: Input image
        max_size: Maximum (width, height) - maintains aspect ratio
        target_size: Target (width, height) - may crop
        
    Returns:
        Resized image
    """
    if max_size:
        h, w = image.shape[:2]
        max_w, max_h = max_size
        
        # Calculate scaling factor
        scale = min(max_w / w, max_h / h)
        
        if scale < 1.0:
            new_w = int(w * scale)
            new_h = int(h * scale)
            return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    if target_size:
        return cv2.resize(image, target_size, interpolation=cv2.INTER_AREA)
    
    return image


def extract_face_crop(image: np.ndarray, bbox: np.ndarray, 
                     padding: float = 0.2) -> Optional[np.ndarray]:
    """
    Extract face crop from image using bounding box.
    
    Args:
        image: Input image (BGR format)
        bbox: Bounding box [x1, y1, x2, y2]
        padding: Padding factor (0.2 = 20% padding)
        
    Returns:
        Cropped face image or None if invalid
    """
    try:
        h, w = image.shape[:2]
        x1, y1, x2, y2 = bbox.astype(int)
        
        # Add padding
        width = x2 - x1
        height = y2 - y1
        pad_w = int(width * padding)
        pad_h = int(height * padding)
        
        x1 = max(0, x1 - pad_w)
        y1 = max(0, y1 - pad_h)
        x2 = min(w, x2 + pad_w)
        y2 = min(h, y2 + pad_h)
        
        # Extract crop
        face_crop = image[y1:y2, x1:x2]
        
        if face_crop.size == 0:
            logger.warning("Empty face crop extracted")
            return None
        
        return face_crop
        
    except Exception as e:
        logger.error(f"Failed to extract face crop: {e}")
        return None


def preprocess_face_image(face_image: np.ndarray, 
                         target_size: Tuple[int, int] = (112, 112)) -> Optional[np.ndarray]:
    """
    Preprocess face image for embedding generation.
    
    Args:
        face_image: Face crop image
        target_size: Target size (width, height)
        
    Returns:
        Preprocessed image or None if failed
    """
    if face_image is None or face_image.size == 0:
        return None
    
    try:
        # Resize to target size
        processed = cv2.resize(face_image, target_size, interpolation=cv2.INTER_AREA)
        return processed
    except Exception as e:
        logger.error(f"Failed to preprocess face image: {e}")
        return None


def draw_face_bbox(image: np.ndarray, bbox: np.ndarray, 
                   label: str = "", color: Tuple[int, int, int] = (0, 255, 0)) -> np.ndarray:
    """
    Draw face bounding box on image.
    
    Args:
        image: Input image
        bbox: Bounding box [x1, y1, x2, y2]
        label: Optional label text
        color: BGR color tuple
        
    Returns:
        Image with drawn bounding box
    """
    x1, y1, x2, y2 = bbox.astype(int)
    
    # Draw rectangle
    cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
    
    # Draw label if provided
    if label:
        label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        label_y = max(y1 - 10, label_size[1])
        cv2.rectangle(image, (x1, label_y - label_size[1] - 5), 
                     (x1 + label_size[0], label_y + 5), color, -1)
        cv2.putText(image, label, (x1, label_y), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    return image


def calculate_face_area(bbox: np.ndarray) -> float:
    """
    Calculate face area from bounding box.
    
    Args:
        bbox: Bounding box [x1, y1, x2, y2]
        
    Returns:
        Face area in pixels
    """
    x1, y1, x2, y2 = bbox
    return (x2 - x1) * (y2 - y1)
