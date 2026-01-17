"""
CUDA DLL Diagnostic Script

This script diagnoses CUDA DLL issues, specifically the missing cublasLt64_12.dll error.
It checks CUDA installation, DLL availability, PATH configuration, and provides fix instructions.
"""
import os
import sys
import subprocess
from pathlib import Path
import platform

def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)

def print_status(status, message):
    """Print a status message with formatting."""
    symbols = {
        "OK": "[OK]",
        "FAIL": "[FAIL]",
        "WARN": "[WARN]",
        "INFO": "[INFO]"
    }
    symbol = symbols.get(status, "[*]")
    print(f"  {symbol} {message}")

def find_dll_in_paths(dll_name, search_paths):
    """Search for a DLL in multiple paths."""
    found_paths = []
    for path in search_paths:
        dll_path = Path(path) / dll_name
        if dll_path.exists():
            found_paths.append(str(dll_path))
    return found_paths

def check_cuda_installation():
    """Check CUDA Toolkit installation."""
    print_section("CUDA Toolkit Installation Check")
    
    # Common CUDA installation paths on Windows
    cuda_paths = [
        Path("C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA"),
        Path("C:/Program Files (x86)/NVIDIA GPU Computing Toolkit/CUDA"),
        Path(os.environ.get("CUDA_PATH", "")),
        Path(os.environ.get("CUDA_PATH_V12_0", "")),
        Path(os.environ.get("CUDA_PATH_V12_1", "")),
        Path(os.environ.get("CUDA_PATH_V12_2", "")),
        Path(os.environ.get("CUDA_PATH_V12_3", "")),
        Path(os.environ.get("CUDA_PATH_V12_4", "")),
        Path(os.environ.get("CUDA_PATH_V13_0", "")),
        Path(os.environ.get("CUDA_PATH_V13_1", "")),
        Path(os.environ.get("CUDA_PATH_V11_8", "")),
    ]
    
    # Filter out empty paths
    cuda_paths = [p for p in cuda_paths if p and p.exists()]
    
    found_installations = []
    for cuda_base in cuda_paths:
        if cuda_base.exists() and cuda_base.is_dir():
            # Look for version subdirectories
            for version_dir in cuda_base.iterdir():
                if version_dir.is_dir() and version_dir.name.startswith("v"):
                    found_installations.append(version_dir)
    
    if found_installations:
        print_status("OK", f"Found {len(found_installations)} CUDA installation(s):")
        for install in found_installations:
            print(f"    - {install}")
            # Check for bin directory
            bin_dir = install / "bin"
            if bin_dir.exists():
                print(f"      Bin directory: {bin_dir}")
            else:
                print(f"      [WARN] Bin directory not found")
        return found_installations
    else:
        print_status("FAIL", "No CUDA Toolkit installation found in standard locations")
        print("    Checked paths:")
        for path in cuda_paths:
            if path:
                print(f"      - {path}")
        return []

