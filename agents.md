# Motor nativo de mirada · 06/12/2026 (vigente)

Actualización: panel agrupado en Seguimiento, Entrevista y Diagnóstico, con
cabecera persistente. Se retiraron únicamente las dos líneas decorativas
solicitadas; conservar todas las funciones. Perfil/calibración y vista previa
se agrupan en desplegables. C2.1/C3.2/C3.4/C7.5/C8.8.

El usuario autorizó modo inicial SIN CALIBRAR con geometría del equipo y registro
permitido, identificado explícitamente. generic.py usa appearance[:2] de MGazeNet
y cm2px originales, sin SVR personal. GDK aporta dimensiones físicas; si faltan,
pedir preset 14/15,6 pulgadas o diagonal explícita. Cámara centrada y 0,68 cm sobre
borde como supuesto editable de la referencia. DeviceSettings guarda geometría
por cámara/monitor en XDG_DATA_HOME/lingua-gaze/devices.json, fuera de perfiles.
Filtro genérico v2: heurístico original con espera máxima de un cuadro/150 ms,
más 1€ Python original (vendor/one-euro, hash fijado, BSD-3-Clause) en centímetros
cuando la mediana de 12 intervalos alcanza 25 FPS. Dejar 1€ a <20 FPS o cualquier
intervalo >50 ms. Corte 5 Hz, beta 0,1/cm, derivada 1 Hz. No ajustar con objetivos
ni tocar el filtro de perfiles personales/históricos. La cola no equivale a la
respuesta del suavizado. audit_generic.py conserva el anterior a 8/15 FPS,
reduce P90 sintético ≈15 % a 25/30 FPS y responde al 90 % en ≤133,4 ms (100 casos).
Medidas reales de ancho/alto y lente admitidas, signos e impacto en px visibles;
mostrar solo campos del método elegido. C3.2/C3.4/C7.5/C8.8. No prometer
precisión ni aprobar un perfil por arrancar. ETH conserva su procedimiento.

Modos generic/personal/preview/pending: solo generic configurado o personal
verificado permiten registrar. CSV incluye modo, mapeo, perfil y geometría usada;
PNG rotulado por modo. Cambios de modo/geometría pausan y separan escenas.
tracking_epoch descarta en UI muestras coalescidas anteriores a un cambio.
check_generic presenta nueve objetivos independientes, no entrena, no guarda ni
aprueba perfiles, y exporta diagnóstico solo de medición/resumen. Cancelar recupera
modo anterior. Diagnósticos históricos y selección de filtro personal intactos.

Se comparó origin/feat/mi-eyetracker-webgazer en 17b79c7264bdc2ef2d6530d6cc47564ccbe4ba90.
Por autorización del usuario se mantiene GazeFollower local como base y se
recuperan registro, participantes, CSV, mapas de calor y avisos de postura.
No fusionar esa rama ni sus cambios ajenos al tracker. No afirmar superioridad
de precisión humana: la comparación es técnica y falta una prueba equivalente.
Decisión y evidencia: docs/COMPARACION_EYETRACKERS.md.

La política demo-median-150-v1 sustituye los criterios espaciales de aprobación
para comprobaciones nuevas: mediana ≤150 píxeles físicos, inclusive. P90 >180,
máximo >270 y dispersión >50 son advertencias. Bloquean cobertura <85 %, cálculo
mediano >200 ms, rutina incompleta y, para GazeFollower, espera del filtro >150 ms.
No convertir ni aprobar retrospectivamente perfiles/diagnósticos históricos.

Interview recoge muestras en engine.py antes de coalescer cuadros de la UI.
Participante/escena separados, inicio/pausa/final explícitos, máximo 60 000,
CSV original/filtrado con tiempos y región 3×3, PNG transparente ponderado por
intervalos válidos. No sumar pausas, pérdidas ni saltos >350 ms. Mapas de pantalla,
sin DOM: crear escena al cambiar scroll/disposición. Cambiar persona revoca la
verificación pero conserva registros. Se registra también el modo genérico
configurado y rotulado por autorización posterior del usuario.
Guardar únicamente por exportación; memoria se pierde al cerrar. No imágenes,
vídeo ni capturas de pantalla. Postura 2D orientativa, sin modificar mirada ni
forzar recalibración. Los exports lingua-entrevista-* están ignorados en Git.

