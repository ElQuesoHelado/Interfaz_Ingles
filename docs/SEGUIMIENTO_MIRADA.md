# Seguimiento visual en navegador · motor anterior experimental

**Para las entrevistas se utilizará el nuevo [motor local Linux/Wayland](SEGUIMIENTO_MIRADA_LOCAL.html)**,
con perfiles por persona y verificación independiente. La ejecución local fue
autorizada y sustituye la restricción anterior de usar exclusivamente el navegador.
El contenido siguiente describe únicamente la implementación anterior conservada
para pruebas, cerrada por defecto dentro de **Mirada**. Sus límites y la decisión
de compartir un ajuste por portátil no corresponden al motor nuevo.

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Esta función acompaña la demostración y las entrevistas del curso de IHC. Estima
la mirada con webcam y la representa sobre la página; no certifica atención,
comprensión ni precisión sobre palabras o botones. No modifica el HTA v11.

## Uso

1. Abrir el sitio publicado en **GitHub Pages mediante HTTPS**. No necesitas
   ejecutar comandos ni instalar un servidor. Para desarrollo también se permite
   localhost; abrir el HTML como archivo no es compatible con cámara y worker.
2. Abrir **Mirada** en la cabecera y pulsar **Activar seguimiento**. Conceder acceso
   a la webcam. Abrir el panel o recuperar un ajuste no activa la cámara por sí solo.
3. La primera vez, pulsar **Calibrar este portátil**. Mantener una postura natural
   y mirar el centro de cada círculo: nueve puntos de ajuste y tres de comprobación.
   No hay que hacer clic. La rutina suele durar entre medio minuto y un minuto,
   según la velocidad y la detección; se interrumpe si faltan muestras de un punto
   durante 12 segundos. Durante la rutina no se dibuja el punto estimado.
4. Al completarse correctamente se guarda **un único ajuste por navegador y
   origen del sitio (protocolo, dominio y puerto)**. En las siguientes visitas se carga automáticamente,
   sin repetir la rutina; sigue siendo necesario activar la cámara explícitamente.
5. **Reemplazar calibración** permite hacer una nueva. Cancelar, cambiar de pestaña,
   redimensionar la ventana o fallar la comprobación conserva la anterior.
   **Eliminar calibración** tiene una opción para deshacer durante la misma visita.
6. Los interruptores permiten ocultar punto y rastro por separado sin detener la
   captura. Cerrar los controles tampoco apaga la cámara. **Detener seguimiento**
   libera cámara y worker; abandonar la página lo detiene. Ocultar la pestaña pausa
   el procesamiento y borra la visualización.
7. Otra cámara o resolución reinicia la captura. El ajuste anterior no se aplica
   a una configuración incompatible. Puede recuperarse volviendo a la cámara y
   resolución anteriores, o reemplazarse deliberadamente.

El botón de cabecera indica que la **cámara está activa**, incluso durante un
parpadeo o pérdida de detección. El panel muestra la calidad de detección aparte.
Una pérdida breve conserva el último punto entre 300 y 700 ms según el ritmo de
las imágenes, para tolerar un parpadeo o una muestra fallida; si continúa, se
oculta y se corta el rastro. Sin imágenes recientes también se oculta: la
caducidad depende del ritmo medido, entre 700 y 1800 ms. No se dibuja un punto
central inventado ni se utiliza el ratón para representar la mirada.

Vistas de los controles, con seguimiento desactivado:
[escritorio 1080p](screenshots/eye-tracking/panel-1080p.png) ·
[pantalla pequeña](screenshots/eye-tracking/panel-movil.png).
Rutina de calibración: [escritorio](screenshots/eye-tracking/calibracion-1080p.png) ·
[pantalla pequeña](screenshots/eye-tracking/calibracion-movil.png). Estas capturas
comprueban la presentación; no demuestran precisión de seguimiento.

## Equipos previstos

