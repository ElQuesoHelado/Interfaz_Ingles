#!/usr/bin/env python3
"""CPU worker. Commands on stdin; events on a separate inherited FD, not stdout.

The separate event pipe prevents native PyTorch/MediaPipe logs corrupting JSON.
No webcam is opened until an explicit start command.
"""
from __future__ import annotations

import argparse
import base64
import glob
import fcntl
import json
import os
import queue
import sys
import struct
import threading
import time
from pathlib import Path
from collections import deque

# Set before importing NumPy/sklearn: don't monopolize the Intel laptop with BLAS.
for variable in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[variable] = "1"
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("GLOG_minloglevel", "2")
os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).parent / ".runtime/matplotlib"))

import cv2
import numpy as np

from lingua_gaze.calibration import (ProfileStore, compatible, evaluate_dual,
                                     predict)
from lingua_gaze.common import (AdaptiveFilter, PROCESSING, STALE_SECONDS, TRAIN_POINTS,
                               VALIDATION_POINTS, now, model_filter_configuration)
from lingua_gaze.tuning import FIT_STEPS, fit_pipeline
from lingua_gaze.diagnostics import make_diagnostic, model_summary
from lingua_gaze.session import Routine
from lingua_gaze.vision import Vision, verify_model
from lingua_gaze.replay import compare_diagnostic
from lingua_gaze.calibration import DEMO_POLICY
from lingua_gaze.interview import Interview
from lingua_gaze.posture import Posture


def camera_devices():
    result, seen = [], set()
    # Stable identifiers first; by-path also supports built-in cameras without serial.
    for pattern in ("/dev/v4l/by-id/*", "/dev/v4l/by-path/*", "/dev/video*"):
        for name in sorted(glob.glob(pattern)):
            path = Path(name)
            resolved = str(path.resolve())
            if resolved in seen:
                continue
            seen.add(resolved)
            node = Path(resolved).name
            # Some webcams expose a second metadata-only node: it cannot capture video.
            try:
                descriptor = os.open(resolved, os.O_RDONLY | os.O_NONBLOCK)
                try:
                    capabilities = bytearray(104)
                    fcntl.ioctl(descriptor, 0x80685600, capabilities, True)  # VIDIOC_QUERYCAP
                    caps, device_caps = struct.unpack_from("II", capabilities, 84)
                    caps = device_caps if caps & 0x80000000 else caps
                    if not caps & (0x00000001 | 0x00001000):
                        continue
                finally:
                    os.close(descriptor)
            except OSError:
                pass  # Report permission/open errors when explicitly activated.
            label_file = Path("/sys/class/video4linux") / node / "name"
            label = label_file.read_text().strip() if label_file.exists() else node
            result.append(dict(id=str(path), label=f"{label} · {node}"))
    return result


