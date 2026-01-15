"""
Camera worker for processing frames from a single camera in parallel (Phase 2).
Each camera gets its own worker thread that processes frames independently.
"""
import logging
import threading
import time
from typing import Optional, Callable
import numpy as np

from src.services.camera_service import CameraService
from src.services.detection_service import DetectionService
from src.services.recognition_service import RecognitionService
from src.services.face_memory import FaceMemory
from src.config import settings

logger = logging.getLogger(__name__)


class CameraWorker:
    """
    Worker thread for processing frames from a single camera.
    Each camera runs in its own thread independently.
    """
    
    def __init__(self, 
                 camera_index: int,
                 camera_service: CameraService,
                 detection_service: DetectionService,
                 recognition_service: RecognitionService,
                 frame_callback: Optional[Callable] = None,
                 face_memory: Optional[FaceMemory] = None):
        """
        Initialize camera worker.
        
        Args:
            camera_index: Camera device index
            camera_service: CameraService instance for this camera
            detection_service: DetectionService instance (shared, read-only)
            recognition_service: RecognitionService instance (shared, read-only)
            frame_callback: Optional callback function(frame, camera_index, result)
            face_memory: Optional FaceMemory instance for caching recognition results (Phase 2)
        """
        self.camera_index = camera_index
        self.camera_service = camera_service
        self.detection_service = detection_service
        self.recognition_service = recognition_service
        self.frame_callback = frame_callback
        self.face_memory = face_memory or FaceMemory()  # Phase 2: Face memory for 5 minutes
        
        # Worker state
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.frame_count = 0
        self.faces_detected = 0
        self.faces_known = 0
        self.faces_unknown = 0
        self.last_result = None
        self.cache_hits = 0  # Phase 2: Track cache hits
        
        # Thread synchronization
        self._lock = threading.Lock()
        
    def start(self):
        """Start the worker thread."""
        if self.running:
            logger.warning(f"Camera {self.camera_index} worker already running")
            return
        
        if not self.camera_service.is_opened():
            logger.error(f"Camera {self.camera_index} is not opened. Cannot start worker.")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._worker_loop, daemon=True, name=f"Camera-{self.camera_index}")
        self.thread.start()
        logger.info(f"Camera {self.camera_index} worker started")
    
    def stop(self):
        """Stop the worker thread."""
        if not self.running:
            return
        
        logger.info(f"Stopping camera {self.camera_index} worker...")
        self.running = False
        
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        
        logger.info(f"Camera {self.camera_index} worker stopped")
    
    def _worker_loop(self):
        """Main worker loop - processes frames from camera."""
        logger.info(f"Camera {self.camera_index} worker loop started")
        
        try:
            while self.running:
                # Read frame from camera
                frame = self.camera_service.read_frame()
                if frame is None:
                    time.sleep(0.1)
                    continue
                
                with self._lock:
                    self.frame_count += 1
                
                # Send frame to GUI for display (all frames for smooth video)
                # But only process every Nth frame for recognition (to save CPU)
                should_process = (self.frame_count % settings.FRAME_SKIP == 0)
                
                if should_process:
                    # Process frame (detection + recognition)
                    result = self._process_frame(frame)
                    self.last_result = result
                else:
                    # Skip processing but still send frame for display
                    # Use last result if available, otherwise create empty result
                    if self.last_result:
                        # Reuse last result but update the frame (preserve bounding boxes)
                        result = self.last_result.copy()
                        # Draw bounding boxes from last result on current frame
                        if result.get('face_detected') and result.get('face_data'):
                            try:
                                from src.utils.image_utils import draw_face_bbox
                                bbox = result['face_data']['bbox']
                                is_known = result.get('is_known', False)
                                match_info = result.get('match_info')
                                
                                # Create a copy of current frame and draw bounding box
                                processed_frame = frame.copy()
                                if is_known and match_info:
                                    similarity = match_info.get('score', 0.0) if match_info else 0.0
                                    label = f"KNOWN ({similarity:.2f})"
                                    color = (0, 255, 0)  # Green
                                else:
                                    label = "UNKNOWN"
                                    color = (0, 0, 255)  # Red
                                
                                draw_face_bbox(processed_frame, bbox, label=label, color=color)
                                result['processed_frame'] = processed_frame
                            except Exception as e:
                                logger.warning(f"Failed to draw bounding box on skipped frame: {e}")
                                result['processed_frame'] = frame.copy()
                        else:
                            result['processed_frame'] = frame.copy()
                    else:
                        # No last result - create empty result
                        result = {
                            'camera_index': self.camera_index,
                            'frame_count': self.frame_count,
                            'face_detected': False,
                            'is_known': False,
                            'match_info': None,
                            'face_data': None,
                            'processed_frame': frame.copy()
                        }
                
                # Call callback to send frame to GUI (all frames for smooth display)
                if self.frame_callback:
                    try:
                        self.frame_callback(frame, self.camera_index, result)
                    except Exception as e:
                        logger.error(f"Error in frame callback: {e}")
                
                # Small delay to prevent CPU overload (reduced for smoother video)
                time.sleep(0.001)  # 1ms instead of 10ms for smoother updates
                
        except Exception as e:
            logger.error(f"Error in camera {self.camera_index} worker loop: {e}")
        finally:
            logger.info(f"Camera {self.camera_index} worker loop ended")
    
    def _process_frame(self, frame: np.ndarray) -> dict:
        """
        Process a single frame: detect face, search for match.
        
        Args:
            frame: Input frame (BGR format)
            
        Returns:
            Dictionary with processing result
        """
        result = {
            'camera_index': self.camera_index,
            'frame_count': self.frame_count,
            'face_detected': False,
            'is_known': False,
            'match_info': None,
            'face_data': None,
            'processed_frame': frame.copy()
        }
        
        try:
            # Detect largest face
            face_data = self.detection_service.detect_largest_face(frame)
            
            if face_data is None:
                return result
            
            result['face_detected'] = True
            result['face_data'] = face_data
            
            with self._lock:
                self.faces_detected += 1
            
            bbox = face_data['bbox']
            score = face_data['det_score']
            
            # Phase 2: Generate embedding
            embedding = self.recognition_service.generate_embedding_from_bbox(
                frame, face_data['bbox']
            )
            
            if embedding is None:
                logger.warning(f"Camera {self.camera_index}: Failed to generate embedding")
                return result
            
            # Phase 2: Check face memory first (avoid redundant searches)
            cached_result = self.face_memory.get(embedding)
            
            if cached_result is not None:
                # Face found in memory - use cached result
                is_known, match_info = cached_result
                with self._lock:
                    self.cache_hits += 1
                logger.debug(f"Camera {self.camera_index}: Face found in memory (cache hit)")
            else:
                # Face not in memory - search database
                is_known, match_info = self.recognition_service.search_face(embedding)
                
                # Store result in memory for future frames
                self.face_memory.store(embedding, is_known, match_info)
            
            # Periodic cleanup of expired entries (every 100 frames)
            if self.frame_count % 100 == 0:
                self.face_memory.cleanup_expired()
            
            result['is_known'] = is_known
            result['match_info'] = match_info
            
            with self._lock:
                if is_known:
                    self.faces_known += 1
                    logger.info(
                        f"[CAM {self.camera_index}] KNOWN | "
                        f"Score: {match_info.get('score', 0):.3f} | "
                        f"Det: {score:.3f} | Frame: {self.frame_count}"
                    )
                else:
                    self.faces_unknown += 1
                    logger.info(
                        f"[CAM {self.camera_index}] UNKNOWN | "
                        f"Det: {score:.3f} | Frame: {self.frame_count}"
                    )
            
            # Draw bounding box on processed frame
            try:
                from src.utils.image_utils import draw_face_bbox
                if is_known:
                    similarity = match_info.get('score', 0.0) if match_info else 0.0
                    label = f"KNOWN ({similarity:.2f})"
                    color = (0, 255, 0)  # Green
                else:
                    label = "UNKNOWN"
                    color = (0, 0, 255)  # Red
                
                draw_face_bbox(result['processed_frame'], bbox, label=label, color=color)
            except Exception as e:
                logger.warning(f"Failed to draw bounding box: {e}")
            
        except Exception as e:
            logger.error(f"Error processing frame in camera {self.camera_index}: {e}")
        
        return result
    
    def get_stats(self) -> dict:
        """Get worker statistics."""
        with self._lock:
            memory_stats = self.face_memory.get_stats()
            return {
                'camera_index': self.camera_index,
                'frame_count': self.frame_count,
                'faces_detected': self.faces_detected,
                'faces_known': self.faces_known,
                'faces_unknown': self.faces_unknown,
                'cache_hits': self.cache_hits,  # Phase 2: Cache performance
                'memory_entries': memory_stats['valid_entries'],
                'running': self.running
            }
    
    def is_running(self) -> bool:
        """Check if worker is running."""
        return self.running
