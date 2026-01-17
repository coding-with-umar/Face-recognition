"""
Script to download InsightFace ArcFace model.
Downloads the pretrained model and places it in src/face_model/models/arcface/
"""
import os
import sys
import subprocess
from pathlib import Path
import importlib

def patch_onnxruntime():
    """
    Applies the compatibility patch for onnxruntime 1.16+
    This must run before insightface tries to load.
    """
    try:
        import onnxruntime
        if not hasattr(onnxruntime, 'set_default_logger_severity'):
            # print("[System] Applying onnxruntime compatibility patch...")
            onnxruntime.set_default_logger_severity = lambda x: None
    except ImportError:
        pass

def download_insightface_model():
    """Download InsightFace ArcFace model using the official downloader."""
    # Create the model directory
    model_dir = Path("src/face_model/models/arcface")
    model_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 70)
    print("InsightFace ArcFace Model Downloader")
    print("=" * 70)
    
    # --- PHASE 1: CHECK & INSTALL DEPENDENCIES ---
    print("\n[Checking Dependencies]...")
    
    dependencies_needed = False
    try:
        import insightface
        import onnxruntime
        print("[OK] Dependencies already installed.")
    except ImportError:
        dependencies_needed = True
        print("[!] Dependencies missing. Starting auto-installation...")

    if dependencies_needed:
        # Install onnxruntime first
        print("   - Installing onnxruntime...")
        subprocess.run([sys.executable, "-m", "pip", "install", "onnxruntime", "-q"], check=False)
        
        # Install insightface
        print("   - Installing insightface...")
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "insightface"],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print("\n" + "=" * 70)
            print("INSTALLATION FAILED - Manual Setup Required")
            print("=" * 70)
            print("Visual C++ Build Tools may be missing.")
            print("Please run: pip install insightface onnxruntime")
            return

        # Force reload of site-packages to find new installations
        import site
        importlib.reload(site)

    # --- PHASE 2: APPLY PATCH ---
    # We apply the patch here to ensure it works even after a fresh install
    patch_onnxruntime()

    # --- PHASE 3: DOWNLOAD MODEL ---
    print("\n[Downloading Model] buffalo_l (ArcFace)")
    print("This will download the model files automatically...")
    print("(This may take several minutes depending on your connection)\n")
    
    try:
        # Import inside function to ensure patch is active
        import insightface
        from insightface.app import FaceAnalysis
        
        # Initialize the app - this triggers the download
        # We use root=... to direct the download to your specific folder
        app = FaceAnalysis(
            name='buffalo_l', 
            root=str(model_dir.parent.parent)
        )
        
        # Try preparing with GPU (ctx_id=0), fall back to CPU (ctx_id=-1) if it fails
        try:
            app.prepare(ctx_id=0, det_size=(640, 640))
        except Exception:
            print("[Info] GPU initialization failed, falling back to CPU...")
            app.prepare(ctx_id=-1, det_size=(640, 640))
        
        print("\n" + "=" * 70)
        print("[SUCCESS] Model downloaded successfully!")
        print("=" * 70)
        print(f"\nModel location: {model_dir.absolute()}")
        print("\nYou can now use the model in insightface_loader.py")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n[X] Error downloading model: {e}")
        print("\nPossible fixes:")
        print("1. Check your internet connection")
        print("2. Ensure you have write permissions to the folder")
        print("3. Try running: pip install onnxruntime-gpu (if using NVIDIA GPU)")

if __name__ == "__main__":
    try:
        # Apply patch globally at start just in case
        patch_onnxruntime()
        download_insightface_model()
    except KeyboardInterrupt:
        print("\n\nDownload cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)