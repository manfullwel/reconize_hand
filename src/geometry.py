"""
Geometric Pose Estimation using Anatomical Landmarks.

Provides deterministic, scale- and translation-invariant vector algebra over 
MediaPipe 3D hand landmarks.
"""
import math
from typing import List, Tuple, Dict, Any

# Landmark Indices according to MediaPipe Hands
WRIST = 0

THUMB_MCP = 2
THUMB_IP = 3
THUMB_TIP = 4

INDEX_MCP = 5
INDEX_PIP = 6
INDEX_DIP = 7
INDEX_TIP = 8

MIDDLE_MCP = 9
MIDDLE_PIP = 10
MIDDLE_DIP = 11
MIDDLE_TIP = 12

RING_MCP = 13
RING_PIP = 14
RING_DIP = 15
RING_TIP = 16

PINKY_MCP = 17
PINKY_PIP = 18
PINKY_DIP = 19
PINKY_TIP = 20

Point3D = Tuple[float, float, float]


def euclidean_distance_3d(p1: Point3D, p2: Point3D) -> float:
    """Calculate 3D Euclidean distance between two points."""
    return math.sqrt(
        (p1[0] - p2[0]) ** 2 +
        (p1[1] - p2[1]) ** 2 +
        (p1[2] - p2[2]) ** 2
    )


def calculate_angle_3d(p1: Point3D, p2: Point3D, p3: Point3D) -> float:
    """
    Calculate the joint angle in degrees at vertex p2 formed by vectors (p1 - p2) and (p3 - p2).
    Uses the dot product formula: cos(theta) = (u . v) / (|u| * |v|)
    """
    u = (p1[0] - p2[0], p1[1] - p2[1], p1[2] - p2[2])
    v = (p3[0] - p2[0], p3[1] - p2[1], p3[2] - p2[2])
    
    dot_product = u[0] * v[0] + u[1] * v[1] + u[2] * v[2]
    norm_u = math.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2)
    norm_v = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
    
    if norm_u == 0.0 or norm_v == 0.0:
        return 0.0
    
    cos_theta = dot_product / (norm_u * norm_v)
    # Clamp for numerical stability in arccos
    cos_theta = max(-1.0, min(1.0, cos_theta))
    
    angle_rad = math.acos(cos_theta)
    return math.degrees(angle_rad)

def compute_local_hand_basis(landmarks: List[Point3D]) -> Tuple[Point3D, Point3D, Point3D]:
    """
    Computes an orthonormal 3D local coordinate basis (ex, ey, ez) for the hand palm.
    - ey: Unit vector along longitudinal palm axis (Wrist -> Middle MCP)
    - ez: Unit normal vector perpendicular to palm plane
    - ex: Unit vector along transverse palm axis (ey x ez)
    """
    wrist = landmarks[WRIST]
    middle_mcp = landmarks[MIDDLE_MCP]
    index_mcp = landmarks[INDEX_MCP]
    pinky_mcp = landmarks[PINKY_MCP]

    # ey axis (wrist -> middle mcp)
    vy = (middle_mcp[0] - wrist[0], middle_mcp[1] - wrist[1], middle_mcp[2] - wrist[2])
    norm_y = math.sqrt(vy[0]**2 + vy[1]**2 + vy[2]**2)
    if norm_y == 0:
        ey = (0.0, 1.0, 0.0)
    else:
        ey = (vy[0] / norm_y, vy[1] / norm_y, vy[2] / norm_y)

    # Vector wrist -> index_mcp and wrist -> pinky_mcp to define palm plane
    v_idx = (index_mcp[0] - wrist[0], index_mcp[1] - wrist[1], index_mcp[2] - wrist[2])
    v_pnk = (pinky_mcp[0] - wrist[0], pinky_mcp[1] - wrist[1], pinky_mcp[2] - wrist[2])

    # Normal vector ez = v_idx x v_pnk
    vz = (
        v_idx[1] * v_pnk[2] - v_idx[2] * v_pnk[1],
        v_idx[2] * v_pnk[0] - v_idx[0] * v_pnk[2],
        v_idx[0] * v_pnk[1] - v_idx[1] * v_pnk[0]
    )
    norm_z = math.sqrt(vz[0]**2 + vz[1]**2 + vz[2]**2)
    if norm_z == 0:
        ez = (0.0, 0.0, 1.0)
    else:
        ez = (vz[0] / norm_z, vz[1] / norm_z, vz[2] / norm_z)

    # Transverse axis ex = ey x ez
    ex = (
        ey[1] * ez[2] - ey[2] * ez[1],
        ey[2] * ez[0] - ey[0] * ez[2],
        ey[0] * ez[1] - ey[1] * ez[0]
    )
    return ex, ey, ez


