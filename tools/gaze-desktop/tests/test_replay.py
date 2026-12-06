"""Reference solver parity and replay of a complete numerical capture, no webcam."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from engine import Engine
from lingua_gaze.calibration import evaluate_dual, fit_candidates, predict, train_model
from lingua_gaze.common import AdaptiveFilter, TRAIN_POINTS, model_filter_configuration
from lingua_gaze.tuning import fit_pipeline
from capture_fixture import training_fixture
from lingua_gaze.diagnostics import make_diagnostic
from lingua_gaze.replay import compare_diagnostic
from lingua_gaze.session import Routine

HERE = Path(__file__).resolve().parents[1]


class EngineObservationTests(unittest.TestCase):
    def test_late_inference_advances_filter_but_is_not_collected(self):
        engine = Engine(lambda event: None)
        x = np.array([[x,y] for y in (0,.5,1) for x in (0,.5,1)], dtype=float)
        engine.model = train_model(x, x)
        engine.model["features"] = "ray_projection"
        engine.context = dict(width=1280, height=720)
        engine.preview_time = 1000
        class VisionFixture:
            def process(self, frame, timestamp, preview):
                return dict(valid=True, projection=np.array([timestamp,.5]), gaze_origin=[0,0,1], gaze_direction=[0,0,-1], head_rotation=[0,0,0], normalized_angles=[0,0])
        engine.vision = VisionFixture()
        engine.routine = Routine("verify", 0)
        engine.routine.acknowledge(engine.routine.token, 0)
        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        for i, timestamp in enumerate((.7, .8, .9)):
            # .8 is fresh on delivery, but inference finishes after the deadline.
            times = [timestamp + .01, timestamp + .02, timestamp + (.5 if i == 1 else .03)]
            with patch("engine.now", side_effect=times):
                engine.process_frame((i, timestamp, frame))
        trace = engine.routine.validation_stream
        self.assertEqual([r["collected"] for r in trace], [True, False, True])
        self.assertTrue(all(r["filter_applied"] for r in trace))
        self.assertIn("projection", trace[1])
        self.assertGreater(trace[1]["latency_ms"], 350)
        self.assertEqual(len(engine.routine.samples), 2)


class CaptureReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(91)
        routine = training_fixture()
        model, candidates = fit_pipeline(routine.training, routine.training_stream, pixel_scale=(1920,1080))
        routine.begin_validation(model, 200.)
        output = AdaptiveFilter(model_filter_configuration(model))
        clock = 200.
        while True:
            routine.acknowledge(routine.token, clock + .1)
            target = routine.points[routine.index]
            for i in range(60):
                timestamp = clock + i / 15
                a = np.array(target) * [3., -2.] + [.2, .7] + rng.normal(0, .002, 2)
                g = rng.normal(size=3)
                # Use the same feature selector as the real engine.
                raw = predict(model, a)[0].tolist()
                filtered = output.update(raw, timestamp)
                sample = dict(timestamp=timestamp, projection=a, raw=raw, filtered=filtered,
                              latency_ms=50., quality={}, timings={}, fps=15., preview="excluded-image")
                # A late frame still advances the filter but cannot enter metrics.
                outcome = routine.consume(None if i == 17 else sample, timestamp,
                                          observation=dict(sample, filter_applied=True))
                if outcome:
                    break
            if outcome == "complete":
                break
            if outcome != "next":
                raise AssertionError("Fixture did not finish a validation target")
            clock = timestamp + .15
        report = evaluate_dual(routine.validation, 1920, 1080, expected_points=9)
        cls.data = make_diagnostic(routine,
            dict(monitor_width=1920, monitor_height=1080, width=1280, height=720),
            report, model, candidates)

    def test_export_is_finite_frozen_numeric_data_with_transition_frames(self):
        d = self.data
        self.assertEqual(d["schema"], 5)
        self.assertEqual(len(d["training"]), len(TRAIN_POINTS))
        self.assertEqual(len(d["validation"]), 9)
        self.assertFalse(d["camera_images_included"])
        self.assertNotIn("excluded-image", json.dumps(d, allow_nan=False))
        self.assertGreater(len(d["validation_stream"]), sum(len(r["predictions"]) for r in d["validation"]))
        self.assertTrue(any(not e["collected"] for e in d["validation_stream"]))
        self.assertEqual(len(d["training"][0]["samples"][0]["projection"]), 2)
        self.assertEqual(len(d["training_stream"]),d["collection_configuration"]["training_stream_frames"])

    def test_replay_matches_online_selection_raw_and_continuous_filter(self):
        result = compare_diagnostic(self.data)
        self.assertEqual(len(result["comparisons"]), 2)
        self.assertTrue(result["selection_reproduced"])
        self.assertFalse(result["operational_validation"])
        self.assertTrue(result["filter_reproduced"])
        chosen = next(c for c in result["comparisons"] if c["selected"])
        self.assertLess(chosen["max_prediction_difference_px"]["raw"], 1e-7)
        self.assertLess(chosen["max_prediction_difference_px"]["filtered"], 1e-7)
        for key in ("median_px", "p90_px", "max_px", "jitter_px"):
            self.assertAlmostEqual(chosen["report"][key], self.data["report"][key], places=6)

    def test_validation_labels_and_features_cannot_change_model_selection(self):
        corrupted = copy.deepcopy(self.data)
        for row in corrupted["validation"]:
            row["target"] = [-10., 10.]
        for event in corrupted["validation_stream"]:
            if "projection" in event:
                event["projection"] = [5., -5.]
        with patch("lingua_gaze.replay.fit_pipeline", wraps=fit_pipeline) as fit:
            result = compare_diagnostic(corrupted)
        self.assertTrue(result["selection_reproduced"])
        fitted_rows = fit.call_args.args[0]
        self.assertTrue(all(0<=v<=1 for row in fitted_rows for v in row["target"]))
        self.assertEqual(result["filter_configuration"],self.data["filter_configuration"])
        chosen = next(c for c in result["comparisons"] if c["selected"])
        self.assertGreater(chosen["report"]["median_px"], 1000)

    def test_schema_three_replays_with_frozen_original_policy(self):
        from lingua_gaze.legacy.ray_v1_projection import FIT_POLICY as old_policy, fit_candidates as old_fit
        from lingua_gaze.replay import training_arrays
        from lingua_gaze.common import FILTER_CONFIG
        data=copy.deepcopy(self.data)
        data["schema"]=3
        data["fit_configuration"]["policy"]=old_policy.copy()
        data.pop("training_stream")
        data.pop("filter_policy")
        model,_=old_fit(*training_arrays(data),pixel_scale=(1920,1080))
        data["selected"]=dict(model)
        data["filter_configuration"]=FILTER_CONFIG.copy()
        output=AdaptiveFilter(FILTER_CONFIG)
        rows=[dict(target=row["target"],attempts=row["attempts"],predictions=[],filtered=[],latencies=[]) for row in data["validation"]]
        for event in data["validation_stream"]:
            if event["filter_applied"]:
                event["raw"]=predict(model,event["projection"])[0].tolist()
                event["filtered"]=output.update(event["raw"],event["timestamp_s"])
            if event["collected"]:
                row=rows[event["point_index"]]
                row["predictions"].append(event["raw"])
                row["filtered"].append(event["filtered"])
                row["latencies"].append(event["latency_ms"])
        data["validation"]=rows
        data["report"]=evaluate_dual(rows,1920,1080,expected_points=9)
        with patch("lingua_gaze.replay.fit_pipeline",side_effect=AssertionError("No retune of legacy data")):
            replayed=compare_diagnostic(data)
        self.assertTrue(replayed["selection_reproduced"])
        chosen=next(row for row in replayed["comparisons"] if row["selected"])
        self.assertLess(chosen["max_prediction_difference_px"]["filtered"],1e-7)

    def test_missing_transition_data_and_future_policy_are_rejected(self):
        missing=copy.deepcopy(self.data)
        missing["training_stream"]=missing["training_stream"][1:]
        with self.assertRaisesRegex(ValueError,"muestras"):
            compare_diagnostic(missing)
        broken = copy.deepcopy(self.data)
        broken["validation_stream"] = broken["validation_stream"][10:]
        # The first removed frames are settling; remove a collected sample too.
        broken["validation_stream"] = [e for i, e in enumerate(broken["validation_stream"]) if i != 8]
        with self.assertRaisesRegex(ValueError, "muestras"):
            compare_diagnostic(broken)
        future = dict(self.data, fit_configuration=dict(policy={"version": "unknown"}))
        with self.assertRaisesRegex(ValueError, "política"):
            compare_diagnostic(future)


class LegacyReplayTests(unittest.TestCase):
    def test_schema_one_cannot_invent_refitting_or_open_camera(self):
        with patch("lingua_gaze.replay.fit_pipeline") as fit:
            result = compare_diagnostic(dict(schema=1, selected={"features": "geometry"}, report={}))
        fit.assert_not_called()
        self.assertEqual(result["comparisons"], [])
        self.assertIn("otra captura", result["replay_status"])

    def test_cli_keeps_original_and_existing_output_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "source.json", Path(directory) / "comparison.json"
            payload = json.dumps(dict(schema=1, report={}))
            source.write_text(payload)
            command = [sys.executable, str(HERE / "replay_diagnostic.py"), str(source), "--output", str(target)]
            run = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("sin abrir la cámara", run.stdout)
            exported = target.read_bytes()
            repeated = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(repeated.returncode, 2)
            self.assertEqual(source.read_text(), payload)
            self.assertEqual(target.read_bytes(), exported)


if __name__ == "__main__":
    unittest.main()