def check_cuda_dlls(cuda_installations):
    """Check for required CUDA DLLs."""
    print_section("CUDA DLL Availability Check")
    
    # Required DLLs for ONNX Runtime CUDA provider
    # Check for CUDA 12.x (most common for ONNX Runtime)
    required_dlls_12 = [
        "cublasLt64_12.dll",  # The one that's missing
        "cublas64_12.dll",
        "cudart64_12.dll",
        "cufft64_12.dll",
        "curand64_12.dll",
        "cusolver64_12.dll",
        "cusparse64_12.dll",
    ]
    
    # Check for CUDA 13.x (newer versions)
    dll_13 = [
        "cublasLt64_13.dll",
        "cublas64_13.dll",
        "cudart64_13.dll",
        "cufft64_13.dll",
    ]
    
    # Also check for 11.x versions
    dll_11 = [
        "cublasLt64_11.dll",
        "cublas64_11.dll",
        "cudart64_11.dll",
    ]
    
    all_dlls = required_dlls_12 + dll_11 + dll_13
    
    # Search paths
    search_paths = []
    
    # Add CUDA bin directories
    for install in cuda_installations:
        bin_dir = install / "bin"
        if bin_dir.exists():
            search_paths.append(bin_dir)
    
    # Add system PATH
    system_path = os.environ.get("PATH", "").split(os.pathsep)
    search_paths.extend([Path(p) for p in system_path if p])
    
    # Add common Windows system directories
    search_paths.extend([
        Path("C:/Windows/System32"),
        Path("C:/Windows/SysWOW64"),
    ])
    
    # Check each DLL
    found_dlls = {}
    missing_dlls = []
    
    for dll in all_dlls:
        found = find_dll_in_paths(dll, search_paths)
        if found:
            found_dlls[dll] = found
            print_status("OK", f"{dll} found:")
            for path in found:
                print(f"      -> {path}")
        else:
            missing_dlls.append(dll)
            if dll in required_dlls_12:
                print_status("FAIL", f"{dll} NOT FOUND (required)")
            else:
                print_status("WARN", f"{dll} not found (optional)")
    
    # Special check for the problematic DLL
    if "cublasLt64_12.dll" in missing_dlls:
        print("\n  [CRITICAL] cublasLt64_12.dll is missing!")
        print("    This is the DLL causing your error.")
        print("    ONNX Runtime CUDA provider requires this DLL to function.")
        
        # Check if CUDA 13.x is installed instead
        has_cuda13 = any("cublasLt64_13" in dll and dll in found_dlls for dll in found_dlls.keys())
        if has_cuda13:
            print("\n  [WARN] VERSION MISMATCH DETECTED!")
            print("    You have CUDA 13.x installed, but ONNX Runtime expects CUDA 12.x")
            print("    This is a version compatibility issue.")
            print("    Solutions:")
            print("      1. Install CUDA 12.x alongside CUDA 13.x")
            print("      2. Or use a newer version of ONNX Runtime that supports CUDA 13.x")
            print("      3. Or downgrade to CUDA 12.x")
    
    return found_dlls, missing_dlls

def check_environment_path():
    """Check PATH environment variable for CUDA directories."""
    print_section("PATH Environment Variable Check")
    
    path_var = os.environ.get("PATH", "")
    path_dirs = [Path(p) for p in path_var.split(os.pathsep) if p]
    
    cuda_paths = []
    for path_dir in path_dirs:
        if "cuda" in path_dir.as_posix().lower():
            cuda_paths.append(path_dir)
    
    if cuda_paths:
        print_status("OK", f"Found {len(cuda_paths)} CUDA-related path(s):")
        for path in cuda_paths:
            exists = "[OK]" if path.exists() else "[FAIL] (does not exist)"
            print(f"    {exists} {path}")
    else:
        print_status("WARN", "No CUDA directories found in PATH")
        print("    This might be why DLLs cannot be found!")
    
    # Check if cublasLt64_12.dll would be found via PATH
    test_dll = "cublasLt64_12.dll"
    found_in_path = False
    for path_dir in path_dirs:
        if (path_dir / test_dll).exists():
            print_status("OK", f"{test_dll} accessible via PATH: {path_dir}")
            found_in_path = True
            break
    
    if not found_in_path:
        print_status("FAIL", f"{test_dll} is NOT accessible via PATH")
    
    return cuda_paths

def check_onnxruntime_version():
    """Check ONNX Runtime version and CUDA requirements."""
    print_section("ONNX Runtime Version & CUDA Requirements")
    
    try:
        import onnxruntime as ort
        version = ort.__version__
        print_status("OK", f"ONNX Runtime version: {version}")
        
        # Get available providers
        providers = ort.get_available_providers()
        print(f"    Available providers: {providers}")
        
        has_cuda = 'CUDAExecutionProvider' in providers
        if has_cuda:
            print_status("OK", "CUDAExecutionProvider is available")
        else:
            print_status("FAIL", "CUDAExecutionProvider is NOT available")
        
        # Check ONNX Runtime installation location
        ort_path = Path(ort.__file__).parent
        print(f"    Installation path: {ort_path}")
        
        # Check for CUDA provider DLL
        cuda_provider_dll = ort_path / "capi" / "onnxruntime_providers_cuda.dll"
        if cuda_provider_dll.exists():
            print_status("OK", f"CUDA provider DLL found: {cuda_provider_dll}")
        else:
            print_status("WARN", f"CUDA provider DLL not found at expected location")
        
        # ONNX Runtime CUDA version requirements
        print("\n  ONNX Runtime CUDA Version Requirements:")
        print("    - ONNX Runtime 1.16+ typically requires CUDA 11.8 or 12.x")
        print("    - The 'cublasLt64_12.dll' suggests CUDA 12.x is expected")
        print("    - Check: https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html")
        
        return version, has_cuda
        
    except ImportError:
        print_status("FAIL", "ONNX Runtime is not installed")
        return None, False
    except Exception as e:
        print_status("FAIL", f"Error checking ONNX Runtime: {e}")
        return None, False

