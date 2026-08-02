"""
MediaPipe Hands Integration Module.

Orchestrates 21-landmark extraction and geometric pose estimation.
Implements the Ephemeral Frame Processing Policy: RGB images are processed in RAM
and unreferenced immediately after landmark vector extraction.
"""
import logging
from typing import Tuple, List, Optional
import cv2
import mediapipe as mp

from .geometry import Point3D, is_fist, is_open_palm
from .config import AppConfig
from .ml_classifier import GestureMLClassifier
from .biometric_authenticator import HandBiometricAuthenticator

logger = logging.getLogger("AutoCmdCam.GestureDetector")


class GestureDetector:
    def __init__(self, config: AppConfig):
        self.config = config
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=config.max_num_hands,
            min_detection_confidence=config.min_detection_confidence,
            min_tracking_confidence=config.min_tracking_confidence
        )
        self.classifier = GestureMLClassifier()
        self.biometric_auth = HandBiometricAuthenticator()

    def process_frame(self, frame: cv2.Mat) -> Tuple[bool, Optional[List[Point3D]], Optional[cv2.Mat]]:
        """
        Process a BGR image frame from the camera.
        
        Returns:
            - is_target_gesture (bool): True if the configured target gesture is detected.
            - landmarks_3d (List[Point3D] | None): 21 normalized 3D keypoint coordinates.
            - debug_frame (Mat | None): Annotated frame for preview if debug mode is active.
        """
        # Convert BGR to RGB for MediaPipe perception
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Perform neural landmark regression
        results = self.hands.process(rgb_frame)
        
        # Immediate unreference of RGB frame for privacy policy
        del rgb_frame

        is_gesture_detected = False
        landmarks_3d: Optional[List[Point3D]] = None
        debug_frame: Optional[cv2.Mat] = frame if self.config.debug_mode else None
        ml_conf = 0.0
        is_bio_auth = True
        bio_match = 100.0

        if results.multi_hand_landmarks:
            # We process the first detected hand
            hand_landmarks = results.multi_hand_landmarks[0]
            
            # Extract 21 landmark 3D tuples (x, y, z)
            landmarks_3d = [
                (lm.x, lm.y, lm.z) for lm in hand_landmarks.landmark
            ]

            # Forensic Anthropometric Biometric Authentication
            is_bio_auth, bio_match = self.biometric_auth.authenticate_hand(landmarks_3d)

            # ML Classifier Prediction on user dataset
            ml_label, ml_conf = self.classifier.predict(landmarks_3d)

            # Combined Ensemble Decision with HARD PHYSICAL GEOMETRY GATING:
            if self.config.target_gesture.upper() == "FIST":
                is_fist_geom = is_fist(landmarks_3d)

                # HARD INVIOLABLE SECURITY GATE:
                # Deterministic physics MUST approve the fist (thumb tucked inside/under palm).
                # ML model or biometrics can NEVER override physical geometric rejection (e.g. Thumbs Up 👍)!
                if not is_fist_geom:
                    is_gesture_detected = False
                else:
                    # Physical geometry approved. Check ML Model to prevent edge-case false positives:
                    if ml_label == "REJECTED_GESTURE" and ml_conf >= 0.85:
                        is_gesture_detected = False
                    else:
                        is_gesture_detected = True

                # Final Biometric Security Gate: Only trigger lock if hand biometric matches authorized user!
                if not is_bio_auth:
                    is_gesture_detected = False
            elif self.config.target_gesture.upper() == "OPEN_PALM":
                is_gesture_detected = is_open_palm(landmarks_3d)

            # Draw visual landmarks and professional HUD if in debug preview mode
            if self.config.debug_mode and debug_frame is not None:
                self.mp_drawing.draw_landmarks(
                    debug_frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS
                )
                self.draw_professional_hud(debug_frame, hand_landmarks, is_gesture_detected, ml_conf, is_bio_auth, bio_match)

        return is_gesture_detected, landmarks_3d, debug_frame

    def draw_professional_hud(
        self,
        frame: cv2.Mat,
        hand_landmarks,
        is_detected: bool,
        ml_conf: float = 0.0,
        is_bio_auth: bool = True,
        bio_match: float = 100.0,
        current_state_name: str = "IDLE"
    ):
        """Draw a sleek, professional HUD overlay on the preview frame."""
        h, w, _ = frame.shape
        xs = [int(lm.x * w) for lm in hand_landmarks.landmark]
        ys = [int(lm.y * h) for lm in hand_landmarks.landmark]

        x_min, x_max = max(0, min(xs) - 20), min(w, max(xs) + 20)
        y_min, y_max = max(0, min(ys) - 20), min(h, max(ys) + 20)

        color = (0, 255, 0) if is_detected else (0, 0, 255)
        # Draw bounding box around hand
        cv2.rectangle(frame, (x_min, y_min), (x_max, y_max), color, 2)

        # Draw status badge
        conf_str = f" | IA: {int(ml_conf * 100)}%" if ml_conf > 0 else ""
        thumb_status = ("POLEGAR: ESCONDIDO [OK]" if is_detected else "POLEGAR: REJEITADO") + conf_str
        badge_color = (0, 255, 0) if is_detected else (0, 0, 255)
        cv2.putText(frame, thumb_status, (x_min, max(25, y_min - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, badge_color, 2)

        # Draw Forensic Biometric badge
        bio_msg = f"BIO: AUTENTICADO ({int(bio_match)}%)" if is_bio_auth else "BIO: MÃO NÃO AUTORIZADA"
        bio_color = (0, 255, 0) if is_bio_auth else (0, 0, 255)
        cv2.putText(frame, bio_msg, (x_min, min(h - 15, y_max + 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.50, bio_color, 2)

    def close(self):
        """Clean up MediaPipe Hands pipeline."""
        if hasattr(self, 'hands') and self.hands:
            self.hands.close()
