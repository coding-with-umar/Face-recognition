# System Requirements & Threading Architecture

## Threading Architecture

### Thread Breakdown by Phase

#### Phase 1: Single Camera Mode
```
Threads:
├── Main Thread (GUI mainloop or console)
├── Detection Thread (runs _run_single_camera) - if GUI enabled
└── GUI Video Thread (runs video_loop) - if GUI enabled

Total: 2-3 threads
```

#### Phase 2: Multi-Camera Mode
```
Threads:
├── Main Thread (GUI mainloop or console)
├── Camera Worker Thread 0 (Camera 0 processing)
├── Camera Worker Thread 1 (Camera 1 processing)
├── Camera Worker Thread N (Camera N processing)
├── GUI Video Thread (runs video_loop) - if GUI enabled
└── Monitor Thread (console mode stats) - if console mode

Total: 3 + N threads (where N = number of cameras)
```

#### Phase 3: Access Control (Adds)
```
Additional Threads:
├── Door Unlock Thread (async, per unlock event, short-lived)
└── Access Log Thread (async, per log event, short-lived)

Note: These are created on-demand and are short-lived (5 seconds for door)
```

### Complete Thread Count

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         Thread Count Summary                                 │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Phase 1 (Single Camera, GUI):                                              │
│  • Main Thread:           1                                                  │
│  • Detection Thread:      1                                                  │
│  • GUI Video Thread:      1                                                  │
│  ─────────────────────────────────                                          │
│  Total:                   3 threads                                          │
│                                                                              │
│  Phase 2 (Multi-Camera, 4 cameras, GUI):                                    │
│  • Main Thread:           1                                                  │
│  • Camera Worker Threads: 4 (one per camera)                                │
│  • GUI Video Thread:      1                                                  │
│  • Monitor Thread:        1 (console mode)                                   │
│  ─────────────────────────────────                                          │
│  Total:                   7 threads                                          │
│                                                                              │
│  Phase 3 (Access Control, adds async threads):                              │
│  • Door Unlock Threads:   1-2 (short-lived, created per unlock)            │
│  • Access Log Threads:    Per log event (very short-lived)                  │
│  ─────────────────────────────────                                          │
│  Additional:              ~2-3 async threads (peak)                         │
│                                                                              │
│  Total (Phase 2 + 3):     9-10 threads (peak)                               │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

## System Specifications

