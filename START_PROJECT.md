# How to Start the Face Recognition Project - Step by Step Guide

This guide will walk you through starting the project manually so you understand each step.

## Prerequisites Check

Before starting, make sure you have:
- ✅ Python 3.12 installed (we set this up earlier)
- ✅ Virtual environment created (`.venv312`)
- ✅ All dependencies installed
- ✅ GPU support configured (onnxruntime-gpu installed)
- ✅ Face recognition models downloaded (in `src/face_model/models/buffalo_l/`)

---

## Step-by-Step Instructions

### Step 1: Open PowerShell/Terminal

Open PowerShell in your project directory:
- **Method 1**: Right-click in the project folder → "Open in Terminal" or "Open PowerShell window here"
- **Method 2**: Open PowerShell and navigate:
  ```powershell
  cd "C:\Users\qudra\OneDrive\Desktop\Learning materials\Umer Aslam\Face-recognition"
  ```

**What this does**: Opens a command-line interface where you'll run commands.

---

### Step 2: Activate the Virtual Environment

```powershell
.venv312\Scripts\Activate.ps1
```

**What this does**: 
- Activates the isolated Python environment (`.venv312`) we created
- Ensures you're using Python 3.12 with all the correct packages
- You should see `(.venv312)` appear at the start of your prompt

**Expected output**:
```
(.venv312) PS C:\Users\qudra\OneDrive\Desktop\Learning materials\Umer Aslam\Face-recognition>
```

**If you get an error**: You might need to allow script execution:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

### Step 3: Verify Python Version

```powershell
python --version
```

**What this does**: Confirms you're using Python 3.12 (required for ONNX Runtime)

**Expected output**:
```
Python 3.12.10
```

---

### Step 4: (Optional) Check GPU Support

```powershell
python -c "import onnxruntime as ort; print('GPU Available:', 'CUDAExecutionProvider' in ort.get_available_providers())"
```

**What this does**: Verifies that GPU acceleration is available

**Expected output**:
```
GPU Available: True
```

---

### Step 5: Check Camera Availability

The project needs access to your camera(s). Make sure:
- Your webcam/camera is connected
- No other application is using the camera
- Camera permissions are granted

**To check camera index** (optional):
```powershell
python -c "import cv2; [print(f'Camera {i}: OK') if cv2.VideoCapture(i).isOpened() else None for i in range(3)]"
```

---

### Step 6: Review Configuration (Optional)

Check the camera settings in `src/config/settings.py`:
- `CAMERA_INDICES: list = [0]` - Which camera to use (0 = first camera)
- `USE_GPU: bool = True` - GPU acceleration enabled
- `ENABLE_GUI: bool = True` - Show video window

---

### Step 7: Start the Project

```powershell
python face_model_main.py
```

**What this does**: 
- Starts the face recognition system
- Loads the InsightFace model
- Initializes camera(s)
- Begins face detection and recognition

**What you'll see**:
1. Initialization logs showing:
   - Model loading progress
   - Camera detection
   - GPU/CPU mode confirmation
   - Service initialization

2. If GUI is enabled: A window showing camera feed with face detection boxes
3. Console logs showing:
   - Face detection events
   - Recognition results (KNOWN/UNKNOWN)
   - Access control decisions

---

### Step 8: Understanding the Output

**Console Logs**:
```
[INFO] Initializing Face Recognition System - Access Control
[INFO] Step 1: Loading InsightFace model...
[INFO] GPU acceleration enabled: Using GPU 0
[INFO] InsightFace model loaded successfully
[INFO] Step 2: Initializing multi-camera system...
[INFO] Camera 0 registered and opened
[INFO] Starting face detection and recognition pipeline...
```

**During Operation**:
```
[KNOWN] Face #1 | Match ID: abc123... | Similarity: 0.856 | Det Score: 0.923
[UNKNOWN] Face #2 | Det Score: 0.891
```

---

### Step 9: Stop the Project

**To stop gracefully**:
- Press `Ctrl+C` in the terminal
- Or close the GUI window (if enabled)

**What happens**:
- Camera is released
- Resources are cleaned up
- Session summary is displayed

---

## Troubleshooting

### Issue: "No cameras found"
**Solution**: 
- Check camera is connected
- Try changing `CAMERA_INDICES` in settings.py to `[1]` or `[2]`
- Close other applications using the camera

### Issue: "Failed to initialize InsightFace model"
**Solution**:
- Verify models exist in `src/face_model/models/buffalo_l/`
- Check GPU drivers are up to date
- Try setting `USE_GPU = False` temporarily to test

### Issue: "Module not found"
**Solution**:
- Make sure virtual environment is activated (see Step 2)
- Reinstall dependencies: `pip install -r requirements.txt`

### Issue: GUI doesn't appear
**Solution**:
- Check `ENABLE_GUI: bool = True` in settings.py
- Verify tkinter is available: `python -c "import tkinter; print('OK')"`

---

## Quick Reference Commands

```powershell
# Activate environment
.venv312\Scripts\Activate.ps1

# Check Python version
python --version

# Check GPU support
python -c "import onnxruntime as ort; print(ort.get_available_providers())"

# Run the project
python face_model_main.py

# Deactivate environment (when done)
deactivate
```

---

## What Each Component Does

1. **face_model_main.py**: Main entry point - orchestrates everything
2. **InsightFace Model**: Performs face detection and generates embeddings
3. **Camera Service**: Captures video frames from your camera
4. **Detection Service**: Finds faces in video frames
5. **Recognition Service**: Matches faces against database
6. **Access Control**: Makes ALLOW/DENY decisions
7. **GUI**: Displays video feed with detection boxes (optional)

---

## Next Steps for Learning

1. **Modify Settings**: Try changing `FRAME_SKIP`, `SIMILARITY_THRESHOLD` in `settings.py`
2. **Add Faces**: Learn how to register new faces in the database
3. **Monitor Performance**: Use `nvidia-smi` to watch GPU usage
4. **Read Logs**: Check `logs/face_recognition.log` for detailed information
5. **Explore Code**: Read `face_model_main.py` to understand the flow

---

## Summary

1. Open PowerShell in project directory
2. Activate virtual environment: `.venv312\Scripts\Activate.ps1`
3. Run: `python face_model_main.py`
4. Watch the console and GUI for face detection
5. Press `Ctrl+C` to stop

Good luck! 🚀
