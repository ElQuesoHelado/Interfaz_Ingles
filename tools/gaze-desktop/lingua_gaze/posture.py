"""Advisory 2D geometry, separate from gaze estimation and validation."""
import math
import statistics


def extract(points,width):
    if width<=0:return None
    try:
        left,right,nose,chin=[points[i][:2] for i in (33,263,1,152)]
        dx,dy=right[0]-left[0],right[1]-left[1]
        span=math.hypot(dx,dy)
        if span<10:return None
        x,y=(left[0]+right[0])/2,(left[1]+right[1])/2
        def relative(p):return ((p[0]-x)*dx+(p[1]-y)*dy)/(span*span),((p[1]-y)*dx-(p[0]-x)*dy)/(span*span)
        n,c=relative(nose),relative(chin)
        values=[x/width,y/width,span/width,math.atan2(dy,dx),.75*n[0]+.25*c[0],.75*n[1]+.25*c[1]]
        return values if all(math.isfinite(v) for v in values) else None
    except (IndexError,TypeError,ValueError):return None


class Posture:
    def __init__(self):self.reference=None;self.pending=[]

    def begin(self):self.pending=[]

    def learn(self,pose):
        if not self.valid(pose):return
        self.pending.append(pose)
        if len(self.pending)>9:self.pending.pop(0)

    def commit(self):
        if len(self.pending)>=5:self.reference=[statistics.median(v) for v in zip(*self.pending)]
        self.pending=[]

    def status(self,pose):
        if not self.valid(pose) or not self.valid(self.reference):return "unavailable"
        r=self.reference
        shift=math.hypot(pose[0]-r[0],pose[1]-r[1])/r[2]
        scale=abs(pose[2]/r[2]-1)
        roll=abs(math.atan2(math.sin(pose[3]-r[3]),math.cos(pose[3]-r[3])))
        for name,change,limit in (("shift",shift,.35),("distance",scale,.20),("tilt",roll,.22),
                                 ("turn",abs(pose[4]-r[4]),.14),("pitch",abs(pose[5]-r[5]),.16)):
            if change>limit:return name
        return "stable"

    @staticmethod
    def valid(pose):
        try:return len(pose)==6 and all(math.isfinite(v) for v in pose) and pose[2]>0
        except (TypeError,ValueError):return False
