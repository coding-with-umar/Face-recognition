# Face Recognition System - Architecture Documentation

**For System Requirements & Threading Architecture, see:** [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md)

## Overview

This system is a unified face recognition and access control solution that incorporates:
- Multi-camera parallel processing
- Face detection and recognition
- Face memory caching (5 minutes)
- Access control decisions (ALLOW/DENY)
- Door unlock triggers
- Access logging

The system captures video frames from multiple cameras in parallel, detects faces, generates embeddings, searches for matches in the database, classifies faces as "known" or "unknown", makes access control decisions, and triggers door unlock when appropriate. All operations are optimized for performance with frame skipping, face memory caching, and cooldown mechanisms.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│              Phase 1: Face Detection & Recognition               │
└─────────────────────────────────────────────────────────────────┘

┌──────────────┐
│   Camera     │──┐
│  (Hardware)  │  │
└──────────────┘  │
                  │
                  ▼
         ┌────────────────┐
         │ Camera Service │
         │  (OpenCV)      │
         └────────────────┘
                  │
                  │ Frames (BGR)
                  ▼
         ┌────────────────┐
         │ Frame Processor│
         │ (Skip every 3rd)│
         └────────────────┘
                  │
                  ▼
         ┌────────────────┐
         │ Detection      │
         │ Service        │
         └────────────────┘
                  │
                  │ Face Data
                  │ (BBox, Score)
                  ▼
         ┌────────────────┐
         │ Recognition    │
         │ Service        │
         │ - Generate     │
         │ - Search       │
         └────────────────┘
                  │
                  │ Embedding (512-dim)
                  ▼
         ┌────────────────┐
         │ Qdrant Client  │
         │ (Vector DB)    │
         │ - Search       │
         └────────────────┘
                  │
                  │ Match Result
                  ▼
         ┌────────────────┐
         │ Classification │
         │ Known/Unknown  │
         └────────────────┘
                  │
                  │ Display Result
                  ▼
         ┌────────────────┐
         │ GUI/Console    │
         │ (Green=Known)  │
         │ (Red=Unknown)  │
         └────────────────┘
```

## Component Architecture

### 1. Entry Point
```
face_model_main.py
├── FaceRecognitionSystem (Core Logic)
│   ├── initialize()
│   ├── process_frame()
│   ├── run()
│   └── cleanup()
└── FaceRecognitionGUI (GUI Interface - Optional)
    ├── setup_ui()
    ├── video_loop()
    └── update_stats()
```

### 2. Model Layer
```
src/face_model/
└── insightface_loader.py
    └── InsightFaceLoader
        ├── initialize()      # Load ArcFace model
        ├── detect_faces()    # Detect all faces
        ├── get_largest_face()# Get largest face (Phase 1)
        └── get_embedding()   # Generate 512-dim embedding
```

### 3. Service Layer
```
src/services/
├── camera_service.py
│   └── CameraService
│       ├── open()           # Open camera stream
│       ├── read_frame()     # Capture frame
│       └── release()        # Release camera
│
├── detection_service.py
│   └── DetectionService
│       ├── detect_faces()       # Detect all faces
│       └── detect_largest_face()# Get largest face (Phase 1)
│
└── recognition_service.py
    └── recognition_service.py
    └── RecognitionService
        ├── generate_embedding()        # Template: Generate face embedding
        ├── generate_embedding_from_bbox() # Template: Generate from bbox
        ├── search_face()               # Search for matching face
        └── register_unknown_face()     # Store unknown face (separate, for later use)
```

### 4. Database Layer
```
src/database/
└── qdrant_client.py
    └── QdrantClientWrapper
        ├── initialize()        # Connect to Qdrant
        ├── store_embedding()   # Store embedding vector
        └── search_similar()    # Search (Phase 3)
```

### 5. Utilities
```
src/utils/
└── image_utils.py
    ├── extract_face_crop()     # Crop face from image
    ├── preprocess_face_image() # Preprocess for embedding
    └── draw_face_bbox()        # Draw bounding box (GUI)
```

## Data Flow

### Phase 1 Processing Pipeline

```
┌─────────────┐
│   Camera    │
└──────┬──────┘
       │ Raw Frames (BGR)
       ▼
┌──────────────────────┐
│  Frame Acquisition   │
│  (Camera Service)    │
└──────┬───────────────┘
       │ Frame (640x480)
       ▼
┌──────────────────────┐
│  Frame Skipping      │
│  (Every 3rd frame)   │
└──────┬───────────────┘
       │ Selected Frame
       ▼
┌──────────────────────┐
│  Face Detection      │
│  (InsightFace)       │
│  - Bounding Box      │
│  - Confidence Score  │
│  - Landmarks         │
└──────┬───────────────┘
       │ Face Data
       │ - Largest face only
       ▼
┌──────────────────────┐
│  Face Crop           │
│  (Image Utils)       │
│  - Extract region    │
│  - Add padding       │
└──────┬───────────────┘
       │ Face Image
       ▼
┌──────────────────────┐
│  Embedding Generation│
│  (ArcFace Model)     │
│  - 512-dim vector    │
│  - Normalized        │
└──────┬───────────────┘
       │ Embedding Vector
       ▼
