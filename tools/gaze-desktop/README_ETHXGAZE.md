# Archivo técnico · ETH-XGaze (motor alternativo)

Este documento conserva la implementación anterior. Para el motor predeterminado y los comandos vigentes, consultar [README.md](README.md).

# Seguimiento local de mirada · Lingua IA

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Motor CPU ETH-XGaze ResNet18, interfaz GTK4 y overlay transparente a clics para
Linux Niri y KDE/Wayland. La página continúa en GitHub Pages; no necesita servidor
local ni conexión entre la página y el tracker. El seguimiento no modifica el HTA.

## Instalar o actualizar

Cierra la ventana anterior antes de actualizar; una instancia abierta conserva
el código que cargó al iniciar. Desde la raíz del repositorio:

```bash
bash tools/gaze-desktop/setup.sh --backend ethxgaze
bash tools/gaze-desktop/run.sh --backend ethxgaze
```

**El paso de MGazeNet a ETH-XGaze requiere ejecutar setup.sh**. Si ya utilizabas
ETH-XGaze, la personalización del filtro solo requiere reiniciar la aplicación.
El instalador prepara PyTorch CPU, MediaPipe Tasks y las dependencias fijadas
en requirements.lock dentro de .venv, usando CPython 3.11.14 de .runtime.
No requiere CUDA, NVIDIA, sudo ni sustituir Python del sistema. Los pesos y el
detector están en vendor/ethxgaze; el instalador verifica sus hashes y recupera
los activos ausentes durante la instalación. La ejecución posterior es local,
sin descargas del modelo ni envío de imágenes.

GTK4, PyGObject, Cairo y gtk4-layer-shell usan Python del sistema. En Arch/CachyOS
setup_platform.py extrae layer-shell solo en .runtime/platform, verificándolo
contra la base local de pacman. En otras distribuciones el diagnóstico informa
los paquetes necesarios. Requiere Wayland y layer-shell; GNOME y X11 no son
compatibles con esta capa. NVIDIA e Intel utilizan la misma ruta CPU.

## Utilizarlo con GitHub Pages

1. Abre la página y deja desactivado el seguimiento experimental del navegador.
2. Ejecuta run.sh, elige cámara, resolución y pantalla y pulsa **Activar cámara**.
   Abrir el programa no activa la cámara. Comprueba el tamaño nativo de los ojos,
   iluminación, nitidez, resolución recibida, fps y tiempo de cálculo.
3. Escribe un alias y pulsa **Calibrar**. Conserva la rutina existente: **16 puntos
   de ajuste + 9 de comprobación**, aproximadamente 60–90 segundos. Mira cada
   círculo sin hacer clic. No se añaden rondas ni ejercicios de cabeza.
4. El marcador automático aparece únicamente si supera la comprobación. El informe
   distingue error original, filtrado, dispersión y desplazamiento. Un fallo no
   reemplaza perfiles aprobados. **Vista previa sin verificar** permite observar
   el resultado fallido con un rótulo persistente, sin aprobarlo ni guardarlo.
5. Para reutilizar un perfil de esta versión, selecciona el de la persona y pulsa
   **Verificar perfil guardado**: cinco puntos antes de habilitar el marcador.
6. **Esc** o **Cancelar** interrumpe la rutina y recupera el estado anterior.
   **Pausar** conserva la cámara; **Detener cámara** o cerrar libera la captura.
   Punto, estela y ocultar overlay afectan solo a la visualización.
7. **Exportar diagnóstico numérico…** guarda el último intento, también si falló
   o se canceló. No incluye imágenes ni vídeo. Expórtalo antes de cerrar: permanece
   en memoria al detener la cámara, pero no se guarda automáticamente.

Los perfiles del motor MGazeNet anterior permanecen en disco, pero no se
reutilizan con ETH-XGaze. Los perfiles ETH-XGaze anteriores (esquema 2) siguen
siendo verificables con sus cinco puntos y **su filtro original**. Para obtener
un filtro personal, utiliza la calibración habitual de 16 + 9 puntos.

Si ya tenías instalado ETH-XGaze, esta mejora no añade dependencias: cierra la
ventana anterior y vuelve a iniciar run.sh. El panel indicará «Filtro personal»
o «Filtro original conservado».
El halo es decorativo: no representa un intervalo de precisión ni certifica atención.

