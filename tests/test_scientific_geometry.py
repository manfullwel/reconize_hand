"""
Unit tests for scientific geometry (local hand basis, projection, and telemetry).
"""
import unittest
import math
from src.geometry import (
    compute_local_hand_basis,
    project_point_local,
    is_fist,
    Point3D
)


class TestScientificGeometry(unittest.TestCase):

    def test_compute_local_hand_basis_orthonormal(self):
        # Construct synthetic palm landmarks
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)    # Wrist
        landmarks[9] = (0.0, 1.0, 0.0)    # Middle MCP
        landmarks[5] = (-0.5, 0.9, 0.0)   # Index MCP
        landmarks[17] = (0.5, 0.9, 0.0)   # Pinky MCP

        ex, ey, ez = compute_local_hand_basis(landmarks)

        # Verify magnitude of basis vectors = 1.0
        norm_ex = math.sqrt(ex[0]**2 + ex[1]**2 + ex[2]**2)
        norm_ey = math.sqrt(ey[0]**2 + ey[1]**2 + ey[2]**2)
        norm_ez = math.sqrt(ez[0]**2 + ez[1]**2 + ez[2]**2)

        self.assertAlmostEqual(norm_ex, 1.0, places=5)
        self.assertAlmostEqual(norm_ey, 1.0, places=5)
        self.assertAlmostEqual(norm_ez, 1.0, places=5)

        # Verify orthogonality (dot products = 0)
        dot_xy = ex[0]*ey[0] + ex[1]*ey[1] + ex[2]*ey[2]
        dot_yz = ey[0]*ez[0] + ey[1]*ez[1] + ey[2]*ez[2]
        dot_zx = ez[0]*ex[0] + ez[1]*ex[1] + ez[2]*ex[2]

        self.assertAlmostEqual(dot_xy, 0.0, places=5)
        self.assertAlmostEqual(dot_yz, 0.0, places=5)
        self.assertAlmostEqual(dot_zx, 0.0, places=5)

    def test_project_point_local_wrist_is_zero(self):
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)
        landmarks[9] = (0.0, 1.0, 0.0)
        landmarks[5] = (-0.5, 0.9, 0.0)
        landmarks[17] = (0.5, 0.9, 0.0)

        ex, ey, ez = compute_local_hand_basis(landmarks)
        local_wrist = project_point_local(landmarks[0], landmarks[0], ex, ey, ez, scale=1.0)
        self.assertAlmostEqual(local_wrist[0], 0.0)
        self.assertAlmostEqual(local_wrist[1], 0.0)
        self.assertAlmostEqual(local_wrist[2], 0.0)

    def test_is_point_in_polygon_2d(self):
        from src.geometry import is_point_in_polygon_2d
        polygon = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        self.assertTrue(is_point_in_polygon_2d((0.5, 0.5), polygon))
        self.assertFalse(is_point_in_polygon_2d((1.5, 0.5), polygon))


if __name__ == "__main__":
    unittest.main()