class Capture:
    """Drain the camera continuously; inference consumes at most the latest frame."""
    def __init__(self, device, width, height):
        self.cap = cv2.VideoCapture(device, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            self.cap.release()
            raise RuntimeError("No se pudo abrir la cámara. Cierra el seguimiento del navegador u otra aplicación que la use.")
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.lock, self.stop_event = threading.Lock(), threading.Event()
        self.latest, self.sequence, self.failures = None, 0, 0
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        try:
            while not self.stop_event.is_set():
                ok, frame = self.cap.read()
                timestamp = now()
                with self.lock:
                    if ok and frame is not None:
                        self.sequence += 1
                        self.latest = (self.sequence, timestamp, frame)
                        self.failures = 0
                    else:
                        self.failures += 1
                if not ok:
                    time.sleep(0.02)
        finally:
            self.cap.release()

    def get(self, previous):
        with self.lock:
            if self.latest is None or self.latest[0] == previous:
                return None
            return self.latest

    def close(self):
        self.stop_event.set()
        self.thread.join(timeout=1.5)


class Engine:
    def __init__(self, emit, backend=None):
        self.emit, self.commands = emit, queue.Queue()
        self.backend=backend
        self.store, self.capture, self.vision = backend.store() if backend else ProfileStore(), None, None
        self.context, self.model, self.profile = {}, None, None
        self.verified, self.paused = False, False
        self.routine, self.previous = None, None
        self.reset_filter()
        self.sequence, self.last_frame, self.preview_time = 0, now(), 0.0
        self.fit_cancel = threading.Event()
        self.fit_thread = None
        self.alias = "Participante"
        self.candidates = []
        self.diagnostic = None
        self.preview_model, self.diagnostic_preview = None, False
        self.frame_times = deque(maxlen=60)
        self.running = True
        self.interview=Interview()
        self.posture=Posture()
        self.interview_time=0.
        self.heat_scene=None

    def interview_event(self,heat=False):
        event=dict(type="interview",**self.interview.snapshot(),verified=self.verified)
        if heat:
            scene_id=self.heat_scene or self.interview.scene["id"]
            try:
                event.update(heat_scene=scene_id,heat=base64.b64encode(self.interview.heat_png(scene_id)).decode("ascii"))
            except ValueError:pass
        self.emit(event)

    def reset_filter(self,model=None):
        if self.backend:
            self.filter=self.backend.filter_factory(self.backend.filter_configuration(model))
        else:
            self.filter=AdaptiveFilter(model_filter_configuration(model))

    def diagnostic_for(self,routine,report,model,partial=False):
        return make_diagnostic(routine,self.context,report,model,self.candidates,partial=partial,backend=self.backend)

    def profiles(self):
        self.emit(dict(type="profiles", items=[dict(id=p["id"], alias=p["alias"], created=p["created"],
            context=p["context"], report=p["report"]) for p in self.store.all()]))

    def stop(self, notify=True):
        self.interview.pause()
        self.posture=Posture()
        self.fit_cancel.set()
        self.routine = None
        self.previous = None
        self.preview_model, self.diagnostic_preview = None, False
        if self.capture:
            self.capture.close()
            self.capture = None
        self.reset_filter()
        self.verified, self.model, self.profile = False, None, None
        if notify:
            self.emit(dict(type="stopped",interview=self.interview.snapshot()))

    def cancel_routine(self, reason=None):
        self.fit_cancel.set()
        if self.routine:
            routine = self.routine
            report = evaluate_dual(routine.validation, self.context.get("monitor_width", 1920),
                                  self.context.get("monitor_height", 1080), expected_points=len(routine.points))
            report.update(passed=False, complete=False, reason=reason or "Rutina cancelada.")
            self.diagnostic = self.diagnostic_for(routine,report,routine.fit or self.model,partial=True)
            self.emit(dict(type="diagnostic_ready"))
        self.routine = None
        if self.previous:
            self.model, self.profile, self.verified = self.previous
        self.previous = None
        self.reset_filter(self.model)
        self.posture.reference=(self.model or {}).get("posture_reference")
        self.posture.begin()
        self.emit(dict(type="routine_end", cancelled=True, message=reason or "Rutina cancelada. Se conserva el perfil anterior."))

    def command(self, cmd):
        action = cmd.get("command")
        if action == "list":
            self.emit(dict(type="devices", items=camera_devices()))
            self.profiles()
        elif action in ("record_start","record_pause","record_end","interview_scene","interview_participant",
                        "interview_clear","interview_csv","interview_heat","interview_view"):
            if action=="record_start":
                if not self.capture or not self.verified or self.routine or self.paused:
                    raise ValueError("El registro requiere cámara, validación aprobada y seguimiento sin pausa.")
                if self.interview.scene["context"]!=self.context:
                    self.interview.new_scene(self.interview.scene["name"],self.context)
                self.interview.start()
            elif action in ("record_pause","record_end"):self.interview.pause()
            elif action=="interview_scene":
                self.interview.new_scene(cmd.get("name","Escena"),self.context);self.heat_scene=None
            elif action=="interview_participant":
                if self.routine:raise ValueError("Cancela la calibración antes de cambiar de participante.")
                self.interview.new_participant(self.context)
                self.verified=False;self.model=self.profile=self.preview_model=None
                self.diagnostic_preview=False;self.previous=None;self.reset_filter()
                self.posture=Posture();self.heat_scene=None
                self.emit(dict(type="diagnostic_preview",enabled=False))
            elif action=="interview_clear":self.interview.clear();self.heat_scene=None
            elif action=="interview_csv":
                self.emit(dict(type="interview_export",format="csv",data=self.interview.csv()))
            elif action=="interview_heat":
                scene=self.interview.scene_for(cmd["scene_id"])
                self.emit(dict(type="interview_export",format="png",scene_id=scene["id"],
                    data=base64.b64encode(self.interview.heat_png(scene["id"],full=True)).decode("ascii")))
            elif action=="interview_view":
                self.interview.scene_for(cmd["scene_id"]);self.heat_scene=cmd["scene_id"]
            self.interview_event(heat=True)
        elif action == "start":
            self.stop(notify=False)
            device = cmd["camera_id"]
            if device not in [d["id"] for d in camera_devices()]:
                raise ValueError("Selecciona una cámara disponible.")
            self.context = dict(cmd["context"], camera_id=device, model_sha256=self.backend.verify_model() if self.backend else verify_model())
            self.capture = Capture(device, int(cmd["width"]), int(cmd["height"]))
            self.sequence, self.last_frame, self.preview_time = 0, now(), 0.0
            self.frame_times.clear()
            self.paused = False
            self.emit(dict(type="status", message="Cámara activa · preparando modelo CPU…"))
            if self.vision is None:
                self.vision = self.backend.vision_factory() if self.backend else Vision()
            else:
                self.vision.reset()
        elif action == "stop":
            self.stop()
        elif action == "pause":
            self.paused = bool(cmd["value"])
            self.filter.reset()
            self.interview.pause()
            self.interview_event()
            self.emit(dict(type="status", message="En pausa · cámara activa" if self.paused else "Cámara activa"))
        elif action in ("calibrate", "verify"):
            if not self.capture or not self.context.get("width"):
                raise ValueError("Activa la cámara y espera su primera imagen.")
            if self.routine:
                raise ValueError("Ya hay una rutina en curso.")
            if action == "verify":
                candidates = [p for p in self.store.all() if p["id"] == cmd.get("profile_id")]
                if not candidates or not compatible(candidates[0]["context"], self.context):
                    raise ValueError("El perfil no corresponde a esta cámara, resolución y monitor. Crea uno nuevo.")
                chosen = candidates[0]
            self.previous = (self.model, self.profile, self.verified)
            self.interview.pause()
            self.posture.begin()
            if action == "verify":
                self.profile, self.model = chosen, chosen["model"]
                self.posture.reference=self.model.get("posture_reference")
            self.alias = str(cmd.get("alias", "Participante"))[:80]
            self.candidates = [] if action == "calibrate" else chosen.get("candidates", [])
            self.preview_model, self.diagnostic_preview = None, False
            self.paused, self.verified = False, False
            self.reset_filter(self.model)
            self.routine = Routine(action, now())
            self.emit(self.routine.target_event())
        elif action == "target_presented" and self.routine:
            self.routine.acknowledge(cmd["token"], now())
        elif action == "cancel":
            self.cancel_routine()
        elif action == "fit_progress":
            if self.routine is cmd.get("routine") and self.routine and self.routine.phase == "fitting":
                self.emit(dict(type="fitting", current=cmd["current"], total=cmd["total"]))
        elif action == "fit_ready":
            if self.routine is cmd["routine"]:
                if cmd.get("error"):
                    self.cancel_routine(cmd["error"])
                else:
                    self.candidates = cmd["candidates"]
                    self.reset_filter(cmd["model"])
                    self.routine.begin_validation(cmd["model"], now())
                    self.emit(self.routine.target_event())
        elif action == "get_diagnostic":
            if self.diagnostic is None:
                raise ValueError("Completa o cancela una rutina antes de exportar su diagnóstico.")
            self.emit(dict(type="diagnostic", data=self.diagnostic))
        elif action == "load_diagnostic":
            self.load_diagnostic(cmd["path"])
        elif action == "diagnostic_preview":
            enabled = bool(cmd["value"])
            if enabled and (not self.capture or self.routine or self.verified or self.preview_model is None):
                raise ValueError("La vista previa requiere una comprobación terminada, cámara activa y un ajuste sin verificar.")
            self.diagnostic_preview = enabled
            self.reset_filter(self.preview_model if enabled else self.model)
            self.emit(dict(type="diagnostic_preview", enabled=enabled))
        elif action == "quit":
            self.running = False

    def load_diagnostic(self, path):
        """Explicit numerical recovery, never a new live validation or saved profile."""
        if not self.capture or not self.context.get("width") or self.routine:
            raise ValueError("Activa la cámara y espera su primera imagen antes de recuperar un diagnóstico.")
        if self.verified:
            raise ValueError("Detén y reactiva la cámara para recuperar un diagnóstico sin sustituir el seguimiento verificado.")
        path = Path(path)
        if path.stat().st_size > 64_000_000:
            raise ValueError("El diagnóstico supera el tamaño admitido.")
        data = json.loads(path.read_text())
        if data.get("schema") not in ((6,) if self.backend else (4,5)) or data.get("partial") or data.get("kind") != "calibrate":
            raise ValueError("Se necesita un diagnóstico completo del mismo motor. Las características de ETH-XGaze y GazeFollower no son intercambiables.")
        if len(data.get("training", [])) != len(TRAIN_POINTS) or len(data.get("validation", [])) != len(VALIDATION_POINTS):
            raise ValueError("El diagnóstico no contiene los 16 objetivos de entrenamiento y los nueve de comprobación.")
        if not compatible(data.get("context", {}), self.context):
            raise ValueError("El diagnóstico no corresponde a esta cámara, resolución, pantalla, escala o motor.")
        result = compare_diagnostic(data, current_filter=True)
        model = result["preview_model"]
        report = dict(next(c["report"] for c in result["comparisons"] if c["selected"]))
        # Even an offline numerical pass is never promoted to live approval.
        report.update(passed=False, replayed=True)
        self.preview_model, self.diagnostic_preview = model, False
        self.reset_filter(self.model)
        self.diagnostic = data  # Export retains the original evidence unchanged.
        self.emit(dict(type="diagnostic_ready"))
        self.emit(dict(type="routine_end", report=report, selected=model_summary(model),
            quality=data.get("quality", {}), context=self.context.copy(), preview_available=True))

    def begin_fit(self):
        routine = self.routine
        self.fit_cancel = threading.Event()
        cancelled = self.fit_cancel
        def run():
            def progress(current, total):
                if cancelled.is_set():
                    raise InterruptedError("Ajuste cancelado.")
                self.commands.put(dict(command="fit_progress", current=current, total=total, routine=routine))
            try:
                fitter=self.backend.fit_pipeline if self.backend else fit_pipeline
                model, candidates = fitter(routine.training, routine.training_stream, progress,
                    pixel_scale=(self.context["monitor_width"], self.context["monitor_height"]))
                self.commands.put(dict(command="fit_ready", routine=routine, model=model, candidates=candidates))
            except Exception as exc:
                self.commands.put(dict(command="fit_ready", routine=routine, error=f"No se pudo ajustar: {exc}"))
        self.emit(dict(type="fitting", current=0, total=self.backend.fit_steps if self.backend else FIT_STEPS))
        self.fit_thread = threading.Thread(target=run, daemon=True)
        self.fit_thread.start()

    def finish_routine(self):
        routine = self.routine
        chosen = routine.fit if routine.kind == "calibrate" else self.model
        evaluator=self.backend.evaluate if self.backend else evaluate_dual
        report = evaluator(routine.validation, self.context["monitor_width"], self.context["monitor_height"],
                               expected_points=len(routine.points),policy=DEMO_POLICY)
        self.diagnostic = self.diagnostic_for(routine,report,chosen)
        self.emit(dict(type="diagnostic_ready"))
        self.verified = bool(report["passed"])
        self.diagnostic_preview = False
        if self.verified:
            self.posture.commit()
            self.preview_model = None
            if routine.kind == "calibrate":
                self.model = routine.fit
                if self.posture.reference:self.model["posture_reference"]=self.posture.reference.copy()
                self.profile = self.store.save(self.alias, self.context.copy(), self.model, report, self.candidates)
                self.profiles()
            self.previous = None
        else:
            self.preview_model = chosen
            # Preserve previous on-disk profile; do not enable an unverified mapping.
            if self.previous:
                self.model, self.profile, _ = self.previous
            self.previous = None
            self.reset_filter(self.model)
            self.posture.reference=(self.model or {}).get("posture_reference")
            self.posture.begin()
        self.routine = None
        self.interview_event()
        self.emit(dict(type="routine_end", cancelled=False, report=report,
                       profile=self.profile["alias"] if self.profile else None,
                       selected=model_summary(chosen), quality=self.diagnostic["quality"],
                       context=self.context.copy(), preview_available=bool(self.preview_model and self.capture)))

    @staticmethod
    def picture(rgb):
        ok, jpg = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 78])
        return base64.b64encode(jpg).decode("ascii") if ok else None

    def process_frame(self, capture):
        seq, timestamp, bgr = capture
        self.sequence, self.last_frame = seq, timestamp
        if "width" not in self.context:
            h, w = bgr.shape[:2]
            self.context.update(width=w, height=h, camera_intrinsics="not_used" if self.backend else "nominal_fx_width_zero_distortion",
                projection_plane="camera_z_0" if not self.backend else "learned_screen_coordinates",
                processing=self.backend.processing if self.backend else PROCESSING)
            self.emit(dict(type="camera", context=self.context))
        if (bgr.shape[1], bgr.shape[0]) != (self.context["width"], self.context["height"]):
            raise ValueError("La resolución de cámara cambió. Reactiva la cámara antes de calibrar.")
        need_preview = now() - self.preview_time >= 0.25 and not self.routine
        result = self.vision.process(bgr, timestamp=timestamp, preview=need_preview)
        pose=result.get("posture_pose")
        if self.routine and self.routine.phase in ("train","validate") and self.routine.index==0 and result["valid"]:
            self.posture.learn(pose)
        posture=self.posture.status(pose)
        usable = result["valid"] and now() - timestamp <= STALE_SECONDS
        sample = None
        raw = None
        filtered = None
        active_model = self.routine.fit if self.routine and self.routine.fit else (
            self.preview_model if self.diagnostic_preview else self.model)
        if usable:
            sample = {key: result[key] for key in ("appearance", "projection", "gaze_origin", "gaze_direction", "head_rotation", "normalized_angles") if key in result}
            sample["timestamp"] = timestamp
            if active_model:
                predictor=self.backend.predict if self.backend else predict
                raw = predictor(active_model,np.asarray(result[self.backend.feature if self.backend else "projection"])[None])[0].tolist()
                sample["raw"] = raw
                # Runs during settling/transitions as well, with no access to target locations.
                filtered = self.filter.update(raw, timestamp) if not self.paused else None
                sample["filtered"] = filtered
                if self.backend:
                    sample["filter_delay_ms"]=self.filter.delay_ms
                    sample["filter_window"]=self.filter.active_look_ahead
        finished = now()
        latency = (finished - timestamp) * 1000
        output_timestamp=self.filter.output_timestamp if self.backend and filtered is not None else timestamp
        usable = usable and finished-output_timestamp <= STALE_SECONDS
        self.frame_times.append(timestamp)
        deltas = np.diff(self.frame_times)
        fps = float(1 / np.median(deltas)) if len(deltas) and np.median(deltas) > 0 else 0.0
        observation = dict(quality=result.get("quality",{}),posture=posture,filter_applied=False)
        if sample is not None:
            sample.update(latency_ms=latency, quality=result.get("quality", {}), timings=result.get("timings", {}), fps=fps,posture=posture)
            observation = dict(sample, filter_applied=raw is not None and not self.paused)
            if not usable:
                sample = None
        if self.routine and self.routine.phase != "fitting":
            outcome = self.routine.consume(sample, timestamp, observation=observation)
            if outcome == "timeout":
                self.cancel_routine("No hubo suficientes muestras del punto. Revisa el encuadre y vuelve a intentarlo; se conserva el perfil anterior.")
            elif outcome == "next":
                self.emit(self.routine.target_event())
            elif outcome == "fit":
                self.begin_fit()
            elif outcome == "complete":
                self.finish_routine()
        visible = usable and (self.verified or self.diagnostic_preview) and not self.paused and not self.routine and raw is not None
        point = filtered if visible and filtered and all(0 <= v <= 1 for v in filtered) else None
        if self.filter.t is not None and timestamp - self.filter.t > STALE_SECONDS:
            self.filter.reset()
        message = result.get("reason", "Cámara activa · pendiente de calibrar o verificar")
        if result["valid"] and self.preview_model is not None and not self.diagnostic_preview:
            message = "Comprobación no superada · diagnóstico disponible"
        if latency > STALE_SECONDS * 1000:
            message = "Procesamiento lento · prueba la cámara a 720p"
        elif self.paused:
            message = "En pausa · cámara activa"
        elif visible:
            message = ("Sin verificar · vista previa diagnóstica" if self.diagnostic_preview else "Seguimiento activo") if point else "Mirada estimada fuera de pantalla"
        delay=self.filter.delay_ms if self.backend else 0.
        window=self.filter.active_look_ahead if self.backend else 0
        self.interview.observe(dict(valid=usable and self.verified and not self.routine and not self.paused,
            raw=raw,filtered=filtered,capture_timestamp=timestamp,timestamp=output_timestamp,
            quality=result.get("quality",{}),posture=posture,latency_ms=latency,filter_delay_ms=delay,filter_window=window),self.context,finished)
        if finished-self.interview_time>=.25:
            self.interview_time=finished
            self.interview_event(heat=self.interview.recording)
        self.emit(dict(type="sample", timestamp=output_timestamp, raw=raw, point=point,
            valid=usable, verified=self.verified, quality=result.get("quality"), latency_ms=round(latency, 1),
            reason=message, routine=bool(self.routine), diagnostic_preview=self.diagnostic_preview,
            fps=round(fps, 1), timings=result.get("timings"),posture=posture,filter_delay_ms=delay,filter_window=window))
        if need_preview:
            self.preview_time = finished
            self.emit(dict(type="preview", face=self.picture(result.get("preview", cv2.resize(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), (480, 270)))),
                eyes=self.picture(result["eyes"]) if result.get("eyes") is not None else None))

    def run(self):
        self.emit(dict(type="ready", engine=self.backend.name if self.backend else "ETH-XGaze ResNet18 CPU",
            model_sha256=self.backend.verify_model() if self.backend else verify_model(),
            processing=self.backend.processing if self.backend else PROCESSING))
        self.command(dict(command="list"))
        try:
            while self.running:
                for _ in range(30):
                    try:
                        command = self.commands.get_nowait()
                    except queue.Empty:
                        break
                    try:
                        self.command(command)
                    except Exception as exc:
                        if command.get("command") == "start":
                            self.stop()
                        self.emit(dict(type="error", message=str(exc)))
                if self.capture:
                    frame = self.capture.get(self.sequence)
                    if frame:
                        try:
                            if self.routine and self.routine.phase == "fitting":
                                self.sequence, self.last_frame = frame[0], frame[1]
                                time.sleep(0.02)
                            else:
                                self.process_frame(frame)
                        except Exception as exc:
                            self.cancel_routine(f"Rutina interrumpida: {exc}") if self.routine else None
                            self.stop()
                            self.emit(dict(type="error", message=f"Se detuvo la captura: {exc}"))
                    elif now() - self.last_frame > 3:
                        if self.routine:
                            self.cancel_routine("La cámara dejó de entregar imágenes durante la rutina.")
                        self.stop()
                        self.emit(dict(type="error", message="La cámara dejó de entregar imágenes. Comprueba la conexión y vuelve a activar."))
                    else:
                        time.sleep(0.005)
                else:
                    time.sleep(0.02)
        finally:
            self.stop()
            if self.vision:
                self.vision.close()


