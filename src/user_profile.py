"""
User Hand Profile Calibration Module.

Manages loading and saving personalized anatomical thresholds for hand gesture 
recognition calibrations.
"""
import os
import json
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("AutoCmdCam.UserProfile")


class UserHandProfile:
    def __init__(self, profile_path: str = "config/user_hand_profile.json"):
        self.profile_path = profile_path
        self.max_tucked_thumb_middle_mcp_dist: float = 0.32
        self.min_thumb_on_index_dist: float = 0.35
        self.calibrated: bool = False
        self.load_profile()

    def load_profile(self) -> bool:
        if os.path.exists(self.profile_path):
            try:
                with open(self.profile_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.max_tucked_thumb_middle_mcp_dist = data.get("max_tucked_thumb_middle_mcp_dist", 0.32)
                    self.min_thumb_on_index_dist = data.get("min_thumb_on_index_dist", 0.35)
                    self.calibrated = data.get("calibrated", True)
                    logger.info(f"Loaded personal hand profile from {self.profile_path}")
                    return True
            except Exception as e:
                logger.warning(f"Could not load user profile {self.profile_path}: {e}")
        return False

    def save_profile(self, max_tucked: float, min_resting: float) -> bool:
        self.max_tucked_thumb_middle_mcp_dist = max_tucked
        self.min_thumb_on_index_dist = min_resting
        self.calibrated = True

        os.makedirs(os.path.dirname(self.profile_path), exist_ok=True)
        data = {
            "calibrated": True,
            "max_tucked_thumb_middle_mcp_dist": self.max_tucked_thumb_middle_mcp_dist,
            "min_thumb_on_index_dist": self.min_thumb_on_index_dist
        }
        try:
            with open(self.profile_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            logger.info(f"Saved personal hand profile to {self.profile_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to save user profile: {e}")
            return False
