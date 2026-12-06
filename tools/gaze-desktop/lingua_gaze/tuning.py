"""Personal filter selection from out-of-fold TRAINING frames only.

Runtime filters never receive targets. Final-check samples have no input here.
"""
from __future__ import annotations

from functools import lru_cache
import numpy as np

from .common import AdaptiveFilter, FILTER_CONFIG, FIXATION_KIND, STALE_SECONDS
from .projection import fit_candidates, fixation_metrics, predict, training_folds

FILTER_POLICY = dict(version="training-oof-fixation-v2", max_response_ms=150., response_fraction=.9,
    response_clock="first_changed_input_sample",
    amplitudes=[.2, .6], min_cutoffs=[.5, .8, 1.2, 1.5], betas=[0., 2., 4., 8., 16., 32.],
    derivative_cutoff=1., criterion="min_p90_jitter_without_increasing_median_error",
    reference_intervals_s=[1/30, 1/15, 1/8],
    fixation_taus_s=[.15, .25, .4, .6], fixation_gates_sigma=[1.5, 2., 2.5],
    noise_estimator="median_of_per_target_axis_MAD_times_1.4826", noise_floor=.002,
    confirmation_samples=2, confirmation_cosine=.5,
    fixation_error_reference="best_eligible_one_euro")
FILTER_GRID = [dict(FILTER_CONFIG, min_cutoff=cutoff, beta=beta)
               for cutoff in FILTER_POLICY["min_cutoffs"] for beta in FILTER_POLICY["betas"]]
FIXATION_COUNT = len(FILTER_POLICY["fixation_taus_s"]) * len(FILTER_POLICY["fixation_gates_sigma"])
FIT_STEPS = 2 + len(FILTER_GRID) + FIXATION_COUNT


def training_arrays(training):
    points, labels, groups = [], [], []
    for row in training:
        if not row.get("complete", True):
            raise ValueError("Hay un objetivo de entrenamiento incompleto.")
        for sample in row["samples"]:
            points.append(sample["projection"])
            labels.append(row["target"])
            groups.append(row["group"])
    return tuple(np.asarray(v) for v in (points, labels, groups))


def oof_stream(training, stream, kind, pixel_scale):
    arrays = training_arrays(training)
    folds = training_folds(*arrays, kind, pixel_scale)
    result, previous = [], None
    for event in stream:
        t = float(event["timestamp"])
        if not np.isfinite(t) or previous is not None and t <= previous:
            raise ValueError("La secuencia de entrenamiento tiene tiempos inválidos.")
        previous = t
        group = int(event["point_index"])
        if group not in folds:
            raise ValueError("La secuencia contiene un objetivo de entrenamiento desconocido.")
        raw = predict(folds[group], event["projection"])[0].tolist() if "projection" in event else None
        result.append(dict(timestamp=t, point_index=group, raw=raw, collected=bool(event["collected"])))
    expected = {int(row["group"]): len(row["samples"]) for row in training}
    actual = {group: sum(e["collected"] for e in result if e["point_index"] == group) for group in expected}
    if expected != actual or any(e["collected"] and e["raw"] is None for e in result):
        raise ValueError("La secuencia no contiene todas las muestras de entrenamiento.")
    return result


def stream_metrics(training, stream, config, pixel_scale):
    # One continuous filter: never reset it or pass a target when the circle moves.
    output = AdaptiveFilter(config)
    predictions = {int(row["group"]): [] for row in training}
    for event in stream:
        filtered = output.update(event["raw"], event["timestamp"]) if event["raw"] is not None else None
        if event["collected"]:
            if filtered is None:
                raise ValueError("Una muestra de entrenamiento no puede reproducirse.")
            predictions[event["point_index"]].append(filtered)
    return fixation_metrics([predictions[int(row["group"])] for row in training],
                            [row["target"] for row in training], pixel_scale)


def fixation_configurations(training, stream):
    """Noise within each held-out training fixation; targets get equal weight.

    Subtract each fixation's median, not its label, so mapping bias isn't
    confused with temporal noise. No validation data enters this function.
    """
    deviations = []
    for row in training:
        points = np.asarray([e["raw"] for e in stream if e["collected"] and e["point_index"] == row["group"]])
        deviations.append(1.4826 * np.median(abs(points - np.median(points, axis=0)), axis=0))
    noise = np.maximum(FILTER_POLICY["noise_floor"], np.median(deviations, axis=0))
    return [dict(kind=FIXATION_KIND, tau_seconds=tau, gate_sigma=gate,
                 noise_x=float(noise[0]), noise_y=float(noise[1]), stale_seconds=STALE_SECONDS)
            for tau in FILTER_POLICY["fixation_taus_s"] for gate in FILTER_POLICY["fixation_gates_sigma"]]


