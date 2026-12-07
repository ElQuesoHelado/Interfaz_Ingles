"""Motion/noise trade-off, timestamp safety and measured device geometry."""
import math
import unittest

import numpy as np

from audit_generic import audit
from lingua_gaze.generic import display_geometry,measured_geometry
from lingua_gaze.generic_filter import GenericFilter


class StabilityTests(unittest.TestCase):
    def setUp(self):
        self.geometry=display_geometry(0,0,(1920,1080),diagonal=15.6)

    def test_noise_reduction_preserves_low_fps_and_small_movements(self):
        result=audit()
        self.assertLessEqual(result["max_response_ms"],150.+1e-6)
        for row in result["noise"]:
            if row["hz"]>=25:self.assertLess(row["ratio_to_previous"],.90)
            else:self.assertAlmostEqual(row["ratio_to_previous"],1.)
        for row in result["isolated_spikes"]:self.assertLess(row["max_isolated_spike_px"],1e-6)

    def test_fps_changes_gaps_and_invalid_values_do_not_replay_stale_points(self):
        output=GenericFilter(self.geometry);t=1.;emitted=[]
        for interval in [1/30]*90+[1/8]*30+[1/30]*90:
            t+=interval;value=output.update([.4,.6],t)
            if value is not None:emitted.append(output.output_timestamp)
        self.assertEqual(output.active_kind,"one-euro")
        self.assertTrue(all(a<b for a,b in zip(emitted,emitted[1:])))
        previous=output.t
        for point,stamp in (([math.nan,0],t+1),([0,0],math.inf),([0,0],t-1)):
            self.assertIsNone(output.update(point,stamp));self.assertEqual(output.t,previous)
        np.testing.assert_allclose(output.update([1.4,-.2],t+1),[1.4,-.2])
        self.assertEqual(output.active_kind,"heuristic")

    def test_slow_camera_immediately_disables_extra_smoothing(self):
        output=GenericFilter(self.geometry)
        for i in range(90):output.update([.5,.5],1+i/30)
        self.assertEqual(output.active_kind,"one-euro")
        output.update([.7,.7],output.t+.125)
        self.assertEqual(output.active_kind,"heuristic")
        self.assertLessEqual(output.delay_ms,150.)

    def test_measured_geometry_uses_lens_position_without_personal_fit(self):
        measured=measured_geometry(31.,17.44,(1920,1080),offset_x=-2.,above_top=1.2)
        self.assertEqual(measured["camera_x_cm"],13.5)
        self.assertEqual(measured["camera_y_cm"],-1.2)
        output=GenericFilter(measured)
        self.assertIsNone(output.update([0,0],math.nan))
        for i in range(60):value=output.update([1.2,-.1],1+i/30)
        np.testing.assert_allclose(value,[1.2,-.1])
        output.set_geometry(self.geometry)
        self.assertIsNone(output.t)
        np.testing.assert_allclose(output.update([.1,.2],10.),[.1,.2])
        for dims in ((0,17),(31,0),(31,31)):
            with self.assertRaises(ValueError):measured_geometry(*dims,(1920,1080))
