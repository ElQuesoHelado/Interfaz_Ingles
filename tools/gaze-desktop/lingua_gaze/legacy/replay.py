"""Offline comparison. Validation labels never enter fitting or model selection."""
from __future__ import annotations

import numpy as np

from .calibration import (FIT_POLICY, balanced_training, evaluate_dual, fit_candidates,
                         predict, select_features, train_model)
from .common import AdaptiveFilter, PROCESSING


def training_arrays(data):
    appearance, geometry, labels, groups = [], [], [], []
    for row in data.get("training", []):
        if not row.get("complete", True):
            raise ValueError("Hay un punto de entrenamiento incompleto.")
        for sample in row["samples"]:
            appearance.append(sample["appearance"])
            geometry.append(sample["geometry"])
            labels.append(row["target"])
            groups.append(row["group"])
    return tuple(np.asarray(v) for v in (appearance, geometry, labels, groups))


def replay_validation(data, model):
    """Recreate the same chronological output filter, including rejected frames."""
    if not data.get("validation_stream"):
        raise ValueError("Falta la traza continua: no se puede reconstruir el filtro.")
    rows = [dict(target=row["target"], attempts=row["attempts"], predictions=[], filtered=[], latencies=[])
            for row in data["validation"]]
    output = AdaptiveFilter(data["filter_configuration"])
    previous = None
    differences = dict(raw=[], filtered=[])
    for event in data["validation_stream"]:
        timestamp = float(event["timestamp_s"])
        if not np.isfinite(timestamp) or previous is not None and timestamp <= previous:
            raise ValueError("La traza no tiene tiempos finitos estrictamente crecientes.")
        previous = timestamp
        raw, filtered = None, None
        if event["filter_applied"]:
            features = select_features(event["appearance"], event["geometry"], model["features"])
            raw = predict(model, features)[0].tolist()
            filtered = output.update(raw, timestamp)
        if event["collected"]:
            index = int(event["point_index"])
            if raw is None or filtered is None or not 0 <= index < len(rows):
                raise ValueError("Una muestra recogida no puede reproducirse.")
            rows[index]["predictions"].append(raw)
            rows[index]["filtered"].append(filtered)
            rows[index]["latencies"].append(event["latency_ms"])
            for key, value in (("raw", raw), ("filtered", filtered)):
                if event.get(key) is not None:
                    differences[key].append(np.asarray(value) - event[key])
    for original, replayed in zip(data["validation"], rows):
        if len(original["predictions"]) != len(replayed["predictions"]):
            raise ValueError("La traza continua no reproduce todas las muestras de comprobación.")
    context = data["context"]
    width, height = context["monitor_width"], context["monitor_height"]
    report = evaluate_dual(rows, width, height,
        expected_points=data["collection_configuration"]["expected_validation_targets"])
    maxima = {key: float(np.max(np.linalg.norm(np.asarray(values) * [width, height], axis=1)))
              if values else None for key, values in differences.items()}
    return report, maxima


def compare_diagnostic(data, *, summary_only=False, progress=None):
    if data.get("schema") not in (1, 2):
        raise ValueError("Versión de diagnóstico no compatible (se admiten 1 y 2).")
    result = dict(schema=1, source_schema=data["schema"], processing=data.get("processing"),
        original_selected=data.get("selected"), original_report=data.get("report", {}),
        quality=data.get("quality", {}), comparisons=[], selection_basis="training_only",
        operational_validation=False,
        latency_note="Tiempos de la captura original; no se midió la ejecución de los regresores alternativos.")
    if summary_only:
        result["replay_status"] = "Resumen solicitado; no se reajustaron modelos."
        return result
    if data["schema"] == 1:
        result["replay_status"] = "Este diagnóstico v1 no contiene características de entrenamiento ni la traza continua. Requiere otra captura para comparar modelos."
        return result
    if data.get("kind") != "calibrate" or not data.get("training"):
        result["replay_status"] = "No contiene entrenamiento de una calibración: solo se puede consultar el resultado original."
        return result
    if data.get("processing") != PROCESSING or data.get("fit_configuration", {}).get("policy") != FIT_POLICY:
        raise ValueError("La versión de procesamiento o de selección no coincide con esta herramienta.")
    if len(data["training"]) != data["collection_configuration"]["expected_training_targets"]:
        result["replay_status"] = "El entrenamiento está incompleto: no se compararon modelos."
        return result
    if not data.get("validation") or not data.get("validation_stream"):
        result["replay_status"] = "Entrenamiento disponible, pero falta la comprobación continua para comparar resultados."
        return result
    # The only fitting inputs are training samples. Validation data is first
    # accessed below, after fit_candidates has irrevocably chosen a model.
    arrays = training_arrays(data)
    if any(v.ndim != 2 for v in arrays[:3]) or arrays[2].shape[1] != 2:
        raise ValueError("Faltan características o etiquetas de entrenamiento válidas.")
    context = data["context"]
    selected, candidates = fit_candidates(*arrays, progress=progress,
        pixel_scale=(context["monitor_width"], context["monitor_height"]),
        specifications=data["fit_configuration"]["candidates"])
    appearance, geometry, labels, _ = balanced_training(*arrays)
    comparisons = []
    for candidate in candidates:  # Preserve training-CV order; do not rank on validation.
        if candidate["id"] == selected["candidate_id"]:
            model = selected
        else:
            model = train_model(select_features(appearance, geometry, candidate["features"]),
                                labels, **candidate["configuration"])
            model["features"] = candidate["features"]
        report, differences = replay_validation(data, model)
        comparisons.append(dict(candidate, selected=candidate["id"] == selected["candidate_id"],
                                report=report, max_prediction_difference_px=differences))
    original = data.get("selected") or {}
    result.update(replay_status="Comparación reproducida; no habilita ni guarda perfiles.",
        selected_id=selected["candidate_id"],
        selection_reproduced=original.get("candidate_id") == selected["candidate_id"],
        comparisons=comparisons)
    return result


def format_comparison(result):
    report = result["original_report"]
    lines = ["DIAGNÓSTICO LOCAL · sin abrir la cámara", result["replay_status"]]
    if "median_px" in report:
        lines.append(f"Original: mediana {report['median_px']:.1f} px · P90 {report['p90_px']:.1f} px · dispersión {report['jitter_px']:.1f} px")
    if result["comparisons"]:
        lines.extend(["", "Selección: solo entrenamiento. Orden: puntuación de validación cruzada.",
                      "* = elegido antes de examinar los puntos de comprobación.",
                      "Candidato                               CV     Error   P90    Máx.   Disp. (px)"])
        for row in result["comparisons"]:
            r = row["report"]
            if "median_px" not in r:
                lines.append(f"{'*' if row['selected'] else ' '} {row['id']}: comprobación incompleta")
                continue
            lines.append(f"{'*' if row['selected'] else ' '} {row['id']:<36} {row['cv_score']:6.1f} {r['median_px']:6.1f} {r['p90_px']:6.1f} {r['max_px']:6.1f} {r['jitter_px']:6.1f}")
        chosen = next(r for r in result["comparisons"] if r["selected"])
        lines.append("\nDesplazamiento central del elegido (dx, dy), en píxeles:")
        for row in chosen["report"].get("points", []):
            lines.append(f"  {row['target']}: {row['offset_px']} · dispersión {row['jitter_px']:.1f}")
        lines.append("\n" + result["latency_note"])
        lines.append("La comparación offline no sustituye una nueva comprobación real.")
    return "\n".join(lines)
