"""Calibration state machine. Only post-paint, settled samples enter a target."""
from __future__ import annotations

from .common import (COLLECT_SECONDS, MAX_POINT_SECONDS, MIN_SAMPLES,
                     QUICK_POINTS, SETTLE_SECONDS, TRAIN_POINTS, VALIDATION_POINTS)


class Routine:
    def __init__(self, kind, started):
        self.kind = kind
        self.phase = "train" if kind == "calibrate" else "validate"
        self.points = list(TRAIN_POINTS if self.phase == "train" else QUICK_POINTS)
        if kind=="check_generic":self.points=list(VALIDATION_POINTS)
        # Avoid a predictable horizontal sweep during fitting.
        if self.phase == "train":
            self.points = [self.points[i] for i in (5, 15, 0, 10, 3, 12, 6, 9, 1, 14, 7, 8, 2, 13, 4, 11)]
        self.index = 0
        self.started = started
        self.painted = None
        self.samples = []
        self.attempts = 0
        self.training = []
        self.validation = []
        self.validation_stream = []
        self.training_stream = []
        self.fit = None

    @property
    def token(self):
        return f"{self.phase}:{self.index}:{self.started}"

    def target_event(self):
        return dict(type="target", token=self.token, point=self.points[self.index],
                    phase=self.phase, index=self.index + 1, total=len(self.points))

    def acknowledge(self, token, timestamp):
        if token == self.token and self.painted is None:
            self.painted = timestamp

    def consume(self, sample, timestamp, *, observation=None):
        if self.phase == "fitting":
            return None
        observed = None
        if self.phase in ("train", "validate"):
            # Include settling, transitions and rejected frames: the output filter
            # is continuous. Only whitelisted numeric fields may reach the export.
            data = observation if observation is not None else sample or {}
            observed = {key: data[key] for key in ("appearance", "filter_delay_ms", "filter_window", "filter_kind", "posture", "projection", "gaze_origin", "gaze_direction", "head_rotation", "normalized_angles", "raw", "filtered",
                        "latency_ms", "quality", "timings", "fps") if key in data}
            observed.update(timestamp=timestamp, point_index=self.index, collected=False,
                            filter_applied=data.get("filter_applied", data.get("raw") is not None))
            (self.training_stream if self.phase == "train" else self.validation_stream).append(observed)
        if timestamp - self.started > MAX_POINT_SECONDS:
            return "timeout"
        if self.painted is None or timestamp < self.painted + SETTLE_SECONDS:
            return None
        self.attempts += 1
        if sample is not None and (self.phase == "train" or sample.get("filtered") is not None):
            self.samples.append(sample)
            if observed is not None:
                observed["collected"] = True
        elapsed = timestamp - self.painted - SETTLE_SECONDS
        if elapsed < COLLECT_SECONDS or len(self.samples) < MIN_SAMPLES:
            return None
        # Both count and duration are required; a burst of cached frames is insufficient.
        if self.samples[-1]["timestamp"] - self.samples[0]["timestamp"] < 1.2:
            return None
        target = self.points[self.index]
        if self.phase == "train":
            self.training.append(dict(target=target, samples=self.samples, group=self.index, attempts=self.attempts))
        else:
            self.validation.append(self.validation_entry(target, self.samples, self.attempts))
        self.index += 1
        self.samples, self.attempts, self.painted = [], 0, None
        self.started = timestamp
        if self.index == len(self.points):
            if self.phase == "train":
                self.phase = "fitting"
                return "fit"
            return "complete"
        return "next"

    def begin_validation(self, fit, timestamp):
        self.fit = fit
        self.phase, self.index = "validate", 0
        self.points = list(VALIDATION_POINTS)
        self.started, self.painted = timestamp, None

    @staticmethod
    def validation_entry(target, samples, attempts):
        return dict(target=target, attempts=attempts,
            predictions=[s["raw"] for s in samples], filtered=[s["filtered"] for s in samples],
            timestamps=[s["timestamp"] for s in samples],
            latencies=[s["latency_ms"] for s in samples],
            filter_delays=[s["filter_delay_ms"] for s in samples if "filter_delay_ms" in s],
            quality=[s.get("quality", {}) for s in samples], timings=[s.get("timings", {}) for s in samples],
            fps=[s.get("fps", 0) for s in samples],
            projection=[s.get("projection", []) for s in samples])
