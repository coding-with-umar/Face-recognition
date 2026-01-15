"""
Throttling utilities for Phase 3.
Recognition throttling: Recognition only every N frames (detection runs continuously).
"""
import logging
from typing import Dict, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class RecognitionThrottler:
    """
    Throttle recognition operations.
    
    Recognition only every N frames, while detection runs continuously.
    This reduces computational load while maintaining detection responsiveness.
    """
    
    def __init__(self, throttle_factor: int = 3):
        """
        Initialize recognition throttler.
        
        Args:
            throttle_factor: Process recognition every Nth frame (default: 3)
        """
        self.throttle_factor = throttle_factor
        self.frame_counters: Dict[int, int] = defaultdict(int)  # camera_id -> frame_count
        
        logger.info(f"RecognitionThrottler initialized: Throttle factor = {self.throttle_factor}")
    
    def should_process(self, camera_id: int, frame_count: int = None) -> bool:
        """
        Check if recognition should be processed for this frame.
        
        Args:
            camera_id: Camera identifier
            frame_count: Current frame count (if None, uses internal counter)
            
        Returns:
            True if recognition should be processed, False otherwise
        """
        if frame_count is None:
            self.frame_counters[camera_id] += 1
            frame_count = self.frame_counters[camera_id]
        
        should_process = (frame_count % self.throttle_factor == 0)
        
        if should_process:
            logger.debug(f"Camera {camera_id}: Recognition throttled (frame {frame_count})")
        
        return should_process
    
    def reset(self, camera_id: Optional[int] = None):
        """
        Reset frame counter for a camera or all cameras.
        
        Args:
            camera_id: Camera ID to reset (if None, resets all)
        """
        if camera_id is None:
            self.frame_counters.clear()
            logger.debug("All camera frame counters reset")
        else:
            self.frame_counters[camera_id] = 0
            logger.debug(f"Camera {camera_id} frame counter reset")
    
    def get_counter(self, camera_id: int) -> int:
        """
        Get current frame counter for a camera.
        
        Args:
            camera_id: Camera identifier
            
        Returns:
            Current frame count
        """
        return self.frame_counters.get(camera_id, 0)
