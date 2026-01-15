"""
Global configuration settings for the face recognition system.
"""
import os
from pathlib import Path
from typing import Optional

# Base paths
BASE_DIR = Path(__file__).parent.parent.parent
MODEL_DIR = BASE_DIR / "src" / "face_model" / "models"
ARCFACE_MODEL_DIR = MODEL_DIR / "buffalo_l"  # InsightFace stores models in buffalo_l directory

# Camera settings
CAMERA_INDICES: list = [0]  # List of camera indices [0, 1, 2, ...]
FRAME_SKIP: int = 2  # Process every Nth frame (optimization) - lower = smoother but more CPU
FRAME_WIDTH: int = 640
FRAME_HEIGHT: int = 480

# Multi-camera settings
MAX_CAMERAS: int = 4  # Maximum number of cameras to support
FACE_MEMORY_DURATION: int = 300  # Remember recognized faces for 5 minutes (in seconds)

# Face detection settings
DETECTION_CONFIDENCE_THRESHOLD: float = 0.5
MAX_FACE_SIZE: Optional[int] = None  # None = no limit
MIN_FACE_SIZE: int = 50  # Minimum face size in pixels

# Embedding settings
EMBEDDING_DIM: int = 512  # ArcFace embedding dimension
EMBEDDING_BATCH_SIZE: int = 1  # Process one face at a time for Phase 1

# Recognition settings
SIMILARITY_THRESHOLD: float = 0.6  # Minimum similarity score for "known" face (0.0 to 1.0)
SEARCH_LIMIT: int = 1  # Number of top matches to retrieve

# Access Control settings
ACCESS_THRESHOLD: float = 0.6  # Minimum similarity score for access (ALLOW/DENY)
FACE_COOLDOWN_DURATION: int = 10  # Cooldown period in seconds (prevents repeated processing)
DOOR_UNLOCK_DURATION: float = 5.0  # How long to keep door unlocked (in seconds)
RECOGNITION_THROTTLE_FACTOR: int = 3  # Recognition only every Nth frame (detection runs continuously)

# Qdrant vector database settings
QDRANT_HOST: str = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", "6333"))
QDRANT_COLLECTION_NAME: str = "face_embeddings"
QDRANT_VECTOR_SIZE: int = EMBEDDING_DIM

# Model settings
INSIGHTFACE_MODEL_NAME: str = "buffalo_l"  # ArcFace model variant
MODEL_DET_SIZE: tuple = (640, 640)  # Detection input size

# GPU settings
USE_GPU: bool = False  # Enable GPU acceleration (requires onnxruntime-gpu and CUDA)
GPU_ID: int = 0  # GPU device ID (0 = GPU 0, 1 = GPU 1, etc.) - only used if USE_GPU=True

# Processing settings
PROCESS_LARGEST_FACE_ONLY: bool = True  # Process only largest face
ENABLE_GUI: bool = True  # GUI will be enabled automatically if tkinter and cv2 are available
TARGET_FPS: int = 30  # Target frames per second for GUI display/processing (affects video loop rate)

# MySQL database settings (optional, for user management)
MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_DATABASE: str = os.getenv("MYSQL_DATABASE", "face_recognition")
MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")

# Logging settings
LOG_LEVEL: str = "INFO"
LOG_DIR: Path = BASE_DIR / "logs"

# Create necessary directories
MODEL_DIR.mkdir(parents=True, exist_ok=True)
ARCFACE_MODEL_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)
