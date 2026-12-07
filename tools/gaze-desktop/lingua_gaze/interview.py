"""Interview data recorded before UI frame coalescing. No images or implicit disk IO."""
import csv
import io
import math
import time
from datetime import datetime,timezone

import cv2
import numpy as np

from .common import STALE_SECONDS,finite_point
from .generic import GEOMETRY_KEYS

MAX_SAMPLES=60000
CSV_COLUMNS=("participant_id","scene_id","scene","tracking_mode","mapping","profile_id",*GEOMETRY_KEYS,"timestamp_iso","capture_time_s","elapsed_ms",
    "raw_x","raw_y","filtered_x","filtered_y","normalized_x","normalized_y","region","output_time_s","in_screen","monitor_width","monitor_height",
    "monitor_id","scale","latency_ms","filter_delay_ms","filter_window","filter_kind","filter_policy","posture","eye_width_px","brightness","sharpness")


class Interview:
    def __init__(self):
        self.rows=[];self.scenes=[];self.participant=1
        self.recording=False;self.running_since=None;self.elapsed=0.
        self.previous=None;self.context={}
        self.new_scene("Escena 1",{})

    @property
    def participant_id(self):return f"P{self.participant:03d}"

    @property
    def scene(self):return self.scenes[-1]

    def pause(self,clock=None):
        clock=time.monotonic() if clock is None else clock
        if self.recording:self.elapsed+=max(0.,clock-self.running_since)
        self.recording=False;self.running_since=None;self.previous=None

    def start(self,clock=None):
        if len(self.rows)>=MAX_SAMPLES:raise ValueError("Se alcanzaron 60 000 muestras. Exporta y limpia los registros.")
        if not self.recording:
            self.running_since=time.monotonic() if clock is None else clock
            self.recording=True;self.previous=None

    def duration(self,clock=None):
        clock=time.monotonic() if clock is None else clock
        return self.elapsed+(max(0.,clock-self.running_since) if self.recording else 0.)

    def new_scene(self,name,context,clock=None):
        self.pause(clock)
        if self.scenes and not self.scene["count"] and self.scene["participant_id"]==self.participant_id:
            self.scenes.pop()
        self.context=dict(context)
        self.scenes.append(dict(id=f"S{len(self.scenes)+1:03d}",participant_id=self.participant_id,
            name=str(name).strip()[:100] or "Escena",context=self.context.copy(),count=0,
            heat=np.zeros((108,192),np.float32),valid_seconds=0.))

    def new_participant(self,context,clock=None):
        self.pause(clock);self.participant+=1;self.elapsed=0.
        self.new_scene("Escena 1",context,clock)

    def observe(self,event,context,clock=None):
        if not self.recording:return False
        clock=time.monotonic() if clock is None else clock
        raw=event.get("raw");filtered=event.get("filtered")
        if not event.get("valid") or not finite_point(raw) or not finite_point(filtered):
            self.previous=None;return False
        geometry=("monitor_id","monitor_width","monitor_height","scale")
        if any(self.scene["context"].get(k)!=context.get(k) for k in geometry):
            self.pause(clock);return False
        timestamp=event["capture_timestamp"]
        if not math.isfinite(timestamp) or self.previous is not None and timestamp<=self.previous[0]:
            self.previous=None;return False
        inside=all(0<=v<=1 for v in raw)
        if self.previous is not None:
            last,point=self.previous
            delta=timestamp-last
            if 0<delta<=STALE_SECONDS and all(0<=v<=1 for v in point):
                x=min(191,int(point[0]*192));y=min(107,int(point[1]*108))
                self.scene["heat"][y,x]+=delta;self.scene["valid_seconds"]+=delta
        self.previous=(timestamp,raw.copy())
        w,h=context["monitor_width"],context["monitor_height"]
        quality=event.get("quality") or {}
        row=dict(participant_id=self.participant_id,scene_id=self.scene["id"],scene=self.scene["name"],
            timestamp_iso=datetime.now(timezone.utc).isoformat(),capture_time_s=timestamp,
            elapsed_ms=round(self.duration(clock)*1000,2),raw_x=raw[0]*w,raw_y=raw[1]*h,
            filtered_x=filtered[0]*w,filtered_y=filtered[1]*h,normalized_x=raw[0],normalized_y=raw[1],
            region=f"r{min(2,int(raw[1]*3))+1}c{min(2,int(raw[0]*3))+1}" if inside else "fuera",
            output_time_s=event.get("timestamp",timestamp),
            in_screen=inside,monitor_width=w,monitor_height=h,monitor_id=context.get("monitor_id",""),scale=context.get("scale",1),
            latency_ms=event.get("latency_ms"),filter_delay_ms=event.get("filter_delay_ms",0),
            filter_window=event.get("filter_window",0),filter_kind=event.get("filter_kind","personal"),
            filter_policy=(context.get("generic_filter_policy") or {}).get("version","personal"),posture=event.get("posture","unavailable"))
        row.update({key:quality.get(key) for key in ("eye_width_px","brightness","sharpness")})
        row.update(tracking_mode=context.get("tracking_mode","unspecified"),mapping=context.get("mapping"),profile_id=context.get("profile_id"))
        row.update({key:(context.get("geometry") or {}).get(key) for key in GEOMETRY_KEYS})
        self.rows.append(row);self.scene["count"]+=1
        if len(self.rows)>=MAX_SAMPLES:self.pause(clock)
        return True

    def clear(self):
        if self.recording:raise ValueError("Detén el registro antes de limpiar.")
        self.rows=[];self.scenes=[];self.elapsed=0.;self.previous=None
        self.new_scene("Escena 1",self.context)

    def scene_for(self,scene_id):
        scene=next((s for s in self.scenes if s["id"]==scene_id),None)
        if scene is None:raise ValueError("Escena desconocida.")
        return scene

    def snapshot(self,clock=None):
        return dict(recording=self.recording,participant_id=self.participant_id,scene_id=self.scene["id"],
            scene=self.scene["name"],samples=len(self.rows),duration_ms=round(self.duration(clock)*1000),
            limit=MAX_SAMPLES,scenes=[dict(id=s["id"],participant_id=s["participant_id"],name=s["name"],
                samples=s["count"],valid_seconds=round(s["valid_seconds"],3),context=s["context"].copy()) for s in self.scenes])

    def csv(self):
        stream=io.StringIO(newline="");writer=csv.DictWriter(stream,fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in self.rows:
            # Spreadsheet formula injection protection applies to user scene labels.
            safe=dict(row)
            if safe["scene"].startswith(("=","+","-","@")):safe["scene"]="'"+safe["scene"]
            writer.writerow(safe)
        return "\ufeff"+stream.getvalue()

    def heat_png(self,scene_id,full=False):
        scene=self.scene_for(scene_id)
        heat=cv2.GaussianBlur(scene["heat"],(0,0),3.)
        maximum=float(heat.max())
        values=np.clip(heat/maximum if maximum else heat,0,1)
        colors=cv2.applyColorMap((values*255).astype(np.uint8),cv2.COLORMAP_TURBO)
        rgba=cv2.cvtColor(colors,cv2.COLOR_BGR2BGRA)
        rgba[:,:,3]=(np.sqrt(values)*160).astype(np.uint8)
        if full:
            context=scene["context"]
            w,h=context.get("monitor_width",1920),context.get("monitor_height",1080)
            if not 0<w<=8192 or not 0<h<=8192:raise ValueError("Dimensiones del mapa inválidas.")
            rgba=cv2.resize(rgba,(w,h),interpolation=cv2.INTER_LINEAR)
            mode={"generic":"SIN CALIBRAR","personal":"PERFIL VERIFICADO","preview":"VISTA PREVIA"}.get(context.get("tracking_mode"),"MODO NO ESPECIFICADO")
            caption=f"{scene['participant_id']} {scene['id']} | {mode} | {scene['valid_seconds']:.1f} s"
            scale=max(.3,min(.65,w/1800))
            text_width,text_height=cv2.getTextSize(caption,cv2.FONT_HERSHEY_SIMPLEX,scale,1)[0]
            cv2.rectangle(rgba,(12,12),(min(w-1,24+text_width),32+text_height),(30,45,35,235),-1)
            cv2.putText(rgba,caption,(18,24+text_height),cv2.FONT_HERSHEY_SIMPLEX,scale,(255,255,255,255),1,cv2.LINE_AA)
        ok,encoded=cv2.imencode(".png",rgba)
        if not ok:raise ValueError("No se pudo crear el mapa.")
        return encoded.tobytes()
