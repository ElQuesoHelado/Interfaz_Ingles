"""CPU ETH-XGaze adapter. The vendored ptgaze pipeline owns all ML conventions."""
from __future__ import annotations
import hashlib
import json
import sys
import time
from pathlib import Path
import cv2
import numpy as np

from .projection import project_ray
ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "vendor/ethxgaze"
REFERENCE = ROOT / "vendor/ptgaze"
sys.path.insert(0, str(REFERENCE))


def verify_model():
    manifest = json.loads((ASSETS / "manifest.json").read_text())
    for asset in manifest["assets"]:
        if hashlib.sha256((ASSETS / asset["file"]).read_bytes()).hexdigest() != asset["sha256"]:
            raise RuntimeError("Activos ETH-XGaze inválidos. Ejecuta setup.sh.")
    # Source and weights form one processing identity.
    source = json.loads((REFERENCE / "manifest.json").read_text())
    for filename, digest in source["files"].items():
        if hashlib.sha256((REFERENCE / filename).read_bytes()).hexdigest() != digest:
            raise RuntimeError("La implementación de referencia no coincide con la revisión fijada.")
    return hashlib.sha256(json.dumps([manifest, source], sort_keys=True).encode()).hexdigest()


def reference_config(width=1280, height=720, static=False):
    from omegaconf import OmegaConf
    config = OmegaConf.load(REFERENCE / "ptgaze/data/configs/eth-xgaze.yaml")
    config.PACKAGE_ROOT = str(REFERENCE / "ptgaze")
    config.device = "cpu"
    config.face_detector.mediapipe_model_path = str(ASSETS / "face_landmarker.task")
    config.face_detector.mediapipe_max_num_faces = 1
    config.face_detector.mediapipe_static_image_mode = static
    config.gaze_estimator.checkpoint = str(ASSETS / "model.safetensors")
    config.gaze_estimator.use_dummy_camera_params = True
    config.gaze_estimator.dummy_camera_size = [width, height]
    return config


def eye_aspect_ratio(points, ids):
    a,b,c,d,e,f = points[list(ids), :2]
    return float((np.linalg.norm(b-f)+np.linalg.norm(c-e))/max(1e-6,2*np.linalg.norm(a-d)))


class Vision:
    def __init__(self, static=False):
        verify_model()
        import torch
        from ptgaze.gaze_estimator import GazeEstimator
        torch.set_num_threads(4)
        self.config = reference_config(static=static)
        self.estimator = GazeEstimator(self.config)
        self.last_face = None

    def reset(self):
        from ptgaze.head_pose_estimation import LandmarkEstimator
        self.estimator._landmark_estimator.close()
        self.estimator._landmark_estimator = LandmarkEstimator(self.config)
        self.last_face = None

    def process(self, bgr, timestamp=None, preview=True):
        from ptgaze.common import Camera
        timestamp = time.monotonic() if timestamp is None else timestamp
        started = time.monotonic()
        h,w = bgr.shape[:2]
        if (w,h) != (self.estimator.camera.width,self.estimator.camera.height):
            self.estimator.camera = Camera.create_dummy(w,h)
            self.estimator._head_pose_normalizer.camera = self.estimator.camera
        detector = self.estimator._landmark_estimator
        if not detector._mp_static:
            detector._mp_timestamp_ms = max(detector._mp_timestamp_ms, int(timestamp*1000))
        faces = self.estimator.detect_faces(bgr)
        detected = time.monotonic()
        self.last_face = None
        if not faces:
            return dict(valid=False, reason="Rostro no detectado")
        face = faces[0]
        points = face.landmarks
        ears = [eye_aspect_ratio(points,ids) for ids in
                ((33,160,158,133,153,144),(362,385,387,263,373,380))]
        crops=[]
        widths=[]
        for a,b in ((33,133),(362,263)):
            width = np.linalg.norm(points[b]-points[a])
            widths.append(width)
            center=(points[a]+points[b])/2
            x0,y0=np.maximum([0,0],np.floor(center-[width*.7,width*.45])).astype(int)
            x1,y1=np.minimum([w,h],np.ceil(center+[width*.7,width*.45])).astype(int)
            if x1<=x0 or y1<=y0:
                return dict(valid=False,reason="Ojos fuera del encuadre")
            crops.append(bgr[y0:y1,x0:x1])
        grays=[cv2.cvtColor(c,cv2.COLOR_BGR2GRAY) for c in crops]
        quality=dict(eye_width_px=round(float(min(widths)),1),ear=ears,
            brightness=round(float(np.mean([g.mean() for g in grays])),1),
            sharpness=round(float(min(cv2.Laplacian(g,cv2.CV_64F).var() for g in grays)),1),
            camera_intrinsics="nominal_fx_width_zero_distortion")
        common=dict(quality=quality)
        if preview:
            common.update(preview=cv2.cvtColor(cv2.resize(bgr,(480,round(h/w*480))),cv2.COLOR_BGR2RGB),
                eyes=np.concatenate([cv2.cvtColor(cv2.resize(c,(240,150)),cv2.COLOR_BGR2RGB) for c in crops],axis=1))
        if min(ears)<.10:
            return dict(valid=False,reason="Ojos cerrados u ocultos",**common)
        if min(widths)<16 or quality["brightness"]<18 or quality["brightness"]>242:
            return dict(valid=False,reason="Detalle o iluminación insuficiente en los ojos",**common)
        try:
            self.estimator.estimate_gaze(bgr,face)
            projection=project_ray(face.center,face.gaze_vector)
            reprojection=self.estimator.camera.project_points(face.model3d)
            quality["reprojection_rms_px"]=float(np.sqrt(np.mean(np.sum((reprojection-points)**2,axis=1))))
            self.last_face=face
            return dict(valid=True,projection=projection,gaze_origin=face.center,
                gaze_direction=face.gaze_vector,head_rotation=face.head_pose_rot.as_rotvec(),
                normalized_angles=face.normalized_gaze_angles,
                timings=dict(landmarks_ms=(detected-started)*1000,
                    model_ms=(time.monotonic()-detected)*1000),**common)
        except (ValueError,cv2.error) as exc:
            return dict(valid=False,reason=f"Estimación 3D inválida: {exc}",**common)

    def close(self):
        self.estimator.close()
