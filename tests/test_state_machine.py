"""
Unit tests for finite state machine debouncing and cooldown transitions.
"""
import unittest
import time
from src.state_machine import GestureStateMachine, State


class TestStateMachine(unittest.TestCase):

    def test_state_transitions(self):
        sm = GestureStateMachine(debounce_frames=3, cooldown_seconds=0.5)
        
        # Initial State
        self.assertEqual(sm.state, State.IDLE)
        
        # 1st frame gesture detected -> CANDIDATE (count = 1)
        state = sm.update(True)
        self.assertEqual(state, State.CANDIDATE)
        self.assertEqual(sm.candidate_count, 1)

        # 2nd frame gesture detected -> CANDIDATE (count = 2)
        state = sm.update(True)
        self.assertEqual(state, State.CANDIDATE)
        self.assertEqual(sm.candidate_count, 2)

        # 3rd frame gesture detected -> CONFIRMED (threshold reached)
        state = sm.update(True)
        self.assertEqual(state, State.CONFIRMED)

        # Acknowledge lock -> COOLDOWN
        sm.acknowledge_lock()
        self.assertEqual(sm.state, State.COOLDOWN)

        # During cooldown, state remains COOLDOWN
        state = sm.update(True)
        self.assertEqual(state, State.COOLDOWN)

        # Wait for cooldown expiration
        time.sleep(0.6)
        state = sm.update(False)
        self.assertEqual(state, State.IDLE)

    def test_debounce_reset_on_lost_gesture(self):
        sm = GestureStateMachine(debounce_frames=4, cooldown_seconds=5.0)
        
        sm.update(True) # count = 1
        sm.update(True) # count = 2
        self.assertEqual(sm.candidate_count, 2)

        # Gesture lost before threshold
        state = sm.update(False)
        self.assertEqual(state, State.IDLE)
        self.assertEqual(sm.candidate_count, 0)


if __name__ == "__main__":
    unittest.main()
