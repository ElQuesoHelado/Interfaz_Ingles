"""Clear only MNN's unused ELF executable-stack flag on modern glibc.

Equivalent header change to patchelf --clear-execstack (ELF64 little-endian).
Does not relax system loader protections. Replaces a copy to leave uv's cache
and other environments untouched. No machine code or model weights change.
"""
from pathlib import Path
import os
import struct
import sysconfig

for path in Path(sysconfig.get_paths()["platlib"]).glob("_mnncengine*.so"):
    data = bytearray(path.read_bytes())
    if data[:6] != b"\x7fELF\x02\x01":
        raise SystemExit("MNN no es un ELF64 little-endian compatible con este ajuste.")
    offset = struct.unpack_from("<Q", data, 32)[0]
    size, count = struct.unpack_from("<HH", data, 54)
    changed = False
    for i in range(count):
        start = offset + i * size
        kind, flags = struct.unpack_from("<II", data, start)
        if kind == 0x6474E551 and flags & 1:  # PT_GNU_STACK / PF_X
            struct.pack_into("<I", data, start + 4, flags & ~1)
            changed = True
    if changed:
        temp = path.with_suffix(".patched")
        temp.write_bytes(data)
        os.chmod(temp, path.stat().st_mode)
        temp.replace(path)
        print("MNN: corregida marca GNU_STACK del wheel; pila no ejecutable.")