┌──────────────────────┐
│  Vector Search       │
│  (Qdrant)            │
│  - Cosine similarity │
│  - Threshold check   │
│  - Top match         │
└──────┬───────────────┘
       │ Match Result
       ▼
┌──────────────────────┐
│  Classification      │
│  - Match found?      │
│    → KNOWN           │
│  - No match?         │
│    → UNKNOWN         │
└──────┬───────────────┘
       │ Classification
       ▼
┌──────────────────────┐
│  Display Result      │
│  - GUI: Green/Red    │
│  - Console: Log      │
└──────────────────────┘

Note: Embedding storage is available via register_unknown_face()
but is not used automatically in Phase 1
```

## Sequence Diagram

```
Camera → CameraService → DetectionService → RecognitionService → QdrantClient
   │           │               │                    │                    │
   │           │               │                    │                    │
   │◄── open()─│               │                    │                    │
   │           │               │                    │                    │
   │───frame──►│               │                    │                    │
   │           │               │                    │                    │
   │           │───frame──────►│                    │                    │
   │           │               │                    │                    │
   │           │               │──detect_largest()─►│                    │
   │           │               │                    │                    │
   │           │               │◄──face_data────────│                    │
   │           │               │                    │                    │
   │           │               │──face_data────────►│                    │
   │           │               │                    │                    │
   │           │               │                    │──generate()───────►│
   │           │               │                    │                    │
   │           │               │                    │◄──embedding────────│
   │           │               │                    │                    │
   │           │               │                    │──store()──────────►│
   │           │               │                    │                    │
   │           │               │                    │                    │◄─stored─│
```

## System Components

### 1. Configuration (`src/config/settings.py`)
```python
- Camera settings (index, resolution, frame skip)
- Detection thresholds (confidence, min/max face size)
- Model settings (ArcFace, detection size)
- Qdrant connection (host, port, collection)
- Recognition settings (similarity threshold, search limit)
- Processing options (largest face only, GUI enable)
```

### 2. Model Loading (`src/face_model/insightface_loader.py`)
```
InsightFace ArcFace Model (buffalo_l)
├── Detection Model (det_10g.onnx)
├── Recognition Model (w600k_r50.onnx)
├── Landmark Model (1k3d68.onnx, 2d106det.onnx)
└── Attribute Model (genderage.onnx)
```

### 3. Processing Pipeline

#### Frame Processing Loop
```
1. Capture frame from camera
2. Skip frames (every 3rd frame - optimization)
3. Detect largest face
4. Extract face crop
5. Generate embedding (512-dim) [Template function]
6. Search for match in Qdrant database
7. Classify as "KNOWN" or "UNKNOWN"
8. Display result (Green box = Known, Red box = Unknown)
9. Update GUI/Console with statistics
10. Repeat

Note: Embeddings are NOT automatically stored.
Use register_unknown_face() function separately to store new faces.
```

### 4. Optimization Strategies (Phase 1)

```
┌─────────────────────────────────────┐
│  Phase 1 Optimizations              │
├─────────────────────────────────────┤
│  ✓ Frame Skipping (every 3rd)      │
│  ✓ Largest Face Only               │
│  ✓ Single Camera                    │
│  ✓ Embedding Search (Known/Unknown) │
│  ✓ Sequential Processing            │
│  ✓ Template Embedding Functions     │
│  ✓ Separate Registration Function   │
└─────────────────────────────────────┘
```

## GUI Architecture (Optional)

```
┌─────────────────────────────────────────────┐
│         Face Recognition GUI                │
├─────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌─────────────────┐ │
│  │                  │  │   Statistics    │ │
│  │                  │  │  - Status       │ │
│  │   Video Feed     │  │  - Frames       │ │
│  │   (with boxes)   │  │  - Faces        │ │
│  │                  │  │  - Embeddings   │ │
│  │                  │  │  - Score        │ │
│  │                  │  │  - FPS          │ │
│  └──────────────────┘  │                 │ │
│                        │   Controls      │ │
│                        │   - Stop        │ │
│                        │   - Clear       │ │
│                        └─────────────────┘ │
│  ┌──────────────────────────────────────┐  │
│  │         Activity Log                 │  │
│  │  - Detection events                  │  │
│  │  - Storage confirmations             │  │
│  │  - System messages                   │  │
│  └──────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

## Data Structures

### Face Detection Output
```python
{
    'bbox': [x1, y1, x2, y2],      # Bounding box coordinates
    'landmark': [...],              # Face landmarks (optional)
    'embedding': [512-dim array],   # Normalized embedding vector
    'det_score': 0.95,              # Detection confidence (0-1)
    'face_object': InsightFace object
}
```

### Embedding Metadata (Stored in Qdrant)
```python
{
    'camera_id': 0,
    'frame_count': 123,
    'det_score': 0.923,
    'bbox': [120, 80, 320, 280],
    'timestamp': '2026-01-14T23:56:58'
}
```

### Vector Database Schema
```
Collection: face_embeddings
├── Vector: 512-dim float array (normalized)
├── Distance Metric: Cosine Similarity
└── Metadata:
    ├── camera_id
    ├── frame_count
    ├── det_score
    ├── bbox
    └── timestamp
```

