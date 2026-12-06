"""Reproduce the official reference pipeline from numerical features only."""
import numpy as np

from .calibration import evaluate_dual
from .reference_backend import (PROCESSING,FIT_POLICY,FILTER_POLICY,LEGACY_FILTER_POLICY,ReferenceFilter,fit_pipeline,predict,evaluate_reference)


def compare_diagnostic(data,*,summary_only=False,progress=None,current_filter=False):
    if data.get("processing")!=PROCESSING:
        raise ValueError("El diagnóstico no corresponde al flujo oficial de GazeFollower.")
    result=dict(source_schema=6,original_report=data.get("report",{}),original_selected=data.get("selected"),
                comparisons=[],operational_validation=False,selection_basis="training_only",
                latency_note="Tiempos de captura originales; comparación numérica sin nueva verificación humana.")
    if summary_only or data.get("partial") or data.get("kind")!="calibrate":
        result["replay_status"]="Resumen numérico; sin abrir cámara ni aprobar perfiles."
        return result
    if data.get("filter_policy") not in (FILTER_POLICY,LEGACY_FILTER_POLICY) or data.get("fit_configuration",{}).get("policy")!=FIT_POLICY:
        raise ValueError("La política de referencia no coincide.")
    config=data["collection_configuration"]
    for key in ("training_stream","validation_stream"):
        if len(data[key])!=config[key+"_frames"]:
            raise ValueError("Faltan muestras de la secuencia continua.")
    training=[dict(r,samples=[dict(s,timestamp=s["timestamp_s"]) for s in r["samples"]]) for r in data["training"]]
    stream=[dict(e,timestamp=e["timestamp_s"]) for e in data["training_stream"]]
    size=(data["context"]["monitor_width"],data["context"]["monitor_height"])
    model,candidates=fit_pipeline(training,stream,progress,pixel_scale=size,
                                 filter_policy=FILTER_POLICY if current_filter else data["filter_policy"])
    rows=[dict(target=r["target"],attempts=r["attempts"],predictions=[],filtered=[],latencies=[],filter_delays=[]) for r in data["validation"]]
    output=ReferenceFilter(model["filter_configuration"])
    differences=dict(raw=[],filtered=[])
    previous=None
    for event in data["validation_stream"]:
        t=float(event["timestamp_s"])
        if not np.isfinite(t) or previous is not None and t<=previous:
            raise ValueError("Tiempos inválidos en la secuencia.")
        previous=t
        raw=filtered=None
        if event["filter_applied"]:
            raw=predict(model,event["appearance"])[0].tolist()
            filtered=output.update(raw,t)
        if event["collected"]:
            index=event["point_index"]
            if raw is None or filtered is None or not 0<=index<len(rows):
                raise ValueError("Muestra de referencia no reproducible.")
            row=rows[index]
            row["predictions"].append(raw);row["filtered"].append(filtered);row["latencies"].append(event["latency_ms"])
            row["filter_delays"].append(output.delay_ms)
            for key,value in (("raw",raw),("filtered",filtered)):
                differences[key].append(np.asarray(value)-event[key])
    if any(len(a["predictions"])!=len(b["predictions"]) for a,b in zip(rows,data["validation"])):
        raise ValueError("Faltan muestras de comprobación.")
    report=evaluate_reference(rows,*size,expected_points=config["expected_validation_targets"],policy=data.get("validation_policy"))
    maxima={k:float(np.max(np.linalg.norm(np.asarray(v)*size,axis=1))) if v else None for k,v in differences.items()}
    result.update(comparisons=[dict(candidates[0],selected=True,report=report,max_prediction_difference_px=maxima)],
        replay_status="Referencia reproducida; no guarda ni habilita perfiles.",selected_id=model["candidate_id"],
        selection_reproduced=model["candidate_id"]==data["selected"]["candidate_id"],
        filter_reproduced=model["filter_configuration"]==data["filter_configuration"],
        filter_configuration=model["filter_configuration"],filter_selection=model["filter_selection"])
    if current_filter:
        result.update(preview_model=model,current_filter=True)
    return result
