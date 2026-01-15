Face Identification & Access Control System

Implementation Instructions

1. Project Entry Point

The single entry point of the system is:

face_model_main.py


This file is responsible for:

Bootstrapping models

Initializing services

Starting camera pipelines

Managing lifecycle (start / stop)

All other modules are imported and orchestrated from here.

2. Folder Structure Overview
Root/
├── face_model_main.py          # Project entry point
├── instruction.md              # This file
└── src/
    ├── config/
    │   └── settings.py         # Global configuration (paths, thresholds)
    ├── services/
    │   ├── camera_service.py   # Camera stream management
    │   ├── detection_service.py# Face detection
    │   ├── recognition_service.py # Face embedding + search
    │   ├── camera_registry.py  # Multi-camera registry
    │   ├── camera_worker.py    # Per-camera worker threads
    │   ├── face_memory.py      # Face memory cache (5 min)
    │   ├── access_control_service.py # Allow / deny logic
    │   ├── door_service.py     # Door / relay trigger
    │   ├── cache_service.py    # Face cooldown & throttling
    │   └── liveness_service.py # (Phase 4 – future)
    ├── face_model/
    │   ├── insightface_loader.py
    │   └── models/             # Downloaded pretrained models
    ├── database/
    │   ├── qdrant_client.py    # Vector DB client
    │   └── mysql_repo.py       # User & access data (custom)
    ├── utils/
    │   ├── image_utils.py
    │   └── throttling.py
    └── schemas/
        └── access_log.py

3. Downloading Pretrained Face Models
Recommended Model

Use InsightFace – ArcFace (balanced accuracy & speed).

Steps

Create directory:

src/face_model/models/


Download InsightFace model manually or via script:

https://github.com/deepinsight/insightface


Place model files inside:

src/face_model/models/arcface/


Load model in:

src/face_model/insightface_loader.py

4. System Architecture: Face Recognition & Access Control

The system is a unified face recognition and access control solution that incorporates:
- Multi-camera parallel processing
- Face detection and recognition
- Access control decisions (ALLOW/DENY)
- Door unlock triggers
- Access logging

System Features

Multi-Camera Support:
- Support for multiple cameras simultaneously (parallel processing)
- One worker thread per camera
- Shared model instances (read-only, thread-safe)
- Automatic camera discovery or manual configuration

Face Detection & Recognition:
- Face detection using InsightFace
- Embedding generation (512-dim ArcFace)
- Vector search in Qdrant database
- Classification as "known" or "unknown"

Face Memory Cache:
- Recognized faces cached for 5 minutes (configurable)
- Reduces redundant embedding generation and database searches
- Shared across all cameras
- Automatic expiration and cleanup

Access Control:
- Access decisions (ALLOW/DENY) based on similarity score and user status
- Non-blocking, asynchronous door unlock trigger
- Face cooldown cache to prevent repeated processing (10 seconds)
- Access logging with camera ID, timestamp, user ID, similarity score, and decision
- MySQL repository for user status validation (active/blocked)

Performance Optimizations:
- Frame skipping (process every Nth frame, default: 3)
- Process only largest face per frame
- Face memory cache (5 minutes)
- Face cooldown cache (10 seconds)
- Recognition throttling (optional)
- Async door control and logging

Execution Flow
Camera(s) → Frame → Detection → Embedding → Search → Access Decision → Door Control → Logging

Implementation Status: ✅ COMPLETE

All system components have been implemented:

- ✅ src/config/settings.py - Configuration management
- ✅ src/face_model/insightface_loader.py - InsightFace model loader
- ✅ src/services/camera_service.py - Camera stream management
- ✅ src/services/camera_registry.py - Camera registry management
- ✅ src/services/camera_worker.py - Per-camera worker threads
- ✅ src/services/detection_service.py - Face detection service
- ✅ src/services/recognition_service.py - Embedding generation service
- ✅ src/services/face_memory.py - Face memory cache (5 minutes)
- ✅ src/services/access_control_service.py - Access control logic (ALLOW/DENY)
- ✅ src/services/door_service.py - Async door unlock trigger
- ✅ src/services/cache_service.py - Face cooldown cache (10 seconds)
- ✅ src/database/qdrant_client.py - Vector database client (Qdrant)
- ✅ src/database/mysql_repo.py - User status validation (active/blocked)
- ✅ src/schemas/access_log.py - Access log schema
- ✅ src/utils/image_utils.py - Image processing utilities
- ✅ src/utils/throttling.py - Recognition throttling utility
- ✅ face_model_main.py - System entry point

To run the system:
1. Ensure InsightFace model is downloaded (run: python download_model.py)
2. Start Qdrant server (or configure QDRANT_HOST in settings)
3. (Optional) Configure MySQL database settings for user status validation
4. Configure camera indices in settings.py (CAMERA_INDICES = [0, 1, 2] or leave empty for auto-discovery)
5. Run: python face_model_main.py

The system will:
- Discover available cameras automatically (or use configured list)
- Start one worker thread per camera
- Process all cameras in parallel
- Detect faces in frames (processing every 3rd frame by default)
- Generate embeddings for detected faces
- Search for matching faces in Qdrant vector database
- Classify faces as "KNOWN" (match found) or "UNKNOWN" (no match)
- Make access control decisions (ALLOW/DENY) based on similarity score and user status
- Trigger door unlock (if ALLOW, async, non-blocking)
- Log all access attempts (async, non-blocking)
- Display all camera feeds in GUI (grid layout) with bounding boxes
- Show statistics aggregated across all cameras
- Remember recognized faces for 5 minutes (reduces redundant processing)