## Technology Stack

```
┌─────────────────────────────────────┐
│  Technology Stack                   │
├─────────────────────────────────────┤
│  Language:     Python 3.10+         │
│  Framework:    InsightFace          │
│  Models:       ArcFace (buffalo_l)  │
│  Computer      OpenCV (cv2)         │
│    Vision:                           │
│  Vector DB:    Qdrant               │
│  GUI:          tkinter + PIL        │
│  Runtime:      ONNX Runtime (CPU)   │
└─────────────────────────────────────┘
```

## File Structure

```
face_recognition/
├── face_model_main.py          # Entry point (GUI + Core)
├── src/
│   ├── config/
│   │   └── settings.py         # Configuration
│   ├── face_model/
│   │   ├── insightface_loader.py
│   │   └── models/
│   │       └── buffalo_l/      # ArcFace models
│   ├── services/
│   │   ├── camera_service.py
│   │   ├── detection_service.py
│   │   └── recognition_service.py
│   ├── database/
│   │   └── qdrant_client.py
│   └── utils/
│       └── image_utils.py
└── logs/
    └── face_recognition.log
```

## Execution Flow

### Initialization Phase
```
1. Load InsightFace model (buffalo_l)
   └── Initialize ONNX runtime
   └── Load detection, recognition, landmark models

2. Open camera stream
   └── Configure resolution (640x480)
   └── Set frame properties

3. Initialize services
   └── DetectionService (with model)
   └── RecognitionService (with model)

4. Connect to Qdrant
   └── Create collection if not exists
   └── Configure vector schema (512-dim, cosine)

5. Start GUI (if available)
   └── Create tkinter window
   └── Initialize video display
   └── Start video processing thread
```

### Processing Phase
```
Loop (until stopped):
    1. Read frame from camera
    2. Increment frame counter
    3. If frame_counter % FRAME_SKIP == 0:
        a. Detect largest face
        b. If face detected:
           - Extract face crop
           - Generate embedding
           - Store in Qdrant
           - Update GUI
        c. Update statistics
    4. Display frame in GUI (if enabled)
    5. Small delay (0.01s)
```

### Cleanup Phase
```
1. Stop video processing thread
2. Release camera
3. Cleanup model resources
4. Close Qdrant connection
5. Destroy GUI windows
6. Log session summary
```

## Performance Characteristics

### Phase 1 Optimizations
- **Frame Skipping**: Process every 3rd frame → ~33% CPU reduction
- **Largest Face Only**: Process 1 face instead of multiple → Faster processing
- **Single Camera**: No parallel overhead → Simpler architecture
- **No Recognition**: Skip similarity search → Lower latency

### Expected Performance
```
Camera FPS:        30 FPS
Processing FPS:    ~10 FPS (every 3rd frame)
Detection Time:    ~50-100ms per frame
Embedding Time:    ~20-30ms per face
Search Time:       ~5-15ms per query
Total Latency:     ~75-145ms per face
```

### Recognition Accuracy
```
Similarity Threshold:  0.6 (configurable)
Search Limit:          1 (top match)
Distance Metric:       Cosine Similarity
Normalized Embeddings: Yes (512-dim ArcFace)
```

## Features (Phase 1)

```
┌─────────────────────────────────────┐
│  Phase 1 Features                   │
├─────────────────────────────────────┤
│  ✓ Face detection                   │
│  ✓ Embedding generation (template)  │
│  ✓ Vector search (Known/Unknown)    │
│  ✓ Visual classification (GUI)      │
│  ✓ Registration function (available)│
├─────────────────────────────────────┤
│  Phase 1 Limitations                │
├─────────────────────────────────────┤
│  ⚠ Single camera only              │
│  ⚠ No access control logic         │
│  ⚠ No user management              │
│  ⚠ No liveness detection           │
│  ⚠ Sequential processing            │
│  ⚠ Manual registration required     │
└─────────────────────────────────────┘
```

## Phase 2: Multi-Camera Architecture

### System Overview
```
┌─────────────────────────────────────────────────────────────────┐
│              Phase 2: Multi-Camera Parallel Processing          │
└─────────────────────────────────────────────────────────────────┘

┌──────────────┐
│   Camera 0   │──┐
└──────────────┘  │
┌──────────────┐  │
│   Camera 1   │──┼─┐
└──────────────┘  │ │
┌──────────────┐  │ │
│   Camera 2   │──┘ │
└──────────────┘    │
                    ▼
         ┌──────────────────────┐
         │  Camera Registry     │
         │  - Discovery         │
         │  - Management        │
         └──────────────────────┘
                    │
        ┌───────────┼───────────┐
        │           │           │
        ▼           ▼           ▼
  ┌─────────┐ ┌─────────┐ ┌─────────┐
  │ Worker  │ │ Worker  │ │ Worker  │
  │Thread 0 │ │Thread 1 │ │Thread 2 │
  └────┬────┘ └────┬────┘ └────┬────┘
       │           │           │
       └───────────┼───────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
        ▼                     ▼
┌──────────────┐      ┌──────────────┐
│  Detection   │      │ Recognition  │
│  Service     │      │  Service     │
│ (Shared)     │      │ (Shared)     │
└──────────────┘      └──────────────┘
        │                     │
        └──────────┬──────────┘
                   │
                   ▼
         ┌──────────────────────┐
         │  Qdrant Client       │
         │  (Shared)            │
         └──────────────────────┘
```