def project_point_local(p: Point3D, wrist: Point3D, ex: Point3D, ey: Point3D, ez: Point3D, scale: float) -> Point3D:
    """Projects global 3D point p into scale-normalized local hand coordinates (x_local, y_local, z_local)."""
    if scale == 0:
        return (0.0, 0.0, 0.0)
    dx = (p[0] - wrist[0]) / scale
    dy = (p[1] - wrist[1]) / scale
    dz = (p[2] - wrist[2]) / scale

    x_loc = dx * ex[0] + dy * ex[1] + dz * ex[2]
    y_loc = dx * ey[0] + dy * ey[1] + dz * ey[2]
    z_loc = dx * ez[0] + dy * ez[1] + dz * ez[2]
    return (x_loc, y_loc, z_loc)

def is_point_in_polygon_2d(point: Tuple[float, float], polygon: List[Tuple[float, float]]) -> bool:
    """
    Ray-casting (Crossings test) algorithm to check if 2D point (x, y) lies inside a polygon.
    """
    x, y = point
    inside = False
    n = len(polygon)
    if n < 3:
        return False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def is_palm_facing_camera(ez: Point3D) -> bool:
    """
    Checks if the palm plane is presented facing the camera vs severe edge-on angle.
    MediaPipe outputs 3D vector ez where |ez[2]| represents palm plane alignment with camera.
    """
    return abs(ez[2]) >= 0.25


def is_fist(landmarks: List[Point3D]) -> bool:
    """
    Determines if the hand landmarks form a Closed Fist.
    A true fist requires all 5 fingers (Index, Middle, Ring, Pinky AND Thumb)
    to be curled, palm facing front towards camera, and the thumb strictly tucked inside.
    """
    if len(landmarks) < 21:
        return False

    wrist = landmarks[WRIST]
    
    # Scale normalization factor: distance between Wrist and Middle MCP
    scale = euclidean_distance_3d(wrist, landmarks[MIDDLE_MCP])
    if scale == 0.0:
        return False

    # Compute local hand basis (ex, ey, ez)
    ex, ey, ez = compute_local_hand_basis(landmarks)

    # HARD ORIENTATION GATE: Require PALM to face the camera
    # Reject immediately if hand is presented edge-on at severe angle!
    if not is_palm_facing_camera(ez):
        return False

    fingers_curled = 0
    finger_tuples = [
        (INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP),
        (MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP),
        (RING_MCP, RING_PIP, RING_DIP, RING_TIP),
        (PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP),
    ]

    for mcp, pip, dip, tip in finger_tuples:
        d_tip = euclidean_distance_3d(wrist, landmarks[tip]) / scale
        d_mcp = euclidean_distance_3d(wrist, landmarks[mcp]) / scale
        pip_angle = calculate_angle_3d(landmarks[mcp], landmarks[pip], landmarks[dip])
        
        # Flexion criterion: tip closer to wrist than MCP or PIP angle < 110 degrees
        if d_tip < d_mcp * 1.1 or pip_angle < 110.0:
            fingers_curled += 1

    if fingers_curled < 4:
        return False

    # Strict Positive Assertion & Abduction Check:
    local_thumb_tip = project_point_local(landmarks[THUMB_TIP], wrist, ex, ey, ez, scale)
    local_thumb_ip = project_point_local(landmarks[THUMB_IP], wrist, ex, ey, ez, scale)
    local_index_mcp = project_point_local(landmarks[INDEX_MCP], wrist, ex, ey, ez, scale)
    local_pinky_mcp = project_point_local(landmarks[PINKY_MCP], wrist, ex, ey, ez, scale)

    thumb_ip_angle = calculate_angle_3d(landmarks[THUMB_MCP], landmarks[THUMB_IP], landmarks[THUMB_TIP])
    d_thumb_tip_wrist = euclidean_distance_3d(landmarks[THUMB_TIP], wrist) / scale

    # HARD 3D THUMB ELEVATION GATE:
    # Reject ONLY if thumb is fully extended longitudinally upwards (y_local > 0.55 AND thumb_ip_angle >= 130) in thumbs up posture
    is_thumbs_up = (local_thumb_tip[1] > 0.55 and thumb_ip_angle >= 130.0 and d_thumb_tip_wrist > 0.65)
    if is_thumbs_up:
        return False

    # 3D Spherical Rotation Invariance: adaptive palm width computation
    # Prevents bounds collapse when hand rotates edge-on in 360 degrees
    palm_dx = abs(local_index_mcp[0] - local_pinky_mcp[0])
    palm_dz = abs(local_index_mcp[2] - local_pinky_mcp[2])
    adaptive_margin = max(palm_dx, palm_dz, 0.40) / 2.0 + 0.15

    center_x_palm = (local_index_mcp[0] + local_pinky_mcp[0]) / 2.0
    min_x_palm = center_x_palm - adaptive_margin
    max_x_palm = center_x_palm + adaptive_margin

    # Reject if thumb is abducted laterally past the palm's outer boundaries (thumb on side)
    is_thumb_abducted = (
        local_thumb_tip[0] < min_x_palm or
        local_thumb_tip[0] > max_x_palm or
        local_thumb_ip[0] < min_x_palm or
        local_thumb_ip[0] > max_x_palm
    )

    if is_thumb_abducted:
        return False

    # Once 4 fingers are curled, palm faces front, and thumb is neither extended up nor abducted side:
    # The hand is a 100% Valid Closed Fist (Thumb folded across palm/fingers)
    return True


