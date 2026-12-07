#!/usr/bin/env python3
"""Deterministic filter audit; synthetic coordinates only, never a webcam."""
import argparse
import json
from pathlib import Path
import random

import numpy as np

from lingua_gaze.generic import display_geometry
from lingua_gaze.generic_filter import GenericFilter,POLICY
from lingua_gaze.reference_backend import ReferenceFilter


def previous_filter():
    return ReferenceFilter(dict(kind="gazefollower-heuristic-adaptive-v2",look_ahead=1,stale_seconds=.35))


def audit():
    geometry=display_geometry(0,0,(1920,1080),diagonal=15.6)
    size=np.array([1920,1080]);physical=np.array([geometry["width_cm"],geometry["height_cm"]])
    noise=[];responses=[];spikes=[]
    for hz in (8,15,25,30,60):
        outputs=[[],[],[]];rng=random.Random(65)
        current=GenericFilter(geometry);old=previous_filter()
        for i in range(900):
            point=(np.array([.5,.5])+np.array([rng.gauss(0,.5),rng.gauss(0,.5)])/physical).tolist()
            t=1+i/hz;prior=old.update(point,t);value=current.update(point,t)
            if i>=180 and value is not None:
                for rows,item in zip(outputs,(point,prior,value)):rows.append(item)
        def jitter(rows):
            points=np.array(rows)*size
            return float(np.percentile(np.linalg.norm(points-np.median(points,axis=0),axis=1),90))
        a,b,c=map(jitter,outputs)
        noise.append(dict(hz=hz,raw_p90_px=a,previous_p90_px=b,current_p90_px=c,ratio_to_previous=c/b,filter=current.active_kind))
        for axis in (0,1):
            for pixels in (25,50,75,150,250):
                for sign in (-1,1):
                    current=GenericFilter(geometry);t=1.
                    start=np.array([.5,.5]);end=start.copy();end[axis]+=sign*pixels/size[axis]
                    for i in range(90):t+=1/hz;current.update(start.tolist(),t)
                    changed=t+1/hz;response=None
                    for i in range(90):
                        t+=1/hz;value=current.update(end.tolist(),t)
                        if value is not None and np.linalg.norm((np.array(value)-end)*size)<=pixels*.1+1e-7:
                            response=(t-changed)*1000;break
                    responses.append(dict(hz=hz,axis=axis,pixels=sign*pixels,response_ms=response))
        current=GenericFilter(geometry);t=1.
        for i in range(90):t+=1/hz;current.update([.5,.5],t)
        excursion=[]
        for point in ([1.8,-.8],*[ [.5,.5] for _ in range(12) ]):
            t+=1/hz;value=current.update(point,t)
            if value is not None:excursion.append(float(np.linalg.norm((np.array(value)-.5)*size)))
        spikes.append(dict(hz=hz,max_isolated_spike_px=max(excursion)))
    return dict(synthetic_only=True,human_accuracy_measured=False,policy=POLICY,
        screen=dict(pixels=size.tolist(),geometry=geometry),noise_cm_std=.5,
        noise=noise,response_cases=responses,max_response_ms=max(r["response_ms"] for r in responses),
        isolated_spikes=spikes,
        note="Cola de cuadros y respuesta al movimiento son métricas distintas. No demuestra precisión humana ni corrección del sesgo espacial.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--output",type=Path)
    args=parser.parse_args();result=audit();encoded=json.dumps(result,indent=2,allow_nan=False)+"\n"
    if args.output:args.output.write_text(encoded)
    print(json.dumps(dict(synthetic_only=True,max_response_ms=result["max_response_ms"],noise=result["noise"],isolated_spikes=result["isolated_spikes"]),indent=2))