### Component Architecture (Phase 2)

```
src/services/
├── camera_registry.py
│   └── CameraRegistry
│       ├── discover_cameras()      # Auto-discover available cameras
│       ├── register_camera()       # Register camera in registry
│       ├── get_camera()            # Get camera by index
│       └── cleanup_all()           # Release all cameras
│
├── camera_worker.py
│   └── CameraWorker
│       ├── start()                 # Start worker thread
│       ├── stop()                  # Stop worker thread
│       ├── _worker_loop()          # Main processing loop (parallel)
│       ├── _process_frame()        # Process frame (per camera)
│       └── get_stats()             # Get worker statistics
│
└── face_memory.py                  # Phase 2: Face memory cache
    └── FaceMemory
        ├── get()                   # Check if face is in memory
        ├── store()                 # Store recognition result
        ├── cleanup_expired()       # Remove expired entries
        └── get_stats()             # Get cache statistics
```

### Parallel Processing Flow

```
Main Thread                    Worker Threads (Parallel)
     │                                  │
     │── Initialize Models ────────────┼── Shared Model Loader
     │                                  │
     │── Discover Cameras              │
     │                                  │
     │── Create Workers ───────────────┼── Worker 0 (Camera 0)
     │                                  │   └── Frame → Detect → Search
     │                                  │
     │                                  ├── Worker 1 (Camera 1)
     │                                  │   └── Frame → Detect → Search
        │                                  │
        │                                  └── Worker 2 (Camera 2)
        │                                      └── Frame → Detect → Memory Check → Search
        │
        │── Monitor Workers               │
        │── Collect Statistics            │
        │── Update GUI                    │
        │                                  │
        │── Face Memory (Shared) ─────────┼── Cache recognized faces (5 min)
```

### Thread Safety

```
┌─────────────────────────────────────┐
│  Shared Resources (Read-Only)       │
├─────────────────────────────────────┤
│  ✓ Model Loader                     │
│  ✓ Detection Service                │
│  ✓ Recognition Service              │
│  ✓ Qdrant Client                    │
│  ✓ Face Memory Cache (Phase 2)      │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│  Per-Camera Resources               │
├─────────────────────────────────────┤
│  ✓ Camera Service (per worker)      │
│  ✓ Frame Buffer (per worker)        │
│  ✓ Statistics (per worker)          │
│  ✓ Cache Hit Counter (per worker)   │
└─────────────────────────────────────┘
```

### GUI Layout (Phase 2)

```
┌─────────────────────────────────────────────────────┐
│         Multi-Camera GUI (Phase 2)                  │
├─────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐         │
│  │ Camera 0 │  │ Camera 1 │  │ Camera 2 │         │
│  │ (Live)   │  │ (Live)   │  │ (Live)   │         │
│  │          │  │          │  │          │         │
│  └──────────┘  └──────────┘  └──────────┘         │
│  ┌──────────┐  ┌──────────┐                       │
│  │ Camera 3 │  │ Camera 4 │                       │
│  │ (Live)   │  │ (Live)   │                       │
│  └──────────┘  └──────────┘                       │
│  ┌───────────────────────────────────────────────┐ │
│  │  Statistics (Aggregated)                      │ │
│  │  - Total Frames                               │ │
│  │  - Total Faces                                │ │
│  │  - Known/Unknown                              │ │
│  └───────────────────────────────────────────────┘ │
│  ┌───────────────────────────────────────────────┐ │
│  │  Activity Log (All Cameras)                   │ │
│  └───────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

## Phase 2 Enhancements

### Face Memory System
```
Phase 2 includes a face memory cache that remembers recognized faces for 5 minutes:

┌─────────────────────────────────────────────┐
│         Face Memory Architecture            │
├─────────────────────────────────────────────┤
│                                             │
│  Face Detected                              │
│      │                                      │
│      ▼                                      │
│  Generate Embedding                         │
│      │                                      │
│      ▼                                      │
│  Check Face Memory Cache                    │
│      │                                      │
│      ├─── Found? ────────► Use Cached Result (FAST!)
│      │    (age < 5 min)                     │
│      │                                      │
│      └─── Not Found? ─────► Search Database
│           (or expired)                      │
│                  │                          │
│                  ▼                          │
│         Store in Memory (5 min TTL)         │
│                                             │
└─────────────────────────────────────────────┘