### Minimum System Requirements (Single Camera)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                    Minimum System Requirements (Phase 1)                     │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  CPU:                                                                        │
│  • Processor:      Intel Core i5 (4th gen+) or AMD Ryzen 3                  │
│  • Cores:          4 cores (2 physical + 2 logical, or 4 physical)          │
│  • Frequency:      2.0 GHz base clock                                        │
│  • Architecture:   x64 (64-bit)                                              │
│                                                                              │
│  RAM:                                                                        │
│  • Minimum:        4 GB                                                      │
│  • Recommended:    8 GB                                                      │
│  • Usage:          ~2-3 GB (Python, models, frames)                         │
│                                                                              │
│  Storage:                                                                     │
│  • Disk Space:     5 GB (OS, Python, models, logs)                          │
│  • Type:           HDD or SSD                                                │
│                                                                              │
│  GPU (Optional):                                                             │
│  • CUDA Support:   NVIDIA GPU with CUDA 11.x or 12.x                        │
│  • VRAM:           2 GB minimum (for GPU acceleration)                       │
│  • Compute:        CUDA Compute Capability 6.0+                              │
│                                                                              │
│  Operating System:                                                           │
│  • Windows 10/11, Linux (Ubuntu 20.04+), macOS 11+                          │
│  • Python 3.10+                                                              │
│                                                                              │
│  Camera:                                                                     │
│  • USB Camera or built-in webcam                                             │
│  • Resolution:     640x480 minimum                                           │
│  • FPS:            30 FPS recommended                                        │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Recommended System Requirements (Multi-Camera, Phase 2/3)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│              Recommended System Requirements (Phase 2/3)                     │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  CPU:                                                                        │
│  • Processor:      Intel Core i7 (8th gen+) or AMD Ryzen 5/7                │
│  • Cores:          8 cores (4 physical + 4 logical, or 8 physical)          │
│  • Frequency:      2.5 GHz base clock (3.0+ GHz boost)                      │
│  • Architecture:   x64 (64-bit)                                              │
│  • Threading:      Supports 8+ threads simultaneously                       │
│                                                                              │
│  RAM:                                                                        │
│  • Minimum:        8 GB                                                      │
│  • Recommended:    16 GB                                                     │
│  • Usage:          ~4-6 GB (Python, models, frames, caches)                 │
│  • Multi-camera:   +500 MB per additional camera                            │
│                                                                              │
│  Storage:                                                                     │
│  • Disk Space:     10 GB (OS, Python, models, logs, databases)              │
│  • Type:           SSD recommended (faster model loading)                    │
│  • I/O:            SATA III or NVMe (for database operations)                │
│                                                                              │
│  GPU (Recommended for multi-camera):                                         │
│  • CUDA Support:   NVIDIA GPU with CUDA 11.x or 12.x                        │
│  • VRAM:           4 GB minimum (6-8 GB recommended for 4+ cameras)         │
│  • Compute:        CUDA Compute Capability 6.0+ (7.0+ preferred)            │
│  • Examples:       NVIDIA GTX 1660, RTX 2060, RTX 3060, or better           │
│                                                                              │
│  Operating System:                                                           │
│  • Windows 10/11 Pro, Linux (Ubuntu 20.04+ LTS)                             │
│  • Python 3.10+                                                              │
│  • CUDA Toolkit (if using GPU)                                              │
│                                                                              │
│  Cameras:                                                                    │
│  • USB Cameras or IP cameras                                                 │
│  • Resolution:     640x480 to 1920x1080                                      │
│  • FPS:            30 FPS per camera                                         │
│  • Count:          1-4 cameras (configurable)                                │
│                                                                              │
│  Database:                                                                    │
│  • Qdrant:         Local or remote (default: local)                          │
│  • MySQL:          Optional (for user management, Phase 3)                   │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Production/Enterprise Requirements (Gym Management Integration)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│          Production Requirements (Gym Management System)                     │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  CPU:                                                                        │
│  • Processor:      Intel Xeon or AMD EPYC (server-grade)                    │
│  • Cores:          16+ cores (32+ threads with hyperthreading)              │
│  • Frequency:      3.0+ GHz base clock                                       │
│  • Architecture:   x64 (64-bit)                                              │
│                                                                              │
│  RAM:                                                                        │
│  • Minimum:        32 GB                                                     │
│  • Recommended:    64 GB                                                     │
│  • Usage:          ~8-12 GB (face recognition + gym management system)      │
│  • Multi-camera:   +1 GB per camera (for 8-16 cameras)                      │
│                                                                              │
│  Storage:                                                                     │
│  • Disk Space:     100+ GB (OS, applications, databases, logs)              │
│  • Type:           NVMe SSD (primary) + HDD (backup)                        │
│  • I/O:            High-speed storage for database operations                │
│                                                                              │
│  GPU (High Performance):                                                     │
│  • CUDA Support:   NVIDIA GPU (server-grade recommended)                    │
│  • VRAM:           8-16 GB (for 8+ cameras)                                 │
│  • Compute:        CUDA Compute Capability 7.0+                              │
│  • Examples:       NVIDIA RTX 3060, RTX 3070, RTX 4060, A2000, A4000       │
│                                                                              │
│  Operating System:                                                           │
│  • Linux Server (Ubuntu Server 22.04 LTS recommended)                       │
│  • Windows Server 2022 (alternative)                                        │
│  • Python 3.10+                                                              │
│  • Docker support (optional, for containerization)                          │
│                                                                              │
│  Cameras:                                                                    │
│  • IP Cameras (network-based, recommended)                                  │
│  • Resolution:     1280x720 to 1920x1080 (HD)                               │
  • FPS:            30 FPS per camera                                          │
│  • Count:          4-16 cameras (entry/exit points, workout areas)          │
│  • Network:        Gigabit Ethernet (for IP cameras)                        │
│                                                                              │
│  Database:                                                                    │
│  • Qdrant:         Separate server or container (scalable)                   │
│  • MySQL/MariaDB:  Separate server or container (for gym management)        │
│  • Redis:          Optional (for caching and session management)            │
│                                                                              │
│  Network:                                                                     │
│  • Bandwidth:      100 Mbps minimum (for IP cameras)                        │
│  • Latency:        < 10ms (local network)                                    │
│  • Reliability:    Redundant network connections (recommended)               │
│                                                                              │
│  Integration:                                                                 │
│  • Gym Management System API (REST API or direct database integration)      │
│  • Member database synchronization                                           │
│  • Access control system integration                                         │
│  • Reporting and analytics system                                            │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Resource Usage Estimates