Configuration Settings:
- CAMERA_INDICES: List of camera indices [0, 1, 2, ...] or empty for auto-discovery
- FACE_MEMORY_DURATION: Face memory cache duration in seconds (default: 300 = 5 minutes)
- ACCESS_THRESHOLD: Minimum similarity score for access (default: 0.6)
- FACE_COOLDOWN_DURATION: Cooldown period in seconds (default: 10)
- DOOR_UNLOCK_DURATION: How long to keep door unlocked (default: 5.0 seconds)
- FRAME_SKIP: Process every Nth frame (default: 3)
- USE_GPU: Enable GPU acceleration (default: False)
- GPU_ID: GPU device ID (default: 0)

Access Control Logic:
1. Face is detected and recognized
2. Similarity score is compared with ACCESS_THRESHOLD
3. User status is validated (if MySQL repo is configured)
4. Decision is made: ALLOW or DENY
5. Door is unlocked (if ALLOW, async, non-blocking)
6. Access attempt is logged (async, non-blocking)

Note: The system searches existing embeddings but does not automatically store new ones.
A separate function `register_unknown_face()` is available for manually registering unknown faces when needed.

5. GPU Acceleration Configuration

5. GPU Acceleration Configuration

GPU acceleration can significantly improve performance for face detection and recognition operations.

To enable GPU acceleration:
1. Install GPU-enabled ONNX Runtime:
   ```bash
   pip uninstall onnxruntime
   pip install onnxruntime-gpu
   ```
2. Install CUDA Toolkit (matching ONNX Runtime requirements)
3. Install cuDNN (NVIDIA's deep learning library)
4. Configure GPU settings in src/config/settings.py:
   - Set USE_GPU = True to enable GPU acceleration
   - Set GPU_ID = 0 to use GPU 0 (or 1, 2, etc. for multi-GPU systems)
5. Run: python face_model_main.py

GPU Configuration Settings:
- USE_GPU: bool = False  # Enable GPU acceleration (requires onnxruntime-gpu and CUDA)
- GPU_ID: int = 0  # GPU device ID (0 = GPU 0, 1 = GPU 1, etc.) - only used if USE_GPU=True

GPU-Accelerated Components:
- Face Detection Model (InsightFace detection) - ~5-10x speedup
- Face Embedding/Recognition Model (InsightFace ArcFace) - ~5-8x speedup

CPU-Only Components (no GPU acceleration needed):
- Camera frame capture
- Image preprocessing
- Vector database search (Qdrant)
- Face memory cache
- Cooldown cache
- Access control logic
- Door control
- Access logging
- GUI rendering

Note: When USE_GPU = False, the system uses CPU mode (ctx_id = -1).
When USE_GPU = True, the system uses GPU mode (ctx_id = GPU_ID).

6. System Execution Model

Sequential vs Parallel Execution

Parallel:
- Camera streams (one worker thread per camera)
- Face detection (per camera, independent)
- Event logging (async, non-blocking)
- Door triggers (async, non-blocking)

Sequential (Per Face):
- Embedding extraction
- Vector search
- Access decision

7. Logging & Auditing

Every access attempt logs:
- Camera ID
- Timestamp
- User ID (if known)
- Similarity score
- Decision (ALLOW / DENY)

Logs are async and non-blocking.

8. GUI / Visual Debugging Mode
Purpose

Debug camera feeds

Verify face detection boxes

Validate recognition visually

How to Enable

Add a GUI flag in config

When enabled:

Render frames

Draw bounding boxes

Show name / score

Example Use Cases

Model tuning

Camera alignment

Client demo

GUI should never be enabled in production servers.

10. How to Start the Project
python face_model_main.py


This should:

Load models

Initialize databases

Start camera pipelines

Begin detection & recognition

11. Completed Phases Summary
Phase	Status	Description
Phase 1	✅	Single camera detection & recognition (Complete)
Phase 2	✅	Multi-camera parallel processing (Complete)
Phase 3	✅	Recognition + access control (Complete)
Phase 4	⏳	Anti-spoofing (future)
12. Future Extension (Optional)

Phase 4: Liveness detection

Phase 5: Admin dashboard

Phase 6: Edge deployment

Phase 7: Offline access fallback

Important Design Principle

Detection is frequent. Recognition is controlled.
Access decisions are rare.

This keeps the system fast, scalable, and production-safe.

13. System Requirements & Threading Architecture

For detailed information about:
- Threading architecture and thread counts
- System specifications (CPU, RAM, GPU, Storage)
- Resource usage estimates
- Recommendations for gym management system integration
- Performance targets

See: SYSTEM_REQUIREMENTS.md

Quick Reference:
- Thread Count: 3 + N + O (N = cameras, O = async threads)
- Example: 4 cameras = ~9 threads
- CPU: 8 cores recommended for 4 cameras
- RAM: 16 GB recommended for 4 cameras
- GPU: Optional but recommended for 4+ cameras (4 GB VRAM minimum)