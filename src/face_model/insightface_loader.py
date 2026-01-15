"""
InsightFace model loader for face detection and embedding generation.
"""
import logging
from pathlib import Path
from typing import Optional, Tuple
import numpy as np

try:
    from insightface.app import FaceAnalysis
    INSIGHTFACE_AVAILABLE = True
except ImportError:
    INSIGHTFACE_AVAILABLE = False
    logging.warning("InsightFace not available. Please install: pip install insightface")

from src.config import settings

logger = logging.getLogger(__name__)


class InsightFaceLoader:
    """Loader for InsightFace ArcFace model."""
    
    def __init__(self, model_name: str = None, root: str = None):
        """
        Initialize InsightFace model loader.
        
        Args:
            model_name: Model name (default: buffalo_l)
            root: Root directory for models (default: from settings)
        """
        if not INSIGHTFACE_AVAILABLE:
            raise ImportError(
                "InsightFace is not installed. "
                "Please install it: pip install insightface"
            )
        
        self.model_name = model_name or settings.INSIGHTFACE_MODEL_NAME
        self.root = root or str(settings.MODEL_DIR.parent)
        self.app: Optional[FaceAnalysis] = None
        self._initialized = False
        
    def initialize(self, ctx_id: int = 0, det_size: Tuple[int, int] = None) -> bool:
        """
        Initialize the InsightFace model.
        
        Args:
            ctx_id: Context ID for GPU (-1 for CPU, 0+ for GPU)
            det_size: Detection input size (width, height)
            
        Returns:
            True if initialization successful, False otherwise
        """
        if self._initialized:
            logger.warning("Model already initialized")
            return True
            
        try:
            logger.info(f"Loading InsightFace model: {self.model_name}")
            logger.info(f"Model root directory: {self.root}")
            
            self.app = FaceAnalysis(
                name=self.model_name,
                root=self.root
            )
            
            det_size = det_size or settings.MODEL_DET_SIZE
            self.app.prepare(
                ctx_id=ctx_id,
                det_size=det_size
            )
            
            self._initialized = True
            logger.info("InsightFace model loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize InsightFace model: {e}")
            self.app = None
            self._initialized = False
            return False
    
    def detect_faces(self, image: np.ndarray) -> list:
        """
        Detect faces in an image.
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            List of detected faces with bounding boxes and landmarks
        """
        if not self._initialized or self.app is None:
            raise RuntimeError("Model not initialized. Call initialize() first.")
        
        try:
            faces = self.app.get(image)
            return faces
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return []
    
    def get_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Generate face embedding from a face image.
        
        Args:
            face_image: Face image as numpy array (BGR format)
            
        Returns:
            Face embedding vector (512-dim for ArcFace) or None if failed
        """
        if not self._initialized or self.app is None:
            raise RuntimeError("Model not initialized. Call initialize() first.")
        
        try:
            # Get face analysis (detection + recognition)
            faces = self.app.get(face_image)
            
            if len(faces) == 0:
                logger.warning("No face detected in image for embedding")
                return None
            
            # Get the first (and typically only) face embedding
            face = faces[0]
            embedding = face.normed_embedding  # Normalized embedding
            
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            return None
    
    def get_largest_face(self, image: np.ndarray) -> Optional[dict]:
        """
        Detect and return the largest face in the image.
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            Face object with bounding box, landmarks, and embedding, or None
        """
        if not self._initialized or self.app is None:
            raise RuntimeError("Model not initialized. Call initialize() first.")
        
        faces = self.detect_faces(image)
        
        if len(faces) == 0:
            return None
        
        # Find largest face by bounding box area
        largest_face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        
        return {
            'bbox': largest_face.bbox,  # [x1, y1, x2, y2]
            'landmark': largest_face.landmark_2d_106 if hasattr(largest_face, 'landmark_2d_106') else None,
            'embedding': largest_face.normed_embedding,  # Normalized embedding
            'det_score': largest_face.det_score,
            'face_object': largest_face  # Keep reference to original object
        }
    
    def is_initialized(self) -> bool:
        """Check if model is initialized."""
        return self._initialized
    
    def cleanup(self):
        """Cleanup resources."""
        self.app = None
        self._initialized = False
        logger.info("InsightFace model cleaned up")
