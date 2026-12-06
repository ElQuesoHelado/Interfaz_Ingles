# Prueba independiente de JEO Webcam3DTracker

Clon del [proyecto original](https://github.com/JEOresearch/EyeTracker/tree/main/Webcam3DTracker),
de Jason Orlosky / JEOresearch, MIT. Revisión y hash en `upstream.json`.
Se utiliza el algoritmo original; esta prueba no sustituye ni integra el motor de Lingua IA.

## Ejecutar

Desde la raíz de este trabajo:

```bash
bash tools/jeo-webcam3d/run.sh
```

Abre las ventanas **Integrated Eye Tracking** y, después de calibrar,
**Head/Eye Debug**. La webcam se activa al ejecutar este comando.
Primero cierra o detén la cámara del tracker de Lingua y del navegador para
evitar que compitan por el mismo dispositivo.

Seleccionar otra cámara y solicitar 1080p:

```bash
bash tools/jeo-webcam3d/run.sh --camera /dev/video2 --width 1920 --height 1080
```

`/dev/video2` es un ejemplo: utiliza el nodo real de tu cámara externa. También
se admite `--camera 0`, `--camera 2` o una ruta estable `/dev/v4l/by-id/...`.
La terminal muestra la resolución recibida; puede diferir de la solicitada.
Por defecto solicita 1280×720 y usa una referencia de pantalla 1920×1080.
Esta última se cambia con `--screen-width` y `--screen-height`.

## Calibrar y probar

Haz clic en una ventana del tracker para que reciba el teclado. Usa las letras
en minúsculas, sin Shift; ya no se leen atajos globales.

1. Con el rostro visible, mira el **centro de la pantalla física** y pulsa **c**.
   Fija las esferas oculares y crea el monitor virtual del prototipo. No mires
   el centro de la ventana de webcam si está en otro lugar.
2. Espera a que aparezca la vista 3D. Manteniendo la mirada en el centro de la
   pantalla, pulsa **s** para centrar también las coordenadas numéricas.
   Esta tecla está en el código original, aunque no figura en su README.
3. Mira distintos lugares y observa el punto de intersección sobre el monitor
   virtual en **Head/Eye Debug**. **x** coloca una marca en esa vista.
4. **j/l** rota la vista 3D horizontalmente; **i/k**, verticalmente;
   **[ / ]** cambia el zoom y **r** restablece esa vista. No cambia tu calibración.
5. **q**, **Esc**, cerrar la ventana principal o **Ctrl+C** en la terminal
   termina la prueba y libera la webcam. Para calibrar de nuevo, reinicia.

No mueve el cursor del escritorio ni coloca un overlay sobre otras aplicaciones.
El punto se ve dentro del monitor virtual de la ventana 3D. El control **F7**
del prototipo se deshabilitó en esta adaptación para Wayland.

## Ubicación e instalación

- Código original, sin modificar: `.runtime/EyeTracker/Webcam3DTracker/MonitorTracking.py`.
- Adaptación generada, para inspeccionar: `.runtime/MonitorTracking_linux.py`.
- Entorno independiente: `.venv`; no reutiliza las dependencias del tracker ETH-XGaze.
- Dependencias fijadas: `requirements.lock`, Python 3.11 y MediaPipe **0.10.21**,
  porque este prototipo usa `mp.solutions.face_mesh`.

Para preparar otra copia o recuperar las dependencias:

```bash
bash tools/jeo-webcam3d/setup.sh
```

El instalador puede reutilizar el intérprete Python 3.11.14 ya descargado en
este trabajo; si falta, descarga uno local. Los paquetes se instalan siempre
en el entorno propio de esta prueba. No requiere sudo. Las ventanas usan
OpenCV/Qt mediante XWayland, disponible en la sesión Niri actual y habitual en KDE.

El clon es superficial y contiene la carpeta Webcam3DTracker y archivos raíz.
Se conserva su `.git`, revisión y licencia originales. No se hacen cambios ni
commits en él; clon, entorno y adaptación generada quedan ignorados por el Git
del trabajo principal. Para abrir el código original desde el editor, usa la ruta anterior.

## Cambios de compatibilidad y límites

`launch.py` comprueba el hash del original y genera una copia con ajustes
explícitos: cámara/resolución configurables, tamaño de referencia 1080p,
teclas locales, control del ratón desactivado, salida limpia y eliminación de
la escritura automática de coordenadas en una ruta Windows inexistente.
La ayuda de F7 indica que está deshabilitado. No se guardan imágenes, vídeo ni
coordenadas de esta ejecución.

Se conservan los cálculos del original: pose, iris, centros de esferas, radio,
ganancias, suavizado, proyección, recorte a bordes y dimensiones asumidas del
monitor virtual (60×40 cm, a 50 cm). **Estas dimensiones no se ajustan
automáticamente a tu portátil**. Se trata de una comparación con el prototipo,
no de una medición equivalente a los nueve puntos de Lingua IA.

La adaptación verifica mediante AST que las funciones originales no cambiaron,
exceptuando la escritura desactivada y el texto de ayuda declarado. Las teclas
actúan con la ventana enfocada, sin permisos para leer el teclado global.
C7.5: modo visible sin control del ratón. C8.8: salidas y liberación de cámara.

Comprobaciones sin abrir la webcam:

```bash
bash tools/jeo-webcam3d/run.sh --check
bash tools/jeo-webcam3d/run.sh --check-ui
```

`--check` verifica el original y carga FaceMesh; `--check-ui` además muestra
una ventana de prueba durante dos segundos. No miden precisión humana ni
ejecutan la calibración con una persona.

Preparación verificada el 29/11/2026: instalación completa, hash y funciones
originales, carga real de FaceMesh y ventana OpenCV/XWayland en Niri. La webcam
permaneció apagada. El clon original mantiene su árbol de trabajo limpio.
