"""
Machine Learning & Landmark Embedding Hybrid Classifier.

Combines deterministic vector geometry with landmark KNN embedding distance 
inference trained on user scanned datasets.
"""
import os
import json
import math
import logging
from typing import List, Dict, Any, Tuple, Optional
from .geometry import Point3D, compute_local_hand_basis, project_point_local, euclidean_distance_3d, WRIST, MIDDLE_MCP

logger = logging.getLogger("AutoCmdCam.MLClassifier")


class GestureMLClassifier:
    def __init__(self, dataset_path: str = "tests/fixtures/scanned_dataset.json"):
        self.dataset_path = dataset_path
        self.trained_samples: List[Dict[str, Any]] = []
        self.load_dataset()

    def load_dataset(self):
        if os.path.exists(self.dataset_path):
            try:
                with open(self.dataset_path, "r", encoding="utf-8") as f:
                    self.trained_samples = json.load(f)
                logger.info(f"ML Classifier loaded {len(self.trained_samples)} samples from {self.dataset_path}")
            except Exception as e:
                logger.warning(f"Could not load dataset {self.dataset_path}: {e}")

    def save_sample(self, label: str, landmarks: List[Point3D], frame_img=None, output_dir: str = "tests/fixtures") -> int:
        """Save a new sample to dataset and snapshot image file."""
        if len(landmarks) < 21:
            return len(self.trained_samples)

        wrist = landmarks[WRIST]
        scale = euclidean_distance_3d(wrist, landmarks[MIDDLE_MCP])
        ex, ey, ez = compute_local_hand_basis(landmarks)

        local_landmarks = [
            project_point_local(p, wrist, ex, ey, ez, scale) for p in landmarks
        ]

        sample_id = len(self.trained_samples) + 1
        snapshot_filename = f"snapshots/photo_{sample_id:03d}.png"

        if frame_img is not None:
            os.makedirs(os.path.join(output_dir, "snapshots"), exist_ok=True)
            import cv2
            snapshot_path = os.path.join(output_dir, snapshot_filename)
            cv2.imwrite(snapshot_path, frame_img)
            logger.info(f"Saved snapshot photo to {snapshot_path}")

        sample = {
            "id": sample_id,
            "label": label,
            "scale": scale,
            "raw_landmarks": landmarks,
            "local_landmarks": local_landmarks,
            "snapshot": snapshot_filename
        }
        self.trained_samples.append(sample)

        os.makedirs(output_dir, exist_ok=True)
        with open(self.dataset_path, "w", encoding="utf-8") as f:
            json.dump(self.trained_samples, f, indent=2)

        return len(self.trained_samples)

    def predict(self, landmarks: List[Point3D]) -> Tuple[Optional[str], float]:
        """Predict gesture label and confidence score based on minimum KNN distance."""
        if not self.trained_samples or len(landmarks) < 21:
            return None, 0.0

        wrist = landmarks[WRIST]
        scale = euclidean_distance_3d(wrist, landmarks[MIDDLE_MCP])
        ex, ey, ez = compute_local_hand_basis(landmarks)

        curr_local = [
            project_point_local(p, wrist, ex, ey, ez, scale) for p in landmarks
        ]

        best_label = None
        min_dist = float("inf")

        for sample in self.trained_samples:
            target_local = sample["local_landmarks"]
            # Sum of 3D Euclidean distances across 21 landmarks
            dist = sum(
                euclidean_distance_3d(curr_local[i], target_local[i]) for i in range(21)
            )
            if dist < min_dist:
                min_dist = dist
                best_label = sample["label"]

        # Convert distance to confidence score (0.0 to 1.0)
        confidence = max(0.0, 1.0 - (min_dist / 10.0))
        return best_label, confidence