### Probar el filtro con un diagnóstico existente

Activa la misma cámara, resolución y pantalla y pulsa **Recuperar diagnóstico
para vista previa…**. Selecciona el JSON completo de esa misma persona. El motor
recalcula el ajuste y el filtro usando exclusivamente sus 16 objetivos de
entrenamiento; no repite la calibración. Después activa **Vista previa sin
verificar** para observarlo sobre la página. No se activa automáticamente.
La recuperación comprueba cámara, resolución, pantalla, escala y huella del motor.
Si hay un seguimiento ya verificado, detén y reactiva la cámara primero.

El informe identifica una **reproducción del JSON**, no una comprobación en vivo.
Aunque sus números cumplieran los criterios, esta vía no aprueba ni guarda un
perfil. Exportar conserva el diagnóstico original. Cancelar la selección de
archivo no cambia el ajuste; una importación incompatible conserva el anterior.

## Procesamiento vigente

Identificador: `ethxgaze-resnet18-ray-v1`; perfil JSON esquema 4; diagnóstico esquema 5.
Política de ajuste `ray-centroid-huber-stability-v2`; selección de filtro `training-oof-fixation-v2`.

- OpenCV/V4L2 drena la captura en un hilo y entrega la imagen más reciente. No
  acumula una cola de imágenes. La resolución recibida determina los parámetros
  nominales; un cambio posterior detiene la captura para evitar mezclar ajustes.
- Se conserva sin modificaciones el código de ptgaze fijado en
  vendor/ptgaze/manifest.json. FaceLandmarker aporta 468 puntos 2D; solvePnP estima
  la pose con la cara canónica de la referencia. No se trata la profundidad
  relativa de MediaPipe como distancia métrica.
- La normalización de perspectiva utiliza la cámara virtual de la referencia:
  focal 960, imagen 224×224 y distancia nominal 0,6. El adaptador entrega BGR;
  ptgaze convierte a RGB y aplica la normalización ImageNet exactamente una vez.
  ResNet18 predice pitch/yaw; la rotación de normalización devuelve el rayo al
  sistema de la cámara. No hay un estimador geométrico alternativo silencioso.
- Como las webcams no traen intrínsecos medidos, se usa la aproximación de ptgaze:
  fx=fy=ancho recibido, centro en la mitad y distorsión cero. **No es calibración
  óptica real** y puede limitar la precisión con lentes de gran angular. Se
  registra esta aproximación en el contexto y el diagnóstico; no se añade una
  calibración con tablero ni se afirma conocer la geometría física del monitor.
- El rayo se intersecta con el plano de referencia z=0 de la cámara. Sus dos
  coordenadas alimentan un mapeo personal a pantalla. Este plano es una referencia
  matemática, no una medición de la posición exacta del panel.
- Cada objetivo contribuye **una mediana 2D**, independientemente del número de
  fotogramas. Se ajustan solo dos opciones robustas regularizadas: afín y cuadrática,
  con Huber y regularización 0,001. Leave-one-target-out usa exclusivamente los
  16 objetivos iniciales. Se elige cuadrática solo si reduce al menos 15 % la
  puntuación mediana de error + 0,5×P90 de error + 0,5×P90 de dispersión.
  Los errores y la dispersión se calculan con **todas las muestras del objetivo
  excluido**, no solo su centro. El escalado se aprende dentro de cada fold.
- Los nueve puntos finales no se usan para entrenar, elegir modelo ni ajustar
  parámetros. Los umbrales siguen siendo los mismos. No se aprueba un perfil por
  producir una trayectoria visualmente suave.
- Se conserva un único filtro de salida versionado, continuo durante espera y
  transiciones. No recibe posiciones de objetivos, no se reinicia por punto,
  no pega el marcador a elementos ni recorta coordenadas a los bordes.
- El filtro se elige con las predicciones fuera de muestra de esos 16 objetivos,
  conservando la secuencia cronológica, transiciones y cuadros descartados.
  No se reinicia entre puntos ni recibe posiciones de objetivos. Se comparan
  cortes mínimos {0,5; 0,8; 1,2; 1,5} Hz y beta {0; 2; 4; 8; 16; 32}, con corte
  de derivada 1 Hz. Se minimiza el P90 de dispersión sin empeorar la mediana de
  error frente al filtro fijo original (1,5 Hz, beta 4).
