#!/usr/bin/env python3
"""Public fixture parity, with camera opening forbidden; no human accuracy test."""
import faulthandler
import json
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from lingua_gaze.reference_loader import WEIGHTS,component,verify_reference


def self_test():
    faulthandler.dump_traceback_later(45,exit=True)
    from lingua_gaze.reference_vision import Vision
    image=cv2.imread(str(Path(__file__).parent/"tests/assets/gazefollower-public.jpg"))
    if image is None:raise ValueError("Falta la imagen pública de referencia.")
    with patch.object(cv2,"VideoCapture",side_effect=AssertionError("No se permite abrir cámara en esta prueba")):
        adapter=Vision()
        aligner=component("face_alignment.MediaPipeFaceAlignment","MediaPipeFaceAlignment")()
        estimator=component("gaze_estimator.MGazeNetGazeEstimator","MGazeNetGazeEstimator")(model_path=str(WEIGHTS))
        try:
            actual=adapter.process(image,timestamp=1.,preview=False)
            if not actual["valid"]:raise ValueError(actual["reason"])
            rgb=cv2.cvtColor(image,cv2.COLOR_BGR2RGB)
            face=aligner.detect(1.,rgb)
            expected=estimator.detect(rgb,face)
            for key in ("face_rect","left_rect","right_rect","face_landmarks"):
                np.testing.assert_array_equal(getattr(adapter.last_face,key),getattr(face,key))
            np.testing.assert_allclose(actual["appearance"],expected.features,rtol=0,atol=1e-6)
            result=dict(reference="GazeFollower v1.0.1",identity=verify_reference(),
                original_crops_identical=True,features=258,
                max_feature_difference=float(np.max(abs(actual["appearance"]-expected.features))),
                camera_opened=False,accuracy_test=False)
        finally:
            adapter.close();aligner.release();estimator.release()
    faulthandler.cancel_dump_traceback_later()
    print(json.dumps(result))
    return result


if __name__=="__main__":self_test()