def self_test():
    vision = Vision(static=True)
    try:
        angles = vision.estimator._run_face_model(np.zeros((224,224,3), dtype=np.uint8))
        assert angles.shape == (2,) and np.isfinite(angles).all()
        print(json.dumps(dict(model="ETH-XGaze ResNet18 CPU", sha256=verify_model(),
                              finite=True, accuracy_test=False)))
    finally:
        vision.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--events-fd", type=int)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--list-cameras", action="store_true")
    parser.add_argument("--backend",choices=("ethxgaze","gazefollower"),default="ethxgaze")
    args = parser.parse_args()
    if args.self_test:
        if args.backend=="gazefollower":
            from reference_check import self_test as reference_self_test
            reference_self_test()
        else:
            self_test()
        return
    if args.list_cameras:
        print(json.dumps(camera_devices()))
        return
    if args.events_fd is None:
        parser.error("Iniciar mediante run.sh; se necesita un canal local de eventos.")
    with os.fdopen(args.events_fd, "w", buffering=1) as events:
        def emit(event):
            events.write(json.dumps(event, allow_nan=False, separators=(",", ":")) + "\n")
        if args.backend=="gazefollower":
            from lingua_gaze.reference_backend import Backend
            engine=Engine(emit,Backend())
        else:
            engine = Engine(emit)
        def read_commands():
            try:
                for line in sys.stdin:
                    if len(line) > 65536:
                        continue
                    try:
                        command = json.loads(line)
                        if isinstance(command, dict):
                            engine.commands.put(command)
                    except ValueError:
                        pass
            finally:
                engine.commands.put(dict(command="quit"))
        threading.Thread(target=read_commands, daemon=True).start()
        engine.run()


if __name__ == "__main__":
    main()