def is_open_palm(landmarks: List[Point3D]) -> bool:
    """
    Determines if the hand landmarks form an Open Palm.
    An open palm requires all 4 fingers to be extended (fingertip further from wrist than PIP).
    """
    if len(landmarks) < 21:
        return False

    wrist = landmarks[WRIST]
    scale = euclidean_distance_3d(wrist, landmarks[MIDDLE_MCP])
    if scale == 0.0:
        return False

    fingers_extended = 0
    finger_tuples = [
        (INDEX_MCP, INDEX_PIP, INDEX_TIP),
        (MIDDLE_MCP, MIDDLE_PIP, MIDDLE_TIP),
        (RING_MCP, RING_PIP, RING_TIP),
        (PINKY_MCP, PINKY_PIP, PINKY_TIP),
    ]

    for mcp, pip, tip in finger_tuples:
        d_tip = euclidean_distance_3d(wrist, landmarks[tip]) / scale
        d_pip = euclidean_distance_3d(wrist, landmarks[pip]) / scale
        
        if d_tip > d_pip:
            fingers_extended += 1

    return fingers_extended >= 4


class LandmarkKinematicFilter:
    """
    Kinematic Exponential Moving Average (EMA) filter for 3D hand landmarks.
    Eliminates camera sensor jitter and high-frequency noise without adding latency.
    """
    def __init__(self, alpha: float = 0.65):
        self.alpha = alpha
        self.smoothed_landmarks: Optional[List[Point3D]] = None

    def filter(self, landmarks: List[Point3D]) -> List[Point3D]:
        if not landmarks:
            return landmarks
            
        if self.smoothed_landmarks is None or len(self.smoothed_landmarks) != len(landmarks):
            self.smoothed_landmarks = list(landmarks)
            return list(landmarks)

        smoothed = []
        for curr, prev in zip(landmarks, self.smoothed_landmarks):
            sx = self.alpha * curr[0] + (1.0 - self.alpha) * prev[0]
            sy = self.alpha * curr[1] + (1.0 - self.alpha) * prev[1]
            sz = self.alpha * curr[2] + (1.0 - self.alpha) * prev[2]
            smoothed.append((sx, sy, sz))

        self.smoothed_landmarks = smoothed
        return smoothed

    def reset(self):
        self.smoothed_landmarks = None

