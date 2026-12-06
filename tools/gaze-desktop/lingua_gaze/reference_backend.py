"""Published GazeFollower components, with local protocol/persistence adapters.

No new regression or smoothing algorithm. SVR and the heuristic run in their
original classes from v1.0.1. Coordinates are normalized exactly as upstream.
Only the look-ahead setting is limited by the existing 150 ms delay budget.
"""
from collections import deque
from functools import lru_cache
import math
import tempfile

import cv2
import numpy as np

from .common import STALE_SECONDS, finite_point
from .reference_loader import component, verify_reference

PROCESSING = "gazefollower-1.0.1-official-svr-v1"
FIT_POLICY = dict(version=PROCESSING, features=258, C=1., gamma=.005, epsilon=.001,
                  iterations=10000, tolerance=.0001, preprocessing="upstream_identity")
LEGACY_FILTER_POLICY = dict(version="gazefollower-heuristic-reference-v1", look_aheads=[2, 1, 0],
                     max_response_ms=150., response_fraction=.9, test_pixels=[25, 50, 75, 100, 150, 250],
                     cadences_hz=[8, 15, 30], response_clock="first_changed_input_sample")
FILTER_POLICY = dict(version="gazefollower-observed-cadence-v2",look_aheads=[2,1,0],max_response_ms=150.,
                     test_pixels=[25,50,75,100,150,250],selection="training_only_no_error_regression",
                     runtime="parallel_original_filters_with_age_budget")


def new_calibrator():
    # Upstream's default writes to HOME. An empty temporary directory avoids
    # loading any old XML; this adapter stores verified profiles as JSON only.
    with tempfile.TemporaryDirectory(prefix="lingua-svr-") as directory:
        return component("calibration.SVRCalibration", "SVRCalibration")(model_save_path=directory)


def encode_svm(svm):
    storage=cv2.FileStorage("",cv2.FILE_STORAGE_WRITE | cv2.FILE_STORAGE_MEMORY)
    svm.write(storage,"svr")
    return storage.releaseAndGetString()


@lru_cache(maxsize=8)
def decode_calibrator(x_xml,y_xml):
    calibrator=new_calibrator()
    for svm,xml in ((calibrator.svr_x,x_xml),(calibrator.svr_y,y_xml)):
        if not isinstance(xml,str) or len(xml)>4_000_000:
            raise ValueError("Modelo SVR inválido.")
        storage=cv2.FileStorage(xml,cv2.FILE_STORAGE_READ | cv2.FILE_STORAGE_MEMORY)
        svm.read(storage.getNode("svr"));storage.release()
        if not svm.isTrained() or svm.getVarCount()!=258:
            raise ValueError("El SVR no contiene las 258 características de GazeFollower.")
    calibrator.has_calibrated=True
    return calibrator


def predict(model,features):
    values=np.atleast_2d(np.asarray(features,dtype=np.float32))
    if values.ndim!=2 or values.shape[1]!=258 or not np.isfinite(values).all():
        raise ValueError("Faltan las 258 características originales de GazeFollower.")
    calibrator=decode_calibrator(*model["svr_xml"])
    output=np.array([calibrator.predict(row,row[:2])[1] for row in values],float)
    if not np.isfinite(output).all():
        raise ValueError("La referencia devolvió coordenadas inválidas.")
    return output


def filter_configuration(model=None):
    config=dict((model or {}).get("filter_configuration",dict(kind="gazefollower-heuristic",look_ahead=0,stale_seconds=STALE_SECONDS)))
    if (set(config)!={"kind","look_ahead","stale_seconds"} or config["kind"] not in ("gazefollower-heuristic","gazefollower-heuristic-adaptive-v2")
            or type(config["look_ahead"]) is not int or config["look_ahead"] not in (0,1,2)
            or config["stale_seconds"]!=STALE_SECONDS):
        raise ValueError("Configuración de filtro oficial inválida.")
    return config


