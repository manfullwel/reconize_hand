"""
Calibration and Test Telemetry Data Recorder Module.

Enables recording real hand landmark samples into JSON fixtures for offline 
statistical calibration and metric analysis.
"""
import os
import json
import math
import logging
from typing import List, Dict, Any, Optional
from .geometry import Point3D, compute_local_hand_basis, project_point_local, euclidean_distance_3d, WRIST, MIDDLE_MCP, THUMB_TIP

logger = logging.getLogger("AutoCmdCam.Calibration")


class LandmarkRecorder:
    def __init__(self, output_dir: str = "tests/fixtures"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        self.recorded_samples: List[Dict[str, Any]] = []

    def record_frame(self, gesture_label: str, landmarks: List[Point3D]):
        """Record a single hand landmark frame with local palm coordinates analysis."""
        if len(landmarks) < 21:
            return

        wrist = landmarks[WRIST]
        scale = euclidean_distance_3d(wrist, landmarks[MIDDLE_MCP])
        ex, ey, ez = compute_local_hand_basis(landmarks)

        local_landmarks = [
            project_point_local(p, wrist, ex, ey, ez, scale) for p in landmarks
        ]

        sample = {
            "label": gesture_label,
            "scale": scale,
            "raw_landmarks": landmarks,
            "local_landmarks": local_landmarks,
            "thumb_tip_local": local_landmarks[THUMB_TIP]
        }
        self.recorded_samples.append(sample)

    def save_to_json(self, filename: str = "captured_landmarks.json") -> str:
        """Save recorded frames to JSON file."""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.recorded_samples, f, indent=2)
        logger.info(f"Saved {len(self.recorded_samples)} samples to {filepath}")
        return filepath


class VectorNoveltyFilter:
    """
    AI Novelty & Deduplication Filter.
    Computes Cosine Similarity between consecutive 63D landmark embedding vectors.
    Discards redundant/duplicate static frames (similarity > threshold) to prevent
    storing unnecessary data.
    """
    def __init__(self, similarity_threshold: float = 0.985):
        self.similarity_threshold = similarity_threshold
        self.last_vector: Optional[List[float]] = None

    def is_novel_frame(self, landmarks: List[Point3D]) -> bool:
        if len(landmarks) < 21:
            return False

        # Flatten 21 x (x, y, z) into 63D embedding vector
        vec = []
        for p in landmarks:
            vec.extend([p[0], p[1], p[2]])

        if self.last_vector is None:
            self.last_vector = vec
            return True

        # Calculate Cosine Similarity: (A . B) / (|A| * |B|)
        dot = sum(a * b for a, b in zip(vec, self.last_vector))
        norm_a = math.sqrt(sum(a * a for a in vec))
        norm_b = math.sqrt(sum(b * b for b in self.last_vector))

        if norm_a == 0 or norm_b == 0:
            return True

        cos_sim = dot / (norm_a * norm_b)

        if cos_sim >= self.similarity_threshold:
            # Duplicate / Redundant static frame -> Discard
            return False

        # Novel frame detected -> Accept & update state
        self.last_vector = vec
        return True

