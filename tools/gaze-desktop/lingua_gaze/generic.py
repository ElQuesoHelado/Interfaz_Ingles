"""Device geometry for the pretrained MGazeNet output, not a personal fit.

Standard-library only at import time: GTK's system Python also reads settings.
The coordinate conversion is upstream's unchanged cm2px implementation.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

PROCESSING="gazefollower-generic-cm-v1"
GEOMETRY_KEYS=("width_cm","height_cm","camera_x_cm","camera_y_cm")
MODE_LABELS={"generic":"Sin calibrar","personal":"Perfil verificado","preview":"Vista previa sin verificar","pending":"Pendiente de ajuste"}


def validate_geometry(value):
    if not isinstance(value,dict):raise ValueError("Configura el tamaño físico de la pantalla.")
    try:
        geometry={k:float(value[k]) for k in GEOMETRY_KEYS}
    except (KeyError,TypeError,ValueError) as exc:raise ValueError("Geometría del equipo incompleta.") from exc
    if not all(math.isfinite(v) for v in geometry.values()) or min(geometry[k] for k in ("width_cm","height_cm"))<=0:
        raise ValueError("Las dimensiones deben ser positivas y la posición de cámara finita.")
    return geometry


def display_geometry(width_mm,height_mm,pixels,*,diagonal=None,offset_x=0.,above_top=.68):
    w,h=pixels
    if not all(math.isfinite(v) and v>0 for v in (w,h)):raise ValueError("Pantalla sin dimensiones válidas.")
    if diagonal is not None:
        if not math.isfinite(diagonal) or not 5<=diagonal<=100:raise ValueError("Usa una diagonal de 5 a 100 pulgadas.")
        ratio=math.hypot(w,h);width,height=diagonal*2.54*w/ratio,diagonal*2.54*h/ratio
    else:
        if min(width_mm,height_mm)<=0 or not all(math.isfinite(v) for v in (width_mm,height_mm)):
            raise ValueError("No se detectó el tamaño físico. Elige 14″, 15,6″ o una diagonal personalizada.")
        width,height=width_mm/10,height_mm/10
        if not 5<=math.hypot(width,height)/2.54<=100 or abs(width/height/(w/h)-1)>.20:
            raise ValueError("El tamaño informado por la pantalla no es coherente. Configura su diagonal.")
    return validate_geometry(dict(width_cm=width,height_cm=height,camera_x_cm=width/2+offset_x,camera_y_cm=-above_top))


def measured_geometry(width_cm,height_cm,pixels,*,offset_x=0.,above_top=.68):
    """Physical active display, excluding bezel; no gaze targets involved."""
    geometry=validate_geometry(dict(width_cm=width_cm,height_cm=height_cm,
        camera_x_cm=width_cm/2+offset_x,camera_y_cm=-above_top))
    # Reuse the hardware-size sanity checks, including the display aspect ratio.
    display_geometry(width_cm*10,height_cm*10,pixels)
    return geometry


def predict(appearance,geometry,pixels):
    from .reference_loader import component
    geometry=validate_geometry(geometry)
    if len(appearance)!=258 or not all(math.isfinite(v) for v in appearance):
        raise ValueError("Faltan las características originales de MGazeNet.")
    width,height=pixels
    if min(width,height)<=0:raise ValueError("Pantalla inválida.")
    point=component("misc","cm2px")(appearance[:2],
        (geometry["camera_x_cm"],geometry["camera_y_cm"]),
        (geometry["width_cm"],geometry["height_cm"]),(width,height))
    return [float(point[0]/width),float(point[1]/height)]


class DeviceSettings:
    def __init__(self,path=None):
        self.path=Path(path) if path else Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local/share"))/"lingua-gaze/devices.json"

    @staticmethod
    def key(camera_id,monitor_id):
        return hashlib.sha256(json.dumps([camera_id,monitor_id]).encode()).hexdigest()

    def read(self):
        try:
            if self.path.stat().st_size>1_000_000:return {}
            data=json.loads(self.path.read_text())
            return data["devices"] if isinstance(data,dict) and data.get("schema")==1 and isinstance(data.get("devices"),dict) else {}
        except (OSError,ValueError,KeyError,TypeError):return {}

    def load(self,camera_id,monitor_id):
        try:return validate_geometry(self.read().get(self.key(camera_id,monitor_id)))
        except ValueError:return None

    def save(self,camera_id,monitor_id,geometry):
        geometry=validate_geometry(geometry)
        devices=self.read();devices[self.key(camera_id,monitor_id)]=geometry
        self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        fd,name=tempfile.mkstemp(prefix="devices-",suffix=".tmp",dir=self.path.parent)
        try:
            with os.fdopen(fd,"w") as file:json.dump(dict(schema=1,devices=devices),file,allow_nan=False)
            os.replace(name,self.path)
        finally:
            Path(name).unlink(missing_ok=True)
