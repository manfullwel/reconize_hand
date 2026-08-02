"""
Unit tests for AI Vector Novelty Deduplication Filter and Kinematic EMA Filter.
"""
import unittest
from src.calibration import VectorNoveltyFilter
from src.geometry import LandmarkKinematicFilter, Point3D


class TestNoveltyAndKinematics(unittest.TestCase):

    def test_vector_novelty_filter_deduplication(self):
        filter_ai = VectorNoveltyFilter(similarity_threshold=0.985)

        # Frame 1: Fist pose
        fist_frame: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        fist_frame[0] = (0.1, 0.2, 0.3)
        fist_frame[9] = (0.1, 0.8, 0.3)

        # First frame should be accepted as novel
        self.assertTrue(filter_ai.is_novel_frame(fist_frame))

        # Frame 2: Identical frame -> should be rejected as duplicate
        self.assertFalse(filter_ai.is_novel_frame(fist_frame))

        # Frame 3: Distinct pose (Open palm pose) -> should be accepted as novel
        open_palm_frame: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        open_palm_frame[0] = (0.5, 0.5, 0.5)
        open_palm_frame[8] = (1.5, 1.5, 1.5)

        self.assertTrue(filter_ai.is_novel_frame(open_palm_frame))

    def test_landmark_kinematic_filter_smoothing(self):
        kinematic_filter = LandmarkKinematicFilter(alpha=0.5)

        p1: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        p1[0] = (0.0, 0.0, 0.0)

        # First frame initializes smoothed state
        smoothed1 = kinematic_filter.filter(p1)
        self.assertEqual(smoothed1[0], (0.0, 0.0, 0.0))

        # Second frame with noise (0.0, 2.0, 0.0)
        p2: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        p2[0] = (0.0, 2.0, 0.0)

        # EMA with alpha=0.5: 0.5*0 + 0.5*2 = 1.0
        smoothed2 = kinematic_filter.filter(p2)
        self.assertEqual(smoothed2[0], (0.0, 1.0, 0.0))


if __name__ == "__main__":
    unittest.main()