- Además se comparan 12 configuraciones de fijación: constantes temporales
  {0,15; 0,25; 0,4; 0,6} s y umbrales {1,5; 2; 2,5} desviaciones robustas. El ruido
  por eje se estima como mediana entre los 16 objetivos de 1,4826 × MAD respecto
  al centro de cada fijación, usando las predicciones fuera de muestra; suelo
  numérico 0,002 en coordenadas normalizadas. No se confunde el sesgo del mapeo
  con ruido ni se usa la comprobación final para estimarlo.
- Dentro de una fijación se aplica un paso bajo temporal. Una innovación grande
  queda pendiente; una segunda muestra próxima y en dirección coherente confirma
  el desplazamiento y sitúa la estimación en la media de ambas. Un salto aislado
  no mueve el marcador. Las coordenadas de objetivos y los elementos de la web
  nunca entran al filtro. Movimientos pequeños siguen actualizando la posición;
  una pausa de más de 350 ms reinicia el estado pendiente.
- El filtro de fijaciones solo compite si no empeora el error mediano del mejor
  One Euro admisible. Ambos tipos comparten la restricción simulada de respuesta
  y la comparación por dispersión. Si no aporta mejora, queda seleccionado el
  One Euro personal o el original, según los datos de entrenamiento.
- Cada alternativa debe alcanzar el 90 % de desplazamientos sin ruido del 20 %
  y 60 % de pantalla, en ambos sentidos, ejes y diagonal, en **hasta 150 ms
  adicionales desde la primera muestra nueva**. Se usan cadencias 8/15/30 Hz,
  percentiles y una secuencia representativa de intervalos reales de entrenamiento.
  Esto es una comprobación simulada de respuesta, no una medición de latencia
  física ni una garantía de respuesta con ruido. No incluye la espera hasta
  recibir la primera muestra ni el tiempo de cámara/inferencia.
- Si ninguna opción reduce la dispersión respetando error y respuesta, se conserva
  el filtro original y se registra la razón. En ese caso no se afirma que el
  filtro original haya cumplido el límite nuevo. Los parámetros quedan fijados
  antes de los nueve puntos finales, guardados en el perfil y usados idénticamente
  al comprobar, reutilizar o previsualizar. Una cancelación recupera también el
  filtro del perfil anterior.
- Por objetivo: esperar presentación + 650 ms, recoger durante al menos 1,8 s,
  al menos 12 muestras que abarquen 1,2 s. Se cancela tras 12 s sin completar.
  Las muestras de más de 350 ms se descartan. Ojos cerrados, menos de 16 píxeles
  de ancho nativo o iluminación extrema invalidan una muestra. Estos límites
  operativos no certifican calidad óptica.

Motor y GTK se comunican por pipes dedicados. Los mensajes nativos no corrompen
los eventos. Las vistas previas se transmiten en memoria a 4 fps; no se graban.
No hay servidor, WebSocket, control del ratón ni aprendizaje a partir de clics.

## Comprobación de calidad

Sobre la salida filtrada real, a 1920×1080; límites espaciales escalados por diagonal:

| Medida | Criterio |
|---|---:|
| Mediana del error por objetivo | ≤90 px |
| P90 del error por objetivo | ≤180 px |
| Mayor error por objetivo | ≤270 px |
| P90 de dispersión por objetivo | ≤50 px |
| Cobertura | ≥85 % |
| Mediana captura→estimación | ≤200 ms |

Cada error es la mediana de distancias al objetivo; la dispersión es el radio P90
respecto a la mediana de la fijación. Se informa aparte el desplazamiento del
centro. El tiempo empieza cuando OpenCV entrega el cuadro: no incluye retardo
óptico, desfase del filtro ni presentación física. Son criterios operativos del
proyecto, no garantías publicadas de precisión sobre palabras.

## Perfiles y diagnóstico

