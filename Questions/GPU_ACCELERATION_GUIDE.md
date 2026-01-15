# GPU Acceleration Guide

## Question
**"If I have to implement GPU later, what part I need to give to GPU to handle it for me?"**

## Short Answer

**Give GPU these parts:**
1. ✅ **Face Detection Model** (ONNX inference)
2. ✅ **Face Embedding/Recognition Model** (ONNX inference)

**Keep on CPU:**
- ❌ Vector database search (Qdrant)
- ❌ Face memory cache
- ❌ Camera frame capture
- ❌ Image preprocessing (usually fast on CPU)
- ❌ GUI rendering

---

## Detailed Breakdown

### 1. **What to Accelerate with GPU**

#### ✅ **Face Detection Model (High Priority)**
```
Location: InsightFace Detection Model (det_10g.onnx)
Current: CPU (ctx_id=0 or ctx_id=-1)
GPU: Change ctx_id to 0+ (0 = GPU 0, 1 = GPU 1, etc.)

Impact: 
- Detection: ~10-30ms (CPU) → ~2-5ms (GPU)
- ~5-10x speedup
- Runs on EVERY processed frame
```

#### ✅ **Face Embedding/Recognition Model (High Priority)**
```
Location: InsightFace ArcFace Model (w600k_r50.onnx)
Current: CPU (ctx_id=0 or ctx_id=-1)
GPU: Change ctx_id to 0+ (0 = GPU 0, 1 = GPU 1, etc.)

Impact:
- Embedding: ~15-40ms (CPU) → ~3-8ms (GPU)
- ~5-8x speedup
- Runs on EVERY detected face
```

**Why These Two?**
- These are **deep neural network inference** operations
- They use **ONNX Runtime** which supports CUDA
- They are the **biggest computational bottlenecks** (~75% of processing time)
- GPU excels at parallel matrix operations (what neural networks do)

### 2. **What to Keep on CPU**

#### ❌ **Vector Database Search (Qdrant)**
```
Why CPU:
- Qdrant runs as separate service/process
- Vector similarity search is optimized for CPU
- Database operations don't benefit from GPU
- Network I/O is the bottleneck, not computation
```

#### ❌ **Face Memory Cache**
```
Why CPU:
- Simple dictionary lookups (very fast)
- No computation needed
- GPU overhead not worth it
```

#### ❌ **Camera Frame Capture**
```
Why CPU:
- Camera driver/hardware handles this
- Frames come from USB/PCIe already
- No computation to accelerate
```

#### ❌ **Image Preprocessing (Resize, Crop, Normalize)**
```
Why CPU:
- Already very fast (~1-2ms)
- GPU overhead (memory transfer) costs more than benefit
- Exception: If doing batch processing (100+ images), GPU might help
```

#### ❌ **GUI Rendering**
```
Why CPU:
- Tkinter/OpenCV GUI runs on CPU
- GPU acceleration for GUI requires different libraries (e.g., PyQt with GPU support)
- Current implementation doesn't need it
```

---

## Implementation Guide

### Current Architecture (CPU)

```
┌─────────────────────────────────────────┐
│         Current CPU Architecture        │
├─────────────────────────────────────────┤
│                                         │
│  Camera (Hardware)                      │
│      │                                  │
│      ▼                                  │
│  Frame Capture (CPU)                    │
│      │                                  │
│      ▼                                  │
│  Face Detection (CPU - InsightFace)     │
│      │                                  │
│      ▼                                  │
│  Embedding Generation (CPU - ArcFace)   │
│      │                                  │
│      ▼                                  │
│  Vector Search (Qdrant - Network)       │
│      │                                  │
│      ▼                                  │
│  Face Memory Cache (CPU)                │
│                                         │
└─────────────────────────────────────────┘
```

### GPU-Accelerated Architecture