@lru_cache(maxsize=512)
def _response(config_items, intervals):
    """Noiseless step RESPONSE, not camera latency or a human accuracy test.

    Each cadence also uses the measured interval pattern in chronological order.
    Both directions and axes, and diagonal steps, must reach 90% by the budget.
    """
    config = dict(config_items)
    scenarios = []
    for amplitude in FILTER_POLICY["amplitudes"]:
        for axis in ([1., 0.], [0., 1.], [1., 1.]):
            for direction in (-1, 1):
                delta = np.array(axis) * amplitude * direction
                start, end = .5 - delta/2, .5 + delta/2
                scenarios.append((start, end, delta))
    worst, reached_all = 0., True
    patterns = [(step,) for step in FILTER_POLICY["reference_intervals_s"]]
    patterns.extend([(float(np.percentile(intervals, q)),) for q in (10, 50, 90)])
    patterns.append(intervals)
    for pattern in patterns:
        for start, end, delta in scenarios:
            output = AdaptiveFilter(config)
            output.update(start.tolist(), 0.)
            t, reached = 0., None
            for index in range(120):
                t += pattern[index % len(pattern)]
                value = np.asarray(output.update(end.tolist(), t))
                if np.linalg.norm(value - end) <= (1-FILTER_POLICY["response_fraction"]) * np.linalg.norm(delta) + 1e-12:
                    # Additional smoothing delay starts when the first changed
                    # input arrives. Sampling/camera latency is not smoothing.
                    reached = max(0., t - pattern[0]) * 1000
                    break
                if t > 2:
                    break
            if reached is None:
                reached_all = False
            else:
                worst = max(worst, reached)
    return dict(max_ms=worst if reached_all else None,
                passed=reached_all and worst <= FILTER_POLICY["max_response_ms"] + 1e-9,
                criterion="90% of noiseless 20%/60% steps; delay from first changed input sample",
                measured_interval_count=len(intervals))


def response_check(config, stream):
    timestamps = np.asarray([e["timestamp"] for e in stream], float)
    differences = np.diff(timestamps)
    intervals = tuple(float(dt) for dt in differences if 0 < dt <= STALE_SECONDS)
    if not intervals:
        return dict(passed=False, max_ms=None, reason="Faltan intervalos de muestreo válidos.")
    # Retain real jitter in arrival intervals, without making long sessions quadratic.
    if len(intervals) > 120:
        intervals = tuple(intervals[i] for i in np.linspace(0, len(intervals)-1, 120, dtype=int))
    return _response(tuple(sorted(config.items())), intervals).copy()


def select_filter(training, stream, kind, pixel_scale, progress=None):
    if not stream:
        return FILTER_CONFIG.copy(), dict(policy=FILTER_POLICY.copy(), status="baseline_no_trace",
            reason="No hay una secuencia continua de entrenamiento; se conserva el filtro original.", candidates=[])
    predicted = oof_stream(training, stream, kind, pixel_scale)
    baseline = stream_metrics(training, predicted, FILTER_CONFIG, pixel_scale)
    baseline_response = response_check(FILTER_CONFIG, predicted)
    candidates = []
    total = len(FILTER_GRID) + FIXATION_COUNT
    for index, config in enumerate(FILTER_GRID):
        metrics = stream_metrics(training, predicted, config, pixel_scale)
        response = response_check(config, predicted)
        eligible = response["passed"] and metrics["median_px"] <= baseline["median_px"] + 1e-9
        candidates.append(dict(configuration=config.copy(), metrics=metrics, response=response, eligible=eligible))
        if progress:
            progress(index + 1, total)
    def order(candidate):
        return (candidate["metrics"]["jitter_px"], candidate["metrics"]["median_px"], candidate["response"]["max_ms"])
    old_eligible = [c for c in candidates if c["eligible"]]
    reference = min(old_eligible, key=order) if old_eligible else dict(
        configuration=FILTER_CONFIG.copy(), metrics=baseline, response=baseline_response)
    for index, config in enumerate(fixation_configurations(training, predicted)):
        metrics = stream_metrics(training, predicted, config, pixel_scale)
        response = response_check(config, predicted)
        eligible = response["passed"] and metrics["median_px"] <= reference["metrics"]["median_px"] + 1e-9
        candidates.append(dict(configuration=config, metrics=metrics, response=response, eligible=eligible))
        if progress:
            progress(len(FILTER_GRID) + index + 1, total)
    eligible = [c for c in candidates if c["eligible"]]
    chosen = min(eligible, key=order) if eligible else None
    improved = chosen is not None and chosen["metrics"]["jitter_px"] < baseline["jitter_px"] - 1e-9
    if not improved:
        chosen = dict(configuration=FILTER_CONFIG.copy(), metrics=baseline, response=baseline_response)
    return chosen["configuration"].copy(), dict(policy=FILTER_POLICY.copy(),
        status="personalized" if improved else "baseline_no_improvement" if eligible else "baseline_no_eligible",
        reason=("Fijaciones y cambios confirmados; seleccionado solo con entrenamiento."
                if chosen["configuration"].get("kind") == FIXATION_KIND else "Seleccionado solo con entrenamiento.") if improved else
               "Ninguna alternativa aporta una mejora admisible; se conserva el filtro original.",
        baseline=dict(metrics=baseline, response=baseline_response), one_euro_reference=reference,
        selected=chosen, candidates=candidates)


def fit_pipeline(training, stream, progress=None, pixel_scale=(1920.,1080.)):
    mapping_progress = (lambda current,total: progress(current,FIT_STEPS)) if progress else None
    model, candidates = fit_candidates(*training_arrays(training), progress=mapping_progress, pixel_scale=pixel_scale)
    filtering_progress = (lambda current,total: progress(2+current,FIT_STEPS)) if progress else None
    config, selection = select_filter(training, stream, model["kind"], pixel_scale, filtering_progress)
    model.update(filter_configuration=config, filter_selection=selection)
    return model, candidates