Por petición del usuario de usar una implementación publicada y abandonar ajustes
especulativos, run.sh inicia GazeFollower v1.0.1 por defecto. Fuentes originales
sin modificar en vendor/gazefollower/reference-v1.0.1, commit
facea5c0400649aa8a6f4f89e9bea01e198d95aa; manifiesto por archivo.
MediaPipeFaceAlignment + MGazeNetGazeEstimator + SVRCalibration + HeuristicFilter
originales; captura BGR→RGB una vez, 258 características, SVR sin escalado añadido.
No volver a recortes estabilizados ni a rasgos geométricos propios del MGazeNet
antiguo. El loader omite solo inicializadores de paquetes con efectos laterales;
no importa GazeFollower.py ni abre cámara. Logger sin escritura automática.

setup.sh prepara .venv-reference con MediaPipe 0.10.21 y MNN 3.2.0, CPU, lock
separado. ETH-XGaze permanece intacto en .venv; run.sh --backend ethxgaze y
setup.sh --backend ethxgaze. Instrucción anterior de no sustituir ETH queda
superada por esta autorización de cambiar a una implementación sólida.
Se conserva el clon independiente JEO sin integrarlo.

Procesamiento gazefollower-1.0.1-official-svr-v1; perfiles esquema 1 filtrados por
identidad y diagnósticos esquema 6. XML OpenCV dentro de JSON, nunca pickle.
Los formatos anteriores no se convierten: no guardan las 258 características
ni imágenes para reconstruirlas. Hace falta la calibración habitual 16+9 del
nuevo motor, sin rondas extras, ejercicios de cabeza ni calibración óptica.
Filtros originales con espera 2/1/0 cuadros; política gazefollower-observed-cadence-v2
elige menor dispersión durante entrenamiento con cadencia observada, sin aumentar
error mediano ni peor objetivo respecto al selector previo. Respuesta 25–250 px,
ambos ejes/sentidos, presupuesto 150 ms. Banco de filtros originales reduce ventana
si bajan FPS; mostrar espera y ventana activa. Perfiles previos y replay histórico
conservan configuración/política (8/15/30 Hz en selector v1). Informe mide espera
adicional real y bloquea si supera 150 ms. No snapping/clamping.
La comprobación final no entrena ni elige. Solo aprobar en vivo habilita guardado;
replay/importación siguen siendo vista previa explícita sin verificar.
Diagnósticos numéricos solo por exportación, sin imágenes/vídeo y fuera de Git.

Imagen pública: recortes iguales y diferencia máxima 0 en 258 características.
No es medición de precisión humana. Modelo público 7M, no el principal 32M del
artículo ACM 10.1145/3729410; no trasladar sus cifras al P90 en píxeles de Lingua.
Licencia CC-BY-NC-SA-4.0, incluida atribución de imagen y adaptaciones.
La versión MGazeNet anterior sí incluyó un candidato SVR: el cambio nuevo es
reproducir las clases originales, no inventar que nunca se probó SVR.
Guía vigente: tools/gaze-desktop/README.md; archivo técnico anterior en
README_ETHXGAZE.md. No modificar HTA/tutor.
Verificación: 33 pruebas del backend nuevo, 68 del motor ETH/funciones compartidas y 61
comprobaciones gráficas con cámara apagada. Paridad nativa de imagen pública
superada también fuera del sandbox; MediaPipe/MNN pueden bloquearse al crear
hilos/contextos dentro del sandbox. No interpretar eso como medición de cámara.
Captura del panel vigente en docs/screenshots/eye-tracking/local-panel.png.

Comparación 3D independiente: tools/pinto-screen-eye-tracking, revisión PINTO
48b7e3794ba1d96224b9acd16fe5bc30f105206c, fuentes intactas en .runtime/upstream.
setup.sh descargó/verificó dos ONNX y pasó build, typecheck y 35 pruebas originales.
check_models.cjs pasó carga/inferencia WASM de ambos ONNX con tensores nulos,
sin cámara: salidas [0,17] y [1,962,3], finitas. No es precisión humana ni FPS.
run.sh --check no abre cámara; run.sh --diagonal 14|15.6 sí, por acción explícita.
ONNX Web/Electron, sin CUDA, boca/clic/API desactivados, archivo de calibración
nuevo por inicio. No afirmar superioridad: aún no hay comparación humana.
Supuestos: FOV90°, cabeza16cm, cara/cabeza1,545, cámara centrada arriba y peso
vertical0,25. Original limita coordenadas a [0,1]; no trasladar ese clamp a Lingua.
La colocación/transparencia del overlay Electron/XWayland requiere prueba manual.

# Motor nativo ETH-XGaze · estado anterior, disponible como alternativa

Comparación independiente solicitada: `tools/jeo-webcam3d/run.sh` ejecuta el
Webcam3DTracker original de JEO, con clon y venv ignorados en su carpeta.
Solo adaptación Linux/Wayland, sin control del ratón ni escritura de coordenadas;
no integrarlo ni sustituir ETH-XGaze sin una petición posterior. Ver su README.

