"""
Face cooldown cache service for Phase 3.
Prevents the same face from being processed repeatedly within a cooldown period (e.g., 10 seconds).

This is different from FaceMemory (Phase 2):
- FaceMemory: Caches recognition results for 5 minutes to avoid redundant searches
- CacheService: Cooldown cache to prevent repeated access control decisions for the same face
"""
import logging
import time
import hashlib
import numpy as np
from typing import Optional, Dict, Any
from collections import OrderedDict

from src.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """
    Cooldown cache for face access control.
    
    Prevents the same face from triggering access control decisions repeatedly
    within a cooldown period (default: 10 seconds).
    
    This ensures that once a face has been processed for access control,
    it won't be processed again until the cooldown expires.
    """
    
    def __init__(self, cooldown_seconds: int = None):
        """
        Initialize cooldown cache.
        
        Args:
            cooldown_seconds: Cooldown period in seconds (default: from settings)
        """
        self.cooldown_seconds = cooldown_seconds or getattr(settings, 'FACE_COOLDOWN_DURATION', 10)
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.access_order = OrderedDict()  # For LRU eviction if needed
        
        logger.info(f"CacheService initialized: Cooldown = {self.cooldown_seconds}s")
    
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
    
    def is_in_cooldown(self, embedding: np.ndarray) -> bool:
        """
        Check if face is still in cooldown period.
        
        Args:
            embedding: Face embedding vector (512-dim)
            
        Returns:
            True if face is in cooldown, False otherwise
        """
        cache_key = self._get_embedding_hash(embedding)
        
        if cache_key not in self.cache:
            return False
        
        entry = self.cache[cache_key]
        current_time = time.time()
        age = current_time - entry['timestamp']
        
        # Check if entry is still in cooldown
        if age > self.cooldown_seconds:
            # Cooldown expired, remove it
            del self.cache[cache_key]
            if cache_key in self.access_order:
                del self.access_order[cache_key]
            return False
        
        # Still in cooldown
        logger.debug(f"Face in cooldown (age: {age:.1f}s / {self.cooldown_seconds}s)")
        return True
    
    def add_to_cooldown(self, embedding: np.ndarray, decision: str = None):
        """
        Add face to cooldown cache.
        
        Args:
            embedding: Face embedding vector (512-dim)
            decision: Optional decision made (ALLOW/DENY) for reference
        """
        cache_key = self._get_embedding_hash(embedding)
        current_time = time.time()
        
        self.cache[cache_key] = {
            'timestamp': current_time,
            'decision': decision
        }
        
        # Update access order (LRU)
        if cache_key in self.access_order:
            del self.access_order[cache_key]
        self.access_order[cache_key] = current_time
        
        logger.debug(f"Face added to cooldown cache (decision: {decision})")
    
    def cleanup_expired(self):
        """Remove expired entries from cache."""
        current_time = time.time()
        expired_keys = []
        
        for cache_key, entry in self.cache.items():
            age = current_time - entry['timestamp']
            if age > self.cooldown_seconds:
                expired_keys.append(cache_key)
        
        for cache_key in expired_keys:
            del self.cache[cache_key]
            if cache_key in self.access_order:
                del self.access_order[cache_key]
        
        if expired_keys:
            logger.debug(f"Cleaned up {len(expired_keys)} expired cooldown entries")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        return {
            'cache_size': len(self.cache),
            'cooldown_seconds': self.cooldown_seconds,
            'valid_entries': len(self.cache)
        }
    
    def clear(self):
        """Clear all entries from cache."""
        self.cache.clear()
        self.access_order.clear()
        logger.info("Cooldown cache cleared")
