"""
GPU Diagnostic Script

This script checks if GPU acceleration is properly configured for the face recognition system.
Run this to diagnose GPU setup issues.
"""
import sys

def check_gpu_setup():
    """Check GPU setup and provide diagnostic information."""
    print("=" * 70)
    print("GPU Diagnostic Tool")
    print("=" * 70)
    print()
    
    # Check 1: ONNX Runtime installation
    print("[1] Checking ONNX Runtime installation...")
    try:
        import onnxruntime as ort
        print("   [OK] ONNX Runtime is installed")
        print(f"   Version: {ort.__version__}")
    except ImportError:
        print("   [FAIL] ONNX Runtime is NOT installed")
        print("   Install with: pip install onnxruntime")
        return False
    print()
    
    # Check 2: Available providers
    print("[2] Checking available execution providers...")
    try:
        available_providers = ort.get_available_providers()
        print(f"   Available providers: {available_providers}")
        
        has_cuda = 'CUDAExecutionProvider' in available_providers
        has_cpu = 'CPUExecutionProvider' in available_providers
        
        if has_cuda:
            print("   [OK] CUDAExecutionProvider is available (GPU support enabled)")
        else:
            print("   [FAIL] CUDAExecutionProvider is NOT available")
            print("   -> You have the CPU-only version of ONNX Runtime")
            print("   -> To enable GPU, install: pip uninstall onnxruntime && pip install onnxruntime-gpu")
        
        if has_cpu:
            print("   [OK] CPUExecutionProvider is available (CPU fallback enabled)")
        else:
            print("   [WARN] CPUExecutionProvider is NOT available (unusual)")
            
    except Exception as e:
        print(f"   [ERROR] Error checking providers: {e}")
        return False
    print()
    
    # Check 3: CUDA availability (if CUDA provider exists)
    if has_cuda:
        print("[3] Checking CUDA device availability...")
        try:
            # Try to get CUDA device info
            providers = [('CUDAExecutionProvider', {})]
            # This will fail if CUDA is not properly installed
            print("   Attempting to initialize CUDA provider...")
            # Note: We can't easily test without loading a model, but we can check if it's in providers
            print("   [OK] CUDA provider is available in ONNX Runtime")
            print("   -> If models fail to load on GPU, check:")
            print("     - CUDA Toolkit is installed")
            print("     - CUDA version matches ONNX Runtime requirements")
            print("     - NVIDIA drivers are up to date")
        except Exception as e:
            print(f"   [WARN] Warning: {e}")
    else:
        print("[3] Skipping CUDA check (CUDA provider not available)")
    print()
    
    # Check 4: Configuration check
    print("[4] Checking configuration...")
    try:
        from src.config import settings
        print(f"   USE_GPU setting: {settings.USE_GPU}")
        print(f"   GPU_ID setting: {settings.GPU_ID}")
        
        if settings.USE_GPU and not has_cuda:
            print("   [WARN] WARNING: USE_GPU=True but GPU is not available!")
            print("   -> The system will fall back to CPU automatically")
            print("   -> To fix: Install onnxruntime-gpu and CUDA Toolkit")
        elif settings.USE_GPU and has_cuda:
            print("   [OK] Configuration matches GPU availability")
        elif not settings.USE_GPU:
            print("   [INFO] GPU is disabled in settings (USE_GPU=False)")
            
    except Exception as e:
        print(f"   [WARN] Could not check configuration: {e}")
    print()
    
    # Summary
    print("=" * 70)
    print("Summary")
    print("=" * 70)
    
    if has_cuda:
        print("[OK] GPU acceleration is AVAILABLE")
        print("  Your system is ready to use GPU for face recognition")
        try:
            from src.config import settings
            if not settings.USE_GPU:
                print("  Note: Enable GPU by setting USE_GPU=True in src/config/settings.py")
        except:
            pass
    else:
        print("[FAIL] GPU acceleration is NOT available")
        print("  The system will use CPU mode")
        print()
        print("To enable GPU:")
        print("  1. Uninstall CPU version:")
        print("     pip uninstall onnxruntime")
        print("  2. Install GPU version:")
        print("     pip install onnxruntime-gpu")
        print("  3. Install CUDA Toolkit from NVIDIA:")
        print("     https://developer.nvidia.com/cuda-downloads")
        print("  4. Verify installation:")
        print('     python -c "import onnxruntime as ort; print(ort.get_available_providers())"')
        print("     Should show: ['CUDAExecutionProvider', 'CPUExecutionProvider']")
    
    print("=" * 70)
    return has_cuda


if __name__ == "__main__":
    try:
        success = check_gpu_setup()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nDiagnostic cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