El usuario autorizó refactor grande, CPU local y overlay sobre GitHub Pages.
Equipos Niri y KDE/Wayland, Intel/NVIDIA; no exigir CUDA. Mantener calibración
16 puntos + comprobación independiente 9; reutilización con verificación 5.
No añadir rondas, ejercicios de cabeza ni calibración óptica.

Motor vigente ETH-XGaze ResNet18 mediante referencia ptgaze vendorizada sin
modificaciones. Procesamiento ethxgaze-resnet18-ray-v1, perfiles nuevos esquema 4,
diagnósticos esquema 5. Esquemas 2/3 ETH-XGaze conservan su filtro sin reescritura;
verificación 5 puntos no retunea. Diagnósticos 3/4 usan sus políticas congeladas.
Intrínsecos nominales fx=fy=ancho recibido, no medidos.
Pose solvePnP, perspectiva normalizada, predicción pitch/yaw y rayo cámara,
intersección con plano de referencia z=0, mapeo personal afín/cuadrático robusto.
Una mediana por objetivo; elección leave-one-target-out solo entrenamiento;
cuadrático exige mejora 15 %. CV ahora mide error de todas las muestras y penaliza
P90 de dispersión, no solo centros. Política ray-centroid-huber-stability-v2.
Filtro training-oof-fixation-v2: secuencia completa de 16 objetivos, predicciones
fuera de muestra, 24 configuraciones One Euro y 12 de fijaciones. Estas últimas
aprenden ruido por eje con MAD dentro de los objetivos de entrenamiento y no
pueden empeorar el error del mejor One Euro admisible. Suavizan ruido ordinario,
retienen un salto aislado y confirman con dos muestras próximas en la misma
dirección; no reciben objetivos ni geometría de UI. Seleccionar menor dispersión
con respuesta simulada 90 % en ≤150 ms adicionales desde
la primera muestra nueva (no latencia física). Si no mejora, conservar filtro
original e indicar razón. No presentar la simulación como precisión humana.
Guardar configuración en modelo/perfil; recuperar filtro al cancelar, fallar o
entrar/salir de vista previa. Nueve objetivos finales nunca entrenan ni eligen.
Conservar filtro continuo, tiempos y umbrales; sin snapping ni clamping.

setup.sh prepara dependencias CPU al instalar o pasar desde MGazeNet; esta mejora
del filtro no añade dependencias y solo requiere reiniciar. run.sh usa GTK del sistema,
motor aislado .venv y layer-shell; no abre cámara hasta la acción explícita.
Activos y fuentes con hashes/revisiones. No descargas durante inferencia, vídeo,
imágenes guardadas ni servidor. Los perfiles MGazeNet antiguos permanecen en disco pero no se cargan.
Legacy numérico aislado permite consultar diagnósticos 1/2 y reproducir 3/4.
Recuperar diagnóstico para vista previa reutiliza el entrenamiento de JSON 4/5
completo y compatible; requiere cámara activa, persona/configuración iguales y
sin seguimiento ya verificado. No repite calibración, no activa el overlay ni
aprueba un perfil aunque el replay pasara. Exportar conserva la evidencia original.
CLI --current-filter compara explícitamente con la política vigente; replay
normal conserva la histórica. Datos ya examinados no son validación nueva.
Exportación explícita sin imágenes, conservar informe tras detener cámara.
C7.5/C8.8/C4.5: mostrar motor, estado, fallos, cancelar y recuperar sin aprobar
un ajuste fallido. Vista previa solo explícita y rótulo Sin verificar.

Ver README del tracker. Paridad con imagen pública de referencia: parche idéntico,
ángulos/rayo diferencia 0. 54 pruebas numéricas y 36 comprobaciones gráficas
superadas, con cámara apagada e ID separado; carga de modelo con imagen vacía correcta.
Esto NO demuestra mejora humana; falta comprobación habitual en ambos equipos.
JSON ETH-XGaze 20261129-211651: anterior error 71,54 px, dispersión 110,87 px;
fijaciones elegidas solo con entrenamiento: error 63,92 px, dispersión 87,25 px,
respuesta simulada 139,34 ms. Sigue fallando dispersión; no aprobar ni afirmar
mejora humana generalizada. Este JSON es otra sesión, no el resumen previo de
51 px / 78 px ni el de filtro fijo 54 px / 97 px.
No repetir la cámara ni inventar precisión. No modificar el HTA ni el tutor.

# Seguimiento de mirada en navegador · estado anterior, experimental