Benefits:
- Reduces redundant embedding generation
- Avoids repeated database searches
- Faster recognition for recently seen faces
- Configurable duration (default: 5 minutes)
```

### Phase 2 Configuration
```python
# Phase 2 settings (src/config/settings.py)
ENABLE_MULTI_CAMERA: bool = False
MAX_CAMERAS: int = 4
FACE_MEMORY_DURATION: int = 300  # 5 minutes in seconds
```

## Phase 3: Access Control Architecture

### System Overview
```
┌─────────────────────────────────────────────────────────────────┐
│  Phase 3: Access Control Flow                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Detected Face                                                  │
│      │                                                          │
│      ▼                                                          │
│  Embedding Generation                                           │
│      │                                                          │
│      ▼                                                          │
│  Vector Search (Qdrant)                                         │
│      │                                                          │
│      ▼                                                          │
│  Similarity Score                                               │
│      │                                                          │
│      ▼                                                          │
│  Access Control Decision (ALLOW/DENY)                           │
│      │                                                          │
│      ├─── ALLOW ─────► Door Unlock (Async)                     │
│      │                        │                                 │
│      │                        └─── Access Log (Async)           │
│      │                                                          │
│      └─── DENY ────────► Access Log (Async)                    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Access Control Logic
```
┌─────────────────────────────────────────────────────────────────┐
│  Access Control Decision Flow                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Input: is_known, match_info, similarity_score                  │
│      │                                                          │
│      ▼                                                          │
│  1. Face Known? ────── NO ──────► DENY                         │
│      │ YES                                                        │
│      ▼                                                          │
│  2. Score >= Threshold? ─── NO ────► DENY                      │
│      │ YES                                                        │
│      ▼                                                          │
│  3. User Status (MySQL)                                         │
│      │                                                          │
│      ├─── Blocked ──────► DENY                                  │
│      ├─── Active ───────► ALLOW                                 │
│      └─── Not Found ────► ALLOW (default)                      │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Phase 3 Components

#### Access Control Service
- **File**: `src/services/access_control_service.py`
- **Purpose**: Decides ALLOW/DENY based on similarity score and user status
- **Methods**:
  - `decide_access()`: Returns decision (ALLOW/DENY) and decision info
  - `create_access_log()`: Creates access log entry

#### Door Service
- **File**: `src/services/door_service.py`
- **Purpose**: Non-blocking, asynchronous door unlock trigger
- **Features**:
  - Async unlock in background thread
  - Configurable unlock duration
  - Callback interface for hardware integration

#### Cache Service (Cooldown)
- **File**: `src/services/cache_service.py`
- **Purpose**: Prevents same face from being processed repeatedly (10 seconds)
- **Difference from FaceMemory**:
  - FaceMemory: 5 minutes cache for recognition results
  - CacheService: 10 seconds cooldown for access control decisions

#### MySQL Repository
- **File**: `src/database/mysql_repo.py`
- **Purpose**: User status validation (active/blocked)
- **Methods**:
  - `get_user_status()`: Returns user status
  - `is_user_active()`: Checks if user is active
  - `log_access_attempt()`: Logs access attempts (async)

#### Access Log Schema
- **File**: `src/schemas/access_log.py`
- **Fields**:
  - Camera ID
  - Timestamp
  - User ID (if known)
  - Similarity score
  - Decision (ALLOW/DENY)
  - Is known flag

### Phase 3 Configuration
```python
# Phase 3 settings (src/config/settings.py)
ENABLE_ACCESS_CONTROL: bool = False  # Enable Phase 3
ACCESS_THRESHOLD: float = 0.6  # Minimum similarity score for access
FACE_COOLDOWN_DURATION: int = 10  # Cooldown period in seconds
DOOR_UNLOCK_DURATION: float = 5.0  # Door unlock duration in seconds
RECOGNITION_THROTTLE_FACTOR: int = 3  # Recognition throttling

# MySQL settings (optional)
MYSQL_HOST: str = "localhost"
MYSQL_PORT: int = 3306
MYSQL_DATABASE: str = "face_recognition"
MYSQL_USER: str = "root"
MYSQL_PASSWORD: str = ""
```

### Performance Optimizations (Phase 3)

#### Face Cooldown Cache
- **Duration**: 10 seconds (configurable)
- **Purpose**: Prevents repeated access control processing for same face
- **Implementation**: `CacheService`

#### Recognition Throttling
- **Method**: Uses `FRAME_SKIP` (process every Nth frame)
- **Purpose**: Reduces computational load
- **Implementation**: `RecognitionThrottler` utility (optional)

#### Early Exit
- **Method**: If face not recognized, stop pipeline early
- **Purpose**: Avoids unnecessary processing

### Phase 3 Integration

Phase 3 integrates with Phase 1 and Phase 2:
- **Phase 1**: Access control added to `process_frame()` method
- **Phase 2**: Access control can be added to `CameraWorker._process_frame()` method
- **Shared Services**: Access control, door, cache services are shared

### Phase 3 Features
```
┌─────────────────────────────────────┐
│  Phase 3 Features                   │
├─────────────────────────────────────┤
│  ✓ Access control decisions         │
│  ✓ User status validation           │
│  ✓ Async door unlock                │
│  ✓ Access logging                   │
│  ✓ Face cooldown cache              │
│  ✓ Recognition throttling           │
│  ✓ Non-blocking operations          │
├─────────────────────────────────────┤
│  Phase 3 Limitations                │
├─────────────────────────────────────┤
│  ⚠ MySQL repo uses mock data       │
│  ⚠ Door service uses mock callback │
│  ⚠ Full integration pending        │
└─────────────────────────────────────┘
```

## Future Phases

```
Phase 1 (Complete) → Phase 2 (Complete) → Phase 3 (Complete) → Phase 4
Single Camera      Multi-Cam            Access Control      Liveness
Detection          Parallel             ALLOW/DENY          Anti-Spoof
Recognition        Processing           Door Trigger        Detection
                    + Face Memory        + Logging
                    (5 min cache)        + Cooldown (10s)