def check_nvidia_driver():
    """Check NVIDIA driver installation."""
    print_section("NVIDIA Driver Check")
    
    try:
        # Try to run nvidia-smi
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=driver_version,name", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            print_status("OK", "NVIDIA driver detected:")
            for line in lines:
                if line.strip():
                    parts = line.split(',')
                    if len(parts) >= 2:
                        driver = parts[0].strip()
                        gpu = parts[1].strip()
                        print(f"    Driver: {driver}")
                        print(f"    GPU: {gpu}")
            return True
        else:
            print_status("WARN", "nvidia-smi command failed")
            print(f"    Error: {result.stderr}")
            return False
            
    except FileNotFoundError:
        print_status("FAIL", "nvidia-smi not found in PATH")
        print("    NVIDIA drivers may not be installed or not in PATH")
        return False
    except Exception as e:
        print_status("WARN", f"Could not check NVIDIA driver: {e}")
        return False

def get_fix_instructions(cuda_installations, missing_dlls, cuda_in_path):
    """Provide specific fix instructions based on findings."""
    print_section("Fix Instructions")
    
    has_cuda_install = len(cuda_installations) > 0
    missing_cublas = "cublasLt64_12.dll" in missing_dlls
    
    # Check if CUDA 13.x is installed
    has_cuda13 = any("v13" in str(install) for install in cuda_installations)
    
    if has_cuda13 and missing_cublas:
        print_status("INFO", "SOLUTION 1: Install CUDA 12.x (Recommended)")
        print("""
    You have CUDA 13.1 installed, but ONNX Runtime requires CUDA 12.x DLLs.
    
    BEST SOLUTION: Install CUDA 12.x alongside CUDA 13.1:
    
    1. Download CUDA Toolkit 12.4 (latest 12.x version) from:
       https://developer.nvidia.com/cuda-12-4-0-download-archive
    
    2. During installation:
       [*] Choose "Custom" installation
       [*] Keep CUDA 13.1 installed (don't uninstall it)
       [*] Install CUDA 12.4 to a different location or let it install normally
       [*] Make sure "Add to PATH" is selected
    
    3. After installation, you should have both:
       - C:\\Program Files\\NVIDIA GPU Computing Toolkit\\CUDA\\v13.1
       - C:\\Program Files\\NVIDIA GPU Computing Toolkit\\CUDA\\v12.4
    
    4. Restart your computer
    
    5. Verify CUDA 12.x DLLs are available:
       python diagnose_cuda_dll.py
       Should show: cublasLt64_12.dll found
        """)
        
        print_status("INFO", "SOLUTION 2: Update ONNX Runtime (Alternative)")
        print("""
    ALTERNATIVE: Try a newer version of ONNX Runtime that might support CUDA 13.x:
    
    1. Check latest ONNX Runtime version:
       https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html
    
    2. Update ONNX Runtime:
       pip install --upgrade onnxruntime-gpu
    
    3. Note: As of early 2024, ONNX Runtime typically requires CUDA 12.x
       CUDA 13.x support may not be available yet.
    
    4. If this doesn't work, use SOLUTION 1 (install CUDA 12.x)
        """)
        
        print_status("INFO", "SOLUTION 3: Check PATH Priority")
        if cuda_installations:
            cuda12_path = Path("C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v12.4/bin")
            cuda13_path = cuda_installations[0] / "bin"
            print(f"""
    If you install CUDA 12.x, make sure its bin directory comes BEFORE CUDA 13.1 in PATH:
    
    Current CUDA 13.1 path: {cuda13_path}
    Expected CUDA 12.x path: {cuda12_path}
    
    PATH order matters! CUDA 12.x bin should be listed before CUDA 13.1 bin.
        """)
    
    elif not has_cuda_install:
        print_status("INFO", "SOLUTION 1: Install CUDA Toolkit")
        print("""
    1. Download CUDA Toolkit 12.x from NVIDIA:
       https://developer.nvidia.com/cuda-downloads
    
    2. During installation, make sure to:
       [*] Select "Add to PATH" option
       [*] Install all components (especially CUDA libraries)
    
    3. After installation, restart your computer
    
    4. Verify installation:
       - Check: C:\\Program Files\\NVIDIA GPU Computing Toolkit\\CUDA\\v12.x\\bin
       - Should contain cublasLt64_12.dll
        """)
    
    elif missing_cublas:
        print_status("INFO", "SOLUTION 2: Add CUDA to PATH")
        print(f"""
    CUDA is installed but DLLs are not accessible. Add CUDA bin directory to PATH:
    
    1. Find your CUDA installation (found: {cuda_installations[0] if cuda_installations else 'Not found'})
    
    2. Add to PATH:
       - Open System Properties -> Environment Variables
       - Edit "Path" variable
       - Add: C:\\Program Files\\NVIDIA GPU Computing Toolkit\\CUDA\\v12.x\\bin
       (Replace v12.x with your actual version)
    
    3. Restart your terminal/IDE after changing PATH
    
    4. Verify:
       python -c "import os; print('cublasLt64_12.dll' in [f for p in os.environ['PATH'].split(';') for f in os.listdir(p) if os.path.isdir(p)])"
        """)
        
        if cuda_installations:
            bin_path = cuda_installations[0] / "bin"
            if bin_path.exists():
                print(f"\n    Quick fix (PowerShell - current session only):")
                print(f"    $env:PATH += \";{bin_path}\"")
                print(f"\n    Or add permanently:")
                print(f"    [Environment]::SetEnvironmentVariable('PATH', $env:PATH + ';{bin_path}', 'User')")
    
    print_status("INFO", "SOLUTION 3: Verify ONNX Runtime GPU Installation")
    print("""
    1. Uninstall current ONNX Runtime:
       pip uninstall onnxruntime onnxruntime-gpu -y
    
    2. Install GPU version:
       pip install onnxruntime-gpu
    
    3. Verify:
       python -c "import onnxruntime as ort; print(ort.get_available_providers())"
       Should show: ['CUDAExecutionProvider', 'CPUExecutionProvider']
    """)
    
    print_status("INFO", "SOLUTION 4: Check CUDA Version Compatibility")
    print("""
    ONNX Runtime GPU requires specific CUDA versions:
    
    - Check your ONNX Runtime version requirements:
      https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html
    
    - Common requirements:
      * ONNX Runtime 1.16-1.18: CUDA 11.8 or 12.0-12.2
      * ONNX Runtime 1.19+: CUDA 12.0-12.4
    
    - If versions don't match:
      * Either upgrade/downgrade CUDA Toolkit
      * Or install compatible ONNX Runtime version
    """)

