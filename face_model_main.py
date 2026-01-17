"""
Face Recognition System - Access Control Entry Point

This module implements:
- Multi-camera stream capture (parallel processing)
- Face detection and recognition
- Face memory caching (5-minute cache)
- Access control decisions (ALLOW/DENY)
- Door unlock trigger
- Access logging

Execution Flow: Camera → Frame → Detection → Embedding → Search → Access Decision → Door Control
"""
import logging
import sys
import time
import signal
import threading
from pathlib import Path
from typing import Dict
import numpy as np

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    cv2 = None
    CV2_AVAILABLE = False
    logging.warning("OpenCV not available. GUI features will be disabled.")

try:
    from PIL import Image, ImageTk
    import tkinter as tk
    from tkinter import ttk, scrolledtext
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    logging.warning("tkinter not available. GUI will be disabled.")

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import settings
from src.face_model.insightface_loader import InsightFaceLoader
from src.services.camera_service import CameraService
from src.services.camera_registry import CameraRegistry
from src.services.camera_worker import CameraWorker
from src.services.detection_service import DetectionService
from src.services.recognition_service import RecognitionService
from src.services.access_control_service import AccessControlService
from src.services.door_service import DoorService
from src.services.cache_service import CacheService
from src.database.qdrant_client import QdrantClientWrapper
from src.database.mysql_repo import MySQLRepository
from src.utils.image_utils import draw_face_bbox

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.LOG_DIR / 'face_recognition.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class FaceRecognitionSystem:
    """Main system class: Face Detection, Recognition & Access Control."""
    
    def __init__(self):
        """Initialize the face recognition system."""
        self.model_loader: InsightFaceLoader = None
        self.camera_registry: CameraRegistry = None
        self.camera_workers: Dict[int, CameraWorker] = {}
        self.detection_service: DetectionService = None
        self.recognition_service: RecognitionService = None
        self.qdrant_client: QdrantClientWrapper = None
        self.running = False
        self.frame_count = 0
        self.faces_detected = 0
        self.faces_known = 0
        self.faces_unknown = 0
        
        # Multi-camera mode
        self.camera_frames: Dict[int, np.ndarray] = {}  # Latest frames from each camera
        self.camera_results: Dict[int, dict] = {}  # Latest results from each camera
        
        # Access Control
        self.access_control_service: AccessControlService = None
        self.door_service: DoorService = None
        self.cache_service: CacheService = None
        self.mysql_repo: MySQLRepository = None
        
    def initialize(self) -> bool:
        """
        Initialize all system components.
        
        Returns:
            True if all components initialized successfully, False otherwise
        """
        logger.info("=" * 60)
        logger.info("Initializing Face Recognition System - Access Control")
        logger.info("=" * 60)
        
        # Initialize InsightFace model
        logger.info("Step 1: Loading InsightFace model...")
        self.model_loader = InsightFaceLoader()
        
        # Check GPU availability first
        from src.face_model.insightface_loader import check_gpu_availability
        gpu_available, gpu_message = check_gpu_availability()
        
        # Determine GPU/CPU mode
        if settings.USE_GPU:
            if gpu_available:
                ctx_id = settings.GPU_ID  # GPU mode: 0 = GPU 0, 1 = GPU 1, etc.
                logger.info(f"GPU acceleration enabled: Using GPU {ctx_id}")
                logger.info(f"GPU status: {gpu_message}")
            else:
                logger.warning("=" * 70)
                logger.warning("GPU ENABLED IN SETTINGS BUT NOT AVAILABLE")
                logger.warning("=" * 70)
                logger.warning(gpu_message)
                logger.warning("")
                logger.warning("The system will attempt to use GPU but will fall back to CPU if it fails.")
                logger.warning("To properly enable GPU:")
                logger.warning("  1. Uninstall CPU version: pip uninstall onnxruntime")
                logger.warning("  2. Install GPU version: pip install onnxruntime-gpu")
                logger.warning("  3. Install CUDA Toolkit from NVIDIA website")
                logger.warning("  4. Verify installation:")
                logger.warning('     python -c "import onnxruntime as ort; print(ort.get_available_providers())"')
                logger.warning("=" * 70)
                ctx_id = settings.GPU_ID  # Still try GPU, but will auto-fallback
        else:
            ctx_id = -1  # CPU mode
            logger.info("CPU mode: GPU acceleration disabled in settings")
        
        if not self.model_loader.initialize(ctx_id=ctx_id, det_size=settings.MODEL_DET_SIZE, auto_fallback=True):
            logger.error("Failed to initialize InsightFace model")
            return False
        
        # Initialize multi-camera system
        logger.info("Step 2: Initializing multi-camera system...")
        self.camera_registry = CameraRegistry()
        
        # Discover available cameras or use configured list
        if settings.CAMERA_INDICES and len(settings.CAMERA_INDICES) > 0:
            camera_indices = settings.CAMERA_INDICES
            logger.info(f"Using configured camera indices: {camera_indices}")
        else:
            # Auto-discover cameras
            camera_indices = self.camera_registry.discover_cameras()
        
        if not camera_indices:
            logger.error("No cameras found. Cannot proceed.")
            return False
        
        # Register and open all cameras
        for cam_idx in camera_indices:
            camera_service = CameraService(camera_index=cam_idx)
            if camera_service.open():
                self.camera_registry.register_camera(cam_idx, camera_service)
                logger.info(f"Camera {cam_idx} registered and opened")
            else:
                logger.warning(f"Failed to open camera {cam_idx}, skipping...")
        
        if len(self.camera_registry.get_all_cameras()) == 0:
            logger.error("No cameras could be opened. Cannot proceed.")
            return False
        
        logger.info(f"Multi-camera mode: {len(self.camera_registry.get_all_cameras())} camera(s) active")
        
        # Initialize Qdrant client first (needed for recognition service)
        logger.info("Step 3: Connecting to Qdrant...")
        self.qdrant_client = QdrantClientWrapper()
        if not self.qdrant_client.initialize():
            logger.warning("Failed to initialize Qdrant client")
            logger.warning("Continuing without vector storage (search will not work)...")
            # Continue but recognition search won't work
        
        # Initialize services
        logger.info("Step 4: Initializing services...")
        self.detection_service = DetectionService(self.model_loader)
        self.recognition_service = RecognitionService(self.model_loader, self.qdrant_client)
        
        # Initialize Access Control services
        logger.info("Step 5: Initializing Access Control services...")
        
        # Initialize MySQL repository (optional)
        self.mysql_repo = MySQLRepository(
            host=getattr(settings, 'MYSQL_HOST', None),
            port=getattr(settings, 'MYSQL_PORT', None),
            database=getattr(settings, 'MYSQL_DATABASE', None),
            user=getattr(settings, 'MYSQL_USER', None),
            password=getattr(settings, 'MYSQL_PASSWORD', None)
        )
        self.mysql_repo.initialize()
        
        # Initialize access control service
        self.access_control_service = AccessControlService(self.mysql_repo)
        
        # Initialize door service
        self.door_service = DoorService(
            unlock_duration_seconds=getattr(settings, 'DOOR_UNLOCK_DURATION', 5.0)
        )
        
        # Initialize cooldown cache
        self.cache_service = CacheService(
            cooldown_seconds=getattr(settings, 'FACE_COOLDOWN_DURATION', 10)
        )
        
        logger.info("Access Control services initialized")
        
        logger.info("=" * 60)
        logger.info("System initialized successfully!")
        active_cameras = self.camera_registry.get_all_camera_indices()
        logger.info(f"Multi-camera mode: {len(active_cameras)} camera(s) ready: {active_cameras}")
        logger.info("Access Control: Enabled")
        logger.info("=" * 60)
        return True
    
    def process_frame(self, frame) -> bool:
        """
        Process a single frame: detect face, generate embedding, search for match.
        
        Note: This method is kept for backward compatibility but is not used in
        multi-camera mode. Camera workers handle frame processing.
        
        Args:
            frame: Input frame (BGR format)
            
        Returns:
            True if processing successful, False otherwise
        """
        try:
            # Process only largest face
            face_data = self.detection_service.detect_largest_face(frame)
            
            if face_data is None:
                self.current_match_info = None
                return False
            
            self.faces_detected += 1
            bbox = face_data['bbox']
            score = face_data['det_score']
            
            # Generate embedding (template function)
            embedding = self.recognition_service.generate_embedding_from_bbox(
                frame, face_data['bbox']
            )
            
            if embedding is None:
                logger.warning("Failed to generate embedding")
                self.current_match_info = None
                return False
            
            # Search for matching face in database
            is_known, match_info = self.recognition_service.search_face(embedding)
            
            self.current_match_info = match_info
            
            if is_known and match_info:
                # Known face detected
                self.faces_known += 1
                similarity_score = match_info.get('score', 0.0)
                match_id = match_info.get('id', 'unknown')
                
                logger.info(
                    f"[KNOWN] Face #{self.faces_detected} | "
                    f"Match ID: {match_id[:8]}... | "
                    f"Similarity: {similarity_score:.3f} | "
                    f"Det Score: {score:.3f} | "
                    f"Frame: {self.frame_count}"
                )
                
                # Draw bounding box with "KNOWN" label
                if settings.ENABLE_GUI and cv2 is not None:
                    try:
                        label = f"KNOWN ({similarity_score:.2f})"
                        draw_face_bbox(frame, face_data['bbox'], label=label, color=(0, 255, 0))
                    except Exception as e:
                        logger.warning(f"GUI display failed: {e}")
            else:
                # Unknown face detected
                self.faces_unknown += 1
                
                logger.info(
                    f"[UNKNOWN] Face #{self.faces_detected} | "
                    f"Det Score: {score:.3f} | "
                    f"Frame: {self.frame_count}"
                )
                
                # Draw bounding box with "UNKNOWN" label
                if settings.ENABLE_GUI and cv2 is not None:
                    try:
                        label = "UNKNOWN"
                        draw_face_bbox(frame, face_data['bbox'], label=label, color=(0, 0, 255))
                    except Exception as e:
                        logger.warning(f"GUI display failed: {e}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            self.current_match_info = None
            return False
    
    def run(self):
        """Main processing loop."""
        self._run_multi_camera()
    
    def _start_multi_camera_workers(self):
        """Start multi-camera workers - non-blocking."""
        logger.info("Starting multi-camera workers...")
        logger.info(f"Active cameras: {self.camera_registry.get_all_camera_indices()}")
        logger.info(f"Frame skip: {settings.FRAME_SKIP} (process every {settings.FRAME_SKIP}th frame)")
        logger.info("-" * 60)
        
        # Define frame callback
        def frame_callback(frame, camera_index, result):
            """Callback to receive frames and results from workers."""
            self.camera_frames[camera_index] = frame
            self.camera_results[camera_index] = result
        
        # Create shared face memory for all workers
        from src.services.face_memory import FaceMemory
        shared_face_memory = FaceMemory()
        logger.info(f"Face memory enabled: {settings.FACE_MEMORY_DURATION}s ({settings.FACE_MEMORY_DURATION // 60} minutes)")
        
        # Create and start workers for each camera
        for cam_idx, camera_service in self.camera_registry.get_all_cameras().items():
            worker = CameraWorker(
                camera_index=cam_idx,
                camera_service=camera_service,
                detection_service=self.detection_service,
                recognition_service=self.recognition_service,
                frame_callback=frame_callback,
                face_memory=shared_face_memory  # Shared memory across cameras
            )
            self.camera_workers[cam_idx] = worker
            worker.start()
        
        logger.info(f"Started {len(self.camera_workers)} camera worker(s)")
        
        # Start monitoring thread (for console mode or stats updates)
        if not settings.ENABLE_GUI:
            monitor_thread = threading.Thread(target=self._monitor_workers, daemon=True)
            monitor_thread.start()
    
    def _monitor_workers(self):
        """Monitor workers and update statistics (for console mode)."""
        try:
            while self.running:
                # Collect statistics from all workers
                total_frames = 0
                total_faces = 0
                total_known = 0
                total_unknown = 0
                
                for cam_idx, worker in self.camera_workers.items():
                    stats = worker.get_stats()
                    total_frames += stats['frame_count']
                    total_faces += stats['faces_detected']
                    total_known += stats['faces_known']
                    total_unknown += stats['faces_unknown']
                
                self.frame_count = total_frames
                self.faces_detected = total_faces
                self.faces_known = total_known
                self.faces_unknown = total_unknown
                
                # Show progress every 5 seconds
                time.sleep(5)
                logger.info(
                    f"Status | Frames: {total_frames} | "
                    f"Faces: {total_faces} | "
                    f"Known: {total_known} | "
                    f"Unknown: {total_unknown}"
                )
                
        except Exception as e:
            logger.error(f"Error in worker monitor: {e}")
    
    def _run_multi_camera(self):
        """Run multi-camera mode - for console mode only."""
        logger.info("Starting face detection and recognition pipeline (Multi-Camera)...")
        logger.info("GUI mode: " + ("ENABLED" if settings.ENABLE_GUI else "DISABLED"))
        logger.info("Press Ctrl+C to stop")
        logger.info("-" * 60)
        
        self.running = True
        self._start_multi_camera_workers()
        
        try:
            # Monitor workers (blocking for console mode)
            self._monitor_workers()
        except KeyboardInterrupt:
            logger.info("\nInterrupted by user")
        except Exception as e:
            logger.error(f"Error in multi-camera loop: {e}")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Cleanup all resources."""
        logger.info("Cleaning up resources...")
        
        # Stop all camera workers
        if self.camera_workers:
            for cam_idx, worker in self.camera_workers.items():
                worker.stop()
            self.camera_workers.clear()
        
        # Release cameras
        if self.camera_registry:
            self.camera_registry.cleanup_all()
        
        if self.model_loader:
            self.model_loader.cleanup()
        
        if self.qdrant_client:
            self.qdrant_client.cleanup()
        
        if settings.ENABLE_GUI and cv2 is not None:
            cv2.destroyAllWindows()
        
        logger.info("=" * 60)
        logger.info("Session Summary:")
        logger.info(f"  Mode: Multi-Camera")
        logger.info(f"  Total frames processed: {self.frame_count}")
        logger.info(f"  Faces detected: {self.faces_detected}")
        logger.info(f"  Known faces: {self.faces_known}")
        logger.info(f"  Unknown faces: {self.faces_unknown}")
        if self.camera_workers:
            logger.info("  Per-camera statistics:")
            for cam_idx, worker in self.camera_workers.items():
                stats = worker.get_stats()
                logger.info(f"    Camera {cam_idx}: {stats['frame_count']} frames, "
                          f"{stats['faces_detected']} faces, "
                          f"{stats['faces_known']} known, "
                          f"{stats['faces_unknown']} unknown")
        logger.info("=" * 60)
    
    def stop(self):
        """Stop the system."""
        self.running = False


class FaceRecognitionGUI:
    """GUI application for face recognition system."""
    
    def __init__(self, root, system):
        """Initialize the GUI application."""
        self.root = root
        self.system = system
        self.root.title(f"Face Recognition System - Access Control")
        
        # Adjust window size for multi-camera
        num_cameras = len(system.camera_registry.get_all_cameras()) if system.camera_registry else 1
        width = min(1600, 400 * num_cameras + 400)
        height = 900
        self.root.geometry(f"{width}x{height}")
        
        # GUI components
        self.video_label = None
        self.video_labels = {}  # For multi-camera
        self.log_text = None
        self.stats_frame = None
        self.stats_labels = {}
        
        # Thread for video processing
        self.video_thread = None
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the user interface."""
        # Main container
        main_container = ttk.Frame(self.root, padding="10")
        main_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_container.columnconfigure(0, weight=1)
        main_container.columnconfigure(1, weight=1)
        main_container.rowconfigure(0, weight=2)
        main_container.rowconfigure(1, weight=1)
        
        # Video panel: Multi-camera grid layout
        video_frame = ttk.LabelFrame(main_container, text="Video Feeds (Multi-Camera)", padding="5")
        video_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # Create grid for multiple cameras
        self.video_labels = {}
        num_cameras = len(self.system.camera_registry.get_all_cameras()) if self.system.camera_registry else 1
        
        # Determine grid dimensions
        if num_cameras == 1:
            rows, cols = 1, 1
        elif num_cameras == 2:
            rows, cols = 1, 2
        elif num_cameras <= 4:
            rows, cols = 2, 2
        else:
            rows, cols = 2, 3  # Max 6 cameras in 2x3 grid
        
        for i in range(num_cameras):
            cam_idx = list(self.system.camera_registry.get_all_cameras().keys())[i] if self.system.camera_registry else 0
            row = i // cols
            col = i % cols
            
            label = tk.Label(video_frame, bg="black", text=f"Camera {cam_idx}...")
            label.grid(row=row, column=col, padx=5, pady=5, sticky=(tk.W, tk.E, tk.N, tk.S))
            video_frame.columnconfigure(col, weight=1)
            video_frame.rowconfigure(row, weight=1)
            self.video_labels[cam_idx] = label
        
        # For backward compatibility with single camera code
        if num_cameras == 1:
            self.video_label = list(self.video_labels.values())[0]
        else:
            self.video_label = None
        
        # Right panel: Statistics and controls
        right_panel = ttk.Frame(main_container)
        right_panel.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5)
        
        # Statistics frame
        self.stats_frame = ttk.LabelFrame(right_panel, text="Statistics", padding="10")
        self.stats_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        stats_info = [
            ("Status", "status", "Not started"),
            ("Frames Processed", "frame_count", "0"),
            ("Faces Detected", "faces_detected", "0"),
            ("Known Faces", "faces_known", "0"),
            ("Unknown Faces", "faces_unknown", "0"),
            ("Similarity Score", "similarity_score", "N/A"),
            ("Frame Rate", "fps", "N/A"),
        ]
        
        for label_text, key, default_value in stats_info:
            frame = ttk.Frame(self.stats_frame)
            frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(frame, text=f"{label_text}:", width=20, anchor=tk.W).pack(side=tk.LEFT)
            value_label = ttk.Label(frame, text=default_value, font=("Arial", 10, "bold"))
            value_label.pack(side=tk.LEFT, padx=5)
            self.stats_labels[key] = value_label
        
        # Control buttons
        control_frame = ttk.LabelFrame(right_panel, text="Controls", padding="10")
        control_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(control_frame, text="Stop", command=self.stop_detection).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Clear Logs", command=self.clear_logs).pack(side=tk.LEFT, padx=5)
        
        # Log frame
        log_frame = ttk.LabelFrame(main_container, text="Activity Log", padding="5")
        log_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, width=50, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Handle window closing
        self.root.protocol("WM_DELETE_WINDOW", lambda: self.on_closing())
        
        self.log("GUI initialized. Starting face detection...")
        
    def log(self, message):
        """Add message to log text widget."""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        logger.info(message)
        
    def clear_logs(self):
        """Clear the log text widget."""
        self.log_text.delete(1.0, tk.END)
        
    def update_stats(self):
        """Update statistics display."""
        if self.system.running:
            self.stats_labels["status"].config(text="Running", foreground="green")
        else:
            self.stats_labels["status"].config(text="Stopped", foreground="red")
            
        self.stats_labels["frame_count"].config(text=str(self.system.frame_count))
        self.stats_labels["faces_detected"].config(text=str(self.system.faces_detected))
        self.stats_labels["faces_known"].config(text=str(self.system.faces_known))
        self.stats_labels["faces_unknown"].config(text=str(self.system.faces_unknown))
        
        # Update similarity score if match found
        if self.system.current_match_info:
            score = self.system.current_match_info.get('score', 0.0)
            self.stats_labels["similarity_score"].config(text=f"{score:.3f}")
        else:
            self.stats_labels["similarity_score"].config(text="N/A")
    
    def video_loop(self):
        """Main video processing loop (runs in separate thread)."""
        fps_counters = {}
        fps_times = {}
        last_stats_update = 0
        stats_update_interval = 0.2  # Update stats every 200ms instead of every frame
        
        while self.system.running:
            try:
                current_time = time.time()
                # Multi-camera mode - display frames from all cameras
                for cam_idx in list(self.system.camera_frames.keys()):
                    if cam_idx in self.system.camera_frames:
                        result = self.system.camera_results.get(cam_idx, {})
                        # Use processed_frame (with bounding boxes) if available, otherwise raw frame
                        processed_frame = result.get('processed_frame')
                        if processed_frame is not None:
                            frame = processed_frame
                        else:
                            frame = self.system.camera_frames[cam_idx]
                        
                        # Update display for this camera (avoid copy if possible, use reference)
                        # Only copy if we need to modify it
                        self.root.after(0, lambda f=frame, c=cam_idx: self.update_video_display_multi(f, c))
                        
                        # Update logs if face detected (less frequently to reduce overhead)
                        if result.get('face_detected') and (cam_idx not in fps_counters or fps_counters[cam_idx] % 10 == 0):
                            is_known = result.get('is_known', False)
                            match_info = result.get('match_info')
                            
                            if is_known and match_info:
                                similarity = match_info.get('score', 0.0)
                                self.root.after(0, lambda c=cam_idx, s=similarity: 
                                               self.log(f"Camera {c}: KNOWN | Similarity: {s:.3f}"))
                            else:
                                self.root.after(0, lambda c=cam_idx: 
                                               self.log(f"Camera {c}: UNKNOWN"))
                        
                        # Calculate FPS per camera
                        if cam_idx not in fps_counters:
                            fps_counters[cam_idx] = 0
                            fps_times[cam_idx] = current_time
                        
                        fps_counters[cam_idx] += 1
                        if current_time - fps_times[cam_idx] >= 1.0:
                            fps = fps_counters[cam_idx] / (current_time - fps_times[cam_idx])
                            self.root.after(0, lambda c=cam_idx, f=fps: 
                                           self._update_camera_fps(c, f))
                            fps_counters[cam_idx] = 0
                            fps_times[cam_idx] = current_time
                
                # Update stats less frequently to reduce GUI overhead
                if current_time - last_stats_update >= stats_update_interval:
                    self.root.after(0, self._update_stats_from_workers)
                    last_stats_update = current_time
                
                # Control loop rate based on TARGET_FPS setting
                sleep_time = 1.0 / settings.TARGET_FPS if settings.TARGET_FPS > 0 else 0.033
                time.sleep(sleep_time)
                
            except Exception as e:
                logger.error(f"Error in video loop: {e}")
                time.sleep(0.1)
    
    def update_video_display(self, frame, camera_index=0):
        """Update the video display in the GUI (single camera)."""
        if self.video_label is None:
            return
        
        self._update_frame_display(frame, self.video_label)
    
    def update_video_display_multi(self, frame, camera_index):
        """Update video display for a specific camera (multi-camera mode)."""
        if camera_index not in self.video_labels:
            return
        
        label = self.video_labels[camera_index]
        self._update_frame_display(frame, label, camera_index)
    
    def _update_frame_display(self, frame, label, camera_index=None):
        """Internal method to update frame display."""
        try:
            if not CV2_AVAILABLE or frame is None:
                return
            
            # Use fixed size for faster processing (avoid dynamic resizing)
            # This is faster than calculating label size every time
            target_width, target_height = 320, 240
            
            # Only resize if frame is different size (optimization)
            h, w = frame.shape[:2]
            if w != target_width or h != target_height:
                frame_resized = cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_LINEAR)
            else:
                frame_resized = frame
            
            # Convert BGR to RGB (in-place operation when possible)
            frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            
            # Convert to PIL Image
            img = Image.fromarray(frame_rgb)
            img_tk = ImageTk.PhotoImage(image=img)
            
            # Update label
            label.config(image=img_tk, text="")
            label.image = img_tk  # Keep a reference
                
        except Exception as e:
            logger.error(f"Error updating video display: {e}")
    
    def _update_camera_fps(self, camera_index, fps):
        """Update FPS display for specific camera (multi-camera mode)."""
        # For now, update main FPS (can be extended to show per-camera FPS)
        if self.stats_labels and "fps" in self.stats_labels:
            self.stats_labels["fps"].config(text=f"{fps:.1f} FPS (Cam {camera_index})")
    
    def _update_stats_from_workers(self):
        """Update statistics from worker threads (multi-camera mode)."""
        # Aggregate statistics from all workers
        total_frames = 0
        total_faces = 0
        total_known = 0
        total_unknown = 0
        
        for cam_idx, worker in self.system.camera_workers.items():
            stats = worker.get_stats()
            total_frames += stats['frame_count']
            total_faces += stats['faces_detected']
            total_known += stats['faces_known']
            total_unknown += stats['faces_unknown']
        
        self.system.frame_count = total_frames
        self.system.faces_detected = total_faces
        self.system.faces_known = total_known
        self.system.faces_unknown = total_unknown
        
        self.update_stats()
    
    def stop_detection(self):
        """Stop face detection."""
        self.log("Stopping face detection...")
        self.system.stop()
        self.log("Face detection stopped.")
    
    def on_closing(self):
        """Handle window closing."""
        self.log("Closing application...")
        self.system.stop()
        self.system.cleanup()
        self.root.destroy()


def main():
    """Main entry point."""
    system = FaceRecognitionSystem()
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger.info("Shutdown signal received")
        system.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Initialize system
    if not system.initialize():
        logger.error("Failed to initialize system. Exiting.")
        return 1
    
    # Check if GUI is available and enabled
    if TKINTER_AVAILABLE and CV2_AVAILABLE:
        # Run with GUI
        root = tk.Tk()
        gui = FaceRecognitionGUI(root, system)
        
        # Start detection
        system.running = True
        
        # Start multi-camera workers in background thread
        system._start_multi_camera_workers()
        gui.video_thread = threading.Thread(target=gui.video_loop, daemon=True)
        gui.video_thread.start()
        
        # Run GUI main loop
        try:
            root.mainloop()
        except KeyboardInterrupt:
            system.stop()
            system.cleanup()
    else:
        # Run without GUI (console mode)
        logger.info("GUI not available. Running in console mode.")
        try:
            system.run()
        except Exception as e:
            logger.error(f"Fatal error: {e}")
            return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
