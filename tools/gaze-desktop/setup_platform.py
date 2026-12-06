"""Rootless Arch/CachyOS layer-shell dependency, checked against pacman's DB.

Only extracts library/typelib files under this application's .runtime directory.
Other distributions can use their native GTK4 layer-shell package instead.
"""
import ctypes.util
import hashlib
import json
import shutil
import subprocess
import tarfile
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEST = HERE / ".runtime/platform"
if ctypes.util.find_library("gtk4-layer-shell"):
    print("layer-shell disponible en el sistema.")
    raise SystemExit(0)
if (DEST / "usr/lib/libgtk4-layer-shell.so.0").exists():
    print("layer-shell disponible en el entorno local.")
    raise SystemExit(0)
if not shutil.which("pacman"):
    print("Instala gtk4-layer-shell y su typelib mediante los paquetes de tu distribución.")
    raise SystemExit(1)

url = subprocess.check_output(["pacman", "-Sp", "--print-format", "%l", "gtk4-layer-shell"], text=True).strip().splitlines()[-1]
filename = Path(urllib.parse.urlparse(url).path).name
expected = None
for database in Path("/var/lib/pacman/sync").glob("*.db"):
    with tarfile.open(database) as archive:
        for member in archive:
            if not member.name.startswith("gtk4-layer-shell-") or not member.name.endswith("/desc"):
                continue
            fields = archive.extractfile(member).read().decode().split("\n\n")
            fields = {parts[0]: parts[1:] for field in fields if len(parts := field.splitlines()) >= 2}
            if fields.get("%FILENAME%", [None])[0] == filename:
                expected = fields["%SHA256SUM%"][0]
                break
    if expected:
        break
if not expected:
    raise SystemExit("No se encontró el SHA-256 del paquete en la base de datos de pacman.")
print("Descargando layer-shell en el entorno local (sin sudo)…")
DEST.mkdir(parents=True, exist_ok=True)
package = DEST / filename
with urllib.request.urlopen(url, timeout=120) as response:
    data = response.read(2_000_000)
if hashlib.sha256(data).hexdigest() != expected:
    raise SystemExit("El paquete layer-shell no coincide con el SHA-256 del repositorio.")
package.write_bytes(data)
# Only the exact library/typelib subtree is extracted, never system paths.
subprocess.run(["tar", "--zstd", "-xf", str(package), "-C", str(DEST), "usr/lib"], check=True)
(DEST / "source.json").write_text(json.dumps(dict(url=url, sha256=expected), indent=2))
print("layer-shell listo en .runtime/platform; el sistema no se modificó.")
