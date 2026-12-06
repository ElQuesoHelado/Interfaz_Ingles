"""Load pinned upstream components without executing GazeFollower's root import.

v1.0.1's root defines default constructor arguments which open a camera and
create a calibration directory on import. Only package discovery is adapted:
every algorithm submodule is loaded byte-for-byte from the recorded source.
"""
import hashlib
import importlib
import json
import logging
import os
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT / "vendor/gazefollower/reference-v1.0.1"
WEIGHTS = ROOT / "vendor/gazefollower/base.mnn"
PACKAGE = "lingua_gazefollower_reference"


def verify_reference():
    manifest = json.loads((REFERENCE / "manifest.json").read_text())
    for name, digest in manifest["files"].items():
        if hashlib.sha256((REFERENCE / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Los componentes oficiales de GazeFollower no coinciden con la revisión fijada.")
    weight = json.loads((ROOT / "vendor/gazefollower/manifest.json").read_text())
    if hashlib.sha256(WEIGHTS.read_bytes()).hexdigest() != weight["sha256"]:
        raise ValueError("Pesos públicos de GazeFollower inválidos.")
    return hashlib.sha256(json.dumps([manifest, weight], sort_keys=True).encode()).hexdigest()


def component(module, name):
    if PACKAGE not in sys.modules:
        package = types.ModuleType(PACKAGE)
        package.__path__ = [str(REFERENCE / "gazefollower")]
        package.__package__ = PACKAGE
        sys.modules[PACKAGE] = package
        # misc imports Recorder, whose dialog is harmless to define but whose
        # package initializer imports CalibrationUI back into calibration.
        # Discover UI submodules without executing that unrelated initializer.
        ui = types.ModuleType(f"{PACKAGE}.ui")
        ui.__path__ = [str(REFERENCE / "gazefollower/ui")]
        ui.__package__ = ui.__name__
        sys.modules[ui.__name__] = ui
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        # Use the upstream logging facade without its default file creation.
        log = importlib.import_module(f"{PACKAGE}.logger").Log
        log.instance = log()
        log.instance.logger = logging.getLogger("lingua.gazefollower")
        log.instance.logger.addHandler(logging.NullHandler())
    return getattr(importlib.import_module(f"{PACKAGE}.{module}"), name)
