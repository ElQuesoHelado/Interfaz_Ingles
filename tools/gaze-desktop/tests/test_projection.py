"""Geometry and training-policy checks; these do not measure human accuracy."""
import unittest
import numpy as np
from lingua_gaze.projection import project_ray,fit_candidates,target_centroids,predict
from lingua_gaze.common import TRAIN_POINTS


class ProjectionTests(unittest.TestCase):
    def test_projection_uses_camera_axes_origin_and_distance(self):
        np.testing.assert_allclose(project_ray([.1,.2,.5],[.2,-.1,-1]),[.2,.15])
        np.testing.assert_allclose(project_ray([.1,.2,1],[.2,-.1,-1]),[.3,.1])
        np.testing.assert_allclose(project_ray([0,0,.5],[0,0,-1]),[0,0])
        for origin,direction in (([0,0,0],[0,0,-1]),([0,0,1],[1,0,0]),([0,0,1],[0,0,1]),([0,0,1],[0,float('nan'),-1])):
            with self.assertRaises(ValueError):
                project_ray(origin,direction)

    def test_no_target_gets_extra_weight_for_more_frames(self):
        points=np.array(TRAIN_POINTS)
        groups=np.repeat(np.arange(16),np.arange(16)+2)
        labels=points[groups]
        observations=labels.copy()
        observations[-1]=[100,-100]
        centres,targets=target_centroids(observations,labels,groups)
        np.testing.assert_allclose(centres,points)
        np.testing.assert_allclose(targets,points)

    def test_curvature_is_selected_only_from_training(self):
        p=np.array(TRAIN_POINTS)
        targets=p.copy()
        targets[:,0]=.05+.65*p[:,0]+.25*p[:,1]**2
        model,candidates=fit_candidates(p,targets,np.arange(16))
        self.assertEqual(model['kind'],'quadratic')
        self.assertLess(candidates[1]['cv_score'],.85*candidates[0]['cv_score'])
        np.testing.assert_allclose(predict(model,p),targets,atol=.002)
        # The prediction is allowed beyond the screen; no hidden clamping.
        self.assertGreater(predict(model,[[2,2]])[0,0],1)

    def test_constant_or_degenerate_signal_cannot_be_fitted(self):
        p=np.array(TRAIN_POINTS)
        with self.assertRaises(ValueError):
            fit_candidates(np.zeros_like(p),p,np.arange(16))
