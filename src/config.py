"""
Centralized Configuration for Auto CmdCam Daemon.
"""
from dataclasses import dataclass

@dataclass
class AppConfig:
    camera_index: int = 0
    target_fps: int = 15
    frame_width: int = 640
    frame_height: int = 480
    
    # HMI Debouncing & State Machine thresholds
    debounce_frames: int = 4        # Consecutive frames required for state CONFIRMED
    cooldown_seconds: float = 5.0   # Seconds to pause evaluation after lock request
    
    # MediaPipe Hands confidence thresholds
    min_detection_confidence: float = 0.7
    min_tracking_confidence: float = 0.7
    max_num_hands: int = 1
    
    # Target lock gesture: "FIST" or "OPEN_PALM"
    target_gesture: str = "FIST"
    
    # Debug / GUI preview mode flag
    debug_mode: bool = False

DEFAULT_CONFIG = AppConfig()
