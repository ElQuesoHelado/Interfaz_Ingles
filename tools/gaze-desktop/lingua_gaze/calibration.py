"""Quality gate and versioned profiles for ETH-XGaze screen projection."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .common import PROCESSING, SCHEMA, THRESHOLDS, normalize_error_limits, model_filter_configuration
from .projection import FIT_POLICY, candidate_specs, fit_candidates, predict, train_model

DEMO_POLICY = dict(id="demo-median-150-v1", median_px=150., units="physical_screen_pixels",
                   coverage=.85, latency_ms=200., warning_p90_px=180., warning_max_px=270., warning_jitter_px=50.)


def apply_validation_policy(result,policy=None):
    """Historical reports stay strict unless an explicit policy is supplied."""
    if policy is None:
        return result
    if policy!=DEMO_POLICY:
        raise ValueError("Política de validación desconocida.")
    result["validation_policy"]=policy.copy()
    result["warnings"]=[]
    if "median_px" not in result:
        return result
    failed=[key for key in ("median_px","coverage","latency_ms")
            if not np.isfinite(result[key]) or
            (result[key]>policy[key] if key!="coverage" else result[key]<policy[key])]
    failed.extend(key for key in result.get("failed",[]) if key in ("incomplete","filter_delay_ms"))
    result["warnings"]=[key for key in ("p90_px","max_px","jitter_px") if result[key]>policy["warning_"+key]]
    result.update(passed=not failed,failed=list(dict.fromkeys(failed)))
    return result


def evaluate(points, width, height, *, policy=None):
    """Each point contributes equally; missing targets can never pass validation."""
    scale = np.array([width, height], dtype=float)
    rows, errors, jitters, latencies = [], [], [], []
    attempts, valid = 0, 0
    for entry in points:
        predictions = np.asarray(entry["predictions"], dtype=float).reshape(-1, 2)
        attempts += int(entry["attempts"])
        valid += len(predictions)
        if not len(predictions) or not np.isfinite(predictions).all():
            return dict(passed=False, reason="Faltan muestras de un punto de comprobación.", points=rows)
        pixel = predictions * scale
        target = np.asarray(entry["target"]) * scale
        error = float(np.median(np.linalg.norm(pixel - target, axis=1)))
        jitter = float(np.percentile(np.linalg.norm(pixel - np.median(pixel, axis=0), axis=1), 90))
        offset = np.median(pixel, axis=0) - target
        rows.append(dict(target=entry["target"], error_px=round(error, 1), jitter_px=round(jitter, 1), count=len(pixel),
                         center_error_px=round(float(np.linalg.norm(offset)), 1), offset_px=offset.round(1).tolist()))
        errors.append(error)
        jitters.append(jitter)
        latencies.extend(entry["latencies"])
    if not rows or not latencies:
        return dict(passed=False, reason="No hay datos de comprobación suficientes.", points=rows)
    result = dict(median_px=float(np.median(errors)), p90_px=float(np.percentile(errors, 90)), max_px=float(max(errors)),
                  jitter_px=float(np.percentile(jitters, 90)), coverage=valid / max(1, attempts),
                  latency_ms=float(np.median(latencies)), points=rows)
    factor = normalize_error_limits(width, height)
    failed = [key for key in ("median_px", "p90_px", "max_px", "jitter_px") if result[key] > THRESHOLDS[key] * factor]
    if result["coverage"] < THRESHOLDS["coverage"]:
        failed.append("coverage")
    if result["latency_ms"] > THRESHOLDS["latency_ms"]:
        failed.append("latency_ms")
    result.update(passed=not failed, failed=failed)
    return apply_validation_policy(result,policy)


def evaluate_dual(points, width, height, expected_points=None, *, policy=None):
    """The gate measures the real continuous output filter, with raw data beside it."""
    raw = evaluate(points, width, height,policy=policy)
    output_points = [dict(entry, predictions=entry.get("filtered", [])) for entry in points]
    filtered = evaluate(output_points, width, height,policy=policy)
    complete = expected_points is None or len(points) == expected_points
    if not complete:
        filtered.update(passed=False, reason="La comprobación quedó incompleta.")
        filtered["failed"] = list(dict.fromkeys(filtered.get("failed", []) + ["incomplete"]))
    result = dict(filtered)
    result.update(raw=raw, filtered=filtered, evaluated="filtered", complete=complete)
    return result


def compatible(saved, current):
    # Labels do not affect compatibility, physical/logical monitor geometry does.
    keys = ("camera_id", "width", "height", "monitor_id", "monitor_width", "monitor_height", "scale", "model_sha256")
    return all(saved.get(k) == current.get(k) for k in keys)


class ProfileStore:
    def __init__(self, directory=None, *, processing=PROCESSING, schema=SCHEMA, validator=None):
        base = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
        self.directory = Path(directory) if directory is not None else base / "lingua-gaze/profiles"
        self.processing, self.schema, self.validator = processing, schema, validator

    def all(self):
        result = []
        if not self.directory.exists():
            return result
        for path in sorted(self.directory.glob("*.json")):
            try:
                if path.stat().st_size > 8_000_000:
                    continue
                item = json.loads(path.read_text())
                schemas = (self.schema,) if self.validator else (2, 3, SCHEMA)
                if item["schema"] in schemas and item["processing"] == self.processing and item["id"] == path.stem:
                    # Validate stored numeric model without unsafe pickle execution.
                    if self.validator:
                        self.validator(item["model"])
                    else:
                        predict(item["model"], np.asarray(item["model"]["mean"]))
                        model_filter_configuration(item["model"])
                    result.append(item)
            except (ValueError, KeyError, TypeError, OSError):
                continue
        return result

    def save(self, alias, context, model, report, candidates):
        if not report.get("passed"):
            raise ValueError("Un perfil sin comprobación satisfactoria no puede guardarse.")
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        item = dict(schema=self.schema, processing=self.processing, id=uuid.uuid4().hex,
                    alias=alias.strip()[:80] or "Participante", context=context, model=model,
                    report=report, candidates=candidates,
                    created=datetime.now(timezone.utc).isoformat())
        final = self.directory / f"{item['id']}.json"
        temp = final.with_suffix(".tmp")
        descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "w") as file:
                json.dump(item, file, allow_nan=False, separators=(",", ":"))
            temp.replace(final)
        finally:
            temp.unlink(missing_ok=True)
        return item
