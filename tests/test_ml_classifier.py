"""
Unit tests for GestureMLClassifier and dataset auto-recording.
"""
import os
import shutil
import unittest
from src.ml_classifier import GestureMLClassifier
from src.geometry import Point3D


class TestMLClassifier(unittest.TestCase):
    def setUp(self):
        self.test_dir = "tests/test_tmp_fixtures"
        os.makedirs(self.test_dir, exist_ok=True)
        self.dataset_path = os.path.join(self.test_dir, "test_dataset.json")

    def tearDown(self):
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)

    def test_save_and_predict_sample(self):
        classifier = GestureMLClassifier(dataset_path=self.dataset_path)
        
        # Synthetic landmarks
        landmarks: list[Point3D] = [(0.0, 0.0, 0.0)] * 21
        landmarks[0] = (0.0, 0.0, 0.0)
        landmarks[9] = (0.0, 1.0, 0.0)

        # Save synthetic sample
        count = classifier.save_sample("FIST", landmarks, output_dir=self.test_dir)
        self.assertEqual(count, 1)

        # Predict gesture
        label, conf = classifier.predict(landmarks)
        self.assertEqual(label, "FIST")
        self.assertGreater(conf, 0.8)


if __name__ == "__main__":
    unittest.main()
