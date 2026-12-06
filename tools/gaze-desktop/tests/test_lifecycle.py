"""Behavioral engine tests. Fixtures never touch a real webcam."""
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from engine import Engine
from lingua_gaze.calibration import ProfileStore, train_model
from lingua_gaze.session import Routine


class EngineLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.engine = Engine(self.events.append)
        self.temp = tempfile.TemporaryDirectory()
        self.engine.store = ProfileStore(self.temp.name)
        self.engine.context = dict(camera_id="fixture", width=1280, height=720,
            monitor_id="test-screen", monitor_width=1920, monitor_height=1080, scale=1.0)
        x = np.array([[x,y] for y in (0,.5,1) for x in (0,.5,1)], dtype=float)
        self.model = train_model(x, x, strength=.001)
        self.model["features"] = "ray_projection"

    def tearDown(self):
        self.temp.cleanup()

    def test_no_overlay_before_verification_and_pause_keeps_capture(self):
        class FixtureVision:
            def process(self, _, **kwargs):
                return dict(valid=True, projection=np.array([.5,.5]), gaze_origin=[0,0,1], gaze_direction=[0,0,-1], head_rotation=[0,0,0], normalized_angles=[0,0])
        class FixtureCapture:
            closed = False
            def close(self):
                self.closed = True
        self.engine.capture = FixtureCapture()
        self.engine.vision = FixtureVision()
        self.engine.model = self.model
        self.engine.preview_time = 1000
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        with patch("engine.now", return_value=100.05):
            self.engine.process_frame((1, 100, frame))
        self.assertIsNone(self.events[-1]["point"])
        self.engine.verified = True
        with patch("engine.now", return_value=100.15):
            self.engine.process_frame((2, 100.1, frame))
        np.testing.assert_allclose(self.events[-1]["point"], [.5, .5], atol=.001)
        self.engine.command(dict(command="pause", value=True))
        with patch("engine.now", return_value=100.25):
            self.engine.process_frame((3, 100.2, frame))
        self.assertIsNone(self.events[-1]["point"])
        self.assertFalse(self.engine.capture.closed)
        capture = self.engine.capture
        self.engine.previous = (self.model, None, True)
        self.engine.stop()
        self.assertTrue(capture.closed)
        self.assertIsNone(self.engine.previous)
        self.assertIsNone(self.engine.model)
        self.assertFalse(self.engine.verified)

    def test_cancel_preserves_previous_verified_model(self):
        self.engine.previous = (self.model, None, True)
        self.engine.routine = Routine("calibrate", 1)
        self.engine.cancel_routine()
        self.assertIs(self.engine.model, self.model)
        self.assertTrue(self.engine.verified)
        self.assertIsNone(self.engine.routine)
        self.assertEqual(self.engine.store.all(), [])

    def test_failed_validation_cannot_save_or_enable(self):
        routine = Routine("calibrate", 1)
        routine.fit = self.model
        routine.validation = [dict(target=[.1, .1], attempts=30,
            predictions=[[.9, .9]] * 30, latencies=[30] * 30)]
        self.engine.routine = routine
        self.engine.previous = (self.model, None, True)
        self.engine.finish_routine()
        self.assertFalse(self.engine.verified)
        self.assertEqual(self.engine.store.all(), [])
        self.assertFalse(self.events[-1]["report"]["passed"])


if __name__ == "__main__":
    unittest.main()
