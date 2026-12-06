"""Causal spike handling, response and numeric recovery; never opens a camera."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from engine import Engine
from lingua_gaze.common import AdaptiveFilter, model_filter_configuration
from lingua_gaze.tuning import response_check


CONFIG = dict(kind="fixation-v1", tau_seconds=.15, gate_sigma=2.5,
              noise_x=.024, noise_y=.046, stale_seconds=.35)


class FixationTests(unittest.TestCase):
    def test_single_spike_is_pending_but_consistent_relocation_is_followed(self):
        f=AdaptiveFilter(CONFIG)
        f.update([.3,.4],0.)
        self.assertEqual(f.update([.8,.9],.07),[.3,.4])
        self.assertEqual(f.state,"pending")
        self.assertEqual(f.update([.3,.4],.14),[.3,.4])
        self.assertIsNone(f.pending)
        self.assertEqual(f.update([.8,.9],.21),[.3,.4])
        np.testing.assert_allclose(f.update([.81,.89],.28),[.805,.895])
        self.assertEqual(f.state,"relocated")

    def test_opposite_spikes_do_not_confirm_and_small_motion_is_not_frozen(self):
        f=AdaptiveFilter(CONFIG)
        f.update([.5,.5],0.)
        self.assertEqual(f.update([.8,.8],.07),[.5,.5])
        self.assertEqual(f.update([.2,.2],.14),[.5,.5])
        for i in range(3,25):
            value=f.update([.51,.51],i*.07)
        np.testing.assert_allclose(value,[.51,.51],atol=1e-5)

    def test_invalid_samples_cannot_confirm_and_stale_gap_clears_pending(self):
        f=AdaptiveFilter(CONFIG)
        f.update([.3,.4],1.)
        f.update([.8,.9],1.07)
        state=(f.t,f.value.copy(),f.pending.copy())
        self.assertIsNone(f.update([.8,.9],1.06))
        self.assertIsNone(f.update([float("nan"),.9],1.1))
        self.assertEqual((f.t,f.value,f.pending),state)
        self.assertEqual(f.update([1.2,-.2],2.),[1.2,-.2])
        self.assertIsNone(f.pending)
        f.reset()
        self.assertIsNone(f.t)
        self.assertIsNone(f.value)

    def test_response_at_multiple_cadences_respects_budget_and_detects_ineligible_noise(self):
        trace=[dict(timestamp=i/14.5) for i in range(125)]
        response=response_check(CONFIG,trace)
        self.assertTrue(response["passed"])
        self.assertLessEqual(response["max_ms"],150)
        slow=dict(CONFIG,noise_x=1.,noise_y=1.,tau_seconds=.6)
        self.assertFalse(response_check(slow,trace)["passed"])

    def test_fixation_smoothing_reduces_noise_without_a_target_input(self):
        rng=np.random.default_rng(390)
        raw=rng.normal([.4,.6],[.012,.023],(200,2))
        f=AdaptiveFilter(CONFIG)
        output=np.array([f.update(p.tolist(),i/15) for i,p in enumerate(raw)])
        self.assertLess(np.std(output[20:],axis=0).mean(),np.std(raw[20:],axis=0).mean())
        self.assertLess(np.linalg.norm(np.median(output[20:],axis=0)-[.4,.6]),.01)

    def test_profile_configuration_rejects_corruption(self):
        self.assertEqual(model_filter_configuration(dict(filter_configuration=CONFIG)),CONFIG)
        for change in (dict(kind="unknown"),dict(noise_x=0),dict(gate_sigma=float("nan")),
                       dict(stale_seconds=.5),dict(tau_seconds=True)):
            with self.assertRaises(ValueError):
                model_filter_configuration(dict(filter_configuration=dict(CONFIG,**change)))


class DiagnosticRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_replay import CaptureReplayTests
        CaptureReplayTests.setUpClass()
        cls.data=copy.deepcopy(CaptureReplayTests.data)

    def engine(self,events):
        engine=Engine(events.append)
        engine.capture=object()  # No camera construction.
        engine.context=copy.deepcopy(self.data["context"])
        return engine

    def test_recovery_stays_unverified_and_never_saves_or_overwrites_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/"capture.json"
            source.write_text(json.dumps(self.data))
            original=source.read_bytes()
            events=[];engine=self.engine(events)
            with patch.object(engine.store,"save",side_effect=AssertionError("No profile promotion")):
                engine.command(dict(command="load_diagnostic",path=str(source)))
            self.assertFalse(engine.verified)
            self.assertFalse(engine.diagnostic_preview)
            self.assertIsNotNone(engine.preview_model)
            self.assertEqual(engine.diagnostic,self.data)
            self.assertEqual(source.read_bytes(),original)
            report=events[-1]["report"]
            self.assertTrue(report["replayed"])
            self.assertFalse(report["passed"])
            self.assertTrue(events[-1]["preview_available"])
            engine.command(dict(command="diagnostic_preview",value=True))
            self.assertTrue(engine.diagnostic_preview)
            self.assertEqual(engine.filter.configuration,engine.preview_model["filter_configuration"])
            engine.command(dict(command="diagnostic_preview",value=False))
            self.assertFalse(engine.diagnostic_preview)

    def test_incompatible_incomplete_and_approved_state_are_rejected_without_state_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/"capture.json"
            engine=self.engine([])
            for data in (dict(self.data,partial=True),dict(self.data,context=dict(self.data["context"],width=1920)),
                         dict(self.data,training=self.data["training"][:-1]),
                         dict(self.data,validation=self.data["validation"][:-1])):
                source.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    engine.command(dict(command="load_diagnostic",path=str(source)))
                self.assertIsNone(engine.preview_model)
            source.write_text(json.dumps(self.data))
            engine.verified=True
            with self.assertRaises(ValueError):
                engine.command(dict(command="load_diagnostic",path=str(source)))
            self.assertTrue(engine.verified)

    def test_schema_four_replay_keeps_frozen_filter_and_current_comparison_is_explicit(self):
        from lingua_gaze.legacy.personal_v1_tuning import FILTER_POLICY, fit_pipeline
        from lingua_gaze.replay import compare_diagnostic
        data=copy.deepcopy(self.data)
        training=[dict(r,samples=[dict(s,timestamp=s["timestamp_s"]) for s in r["samples"]]) for r in data["training"]]
        stream=[dict(e,timestamp=e["timestamp_s"]) for e in data["training_stream"]]
        model,_=fit_pipeline(training,stream)
        data.update(schema=4,selected=model,filter_policy=FILTER_POLICY,filter_configuration=model["filter_configuration"])
        # Compare the historical policy even if the stored report came from another filter.
        with patch("lingua_gaze.replay.fit_pipeline",side_effect=AssertionError("No legacy retuning")):
            result=compare_diagnostic(data)
        self.assertTrue(result["filter_reproduced"])
        self.assertNotIn("preview_model",result)
        current=compare_diagnostic(data,current_filter=True)
        self.assertTrue(current["current_filter"])
        self.assertFalse(current["operational_validation"])
        self.assertIn("preview_model",current)

    def test_recovery_is_still_unverified_when_offline_numbers_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            source=Path(directory)/"capture.json"
            source.write_text(json.dumps(self.data))
            events=[];engine=self.engine(events)
            result=dict(preview_model=dict(filter_configuration=CONFIG),
                comparisons=[dict(selected=True,report=dict(passed=True,failed=[]))])
            with patch("engine.compare_diagnostic",return_value=result), patch.object(engine.store,"save") as save:
                engine.command(dict(command="load_diagnostic",path=str(source)))
            self.assertFalse(events[-1]["report"]["passed"])
            self.assertTrue(events[-1]["report"]["replayed"])
            self.assertFalse(engine.verified)
            save.assert_not_called()


if __name__=="__main__":
    unittest.main()
