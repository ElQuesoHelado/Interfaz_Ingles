"""Shared lightweight protocol, timing and calibration policy (no native imports)."""
from __future__ import annotations

import math
import time

SCHEMA = 1
PROCESSING = "mgazenet-rgb-subpixel-roi-v2"
STALE_SECONDS = 0.35
SETTLE_SECONDS = 0.65
COLLECT_SECONDS = 1.8
MIN_SAMPLES = 12
MAX_POINT_SECONDS = 12.0
TRAIN_POINTS = [(x, y) for y in (0.06, 0.35, 0.65, 0.94) for x in (0.06, 0.35, 0.65, 0.94)]
VALIDATION_POINTS = [(x, y) for y in (0.10, 0.50, 0.90) for x in (0.10, 0.50, 0.90)]
QUICK_POINTS = [(0.5, 0.5), (0.1, 0.1), (0.9, 0.9), (0.9, 0.1), (0.1, 0.9)]
THRESHOLDS = dict(median_px=90.0, p90_px=180.0, max_px=270.0, jitter_px=50.0,
                  coverage=0.85, latency_ms=200.0)
FILTER_CONFIG = dict(min_cutoff=1.5, beta=4.0, derivative_cutoff=1.0, stale_seconds=STALE_SECONDS)


def now():
    return time.monotonic()


def finite_point(value):
    return isinstance(value, (list, tuple)) and len(value) == 2 and all(
        isinstance(v, (int, float)) and math.isfinite(v) for v in value)


def normalize_error_limits(width, height):
    """Scale pixel error limits by diagonal relative to 1080p, not by visual angle."""
    return math.hypot(width, height) / math.hypot(1920, 1080)


class AdaptiveFilter:
    """One Euro filter on normalized output; no clamping or target snapping."""
    def __init__(self, configuration=None):
        self.configuration = dict(FILTER_CONFIG if configuration is None else configuration)
        self.reset()

    def reset(self):
        self.t = None
        self.value = None
        self.derivative = [0.0, 0.0]

    @staticmethod
    def alpha(cutoff, dt):
        return 1.0 / (1.0 + 1.0 / (2 * math.pi * cutoff * dt))

    def update(self, point, timestamp):
        if not finite_point(point) or not math.isfinite(timestamp):
            return None
        if self.t is not None and timestamp <= self.t:
            return None
        if self.t is None or timestamp - self.t > self.configuration["stale_seconds"]:
            self.value = list(point)
            self.derivative = [0.0, 0.0]
        else:
            dt = timestamp - self.t
            da = self.alpha(self.configuration["derivative_cutoff"], dt)
            for i in range(2):
                velocity = (point[i] - self.value[i]) / dt
                self.derivative[i] += da * (velocity - self.derivative[i])
                alpha = self.alpha(self.configuration["min_cutoff"] +
                                   self.configuration["beta"] * abs(self.derivative[i]), dt)
                self.value[i] += alpha * (point[i] - self.value[i])
        self.t = timestamp
        return self.value.copy()
