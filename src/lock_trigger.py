"""
Platform-Agnostic Workstation Locking Module.

On Windows: Calls ctypes.windll.user32.LockWorkStation() directly.
On Linux: Fallbacks to loginctl lock-session / xdg-screensaver lock.
"""
import sys
import os
import subprocess
import logging

logger = logging.getLogger("AutoCmdCam.LockTrigger")


def lock_workstation() -> bool:
    """
    Requests workstation locking from the operating system.
    Returns True if the lock request was successfully posted to the OS API.
    """
    platform = sys.platform
    
    if platform == "win32":
        try:
            import ctypes
            # LockWorkStation initiates workstation locking asynchronously via user32.dll
            result = ctypes.windll.user32.LockWorkStation()
            if result != 0:
                logger.info("[SUCCESS] Win32 LockWorkStation() request posted successfully.")
                return True
            else:
                logger.error("[ERROR] Win32 LockWorkStation() returned 0 (failed).")
                return False
        except Exception as e:
            logger.error(f"[EXCEPT] Exception while calling LockWorkStation(): {e}")
            return False
            
    elif platform.startswith("linux"):
        try:
            # Try loginctl first (systemd)
            res = subprocess.run(["loginctl", "lock-session"], capture_output=True)
            if res.returncode == 0:
                logger.info("[SUCCESS] Linux loginctl lock-session executed.")
                return True
            # Fallback to xdg-screensaver
            res_xdg = subprocess.run(["xdg-screensaver", "lock"], capture_output=True)
            if res_xdg.returncode == 0:
                logger.info("[SUCCESS] Linux xdg-screensaver lock executed.")
                return True
        except Exception as e:
            logger.error(f"[EXCEPT] Linux lock command exception: {e}")
            return False
            
    elif platform == "darwin":
        try:
            res = subprocess.run(["pmset", "displaysleepnow"], capture_output=True)
            if res.returncode == 0:
                logger.info("[SUCCESS] macOS displaysleepnow executed.")
                return True
        except Exception as e:
            logger.error(f"[EXCEPT] macOS lock command exception: {e}")
            return False

    logger.error(f"[UNSUPPORTED] Workstation locking not supported on platform: {platform}")
    return False