```

## Key Design Decisions

1. **Frame Skipping**: Reduces computational load while maintaining detection quality
2. **Largest Face Only**: Focuses on primary subject, faster processing
3. **Normalized Embeddings**: Enables cosine similarity search
4. **Template Functions**: Embedding generation functions designed for reuse
5. **Separate Registration**: Store function kept separate for manual control
6. **Search-First Approach**: Search existing embeddings before considering storage
7. **Modular Services**: Easy to extend for Phase 2/3
8. **Optional GUI**: Works in headless and interactive modes

## Error Handling

```
┌─────────────────────────────────────┐
│  Error Handling Strategy            │
├─────────────────────────────────────┤
│  Camera Failure      → Log & Exit   │
│  Model Load Failure  → Log & Exit   │
│  Qdrant Failure      → Continue     │
│  Detection Failure   → Skip frame   │
│  Embedding Failure   → Skip face    │
│  GUI Failure         → Console mode │
└─────────────────────────────────────┘
```

## Summary

Phase 1 provides a solid foundation for face recognition with:
- ✅ Reliable face detection using InsightFace
- ✅ High-quality embeddings (512-dim ArcFace)
- ✅ Vector search for known/unknown classification
- ✅ Template embedding functions for reuse
- ✅ Separate registration function for manual control
- ✅ Real-time processing with optimizations
- ✅ Visual feedback (Green=Known, Red=Unknown)
- ✅ Extensible architecture for future phases

This architecture sets the stage for Phase 2 (multi-camera support) and Phase 3 (access control and door triggers).

## Template Functions

### Embedding Generation (Reusable)
```python
# Function template for creating face embeddings
recognition_service.generate_embedding(face_image)
recognition_service.generate_embedding_from_bbox(image, bbox)

# These functions can be used for:
# - Searching for known faces
# - Registering unknown faces
# - Similarity comparison
# - Batch processing
```

### Registration Function (Available, Not Auto-Used)
```python
# Separate function for storing unknown faces
recognition_service.register_unknown_face(
    embedding=embedding,
    metadata={
        'camera_id': 0,
        'user_id': 'new_user_123',
        'timestamp': '2026-01-14T...'
    }
)

# This function is kept separate so you can:
# - Manually control when faces are registered
# - Add additional validation before registration
# - Batch register multiple faces
# - Use for admin/registration workflows
```

## Complete System Architecture (Phase 3 Implementation)

### Overview Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                    Complete Face Recognition & Access Control System                │
│                                 (Phase 3 Implementation)                            │
└─────────────────────────────────────────────────────────────────────────────────────┘

┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Camera 0   │     │   Camera 1   │     │   Camera N   │
│  (Hardware)  │     │  (Hardware)  │     │  (Hardware)  │
└──────┬───────┘     └──────┬───────┘     └──────┬───────┘
       │                    │                    │
       │                    │                    │
       └────────────────────┼────────────────────┘
                            │
                            ▼
                  ┌──────────────────────┐
                  │  Camera Registry     │
                  │  - Discovery         │
                  │  - Management        │
                  └──────────────────────┘
                            │
          ┌─────────────────┼─────────────────┐
          │                 │                 │
          ▼                 ▼                 ▼
    ┌──────────┐      ┌──────────┐      ┌──────────┐
    │ Worker   │      │ Worker   │      │ Worker   │
    │Thread 0  │      │Thread 1  │      │Thread N  │
    │(Camera 0)│      │(Camera 1)│      │(Camera N)│
    └────┬─────┘      └────┬─────┘      └────┬─────┘
         │                 │                 │
         │  Frames         │  Frames         │  Frames
         │                 │                 │
         └─────────────────┼─────────────────┘
                           │
                           ▼
                  ┌──────────────────────┐
                  │  Detection Service   │
                  │  (Shared, Read-Only) │
                  │  - Face Detection    │
                  └──────────┬───────────┘
                             │
                             │ Face Data (BBox, Score)
                             │
                             ▼
                  ┌──────────────────────┐
                  │ Recognition Service  │
                  │  (Shared, Read-Only) │
                  │  - Embedding Gen     │
                  │  - Vector Search     │
                  └──────────┬───────────┘
                             │
                             │ Embedding (512-dim)
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│ Face Memory   │   │ Cooldown Cache│   │ Qdrant Client │
│ (5 min cache) │   │ (10 sec cache)│   │ (Vector DB)   │
│ - Recognition │   │ - Access Ctrl │   │ - Embeddings  │
│   Results     │   │   Decisions   │   │ - Search      │
└───────────────┘   └───────────────┘   └───────┬───────┘
        │                    │                   │
        │                    │                   │
        └────────────────────┼───────────────────┘
                             │
                             │ Match Result (is_known, match_info)
                             │
                             ▼
                  ┌──────────────────────┐
                  │ Access Control       │
                  │ Service              │
                  │ - Decision Logic     │
                  │ - Score Validation   │
                  │ - User Status Check  │
                  └──────────┬───────────┘
                             │
                             │ Decision (ALLOW/DENY)
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌───────────────┐   ┌───────────────┐   ┌───────────────┐
│  MySQL Repo   │   │ Door Service  │   │ Access Logger │
│ - User Status │   │ (Async)       │   │ (Async)       │
│ - Active/     │   │ - Unlock      │   │ - Log Events  │
│   Blocked     │   │ - Lock        │   │ - Audit Trail │
└───────────────┘   └───────────────┘   └───────────────┘
        │                    │                   │
        │                    │                   │
        └────────────────────┼───────────────────┘
                             │
                             ▼
                  ┌──────────────────────┐
                  │      GUI/Console     │
                  │  - Live Feeds        │
                  │  - Statistics        │
                  │  - Access Logs       │
                  └──────────────────────┘
```

