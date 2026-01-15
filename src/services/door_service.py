"""
Door service for Phase 3: Non-blocking, asynchronous door unlock trigger.
"""
import logging
import threading
import time
from typing import Optional, Callable
from datetime import datetime

logger = logging.getLogger(__name__)


class DoorService:
    """
    Service for door control (unlock/lock).
    
    Door trigger must be:
    - Non-blocking
    - Asynchronous
    
    This service abstracts the door logic and can be extended to interface
    with actual hardware (GPIO, relay, API, etc.).
    """
    
    def __init__(self, unlock_duration_seconds: float = 5.0,
                 callback: Optional[Callable] = None):
        """
        Initialize door service.
        
        Args:
            unlock_duration_seconds: How long to keep door unlocked (default: 5 seconds)
            callback: Optional callback function to trigger actual door unlock
                     Signature: callback(unlock_duration: float) -> None
        """
        self.unlock_duration = unlock_duration_seconds
        self.callback = callback
        self.is_unlocked = False
        self._lock = threading.Lock()
        self._unlock_thread: Optional[threading.Thread] = None
        
        logger.info(f"DoorService initialized: Unlock duration = {self.unlock_duration}s")
    
    def unlock(self, duration: Optional[float] = None) -> bool:
        """
        Unlock door asynchronously.
        
        This method is non-blocking - it starts a background thread to handle
        the unlock operation.
        
        Args:
            duration: How long to keep door unlocked (default: from initialization)
            
        Returns:
            True if unlock triggered successfully, False otherwise
        """
        unlock_duration = duration or self.unlock_duration
        
        with self._lock:
            if self.is_unlocked:
                logger.debug("Door is already unlocked")
                return True
            
            # Start unlock in background thread (non-blocking)
            self._unlock_thread = threading.Thread(
                target=self._unlock_async,
                args=(unlock_duration,),
                daemon=True,
                name="DoorUnlock"
            )
            self._unlock_thread.start()
            logger.info(f"Door unlock triggered (duration: {unlock_duration}s)")
            return True
    
    def _unlock_async(self, duration: float):
        """
        Internal method to handle async door unlock.
        
        This runs in a separate thread to keep the main processing loop non-blocking.
        
        Args:
            duration: How long to keep door unlocked
        """
        try:
            # Set unlocked state
            with self._lock:
                self.is_unlocked = True
            
            # Trigger actual door unlock (via callback or hardware interface)
            if self.callback:
                try:
                    self.callback(duration)
                except Exception as e:
                    logger.error(f"Error in door unlock callback: {e}")
            else:
                # Default behavior: log the unlock (for testing)
                logger.info(f"[DOOR UNLOCK] Door unlocked for {duration}s (mock mode)")
            
            # Wait for unlock duration
            time.sleep(duration)
            
            # Lock door again
            with self._lock:
                self.is_unlocked = False
            
            # Trigger door lock (if callback supports it)
            logger.info("[DOOR LOCK] Door locked")
            
        except Exception as e:
            logger.error(f"Error in door unlock async: {e}")
            with self._lock:
                self.is_unlocked = False
    
    def is_door_unlocked(self) -> bool:
        """Check if door is currently unlocked."""
        with self._lock:
            return self.is_unlocked
    
    def force_lock(self):
        """Force lock door immediately (emergency)."""
        with self._lock:
            self.is_unlocked = False
            logger.warning("[DOOR LOCK] Door force locked")
    
    def set_callback(self, callback: Callable):
        """
        Set callback function for door unlock.
        
        Args:
            callback: Function to call for door unlock
                     Signature: callback(unlock_duration: float) -> None
        """
        self.callback = callback
        logger.info("Door unlock callback set")


def mock_door_unlock_callback(duration: float):
    """
    Mock callback for door unlock (for testing).
    
    This can be replaced with actual hardware interface:
    - GPIO pin control (Raspberry Pi)
    - Relay control
    - API call to door controller
    - Serial communication
    
    Args:
        duration: Unlock duration in seconds
    """
    logger.info(f"[MOCK] Door unlock callback called: duration={duration}s")
    # TODO: Implement actual hardware control here
    # Example for GPIO (Raspberry Pi):
    # import RPi.GPIO as GPIO
    # GPIO.output(DOOR_RELAY_PIN, GPIO.HIGH)  # Unlock
    # time.sleep(duration)
    # GPIO.output(DOOR_RELAY_PIN, GPIO.LOW)   # Lock
