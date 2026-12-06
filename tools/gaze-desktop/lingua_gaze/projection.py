"""Camera-space gaze rays and compact, robust personal screen mappings."""
from __future__ import annotations

import numpy as np

FIT_POLICY = dict(version="ray-centroid-huber-stability-v2", regularization=0.001,
                  huber_delta=1.345, iterations=12, quadratic_improvement=0.15,
                  cv_score="median_error_px + 0.5 * p90_error_px + 0.5 * p90_jitter_px")


def project_ray(origin, direction):
    """Intersect a forward-looking gaze ray with camera z=0, in nominal metres.

    This is a reference plane, not a claim to have measured monitor geometry.
    The personal mapping handles screen placement and scale. Never clamp a ray.
    """
    origin, direction = np.asarray(origin, float), np.asarray(direction, float)
    if origin.shape != (3,) or direction.shape != (3,) or not np.isfinite([origin, direction]).all():
        raise ValueError("Origen o dirección de mirada inválidos.")
    if origin[2] <= 0 or direction[2] >= -0.01:
        raise ValueError("Mirada orientada fuera del plano de la pantalla.")
    return (origin - origin[2] / direction[2] * direction)[:2]


def candidate_specs():
    return [dict(id=kind, features="ray_projection", configuration=dict(kind=kind, strength=FIT_POLICY["regularization"]))
            for kind in ("affine", "quadratic")]


def design_matrix(points, kind):
    x, y = np.asarray(points, float).T
    terms = [np.ones_like(x), x, y]
    if kind == "quadratic":
        terms.extend([x * x, x * y, y * y])
    elif kind != "affine":
        raise ValueError("Mapeo de pantalla desconocido.")
    return np.column_stack(terms)


def train_model(points, labels, kind="affine", strength=0.001, *, pixel_scale=(1920., 1080.)):
    points, labels = np.asarray(points, float), np.asarray(labels, float)
    if points.ndim != 2 or points.shape[1] != 2 or labels.shape != points.shape or not np.isfinite([points, labels]).all():
        raise ValueError("Faltan posiciones de mirada válidas para el ajuste.")
    mean, scale = np.mean(points, axis=0), np.std(points, axis=0)
    if np.any(scale < 1e-7):
        raise ValueError("La señal de mirada no distingue las posiciones de calibración.")
    matrix = design_matrix((points - mean) / scale, kind)
    if len(points) < matrix.shape[1] + 2 or np.linalg.matrix_rank(matrix) < matrix.shape[1]:
        raise ValueError("La señal de mirada no cubre suficientes posiciones de pantalla.")
    penalty = np.eye(matrix.shape[1]) * strength
    penalty[0, 0] = 0  # Do not shrink the offset towards the screen centre.
    weights = np.ones(len(points))
    for _ in range(FIT_POLICY["iterations"]):
        coef = np.linalg.solve(matrix.T @ (weights[:, None] * matrix) + penalty,
                               matrix.T @ (weights[:, None] * labels))
        residual = np.linalg.norm((matrix @ coef - labels) * pixel_scale, axis=1)
        robust_scale = max(1., 1.4826 * float(np.median(abs(residual - np.median(residual)))))
        weights = np.minimum(1., FIT_POLICY["huber_delta"] * robust_scale / np.maximum(residual, 1e-12))
    return dict(kind=kind, features="ray_projection", mean=mean.tolist(), scale=scale.tolist(),
                coef=coef.tolist(), strength=strength, configuration=dict(kind=kind, strength=strength))


def predict(model, points):
    points = np.atleast_2d(np.asarray(points, float))
    mean, scale = np.asarray(model["mean"], float), np.asarray(model["scale"], float)
    if points.shape[1] != 2 or mean.shape != (2,) or scale.shape != (2,) or np.any(scale <= 0) or not np.isfinite(points).all():
        raise ValueError("Posición de mirada o escala inválida.")
    result = design_matrix((points - mean) / scale, model["kind"]) @ np.asarray(model["coef"], float)
    if result.shape != points.shape or not np.isfinite(result).all():
        raise ValueError("El mapeo produjo una posición inválida.")
    return result


