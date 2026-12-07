"""In-memory numerical attempt diagnostics, exported only on explicit request."""
from datetime import datetime, timezone
import json

import numpy as np

from .calibration import FIT_POLICY, candidate_specs
from .tuning import FILTER_POLICY
from .common import model_filter_configuration
from .common import (COLLECT_SECONDS, FILTER_CONFIG, MAX_POINT_SECONDS, MIN_SAMPLES,
                     PROCESSING, SETTLE_SECONDS, THRESHOLDS, TRAIN_POINTS, VALIDATION_POINTS)


def model_summary(model):
    return {key: model.get(key) for key in ("features", "kind", "strength", "cv_score",
            "candidate_id", "configuration", "fit_policy", "filter_configuration", "filter_selection", "reference")} if model else None


def numeric_sample(sample, origin):
    result = {key: sample[key] for key in ("appearance", "filter_delay_ms", "filter_window", "filter_kind", "posture", "projection", "gaze_origin", "gaze_direction", "head_rotation", "normalized_angles", "raw", "filtered",
              "latency_ms", "quality", "timings", "fps", "filter_applied", "point_index", "collected")
              if key in sample}
    result["timestamp_s"] = sample["timestamp"] - origin
    return result


def make_diagnostic(routine, context, report, model, candidates, partial=False, *, backend=None):
    trace = list(routine.validation)
    if routine.phase == "validate" and routine.samples:
        trace.append(routine.validation_entry(routine.points[routine.index], routine.samples, routine.attempts))
    qualities = [q for row in trace for q in row.get("quality", []) if q]
    fps = [f for row in trace for f in row.get("fps", []) if f > 0]
    summary = dict(fps_median=float(np.median(fps)) if fps else None)
    for key in ("eye_width_px", "brightness", "sharpness"):
        values = [q[key] for q in qualities if key in q]
        if values:
            summary[key] = dict(min=float(min(values)), median=float(np.median(values)), max=float(max(values)))
    training = list(routine.training)
    if routine.phase == "train" and routine.samples:
        training.append(dict(target=routine.points[routine.index], group=routine.index,
                             samples=routine.samples, attempts=routine.attempts, complete=False))
    # Relative clock only. Keep precision for exact continuous-filter replay.
    times = [s["timestamp"] for row in training for s in row["samples"]]
    times.extend(row["timestamp"] for row in routine.validation_stream)
    times.extend(row["timestamp"] for row in routine.training_stream)
    times.extend(t for row in trace for t in row.get("timestamps", []))
    origin = min(times, default=0)
    trace = [dict(row, timestamps_ms=[round((t - origin) * 1000, 2) for t in row.get("timestamps", [])]) for row in trace]
    for row in trace:
        row.pop("timestamps", None)
    training = [dict(target=row["target"], group=row["group"], attempts=row.get("attempts", len(row["samples"])),
                     complete=row.get("complete", True),
                     samples=[numeric_sample(s, origin) for s in row["samples"]]) for row in training]
    item = dict(schema=6 if backend else 5, processing=backend.processing if backend else PROCESSING, created=datetime.now(timezone.utc).isoformat(),
        kind=routine.kind, partial=partial, context=context.copy(), selected=model_summary(model),
        candidates=candidates, thresholds_1080p=THRESHOLDS.copy(), quality=summary, report=report,
        validation=trace, training=training,
        training_stream=[numeric_sample(s, origin) for s in routine.training_stream],
        filter_policy=backend.filter_policy.copy() if backend else FILTER_POLICY.copy(),
        validation_stream=[numeric_sample(s, origin) for s in routine.validation_stream],
        fit_configuration=dict(policy=backend.fit_policy.copy() if backend else (model or {}).get("fit_policy", FIT_POLICY).copy(),
                               candidates=backend.candidates() if backend else candidate_specs()),
        filter_configuration=backend.filter_configuration(model) if backend else model_filter_configuration(model),
        collection_configuration=dict(settle_seconds=SETTLE_SECONDS, collect_seconds=COLLECT_SECONDS,
            min_samples=MIN_SAMPLES, min_span_seconds=1.2, max_point_seconds=MAX_POINT_SECONDS,
            training_stream_frames=len(routine.training_stream),
            validation_stream_frames=len(routine.validation_stream),
            expected_training_targets=len(TRAIN_POINTS),
            expected_validation_targets=len(routine.points) if routine.phase == "validate" else len(VALIDATION_POINTS)),
        camera_images_included=False)
    if report.get("validation_policy"):
        item["validation_policy"]=report["validation_policy"].copy()
    # Enforce the same finite JSON contract here and in the IPC export.
    def numeric(value):
        if isinstance(value, np.ndarray):
            return value.tolist()
        if isinstance(value, np.generic):
            return value.item()
        raise TypeError(f"Valor no numérico en el diagnóstico: {type(value).__name__}")
    return json.loads(json.dumps(item, allow_nan=False, default=numeric))