Perfiles: `$XDG_DATA_HOME/lingua-gaze/profiles/`, por defecto
`~/.local/share/lingua-gaze/profiles/`. JSON sin pickle, con alias, versión, cámara,
pantalla, escala, huella de activos, coeficientes y resumen de comprobación.
Cambiar persona, cámara, resolución, pantalla o escala requiere comprobar el
ajuste correspondiente. Se guardan también configuración y política de filtro.
Los perfiles ETH-XGaze esquema 2 conservan exactamente el filtro fijo original;
se cargan sin reescribirlos ni ajustar parámetros a partir de sus cinco puntos.
Los perfiles esquema 3 conservan su One Euro personal. Ningún perfil anterior
se retunea silenciosamente al abrirlo.

El diagnóstico 5 incluye proyecciones, origen/dirección del rayo, pose, ángulos,
muestras y secuencias continuas de entrenamiento y comprobación (también
transiciones y descartes), tiempos y políticas. Incluye las alternativas de
filtro, error/dispersión fuera de muestra, respuesta simulada y razón de selección
u original conservado. Conserva la configuración aplicada a la salida real.
Son datos derivados del rostro; solo se exportan por acción explícita. Los JSON
de participantes están ignorados por Git. No se guardan imágenes ni vídeo.

```bash
tools/gaze-desktop/.venv/bin/python tools/gaze-desktop/replay_diagnostic.py ruta/diagnostico.json
# Solo consultar el resultado guardado:
tools/gaze-desktop/.venv/bin/python tools/gaze-desktop/replay_diagnostic.py ruta/diagnostico.json --summary-only
# Comparar explícitamente con el filtro vigente, sin aprobar perfiles:
tools/gaze-desktop/.venv/bin/python tools/gaze-desktop/replay_diagnostic.py ruta/diagnostico.json --current-filter
```

El replay conserva la selección por entrenamiento y después informa ambas
opciones sobre la comprobación, sin elegir retrospectivamente por esta última.
No abre cámara ni guarda perfiles ni habilita el overlay. Los formatos antiguos
1/2 siguen siendo legibles mediante código aislado en lingua_gaze/legacy.
El formato 3 reproduce su política original congelada, sin reinterpretar sus
resultados con la selección nueva. El formato 4 conserva la selección One Euro
original congelada; el 5 reproduce la selección con fijaciones. Retirar cuadros
de las secuencias se detecta como un diagnóstico
incompleto. La comparación no elige por el resultado de los nueve puntos.
`--current-filter` es una comparación de desarrollo sobre datos ya examinados,
no una validación nueva ni garantía de precisión futura.

## Verificación realizada y límites

```bash
bash tools/gaze-desktop/test.sh
bash tools/gaze-desktop/run.sh --diagnose
python3 tools/gaze-desktop/check_ui.py
# Imagen pública local; sin cámara ni red:
tools/gaze-desktop/.venv/bin/python tools/gaze-desktop/verify_reference.py /ruta/imagen-publica.jpg
```

Se contrastó la integración con el ptgaze fijado usando su imagen pública
`assets/inputs/image00.jpg`: recorte normalizado idéntico, diferencia máxima de
ángulos y rayo **0**, con resolución recibida 1280×1919. Esto comprueba convenciones
y adaptación a resolución; **no mide precisión humana**. En esa imagen se obtuvo
un rayo finito, con aproximadamente 32 ms de detección y 33 ms de pose/inferencia
en este equipo; no son un benchmark de webcam ni de los dos portátiles.

Las comprobaciones numéricas verifican proyección, selección afín/cuadrática,
peso por objetivo, independencia de validación, replay continuo, perfiles,
cancelación y protocolo. Las regresiones verifican además la penalización de
ruido escondido por centros iguales, restricciones de selección del filtro,
recuperación de configuraciones, perfiles esquemas 2/3 y replay de diagnósticos 3/4.
Comprueban además saltos aislados, confirmación coherente, pausas, muestras
inválidas y recuperación numérica sin promover el resultado a perfil aprobado.
La prueba gráfica verifica controles y layer-shell en
una instancia separada, con cámara apagada. Se superaron 54 pruebas numéricas
y 36 comprobaciones gráficas; la carga del modelo con imagen vacía también fue
correcta. Ninguna de ellas acredita mejora
frente al error real anterior. Falta medir la precisión del nuevo motor con la
comprobación habitual en ambos equipos; no se requieren pruebas adicionales.

[Panel en Niri con cámara desactivada](../../docs/screenshots/eye-tracking/local-panel.png).
Pendientes: segundo portátil KDE, cámaras reales, escalado y movimientos naturales
con personas. No se activó la cámara durante estas verificaciones.