class ReferenceFilter:
    def __init__(self,configuration=None):
        self.configuration=filter_configuration(dict(filter_configuration=configuration)) if configuration is not None else filter_configuration()
        self.reset()

    def reset(self):
        self.t=self.output_timestamp=None
        self.value=None
        self.delay_ms=0.
        self.active_look_ahead=0
        self.window_changes=0
        n=self.configuration["look_ahead"]
        self.timestamps=deque(maxlen=2*n+1)
        self.upstream=component("filter.HeuristicFilter","HeuristicFilter")(look_ahead=n) if n else None
        self.bank={i:component("filter.HeuristicFilter","HeuristicFilter")(look_ahead=i) for i in (1,2)} if self.configuration["kind"]=="gazefollower-heuristic-adaptive-v2" else None

    def update(self,point,timestamp):
        if not finite_point(point) or not math.isfinite(timestamp) or self.t is not None and timestamp<=self.t:
            return None
        if self.t is not None and timestamp-self.t>STALE_SECONDS:
            self.reset()
        self.timestamps.append(timestamp)
        if self.bank is not None:
            values={0:list(point),**{i:f.filter_values(list(point),timestamp) for i,f in self.bank.items()}}
            n=next((i for i in range(self.configuration["look_ahead"],0,-1)
                    if len(self.timestamps)>=2*i+1 and (timestamp-self.timestamps[-i-1])*1000<=150.+1e-6),0)
            if n!=self.active_look_ahead:self.window_changes+=1
            self.active_look_ahead=n
            self.t=timestamp
            self.output_timestamp=self.timestamps[-n-1]
            self.delay_ms=(timestamp-self.output_timestamp)*1000
            self.value=[float(v) for v in values[n]]
            return self.value.copy()
        result=self.upstream.filter_values(list(point),timestamp) if self.upstream else list(point)
        self.t=timestamp
        n=self.configuration["look_ahead"]
        self.output_timestamp=self.timestamps[-n-1] if len(self.timestamps)==2*n+1 else timestamp
        self.delay_ms=(timestamp-self.output_timestamp)*1000
        self.active_look_ahead=n if self.delay_ms else 0
        self.value=[float(v) for v in result]
        return self.value.copy()


def select_filter_v1(stream,size):
    timestamps=np.asarray([e["timestamp"] for e in stream if "appearance" in e],float)
    intervals=np.diff(timestamps)
    intervals=intervals[(intervals>0)&(intervals<=STALE_SECONDS)]
    if not len(intervals):
        raise ValueError("Falta la cadencia real para comprobar el filtro oficial.")
    if len(intervals)>120:
        intervals=intervals[np.linspace(0,len(intervals)-1,120,dtype=int)]
    patterns=[(1/hz,) for hz in LEGACY_FILTER_POLICY["cadences_hz"]]
    patterns.extend([(float(np.percentile(intervals,q)),) for q in (10,50,90,100)])
    patterns.append(tuple(intervals))
    audits=[]
    for n in LEGACY_FILTER_POLICY["look_aheads"]:
        worst=0.
        for pattern in patterns:
            for axis in (0,1):
                for pixels in LEGACY_FILTER_POLICY["test_pixels"]:
                    for sign in (-1,1):
                        start=np.array([.5,.5]);end=start.copy();end[axis]+=sign*pixels/size[axis]
                        output=ReferenceFilter(dict(kind="gazefollower-heuristic",look_ahead=n,stale_seconds=STALE_SECONDS))
                        clock=0.
                        # Warm the real upstream buffer before measuring a step.
                        for index in range(2*n+2):
                            clock+=pattern[index%len(pattern)];output.update(start.tolist(),clock)
                        changed=None
                        for index in range(20):
                            clock+=pattern[index%len(pattern)]
                            if changed is None:changed=clock
                            value=np.array(output.update(end.tolist(),clock))
                            if np.linalg.norm(value-end)<=.1*np.linalg.norm(end-start)+1e-12:
                                worst=max(worst,(clock-changed)*1000);break
                        else:worst=float("inf")
        audits.append(dict(look_ahead=n,response=dict(max_ms=worst,passed=worst<=150.+1e-9)))
    chosen=next(a for a in audits if a["response"]["passed"])
    config=dict(kind="gazefollower-heuristic",look_ahead=chosen["look_ahead"],stale_seconds=STALE_SECONDS)
    return config,dict(status="reference",policy=LEGACY_FILTER_POLICY.copy(),selected=chosen,candidates=audits,
        reason="Filtro oficial; ventana limitada por cadencia y respuesta de 25–250 px. No se ajusta con la comprobación final.")


