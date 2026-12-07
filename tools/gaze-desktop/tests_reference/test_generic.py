"""Geometry, modes and data boundaries. No webcam and no accuracy claims."""
import copy
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from engine import Engine
from lingua_gaze.generic import DeviceSettings,display_geometry,predict,validate_geometry
from lingua_gaze.reference_backend import Backend
from lingua_gaze.reference_replay import compare_diagnostic
from tests_reference.test_reference import fixture

CONTEXT=dict(camera_id="fixture-camera",width=1280,height=720,monitor_id="fixture-screen",
    monitor_width=1920,monitor_height=1080,scale=1.,processing=Backend.processing)


def appearance(point,geometry):
    result=np.zeros(258,np.float32)
    result[:2]=[point[0]*geometry["width_cm"]-geometry["camera_x_cm"],
        geometry["camera_y_cm"]-point[1]*geometry["height_cm"]]
    return result


class GeometryTests(unittest.TestCase):
    def test_units_orientation_and_both_laptop_sizes(self):
        for size in (14.,15.6):
            geometry=display_geometry(0,0,(1920,1080),diagonal=size)
            for point in ((0,0),(.5,.5),(1,1),(-.2,1.2)):
                np.testing.assert_allclose(predict(appearance(point,geometry),geometry,(1920,1080)),point,atol=1e-7)
            # Resolution/DPR changes cannot reinterpret the physical model output.
            point=appearance((.3,.7),geometry)
            np.testing.assert_allclose(predict(point,geometry,(3840,2160)),predict(point,geometry,(1920,1080)))

    def test_hardware_geometry_or_explicit_preset_no_invented_diagonal(self):
        geometry=display_geometry(344,194,(1920,1080))
        self.assertEqual(geometry["width_cm"],34.4)
        self.assertEqual(geometry["camera_y_cm"],-.68)
        self.assertEqual(display_geometry(0,0,(1920,1080),diagonal=14,offset_x=2,above_top=3)["camera_y_cm"],-3.)
        for dimensions in ((0,0),(344,0),(1000,10)):
            with self.assertRaises(ValueError):display_geometry(*dimensions,(1920,1080))
        for value in (None,{},dict(geometry,width_cm=0),dict(geometry,camera_x_cm=float("nan"))):
            with self.assertRaises(ValueError):validate_geometry(value)

    def test_device_settings_are_not_personal_profiles_and_invalid_save_is_atomic(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"devices.json";settings=DeviceSettings(path)
            geometry=display_geometry(0,0,(1920,1080),diagonal=15.6)
            settings.save("camera","monitor",geometry)
            self.assertEqual(settings.load("camera","monitor"),geometry)
            self.assertIsNone(settings.load("other","monitor"))
            previous=path.read_bytes()
            with self.assertRaises(ValueError):settings.save("camera","monitor",{})
            self.assertEqual(path.read_bytes(),previous)
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            self.assertNotIn("profiles",json.loads(path.read_text()))
            for invalid in ([],None,"invalid",{"schema":1,"devices":[]}):
                path.write_text(json.dumps(invalid))
                self.assertIsNone(settings.load("camera","monitor"))


class GenericEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.personal_routine,cls.personal_model,*_=fixture()

    def setUp(self):
        self.events=[];self.engine=Engine(self.events.append,Backend())
        self.temp=tempfile.TemporaryDirectory();self.engine.store.directory=Path(self.temp.name)
        self.engine.context=CONTEXT.copy()
        self.geometry=display_geometry(0,0,(1920,1080),diagonal=15.6)
        self.engine.command(dict(command="geometry",geometry=self.geometry))
        self.point=[.5,.5];self.valid=True
        owner=self
        class Vision:
            def process(self,*args,**kwargs):
                return dict(valid=True,appearance=appearance(owner.point,owner.engine.generic_geometry)) if owner.valid else dict(valid=False,reason="No face")
        class Capture:
            closed=False
            def close(self):self.closed=True
        self.engine.vision=Vision();self.engine.capture=Capture();self.engine.preview_time=100000
        self.frame=np.zeros((720,1280,3),np.uint8);self.sequence=0

    def tearDown(self):self.temp.cleanup()

    def frame_at(self,t):
        self.sequence+=1
        with patch("engine.now",return_value=t+.02):self.engine.process_frame((self.sequence,t,self.frame))
        return self.events[-1]

    def test_first_valid_point_without_fit_and_explicit_recording(self):
        event=self.frame_at(100.)
        self.assertEqual(event["tracking_mode"],"generic")
        np.testing.assert_allclose(event["point"],[.5,.5],atol=1e-6)
        self.assertFalse(self.engine.verified);self.assertIsNone(self.engine.model)
        self.assertEqual(self.engine.interview.rows,[])
        self.engine.command(dict(command="record_start"))
        self.frame_at(100.05);self.frame_at(100.1)
        row=list(csv.DictReader(io.StringIO(self.engine.interview.csv().lstrip('\ufeff'))))[0]
        self.assertEqual(row["tracking_mode"],"generic")
        self.assertEqual(float(row["width_cm"]),self.geometry["width_cm"])
        self.assertEqual(row["profile_id"],"")
        self.assertEqual(row["filter_policy"],"generic-cadence-stability-v2")
        self.assertIn(row["filter_kind"],("heuristic","one-euro"))
        self.assertEqual(self.engine.store.all(),[])

    def test_missing_geometry_has_no_point_and_cannot_record(self):
        self.engine.generic_geometry=None;self.valid=False
        self.assertIsNone(self.frame_at(100.)["point"])
        with self.assertRaises(ValueError):self.engine.command(dict(command="record_start"))

    def test_loss_offscreen_and_pause_never_invent_a_center(self):
        self.engine.command(dict(command="record_start"));self.frame_at(100.)
        self.valid=False
        self.assertIsNone(self.frame_at(100.1)["point"])
        self.assertEqual(len(self.engine.interview.rows),1)
        self.valid=True;self.point=[1.5,-.5]
        self.assertIsNone(self.frame_at(101.)["point"])
        self.assertGreater(self.engine.interview.rows[-1]["raw_x"],1920)
        self.engine.command(dict(command="pause",value=True))
        self.assertIsNone(self.frame_at(101.1)["point"])
        self.assertFalse(self.engine.interview.recording)
        self.assertFalse(self.engine.capture.closed)

    def test_geometry_and_participant_changes_keep_data_separate(self):
        self.engine.command(dict(command="record_start"));self.frame_at(100.)
        epoch=self.engine.tracking_epoch
        first=copy.deepcopy(self.engine.interview.scene["context"])
        self.engine.command(dict(command="geometry",geometry=dict(self.geometry,camera_y_cm=-2)))
        self.assertGreater(self.engine.tracking_epoch,epoch)
        self.assertFalse(self.engine.interview.recording)
        self.assertEqual(self.engine.interview.scenes[0]["context"],first)
        self.assertEqual(len(self.engine.interview.scenes),2)
        self.engine.command(dict(command="record_start"));self.frame_at(101.)
        self.engine.command(dict(command="interview_participant"))
        self.assertEqual(self.engine.tracking_mode,"generic")
        self.assertFalse(self.engine.verified)
        self.engine.command(dict(command="record_start"));self.frame_at(102.)
        self.assertEqual(self.engine.interview.rows[-1]["participant_id"],"P002")
        self.assertEqual(len(self.engine.interview.scenes),3)

    def test_cancel_returns_to_generic_personal_success_separates_scene(self):
        self.engine.command(dict(command="record_start"));self.frame_at(100.)
        self.engine.command(dict(command="calibrate",alias="Test"));self.engine.cancel_routine()
        self.assertEqual(self.engine.tracking_mode,"generic")
        self.assertFalse(self.engine.interview.recording)
        self.engine.routine=copy.deepcopy(self.personal_routine)
        self.engine.previous=(None,None,False)
        self.engine.finish_routine()
        self.assertEqual(self.engine.tracking_mode,"personal")
        self.assertTrue(self.engine.verified)
        self.assertEqual(self.engine.interview.scene["context"]["tracking_mode"],"personal")
        self.assertEqual(self.engine.interview.scenes[0]["context"]["tracking_mode"],"generic")

    def test_preview_cannot_record_and_generic_return_does_not_resume(self):
        self.engine.command(dict(command="record_start"));self.frame_at(100.)
        self.engine.preview_model=self.personal_model
        self.engine.command(dict(command="diagnostic_preview",value=True))
        self.assertEqual(self.engine.tracking_mode,"preview")
        with self.assertRaises(ValueError):self.engine.command(dict(command="record_start"))
        self.engine.command(dict(command="diagnostic_preview",value=False))
        self.assertEqual(self.engine.tracking_mode,"generic")
        self.assertFalse(self.engine.interview.recording)

    def test_cancel_restores_an_explicit_diagnostic_preview(self):
        self.engine.preview_model=self.personal_model
        self.engine.command(dict(command="diagnostic_preview",value=True))
        self.engine.command(dict(command="calibrate",alias="Test"))
        self.engine.cancel_routine()
        self.assertEqual(self.engine.tracking_mode,"preview")
        self.assertTrue(self.events[-1]["diagnostic_preview"])
        self.assertFalse(self.engine.recordable)

    def test_independent_generic_check_never_fits_or_approves_a_profile(self):
        geometry=copy.deepcopy(self.engine.generic_geometry)
        with patch("engine.now",return_value=100.):self.engine.command(dict(command="check_generic"))
        clock=100.
        while self.engine.routine:
            routine=self.engine.routine
            self.point=list(routine.points[routine.index]);routine.acknowledge(routine.token,clock)
            for i in range(60):
                self.frame_at(clock+i*.05)
                if self.engine.routine is None or routine.painted is None:break
            clock+=i*.05+.05
        report=next(e["report"] for e in reversed(self.events) if e["type"]=="routine_end")
        self.assertTrue(report["generic"]);self.assertEqual(len(report["points"]),9)
        self.assertEqual(self.engine.generic_geometry,geometry)
        self.assertIsNone(self.engine.model);self.assertFalse(self.engine.verified)
        self.assertEqual(self.engine.store.all(),[])
        self.assertEqual(self.engine.diagnostic["training"],[])
        self.assertEqual(compare_diagnostic(self.engine.diagnostic)["comparisons"],[])
