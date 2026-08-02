"""
Camera Acquisition Module adhering to Ephemeral Frame Processing Policy.

Frames exist exclusively in volatile CPU RAM during perception processing 
and are immediately discarded after landmark extraction.
"""
import time
import logging
from typing import Optional, Generator, Tuple
import cv2

logger = logging.getLogger("AutoCmdCam.Camera")


class CameraCapture:
    def __init__(self, camera_index: int = 0, width: int = 640, height: int = 480, target_fps: int = 15):
        self.camera_index = camera_index
        self.width = width
        self.height = height
        self.target_fps = target_fps
        self.frame_interval = 1.0 / target_fps
        self.cap: Optional[cv2.VideoCapture] = None

    def start(self) -> bool:
        """Initialize OpenCV VideoCapture device."""
        logger.info(f"Opening camera index {self.camera_index} ({self.width}x{self.height} @ {self.target_fps} FPS)...")
        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW if cv2.os.name == 'nt' else cv2.CAP_ANY)
        
        if not self.cap.isOpened():
            logger.error(f"Failed to open camera index {self.camera_index}")
            return False
            
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        logger.info("Camera initialized successfully.")
        return True

    def read_frame(self) -> Tuple[bool, Optional[cv2.Mat]]:
        """Read a single frame from the camera stream."""
        if self.cap is None or not self.cap.isOpened():
            return False, None
            
        ret, frame = self.cap.read()
        if not ret or frame is None:
            return False, None
            
        return True, frame

    def release(self):
        """Release camera hardware resources."""
        if self.cap is not None:
            self.cap.release()
            self.cap = None
            logger.info("Camera device released.")