def select_filter(stream,size, *, training=None,model=None):
    """Tune only original heuristic windows on the observed training sequence."""
    timestamps=np.array([e["timestamp"] for e in stream if "appearance" in e],float)
    intervals=np.diff(timestamps)
    intervals=intervals[(intervals>0)&(intervals<=STALE_SECONDS)]
    if not len(intervals):raise ValueError("Falta cadencia de entrenamiento.")
    patterns=[(float(np.percentile(intervals,q)),) for q in (10,50,90,100)]+[tuple(intervals)]
    old_config,old_selection=select_filter_v1(stream,size)
    raw=[predict(model,e["appearance"])[0].tolist() if "appearance" in e else None for e in stream] if model else []
    def metrics(config):
        output=ReferenceFilter(config);groups={}
        for event,point in zip(stream,raw):
            if point is None:continue
            value=output.update(point,event["timestamp"])
            if event.get("collected"):
                groups.setdefault(event["point_index"],[]).append(value)
        errors=[];jitters=[]
        for index,points in groups.items():
            pixels=np.array(points)*size
            target=np.array(training[index]["target"])*size
            errors.append(float(np.median(np.linalg.norm(pixels-target,axis=1))))
            jitters.append(float(np.percentile(np.linalg.norm(pixels-np.median(pixels,axis=0),axis=1),90)))
        if not errors:return None
        return dict(median_px=float(np.median(errors)),max_px=max(errors),jitter_px=float(np.percentile(jitters,90)))
    baseline=metrics(old_config) if model and training else None
    audits=[]
    for n in (2,1,0):
        worst=0.
        for pattern in patterns:
            for axis in (0,1):
                for pixels in FILTER_POLICY["test_pixels"]:
                    for sign in (-1,1):
                        start=np.array([.5,.5]);end=start.copy();end[axis]+=sign*pixels/size[axis]
                        output=ReferenceFilter(dict(kind="gazefollower-heuristic",look_ahead=n,stale_seconds=STALE_SECONDS))
                        clock=0.
                        for j in range(2*n+2):clock+=pattern[j%len(pattern)];output.update(start.tolist(),clock)
                        changed=None
                        for j in range(20):
                            clock+=pattern[j%len(pattern)]
                            if changed is None:changed=clock
                            value=np.array(output.update(end.tolist(),clock))
                            if np.linalg.norm(value-end)<=.1*np.linalg.norm(end-start)+1e-12:
                                worst=max(worst,(clock-changed)*1000);break
                        else:worst=float("inf")
        config=dict(kind="gazefollower-heuristic-adaptive-v2",look_ahead=n,stale_seconds=STALE_SECONDS)
        score=metrics(config) if baseline else None
        safe=baseline is None or score is not None and all(score[k]<=baseline[k]+1e-6 for k in ("median_px","max_px"))
        audits.append(dict(look_ahead=n,response=dict(max_ms=worst,passed=worst<=150.+1e-6),metrics=score,no_error_regression=safe))
    eligible=[a for a in audits if a["response"]["passed"] and a["no_error_regression"]]
    chosen=min(eligible,key=lambda a:(a["metrics"]["jitter_px"] if a["metrics"] else 0,abs(a["look_ahead"]-old_config["look_ahead"]))) if eligible else None
    if chosen is None:
        config=old_config
        chosen=dict(old_selection["selected"],metrics=baseline)
        reason="Se conserva el filtro anterior: ninguna ventana admisible mantiene el error."
    else:
        config=dict(kind="gazefollower-heuristic-adaptive-v2",look_ahead=chosen["look_ahead"],stale_seconds=STALE_SECONDS)
        reason="Ventana oficial elegida por dispersión y cadencia del entrenamiento, sin aumentar error mediano ni peor punto. Espera acotada en ejecución."
    return config,dict(status="reference",policy=FILTER_POLICY.copy(),selected=chosen,candidates=audits,baseline=baseline,reason=reason)


