"""
Script to check and display recent logs from Phase 1 execution.
"""
import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import settings

def check_logs():
    """Display recent log entries."""
    log_file = settings.LOG_DIR / 'face_recognition.log'
    
    print("=" * 70)
    print("Phase 1 Log Viewer")
    print("=" * 70)
    
    if not log_file.exists():
        print(f"\n[INFO] Log file not found: {log_file}")
        print("Run face_model_main.py first to generate logs.")
        return
    
    print(f"\nLog file: {log_file}")
    print(f"File size: {log_file.stat().st_size / 1024:.2f} KB")
    print("\n" + "-" * 70)
    print("Last 50 lines of log:")
    print("-" * 70)
    
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            # Show last 50 lines
            recent_lines = lines[-50:] if len(lines) > 50 else lines
            
            for line in recent_lines:
                print(line.rstrip())
        
        print("\n" + "-" * 70)
        print("\nKey indicators to look for:")
        print("  [INFO] - Normal operation messages")
        print("  'Face detected' - Face was found in frame")
        print("  'Embedding stored' - Embedding saved to database")
        print("  'Session Summary' - Final statistics")
        print("\n" + "=" * 70)
        
    except Exception as e:
        print(f"\n[ERROR] Failed to read log file: {e}")

if __name__ == "__main__":
    check_logs()