```
┌─────────────────────────────────────────┐
│       GPU-Accelerated Architecture      │
├─────────────────────────────────────────┤
│                                         │
│  Camera (Hardware)                      │
│      │                                  │
│      ▼                                  │
│  Frame Capture (CPU)                    │
│      │                                  │
│      ▼                                  │
│  Face Detection (GPU - InsightFace) ✅  │
│      │                                  │
│      ▼                                  │
│  Embedding Generation (GPU - ArcFace) ✅│
│      │                                  │
│      ▼                                  │
│  Vector Search (Qdrant - Network)       │
│      │                                  │
│      ▼                                  │
│  Face Memory Cache (CPU)                │
│                                         │
└─────────────────────────────────────────┘
```

---

## How to Enable GPU Support

### Step 1: Check GPU Availability

```python
# Check if CUDA is available
import onnxruntime as ort

available_providers = ort.get_available_providers()
print(f"Available providers: {available_providers}")

# Should see: ['CUDAExecutionProvider', 'CPUExecutionProvider']
# If not, install: pip install onnxruntime-gpu
```

### Step 2: Update Configuration

```python
# In src/config/settings.py

# GPU settings
USE_GPU: bool = True  # Enable GPU acceleration
GPU_ID: int = 0       # GPU device ID (0 for first GPU, 1 for second, etc.)
```

### Step 3: Modify Model Initialization

**Current Code (CPU):**
```python
# In face_model_main.py
self.model_loader.initialize(ctx_id=0, det_size=settings.MODEL_DET_SIZE)
```

**GPU-Enabled Code:**
```python
# In face_model_main.py
if settings.USE_GPU:
    ctx_id = settings.GPU_ID  # 0 = GPU 0, 1 = GPU 1, etc.
else:
    ctx_id = -1  # -1 = CPU

self.model_loader.initialize(ctx_id=ctx_id, det_size=settings.MODEL_DET_SIZE)
```

### Step 4: InsightFace Already Supports GPU!

Good news: **InsightFace already supports GPU!** The `ctx_id` parameter controls this:

```python
# InsightFace ctx_id parameter:
ctx_id = -1  # CPU mode
ctx_id = 0   # GPU 0
ctx_id = 1   # GPU 1
# etc.
```

Under the hood, InsightFace uses ONNX Runtime with:
- `CUDAExecutionProvider` when `ctx_id >= 0`
- `CPUExecutionProvider` when `ctx_id = -1`

---

## Performance Impact

### Expected Speedup with GPU

```
┌─────────────────────────────────────────────────────────┐
│              Performance Comparison                     │
├─────────────────────────────────────────────────────────┤
│ Operation         │ CPU Time  │ GPU Time  │ Speedup    │
├───────────────────┼───────────┼───────────┼────────────┤
│ Face Detection    │ 20-30ms   │ 2-5ms     │ 5-10x      │
│ Embedding Gen     │ 25-40ms   │ 3-8ms     │ 5-8x       │
│ Total (per face)  │ 45-70ms   │ 5-13ms    │ ~6-8x      │
└───────────────────┴───────────┴───────────┴────────────┘

Result:
- CPU: ~14-22 FPS recognition (with frame skip)
- GPU: ~75-200 FPS recognition (with frame skip)
- Can process EVERY frame instead of every 3rd!
```

### When GPU Helps Most

```
High Impact Scenarios:
✅ Multiple cameras (Phase 2)
✅ High-resolution frames (1080p+)
✅ Multiple faces per frame
✅ Need to process every frame (no frame skip)
✅ Real-time recognition requirements

Low Impact Scenarios:
⚠️ Single camera, low resolution (640x480)
⚠️ Already using frame skip (every 3rd frame)
⚠️ CPU is already fast enough for your needs
```

---

## Code Changes Required

### Minimal Changes Needed

**File: `src/config/settings.py`**
```python
# Add GPU settings
USE_GPU: bool = False  # Set to True to enable GPU
GPU_ID: int = 0        # GPU device ID
```

