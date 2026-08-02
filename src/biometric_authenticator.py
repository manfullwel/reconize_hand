"""
Hand Biometric Authenticator Module.

Validates incoming 3D hand landmarks against the user's forensic 
anthropometric signature profile.
"""
import os
import json
import math
import logging
from typing import List, Tuple, Dict, Any, Optional
from .geometry import Point3D
from .forensic_analyzer import extract_anthropometric_ratios

logger = logging.getLogger("AutoCmdCam.BiometricAuth")


class HandBiometricAuthenticator:
    def __init__(self, profile_path: str = "config/user_biometric_signature.json", max_z_score: float = 3.0):
        self.profile_path = profile_path
        self.max_z_score = max_z_score
        self.means: List[float] = []
        self.stds: List[float] = []
        self.authenticated_user: bool = False
        self.load_profile()

    def load_profile(self) -> bool:
        if os.path.exists(self.profile_path):
            try:
                with open(self.profile_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.means = data.get("means", [])
                    self.stds = data.get("stds", [])
                    if len(self.means) == 6 and len(self.stds) == 6:
                        self.authenticated_user = True
                        logger.info(f"Loaded Forensic Biometric Profile from {self.profile_path}")
                        return True
            except Exception as e:
                logger.warning(f"Could not load biometric profile {self.profile_path}: {e}")
        return False

    def authenticate_hand(self, landmarks: List[Point3D]) -> Tuple[bool, float]:
        """
        Authenticates incoming hand landmarks against the user's forensic signature.
        
        Returns:
            - is_authorized (bool): True if the hand belongs to the authorized user.
            - match_percentage (float): Match score percentage (0.0 to 100.0%).
        """
        if not self.authenticated_user or len(landmarks) < 21:
            # Fallback to permissive if no profile calibrated
            return True, 100.0

        ratios = extract_anthropometric_ratios(landmarks)
        if any(r == 0.0 for r in ratios):
            return False, 0.0

        # Calculate Mahalanobis Z-score distance across 6 ratios
        z_scores = [
            abs(ratios[i] - self.means[i]) / self.stds[i] for i in range(6)
        ]
        avg_z = sum(z_scores) / 6.0

        is_authorized = avg_z <= self.max_z_score
        match_percentage = max(0.0, min(100.0, (1.0 - (avg_z / (self.max_z_score * 2.0))) * 100.0))

        return is_authorized, match_percentage
