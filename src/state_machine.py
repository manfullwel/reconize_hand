"""
Finite State Machine for Debouncing and Cooldown Management.

States:
- IDLE: No candidate gesture detected.
- CANDIDATE: Candidate gesture detected, accumulating consecutive confirmed frames.
- CONFIRMED: Debounce threshold reached, triggering lock request.
- COOLDOWN: Lock request initiated, temporarily ignoring inputs to avoid redundant calls.
"""
from enum import Enum, auto
import time


class State(Enum):
    IDLE = auto()
    CANDIDATE = auto()
    CONFIRMED = auto()
    COOLDOWN = auto()


class GestureStateMachine:
    def __init__(self, debounce_frames: int = 4, cooldown_seconds: float = 5.0):
        self.debounce_frames = debounce_frames
        self.cooldown_seconds = cooldown_seconds
        
        self.state = State.IDLE
        self.candidate_count = 0
        self.last_lock_time = 0.0

    def update(self, is_gesture_detected: bool) -> State:
        """
        Update the state machine given the per-frame gesture detection result.
        Returns the current state after transition.
        """
        now = time.time()
        
        # Check if in cooldown period
        if self.state == State.COOLDOWN:
            if now - self.last_lock_time < self.cooldown_seconds:
                return State.COOLDOWN
            else:
                # Cooldown expired, transition back to IDLE
                self.reset()

        if is_gesture_detected:
            if self.state == State.IDLE:
                self.state = State.CANDIDATE
                self.candidate_count = 1
            elif self.state == State.CANDIDATE:
                self.candidate_count += 1
                if self.candidate_count >= self.debounce_frames:
                    self.state = State.CONFIRMED
                    self.last_lock_time = now
        else:
            # Gesture lost before reaching debouncing threshold
            if self.state in (State.CANDIDATE, State.IDLE):
                self.reset()

        return self.state

    def acknowledge_lock(self):
        """Call after initiating the OS lock to transition state to COOLDOWN."""
        if self.state == State.CONFIRMED:
            self.state = State.COOLDOWN
            self.last_lock_time = time.time()

    def reset(self):
        """Reset state machine to IDLE."""
        self.state = State.IDLE
        self.candidate_count = 0
