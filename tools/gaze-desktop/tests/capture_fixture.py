"""Numerical protocol fixture, not a webcam simulation or accuracy measurement."""
import numpy as np
from lingua_gaze.session import Routine


def training_fixture(seed=91, noise=.002):
    rng=np.random.default_rng(seed)
    routine=Routine('calibrate',100.)
    clock=100.
    previous=np.array([.5,.5])
    while routine.phase=='train':
        target=np.array(routine.points[routine.index])
        routine.acknowledge(routine.token,clock+.1)
        for i in range(80):
            timestamp=clock+i/15
            position=previous+(target-previous)*min(1,i/5)
            projected=position*[3.,-2.]+[.2,.7]+rng.normal(0,noise,2)
            sample=dict(timestamp=timestamp,projection=projected,latency_ms=50.,quality={},timings={},fps=15.,preview='excluded-image')
            outcome=routine.consume(None if i==17 else sample,timestamp,observation=sample)
            if outcome:
                break
        if outcome not in ('next','fit'):
            raise AssertionError('Training fixture did not finish')
        clock=timestamp+.1
        previous=target
    return routine
