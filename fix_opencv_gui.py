"""
Script to fix OpenCV GUI issue on Windows.
The problem is opencv-python-headless conflicts with opencv-python.
"""
import subprocess
import sys

def fix_opencv():
    """Uninstall headless and ensure regular opencv-python is installed."""
    print("=" * 70)
    print("Fixing OpenCV GUI Support on Windows")
    print("=" * 70)
    print("\nThe issue: opencv-python-headless was installed (no GUI support)")
    print("Solution: Uninstall headless version and keep opencv-python\n")
    
    try:
        # Uninstall headless version
        print("[1] Uninstalling opencv-python-headless...")
        subprocess.run(
            [sys.executable, "-m", "pip", "uninstall", "opencv-python-headless", "-y"],
            check=True
        )
        print("    [OK] Removed opencv-python-headless")
        
        # Ensure regular opencv-python is installed
        print("\n[2] Ensuring opencv-python is installed...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "opencv-python"],
            check=True
        )
        print("    [OK] opencv-python installed")
        
        # Test import
        print("\n[3] Testing OpenCV GUI support...")
        import cv2
        # Try to create a named window (tests GUI support)
        try:
            cv2.namedWindow('test', cv2.WINDOW_NORMAL)
            cv2.destroyWindow('test')
            print("    [SUCCESS] OpenCV GUI support is working!")
            print("\n" + "=" * 70)
            print("You can now enable GUI mode in src/config/settings.py")
            print("Set: ENABLE_GUI = True")
            print("=" * 70)
            return True
        except cv2.error:
            print("    [WARNING] GUI may not work. You can still use the system")
            print("    without GUI - watch console output for detection messages")
            return False
            
    except Exception as e:
        print(f"\n[ERROR] Failed to fix OpenCV: {e}")
        print("\nYou can still use the system without GUI.")
        print("The console output will show all detection activity.")
        return False

if __name__ == "__main__":
    fix_opencv()
