"""
Script to download InsightFace ArcFace model.
Downloads the pretrained model and places it in src/face_model/models/arcface/
"""
import os
import sys
import subprocess
from pathlib import Path

def download_insightface_model():
    """Download InsightFace ArcFace model using the official downloader."""
    # Create the model directory
    model_dir = Path("src/face_model/models/arcface")
    model_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 70)
    print("InsightFace ArcFace Model Downloader")
    print("=" * 70)
    
    # Method 1: Try using insightface package
    print("\n[Attempting Method 1] Using insightface package...")
    
    try:
        # Try importing first
        import insightface
        from insightface.app import FaceAnalysis
        print("[OK] insightface package found!")
        
    except ImportError:
        print("[X] insightface package not found. Installing...")
        
        # Install onnxruntime first (usually has pre-built wheels)
        print("\nStep 1: Installing onnxruntime...")
        subprocess.run([sys.executable, "-m", "pip", "install", "onnxruntime", "-q"], check=False)
        
        # Try to install insightface
        print("Step 2: Installing insightface...")
        print("(This may fail on Windows without Visual C++ Build Tools)")
        
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "insightface"],
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print("\n" + "=" * 70)
            print("INSTALLATION FAILED - Manual Setup Required")
            print("=" * 70)
            print("\nThe insightface package requires compilation on Windows.")
            print("Please follow these steps:\n")
            print("1. Install Microsoft Visual C++ Build Tools:")
            print("   https://visualstudio.microsoft.com/visual-cpp-build-tools/")
            print("   (Select 'Desktop development with C++' workload)\n")
            print("2. After installation, run:")
            print("   pip install insightface onnxruntime\n")
            print("3. Then run this script again:")
            print("   python download_model.py\n")
            print("=" * 70)
            print("\nAlternative: Download models manually")
            print("=" * 70)
            print("1. Visit: https://github.com/deepinsight/insightface/releases")
            print("2. Download the 'buffalo_l' model files:")
            print("   - det_10g.onnx")
            print("   - w600k_r50.onnx")
            print("   - 1k3d68.onnx")
            print("   - genderage.onnx")
            print(f"3. Place them in: {model_dir.absolute()}")
            return
        
        # Try importing again
        try:
            import insightface
            from insightface.app import FaceAnalysis
            print("[OK] insightface installed successfully!")
        except ImportError:
            print("[X] Installation completed but import failed.")
            return
    
    # Download the model
    print("\n[Downloading Model] buffalo_l (ArcFace)")
    print("This will download the model files automatically...")
    print("(This may take several minutes depending on your connection)\n")
    
    try:
        app = FaceAnalysis(
            name='buffalo_l',  # ArcFace model variant
            root=str(model_dir.parent.parent)  # Root directory for models
        )
        app.prepare(ctx_id=0, det_size=(640, 640))
        
        print("\n" + "=" * 70)
        print("[SUCCESS] Model downloaded successfully!")
        print("=" * 70)
        print(f"\nModel location: {model_dir.absolute()}")
        print("\nYou can now use the model in insightface_loader.py")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n[X] Error downloading model: {e}")
        print("\nPlease check your internet connection and try again.")
        print("Or follow the manual download instructions above.")

if __name__ == "__main__":
    try:
        download_insightface_model()
    except KeyboardInterrupt:
        print("\n\nDownload cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
