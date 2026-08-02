"""
Unit tests for geometry vector calculations and pose estimation.
"""
import unittest
import math
from src.geometry import (
    euclidean_distance_3d,
    calculate_angle_3d,
    is_fist,
    is_open_palm,
    Point3D
)


class TestGeometry(unittest.TestCase):

    def test_euclidean_distance_3d(self):
        p1 = (0.0, 0.0, 0.0)
        p2 = (3.0, 4.0, 0.0)
        self.assertAlmostEqual(euclidean_distance_3d(p1, p2), 5.0)

    def test_calculate_angle_3d(self):
        # Right angle (90 degrees)
        p1 = (1.0, 0.0, 0.0)
        p2 = (0.0, 0.0, 0.0)
        p3 = (0.0, 1.0, 0.0)
        self.assertAlmostEqual(calculate_angle_3d(p1, p2, p3), 90.0)

        # Straight line (180 degrees)
        p1 = (-1.0, 0.0, 0.0)
        p2 = (0.0, 0.0, 0.0)
        p3 = (1.0, 0.0, 0.0)
        self.assertAlmostEqual(calculate_angle_3d(p1, p2, p3), 180.0)

    def test_is_fist_synthetic(self):
        # Construct synthetic fist: fingertips (8, 12, 16, 20) are very close to wrist (0)
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        # Set wrist to (0, 0, 0)
        landmarks[0] = (0.0, 0.0, 0.0)
        # Set Middle MCP to (0, 1.0, 0) -> scale = 1.0
        landmarks[9] = (0.0, 1.0, 0.0)
        landmarks[5] = (-0.3, 0.9, 0.0)   # Index MCP
        landmarks[17] = (0.3, 0.9, 0.0)   # Pinky MCP
        
        # MCP joints
        for mcp in [5, 9, 13, 17]:
            if mcp not in [5, 17]:
                landmarks[mcp] = (0.0, 1.0, 0.0)
            
        # Fingertips placed close to wrist (curled in)
        for tip in [8, 12, 16, 20]:
            landmarks[tip] = (0.0, 0.2, 0.0)

        # Thumb tucked near Index MCP
        landmarks[2] = (-0.2, 0.5, 0.0)  # THUMB_MCP
        landmarks[3] = (-0.1, 0.4, 0.0)  # THUMB_IP
        landmarks[4] = (0.0, 0.3, 0.0)   # THUMB_TIP close to wrist/index

        self.assertTrue(is_fist(landmarks))

    def test_is_fist_thumb_extended_returns_false(self):
        # Construct synthetic pose: 4 main fingers curled, but thumb is extended in "Thumbs Up" (joinha)
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)
        landmarks[9] = (0.0, 1.0, 0.0)  # Middle MCP (scale = 1.0)
        landmarks[5] = (0.0, 1.0, 0.0)  # Index MCP
        landmarks[6] = (0.0, 0.7, 0.0)  # Index PIP
        landmarks[10] = (0.0, 0.7, 0.0) # Middle PIP
        
        for mcp in [5, 9, 13, 17]:
            landmarks[mcp] = (0.0, 1.0, 0.0)
            
        for tip in [8, 12, 16, 20]:
            landmarks[tip] = (0.0, 0.2, 0.0)

        # Thumb extended out/upwards (Thumbs up / Joinha)
        landmarks[2] = (0.3, 0.4, 0.0)   # THUMB_MCP
        landmarks[3] = (0.4, 0.7, 0.0)   # THUMB_IP
        landmarks[4] = (0.5, 1.0, 0.0)   # THUMB_TIP extended far from wrist and index PIP

        self.assertFalse(is_fist(landmarks))

    def test_is_fist_thumb_loose_side_returns_false(self):
        # Construct synthetic pose: 4 main fingers curled, but thumb is loose to the side (not tucked)
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)
        landmarks[9] = (0.0, 1.0, 0.0)
        landmarks[5] = (0.0, 1.0, 0.0)
        
        for mcp in [5, 9, 13, 17]:
            landmarks[mcp] = (0.0, 1.0, 0.0)
            
        for tip in [8, 12, 16, 20]:
            landmarks[tip] = (0.0, 0.2, 0.0)

        # Thumb resting loose to the side (d_thumb_wrist > 0.60, d_thumb_index_mcp > 0.40)
        landmarks[2] = (0.5, 0.5, 0.0)   # THUMB_MCP
        landmarks[3] = (0.7, 0.5, 0.0)   # THUMB_IP
        landmarks[4] = (0.9, 0.5, 0.0)   # THUMB_TIP loose to side

        self.assertFalse(is_fist(landmarks))

    def test_is_fist_thumb_on_top_of_index_returns_false(self):
        # Construct synthetic pose: 4 main fingers curled, but thumb is resting on top of index finger
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)
        landmarks[9] = (0.0, 1.0, 0.0)    # Middle MCP (scale = 1.0)
        landmarks[13] = (0.4, 0.9, 0.0)   # Ring MCP
        landmarks[5] = (-0.3, 0.9, 0.0)   # Index MCP
        landmarks[6] = (-0.3, 0.7, 0.0)   # Index PIP
        
        for mcp in [5, 9, 13, 17]:
            landmarks[mcp] = (0.0, 1.0, 0.0)
            
        for tip in [8, 12, 16, 20]:
            landmarks[tip] = (0.0, 0.2, 0.0)

        # Thumb resting on top of index finger (outside inner palm center)
        landmarks[2] = (-0.4, 0.5, 0.0)   # THUMB_MCP
        landmarks[3] = (-0.4, 0.6, 0.0)   # THUMB_IP
        landmarks[4] = (-0.3, 0.7, 0.0)   # THUMB_TIP on top of index PIP (d_middle_mcp = 0.42 > 0.33)

        self.assertFalse(is_fist(landmarks))

    def test_is_open_palm_synthetic(self):
        # Construct synthetic open palm: fingertips extended far from wrist
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)
        landmarks[9] = (0.0, 0.5, 0.0) # Middle MCP

        finger_indices = [
            (5, 6, 8),    # Index: MCP, PIP, TIP
            (9, 10, 12),  # Middle
            (13, 14, 16), # Ring
            (17, 18, 20)  # Pinky
        ]

        for mcp, pip, tip in finger_indices:
            landmarks[mcp] = (0.0, 0.4, 0.0)
            landmarks[pip] = (0.0, 0.7, 0.0)
            landmarks[tip] = (0.0, 1.2, 0.0)

        self.assertTrue(is_open_palm(landmarks))

    def test_is_palm_facing_camera_back_of_hand_returns_false(self):
        from src.geometry import is_palm_facing_camera
        ez_front = (0.0, 0.0, -0.80)
        ez_edge = (0.90, 0.0, 0.05)
        self.assertTrue(is_palm_facing_camera(ez_front))
        self.assertFalse(is_palm_facing_camera(ez_edge))


if __name__ == "__main__":
    unittest.main()
