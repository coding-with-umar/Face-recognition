"""
Face recognition service for embedding generation and search.
Phase 1: Embedding generation and search for known/unknown classification.
"""
import logging
import numpy as np
from typing import Optional, Dict, Tuple, List, Any

from src.config import settings
from src.face_model.insightface_loader import InsightFaceLoader

logger = logging.getLogger(__name__)


class RecognitionService:
    """
    Service for face embedding generation and recognition.
    Phase 1: Generates embeddings and searches for matches (known/unknown).
    """
    
    def __init__(self, model_loader: InsightFaceLoader, qdrant_client=None):
        """
        Initialize recognition service.
        
        Args:
            model_loader: Initialized InsightFaceLoader instance
            qdrant_client: Optional QdrantClientWrapper for searching/storing embeddings
        """
        self.model_loader = model_loader
        self.qdrant_client = qdrant_client
        if not model_loader.is_initialized():
            raise RuntimeError("Model loader must be initialized before creating RecognitionService")
    
    def generate_embedding(self, face_image: np.ndarray) -> Optional[np.ndarray]:
        """
        Generate face embedding from a face image.
        
        Template function for creating face embeddings.
        Can be used for:
        - Searching for known faces
        - Creating embeddings for unknown faces (registration)
        - Similarity comparison
        
        Args:
            face_image: Face image (BGR format)
            
        Returns:
            Face embedding vector (normalized, 512-dim for ArcFace) or None
        """
        try:
            embedding = self.model_loader.get_embedding(face_image)
            
            if embedding is None:
                logger.warning("Failed to generate embedding")
                return None
            
            # Verify embedding dimensions
            if len(embedding) != settings.EMBEDDING_DIM:
                logger.warning(
                    f"Unexpected embedding dimension: {len(embedding)}, "
                    f"expected {settings.EMBEDDING_DIM}"
                )
            
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            return None
    
    def generate_embedding_from_bbox(self, image: np.ndarray, 
                                     bbox: np.ndarray) -> Optional[np.ndarray]:
        """
        Generate embedding directly from image and bounding box.
        This extracts the face crop and generates embedding in one step.
        
        Template function for creating embeddings from detected faces.
        Used by both search and registration workflows.
        
        Args:
            image: Full image (BGR format)
            bbox: Face bounding box [x1, y1, x2, y2]
            
        Returns:
            Face embedding vector or None
        """
        try:
            # Extract face crop
            from src.utils.image_utils import extract_face_crop
            face_crop = extract_face_crop(image, bbox)
            
            if face_crop is None:
                return None
            
            # Generate embedding
            return self.generate_embedding(face_crop)
            
        except Exception as e:
            logger.error(f"Failed to generate embedding from bbox: {e}")
            return None
    
    def search_face(self, embedding: np.ndarray) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Search for matching face in the database.
        
        Phase 1: Used to determine if face is "known" or "unknown".
        
        Args:
            embedding: Face embedding vector (512-dim)
            
        Returns:
            Tuple of (is_known: bool, match_info: dict or None)
            match_info contains: id, score, metadata if match found
        """
        if self.qdrant_client is None or not self.qdrant_client.is_initialized():
            logger.warning("Qdrant client not available. Cannot search faces.")
            return False, None
        
        try:
            # Search for similar embeddings
            results = self.qdrant_client.search_similar(
                embedding.tolist(),
                limit=settings.SEARCH_LIMIT,
                score_threshold=settings.SIMILARITY_THRESHOLD
            )
            
            if results and len(results) > 0:
                # Match found - face is "known"
                best_match = results[0]
                return True, best_match
            else:
                # No match found - face is "unknown"
                return False, None
                
        except Exception as e:
            logger.error(f"Failed to search face: {e}")
            return False, None
    
    def register_unknown_face(self, embedding: np.ndarray, 
                             metadata: Dict[str, Any] = None) -> Optional[str]:
        """
        Register an unknown face by storing its embedding.
        
        This function is kept separate for future use when you want to
        automatically register unknown faces when first detected.
        Currently not used in Phase 1, but available for later phases.
        
        Args:
            embedding: Face embedding vector (512-dim)
            metadata: Optional metadata (camera_id, timestamp, user_id, etc.)
            
        Returns:
            Point ID if successful, None otherwise
        """
        if self.qdrant_client is None or not self.qdrant_client.is_initialized():
            logger.warning("Qdrant client not available. Cannot register face.")
            return None
        
        try:
            # Prepare metadata with default values
            face_metadata = metadata or {}
            
            # Store embedding
            point_id = self.qdrant_client.store_embedding(
                embedding.tolist(),
                metadata=face_metadata
            )
            
            if point_id:
                logger.info(f"Registered unknown face with ID: {point_id}")
            else:
                logger.warning("Failed to register unknown face")
            
            return point_id
            
        except Exception as e:
            logger.error(f"Failed to register unknown face: {e}")
            return None