Función opcional autorizada para la demostración de IHC, independiente del HTA y
del almacenamiento del tutor. `js/eye-tracking.js` y `css/eye-tracking.css` añaden
control, panel y overlay; el modelo solo se carga al activar la cámara. El worker
local usa WebEyeTrack/BlazeGaze en modo VIDEO con timestamps. No hay adaptación
por clics, grabación de vídeo ni historial persistente de mirada. `js/gaze-math.js`
aplica mediana temporal y suavizado con tiempo real a la predicción sin recorte;
`js/gaze-calibration.js` gestiona 9 puntos + 3 de comprobación y un ajuste afín
explícito por portátil/navegador, guardado en `lingua-gaze-calibration-v1` (solo
coeficientes y metadatos técnicos). Se carga sin activar cámara ni repetir rutina;
no se aplica a otra cámara/resolución/versión. Cancelar o fallar conserva el anterior.
Por elección del usuario se comparte entre entrevistados; no garantiza precisión
para otras personas. La cabecera indica cámara activa independientemente de la
calidad de cada muestra; una pérdida breve no reinicia el filtro, una sostenida
oculta el marcador y corta el rastro. No volver al Kalman por cuadro ni al recorte
previo a la calibración. El uso previsto es GitHub Pages HTTPS, sin comandos locales. No añadir entrenamiento con clics ni simular el punto
con el ratón. Fuente fijada en `vendor/webeyetrack/`, bundles y modelos locales
en `assets/eye-tracking/`, generador reproducible en `tools/eye-tracking/`.
Uso y límites: `docs/SEGUIMIENTO_MIRADA.md`. Prueba:
`python3 tools/test_eye_tracking.py` (requiere localhost y Firefox), seguida de
las tres pruebas vigentes. Una cámara ficticia de navegador no valida precisión
humana; comprobar los portátiles 1080p de 14/15,6 pulgadas y webcams 720p reales.

# Estado vigente · 26/11/2026

Word nuevo solicitado: `INFORME_USUARIOS_HTA_V11_INTERFAZ_V2_ORDEN_HTA.docx`, generado por `tools/build_word_v2_orden_hta.py` desde el informe base. Conserva usuarios, 309 nodos y 75 planes íntegros. Reordena la interfaz por tareas 1.1–1.7, luego 2.1–2.6; integra 17 capturas según su primera tarea y añade enlaces internos a pantallas compartidas. No reagrupar las tareas por archivo de imagen, pues eso colocaba 2.5 y 2.6 entre tareas de correo.

Corrección de integridad PPTX: declarar la parte principal como `application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml` y el tema como `application/vnd.openxmlformats-officedocument.theme+xml`. Los valores anteriores impedían compatibilidad. Validación añadida al generador. `tools/render_presentation_pdf.py` produce un PDF desde el PPTX; se revisaron muestras y el área de texto de las 191 páginas sin contenido fuera del lienzo. Copias de entrega con nombre `PRESENTACION_HTA_V11_CORREGIDA.pptx` y `.pdf`. LibreOffice no arranca en este entorno; no afirmar prueba de apertura nativa.

La presentación vigente se genera directamente del DOCX mediante `python3 tools/build_slides_from_docx.py` (después de regenerar el informe Word). Contiene 191 diapositivas con el orden, todos los párrafos, las sangrías de la jerarquía, los 75 planes y las 17 capturas del informe. Produce PPTX editable y HTML. Este generador sustituye el flujo anterior de 201 diapositivas; no ejecutar el generador antiguo como último paso.

Entrega nueva basada en `HTA_correo_vocabulario_v11.pdf`: `INFORME_USUARIOS_HTA_V11_INTERFAZ.docx` y `.md` contienen análisis de usuarios, planes agrupados para exponer, las 309 tareas y los 75 planes originales del v11, y justificación de la interfaz por 13 tareas principales. El Word incorpora 17 capturas únicas: 8 pantallas agrupadas con sus tareas y 9 vistas complementarias de inicio, ejemplos, historial, etapas y móvil. Las imágenes están incrustadas, con leyendas, tareas y reglas de diseño. `PRESENTACION_HTA_V11_INTERFAZ.pptx` desarrolla 201 diapositivas editables: las 309 tareas y los 75 planes íntegros del v11, justificación y reglas de 13 tareas de interfaz y 8 capturas compartidas. Por petición del usuario, el análisis de usuarios de PPT y Word conserva el formato del HTA v8: encabezado de usuarios objetivo, características a)–i) y enfoque del análisis; se toma de `users_legacy_format` en `docs/hta_v8/contenido.json`. Generadores: `tools/build_informe_hta_v11_interfaz.py` y `tools/build_presentacion_hta_v11.py`; la presentación emplea `tools/pptx_theme.xml`. Mantener separadas la descripción del HTA, las decisiones de interfaz y los límites del prototipo.

