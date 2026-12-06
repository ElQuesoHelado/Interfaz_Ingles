"""Recorded interviews and explicit demo policy. No webcam or implicit export."""
import csv
import io
import tempfile
import unittest
from unittest.mock import patch

import cv2
import numpy as np

from engine import Engine
from lingua_gaze.calibration import DEMO_POLICY,evaluate_dual,apply_validation_policy
from lingua_gaze.interview import Interview
from lingua_gaze.posture import Posture,extract

CONTEXT=dict(monitor_id="fixture",monitor_width=1920,monitor_height=1080,scale=1.)


def sample(t,point=None,**kwargs):
    point=[.5,.5] if point is None else point
    return dict(valid=True,raw=point,filtered=point.copy(),capture_timestamp=t,timestamp=t-.05,**kwargs)


class DemoValidationTests(unittest.TestCase):
    def rows(self,error):
        return [dict(target=[.5,.5],attempts=12,predictions=[[.5+error/1920,.5]]*12,
                     filtered=[[.5+error/1920,.5]]*12,latencies=[20.]*12) for _ in range(9)]

    def test_exact_boundary_in_physical_pixels(self):
        for error,passed in ((149.9,True),(150.,True),(150.1,False)):
            report=evaluate_dual(self.rows(error),1920,1080,9,policy=DEMO_POLICY)
            self.assertEqual(report["passed"],passed)
        self.assertFalse(evaluate_dual(self.rows(100),1920,1080,9)["passed"])

    def test_high_local_error_and_dispersion_only_warn(self):
        rows=self.rows(20)
        for row in rows:
            row["filtered"]=[[.5+x/1920,.5] for x in (-140,140)*6]
        rows[0]["filtered"]=[[.9,.9]]*12
        report=evaluate_dual(rows,1920,1080,9,policy=DEMO_POLICY)
        self.assertTrue(report["passed"])
        self.assertIn("jitter_px",report["warnings"])
        self.assertIn("max_px",report["warnings"])

    def test_missing_data_coverage_and_latency_still_block(self):
        rows=self.rows(20)
        self.assertFalse(evaluate_dual(rows[:8],1920,1080,9,policy=DEMO_POLICY)["passed"])
        for row in rows:row["attempts"]=30
        self.assertIn("coverage",evaluate_dual(rows,1920,1080,9,policy=DEMO_POLICY)["failed"])
        for row in rows:row["attempts"]=12;row["latencies"]=[201.]*12
        self.assertIn("latency_ms",evaluate_dual(rows,1920,1080,9,policy=DEMO_POLICY)["failed"])
        rows[0]["filtered"]=[]
        self.assertFalse(evaluate_dual(rows,1920,1080,9,policy=DEMO_POLICY)["passed"])

    def test_nonfinite_metrics_cannot_pass(self):
        report=evaluate_dual(self.rows(20),1920,1080,9,policy=DEMO_POLICY)
        for key in ("median_px","coverage","latency_ms"):
            result=apply_validation_policy(dict(report,**{key:float("nan")}),DEMO_POLICY)
            self.assertFalse(result["passed"])
            self.assertIn(key,result["failed"])