- Portátiles de 14 y 15,6 pulgadas con pantallas físicas 1920 × 1080.
- Webcam 720p inicialmente; cámara externa y solicitud 1080p opcionales.
- Navegador actualizado, preferentemente maximizado, zoom inicial 100 %.
- Las coordenadas utilizan el viewport CSS real; el canvas considera el escalado
  del dispositivo. No se supone que el navegador mida 1920 × 1080.
- Comprobar manualmente ambos equipos antes de las entrevistas. Más resolución
  de cámara no garantiza más precisión y puede reducir el rendimiento.

## Funcionamiento y datos

Se utiliza WebEyeTrack con BlazeGaze, MediaPipe y TensorFlow.js. El detector facial,
los pesos y los runtimes están incluidos en `assets/eye-tracking/`; toda la
inferencia ocurre en un worker local al navegador. El adaptador solicita cámara
sin audio, con preferencia 720p y hasta 30 fps; envía como máximo 20 imágenes por
segundo y una sola imagen en vuelo para evitar colas.

El detector facial utiliza modo VIDEO y timestamps de captura crecientes.
MediaPipe necesita WebGL 2 para cargar las imágenes incluso con inferencia CPU;
si no está disponible, se informa al iniciar sin afectar al tutor. La cadena de
carga gráfica está descrita en el [código oficial de MediaPipe](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/web/graph_runner/graph_runner.ts).
Se conserva la predicción original de BlazeGaze antes de recortar sus valores.
El ajuste afín explícito corrige desplazamiento y escala; luego una mediana de
hasta tres muestras y un suavizado según el tiempo reducen saltos aislados. No se
encadena el Kalman original, ni se extrapola una trayectoria cuando falta señal.
Un movimiento sostenido puede cambiar la posición; no se fija el punto a un botón.

Los objetivos se distribuyen dejando espacio libre para las instrucciones y el
progreso, sin superponerse. La calibración espera 600 ms por objetivo antes de recoger muestras; requiere
al menos seis imágenes válidas que abarquen 1,2 s. Usa la mediana de cada grupo,
resuelve seis coeficientes afines con nueve objetivos y comprueba tres posiciones
independientes. Rechaza falta de variación, geometría degenerada, coeficientes
inestables, un error mediano superior al 10 % de la diagonal de la ventana o un
resultado peor que la predicción original (tolerancia numérica de 0,2 puntos
porcentuales y relativa de 5 %). Ese umbral es un criterio operativo de esta demo,
**no una garantía de precisión**, ni una medida de confianza en cada muestra.

Por elección del equipo, se comparte **una calibración por portátil entre los
entrevistados**. Se calibra con una persona, de modo que puede no corregir igual
la mirada de otra. Conviene conservar cámara, postura y ventana maximizada. El
halo indica visibilidad y no representa un área de precisión. Una webcam 1080p
no garantiza una mejora frente a 720p.

Las imágenes se procesan en este equipo. No se graba vídeo, se suben imágenes ni
se guarda un historial de mirada. `lingua-gaze-calibration-v1` conserva solo seis
coeficientes, versión, cámara/resolución, geometría de la ventana, fecha y error
de comprobación. Las muestras de la rutina y el rastro existen solo en memoria.
La clave del tutor permanece independiente. Si el navegador bloquea el guardado,
el ajuste sirve durante esa visita y el panel lo indica. Borrar los datos del sitio,
usar otro navegador u otro origen no comparte automáticamente la calibración.
Las rutas del mismo origen sí comparten este ajuste.
No hay entrenamiento automático a partir de clics ni modificación de los pesos.

## Diseño

El marcador combina un anillo de 24 px, centro translúcido, borde blanco y halo
turquesa. El rastro se desvanece en dos segundos; no hay pulsación permanente.
Con movimiento reducido se desactiva el rastro; se conserva el filtro de señal. La rutina muestra objetivos estáticos, sin pulsación ni transiciones. La capa
no recibe foco ni intercepta clics y acompaña la capa del panel modal abierto.

