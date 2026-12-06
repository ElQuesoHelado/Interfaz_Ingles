import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from lingua_gaze.calibration import (ProfileStore, compatible, evaluate, fit_candidates,
                                     predict, train_model)
from lingua_gaze.common import AdaptiveFilter, TRAIN_POINTS, VALIDATION_POINTS
from lingua_gaze.session import Routine
from lingua_gaze.vision import eye_aspect_ratio, verify_model


class InputTests(unittest.TestCase):
    def test_model_integrity(self):
        self.assertEqual(len(verify_model()),64)

    def test_ear_in_pixels(self):
        p=np.array([[0,0],[2,-1],[8,-1],[10,0],[8,1],[2,1]],float)
        self.assertAlmostEqual(eye_aspect_ratio(p,range(6)),.2)


class FilterTests(unittest.TestCase):
    def test_invalid_and_expired_samples(self):
        f = AdaptiveFilter()
        self.assertEqual(f.update([.2, .3], 1), [.2, .3])
        self.assertIsNone(f.update([.9, .9], .9))
        self.assertIsNone(f.update([float("nan"), .9], 1.1))
        self.assertEqual(f.update([.8, .8], 2), [.8, .8])

    def test_filter_does_not_snap_or_clip(self):
        f = AdaptiveFilter()
        rng = np.random.default_rng(14)
        raw, output = [], []
        for i in range(100):
            point = np.array([.4, .6]) + rng.normal(0, .02, 2)
            raw.append(point)
            output.append(f.update(point.tolist(), i / 30))
        self.assertLess(np.std(output[10:], axis=0).mean(), np.std(raw[10:], axis=0).mean())
        self.assertEqual(f.update([1.2, -.2], 10), [1.2, -.2])


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(51)

    def test_grouped_selection_on_known_affine_mapping(self):
        targets=np.array(TRAIN_POINTS)
        labels=np.repeat(targets,12,axis=0)
        groups=np.repeat(np.arange(16),12)
        projected=labels*[3,-2]+[.2,.7]
        model,candidates=fit_candidates(projected,labels,groups)
        self.assertEqual(len(candidates),2)
        self.assertEqual(model["kind"],"affine")
        heldout=np.array(VALIDATION_POINTS)
        np.testing.assert_allclose(predict(json.loads(json.dumps(model)),heldout*[3,-2]+[.2,.7]),heldout,atol=.001)

    def report(self, errors=None, jitter=0, coverage=1, latency=50):
        rows = []
        for i, target in enumerate(VALIDATION_POINTS):
            error = (errors or [0] * 9)[i]
            noise = self.rng.normal(0, jitter / 1920, (30, 2))
            pred = np.array(target) + noise + [error / 1920, 0]
            rows.append(dict(target=target, predictions=pred.tolist(), attempts=round(30 / coverage), latencies=[latency] * 30))
        return evaluate(rows, 1920, 1080)

    def test_validation_catches_bad_corner_hidden_by_median(self):
        report = self.report(errors=[0] * 8 + [1900])
        self.assertEqual(report["median_px"], 0)
        self.assertFalse(report["passed"])
        self.assertIn("p90_px", report["failed"])

    def test_single_bad_corner_cannot_hide_below_interpolated_p90(self):
        report = self.report(errors=[0] * 8 + [500])
        self.assertLess(report["p90_px"], 180)
        self.assertFalse(report["passed"])
        self.assertIn("max_px", report["failed"])

    def test_quality_thresholds_are_all_enforced(self):
        self.assertTrue(self.report()["passed"])
        for kwargs, key in ((dict(jitter=150), "jitter_px"), (dict(coverage=.6), "coverage"), (dict(latency=300), "latency_ms")):
            report = self.report(**kwargs)
            self.assertFalse(report["passed"])
            self.assertIn(key, report["failed"])

    def test_profile_persistence_and_context(self):
        x = self.rng.normal(size=(20, 2))
        model = train_model(x, x[:, :2])
        model["features"] = "ray_projection"
        context = dict(camera_id="stable-camera", width=1280, height=720, monitor_id="eDP-1", monitor_width=1920, monitor_height=1080, scale=1.25)
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory)
            item = store.save("../Alias", context, model, self.report(), [])
            saved = store.all()[0]
            self.assertEqual(saved["alias"], "../Alias")
            self.assertEqual(saved["id"], item["id"])
            self.assertTrue(compatible(saved["context"], context))
            for key, value in (("camera_id", "different"), ("scale", 1), ("height", 1080), ("monitor_id", "HDMI-1"), ("model_sha256", "different-weights")):
                self.assertFalse(compatible(context, dict(context, **{key: value})))
            self.assertFalse(any(k in saved for k in ("images", "samples", "video")))
            with self.assertRaises(ValueError):
                store.save("X", context, model, dict(passed=False), [])
            (Path(directory) / "broken.json").write_text("{bad")
            self.assertEqual(len(store.all()), 1)


class RoutineTests(unittest.TestCase):
    def test_no_samples_before_target_ack_and_settle(self):
        routine = Routine("calibrate", 0)
        sample = dict(timestamp=0, raw=[.1, .2], latency_ms=20)
        routine.consume(sample, 1)
        self.assertEqual(routine.attempts, 0)
        routine.acknowledge("wrong", 1)
        self.assertIsNone(routine.painted)
        routine.acknowledge(routine.token, 1)
        routine.consume(sample, 1.3)
        self.assertEqual(routine.attempts, 0)

    def test_full_routine_and_independent_points(self):
        routine = Routine("calibrate", 0)
        clock = 0
        for index in range(16):
            routine.acknowledge(routine.token, clock)
            outcome = None
            for i in range(30):
                timestamp = clock + .7 + i / 15
                outcome = routine.consume(dict(timestamp=timestamp, raw=[.2, .3], latency_ms=30), timestamp)
                if outcome:
                    break
            self.assertEqual(outcome, "fit" if index == 15 else "next")
            clock = timestamp + .1
        self.assertEqual(routine.phase, "fitting")
        self.assertEqual(len(routine.training), 16)
        routine.begin_validation({"sentinel": True}, clock)
        self.assertEqual(routine.points, VALIDATION_POINTS)
        self.assertTrue(set(routine.points).isdisjoint(TRAIN_POINTS))
        self.assertEqual(routine.validation, [])

    def test_timeout_without_fake_point(self):
        routine = Routine("verify", 1)
        self.assertEqual(routine.consume(None, 14), "timeout")
        self.assertEqual(routine.validation, [])


if __name__ == "__main__":
    unittest.main()
