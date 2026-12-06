"""Numerical quality/regression tests; no webcam or saved user images."""
import json
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from engine import Engine
from lingua_gaze.calibration import ProfileStore, evaluate_dual, predict, train_model
from lingua_gaze.common import AdaptiveFilter, PROCESSING, VALIDATION_POINTS
from lingua_gaze.session import Routine


class OutputFilterTests(unittest.TestCase):
    def test_output_filter_step_response_at_observed_frame_rate(self):
        filter = AdaptiveFilter()
        filter.update([.2, .5], 0)
        crossing = None
        for i in range(1, 9):
            value = filter.update([.8, .5], i / 8)
            if value[0] >= .74 and crossing is None:
                crossing = i / 8
        self.assertIsNotNone(crossing)
        self.assertLessEqual(crossing, .25)


class DualReportTests(unittest.TestCase):
    def rows(self, raw_offset=.08, output_offset=.01):
        rows = []
        for target in VALIDATION_POINTS:
            rows.append(dict(target=target, attempts=20, latencies=[128] * 20,
                predictions=(np.array([target] * 20) + [raw_offset, 0]).tolist(),
                filtered=(np.array([target] * 20) + [output_offset, 0]).tolist()))
        return rows

    def test_raw_report_is_kept_and_gate_uses_actual_output(self):
        report = evaluate_dual(self.rows(), 1920, 1080, expected_points=9)
        self.assertFalse(report["raw"]["passed"])
        self.assertTrue(report["passed"])
        self.assertEqual(report["evaluated"], "filtered")
        self.assertAlmostEqual(report["median_px"], 19.2)
        self.assertAlmostEqual(report["raw"]["median_px"], 153.6)
        self.assertAlmostEqual(report["points"][0]["center_error_px"], 19.2)
        self.assertEqual(report["points"][0]["offset_px"], [19.2, 0])

    def test_filter_cannot_pass_a_systematic_offset_or_missing_targets(self):
        report = evaluate_dual(self.rows(output_offset=.1), 1920, 1080, expected_points=9)
        self.assertFalse(report["passed"])
        self.assertIn("median_px", report["failed"])
        incomplete = evaluate_dual(self.rows()[:1], 1920, 1080, expected_points=9)
        self.assertFalse(incomplete["passed"])
        self.assertIn("incomplete", incomplete["failed"])

    def test_dispersion_is_distinct_from_offset(self):
        rows = self.rows(0, 0)
        for row in rows:
            row["filtered"] = (np.array([row["target"]] * 20) + np.array([[.06, 0], [-.06, 0]] * 10)).tolist()
        report = evaluate_dual(rows, 1920, 1080, expected_points=9)
        self.assertFalse(report["passed"])
        self.assertAlmostEqual(report["points"][0]["center_error_px"], 0)
        self.assertGreater(report["jitter_px"], 110)
        self.assertIn("jitter_px", report["failed"])


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.engine = Engine(self.events.append)
        self.directory = tempfile.TemporaryDirectory()
        self.engine.store = ProfileStore(self.directory.name)
        self.engine.context = dict(camera_id="fixture", width=1280, height=720,
            monitor_id="fixture-monitor", monitor_width=1920, monitor_height=1080, scale=1.0)
        x = np.array([[x,y] for y in (0,.5,1) for x in (0,.5,1)], dtype=float)
        self.model = train_model(x, x, strength=.001)
        self.model.update(features="ray_projection", strength=.001)
        self.engine.model = self.model
        self.engine.preview_time = 1000
        class CaptureFixture:
            def close(self):
                pass
        self.engine.capture = CaptureFixture()

    def tearDown(self):
        self.directory.cleanup()

    def test_validation_uses_same_continuous_filter_including_settling(self):
        class VisionFixture:
            def process(self, _, timestamp, preview):
                g = np.array([.5 + .1 * np.sin(timestamp * 12), .5])
                return dict(valid=True, projection=g, gaze_origin=[0,0,1], gaze_direction=[0,0,-1], head_rotation=[0,0,0], normalized_angles=[0,0])
        self.engine.vision = VisionFixture()
        self.engine.routine = routine = Routine("verify", 0)
        routine.acknowledge(routine.token, 0)
        reference = AdaptiveFilter()
        expected = {}
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        for i in range(90):
            timestamp = i / 30
            geometry = [.5 + .1 * np.sin(timestamp * 12), .5]
            raw = predict(self.model, geometry)[0].tolist()
            expected[timestamp] = reference.update(raw, timestamp)
            with patch("engine.now", return_value=timestamp + .03):
                self.engine.process_frame((i + 1, timestamp, frame))
            if routine.validation:
                break
        self.assertEqual(len(routine.validation), 1)
        row = routine.validation[0]
        self.assertGreater(row["timestamps"][0], .65)
        for timestamp, actual in zip(row["timestamps"], row["filtered"]):
            np.testing.assert_allclose(actual, expected[timestamp], atol=1e-12)
        self.assertFalse(self.engine.verified)

    def test_failed_attempt_export_and_explicit_unverified_preview(self):
        routine = Routine("calibrate", 0)
        routine.begin_validation(self.model, 0)
        routine.validation = DualReportTests().rows(raw_offset=.2, output_offset=.2)
        self.engine.routine = routine
        self.engine.previous = (None, None, False)
        self.engine.finish_routine()
        self.assertFalse(self.engine.verified)
        self.assertIsNotNone(self.engine.preview_model)
        self.assertFalse(self.engine.diagnostic_preview)
        self.assertEqual(self.engine.store.all(), [])
        self.engine.command(dict(command="get_diagnostic"))
        diagnostic = self.events[-1]["data"]
        self.assertEqual(diagnostic["processing"], PROCESSING)
        self.assertFalse(diagnostic["report"]["passed"])
        self.assertFalse(diagnostic["camera_images_included"])
        self.assertNotIn("support", json.dumps(diagnostic))
        self.assertEqual(len(diagnostic["validation"]), 9)
        self.engine.command(dict(command="diagnostic_preview", value=True))
        self.assertTrue(self.engine.diagnostic_preview)
        self.assertFalse(self.engine.verified)
        class VisionFixture:
            def process(self, _, **kwargs):
                return dict(valid=True, projection=np.array([.4,.6]), gaze_origin=[0,0,1], gaze_direction=[0,0,-1], head_rotation=[0,0,0], normalized_angles=[0,0])
        self.engine.vision = VisionFixture()
        with patch("engine.now", return_value=10.03):
            self.engine.process_frame((1, 10, np.zeros((720, 1280, 3), dtype=np.uint8)))
        point = self.events[-1]
        self.assertTrue(point["diagnostic_preview"])
        self.assertFalse(point["verified"])
        np.testing.assert_allclose(point["point"], [.4, .6], atol=.001)
        self.assertIn("Sin verificar", point["reason"])
        self.engine.stop()
        self.assertFalse(self.engine.diagnostic_preview)
        self.assertIsNotNone(self.engine.diagnostic)
        with self.assertRaises(ValueError):
            self.engine.command(dict(command="diagnostic_preview", value=True))

    def test_old_processing_profile_is_preserved_but_not_loaded(self):
        from pathlib import Path
        old = Path(self.directory.name) / "old.json"
        old.write_text(json.dumps(dict(schema=1, processing="mgazenet-rgb-geometry-v1", id="old")))
        self.assertEqual(self.engine.store.all(), [])
        self.assertTrue(old.exists())


if __name__ == "__main__":
    unittest.main()
