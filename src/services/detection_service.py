"""
Face detection service.
"""
import logging
import numpy as np
from typing import Optional, List, Dict

from src.config import settings
from src.face_model.insightface_loader import InsightFaceLoader
from src.utils.image_utils import calculate_face_area, extract_face_crop

logger = logging.getLogger(__name__)


class DetectionService:
    """Service for face detection."""
    
    def __init__(self, model_loader: InsightFaceLoader):
        """
        Initialize detection service.
        
        Args:
            model_loader: Initialized InsightFaceLoader instance
        """
        self.model_loader = model_loader
        if not model_loader.is_initialized():
            raise RuntimeError("Model loader must be initialized before creating DetectionService")
    
    def detect_faces(self, image: np.ndarray) -> List[Dict]:
        """
        Detect all faces in an image.
        
        Args:
            image: Input image (BGR format)
            
        Returns:
            List of detected faces with bbox, landmarks, and detection score
        """
        try:
            faces = self.model_loader.detect_faces(image)
            
            results = []
            for face in faces:
                # Filter by confidence threshold
                if face.det_score < settings.DETECTION_CONFIDENCE_THRESHOLD:
                    continue
                
                # Filter by minimum face size
                bbox = face.bbox
                face_area = calculate_face_area(bbox)
                min_area = settings.MIN_FACE_SIZE ** 2
                
                if face_area < min_area:
                    continue
                
                results.append({
                    'bbox': bbox,
                    'landmark': face.landmark_2d_106 if hasattr(face, 'landmark_2d_106') else None,
                    'det_score': face.det_score,
                    'face_object': face
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return []
    
    def detect_largest_face(self, image: np.ndarray) -> Optional[Dict]:
        """
        Detect and return the largest face in the image.
        Used in Phase 1 for optimization.
        
        Args:
            image: Input image (BGR format)
            
        Returns:
            Largest face with bbox, landmarks, and detection score, or None
        """
        try:
            face_data = self.model_loader.get_largest_face(image)
            
            if face_data is None:
                return None
            
            # Filter by confidence threshold
            if face_data['det_score'] < settings.DETECTION_CONFIDENCE_THRESHOLD:
                return None
            
            # Filter by minimum face size
            bbox = face_data['bbox']
            face_area = calculate_face_area(bbox)
            min_area = settings.MIN_FACE_SIZE ** 2
            
            if face_area < min_area:
                return None
            
            return face_data
            
        except Exception as e:
            logger.error(f"Largest face detection failed: {e}")
            return None
    
    def extract_face_crop(self, image: np.ndarray, bbox: np.ndarray) -> Optional[np.ndarray]:
        """
        Extract face crop from image.
        
        Args:
            image: Input image
            bbox: Bounding box [x1, y1, x2, y2]
            
        Returns:
            Cropped face image or None
        """
        return extract_face_crop(image, bbox)
