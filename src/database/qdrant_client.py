"""
Qdrant vector database client for storing face embeddings.
"""
import logging
from typing import Optional, List, Dict, Any
import uuid
from datetime import datetime

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct
    QDRANT_AVAILABLE = True
except ImportError:
    QDRANT_AVAILABLE = False
    logging.warning("Qdrant client not available. Please install: pip install qdrant-client")

from src.config import settings

logger = logging.getLogger(__name__)


class QdrantClientWrapper:
    """Wrapper for Qdrant vector database client."""
    
    def __init__(self, host: str = None, port: int = None):
        """
        Initialize Qdrant client.
        
        Args:
            host: Qdrant server host (default: from settings)
            port: Qdrant server port (default: from settings)
        """
        if not QDRANT_AVAILABLE:
            raise ImportError(
                "Qdrant client is not installed. "
                "Please install it: pip install qdrant-client"
            )
        
        self.host = host or settings.QDRANT_HOST
        self.port = port or settings.QDRANT_PORT
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.client: Optional[QdrantClient] = None
        self._initialized = False
    
    def initialize(self) -> bool:
        """
        Initialize connection to Qdrant and create collection if needed.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            logger.info(f"Connecting to Qdrant at {self.host}:{self.port}")
            self.client = QdrantClient(host=self.host, port=self.port)
            
            # Check if collection exists
            collections = self.client.get_collections().collections
            collection_names = [col.name for col in collections]
            
            if self.collection_name not in collection_names:
                logger.info(f"Creating collection: {self.collection_name}")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=settings.QDRANT_VECTOR_SIZE,
                        distance=Distance.COSINE  # Cosine similarity for normalized embeddings
                    )
                )
                logger.info(f"Collection '{self.collection_name}' created")
            else:
                logger.info(f"Collection '{self.collection_name}' already exists")
            
            self._initialized = True
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Qdrant client: {e}")
            self.client = None
            self._initialized = False
            return False
    
    def store_embedding(self, embedding: List[float], metadata: Dict[str, Any] = None) -> Optional[str]:
        """
        Store a face embedding in the vector database.
        
        Args:
            embedding: Face embedding vector (list of floats)
            metadata: Optional metadata (camera_id, timestamp, etc.)
            
        Returns:
            Point ID (UUID string) if successful, None otherwise
        """
        if not self._initialized or self.client is None:
            raise RuntimeError("Qdrant client not initialized. Call initialize() first.")
        
        try:
            # Generate unique ID
            point_id = str(uuid.uuid4())
            
            # Prepare metadata
            payload = metadata or {}
            payload['timestamp'] = datetime.now().isoformat()
            
            # Create point
            point = PointStruct(
                id=point_id,
                vector=embedding,
                payload=payload
            )
            
            # Insert point
            self.client.upsert(
                collection_name=self.collection_name,
                points=[point]
            )
            
            logger.debug(f"Stored embedding with ID: {point_id}")
            return point_id
            
        except Exception as e:
            logger.error(f"Failed to store embedding: {e}")
            return None
    
    def search_similar(self, embedding: List[float], limit: int = 10, 
                      score_threshold: float = 0.0) -> List[Dict]:
        """
        Search for similar embeddings.
        Note: This will be used in Phase 3 for recognition.
        
        Args:
            embedding: Query embedding vector
            limit: Maximum number of results
            score_threshold: Minimum similarity score (0.0 to 1.0)
            
        Returns:
            List of similar embeddings with scores and metadata
        """
        if not self._initialized or self.client is None:
            raise RuntimeError("Qdrant client not initialized. Call initialize() first.")
        
        try:
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=embedding,
                limit=limit,
                score_threshold=score_threshold
            )
            
            return [
                {
                    'id': result.id,
                    'score': result.score,
                    'metadata': result.payload
                }
                for result in results
            ]
            
        except Exception as e:
            logger.error(f"Failed to search similar embeddings: {e}")
            return []
    
    def is_initialized(self) -> bool:
        """Check if client is initialized."""
        return self._initialized
    
    def cleanup(self):
        """Cleanup resources."""
        self.client = None
        self._initialized = False
        logger.info("Qdrant client cleaned up")