### Complete Data Flow (Phase 3)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                        Phase 3 Complete Processing Pipeline                  │
└──────────────────────────────────────────────────────────────────────────────┘

Camera Stream (Multiple Cameras)
    │
    ▼
Camera Registry (Discovery & Management)
    │
    ▼
Camera Workers (Parallel Processing - One per Camera)
    │
    ├─────────────────────────────────────────────┐
    │                                             │
    ▼                                             │
Frame Acquisition                                 │
    │                                             │
    ▼                                             │
Frame Skipping (Every 3rd Frame)                 │
    │                                             │
    ▼                                             │
Face Detection (Detection Service - Shared)      │
    │                                             │
    ├─── No Face ────────────────────────────────┘
    │
    ▼
Face Crop Extraction
    │
    ▼
Embedding Generation (Recognition Service - Shared)
    │
    ├─────────────────────────────────────────────┐
    │                                             │
    ▼                                             │
Check Face Memory (5 min cache) ──────► Cache Hit? ──► Use Cached Result
    │                                             │
    ▼ No Cache                                    │
Check Cooldown Cache (10 sec cache) ──► In Cooldown? ──► Skip Processing
    │                                             │
    ▼ Not in Cooldown                             │
Vector Search (Qdrant) ──────────────────────────┘
    │
    ├─── Match Found ──► Store in Face Memory
    │
    ├─── No Match ──► Unknown Face
    │
    ▼
Access Control Decision
    │
    ├─── Step 1: Face Known? ──── NO ────► DENY
    │         YES
    ├─── Step 2: Score >= Threshold? ─── NO ────► DENY
    │         YES
    ├─── Step 3: User Status (MySQL)
    │         │
    │         ├─── Blocked ────► DENY
    │         ├─── Active ─────► ALLOW
    │         └─── Not Found ──► ALLOW (default)
    │
    ▼
Decision: ALLOW / DENY
    │
    ├─────────────────────────────────────────────┐
    │                                             │
    ▼                                             ▼
ALLOW                                          DENY
    │                                             │
    ├───► Door Unlock (Async, Non-blocking)      │
    │                                             │
    └───► Access Log (Async, Non-blocking)       └───► Access Log (Async)
    │
    └───► Add to Cooldown Cache (10 sec)
```

### Component Integration (Phase 3)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         Phase 3 Component Integration                        │
└──────────────────────────────────────────────────────────────────────────────┘

Shared Resources (Read-Only, Thread-Safe):
┌──────────────────────────────────────────────────────────────────────────────┐
│  • Model Loader (InsightFace)                                                │
│  • Detection Service                                                         │
│  • Recognition Service                                                       │
│  • Qdrant Client (Vector Database)                                           │
│  • Face Memory Cache (5 minutes, shared across cameras)                     │
│  • Access Control Service                                                    │
│  • Door Service (async operations)                                           │
│  • MySQL Repository (user status)                                            │
└──────────────────────────────────────────────────────────────────────────────┘

Per-Camera Resources (Isolated per Worker):
┌──────────────────────────────────────────────────────────────────────────────┐
│  • Camera Service                                                            │
│  • Frame Buffer                                                              │
│  • Worker Thread                                                             │
│  • Statistics (frames, faces, known/unknown counts)                         │
│  • Cooldown Cache (10 seconds, per camera)                                  │
└──────────────────────────────────────────────────────────────────────────────┘

Async Operations (Non-blocking):
┌──────────────────────────────────────────────────────────────────────────────┐
│  • Door Unlock (background thread)                                           │
│  • Access Logging (async to MySQL/file)                                      │
│  • Cooldown Cache Updates                                                    │
└──────────────────────────────────────────────────────────────────────────────┘
```