def main():
    """Run all diagnostic checks."""
    print("=" * 80)
    print("  CUDA DLL Diagnostic Tool")
    print("  Diagnosing: Missing cublasLt64_12.dll error")
    print("=" * 80)
    
    # Run all checks
    cuda_installations = check_cuda_installation()
    found_dlls, missing_dlls = check_cuda_dlls(cuda_installations)
    cuda_paths = check_environment_path()
    ort_version, has_cuda = check_onnxruntime_version()
    driver_ok = check_nvidia_driver()
    
    # Summary
    print_section("Diagnostic Summary")
    
    issues = []
    if not cuda_installations:
        issues.append("CUDA Toolkit not found")
    if "cublasLt64_12.dll" in missing_dlls:
        issues.append("cublasLt64_12.dll is missing")
    if not cuda_paths:
        issues.append("CUDA not in PATH")
    if not has_cuda:
        issues.append("CUDAExecutionProvider not available")
    
    if issues:
        print_status("FAIL", "Issues found:")
        for issue in issues:
            print(f"    [X] {issue}")
    else:
        print_status("OK", "No major issues detected")
    
    # Provide fix instructions
    get_fix_instructions(cuda_installations, missing_dlls, len(cuda_paths) > 0)
    
    print("\n" + "=" * 80)
    print("  Diagnostic Complete")
    print("=" * 80)
    
    return len(issues) == 0

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nDiagnostic cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
