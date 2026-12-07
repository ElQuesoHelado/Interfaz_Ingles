# Comparación aislada: Screen Eye Tracking de PINTO

Alternativa experimental; **no sustituye el tracker local** ni modifica HTA,
perfiles, registros o la web. Código original MIT, revisión y hashes oficiales
de los dos modelos ONNX en `manifest.json`. El clon, modelos y dependencias
quedan ignorados en `.runtime/`. Se conservan su licencia y avisos originales.

```bash
bash tools/pinto-screen-eye-tracking/setup.sh
bash tools/pinto-screen-eye-tracking/run.sh --check
bash tools/pinto-screen-eye-tracking/run.sh --diagonal 15.6
# Para el otro portátil:
bash tools/pinto-screen-eye-tracking/run.sh --diagonal 14
```

`setup.sh` instala y comprueba sin abrir la webcam. **`run.sh --diagonal ...`
sí inicia la cámara**, por acción explícita. Usa cámara 0, monitor 0, captura
720p y FOV horizontal supuesto de 90°. Se pueden indicar `--camera`, `--screen`
y `--camera-fov` reales. Cierra el tracker Lingua antes de iniciar este.
No se habilita control del ratón, clic por boca ni API externa. El runtime
ONNX Web intenta WebGPU y dispone de fallback WASM; no requiere CUDA ni Python
para inferencia. El overlay Electron usa XWayland; su colocación/transparencia
en Niri/KDE aún requieren comprobación manual. Node.js 22.12 o posterior.

Cada inicio usa un archivo de calibración nuevo, inexistente: no reutiliza
perfiles ni inicia objetivos de ajuste. No pasar `--calibrate` al comparar el
modo por defecto. Cualquier calibración iniciada desde la aplicación original
debe considerarse otra condición, no tracking sin calibrar.

## Qué hace y qué no demuestra

RetinaFace detecta cara y ojos; otro modelo predice mallas oculares 3D y
orientación de cada ojo. `ScreenProjector` proyecta ambas orientaciones hacia
el plano de pantalla. Conservamos esos algoritmos intactos.

Hay supuestos importantes: cabeza de 16 cm de ancho, relación cara/cabeza
1,545, FOV 90°, cámara centrada en el borde y peso vertical de posición 0,25.
El código original **recorta las coordenadas a [0,1] antes de mostrarlas**;
un marcador dentro de la pantalla no demuestra que acierte. No copiar esa
restricción a Lingua ni comparar cobertura contando esos puntos como aciertos.
La cámara sobre el marco no se representa igual que la geometría en cm de
Lingua. La recomendación del autor incluye calibración de cinco puntos.

Para comparar precisión hay que usar los mismos nueve objetivos independientes,
cámara, pantalla, persona, postura y resolución; medir error y dispersión, además
de FPS. Mantener desactivada cualquier calibración en ambos modos genéricos.
Esta preparación verifica código, modelos y pruebas originales; **no es una
comparación de precisión humana ni acredita que este motor sea superior**.

Comprobado en este equipo: build y typecheck, 35 pruebas originales, hashes y
carga/inferencia de ambos ONNX en WASM con tensores nulos, sin cámara. Puedes
repetir esta última comprobación mediante `node tools/pinto-screen-eye-tracking/check_models.cjs`.
Las salidas fueron `[0,17]` (ninguna cara) y `[1,962,3]` (malla ocular);
no representan una observación de una persona ni una medida de rendimiento en vivo.

Fuentes: [repositorio original](https://github.com/PINTO0309/screen-eye-tracking),
[modelos](https://github.com/PINTO0309/screen-eye-tracking/releases/tag/onnx).