Formato solicitado para la guía de los 71 principios: **Principio → Por qué → Captura → Principios relacionados**. Mantener las condiciones, valoraciones y autoría existentes. Las relaciones se justifican en `docs/relaciones-principios.json` y se identifican como interpretación de diseño, sin modificar la matriz original. Las capturas se insertan dentro de cada ficha; los casos excluidos/no aplicables explican su ausencia. `tools/build_guides.py` genera HTML/Markdown, `tools/build_pdf.py` genera PDF y `tools/build_guide_docx.py` genera `GUIA_PRINCIPIOS_IHC.docx` editable con imágenes incorporadas; regenerar las tres versiones al cambiar la guía.

En los entregables del proyecto incluir siempre de forma visible los dos nombres colocados por el usuario: **Misael Palomino Rivadeneyra, Jose Alva Cornejo**, con el rótulo **Alumnos:**. En el HTA, `contenido.json` conserva la autoría y el generador la incorpora al PDF y al Word; no dejarla solo en los metadatos ni perderla al regenerar.

Por instrucción del usuario, cada tarea y subtarea del HTA empieza con un verbo en infinitivo y nombra una sola acción. Descomponer las operaciones adicionales en hijos al nivel correspondiente, con un plan para cada nodo descompuesto. Expresar las condiciones, alternativas, criterios y retornos en los planes; no introducir otra acción en el título mediante una conjunción, un gerundio o una cláusula. Se conservan los identificadores anteriores y se añaden descendientes donde hace falta detalle.

El HTA v8 se generaliza por instrucción del usuario: describir acciones y decisiones ante contenido y expresiones desconocidos, sin fijar palabras, errores, respuestas ni un correo concreto. Se contemplan necesidad propia, correo recibido, consigna y borrador; consulta según conocimientos y recursos, información insuficiente, contraste y retorno. Los ejemplos de la interfaz son casos ilustrativos separados del análisis. No reconstruir las tareas desde esos ejemplos ni afirmar que las secuencias propuestas son hábitos observados de todos los usuarios. Mantener el foco en aprender inglés y distinguirlo de completar un correo.

Se amplía el contenido activo según `HTA_correo_vocabulario_v8`: aprender inglés mediante la situación de correo, además de vocabulario contextual. `TutorData.emailLessons` contiene cinco apoyos: asunto, saludo, petición, razón/finalidad y cierre. Se consultan por mensaje o desde un desplegable opcional dentro del chat. Las sugerencias proponen contrastes lingüísticos mientras se escribe. `emailTopic` conserva el recurso; los mensajes y aportes nuevos guardan su tema para recuperación, transferencia y continuidad. Practicar expresiones no sustituye el borrador del correo. La demo registra intentos y explicaciones, sin evaluar su corrección ni certificar dominio. Se conserva el formato de almacenamiento v1 y la compatibilidad con sesiones previas sin tema.

Pegar un correo de varias líneas con saludo en inglés abre la revisión disponible antes de interpretar una práctica lingüística pendiente; conserva el asunto y separa instrucciones previas. En recuperación/transferencia se conserva como intento salvo petición explícita de revisión. Las propuestas previas se marcan antiguas al guardar un nuevo borrador. No retirar este acceso directo ni exigir recorrer etapas antes de revisar un correo.

Por instrucción del usuario, los ejemplos de correo y vocabulario se muestran en grupos separados en Explorar ejemplos y preparan conversaciones independientes. La revisión del correo pegado permanece dentro de los ejemplos de correo; la consulta léxica no reemplaza ese borrador.

La instrucción actual del usuario sustituye las decisiones anteriores de alcance: **correo y vocabulario**, chat inicial vacío, sugerencias durante la escritura y apoyo opcional sin fichas. Leer `README.md`, `guia.md`, `docs/REVISION_HTA_Y_TRAZABILIDAD.md` y `guiaPapers.md` antes de editar.

Código cargado: `index.html` → `js/icons.js`, `js/tutor-data.js`, `js/tutor.js`; estilos en `css/style.css`. El resto de JS es histórico y no se carga. La persistencia es localStorage; no hay IA externa. La guía se genera desde las 71 condiciones completas de Matriz_reglas_condicion_Lingua_IA.docx. La clasificación original permanece en 44 Cumple y 27 No cumple; la evaluación de la interfaz actual es independiente: 45 aplicados de diseño, 9 parciales, 3 pendientes, 2 excluidos y 12 no aplicables. No forzar que una regla marcada Cumple en la matriz conserve ese estado si su condición no está representada por la interfaz. No se atribuye validación empírica a estos conteos. Originales previos en `docs/originales/principios-anterior/`.

