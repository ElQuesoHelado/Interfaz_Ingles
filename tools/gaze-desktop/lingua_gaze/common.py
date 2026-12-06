"""Shared lightweight protocol, timing and calibration policy (no native imports)."""
from __future__ import annotations

import math
import time

SCHEMA = 4
PROCESSING = "ethxgaze-resnet18-ray-v1"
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
FIXATION_KIND = "fixation-v1"
FIXATION_KEYS = {"kind", "tau_seconds", "gate_sigma", "noise_x", "noise_y", "stale_seconds"}


def model_filter_configuration(model=None):
    """Old profiles keep the original fixed filter; never silently retune them."""
    config = dict((model or {}).get("filter_configuration", FILTER_CONFIG))
    if config.get("kind") == FIXATION_KIND:
        if set(config) != FIXATION_KEYS or not all(
                isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0
                for k, v in config.items() if k != "kind") or config["stale_seconds"] != STALE_SECONDS:
            raise ValueError("Configuración de fijación inválida.")
        return config
    if set(config) != set(FILTER_CONFIG) or not all(
            isinstance(v, (int, float)) and math.isfinite(v) for v in config.values()):
        raise ValueError("Configuración de filtro inválida.")
    if config["min_cutoff"] <= 0 or config["derivative_cutoff"] <= 0 or config["beta"] < 0 or config["stale_seconds"] != STALE_SECONDS:
        raise ValueError("Parámetros de filtro no compatibles.")
    return config


def now():
    return time.monotonic()


def finite_point(value):
    return isinstance(value, (list, tuple)) and len(value) == 2 and all(
        isinstance(v, (int, float)) and math.isfinite(v) for v in value)


def normalize_error_limits(width, height):
    """Scale pixel error limits by diagonal relative to 1080p, not by visual angle."""
    return math.hypot(width, height) / math.hypot(1920, 1080)


class AdaptiveFilter:
    """Versioned output filter. Old One Euro configurations keep exact behavior.

    Fixation mode accepts only positions/timestamps, never targets or UI geometry.
    A solitary large innovation is held pending; a second nearby innovation in
    the same direction confirms relocation. Ordinary noise follows a time-based
    low-pass. No coordinate clipping or attraction to known screen locations.
    """
    def __init__(self, configuration=None):
        self.configuration = model_filter_configuration({"filter_configuration": configuration}) if configuration is not None else FILTER_CONFIG.copy()
        self.reset()

    def reset(self):
        self.t = None
        self.value = None
        self.derivative = [0.0, 0.0]
        self.pending = None
        self.state = "empty"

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
            self.pending = None
            self.state = "fixation"
        elif self.configuration.get("kind") == FIXATION_KIND:
            self._update_fixation(point, timestamp - self.t)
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

    def _update_fixation(self, point, dt):
        config = self.configuration
        noise = (config["noise_x"], config["noise_y"])
        innovation = [(point[i] - self.value[i]) / noise[i] for i in range(2)]
        distance = math.hypot(*innovation)
        if distance > config["gate_sigma"]:
            if self.pending is not None:
                previous = [(self.pending[i] - self.value[i]) / noise[i] for i in range(2)]
                separation = math.hypot(*[(point[i] - self.pending[i]) / noise[i] for i in range(2)])
                dot = sum(a*b for a, b in zip(previous, innovation))
                if separation <= config["gate_sigma"] and dot > .5 * math.hypot(*previous) * distance:
                    self.value = [(point[i] + self.pending[i]) / 2 for i in range(2)]
                    self.pending = None
                    self.state = "relocated"
                    return
            self.pending = list(point)
            self.state = "pending"
        else:
            self.pending = None
            alpha = 1 - math.exp(-dt / config["tau_seconds"])
            self.value = [self.value[i] + alpha * (point[i] - self.value[i]) for i in range(2)]
            self.state = "fixation"
