"""
InsightFace model loader for face detection and embedding generation.
"""
import logging
from pathlib import Path
from typing import Optional, Tuple
import numpy as np

# Fix for onnxruntime 1.16+ removing set_default_logger_severity
try:
    import onnxruntime
    if not hasattr(onnxruntime, 'set_default_logger_severity'):
        onnxruntime.set_default_logger_severity = lambda x: None
except ImportError:
    pass

# Check Python version and provide helpful error message
import sys
if sys.version_info >= (3, 14):
    logging.warning(
        "Python 3.14 detected. ONNX Runtime (required by InsightFace) may not have "
        "official support for Python 3.14 yet. The system will attempt to run, but "
        "if you encounter issues, consider using Python 3.11 or 3.12."
    )

try:
    from insightface.app import FaceAnalysis
    INSIGHTFACE_AVAILABLE = True
except ImportError as e:
    INSIGHTFACE_AVAILABLE = False
    logging.warning(f"InsightFace not available: {e}. Please install: pip install insightface")
except Exception as e:
    error_msg = str(e)
    # Check if this is a Python 3.14 compatibility issue
    if "Python 3.14" in error_msg or ("onnxruntime" in error_msg.lower() and "not available" in error_msg.lower()):
        INSIGHTFACE_AVAILABLE = False
        logging.error("=" * 70)
        logging.error("PYTHON 3.14 COMPATIBILITY ISSUE DETECTED")
        logging.error("=" * 70)
        logging.error("ONNX Runtime (required by InsightFace) does not currently")
        logging.error("support Python 3.14. To run this project, please:")
        logging.error("")
        logging.error("Option 1 (Recommended): Use Python 3.11 or 3.12")
        logging.error("  - Install Python 3.11 or 3.12")
        logging.error("  - Create a new virtual environment:")
        logging.error("    python3.11 -m venv .venv")
        logging.error("  - Activate it and install dependencies")
        logging.error("")
        logging.error("Option 2: Wait for ONNX Runtime to add Python 3.14 support")
        logging.error("=" * 70)
        raise RuntimeError(
            "Python 3.14 is not supported by ONNX Runtime. "
            "Please use Python 3.11 or 3.12. See error messages above for details."
        ) from e
    else:
        INSIGHTFACE_AVAILABLE = False
        logging.warning(f"InsightFace import error: {e}")
        raise

from src.config import settings

logger = logging.getLogger(__name__)


def check_gpu_availability() -> Tuple[bool, str]:
    """
    Check if GPU is available for ONNX Runtime.
    
    Returns:
        Tuple of (is_available: bool, message: str)
    """
    try:
        import onnxruntime as ort
        available_providers = ort.get_available_providers()
        
        has_cuda = 'CUDAExecutionProvider' in available_providers
        has_cpu = 'CPUExecutionProvider' in available_providers
        
        if has_cuda:
            return True, f"GPU available: {available_providers}"
        else:
            if has_cpu:
                return False, "GPU not available. Only CPU provider found. Install onnxruntime-gpu for GPU support."
            else:
                return False, f"Unknown providers: {available_providers}"
                
    except ImportError:
        return False, "onnxruntime not installed"
    except Exception as e:
        return False, f"Error checking GPU availability: {e}"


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
        
    def initialize(self, ctx_id: int = 0, det_size: Tuple[int, int] = None, auto_fallback: bool = True) -> bool:
        """
        Initialize the InsightFace model.
        
        Args:
            ctx_id: Context ID for GPU (-1 for CPU, 0+ for GPU)
            det_size: Detection input size (width, height)
            auto_fallback: If True, automatically fall back to CPU if GPU fails
            
        Returns:
            True if initialization successful, False otherwise
        """
        if self._initialized:
            logger.warning("Model already initialized")
            return True
        
        # Check GPU availability if trying to use GPU
        if ctx_id >= 0:
            gpu_available, gpu_message = check_gpu_availability()
            if not gpu_available:
                logger.warning("=" * 70)
                logger.warning("GPU REQUESTED BUT NOT AVAILABLE")
                logger.warning("=" * 70)
                logger.warning(gpu_message)
                logger.warning("")
                if auto_fallback:
                    logger.warning("Falling back to CPU mode (ctx_id=-1)")
                    logger.warning("To enable GPU:")
                    logger.warning("  1. Install: pip uninstall onnxruntime && pip install onnxruntime-gpu")
                    logger.warning("  2. Install CUDA Toolkit from NVIDIA")
                    logger.warning("  3. Verify: python -c \"import onnxruntime as ort; print(ort.get_available_providers())\"")
                    logger.warning("=" * 70)
                    ctx_id = -1
                else:
                    logger.error("GPU initialization failed and auto_fallback is disabled")
                    return False
            else:
                logger.info(f"GPU check passed: {gpu_message}")
            
        try:
            logger.info(f"Loading InsightFace model: {self.model_name}")
            logger.info(f"Model root directory: {self.root}")
            
            if ctx_id >= 0:
                logger.info(f"Initializing with GPU (ctx_id={ctx_id})")
            else:
                logger.info("Initializing with CPU (ctx_id=-1)")
            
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
            if ctx_id >= 0:
                logger.info("InsightFace model loaded successfully on GPU")
            else:
                logger.info("InsightFace model loaded successfully on CPU")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize InsightFace model: {e}")
            
            # If GPU failed and auto_fallback is enabled, try CPU
            if ctx_id >= 0 and auto_fallback:
                logger.warning("=" * 70)
                logger.warning("GPU INITIALIZATION FAILED - ATTEMPTING CPU FALLBACK")
                logger.warning("=" * 70)
                logger.warning(f"Error: {e}")
                logger.warning("")
                logger.warning("Retrying with CPU mode (ctx_id=-1)...")
                logger.warning("=" * 70)
                
                try:
                    self.app = FaceAnalysis(
                        name=self.model_name,
                        root=self.root
                    )
                    det_size = det_size or settings.MODEL_DET_SIZE
                    self.app.prepare(
                        ctx_id=-1,
                        det_size=det_size
                    )
                    self._initialized = True
                    logger.info("InsightFace model loaded successfully on CPU (fallback)")
                    return True
                except Exception as fallback_error:
                    logger.error(f"CPU fallback also failed: {fallback_error}")
                    self.app = None
                    self._initialized = False
                    return False
            else:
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
