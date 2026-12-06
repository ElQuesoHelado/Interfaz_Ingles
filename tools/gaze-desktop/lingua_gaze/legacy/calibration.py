"""Grouped calibration, independently measured quality, JSON model persistence."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .common import PROCESSING, SCHEMA, THRESHOLDS, normalize_error_limits

FIT_POLICY = dict(version="target-logo-reference-v3", max_frames_per_target=24,
                  tail_weight=0.5, jitter_weight=0.5, improvement_fraction=0.05)


def candidate_specs():
    """Keep the previous 18 candidates and an unscaled upstream SVR baseline."""
    specs = []
    for mode in ("appearance", "geometry", "combined"):
        for kind, strength in [("ridge", a) for a in (0.1, 1., 10., 100.)] + [("svr", c) for c in (1., 10.)]:
            specs.append(dict(id=f"{mode}-{kind}-standard-{strength:g}", features=mode,
                configuration=dict(kind=kind, strength=strength, preprocessing="standard",
                    solver="sklearn", gamma="scale", epsilon=0.008, tolerance=0.001, max_iter=-1)))
    specs.append(dict(id="appearance-svr-gazefollower", features="appearance",
        configuration=dict(kind="svr", strength=1.0, preprocessing="identity", solver="opencv",
                           gamma=0.005, epsilon=0.001, tolerance=0.0001, max_iter=10000)))
    return specs


def select_features(appearance, geometry, mode):
    if mode == "appearance":
        return np.asarray(appearance, dtype=np.float64)
    if mode == "geometry":
        return np.asarray(geometry, dtype=np.float64)
    if mode == "combined":
        return np.concatenate([appearance, geometry], axis=-1).astype(np.float64)
    raise ValueError("Conjunto de características desconocido.")


def balanced_training(appearance, geometry, labels, groups):
    """Use the same deterministic target balancing online and during replay."""
    appearance, geometry, labels, groups = map(np.asarray, (appearance, geometry, labels, groups))
    indices = []
    for group in np.unique(groups):
        ids = np.flatnonzero(groups == group)
        indices.extend(ids[np.linspace(0, len(ids) - 1,
                           min(FIT_POLICY["max_frames_per_target"], len(ids))).astype(int)])
    return tuple(v[indices] for v in (appearance, geometry, labels, groups))


def train_model(x, y, kind="ridge", strength=1.0, *, preprocessing="standard",
                solver="sklearn", gamma="scale", epsilon=0.008, tolerance=0.001, max_iter=-1):
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    if preprocessing == "standard":
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler().fit(x)
        mean, scale = scaler.mean_, scaler.scale_
    elif preprocessing == "identity":
        mean, scale = np.zeros(x.shape[1]), np.ones(x.shape[1])
    else:
        raise ValueError("Preprocesamiento de calibración desconocido.")
    z = (x - mean) / scale
    configuration = dict(kind=kind, strength=strength, preprocessing=preprocessing,
                         solver=solver, gamma=gamma, epsilon=epsilon,
                         tolerance=tolerance, max_iter=max_iter)
    model = dict(mean=mean.tolist(), scale=scale.tolist(), kind=kind, configuration=configuration)
    if kind == "ridge":
        if solver != "sklearn":
            raise ValueError("Solver Ridge desconocido.")
        from sklearn.linear_model import Ridge
        fit = Ridge(alpha=strength).fit(z, y)
        model.update(coef=fit.coef_.tolist(), intercept=fit.intercept_.tolist())
    elif kind == "svr" and solver == "sklearn":
        from sklearn.svm import SVR
        outputs = []
        for i in range(2):
            fit = SVR(C=strength, gamma=gamma, epsilon=epsilon, tol=tolerance,
                      max_iter=max_iter).fit(z, y[:, i])
            outputs.append(dict(support=fit.support_vectors_.tolist(), dual=fit.dual_coef_[0].tolist(),
                                intercept=float(fit.intercept_[0]), gamma=float(fit._gamma)))
        model["outputs"] = outputs
    elif kind == "svr" and solver == "opencv":
        import cv2
        outputs = []
        for i in range(2):
            fit = cv2.ml.SVM_create()
            fit.setType(cv2.ml.SVM_EPS_SVR)
            fit.setKernel(cv2.ml.SVM_RBF)
            fit.setC(strength)
            fit.setGamma(float(gamma))
            fit.setP(epsilon)
            fit.setTermCriteria((cv2.TERM_CRITERIA_MAX_ITER, max_iter, tolerance))
            fit.train(z.astype(np.float32), cv2.ml.ROW_SAMPLE, y[:, i].astype(np.float32))
            rho, dual, indices = fit.getDecisionFunction(0)
            support = fit.getSupportVectors()[indices.ravel()]
            outputs.append(dict(support=support.tolist(), dual=dual.ravel().tolist(),
                                intercept=-float(rho), gamma=float(gamma)))
        model["outputs"] = outputs
    else:
        raise ValueError("Regresor o solver desconocido.")
    return model


def predict(model, features):
    x = np.atleast_2d(np.asarray(features, dtype=np.float64))
    scale = np.array(model["scale"], dtype=np.float64)
    if not np.isfinite(x).all() or np.any(scale <= 0):
        raise ValueError("Características no finitas o escala inválida.")
    z = (x - model["mean"]) / scale
    if model["kind"] == "ridge":
        result = z @ np.asarray(model["coef"]).T + model["intercept"]
    elif model["kind"] == "svr":
        outputs = []
        for fit in model["outputs"]:
            support = np.asarray(fit["support"], dtype=np.float64)
            distance = np.maximum(0, (z * z).sum(axis=1)[:, None] + (support * support).sum(axis=1)[None] - 2 * z @ support.T)
            outputs.append(np.exp(-fit["gamma"] * distance) @ np.asarray(fit["dual"]) + fit["intercept"])
        result = np.stack(outputs, axis=1)
    else:
        raise ValueError("Regresor desconocido.")
    if result.shape != (len(x), 2) or not np.isfinite(result).all():
        raise ValueError("Predicción inválida.")
    return result


def fit_candidates(appearance, geometry, labels, groups, progress=None, pixel_scale=(1.0, 1.0),
                   *, specifications=None):
    """Whole targets held out. Frames from a target never straddle train/test."""
    from sklearn.model_selection import LeaveOneGroupOut
    appearance, geometry, y, groups = map(np.asarray, (appearance, geometry, labels, groups))
    if len(np.unique(groups)) < 8 or not all(np.isfinite(v).all() for v in (appearance, geometry, y)):
        raise ValueError("Faltan puntos válidos para ajustar el modelo.")
    # Balance point contributions even when retries yielded unequal frame counts.
    appearance, geometry, y, groups = balanced_training(appearance, geometry, y, groups)
    candidates = []
    specifications = candidate_specs() if specifications is None else specifications
    for spec in specifications:
        x = select_features(appearance, geometry, spec["features"])
        configuration = spec["configuration"]
        per_point, per_jitter = [], []
        for train, test in LeaveOneGroupOut().split(x, y, groups):
            fit = train_model(x[train], y[train], **configuration)
            pred = predict(fit, x[test])
            per_point.append(float(np.median(np.linalg.norm((pred - y[test]) * pixel_scale, axis=1))))
            pixel = pred * pixel_scale
            per_jitter.append(float(np.percentile(np.linalg.norm(pixel - np.median(pixel, axis=0), axis=1), 90)))
        median_error = float(np.median(per_point))
        tail_error, jitter = float(np.percentile(per_point, 90)), float(np.percentile(per_jitter, 90))
        score = median_error + FIT_POLICY["tail_weight"] * tail_error + FIT_POLICY["jitter_weight"] * jitter
        candidates.append(dict(spec, kind=configuration["kind"], strength=configuration["strength"],
                               cv_score=score, cv_median_px=median_error,
                               cv_p90_px=tail_error, cv_jitter_px=jitter))
        if progress:
            progress(len(candidates), len(specifications))
    leaders = {mode: min((c for c in candidates if c["features"] == mode), key=lambda c: c["cv_score"])
               for mode in ("appearance", "geometry", "combined")}
    best = leaders["appearance"]
    gain = 1 - FIT_POLICY["improvement_fraction"]
    if leaders["geometry"]["cv_score"] < best["cv_score"] * gain:
        best = leaders["geometry"]
    # Require a meaningful measured gain before adding a second feature source.
    if leaders["combined"]["cv_score"] < best["cv_score"] * gain:
        best = leaders["combined"]
    model = train_model(select_features(appearance, geometry, best["features"]), y, **best["configuration"])
    model.update(features=best["features"], cv_score=best["cv_score"], strength=best["strength"],
                 candidate_id=best["id"], fit_policy=FIT_POLICY.copy())
    return model, sorted(candidates, key=lambda item: item["cv_score"])


def evaluate(points, width, height):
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
    return result


def evaluate_dual(points, width, height, expected_points=None):
    """The gate measures the real continuous output filter, with raw data beside it."""
    raw = evaluate(points, width, height)
    output_points = [dict(entry, predictions=entry.get("filtered", [])) for entry in points]
    filtered = evaluate(output_points, width, height)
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
    def __init__(self, directory=None):
        base = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share")))
        self.directory = Path(directory) if directory is not None else base / "lingua-gaze/profiles"

    def all(self):
        result = []
        if not self.directory.exists():
            return result
        for path in sorted(self.directory.glob("*.json")):
            try:
                if path.stat().st_size > 8_000_000:
                    continue
                item = json.loads(path.read_text())
                if item["schema"] == SCHEMA and item["processing"] == PROCESSING and item["id"] == path.stem:
                    # Validate stored numeric model without unsafe pickle execution.
                    predict(item["model"], np.asarray(item["model"]["mean"]))
                    result.append(item)
            except (ValueError, KeyError, TypeError, OSError):
                continue
        return result

    def save(self, alias, context, model, report, candidates):
        if not report.get("passed"):
            raise ValueError("Un perfil sin comprobación satisfactoria no puede guardarse.")
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        item = dict(schema=SCHEMA, processing=PROCESSING, id=uuid.uuid4().hex,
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