Navegación vigente: Conversaciones se muestra como un panel lateral izquierdo de alto completo (dialog.conversation-drawer), con foco modal y cierre por X, Escape o fondo. Cabecera y franja de tarea fijas; indicador de etapa siempre visible y ruta opcional desplegable. Las acciones de apoyo sincronizan etapa y actividad pendiente sin acreditar aprendizaje.

Verificación vigente: `python3 tools/test_navigation_scroll.py`, `python3 tools/test_learning_flow.py` y `python3 tools/test_guide_integrity.py`; capturas: `tools/generate_screenshots.py`. Regenerar secuencialmente. Las secciones siguientes conservan el historial del proyecto; sus rutas de prueba, tres actividades y cifras anteriores no describen la implementación vigente.

---

# Contexto del Proyecto para Agentes · Lingua IA

Este documento (`agents.md`) sirve como fuente de verdad y memoria técnica para cualquier agente de IA o desarrollador que trabaje en este repositorio. Describe la arquitectura del software, las decisiones de diseño de Interacción Humano-Computador (IHC), los artefactos generados y las pautas para mantener la integridad del proyecto.

> **Feedback docente recibido el 24/11/2026:** antes de revisar el HTA o proponer cambios de interfaz, consultar las [tres transcripciones y la guía de la siguiente mejora](docs/feedback_docente/2026-11-24/README.md). Las descripciones de alcance y diseño de este archivo documentan el estado o las decisiones previas del prototipo; no acreditan aprobación docente ni prevalecen sobre ese feedback y las instrucciones actuales del usuario.

---

## 1. Visión General del Proyecto

- **Nombre:** Lingua IA
- **Propósito:** Prototipo interactivo de nivel medio de un tutor de inglés asistido por IA generativa para estudiantes universitarios (nivel B1–B2).
- **Asignatura / Contexto:** Curso de Interacción Humano-Computador (IHC), basado en el libro *Designing with the Mind in Mind* de Jeff Johnson (71 principios de diseño divididos en los capítulos C1 a C8).
- **Naturaleza técnica:** Prototipo **100% frontend** (mock interactivo con estado local reactivo en JavaScript). **No cuenta con backend, servidor ni llamadas a APIs de LLM externas**. Todo el contenido, sugerencias y respuestas son datos simulados situados en `js/data.js`.

---

## 2. Decisiones Clave de Alcance y Diseño (Lo que NO se debe alterar)

1. **Tres actividades principales exclusivas:**
   - **Redacción asistida (`writing`):** Revisar un correo formal, comparar fragmento original con propuesta (diff), leer pista/explicación y aceptar o rechazar la sugerencia.
   - **Lecciones y repaso (`lessons`):** Leer un artículo, tocar palabras resaltadas para ver significado y ejemplos en contexto, y guardarlas en el panel de vocabulario.
   - **Conversación escrita (`conversation`):** Simulación de entrevista de trabajo o charla por chat en turnos breves, con solicitud de pistas.
2. **Exclusiones deliberadas del alcance (Decisión pedagógica e IHC):**
   - **Sin audio ni voz:** No hay micrófono, reconocimiento de voz ni evaluación de pronunciación. La interacción es exclusivamente por texto para reducir la fricción y la ansiedad del estudiante.
   - **Sin árboles de análisis complejos:** Se retiraron gráficos de operaciones, glifos de datos, ramas y etiquetas metodológicas de papers de investigación (WaitGPT, LightVA, WoZ) para no sobrecargar cognitivamente al aprendiz.
   - **Sin persistencia en base de datos:** El estado se gestiona en memoria (`js/state.js`).

---

## 3. Estructura de Archivos del Repositorio