### CPU Usage (per Camera)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         CPU Usage Per Camera                                 │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  CPU Mode (No GPU):                                                          │
│  • Detection:        ~15-25% CPU (single core)                               │
│  • Recognition:      ~20-30% CPU (single core)                               │
│  • Total per camera: ~35-55% CPU (single core)                               │
│                                                                              │
│  GPU Mode (with GPU acceleration):                                           │
│  • Detection:        ~2-5% CPU (data transfer)                               │
│  • Recognition:      ~2-5% CPU (data transfer)                               │
│  • Total per camera: ~4-10% CPU (mostly data transfer)                       │
│                                                                              │
│  Notes:                                                                       │
│  • CPU usage scales with number of cameras                                   │
│  • GPU mode reduces CPU usage by ~80-90%                                     │
│  • Multi-core CPUs handle multiple cameras better                            │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Memory Usage

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                            Memory Usage                                      │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Base System:                                                                 │
│  • Python Runtime:        ~200-300 MB                                        │
│  • InsightFace Models:    ~500-700 MB (loaded in memory)                     │
│  • Qdrant Client:         ~50-100 MB                                         │
│  • System Libraries:      ~100-200 MB                                        │
│  • Base Total:            ~850-1300 MB                                       │
│                                                                              │
│  Per Camera:                                                                  │
│  • Frame Buffer:          ~10-20 MB (640x480, 3 channels)                    │
│  • Processing Buffers:    ~20-30 MB                                          │
│  • Face Memory Cache:     ~50-100 MB (5 min cache)                           │
│  • Cooldown Cache:        ~10-20 MB (10 sec cache)                           │
│  • Per Camera Total:      ~90-170 MB                                         │
│                                                                              │
│  GPU Memory (if using GPU):                                                  │
│  • Detection Model:       ~200-300 MB VRAM                                   │
│  • Recognition Model:     ~300-400 MB VRAM                                   │
│  • Batch Buffers:         ~100-200 MB VRAM                                   │
│  • GPU Total:             ~600-900 MB VRAM                                   │
│                                                                              │
│  Total Estimates:                                                             │
│  • 1 Camera (CPU):        ~1-1.5 GB RAM                                      │
│  • 4 Cameras (CPU):       ~1.5-2 GB RAM                                      │
│  • 4 Cameras (GPU):       ~2-3 GB RAM + 1-2 GB VRAM                         │
│  • 8 Cameras (GPU):       ~3-4 GB RAM + 2-3 GB VRAM                         │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Thread Requirements

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         Thread Requirements                                  │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Thread Count Formula:                                                        │
│  Total Threads = 3 + N + O                                                    │
│  Where:                                                                       │
│  • N = Number of cameras                                                      │
│  • O = Async threads (door unlock, logging) - typically 1-3                  │
│                                                                              │
│  Examples:                                                                    │
│  • 1 Camera:     3 + 1 + 2 = 6 threads                                       │
│  • 4 Cameras:    3 + 4 + 2 = 9 threads                                       │
│  • 8 Cameras:    3 + 8 + 2 = 13 threads                                      │
│  • 16 Cameras:   3 + 16 + 3 = 22 threads                                     │
│                                                                              │
│  CPU Requirements:                                                            │
│  • Minimum:       4 cores (8 threads with hyperthreading)                    │
│  • Recommended:   8 cores (16 threads) for 4 cameras                         │
│  • Production:    16+ cores (32+ threads) for 8+ cameras                     │
│                                                                              │
│  Notes:                                                                       │
│  • Python GIL limits true parallelism, but I/O operations benefit            │
│  • GPU acceleration reduces CPU thread pressure                               │
│  • Async operations (door, logging) use background threads (low impact)      │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Recommendations for Gym Management System Integration

