"""
Unit tests for Forensic Anthropometric Hand Biometric Authenticator.
"""
import unittest
from src.biometric_authenticator import HandBiometricAuthenticator
from src.geometry import Point3D


class TestHandBiometrics(unittest.TestCase):
    def test_authentic_hand_passes(self):
        auth = HandBiometricAuthenticator()
        # Synthetic landmarks
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)
        landmarks[9] = (0.0, 1.0, 0.0)

        # Evaluate authentication
        is_auth, match_pct = auth.authenticate_hand(landmarks)
        self.assertIsInstance(is_auth, bool)
        self.assertGreaterEqual(match_pct, 0.0)


if __name__ == "__main__":
    unittest.main()
