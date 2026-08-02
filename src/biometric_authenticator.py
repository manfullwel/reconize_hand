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
from .biometric_vault import decrypt_biometric, migrate_legacy_to_vault

logger = logging.getLogger("AutoCmdCam.BiometricAuth")


class HandBiometricAuthenticator:
    def __init__(self, profile_path: str = "config/user_biometric_signature.json", max_z_score: float = 3.0):
        # profile_path kept for API compatibility but is no longer used directly —
        # the vault handles all I/O through AES-256-GCM encryption.
        self.max_z_score = max_z_score
        self.means: List[float] = []
        self.stds: List[float] = []
        self.authenticated_user: bool = False

        # One-shot migration: if a legacy plaintext JSON exists, encrypt it now
        migrate_legacy_to_vault()
        self.load_profile()

    def load_profile(self) -> bool:
        """Loads the biometric profile from the local encrypted vault."""
        try:
            data = decrypt_biometric()
            if data is None:
                logger.info(
                    "No biometric vault found — operating in permissive mode. "
                    "Run --scan-hand to calibrate your personal biometric profile."
                )
                return False

            self.means = data.get("means", [])
            self.stds  = data.get("stds", [])
            if len(self.means) == 6 and len(self.stds) == 6:
                self.authenticated_user = True
                logger.info("Biometric profile loaded from encrypted vault.")
                return True

        except Exception as exc:
            logger.warning("Could not load biometric vault: %s", exc)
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
