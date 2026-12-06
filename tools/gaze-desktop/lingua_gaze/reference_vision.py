"""Capture adapter; all landmark boxes and 258 model features are upstream."""
import time

import cv2
import numpy as np

from .reference_loader import component, verify_reference, WEIGHTS
from .vision import eye_aspect_ratio
from .posture import extract


class Vision:
    def __init__(self):
        verify_reference()
        # Avoid OpenCV oversubscription; no change to pixels or model arithmetic.
        cv2.setNumThreads(1)
        self.aligner=component("face_alignment.MediaPipeFaceAlignment","MediaPipeFaceAlignment")()
        self.estimator=component("gaze_estimator.MGazeNetGazeEstimator","MGazeNetGazeEstimator")(model_path=str(WEIGHTS))
        self.last_face=None

    def reset(self):
        self.aligner.release()
        self.aligner=component("face_alignment.MediaPipeFaceAlignment","MediaPipeFaceAlignment")()
        self.last_face=None

    def process(self,bgr,timestamp=None,preview=True):
        timestamp=time.monotonic() if timestamp is None else timestamp
        started=time.monotonic()
        # The release's WebCamCamera publishes RGB to BOTH original components.
        rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
        face=self.aligner.detect(timestamp,rgb)
        self.last_face=face
        detected=time.monotonic()
        if not face.status or not face.can_gaze_estimation:
            return dict(valid=False,reason="Rostro u ojos fuera del encuadre")
        points=np.asarray(face.face_landmarks)
        ears=[eye_aspect_ratio(points,ids) for ids in ((33,160,158,133,153,144),(362,385,387,263,373,380))]
        patches=[]
        clip=component("misc","clip_patch")
        for rect in (face.left_rect,face.right_rect):
            patch=clip(bgr,rect)
            if patch is None or not patch.size:
                return dict(valid=False,reason="Ojos fuera del encuadre")
            patches.append(patch)
        gray=[cv2.cvtColor(p,cv2.COLOR_BGR2GRAY) for p in patches]
        widths=[np.linalg.norm(points[b,:2]-points[a,:2]) for a,b in ((33,133),(362,263))]
        quality=dict(eye_width_px=round(float(min(widths)),1),ear=ears,
            brightness=round(float(np.mean([g.mean() for g in gray])),1),
            sharpness=round(float(min(cv2.Laplacian(g,cv2.CV_64F).var() for g in gray)),1),
            reference="GazeFollower v1.0.1 RGB + original crops")
        common=dict(quality=quality,posture_pose=extract(points,bgr.shape[1]))
        if preview:
            h,w=bgr.shape[:2]
            common.update(preview=cv2.resize(rgb,(480,round(h/w*480))),
                eyes=np.concatenate([cv2.cvtColor(cv2.resize(p,(240,150)),cv2.COLOR_BGR2RGB) for p in patches],axis=1))
        if min(ears)<.10:
            return dict(valid=False,reason="Ojos cerrados u ocultos",**common)
        if min(widths)<16 or not 18<=quality["brightness"]<=242:
            return dict(valid=False,reason="Detalle o iluminación insuficiente",**common)
        gaze=self.estimator.detect(rgb,face)
        features=np.asarray(gaze.features,dtype=np.float32)
        if not gaze.status or features.shape!=(258,) or not np.isfinite(features).all():
            return dict(valid=False,reason="GazeFollower no pudo estimar la mirada",**common)
        return dict(valid=True,appearance=features,
            timings=dict(landmarks_ms=(detected-started)*1000,model_ms=(time.monotonic()-detected)*1000),**common)

    def close(self):
        self.aligner.release()
        self.estimator.release()
