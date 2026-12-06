"""Offline replay of versioned numerical diagnostics; never enables tracking."""
import numpy as np
from .legacy.replay import compare_diagnostic as compare_legacy
from .calibration import FIT_POLICY, evaluate_dual
from .projection import fit_candidates, target_centroids, train_model, predict
from .common import PROCESSING, AdaptiveFilter
from .tuning import FILTER_POLICY, fit_pipeline


def training_arrays(data):
    points, labels, groups = [], [], []
    for row in data.get("training", []):
        if not row.get("complete", True):
            raise ValueError("Entrenamiento incompleto")
        for sample in row["samples"]:
            points.append(sample["projection"])
            labels.append(row["target"])
            groups.append(row["group"])
    return tuple(np.asarray(v) for v in (points, labels, groups))


def replay_validation(data, model):
    if not data.get("validation_stream"):
        raise ValueError("Falta la traza continua")
    rows = [dict(target=r["target"], attempts=r["attempts"], predictions=[],filtered=[],latencies=[]) for r in data["validation"]]
    output = AdaptiveFilter(data["filter_configuration"])
    differences = dict(raw=[],filtered=[])
    previous = None
    for event in data["validation_stream"]:
        t = float(event["timestamp_s"])
        if not np.isfinite(t) or previous is not None and t <= previous:
            raise ValueError("Tiempos inválidos en la traza")
        previous=t
        raw=filtered=None
        if event["filter_applied"]:
            raw=predict(model,event["projection"])[0].tolist()
            filtered=output.update(raw,t)
        if event["collected"]:
            index=int(event["point_index"])
            if raw is None or filtered is None or not 0<=index<len(rows):
                raise ValueError("Muestra no reproducible")
            rows[index]["predictions"].append(raw)
            rows[index]["filtered"].append(filtered)
            rows[index]["latencies"].append(event["latency_ms"])
            for key,value in (("raw",raw),("filtered",filtered)):
                if event.get(key) is not None:
                    differences[key].append(np.asarray(value)-event[key])
    if any(len(a["predictions"])!=len(b["predictions"]) for a,b in zip(data["validation"],rows)):
        raise ValueError("Faltan muestras de comprobación")
    size=[data["context"]["monitor_width"],data["context"]["monitor_height"]]
    report=evaluate_dual(rows,*size,expected_points=data["collection_configuration"]["expected_validation_targets"],
                         policy=data.get("validation_policy"))
    maxima={key:float(np.max(np.linalg.norm(np.asarray(v)*size,axis=1))) if v else None for key,v in differences.items()}
    return report,maxima


def compare_diagnostic(data, *, summary_only=False, progress=None, current_filter=False):
    if data.get("schema")==6:
        from .reference_replay import compare_diagnostic as reference
        return reference(data,summary_only=summary_only,progress=progress,current_filter=current_filter)
    if data.get("schema") in (1,2):
        return compare_legacy(data,summary_only=summary_only,progress=progress)
    if data.get("schema")==3:
        from .legacy.ray_v1_replay import compare_diagnostic as compare_v3
        return compare_v3(data,summary_only=summary_only,progress=progress)
    if data.get("schema") not in (4, 5) or data.get("processing")!=PROCESSING:
        raise ValueError("Versión de diagnóstico desconocida")
    result=dict(source_schema=data["schema"], original_report=data.get("report",{}), original_selected=data.get("selected"),
        comparisons=[], operational_validation=False, selection_basis="training_only",
        latency_note="Latencia de la captura original; la respuesta del filtro es simulada, no latencia física.")
    if summary_only or data.get("partial") or data.get("kind")!="calibrate":
        result["replay_status"]="Resumen; sin reajustar ni habilitar perfiles."
        return result
    from .legacy.personal_v1_tuning import FILTER_POLICY as old_policy, fit_pipeline as old_fit
    expected_policy = old_policy if data["schema"] == 4 else FILTER_POLICY
    if data["fit_configuration"]["policy"]!=FIT_POLICY or data.get("filter_policy")!=expected_policy:
        raise ValueError("La política de ajuste/filtro no coincide")
    if len(data["training"])!=data["collection_configuration"]["expected_training_targets"]:
        raise ValueError("Entrenamiento incompleto")
    for key in ("training_stream", "validation_stream"):
        if len(data.get(key, [])) != data["collection_configuration"][key + "_frames"]:
            raise ValueError("Faltan muestras de la secuencia continua.")
    arrays=training_arrays(data)
    size=[data["context"]["monitor_width"],data["context"]["monitor_height"]]
    training=[dict(row,samples=[dict(sample,timestamp=sample["timestamp_s"]) for sample in row["samples"]])
              for row in data["training"]]
    stream=[dict(event,timestamp=event["timestamp_s"]) for event in data.get("training_stream",[])]
    # fit_pipeline receives no validation data. Selection finishes before replaying it.
    solver = fit_pipeline if current_filter or data["schema"] == 5 else old_fit
    selected,candidates=solver(training,stream,progress=progress,pixel_scale=size)
    centres,targets=target_centroids(*arrays)
    chosen_data=dict(data,filter_configuration=selected["filter_configuration"])
    for candidate in candidates:
        if not candidate["available"]:
            continue
        model=selected if candidate["id"]==selected["candidate_id"] else train_model(centres,targets,**candidate["configuration"],pixel_scale=size)
        report,diff=replay_validation(chosen_data,model)
        result["comparisons"].append(dict(candidate,selected=candidate["id"]==selected["candidate_id"],report=report,max_prediction_difference_px=diff))
    result.update(replay_status="Reproducido; no guarda ni habilita perfiles.",selected_id=selected["candidate_id"],
        selection_reproduced=selected["candidate_id"]==data["selected"]["candidate_id"],
        filter_reproduced=selected["filter_configuration"]==data["filter_configuration"],
        filter_configuration=selected["filter_configuration"],filter_selection=selected["filter_selection"])
    if current_filter:
        result.update(current_filter=True, preview_model=selected,
            replay_status="Comparación con filtro vigente; datos ya examinados, no validación nueva ni perfil aprobado.")
    return result