class InterviewTests(unittest.TestCase):
    def setUp(self):
        self.record=Interview();self.record.new_scene("Correo",CONTEXT,0.)

    def test_explicit_start_pause_and_loss_do_not_accumulate(self):
        self.record.observe(sample(1),CONTEXT,1)
        self.assertEqual(len(self.record.rows),0)
        self.record.start(1)
        self.record.observe(sample(1.1),CONTEXT,1.1)
        self.record.observe(sample(1.2),CONTEXT,1.2)
        self.assertAlmostEqual(self.record.scene["valid_seconds"],.1)
        self.record.observe(dict(valid=False),CONTEXT,1.3)
        self.record.observe(sample(1.4),CONTEXT,1.4)
        self.assertAlmostEqual(self.record.scene["valid_seconds"],.1)
        self.record.pause(1.5);self.record.observe(sample(2),CONTEXT,2)
        self.assertEqual(len(self.record.rows),3)
        self.assertAlmostEqual(self.record.duration(10),.5)

    def test_participants_and_scenes_preserve_separate_data(self):
        self.record.start(1);self.record.observe(sample(1.1),CONTEXT,1.1)
        self.record.new_scene("Vocabulario",CONTEXT,2)
        self.assertFalse(self.record.recording)
        self.record.start(2);self.record.observe(sample(2.1),CONTEXT,2.1)
        self.record.new_participant(CONTEXT,3)
        self.record.start(3);self.record.observe(sample(3.1),CONTEXT,3.1)
        self.assertEqual([r["participant_id"] for r in self.record.rows],["P001","P001","P002"])
        self.assertEqual(len(set(r["scene_id"] for r in self.record.rows)),3)
        self.assertEqual(len(self.record.scenes),3)

    def test_export_retains_offscreen_points_and_quotes_labels(self):
        self.record.new_scene('=untrusted,"test"',CONTEXT,0)
        self.record.start(1);self.record.observe(sample(1.1,[-.1,1.2]),CONTEXT,1.1)
        row=list(csv.DictReader(io.StringIO(self.record.csv().lstrip('\ufeff'))))[0]
        self.assertEqual(float(row["raw_x"]),-192.)
        self.assertEqual(row["in_screen"],"False")
        self.assertEqual(row["region"],"fuera")
        self.assertEqual(float(row["normalized_x"]),-.1)
        self.assertTrue(row["scene"].startswith("'="))
        self.assertEqual(float(self.record.scene["heat"].sum()),0.)

    def test_heatmap_time_weights_and_png_geometry_alpha(self):
        self.record.start(1)
        for t in (1.1,1.2,1.3):self.record.observe(sample(t),CONTEXT,t)
        self.assertAlmostEqual(float(self.record.scene["heat"].sum()),.2,places=5)
        png=self.record.heat_png(self.record.scene["id"],full=True)
        image=cv2.imdecode(np.frombuffer(png,np.uint8),cv2.IMREAD_UNCHANGED)
        self.assertEqual(image.shape,(1080,1920,4))
        self.assertEqual(int(image[0,0,3]),0)
        self.assertGreater(int(image[540,960,3]),0)

    def test_fps_does_not_change_accumulated_duration(self):
        for hz in (10,30):
            record=Interview();record.new_scene("Test",CONTEXT,0);record.start(0)
            for t in np.linspace(1,2,hz+1):record.observe(sample(float(t)),CONTEXT,float(t))
            self.assertAlmostEqual(record.scene["valid_seconds"],1.,places=6)

    def test_geometry_change_stops_recording_and_old_scene_survives(self):
        self.record.start(1);self.record.observe(sample(1.1),CONTEXT,1.1)
        self.record.observe(sample(1.2),dict(CONTEXT,scale=2),1.2)
        self.assertFalse(self.record.recording)
        self.assertEqual(len(self.record.rows),1)
        self.assertEqual(self.record.scene["context"],CONTEXT)

    def test_limit_and_clear_do_not_delete_calibration(self):
        self.record.start(1)
        with patch("lingua_gaze.interview.MAX_SAMPLES",2):
            self.record.observe(sample(1.1),CONTEXT,1.1);self.record.observe(sample(1.2),CONTEXT,1.2)
            self.assertFalse(self.record.recording)
            with self.assertRaises(ValueError):self.record.start(2)
        self.record.clear();self.assertEqual(self.record.rows,[])

    def test_recording_requires_verified_engine_and_new_person_revokes(self):
        engine=Engine(lambda event:None)
        with self.assertRaises(ValueError):engine.command(dict(command="record_start"))
        engine.capture=object();engine.verified=True;engine.context=CONTEXT.copy()
        engine.command(dict(command="record_start"));self.assertTrue(engine.interview.recording)
        engine.command(dict(command="interview_participant"))
        self.assertFalse(engine.interview.recording);self.assertFalse(engine.verified)
        self.assertEqual(engine.interview.participant_id,"P002")


class PostureTests(unittest.TestCase):
    def test_invalid_profile_pose_is_unavailable(self):
        monitor=Posture()
        for bad in (None,[],[0.]*6,[0.,0.,float("nan"),0.,0.,0.]):
            monitor.reference=bad
            self.assertEqual(monitor.status([.5,.5,.1,0.,0.,0.]),"unavailable")

    def test_missing_pose_and_small_eye_motion_do_not_force_recalibration(self):
        points=np.zeros((468,3));points[33,:2]=[100,100];points[263,:2]=[200,100]
        points[1,:2]=[150,140];points[152,:2]=[150,220]
        pose=extract(points,640);monitor=Posture();monitor.begin()
        for _ in range(9):monitor.learn(pose)
        monitor.commit()
        self.assertEqual(monitor.status(pose),"stable")
        points[160,:2]=[999,999]
        self.assertEqual(monitor.status(extract(points,640)),"stable")
        points[:,0]+=60
        self.assertEqual(monitor.status(extract(points,640)),"shift")
        self.assertEqual(monitor.status(None),"unavailable")


if __name__=="__main__":unittest.main()
