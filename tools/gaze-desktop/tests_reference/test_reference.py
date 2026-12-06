"""Reference parity, data boundaries and lifecycle; no human accuracy claims."""
import copy
import json
import os
from pathlib import Path
import select
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np

from engine import Engine
from lingua_gaze.calibration import ProfileStore,DEMO_POLICY
from lingua_gaze.common import TRAIN_POINTS,VALIDATION_POINTS
from lingua_gaze.diagnostics import make_diagnostic
from lingua_gaze.reference_backend import (Backend,ReferenceFilter,decode_calibrator,
    encode_svm,evaluate_reference,fit_pipeline,new_calibrator,predict,select_filter,LEGACY_FILTER_POLICY)
from lingua_gaze.reference_loader import component,verify_reference
from lingua_gaze.reference_replay import compare_diagnostic
from lingua_gaze.session import Routine

HERE=Path(__file__).resolve().parents[1]


def features(target,offset=0):
    return np.tile([*target,.2],86).astype(np.float32)+offset


def fixture(filter_policy=None,validation_policy=None):
    routine=Routine("calibrate",0.)
    clock=0.
    for index,target in enumerate(TRAIN_POINTS):
        samples=[]
        for _ in range(12):
            clock+=.05
            sample=dict(timestamp=clock,appearance=features(target))
            samples.append(sample)
            routine.training_stream.append(dict(sample,point_index=index,collected=True,filter_applied=False))
        routine.training.append(dict(target=target,group=index,samples=samples,attempts=12))
    model,candidates=fit_pipeline(routine.training,routine.training_stream,filter_policy=filter_policy)
    routine.begin_validation(model,clock)
    output=ReferenceFilter(model["filter_configuration"])
    for index,target in enumerate(VALIDATION_POINTS):
        samples=[]
        for step in range(40):
            clock+=.05
            appearance=features(target)
            raw=predict(model,appearance)[0].tolist()
            filtered=output.update(raw,clock)
            sample=dict(timestamp=clock,appearance=appearance,raw=raw,filtered=filtered,
                filter_delay_ms=output.delay_ms,latency_ms=30.)
            if step>=15:samples.append(sample)
            routine.validation_stream.append(dict(sample,point_index=index,collected=step>=15,filter_applied=True))
        routine.validation.append(Routine.validation_entry(target,samples,25))
    context=dict(monitor_width=1920,monitor_height=1080,camera_id="fixture",width=1280,height=720,monitor_id="fixture",scale=1)
    report=evaluate_reference(routine.validation,1920,1080,expected_points=9,policy=validation_policy)
    backend=Backend()
    if filter_policy:backend.filter_policy=filter_policy
    data=make_diagnostic(routine,context,report,model,candidates,backend=backend)
    return routine,model,candidates,context,data


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(cv2,"VideoCapture",side_effect=AssertionError("Camera forbidden")):
            cls.routine,cls.model,cls.candidates,cls.context,cls.data=fixture()

    def test_source_hashes_and_import_without_camera(self):
        with patch.object(cv2,"VideoCapture",side_effect=AssertionError("Camera forbidden")):
            self.assertEqual(len(verify_reference()),64)
            self.assertFalse(new_calibrator().svr_x.isTrained())
        import sys
        self.assertNotIn("lingua_gazefollower_reference.GazeFollower",sys.modules)
        self.assertNotIn("torch",sys.modules)

    def test_serialized_svr_matches_original_without_scaling(self):
        x=np.asarray([s["appearance"] for r in self.routine.training for s in r["samples"]],np.float32)
        y=np.asarray([r["target"] for r in self.routine.training for _ in r["samples"]],np.float32)
        direct=new_calibrator();direct.calibrate(x,y)
        inputs=np.array([features([.15,.85]),features([.75,.35])])
        expected=np.array([direct.predict(row,row[:2])[1] for row in inputs])
        np.testing.assert_array_equal(predict(self.model,inputs),expected)
        restored=decode_calibrator(encode_svm(direct.svr_x),encode_svm(direct.svr_y))
        np.testing.assert_array_equal(restored.predict(inputs[0],inputs[0,:2])[1],expected[0])

    def test_heuristic_exact_upstream_values(self):
        for n in (1,2):
            direct=component("filter.HeuristicFilter","HeuristicFilter")(look_ahead=n)
            output=ReferenceFilter(dict(kind="gazefollower-heuristic",look_ahead=n,stale_seconds=.35))
            for i,p in enumerate(np.random.default_rng(5).uniform(-.2,1.2,(80,2))):
                np.testing.assert_array_equal(output.update(p.tolist(),i*.05),direct.filter_values(p.tolist(),i*.05))
            self.assertAlmostEqual(output.delay_ms,n*50.)

    def test_small_and_large_steps_obey_delay_budget(self):
        config,audit=select_filter(self.routine.training_stream,(1920,1080))
        self.assertEqual(config["look_ahead"],1)
        self.assertLessEqual(audit["selected"]["response"]["max_ms"],150)
        self.assertLessEqual(audit["candidates"][0]["response"]["max_ms"],150)
        slow=[dict(appearance=features([.5,.5]),timestamp=i*.2) for i in range(20)]
        self.assertEqual(select_filter(slow,(1920,1080))[0]["look_ahead"],0)

    def test_filter_rejects_invalid_and_resets_stale_without_clamping(self):
        output=ReferenceFilter(self.model["filter_configuration"])
        self.assertEqual(output.update([1.5,-.5],1.),[1.5,-.5])
        self.assertIsNone(output.update([.5,.5],1.))
        self.assertIsNone(output.update([float("nan"),.5],1.1))
        self.assertEqual(output.update([.2,.3],2.),[.2,.3])
        self.assertEqual(output.delay_ms,0)

    def test_adaptive_window_drops_when_frame_rate_decreases(self):
        output=ReferenceFilter(dict(kind="gazefollower-heuristic-adaptive-v2",look_ahead=2,stale_seconds=.35))
        for i in range(12):output.update([.5,.5],1+i*.05)
        self.assertEqual(output.active_look_ahead,2)
        self.assertAlmostEqual(output.delay_ms,100.)
        for t in (1.75,1.95,2.15):
            output.update([.6,.4],t)
            self.assertEqual(output.active_look_ahead,0)
            self.assertEqual(output.delay_ms,0.)
            self.assertEqual(output.output_timestamp,t)
        self.assertGreater(output.window_changes,1)
        output.update([.6,.4],3.)
        self.assertEqual(output.delay_ms,0.)

    def test_observed_cadence_allows_larger_original_window_without_error_regression(self):
        # Numerical noise fixture tests selection, not human gaze accuracy.
        rng=np.random.default_rng(7)
        stream=[dict(timestamp=i*.05,appearance=(np.array([.5,.5])+rng.normal(0,.03,2)).tolist(),
            point_index=0,collected=i>10) for i in range(180)]
        with patch("lingua_gaze.reference_backend.predict",side_effect=lambda model,p:np.array([p])):
            config,audit=select_filter(stream,(1920,1080),training=[dict(target=[.5,.5])],model={"fixture":True})
        self.assertEqual(config["look_ahead"],2)
        selected=audit["selected"]
        self.assertLess(selected["metrics"]["jitter_px"],audit["baseline"]["jitter_px"])
        for key in ("median_px","max_px"):
            self.assertLessEqual(selected["metrics"][key],audit["baseline"][key])
        self.assertLessEqual(selected["response"]["max_ms"],150.)

    def test_historical_policy_replay_is_not_reinterpreted(self):
        *_,data=fixture(filter_policy=LEGACY_FILTER_POLICY)
        self.assertNotIn("validation_policy",data)
        self.assertEqual(data["filter_configuration"]["kind"],"gazefollower-heuristic")
        result=compare_diagnostic(data)
        self.assertTrue(result["filter_reproduced"])
        self.assertEqual(result["comparisons"][0]["report"],data["report"])

    def test_new_demo_policy_roundtrips_and_is_not_live_verification(self):
        *_,data=fixture(validation_policy=DEMO_POLICY)
        self.assertEqual(data["validation_policy"],DEMO_POLICY)
        result=compare_diagnostic(data)
        self.assertEqual(result["comparisons"][0]["report"],data["report"])
        self.assertFalse(result["operational_validation"])

    def test_export_replay_full_stream_exact(self):
        data=self.data
        self.assertEqual(data["schema"],6)
        self.assertFalse(data["camera_images_included"])
        result=compare_diagnostic(data)
        self.assertTrue(result["selection_reproduced"])
        self.assertTrue(result["filter_reproduced"])
        self.assertFalse(result["operational_validation"])
        self.assertLess(result["comparisons"][0]["max_prediction_difference_px"]["filtered"],1e-6)
        self.assertEqual(result["comparisons"][0]["report"],data["report"])

    def test_validation_cannot_change_fit(self):
        changed=copy.deepcopy(self.data)
        for row in changed["validation"]:row["target"]=[.99,.99]
        result=compare_diagnostic(changed,current_filter=True)
        self.assertEqual(result["preview_model"]["svr_xml"],self.model["svr_xml"])
        self.assertEqual(result["filter_configuration"],self.model["filter_configuration"])
        self.assertFalse(result["comparisons"][0]["report"]["passed"])

    def test_incomplete_trace_and_legacy_features_rejected(self):
        changed=copy.deepcopy(self.data);changed["validation_stream"].pop()
        with self.assertRaises(ValueError):compare_diagnostic(changed)
        with self.assertRaises(ValueError):predict(self.model,[.5,.5])
        changed=copy.deepcopy(self.data);changed["processing"]="ethxgaze-resnet18-ray-v1"
        with self.assertRaises(ValueError):compare_diagnostic(changed)

    def test_measured_filter_delay_blocks_approval(self):
        rows=copy.deepcopy(self.routine.validation)
        for row in rows:row["filter_delays"]=[200.]*25
        report=evaluate_reference(rows,1920,1080,9)
        self.assertFalse(report["passed"])
        self.assertIn("filter_delay_ms",report["failed"])

    def test_profile_roundtrip_and_failed_result_not_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            store=Backend.store();store.directory=Path(directory)
            profile=store.save("fixture",self.context,self.model,dict(passed=True),self.candidates)
            self.assertEqual(store.all()[0]["model"],self.model)
            self.assertEqual(ProfileStore(directory).all(),[])
            with self.assertRaises(ValueError):store.save("fail",self.context,self.model,dict(passed=False),[])
            self.assertEqual(len(list(Path(directory).glob("*.json"))),1)

    def test_cancel_failure_and_preview_restore_reference_filter(self):
        events=[];engine=Engine(events.append,Backend())
        with tempfile.TemporaryDirectory() as directory:
            engine.store.directory=Path(directory)
            engine.context=self.context.copy()
            previous_model=dict(self.model,posture_reference=[.5,.5,.1,0.,0.,0.])
            engine.previous=(previous_model,None,True)
            engine.posture.reference=[.1,.1,.2,0.,0.,0.]
            engine.routine=Routine("calibrate",1)
            engine.cancel_routine()
            self.assertTrue(engine.verified)
            self.assertEqual(engine.filter.configuration,self.model["filter_configuration"])
            self.assertEqual(engine.posture.reference,previous_model["posture_reference"])
            routine=copy.deepcopy(self.routine)
            for row in routine.validation:
                row["predictions"]=[[.99,.99]]*len(row["predictions"])
                row["filtered"]=[[.99,.99]]*len(row["filtered"])
            engine.routine=routine;engine.previous=(previous_model,None,True)
            engine.posture.reference=[.1,.1,.2,0.,0.,0.]
            engine.finish_routine()
            self.assertFalse(engine.verified)
            self.assertIs(engine.preview_model,routine.fit)
            self.assertEqual(engine.store.all(),[])
            self.assertEqual(engine.filter.configuration,self.model["filter_configuration"])
            self.assertEqual(engine.posture.reference,previous_model["posture_reference"])

    def test_worker_ready_without_camera(self):
        read_fd,write_fd=os.pipe()
        with tempfile.TemporaryDirectory() as directory:
            environment=dict(os.environ,XDG_DATA_HOME=directory)
            with subprocess.Popen([str(HERE/".venv-reference/bin/python"),str(HERE/"engine.py"),"--backend","gazefollower","--events-fd",str(write_fd)],
                stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,pass_fds=(write_fd,),env=environment) as process:
                os.close(write_fd)
                with os.fdopen(read_fd) as events:
                    self.assertTrue(select.select([events],[],[],15)[0])
                    ready=json.loads(events.readline())
                    self.assertEqual(ready["type"],"ready")
                    self.assertIn("GazeFollower",ready["engine"])
                    self.assertEqual(json.loads(events.readline())["type"],"devices")
                    self.assertEqual(json.loads(events.readline())["type"],"profiles")
                    process.stdin.write('{"command":"quit"}\n');process.stdin.flush()
                    process.communicate(timeout=10)
                    self.assertEqual(process.returncode,0)

    def test_engine_uses_appearance_and_reports_delayed_timestamp(self):
        events=[];engine=Engine(events.append,Backend())
        class FixtureVision:
            def process(self,*args,**kwargs):
                return dict(valid=True,appearance=features([.5,.5]))
        engine.vision=FixtureVision();engine.context=self.context.copy()
        engine.model=self.model;engine.reset_filter(self.model)
        engine.preview_time=1000
        frame=np.zeros((720,1280,3),np.uint8)
        with patch("engine.now",return_value=100.02):engine.process_frame((1,100.,frame))
        self.assertIsNone(events[-1]["point"])
        engine.verified=True
        for index in range(1,5):
            timestamp=100.+index*.05
            with patch("engine.now",return_value=timestamp+.02):
                engine.process_frame((index+1,timestamp,frame))
        self.assertTrue(events[-1]["valid"])
        self.assertIsNotNone(events[-1]["point"])
        self.assertAlmostEqual(events[-1]["timestamp"],100.15)
        np.testing.assert_array_equal(events[-1]["point"],predict(self.model,features([.5,.5]))[0])

    def test_background_fit_enters_independent_validation(self):
        engine=Engine(lambda event:None,Backend())
        engine.context=self.context.copy()
        routine=Routine("calibrate",0)
        routine.training=copy.deepcopy(self.routine.training)
        routine.training_stream=copy.deepcopy(self.routine.training_stream)
        routine.phase="fitting";engine.routine=routine
        engine.begin_fit();engine.fit_thread.join(timeout=10)
        self.assertFalse(engine.fit_thread.is_alive())
        while not engine.commands.empty():engine.command(engine.commands.get())
        self.assertEqual(routine.phase,"validate")
        self.assertEqual(routine.points,list(VALIDATION_POINTS))
        self.assertEqual(engine.filter.configuration,self.model["filter_configuration"])


if __name__=="__main__":unittest.main()