```
/home/josealva/Projects/IHC/interfazIdioma/
├── index.html                   # Shell principal de la aplicación y layout
├── css/
│   └── style.css                # Sistema de diseño (Tokens, Figtree, Teal #0F766E, componentes)
├── js/
│   ├── icons.js                 # Biblioteca de iconos SVG inline (Icons.*)
│   ├── data.js                  # Datos mock: textos, correcciones, reglas, escenarios, artículos
│   ├── state.js                 # Gestor de estado reactivo mínimo (DemoState: get, set, subscribe)
│   ├── corrections.js           # Renderizado de tarjetas de corrección y diffs
│   ├── panels.js                # Renderizado de pestañas laterales, drawer, footer y popover
│   ├── chat.js                  # Lógica de renderizado de mensajes de chat y respuestas simuladas
│   └── app.js                   # Bootstrap, orquestación global y delegación de eventos [data-action]
├── docs/
│   ├── screenshots/             # 14 miniaturas recortadas para la documentación y guía
│   └── screenshots/principles/  # 44 capturas dedicadas y precisas para cada principio de diseño cumplido
├── tools/
│   ├── generate_screenshots.py  # Script automatizado con Firefox Headless y Pillow
│   ├── build_doc_with_precise_screenshots.py # Generador del DOCX con las 44 capturas precisas insertadas
│   └── test_guide_integrity.py  # Test automatizado de integridad referencial y anti-alucinación
├── GUIA_PRINCIPIOS_IHC.md       # Guía de evaluación docente en Markdown (71 principios)
├── GUIA_PRINCIPIOS_IHC.html     # Guía interactiva/imprimible con sidebar adhesivo y checklist
├── Evaluacion_detallada_reglas_Lingua_IA.docx # Documento original de evaluación de las 71 reglas (intacto)
├── Evaluacion_detallada_reglas_Lingua_IA_con_capturas.docx # Copia oficial con las 44 capturas insertadas en los que cumplen
├── Informe_principios_Lingua_IA (1).docx # Informe original previo (auditoría base)
├── usuarios.md                  # Análisis de usuarios objetivo y especificación de tareas (HTA)
├── guia.md / guiaPapers.md / plan.md / reference.md # Documentación interna de alcance
└── agents.md                    # Este documento de contexto para agentes
```

---

## 4. Estado de Cobertura de los 71 Principios de IHC

La auditoría técnica real del prototipo clasifica los 71 principios en:

| Categoría | Total | Detalle |
|---|:---:|---|
| **✅ Aplicados** | **44** | Comprobables directamente en el DOM y en las interacciones (ej. C1.1, C1.2, C2.1, C4.1, C4.5, C7.5, C8.2, etc.). |
| **🟡 Parciales** | **11** | Operativos en la demo pero con margen de extensión analítica o de hardware (ej. C2.8, C3.3, C4.2, C4.6, C5.3, C6.1, C6.6, C8.4, C8.8, C8.9). |
| **🔴 Pendientes** | **2** | Requieren pruebas de laboratorio con usuarios humanos reales (C4.7 calibración de monitores, C6.12 pruebas de lectura). |
| **⛔ Excluidos deliberados** | **2** | Descartados conscientemente por criterio anti-distracción (C2.7 movimiento/animación cinemática, C5.4 pop-out periférico). |
| **➖ Fuera de alcance** | **12** | Funcionalidades de voz VUI (C7.2–C7.4), formularios rígidos (C3.6, C5.2), búsqueda web (C3.9, C7.6), breadcrumbs (C7.9), cuentas (C7.11) o temporizadores destructivos (C8.11). |

**Métrica clave:** La cobertura sobre principios aplicables al software es del **93.2%** (55 de 59).

---

## 5. Herramientas y Scripts del Repositorio

### A. Generador de Capturas de Pantalla (`tools/generate_screenshots.py`)
Genera 14 capturas recortadas de alta resolución en `docs/screenshots/` utilizando Firefox en modo headless y Pillow (PIL).  
Ejecución:
```bash
python3 tools/generate_screenshots.py
```
*Nota técnica:* Crea un archivo temporal `harness_temp.html` en la raíz para resolver correctamente las rutas relativas de CSS y JS, inyecta el estado deseado y recorta la caja delimitadora (bounding box) exacta.

### B. Suite de Pruebas de Integridad y Anti-Alucinación (`tools/test_guide_integrity.py`)
Valida de forma automatizada que:
1. Las 14 capturas referenciadas existan físicamente en disco y no estén rotas.
2. Cada selector DOM citado en la guía (`#mode-nav`, `#stagebar`, `.correction-card`, `.type-badge`, `#help-levels`, etc.) exista estrictamente en el código de `index.html` o `js/*.js`.
3. Los 71 principios (C1.1 al C8.11) estén presentes sin omisiones.

Ejecución:
```bash
python3 tools/test_guide_integrity.py
```

### C. Generador de Guías (`tools/build_guides.py`)
Si se requiere actualizar el contenido o la redacción de las guías, este script compila sincronizadamente tanto `GUIA_PRINCIPIOS_IHC.md` como `GUIA_PRINCIPIOS_IHC.html`.
```bash
python3 tools/build_guides.py
```

---

## 6. Reglas Críticas para Futuros Agentes

1. **Protocolo Anti-Alucinación:**
   - Nunca afirmes que la interfaz tiene funcionalidades que no están en el código (ej. no digas que graba audio, que evalúa pronunciación, que guarda en backend o que hay login).
   - Si citas un principio en la interfaz, indica siempre el selector CSS o la acción `[data-action]` que lo respalda.