**File: `face_model_main.py`**
```python
# In initialize() method
from src.config import settings

# Determine context ID (GPU or CPU)
if settings.USE_GPU:
    ctx_id = settings.GPU_ID
    logger.info(f"Using GPU {ctx_id} for model inference")
else:
    ctx_id = -1  # CPU mode
    logger.info("Using CPU for model inference")

# Initialize model with GPU/CPU
self.model_loader.initialize(ctx_id=ctx_id, det_size=settings.MODEL_DET_SIZE)
```

**That's it!** InsightFace handles the rest internally.

---

## Installation Requirements

### For GPU Support

1. **Install GPU-enabled ONNX Runtime:**
   ```bash
   pip uninstall onnxruntime
   pip install onnxruntime-gpu
   ```

2. **Install CUDA Toolkit:**
   - Download from NVIDIA website
   - Version should match ONNX Runtime requirements
   - Usually CUDA 11.x or 12.x

3. **Install cuDNN:**
   - NVIDIA's deep learning library
   - Required for CUDA acceleration

4. **Verify Installation:**
   ```python
   import onnxruntime as ort
   print(ort.get_available_providers())
   # Should include: 'CUDAExecutionProvider'
   ```

---

## Important Notes

### 1. **Model Loading Time**
- GPU models take longer to load initially (~2-5 seconds)
- Once loaded, inference is faster
- Consider this in initialization

### 2. **Memory Requirements**
- GPU VRAM: ~1-2 GB for InsightFace models
- Ensure GPU has enough memory
- Multiple cameras = more VRAM usage

### 3. **Batch Processing**
- GPU excels at batch processing
- Current implementation processes one face at a time
- Consider batching for even better performance

### 4. **Multi-GPU Support**
- Can use different GPUs for different cameras
- `ctx_id=0` for camera 0, `ctx_id=1` for camera 1, etc.
- Requires more complex architecture

### 5. **CPU Fallback**
- InsightFace automatically falls back to CPU if GPU fails
- Ensure CPU code still works for reliability

---

## Architecture Decision

### Why Only Models on GPU?

```
┌─────────────────────────────────────────────────┐
│         Computational Bottlenecks               │
├─────────────────────────────────────────────────┤
│                                                 │
│  Time per Frame (CPU - Current):               │
│  ├── Face Detection:     20-30ms  (40%)        │
│  ├── Embedding Gen:      25-40ms  (35%)        │
│  ├── Vector Search:      5-15ms   (10%)        │
│  ├── Preprocessing:      1-2ms    (2%)         │
│  └── Other:             5-10ms    (13%)        │
│                                                 │
│  Total: ~56-97ms per face                      │
│                                                 │
│  GPU Acceleration Impact:                      │
│  ├── Face Detection:    20-30ms → 2-5ms  ✅    │
│  ├── Embedding Gen:     25-40ms → 3-8ms  ✅    │
│  ├── Vector Search:     5-15ms  (no change)    │
│  ├── Preprocessing:     1-2ms   (no change)    │
│  └── Other:            5-10ms   (no change)    │
│                                                 │
│  New Total: ~11-30ms per face                  │
│  Speedup: ~5-8x faster                         │
│                                                 │
└─────────────────────────────────────────────────┘
```

**Conclusion:** GPU acceleration on models gives **5-8x speedup** with minimal code changes!

---

## Summary

**What to move to GPU:**
- ✅ Face Detection Model (InsightFace detection)
- ✅ Face Embedding Model (ArcFace recognition)

**What to keep on CPU:**
- ❌ Vector database (Qdrant)
- ❌ Face memory cache
- ❌ Camera capture
- ❌ Image preprocessing
- ❌ GUI rendering

**Implementation:**
- Change `ctx_id` from `-1` (CPU) to `0+` (GPU) in model initialization
- Add GPU settings to config
- Install `onnxruntime-gpu` instead of `onnxruntime`

**Expected Result:**
- 5-8x faster face detection and embedding generation
- Can process every frame instead of every 3rd
- Better performance with multiple cameras

The beauty is: **InsightFace already supports GPU!** You just need to pass the right `ctx_id` parameter. 🚀