### Deployment Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│              Recommended Deployment for Gym Management                      │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Option 1: Integrated Server (Small-Medium Gyms)                            │
│  ───────────────────────────────────────────────────────────────────────     │
│  • Single server running both systems                                        │
│  • 16-core CPU, 32 GB RAM, GPU (8 GB VRAM)                                  │
│  • Supports 4-8 cameras                                                      │
│  • Cost-effective for small to medium gyms                                   │
│                                                                              │
│  Option 2: Separate Servers (Large Gyms, Production)                        │
│  ───────────────────────────────────────────────────────────────────────     │
│  • Face Recognition Server (dedicated)                                       │
│    - 16-core CPU, 32 GB RAM, GPU (8-16 GB VRAM)                             │
│    - Handles 8-16 cameras                                                    │
│    - Runs face recognition system                                            │
│  • Gym Management Server (dedicated)                                         │
│    - 8-core CPU, 16 GB RAM                                                   │
│    - Runs gym management system                                              │
│    - Database server                                                         │
│  • Database Server (shared or separate)                                      │
│    - Qdrant for face embeddings                                              │
│    - MySQL for member/user data                                              │
│                                                                              │
│  Option 3: Cloud Deployment (Scalable)                                       │
│  ───────────────────────────────────────────────────────────────────────     │
│  • Face Recognition: GPU-enabled cloud instance (AWS, GCP, Azure)            │
│  • Gym Management: Standard cloud instance                                   │
│  • Database: Managed database services                                       │
│  • Scalable for multiple locations                                           │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Integration Points

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                    Integration with Gym Management System                    │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  1. Member Database Integration:                                             │
│     • Sync member data from gym management system                            │
│     • User IDs, member status, access permissions                            │
│     • Real-time or periodic synchronization                                  │
│                                                                              │
│  2. Access Control Integration:                                              │
│     • Check member membership status                                         │
│     • Verify access permissions (time restrictions, membership type)         │
│     • Grant/deny access based on gym management rules                        │
│                                                                              │
│  3. Attendance Tracking:                                                     │
│     • Log member check-ins/check-outs                                        │
│     • Track entry/exit times                                                 │
│     • Integrate with gym management attendance system                        │
│                                                                              │
│  4. Reporting & Analytics:                                                   │
│     • Attendance reports                                                     │
│     • Access attempts and denials                                            │
│     • Member visit patterns                                                  │
│                                                                              │
│  5. Camera Placement:                                                        │
│     • Entrance/exit cameras (primary access control)                         │
│     • Locker room entrances (optional, privacy considerations)               │
│     • VIP/premium area entrances (if applicable)                             │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Performance Targets

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         Performance Targets                                  │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Recognition Speed:                                                           │
│  • CPU Mode:        ~50-100ms per face (with frame skip)                    │
│  • GPU Mode:        ~5-15ms per face (with frame skip)                      │
│  • Target:          < 1 second from face detection to access decision        │
│                                                                              │
│  Throughput:                                                                  │
│  • CPU Mode:        ~10-20 faces/second per camera                           │
│  • GPU Mode:        ~60-100 faces/second per camera                          │
│  • Target:          Support peak gym hours (mornings, evenings)              │
│                                                                              │
│  System Availability:                                                         │
│  • Uptime:          99%+ (gym operating hours)                               │
│  • Response Time:   < 2 seconds for access decision                          │
│  • Failover:        Graceful degradation if camera fails                     │
│                                                                              │
│  Scalability:                                                                 │
│  • Support:         4-16 cameras per system                                  │
│  • Member Database: 10,000+ members (face embeddings)                        │
│  • Concurrent:      Multiple simultaneous face recognitions                  │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Summary

### Quick Reference

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                         Quick Reference                                      │
├──────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Threads:                                                                     │
│  • Formula: 3 + N + O (N = cameras, O = async threads)                      │
│  • 4 cameras: ~9 threads                                                     │
│  • 8 cameras: ~13 threads                                                    │
│                                                                              │
│  CPU:                                                                         │
│  • Minimum: 4 cores (single camera)                                          │
│  • Recommended: 8 cores (4 cameras)                                          │
│  • Production: 16+ cores (8+ cameras)                                        │
│                                                                              │
│  RAM:                                                                         │
│  • Minimum: 8 GB (4 cameras)                                                 │
│  • Recommended: 16 GB (4 cameras)                                            │
│  • Production: 32+ GB (8+ cameras)                                           │
│                                                                              │
│  GPU:                                                                         │
│  • Recommended for 4+ cameras                                                │
│  • 4 GB VRAM minimum, 8 GB recommended                                       │
│  • Significant CPU reduction (80-90%)                                        │
│                                                                              │
│  Storage:                                                                     │
│  • 10 GB minimum (models, logs)                                              │
│  • SSD recommended for faster loading                                        │
│                                                                              │
└──────────────────────────────────────────────────────────────────────────────┘
```