2. **Defensa de Principios Excluidos:**
   - Si te preguntan por qué no se implementó un principio como C2.7 (movimiento) o C7.2 (salida de voz), defiende la decisión en términos de **carga cognitiva, reducción de distracciones y delimitación de alcance** según se documenta en la Sección 4 de `GUIA_PRINCIPIOS_IHC.md`.
3. **Mantenimiento de Imágenes:**
   - Si realizas cambios visuales en el CSS o HTML que alteren la posición de componentes, vuelve a ejecutar `python3 tools/generate_screenshots.py` y `python3 tools/test_guide_integrity.py` para asegurar que las capturas sigan alineadas con el código.


## Actualización del enfoque pedagógico · 22/11/2026

La instrucción del usuario prioriza construir conocimiento. Las tres actividades ahora son aprender a escribir correos, conversación escrita y aprender vocabulario. `js/learning.js` incorpora modelos, planificación, producción propia, autoevaluación, explicación y transferencia. Las cuatro etapas del correo son Comprender, Escribir, Revisar y Transferir; las sugerencias del correo de práctica y las vistas de original/cambios están disponibles desde cualquier etapa. El borrador libre se conserva aparte y no recibe evaluación automática.

`completedStages` registra etapas con notas opcionales mediante `Learning.save`; navegar no completa pasos. `stageByMode` conserva la ubicación y `learning` conserva las notas en memoria. Los indicadores no acreditan aprendizaje. La clasificación de 71 principios se conserva de la auditoría anterior, sin afirmar una nueva validación empírica.

El documento DOCX se revisó para describir exactamente tres tareas sin IA y separar las adaptaciones de papers. El original se conserva en `docs/originales/`. Las capturas usan Firefox con perfil temporal y recorte por selector mediante ImageMagick (`tools/browser_capture.py` y `tools/generate_screenshots.py`), sin requerir Pillow. La prueba funcional `python3 tools/test_learning_flow.py` verifica en escritorio y móvil navegación libre, notas opcionales y vistas de original y cambios. Ejecutar las capturas y la prueba secuencialmente porque comparten `harness_temp.html`.


El apoyo pedagógico es opcional: se accede directamente a correo, lectura o conversación. Las sugerencias están inicialmente ocultas y pueden abrirse u ocultarse en cualquier momento. En el correo, “Ver ejemplos de correo” abre el modelo directamente; Original, Borrador, Versión actual, Ver cambios, Versiones y Deshacer siguen accesibles al cambiar de sugerencia.

## Feedback docente y próxima revisión · recibido el 24/11/2026

Se incorporaron las transcripciones completas proporcionadas por el usuario en [docs/feedback_docente/2026-11-24/](docs/feedback_docente/2026-11-24/README.md). La fecha es de recepción; no se conoce la fecha de grabación. El Audio 1 contiene el feedback directo sobre correos; los Audios 2 y 3 desarrollan criterios de HTA y de la interacción con IA. Las fuentes conservan sus hablantes y tiempos. La síntesis y el trabajo pendiente se presentan por separado en el índice.

La siguiente mejora debe revisar el aprendizaje lingüístico concreto, una raíz y una descomposición coherentes, dependencias y planes condicionales, y la ayuda contextual para formular y afinar prompts. El análisis debe partir de cómo trabaja actualmente el usuario con sus recursos habituales y luego derivar la interfaz. No reconstruir las tareas solo para hacerlas coincidir con el prototipo existente.

La reducción del alcance hacia correos y el rediseño de la interacción se registran como propuestas pendientes. Este cambio documental no los implementa. Al retomar el trabajo, distinguir instrucciones explícitas de la profesora, evidencia de usuarios e hipótesis de diseño; citar audio y tiempo para cada observación. No tratar los documentos anteriores como fuente de verdad que invalide este feedback ni atribuir al prototipo predicción, persistencia o evaluación de aprendizaje que el código no demuestre.

Actualización del Word v2: se sustituyeron todos los enlaces «Ver captura» por la imagen incrustada junto a la tarea. Contiene 24 inserciones de imagen (17 archivos únicos), conservando el orden del HTA. Regenerar con `python3 tools/build_word_v2_orden_hta.py`.

PDF y Word v2 con logo de Lingua IA en portada y capturas corregidas: `INFORME_USUARIOS_HTA_V11_INTERFAZ_V2_ORDEN_HTA.pdf` / `.docx`. Regenerar con `python3 tools/build_informe_v2_pdf.py` para conservar logo y PDF. Se recapturaron `07_aprendizaje.png` y `17_ejemplos_separados.png` mostrando el panel completo y `15_razon_finalidad_movil.png` mostrando la comparación completa. El PDF divide las capturas largas en partes consecutivas para facilitar su lectura.