def format_comparison(result):
    if result.get("source_schema", 0) < 3:
        from .legacy.replay import format_comparison as format_legacy
        return format_legacy(result)
    report = result["original_report"]
    lines = ["DIAGNÓSTICO LOCAL · sin abrir la cámara", result["replay_status"]]
    if "median_px" in report:
        lines.append(f"Original: mediana {report['median_px']:.1f} px · P90 {report['p90_px']:.1f} px · dispersión {report['jitter_px']:.1f} px")
    if result["comparisons"]:
        lines.extend(["", "Calibración SVR oficial; CV no corresponde." if result.get("source_schema")==6 else "Selección: solo entrenamiento. Orden: afín, cuadrático.",
                      "* = elegido antes de examinar los puntos de comprobación.",
                      "Candidato                               CV     Error   P90    Máx.   Disp. (px)"])
        for row in result["comparisons"]:
            r = row["report"]
            if "median_px" not in r:
                lines.append(f"{'*' if row['selected'] else ' '} {row['id']}: comprobación incompleta")
                continue
            cv=f"{row['cv_score']:6.1f}" if row.get('cv_score') is not None else "     —"
            lines.append(f"{'*' if row['selected'] else ' '} {row['id']:<36} {cv} {r['median_px']:6.1f} {r['p90_px']:6.1f} {r['max_px']:6.1f} {r['jitter_px']:6.1f}")
        chosen = next(r for r in result["comparisons"] if r["selected"])
        lines.append("\nDesplazamiento central del elegido (dx, dy), en píxeles:")
        for row in chosen["report"].get("points", []):
            lines.append(f"  {row['target']}: {row['offset_px']} · dispersión {row['jitter_px']:.1f}")
        lines.append("\n" + result["latency_note"])
        lines.append("La comparación offline no sustituye una nueva comprobación real.")
    if result.get("filter_configuration"):
        config=result["filter_configuration"]
        if config.get("kind","").startswith("gazefollower-heuristic"):
            description=f"HeuristicFilter oficial · espera {config['look_ahead']} fotograma(s)"
        elif config.get("kind")=="fixation-v1":
            description=f"fijaciones · tau {config['tau_seconds']:g} s · umbral {config['gate_sigma']:g} σ"
        else:
            description=f"corte {config['min_cutoff']:g} Hz · beta {config['beta']:g}"
        prefix = "Filtro vigente aplicado" if result.get("current_filter") else f"Filtro reproducido: {result['filter_reproduced']}"
        lines.append(f"{prefix} · {description}")
        lines.append(result["filter_selection"]["reason"])
    return "\n".join(lines)