- C1.2: paleta, iconos y controles coherentes con la página.
- C2.6: panel y visualización separados del contenido.
- C4.5: los estados tienen nombres además de color.
- C7.5: estado visible y controles explícitos de activación.
- C8.8: errores recuperables y posibilidad de detener u ocultar.

Estas correspondencias justifican decisiones; no son una auditoría completa de
accesibilidad ni una validación con participantes.

## Generación reproducible

La página distribuida no necesita Node. Para reconstruir los bundles:

```sh
cd tools/eye-tracking
npm ci --ignore-scripts
npm run build
npm test
```

Los modelos ya están incluidos. El script copia el WASM fijado en el lockfile y
genera `assets/eye-tracking/manifest.json` con hashes. Fuente y cambios locales:
`vendor/webeyetrack/README.md`; licencia original MIT y avisos de dependencias
incluidos junto al bundle. MediaPipe Tasks Vision está bajo Apache-2.0.

`npm test` comprueba además que los pesos distribuidos permiten inferencia de
BlazeGaze con entradas sintéticas y dos coordenadas finitas. No mide precisión humana.

Referencia: [WebEyeTrack](https://github.com/RedForestAI/WebEyeTrack), commit
`75fbd2f5f784f2eb3a39675a8dcbf1b01c697f1c`;
[Davalos et al., 2025](https://arxiv.org/abs/2508.19544).

## Verificación

Las pruebas automáticas usan coordenadas sintéticas para comprobar estabilidad,
persistencia, cancelación, permisos, compatibilidad de cámara, escalado y capas.
También cargan el modelo real con la cámara ficticia del navegador. Eso comprueba
la integración, **no la precisión con una persona**. `npm test` añade casos de sesgo,
escala, saltos, pérdida de señal, ruido fijo y calibración degenerada.

Antes de las entrevistas, comprobar en ambos portátiles desde GitHub Pages:

1. Activar cámara y calibrar una vez, con ventana maximizada y zoom 100 %.
2. Mirar varios elementos separados, manteniendo la vista unos segundos en cada uno.
3. Comprobar que un parpadeo no apaga el botón y que apartarse oculta el punto.
4. Recargar: el ajuste debe aparecer guardado sin iniciar automáticamente la webcam.
5. Cambiar de cámara: el panel debe indicar que el ajuste anterior no se aplica.
6. Repetir con otra persona para conocer el límite del ajuste compartido.

Verificado automáticamente el 29/11/2026: señal/calibración con 27 comprobaciones
numéricas, inferencia CPU de BlazeGaze con pesos reales, flujos del tutor (94 de
navegación y 266 de aprendizaje en cada viewport 1440/390/320), integridad de 71
condiciones y 43 selectores. Firefox y Chromium verifican controles, persistencia,
errores y modelos reales en escritorio y bajo el prefijo de proyecto; además,
comprueban pantalla pequeña con movimiento reducido. Chromium headless utiliza
su renderizador de software porque este entorno no dispone de GPU física.

No se afirma validación empírica ni precisión sobre palabras o botones.

## Comprobación

```sh
python3 tools/test_eye_tracking.py
python3 tools/test_navigation_scroll.py
python3 tools/test_learning_flow.py
python3 tools/test_guide_integrity.py
```

Ejecutar secuencialmente. La primera prueba necesita un servidor localhost y
Firefox. Comprueba interfaz con muestras sintéticas exclusivamente en la prueba,
el escalado, errores, cancelación y capas; además carga los modelos reales con
la fuente de cámara ficticia de Firefox y verifica liberar sus pistas. Eso no
demuestra precisión del seguimiento humano: debe comprobarse con webcams reales.

Para ejecutar la misma prueba con Chromium instalado:

```sh
python3 tools/test_eye_tracking.py --chromium /ruta/al/ejecutable/chromium
```

También se sirve el sitio bajo `/Guia_Principios_IHC/` durante la prueba, con
modelos reales, para comprobar las rutas equivalentes a un proyecto de GitHub Pages.