def target_centroids(points, labels, groups):
    points, labels, groups = np.asarray(points, float), np.asarray(labels, float), np.asarray(groups)
    if points.shape != labels.shape or points.ndim != 2 or points.shape[1] != 2 or len(groups) != len(points):
        raise ValueError("Muestras de calibración incompletas.")
    centres, targets = [], []
    for group in np.unique(groups):
        mask = groups == group
        if not np.all(labels[mask] == labels[mask][0]):
            raise ValueError("Un grupo contiene más de un objetivo.")
        centres.append(np.median(points[mask], axis=0))
        targets.append(labels[mask][0])
    if len(centres) < 8 or not np.isfinite([centres, targets]).all():
        raise ValueError("Faltan objetivos independientes para ajustar la pantalla.")
    return np.asarray(centres), np.asarray(targets)


def fit_candidates(points, labels, groups, progress=None, pixel_scale=(1920., 1080.)):
    """One robust centroid per target. Selection never receives final-check data."""
    points, labels, groups = np.asarray(points, float), np.asarray(labels, float), np.asarray(groups)
    centres, targets = target_centroids(points, labels, groups)
    candidates, models = [], {}
    for spec in candidate_specs():
        predictions = []
        try:
            for index in range(len(centres)):
                train = np.arange(len(centres)) != index
                fitted = train_model(centres[train], targets[train], **spec["configuration"], pixel_scale=pixel_scale)
                mask = groups == np.unique(groups)[index]
                predictions.append(predict(fitted, points[mask]))
            models[spec["id"]] = train_model(centres, targets, **spec["configuration"], pixel_scale=pixel_scale)
            metrics = fixation_metrics(predictions, targets, pixel_scale)
            candidate = dict(spec, kind=spec["id"], strength=spec["configuration"]["strength"],
                             cv_median_px=metrics["median_px"], cv_p90_px=metrics["p90_px"],
                             cv_jitter_px=metrics["jitter_px"],
                             cv_score=metrics["median_px"] + .5 * metrics["p90_px"] + .5 * metrics["jitter_px"], available=True)
        except (ValueError, np.linalg.LinAlgError) as exc:
            candidate = dict(spec, kind=spec["id"], available=False, reason=str(exc))
        candidates.append(candidate)
        if progress:
            progress(len(candidates), 2)
    affine, quadratic = candidates
    if not affine["available"]:
        raise ValueError(affine["reason"])
    chosen = quadratic if quadratic["available"] and quadratic["cv_score"] < affine["cv_score"] * (1 - FIT_POLICY["quadratic_improvement"]) else affine
    model = models[chosen["id"]]
    model.update(candidate_id=chosen["id"], cv_score=chosen["cv_score"], fit_policy=FIT_POLICY.copy())
    return model, candidates


def fixation_metrics(predictions, targets, pixel_scale):
    """Equal contribution per fixation, using all its frames rather than just a centre."""
    errors, jitters = [], []
    if len(predictions) != len(targets) or not len(targets):
        raise ValueError("Faltan fijaciones para medir estabilidad.")
    for samples, target in zip(predictions, targets):
        samples = np.asarray(samples, float)
        if samples.ndim != 2 or samples.shape[1] != 2 or not len(samples) or not np.isfinite(samples).all():
            raise ValueError("Faltan muestras finitas de una fijación.")
        pixels = samples * pixel_scale
        errors.append(float(np.median(np.linalg.norm((samples - target) * pixel_scale, axis=1))))
        jitters.append(float(np.percentile(np.linalg.norm(pixels - np.median(pixels, axis=0), axis=1), 90)))
    return dict(median_px=float(np.median(errors)), p90_px=float(np.percentile(errors, 90)),
                jitter_px=float(np.percentile(jitters, 90)))


def training_folds(points, labels, groups, kind, pixel_scale):
    """Models for out-of-fold chronological replay; no final-check inputs."""
    centres, targets = target_centroids(points, labels, groups)
    models = {}
    for index, group in enumerate(np.unique(groups)):
        mask = np.arange(len(centres)) != index
        models[int(group)] = train_model(centres[mask], targets[mask], kind,
            FIT_POLICY["regularization"], pixel_scale=pixel_scale)
    return models
