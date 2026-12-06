#!/usr/bin/env python3
"""Compare adapter against pinned ptgaze on an explicitly supplied public image.

No camera, network, profiles, image export, fitting or accuracy claims.
"""
import argparse
import json
import cv2
import numpy as np
from lingua_gaze.vision import Vision, reference_config
from ptgaze.gaze_estimator import GazeEstimator


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image',help='Imagen pública de prueba, no una captura de participante')
    args=parser.parse_args()
    image=cv2.imread(args.image)
    if image is None:
        parser.error('No se pudo leer la imagen')
    h,w=image.shape[:2]
    adapter=Vision(static=True)
    reference=GazeEstimator(reference_config(w,h,static=True))
    try:
        result=adapter.process(image,preview=False)
        if not result['valid']:
            raise ValueError(result['reason'])
        face=reference.detect_faces(image)[0]
        reference.estimate_gaze(image,face)
        own=adapter.last_face
        np.testing.assert_array_equal(own.normalized_image,face.normalized_image)
        np.testing.assert_allclose(own.normalized_gaze_angles,face.normalized_gaze_angles,rtol=0,atol=1e-7)
        np.testing.assert_allclose(result['gaze_direction'],face.gaze_vector,rtol=0,atol=1e-7)
        expected=(face.center-face.center[2]/face.gaze_vector[2]*face.gaze_vector)[:2]
        np.testing.assert_allclose(result['projection'],expected,rtol=0,atol=1e-10)
        print(json.dumps(dict(reference_patch_identical=True,max_angle_difference_rad=float(np.max(abs(own.normalized_gaze_angles-face.normalized_gaze_angles))),
            max_ray_difference=float(np.max(abs(result['gaze_direction']-face.gaze_vector))),
            actual_image_size=[w,h],accuracy_test=False)))
    finally:
        adapter.close()
        reference.close()


if __name__=='__main__':
    main()