## Comparación numérica de la captura ETH-XGaze recibida

El JSON del usuario `20261129-211651` (integrada 1280×720, pantalla 1920×1080)
reproduce el filtro anterior: error mediano 71,54 px, P90 94,20 px y dispersión
110,87 px. La selección de fijaciones hecha solo con el entrenamiento elige
tau 0,15 s y umbral 2,5; respuesta simulada máxima 139,34 ms adicionales.
Sobre la misma secuencia completa: error 63,92 px, P90 95,47 px, máximo 103,70 px
y dispersión 87,25 px; conserva todas las muestras. **Sigue fallando dispersión**
(criterio 50 px). La captura contiene aproximadamente 14,6 fps.

Es una comparación de desarrollo con datos ya analizados, sin nueva cámara.
No demuestra precisión en otra sesión ni permite aprobar o guardar un perfil.
No se cambiaron el umbral, el mapeo elegido, los tiempos ni los puntos finales.
Los JSON de participantes permanecen fuera de Git.

## Resultado humano anterior a la personalización

El usuario informó con ETH-XGaze fijo: error mediano filtrado 54 px, P90 109 px,
máximo 123 px, dispersión 97 px, cobertura 98 % y captura→estimación 120 ms;
sin filtrar: error 56 px, dispersión 110 px. Falló solo dispersión. Ese intento
no está disponible como diagnóstico ETH-XGaze con series temporales: no se ha
reproducido ni se puede atribuir una reducción real a esta personalización.
Las comprobaciones numéricas usan fixtures y no reemplazan esa medición humana.

## Resultados anteriores de MGazeNet

**Referencia real proporcionada por el usuario (v1, integrada 720p):** error mediano
131 px, P90 162 px, máximo 173 px, dispersión P90 150 px, cobertura 97 % y tiempo de
cálculo 128 ms, todos sin suavizado. Fallaron error mediano y dispersión. Estos son
datos del usuario; no se afirma haberlos reproducido.

**Diagnóstico real posterior (procesamiento v2, integrada 1280×720, pantalla
1920×1080):** salida original con mediana 149,8 px y dispersión 206,1 px; salida
filtrada con mediana 152,4 px, P90 197,1 px y dispersión 214,0 px. Cobertura 100 %,
tiempo mediano 91,5 ms, unos 14,3 fps y ancho mediano de ojo 67,1 px. Fue elegido
Ridge geométrico (alpha=1). Los nueve desplazamientos centrales verticales son
negativos. Estos datos confirman el fallo de esa ejecución y no prueban su causa
única. No se usa esa comprobación para entrenar ni modificar los umbrales.
Estos fallos motivaron sustituir el motor completo. No se atribuyen al nuevo modelo.


## Fuentes, licencias y diseño

- [ptgaze](https://github.com/hysts/pytorch_mpiigaze_demo), MIT, revisión y hashes
  en vendor/ptgaze. Se conserva el código original, sin modificaciones.
- [Pesos ETH-XGaze ResNet18](https://huggingface.co/hysts/ptgaze-eth-xgaze-resnet18),
  MIT, revisión y hashes en vendor/ethxgaze; ficha original en MODEL_CARD.md,
  incluida su nota sobre los datos de entrenamiento.
- [MediaPipe](https://github.com/google-ai-edge/mediapipe), Apache-2.0;
  FaceLandmarker versión float16/1, hash fijado en el manifiesto de activos.
- [gtk4-layer-shell](https://github.com/wmww/gtk4-layer-shell), MIT.
- GazeFollower y su licencia original se conservan como material histórico;
  sus pesos no se cargan ni MNN se instala en el motor vigente.
- [Filtro One Euro, instrucciones de sus autores](https://gery.casiez.net/1euro/):
  relación entre suavizado, unidades, velocidad y retraso. No se cambió la fórmula
  ni se incorporó código externo en esta mejora; se seleccionan sus parámetros.
- C7.5: motor, filtro personal/original y estados visibles, sin mezclar perfil aprobado y vista sin verificar.
  C8.8: cancelación, recuperación y exportación de fallos. C4.5: estados con texto,
  además de color. C2.6: rutina opaca separada del contenido y overlay transparente.
  La precisión y la auditoría con personas permanecen pendientes.
