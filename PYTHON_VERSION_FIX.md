# Python Version Compatibility Issue

## Problem
Your project requires **ONNX Runtime**, which is a dependency of InsightFace. Unfortunately, **ONNX Runtime does not currently support Python 3.14**.

## Solution: Use Python 3.11 or 3.12

### Step 1: Install Python 3.11 or 3.12

1. Download Python 3.11 or 3.12 from: https://www.python.org/downloads/
2. **Important**: During installation, check "Add Python to PATH"
3. Install it (you can have multiple Python versions installed)

### Step 2: Create a New Virtual Environment

Open PowerShell in your project directory and run:

```powershell
# For Python 3.11
py -3.11 -m venv .venv311

# OR for Python 3.12
py -3.12 -m venv .venv312
```

### Step 3: Activate the New Virtual Environment

```powershell
# For Python 3.11
.venv311\Scripts\Activate.ps1

# OR for Python 3.12
.venv312\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 5: Run the Project

```powershell
python face_model_main.py
```

## Alternative: Wait for ONNX Runtime Support

If you prefer to wait, you can monitor:
- ONNX Runtime releases: https://github.com/microsoft/onnxruntime/releases
- Python 3.14 support status

## Current Status

- ✅ Model files are downloaded
- ✅ Other dependencies are installed
- ❌ ONNX Runtime not available for Python 3.14
- ❌ Project cannot run until Python version is changed

## Quick Check

To verify which Python versions you have installed:
```powershell
py -0
```

This will show all installed Python versions.