### GPU Acceleration (Phase 3)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         GPU-Accelerated Components                          │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ✓ Face Detection Model (GPU)                                                │
│    • Location: InsightFace Detection Model (det_10g.onnx)                    │
│    • Runtime: ONNX Runtime with CUDAExecutionProvider                        │
│    • Configuration: ctx_id parameter (0+ for GPU, -1 for CPU)                │
│    • Performance: ~5-10x speedup vs CPU (20-30ms → 2-5ms)                    │
│    • Usage: Runs on EVERY processed frame                                    │
│                                                                              │
│  ✓ Face Embedding/Recognition Model (GPU)                                    │
│    • Location: InsightFace ArcFace Model (w600k_r50.onnx)                    │
│    • Runtime: ONNX Runtime with CUDAExecutionProvider                        │
│    • Configuration: ctx_id parameter (0+ for GPU, -1 for CPU)                │
│    • Performance: ~5-8x speedup vs CPU (25-40ms → 3-8ms)                     │
│    • Usage: Runs on EVERY detected face                                      │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────────────────┐
│                         CPU-Only Components                                 │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  • Camera Frame Capture (CPU)                                                │
│    • Camera driver/hardware handles frame capture                            │
│    • No GPU acceleration needed                                              │
│                                                                              │
│  • Image Preprocessing (CPU)                                                 │
│    • Face cropping, resizing, normalization                                  │
│    • Fast enough on CPU (1-2ms)                                              │
│                                                                              │
│  • Vector Database Search (CPU)                                              │
│    • Qdrant vector similarity search                                         │
│    • Network I/O is the bottleneck, not computation                          │
│    • Optimized for CPU                                                       │
│                                                                              │
│  • Face Memory Cache (CPU)                                                   │
│    • Dictionary lookups (very fast)                                          │
│    • No computation needed                                                   │
│                                                                              │
│  • Cooldown Cache (CPU)                                                      │
│    • Dictionary lookups (very fast)                                          │
│    • No computation needed                                                   │
│                                                                              │
│  • Access Control Logic (CPU)                                                │
│    • Simple threshold comparisons                                            │
│    • User status validation                                                  │
│    • Fast enough on CPU                                                      │
│                                                                              │
│  • Door Control (CPU)                                                        │
│    • GPIO/hardware interface                                                 │
│    • Async operations                                                        │
│                                                                              │
│  • Access Logging (CPU)                                                      │
│    • Database/file I/O operations                                            │
│    • Async operations                                                        │
│                                                                              │
│  • GUI Rendering (CPU)                                                       │
│    • tkinter/PIL rendering                                                   │
│    • CPU-based UI operations                                                 │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘

GPU Configuration (settings.py):
- USE_GPU: bool = False  # Enable GPU acceleration (requires onnxruntime-gpu and CUDA)
- GPU_ID: int = 0  # GPU device ID (0 = GPU 0, 1 = GPU 1, etc.) - only used if USE_GPU=True

GPU Context ID Mapping:
- USE_GPU = False → ctx_id = -1 (CPU mode, default)
- USE_GPU = True → ctx_id = GPU_ID (GPU mode: 0 = GPU 0, 1 = GPU 1, etc.)
- Both detection and recognition models share the same ctx_id
- Set automatically based on USE_GPU and GPU_ID settings in face_model_main.py
```

### Complete System Features

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         Complete System Features                             │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ✓ Multi-Camera Support (Parallel Processing)                                │
│    • Camera registry for discovery and management                            │
│    • One worker thread per camera                                            │
│    • Independent frame processing                                            │
│                                                                              │
│  ✓ Face Detection & Recognition                                              │
│    • High-quality face detection (InsightFace)                              │
│    • 512-dim embeddings (ArcFace)                                           │
│    • Vector search (Qdrant)                                                 │
│    • GPU acceleration support (optional)                                      │
│                                                                              │
│  ✓ Face Memory Cache                                                         │
│    • 5-minute cache for recognition results                                  │
│    • Reduces redundant embedding generation and database searches            │
│    • Shared across all cameras                                               │
│                                                                              │
│  ✓ Access Control System                                                     │
│    • ALLOW/DENY decisions based on similarity score                         │
│    • User status validation (active/blocked)                                │
│    • Configurable access threshold                                          │
│                                                                              │
│  ✓ Door Control                                                              │
│    • Non-blocking, asynchronous door unlock                                 │
│    • Configurable unlock duration                                           │
│    • Background thread for door operations                                  │
│                                                                              │
│  ✓ Caching & Performance                                                     │
│    • Face Memory: 5-minute cache for recognition results                    │
│    • Cooldown Cache: 10-second cache for access control                     │
│    • Frame skipping (process every Nth frame)                               │
│    • Recognition throttling                                                 │
│                                                                              │
│  ✓ Logging & Auditing                                                        │
│    • Access attempt logging (async)                                         │
│    • Camera ID, timestamp, user ID, similarity score                        │
│    • Decision (ALLOW/DENY)                                                  │
│    • MySQL repository integration                                           │
│                                                                              │
│  ✓ User Management                                                           │
│    • MySQL repository for user status                                       │
│    • Active/blocked user validation                                         │
│    • User access control                                                    │
│                                                                              │
│  ✓ GUI & Visualization                                                       │
│    • Multi-camera live feeds (grid layout)                                  │
│    • Real-time statistics (aggregated)                                      │
│    • Access logs display                                                    │
│    • Visual feedback (green=known, red=unknown)                             │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```
