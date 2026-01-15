"""
Face memory service for Phase 2: Remember recognized faces for a configurable duration.
This reduces redundant embedding generation and database searches for recently seen faces.
"""
import logging
import time
import hashlib
import numpy as np
from typing import Optional, Dict, Tuple, Any
from collections import OrderedDict

from src.config import settings

logger = logging.getLogger(__name__)


class FaceMemory:
    """
    Memory cache for recognized faces.
    Stores face embeddings and their recognition results for a configurable duration.
    
    This is used in Phase 2 to avoid re-processing the same face repeatedly.
    If a face was recognized recently (within FACE_MEMORY_DURATION), we reuse the result.
    """
    
    def __init__(self, memory_duration_seconds: int = None):
        """
        Initialize face memory cache.
        
        Args:
            memory_duration_seconds: How long to remember faces (default: from settings)
        """
        self.memory_duration = memory_duration_seconds or settings.FACE_MEMORY_DURATION
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.access_order = OrderedDict()  # For LRU eviction if needed
        
        logger.info(f"FaceMemory initialized: Duration = {self.memory_duration}s ({self.memory_duration // 60} minutes)")
    
    def _get_embedding_hash(self, embedding: np.ndarray) -> str:
        """
        Generate a hash from face embedding for use as cache key.
        
        Args:
            embedding: Face embedding vector (512-dim)
            
        Returns:
            Hash string representing the embedding
        """
        # Convert embedding to bytes and hash it
        embedding_bytes = embedding.tobytes()
        return hashlib.md5(embedding_bytes).hexdigest()
    
    def get(self, embedding: np.ndarray) -> Optional[Tuple[bool, Dict[str, Any]]]:
        """
        Check if face is in memory and still valid.
        
        Args:
            embedding: Face embedding vector (512-dim)
            
        Returns:
            Tuple of (is_known, match_info) if found and still valid, None otherwise
        """
        cache_key = self._get_embedding_hash(embedding)
        
        if cache_key not in self.cache:
            return None
        
        entry = self.cache[cache_key]
        current_time = time.time()
        age = current_time - entry['timestamp']
        
        # Check if entry is still valid
        if age > self.memory_duration:
            # Entry expired, remove it
            del self.cache[cache_key]
            if cache_key in self.access_order:
                del self.access_order[cache_key]
            return None
        
        # Update access order (LRU)
        if cache_key in self.access_order:
            del self.access_order[cache_key]
        self.access_order[cache_key] = current_time
        
        # Return cached result
        logger.debug(f"Face found in memory (age: {age:.1f}s): {entry['is_known']}")
        return entry['is_known'], entry['match_info']
    
    def store(self, embedding: np.ndarray, is_known: bool, match_info: Optional[Dict[str, Any]] = None):
        """
        Store face recognition result in memory.
        
        Args:
            embedding: Face embedding vector (512-dim)
            is_known: Whether face was recognized as known
            match_info: Match information (id, score, metadata) if known
        """
        cache_key = self._get_embedding_hash(embedding)
        current_time = time.time()
        
        self.cache[cache_key] = {
            'is_known': is_known,
            'match_info': match_info,
            'timestamp': current_time
        }
        
        # Update access order
        if cache_key in self.access_order:
            del self.access_order[cache_key]
        self.access_order[cache_key] = current_time
        
        logger.debug(f"Face stored in memory: is_known={is_known}, key={cache_key[:8]}...")
    
    def cleanup_expired(self):
        """Remove expired entries from cache."""
        current_time = time.time()
        expired_keys = []
        
        for cache_key, entry in self.cache.items():
            age = current_time - entry['timestamp']
            if age > self.memory_duration:
                expired_keys.append(cache_key)
        
        for key in expired_keys:
            del self.cache[key]
            if key in self.access_order:
                del self.access_order[key]
        
        if expired_keys:
            logger.debug(f"Cleaned up {len(expired_keys)} expired face memory entries")
    
    def clear(self):
        """Clear all cached faces."""
        self.cache.clear()
        self.access_order.clear()
        logger.info("Face memory cache cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        current_time = time.time()
        valid_entries = 0
        expired_entries = 0
        
        for entry in self.cache.values():
            age = current_time - entry['timestamp']
            if age <= self.memory_duration:
                valid_entries += 1
            else:
                expired_entries += 1
        
        return {
            'total_entries': len(self.cache),
            'valid_entries': valid_entries,
            'expired_entries': expired_entries,
            'memory_duration_seconds': self.memory_duration
        }
