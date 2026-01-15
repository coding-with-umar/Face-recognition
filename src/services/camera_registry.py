"""
Camera registry service for managing multiple cameras (Phase 2).
Maintains a registry of available cameras and their status.
"""
import logging
import cv2
from typing import List, Dict, Optional
from pathlib import Path

from src.config import settings
from src.services.camera_service import CameraService

logger = logging.getLogger(__name__)


class CameraRegistry:
    """Registry for managing multiple camera instances."""
    
    def __init__(self):
        """Initialize camera registry."""
        self.cameras: Dict[int, CameraService] = {}
        self.camera_info: Dict[int, Dict] = {}  # Metadata for each camera
        
    def discover_cameras(self, max_cameras: int = None) -> List[int]:
        """
        Discover available cameras by trying to open them.
        
        Args:
            max_cameras: Maximum number of cameras to check (default: from settings)
            
        Returns:
            List of available camera indices
        """
        max_cameras = max_cameras or settings.MAX_CAMERAS
        available_cameras = []
        
        logger.info(f"Discovering cameras (checking up to {max_cameras} cameras)...")
        
        for camera_idx in range(max_cameras):
            try:
                cap = cv2.VideoCapture(camera_idx)
                if cap.isOpened():
                    # Try to read a frame to verify camera works
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        available_cameras.append(camera_idx)
                        logger.info(f"Camera {camera_idx} is available")
                    cap.release()
                else:
                    logger.debug(f"Camera {camera_idx} is not available")
            except Exception as e:
                logger.debug(f"Error checking camera {camera_idx}: {e}")
        
        logger.info(f"Found {len(available_cameras)} available camera(s): {available_cameras}")
        return available_cameras
    
    def register_camera(self, camera_index: int, camera_service: CameraService) -> bool:
        """
        Register a camera service in the registry.
        
        Args:
            camera_index: Camera device index
            camera_service: CameraService instance
            
        Returns:
            True if registration successful, False otherwise
        """
        if camera_index in self.cameras:
            logger.warning(f"Camera {camera_index} already registered")
            return False
        
        if not camera_service.is_opened():
            logger.error(f"Camera {camera_index} is not opened. Cannot register.")
            return False
        
        self.cameras[camera_index] = camera_service
        self.camera_info[camera_index] = {
            'index': camera_index,
            'status': 'active',
            'frames_processed': 0,
            'faces_detected': 0,
            'faces_known': 0,
            'faces_unknown': 0
        }
        
        logger.info(f"Camera {camera_index} registered successfully")
        return True
    
    def unregister_camera(self, camera_index: int) -> bool:
        """
        Unregister a camera from the registry.
        
        Args:
            camera_index: Camera device index
            
        Returns:
            True if unregistration successful, False otherwise
        """
        if camera_index not in self.cameras:
            logger.warning(f"Camera {camera_index} not found in registry")
            return False
        
        # Release camera
        self.cameras[camera_index].release()
        
        # Remove from registry
        del self.cameras[camera_index]
        del self.camera_info[camera_index]
        
        logger.info(f"Camera {camera_index} unregistered")
        return True
    
    def get_camera(self, camera_index: int) -> Optional[CameraService]:
        """
        Get camera service by index.
        
        Args:
            camera_index: Camera device index
            
        Returns:
            CameraService instance or None if not found
        """
        return self.cameras.get(camera_index)
    
    def get_all_cameras(self) -> Dict[int, CameraService]:
        """
        Get all registered cameras.
        
        Returns:
            Dictionary of camera_index -> CameraService
        """
        return self.cameras.copy()
    
    def get_camera_info(self, camera_index: int) -> Optional[Dict]:
        """Get camera metadata."""
        return self.camera_info.get(camera_index)
    
    def update_camera_stats(self, camera_index: int, **stats):
        """
        Update camera statistics.
        
        Args:
            camera_index: Camera device index
            **stats: Statistics to update (frames_processed, faces_detected, etc.)
        """
        if camera_index in self.camera_info:
            self.camera_info[camera_index].update(stats)
    
    def get_all_camera_indices(self) -> List[int]:
        """Get list of all registered camera indices."""
        return list(self.cameras.keys())
    
    def cleanup_all(self):
        """Release all registered cameras."""
        logger.info("Cleaning up all cameras...")
        camera_indices = list(self.cameras.keys())
        for camera_idx in camera_indices:
            self.unregister_camera(camera_idx)
        logger.info("All cameras cleaned up")
    
    def is_registered(self, camera_index: int) -> bool:
        """Check if camera is registered."""
        return camera_index in self.cameras
