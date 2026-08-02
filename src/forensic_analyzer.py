"""
Forensic Anthropometric Hand Analyzer.

Extracts scale- and rotation-invariant 6-ratio bone biometric profiles 
from scanned landmark datasets.
"""
import os
import json
import math
import logging
from typing import List, Dict, Any, Tuple
from .biometric_vault import encrypt_biometric, decrypt_biometric
from .geometry import (
    Point3D, euclidean_distance_3d,
    WRIST, INDEX_MCP, INDEX_TIP, MIDDLE_MCP, MIDDLE_TIP,
    RING_MCP, RING_TIP, PINKY_MCP, PINKY_TIP, THUMB_MCP, THUMB_TIP
)

logger = logging.getLogger("AutoCmdCam.ForensicAnalyzer")


def extract_anthropometric_ratios(landmarks: List[Point3D]) -> List[float]:
    """
    Computes 6 scale- and rotation-invariant bone length ratios for a hand using
    summation of rigid 3D bone segments (MCP -> PIP -> DIP -> TIP):
    R1: Index Finger Bone Sum / Palm Length
    R2: Middle Finger Bone Sum / Palm Length
    R3: Ring Finger Bone Sum / Palm Length
    R4: Pinky Finger Bone Sum / Palm Length
    R5: Transverse Palm Width / Palm Length
    R6: Thumb Bone Sum / Palm Length
    """
    if len(landmarks) < 21:
        return [0.0] * 6

    wrist = landmarks[WRIST]
    palm_len = euclidean_distance_3d(wrist, landmarks[MIDDLE_MCP])
    if palm_len == 0.0:
        return [0.0] * 6

    INDEX_PIP, INDEX_DIP = 6, 7
    MIDDLE_PIP, MIDDLE_DIP = 10, 11
    RING_PIP, RING_DIP = 14, 15
    PINKY_PIP, PINKY_DIP = 18, 19
    THUMB_IP = 3

    # Immutable Bone Segment Sums (MCP -> PIP -> DIP -> TIP)
    d_index = (
        euclidean_distance_3d(landmarks[INDEX_MCP], landmarks[INDEX_PIP]) +
        euclidean_distance_3d(landmarks[INDEX_PIP], landmarks[INDEX_DIP]) +
        euclidean_distance_3d(landmarks[INDEX_DIP], landmarks[INDEX_TIP])
    )
    d_middle = (
        euclidean_distance_3d(landmarks[MIDDLE_MCP], landmarks[MIDDLE_PIP]) +
        euclidean_distance_3d(landmarks[MIDDLE_PIP], landmarks[MIDDLE_DIP]) +
        euclidean_distance_3d(landmarks[MIDDLE_DIP], landmarks[MIDDLE_TIP])
    )
    d_ring = (
        euclidean_distance_3d(landmarks[RING_MCP], landmarks[RING_PIP]) +
        euclidean_distance_3d(landmarks[RING_PIP], landmarks[RING_DIP]) +
        euclidean_distance_3d(landmarks[RING_DIP], landmarks[RING_TIP])
    )
    d_pinky = (
        euclidean_distance_3d(landmarks[PINKY_MCP], landmarks[PINKY_PIP]) +
        euclidean_distance_3d(landmarks[PINKY_PIP], landmarks[PINKY_DIP]) +
        euclidean_distance_3d(landmarks[PINKY_DIP], landmarks[PINKY_TIP])
    )
    d_thumb = (
        euclidean_distance_3d(landmarks[THUMB_MCP], landmarks[THUMB_IP]) +
        euclidean_distance_3d(landmarks[THUMB_IP], landmarks[THUMB_TIP])
    )
    d_palm_width = euclidean_distance_3d(landmarks[INDEX_MCP], landmarks[PINKY_MCP])

    d_middle_safe = max(d_middle, 1e-5)

    ratios = [
        d_index / d_middle_safe,   # Inter-finger Index / Middle Ratio
        d_ring / d_middle_safe,    # Inter-finger Ring / Middle Ratio
        d_pinky / d_middle_safe,   # Inter-finger Pinky / Middle Ratio
        d_thumb / d_middle_safe,   # Inter-finger Thumb / Middle Ratio
        d_palm_width / palm_len,   # Transverse Palm Width Ratio
        d_middle / palm_len        # Middle Finger / Palm Ratio
    ]
    return ratios


def generate_biometric_signature(
    dataset_path: str = "tests/fixtures/scanned_dataset.json",
    output_path: str = "config/user_biometric_signature.json"
) -> Dict[str, Any]:
    """Analyzes scanned dataset samples and generates a forensic user biometric profile."""
    if not os.path.exists(dataset_path):
        logger.error(f"Dataset path {dataset_path} does not exist!")
        return {}

    with open(dataset_path, "r", encoding="utf-8") as f:
        samples = json.load(f)

    if not samples:
        logger.error("Dataset is empty!")
        return {}

    ratio_lists: List[List[float]] = [[] for _ in range(6)]

    for sample in samples:
        landmarks = sample.get("local_landmarks", [])
        if len(landmarks) >= 21:
            # Convert 3D lists to Point3D tuples
            pts = [(lm[0], lm[1], lm[2]) for lm in landmarks]
            ratios = extract_anthropometric_ratios(pts)
            for i in range(6):
                ratio_lists[i].append(ratios[i])

    means = []
    stds = []
    for i in range(6):
        data = ratio_lists[i]
        n = len(data)
        if n == 0:
            means.append(0.0)
            stds.append(0.01)
            continue
        m = sum(data) / n
        var = sum((x - m) ** 2 for x in data) / n
        s = math.sqrt(var)
        means.append(m)
        stds.append(max(s, 0.01))

    profile = {
        "biometric_version": "1.0_FORENSIC",
        "sample_count": len(samples),
        "means": means,
        "stds": stds
    }

    # Encrypt via AES-256-GCM vault — no plaintext JSON written to disk
    ok = encrypt_biometric(profile)
    if ok:
        logger.info(
            "Biometric signature encrypted to vault.enc from %d samples "
            "(AES-256-GCM / PBKDF2-HMAC-SHA512 x600k).",
            len(samples)
        )
    else:
        logger.error("Vault encryption failed — biometric profile NOT saved.")

    return profile


if __name__ == "__main__":
    generate_biometric_signature()