def fit_pipeline(training,stream,progress=None,pixel_scale=(1920.,1080.), *, filter_policy=None):
    if len(training)!=16 or any(not r.get("complete",True) or not r["samples"] for r in training):
        raise ValueError("Faltan objetivos completos del entrenamiento de GazeFollower.")
    x=np.asarray([s["appearance"] for row in training for s in row["samples"]],np.float32)
    y=np.asarray([row["target"] for row in training for _ in row["samples"]],np.float32)
    if x.ndim!=2 or x.shape[1]!=258 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Características o etiquetas de entrenamiento inválidas.")
    calibrator=new_calibrator()
    ok,error,_=calibrator.calibrate(x,y)
    if not ok:raise ValueError("El SVR oficial no pudo ajustar la calibración.")
    config,selection=(select_filter_v1(stream,pixel_scale) if filter_policy==LEGACY_FILTER_POLICY else select_filter(stream,pixel_scale,training=training,model=dict(svr_xml=[encode_svm(calibrator.svr_x),encode_svm(calibrator.svr_y)])))
    model=dict(kind="upstream_svr",features="appearance_258",svr_xml=[encode_svm(calibrator.svr_x),encode_svm(calibrator.svr_y)],
               candidate_id="official-svr-rbf",fit_policy=FIT_POLICY.copy(),configuration=FIT_POLICY.copy(),
               filter_configuration=config,filter_selection=selection,reference=dict(tag="v1.0.1",commit="facea5c0400649aa8a6f4f89e9bea01e198d95aa"))
    candidate=dict(id="official-svr-rbf",available=True,configuration=FIT_POLICY.copy(),
                   training_error=float(error),reference=True)
    if progress:progress(1,1)
    return model,[candidate]


def evaluate_reference(rows,width,height,expected_points=None, *, policy=None):
    from .calibration import evaluate_dual
    report=evaluate_dual(rows,width,height,expected_points=expected_points,policy=policy)
    delays=[d for row in rows for d in row.get("filter_delays",[])]
    report["filter_delay_p90_ms"]=float(np.percentile(delays,90)) if delays else None
    report["filter_delay_max_ms"]=float(max(delays)) if delays else None
    if not delays or not np.isfinite(delays).all() or min(delays)<0 or max(delays)>FILTER_POLICY["max_response_ms"]+1e-6:
        report["passed"]=False
        report["failed"]=list(dict.fromkeys(report.get("failed",[])+["filter_delay_ms"]))
    report["filtered"].update({key:report[key] for key in ("passed","filter_delay_p90_ms","filter_delay_max_ms")})
    report["filtered"]["failed"]=report.get("failed",[]).copy()
    return report


class Backend:
    processing=PROCESSING
    name="GazeFollower v1.0.1 · MGazeNet + SVR · CPU"
    fit_steps=1
    feature="appearance"
    fit_policy=FIT_POLICY
    filter_policy=FILTER_POLICY
    verify_model=staticmethod(verify_reference)
    fit_pipeline=staticmethod(fit_pipeline)
    predict=staticmethod(predict)
    evaluate=staticmethod(evaluate_reference)
    filter_configuration=staticmethod(filter_configuration)
    filter_factory=ReferenceFilter

    @staticmethod
    def candidates():return [dict(id="official-svr-rbf",configuration=FIT_POLICY.copy())]

    @staticmethod
    def vision_factory():
        from .reference_vision import Vision
        return Vision()

    @staticmethod
    def store():
        from .calibration import ProfileStore
        def validate(model):
            try:
                predict(model,np.zeros(258));filter_configuration(model)
            except cv2.error as exc:
                raise ValueError("Perfil SVR inválido.") from exc
        return ProfileStore(processing=PROCESSING,schema=1,validator=validate)
