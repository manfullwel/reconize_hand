"""
Automatic Dataset Sanitizer & Label Auditor Module.

Audits scanned dataset samples against deterministic physical geometry rules 
and re-labels misclassified frames (e.g., Thumbs Up gestures recorded as FIST).
"""
import os
import json
import logging
from typing import Dict, Any, List
from .geometry import is_fist
from .forensic_analyzer import generate_biometric_signature

logger = logging.getLogger("AutoCmdCam.DatasetCleaner")


def clean_and_sanitize_dataset(dataset_path: str = "tests/fixtures/scanned_dataset.json") -> Dict[str, int]:
    """Audits and cleans scanned dataset samples using deterministic physical geometry."""
    if not os.path.exists(dataset_path):
        logger.error(f"Dataset file {dataset_path} not found.")
        return {"total": 0, "cleaned": 0}

    with open(dataset_path, "r", encoding="utf-8") as f:
        samples = json.load(f)

    if not samples:
        logger.warning("Dataset is empty.")
        return {"total": 0, "cleaned": 0}

    relabelled_count = 0
    valid_fists = 0
    rejected_gestures = 0

    for sample in samples:
        landmarks = sample.get("raw_landmarks") or sample.get("local_landmarks", [])
        if len(landmarks) >= 21:
            pts = [(lm[0], lm[1], lm[2]) for lm in landmarks]
            physically_is_fist = is_fist(pts)
            
            curr_label = sample.get("label", "REJECTED_GESTURE")

            # Audit misclassifications: If labeled FIST but fails deterministic geometry
            if curr_label == "FIST" and not physically_is_fist:
                sample["label"] = "REJECTED_GESTURE"
                relabelled_count += 1
                rejected_gestures += 1
            elif curr_label == "FIST":
                valid_fists += 1
            else:
                rejected_gestures += 1

    with open(dataset_path, "w", encoding="utf-8") as f:
        json.dump(samples, f, indent=2)

    logger.info(f"Dataset Audit Complete! Total: {len(samples)} | Valid FISTs: {valid_fists} | Relabelled/Cleaned: {relabelled_count}")
    
    # Re-train Forensic Biometric Signature on pristine dataset
    generate_biometric_signature(dataset_path=dataset_path)

    return {
        "total": len(samples),
        "valid_fists": valid_fists,
        "relabelled": relabelled_count
    }


if __name__ == "__main__":
    clean_and_sanitize_dataset()
