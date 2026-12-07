"""Target-free generic stabilization; personal/historical filters stay intact."""
from collections import deque
from functools import lru_cache
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import statistics

from .common import STALE_SECONDS,finite_point
from .generic import validate_geometry
from .reference_backend import ReferenceFilter

POLICY=dict(version="generic-cadence-stability-v2",min_cutoff_hz=5.,beta_per_cm=.1,
    derivative_cutoff_hz=1.,enter_one_euro_hz=25.,leave_one_euro_hz=20.,cadence_intervals=12,
    max_response_ms=150.,units="cm",personal_fit=False)


@lru_cache(maxsize=1)
def original_one_euro():
    directory=Path(__file__).resolve().parents[3]/"vendor/one-euro"
    manifest=json.loads((directory/"manifest.json").read_text())
    path=directory/"OneEuroFilter.py"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=manifest["sha256"]:
        raise ValueError("El filtro 1€ no coincide con la referencia fijada.")
    spec=importlib.util.spec_from_file_location("lingua_original_one_euro",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.OneEuroFilter


class GenericFilter:
    """Both published filters stay warm; cadence alone chooses the output.

    No target, click, center assumption or personal diagnostic can tune this.
    At low FPS retain the original heuristic; at sustained high FPS add 1€.
    The reported delay is queue age, NOT the causal filter's motion response.
    """
    def __init__(self,geometry=None):
        self.geometry=validate_geometry(geometry) if geometry else None
        self.configuration=dict(kind=POLICY["version"],**{k:v for k,v in POLICY.items() if k!="version"},stale_seconds=STALE_SECONDS)
        self.reset()

    def reset(self):
        self.t=self.output_timestamp=None;self.value=None
        self.last_emitted_timestamp=None
        self.euro_timestamp=None;self.euro_value=None
        self.delay_ms=0.;self.active_look_ahead=0
        self.active_kind="heuristic";self.intervals=deque(maxlen=POLICY["cadence_intervals"])
        self.heuristic=ReferenceFilter(dict(kind="gazefollower-heuristic-adaptive-v2",look_ahead=1,stale_seconds=STALE_SECONDS))
        self.euro=[original_one_euro()(30.,POLICY["min_cutoff_hz"],POLICY["beta_per_cm"],POLICY["derivative_cutoff_hz"]) for _ in range(2)]

    def set_geometry(self,geometry):
        self.geometry=validate_geometry(geometry) if geometry else None;self.reset()

    def update(self,point,timestamp):
        if not self.geometry or not finite_point(point) or not math.isfinite(timestamp):return None
        if self.t is not None and timestamp<=self.t:return None
        if self.t is not None and timestamp-self.t>STALE_SECONDS:self.reset()
        if self.t is not None:self.intervals.append(timestamp-self.t)
        previous=self.heuristic.update(point,timestamp)
        sizes=[self.geometry["width_cm"],self.geometry["height_cm"]]
        if self.euro_timestamp is None or self.heuristic.output_timestamp>self.euro_timestamp:
            self.euro_timestamp=self.heuristic.output_timestamp
            self.euro_value=[float(f(v*size,self.euro_timestamp)/size) for f,v,size in zip(self.euro,previous,sizes)]
        if len(self.intervals)==self.intervals.maxlen:
            hz=1/statistics.median(self.intervals)
            if self.active_kind=="heuristic" and hz>=POLICY["enter_one_euro_hz"]:self.active_kind="one-euro"
            elif self.active_kind=="one-euro" and hz<POLICY["leave_one_euro_hz"]:self.active_kind="heuristic"
        if self.t is not None and timestamp-self.t>1/POLICY["leave_one_euro_hz"]+1e-9:self.active_kind="heuristic"
        self.t=timestamp
        self.delay_ms=self.heuristic.delay_ms;self.active_look_ahead=self.heuristic.active_look_ahead
        self.output_timestamp=self.heuristic.output_timestamp
        if self.active_kind=="one-euro":
            self.value=self.euro_value
        else:
            self.value=previous
        # A switch to a look-ahead filter must not repeat an older output sample.
        if self.last_emitted_timestamp is not None and self.output_timestamp<=self.last_emitted_timestamp:return None
        self.last_emitted_timestamp=self.output_timestamp
        return self.value.copy()
