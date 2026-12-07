# Seguimiento local de mirada · Lingua IA

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Motor predeterminado: **GazeFollower v1.0.1, MGazeNet + SVR oficial, CPU**.
Overlay GTK4 transparente a clics para Niri y KDE/Wayland. Funciona sobre GitHub
Pages sin servidor ni comunicación con la página. No modifica el HTA.
ETH-XGaze permanece disponible con sus perfiles originales.

## Instalar, actualizar e iniciar

Cierra cualquier ventana anterior. Desde la raíz del repositorio:

```bash
bash tools/gaze-desktop/setup.sh
bash tools/gaze-desktop/run.sh
```

Este cambio requiere dependencias nuevas, incluso si ya utilizabas ETH-XGaze.
En el equipo de desarrollo ya están instaladas. `.venv-reference` usa CPython
3.11.14, MediaPipe 0.10.21, MNN 3.2.0 y 31 dependencias fijadas en
`requirements-reference.lock`. No necesita CUDA ni sustituye Python del sistema.
Los pesos y las fuentes están en `vendor/gazefollower`; no hay descargas durante
la inferencia. El instalador corrige únicamente la marca de pila ejecutable del
wheel local de MNN, sin modificar código de máquina ni pesos.

GTK4, PyGObject, Cairo y gtk4-layer-shell usan Python del sistema. En Arch/CachyOS
el instalador prepara layer-shell en `.runtime/platform` sin sudo. En otras
distribuciones el diagnóstico indica los paquetes necesarios. GNOME y X11 no
son compatibles con este overlay. Intel y NVIDIA utilizan la misma ruta CPU.

Para comparar con el motor anterior:

```bash
bash tools/gaze-desktop/setup.sh --backend ethxgaze
bash tools/gaze-desktop/run.sh --backend ethxgaze
```

Su entorno `.venv` y sus perfiles no se sobrescriben. La explicación histórica
queda en [README_ETHXGAZE.md](README_ETHXGAZE.md).

## Uso

1. Abre la página y deja apagado su seguimiento experimental del navegador.
2. En **Seguimiento**, selecciona cámara, resolución y pantalla. Se prefiere la
   pantalla interna si está disponible, y una cámara que no esté identificada
   como infrarroja. Puedes cambiar ambas selecciones.
3. Revisa **Geometría del equipo**: tamaño físico detectado, preset 14″/15,6″ o
   diagonal personalizada. También puedes indicar **Ancho y alto medidos (cm)**,
   excluyendo el marco. Mide la posición del centro de la lente respecto al centro
   horizontal y borde superior del área visible. Los signos se explican junto a
   cada campo. La posición inicial supone cámara centrada y 0,68 cm
   sobre el borde superior; corrígela si tu equipo difiere. Son datos del equipo,
   no una calibración de la mirada. Pulsa **Activar cámara**.
4. Con geometría válida y señal utilizable aparece el punto **Sin calibrar**,
   usando la estimación genérica de MGazeNet. **Vista previa y calidad** permite
   inspeccionar recortes, detalle ocular, iluminación, FPS y cálculo. Abrir el
   programa no activa la webcam.
5. Para un ajuste personal, abre **Calibración y perfiles personales**, escribe
   un alias y pulsa **Calibrar**: 16 puntos de entrenamiento + 9 independientes.
   Un perfil guardado se reutiliza mediante **Verificar perfil guardado**, con
   cinco puntos. Solo superar esa comprobación activa **Perfil verificado**.
6. **Usar sin calibrar** vuelve a la estimación genérica. **Visualización** agrupa
   Punto, Estela y Ocultar overlay. Ocultar no pausa el registro. **Pausar
   seguimiento** pausa marcador y registro, pero mantiene la cámara y el cálculo;
   continuar el seguimiento no reinicia el registro automáticamente.
7. En **Diagnóstico** están el informe completo, exportación/recuperación y
   **Vista previa sin verificar** del ajuste personal. **Comprobar modo sin
   calibrar · 9 puntos** mide error sin modificar el modelo ni la geometría:
   es opcional y no crea un perfil. **Esc** o **Cancelar** recupera el modo anterior.

La cabecera conserva modo, cámara, participante, escena, duración y registro al
cambiar pestañas. Las pestañas no reinician datos. Capturas con cámara apagada:
[Seguimiento](../../docs/screenshots/eye-tracking/local-panel.png),
[Entrevista](../../docs/screenshots/eye-tracking/local-interview.png),
[Diagnóstico](../../docs/screenshots/eye-tracking/local-diagnostic.png).
Los [campos de medidas físicas](../../docs/screenshots/eye-tracking/local-geometry.png)
se muestran según el método elegido, sin añadir formularios a las otras pestañas.

## Geometría y modo sin calibrar

El modo `generic` usa `appearance[:2]` del MGazeNet original y su función
`cm2px`: convierte centímetros relativos a la cámara a píxeles físicos con las
dimensiones y posición indicadas. No entrena un SVR, copia perfiles ajenos ni
adapta el modelo a clics. La identidad es `gazefollower-generic-cm-v1`.

La dimensión física se consulta mediante GDK. Si falta o no es coherente, el
marcador espera una diagonal explícita; la vista previa de cámara sigue siendo
utilizable. La altura inicial de 0,68 cm procede de `DefaultConfig.py` de la
referencia, pero no es una medida de tu webcam. **Aplicar geometría** guarda la
configuración por cámara/monitor en `$XDG_DATA_HOME/lingua-gaze/devices.json`
(por defecto `~/.local/share/lingua-gaze/devices.json`). Este archivo no contiene
ajustes personales. Cambiar la resolución de webcam no cambia el tamaño físico
del monitor.

El filtro genérico conserva el HeuristicFilter original para suprimir picos
aislados y una espera de hasta un fotograma, reducida según timestamps para no
superar 150 ms. Con una cadencia sostenida ≥25 FPS añade el **1€ original**,
trabajando en centímetros. Deja de añadirlo por debajo de 20 FPS o inmediatamente
si un intervalo excede 50 ms. Ambos filtros se mantienen actualizados para
evitar reinicios al cambiar. No utilizan objetivos, clics ni datos personales.
La política es `generic-cadence-stability-v2`; los perfiles personales conservan
su filtro anterior. La cola de cuadros no equivale al retraso de respuesta del
suavizado: la interfaz llama a esa métrica **Cola del filtro**.

La [auditoría sintética](../../docs/GENERIC_STABILITY_AUDIT.json) conserva el ruido
del filtro anterior a 8–15 FPS y reduce su dispersión P90 alrededor de un 15 %
a 25–30 FPS. Los 100 casos de desplazamientos de 25–250 px, ambos ejes y sentidos,
responden al 90 % en un máximo de 133,4 ms. Es un banco determinista de señales,
no una medición humana ni evidencia de que mejore el sesgo espacial. Reproducir:

```bash
tools/gaze-desktop/.venv-reference/bin/python tools/gaze-desktop/audit_generic.py
```

Fuente: [filtro 1€ de Casiez, Roussel y Vogel, CHI 2012](https://gery.casiez.net/1euro/).
Su implementación se conserva intacta, con revisión, hash y licencia en
`vendor/one-euro`. Parámetros fijos en cm: corte mínimo 5 Hz, beta 0,1/cm y
corte de derivada 1 Hz; elegidos con el banco sintético, no con la comprobación.
El CSV conserva la salida original, el filtro activo y la versión de la política.

Este modo no tiene una precisión demostrada en tus portátiles. El umbral de
150 px del ajuste personal no se da por cumplido al arrancar sin calibrar.
La comprobación opcional informa el error y guarda un diagnóstico numérico
sin entrenar ni promover este modo a perfil verificado. ETH-XGaze conserva su
procedimiento anterior con calibración o verificación personal.

Para la comparación experimental con la proyección binocular de PINTO, consulta
[la preparación independiente](../pinto-screen-eye-tracking/README.md). No se
mezclan sus estimaciones con las de Lingua ni se considera superior sin medir.

## Registro de entrevistas

El motor local sigue siendo la base. La comparación con la rama del equipo y
las funcionalidades recuperadas están en [COMPARACION_EYETRACKERS.md](../../docs/COMPARACION_EYETRACKERS.md).

1. Usa el modo **Sin calibrar** con geometría válida o un **Perfil verificado**.
   Ambos permiten **Iniciar / continuar registro**. La vista previa diagnóstica
   de un ajuste personal fallido no registra.
2. Escribe un nombre y pulsa **Crear escena** antes de cada tarea o cambio de
   pantalla. Crear una escena pausa el registro; inícialo cuando la persona esté
   preparada. Al hacer scroll, crea otra escena: el mapa usa coordenadas de
   pantalla y no conoce los elementos ni el desplazamiento de la web.
3. Usa **Pausar registro** o **Terminar registro** para detener la recogida sin
   perder muestras. La duración y el número de muestras permanecen visibles.
   Pausar el seguimiento, detener la cámara o iniciar otra calibración también
   detiene el registro. Ninguna de esas acciones lo reinicia automáticamente.
4. **Cambiar participante** conserva los registros anteriores y revoca la
   verificación. Puedes seguir en modo genérico o calibrar/verificar a la nueva
   persona. La geometría del equipo se conserva.
5. Elige una escena y activa **Mostrar mapa de calor**. Se puede consultar una
   escena anterior durante el registro de otra. Cada mapa acumula intervalos de
   señal válida antes del filtro visual, ponderados por tiempo. Pausas, pérdida
   de rostro e intervalos mayores de 350 ms no añaden tiempo; las coordenadas
   fuera de pantalla se conservan en CSV, pero no se dibujan en el mapa.
6. **Exportar registro CSV…** incluye todos los participantes y escenas: tiempos,
   coordenadas originales y filtradas en píxeles físicos, coordenadas originales
   normalizadas, celda 3×3 (`r1c1` a `r3c3`, o `fuera`), geometría del monitor,
   cálculo, espera del filtro, ventana y avisos de postura. **Exportar mapa PNG
   transparente…** guarda solo el mapa seleccionado, a la resolución del monitor
   de esa escena. No incluye capturas de la pantalla. La escala de colores se
   normaliza por escena; no compara tiempos absolutos entre mapas.
   El CSV incluye `tracking_mode`, `mapping`, `profile_id` y la geometría usada
   en modo genérico. El PNG añade participante, escena y modo en un rótulo;
   su nombre también identifica el modo.
7. El límite es **60 000 muestras** en memoria. Al alcanzarlo se detiene la
   recogida; exporta y después usa **Limpiar registros…**. Limpiar requiere
   confirmación y no elimina el perfil de calibración. **Cerrar la aplicación
   descarta los registros no exportados.** No hay guardado automático.

El mapa muestra densidad de señal estimada, no fijaciones detectadas ni pruebas
de atención. El overlay es transparente a clics. Conviene mantener el mapa
oculto mientras se estudia el comportamiento natural de la persona y revisarlo
después, para evitar que esa visualización dirija su mirada.

Cambiar de modo o aplicar otra geometría pausa el registro y separa la siguiente
recogida en otra escena. El selector de mapas solo cambia lo que se consulta;
la escena que recibe muestras sigue indicada en la cabecera y en Entrevista.

Los avisos de postura comparan geometría facial 2D con la calibración de
GazeFollower. Son orientativos: no corrigen coordenadas, no bloquean el registro
y no obligan a recalibrar. ETH-XGaze conserva su inferencia anterior y muestra
postura no disponible.

## Criterio de validación de la demostración

Las comprobaciones nuevas utilizan la política `demo-median-150-v1`:

- **Error mediano ≤150 píxeles físicos de pantalla**, incluyendo exactamente 150.
  Cada objetivo aporta su mediana y se calcula la mediana entre objetivos.
  Este límite no se escala con la diagonal del monitor.
- P90 >180 px, peor objetivo >270 px o dispersión P90 >50 px producen
  **advertencias**, sin rechazar por sí solos el ajuste.
- Siguen bloqueando una rutina incompleta, cobertura <85 %, cálculo mediano
  >200 ms y, en GazeFollower, espera adicional del filtro >150 ms.

Cambiar el criterio no aumenta la precisión del estimador. Los resultados
originales y filtrados siguen visibles. Los perfiles y diagnósticos anteriores
no se reescriben ni se aprueban retrospectivamente; el replay normal conserva
su política histórica. Reutilizar un perfil siempre requiere verificarlo en vivo.

**Para un perfil personal hace falta calibrar al cambiar de motor.** Los JSON anteriores
contienen proyecciones ETH-XGaze, no las 258 características MGazeNet, ni imágenes
para reconstruirlas. No se convierten como si fueran equivalentes. Esto no añade
una segunda ronda al procedimiento habitual.

## Referencia y adaptaciones

Archivos originales sin modificar de [GazeFollower v1.0.1](https://github.com/GanchengZhu/GazeFollower/releases/tag/v1.0.1),
commit `facea5c0400649aa8a6f4f89e9bea01e198d95aa`; hashes en el manifiesto.
SHA-256 del modelo público `base.mnn`:
`2f96b95275fe6d7b79e98df3237ebb96e15ef5522c96968f08167da7e1954a96`.

- **MediaPipeFaceAlignment original:** landmarks y rectángulos de cara/ojos.
- **MGazeNetGazeEstimator original:** RGB, tres recortes, espejo del ojo derecho,
  normalización y 258 características. No se estabilizan ni redibujan recortes.
- **SVRCalibration original:** RBF, C=1, gamma=0.005, epsilon=0.001 y 10 000
  iteraciones. Todas las muestras válidas del entrenamiento y sus etiquetas
  normalizadas, sin escalado añadido, rayos ni selección de regresores.
- **HeuristicFilter original:** se comparan ventanas de espera de 2, 1 y 0
  cuadros usando la cadencia observada durante el entrenamiento y pasos de
  25–250 px, ambos ejes/sentidos, con búfer lleno. Se elige la menor dispersión
  que no empeore el error mediano ni el peor objetivo respecto al selector
  anterior y responda en ≤150 ms adicionales. La selección usa entrenamiento;
  los nueve objetivos finales permanecen independientes. La política actual es
  `gazefollower-observed-cadence-v2`. Durante la ejecución se mantienen filtros
  originales en paralelo y se reduce la ventana si los timestamps excederían el
  presupuesto. La espera real y la ventana activa se muestran en el panel.
  Los perfiles históricos conservan su configuración; se guarda la política
  nueva al calibrar, sin convertir modelos existentes.

La adaptación conserva captura Linux, mensajes, rutina 16+9, rechazo de imágenes
inutilizables, persistencia y overlay. Convierte BGR→RGB una vez, como la cámara
de la versión publicada. Usa la resolución realmente recibida, sin reducción
global a 640×480. El cargador omite inicializadores de paquetes con efectos
laterales (cámara/directorios), pero carga intactas las clases originales.
El logger no escribe archivos. Los SVR se serializan mediante OpenCV XML, nunca
pickle.

La espera se mide con timestamps reales. El informe incluye P90 y máximo;
superar 150 ms también impide aprobar. Se aplica el criterio de demostración
descrito arriba. No hay snapping, recorte de coordenadas,
aprendizaje con clics ni movimiento del ratón. El halo es decorativo: no mide
incertidumbre ni certifica atención o comprensión.

## Motivo del cambio y límites

El JSON ETH-XGaze `20261129-214307` dio error mediano 40,58 px, P90 114,99 px,
máximo 189,37 px, dispersión 84,37 px y aproximadamente 7,66 fps. No pasó.
El sesgo era distinto por zona: no justifica aumentar una sensibilidad global.
La prueba anterior del filtro solo cubría saltos grandes; para 25–75 px podía
acumular más de 900 ms de respuesta simulada. Esto puede contribuir a la sensación
de tener que mirar más lejos, sin demostrar una causa única del error espacial.

GazeFollower tiene [publicación y evaluación con 31 participantes](https://doi.org/10.1145/3729410).
Se decidió reproducir componentes publicados y verificar su paridad. La primera
adaptación MGazeNet ya había incluido un candidato SVR; lo nuevo es recuperar
el procesamiento original completo, no afirmar que nunca se había usado SVR.
**El peso público es 7M; el artículo evalúa principalmente 32M**. Sus métricas en
centímetros/ventanas de fijación no equivalen al P90 en píxeles de este proyecto.
No se promete su precisión. No hay resultados humanos nuevos; sigue pendiente
la comprobación habitual en las cámaras. Postura e iluminación siguen influyendo.

Se revisaron también [JEO](https://github.com/JEOresearch/EyeTracker/tree/main/Webcam3DTracker)
(declara calibración multipunto incompleta),
[EyeTheia](https://github.com/patherstevenson/EyeTheia) y
[su evaluación](https://arxiv.org/html/2601.06279v1) (evidencia principalmente de
acuerdo izquierda/derecha y ajuste del modelo), y
[EyeTrax](https://github.com/ck-zhang/EyeTrax). Lo encontrado no demuestra mayor
precisión fina en nuestros equipos. El clon independiente de JEO permanece en
`tools/jeo-webcam3d` para las pruebas solicitadas.

## Perfiles y diagnóstico

Identidad `gazefollower-1.0.1-official-svr-v1`, perfiles esquema 1 y diagnósticos
esquema 6. Coexisten con los anteriores: se filtran por motor, cámara, geometría,
escala y hashes. El usuario elige el alias de la persona. Solo se guarda un
perfil tras aprobar en vivo.

El diagnóstico conserva características, tiempos y secuencias continuas durante
transiciones, entrenamiento y comprobación. No incluye imágenes ni vídeo, solo
se escribe por exportación explícita y no se incluye en Git. La comprobación
final no entrena ni elige el filtro.

```bash
tools/gaze-desktop/.venv-reference/bin/python tools/gaze-desktop/replay_diagnostic.py ruta/diagnostico.json
```

El replay no abre la cámara ni aprueba perfiles. **Recuperar diagnóstico para
vista previa…** requiere un JSON completo del mismo motor/configuración. No
habilita el overlay por sí solo. Los JSON ETH-XGaze se consultan con el intérprete
`.venv`; sus formatos antiguos conservan políticas congeladas.

## Verificación y licencias

```bash
bash tools/gaze-desktop/test.sh
bash tools/gaze-desktop/test.sh ethxgaze
python3 tools/gaze-desktop/check_ui.py
```

Se comprueban SVR/filtro frente a las clases originales, guardado/restauración,
retraso de pasos pequeños/grandes, replay, independencia de validación,
cancelación y arranque sin cámara. La imagen pública produce recortes idénticos
y diferencia máxima **0** en las 258 características respecto a la referencia.
Esto verifica implementación, no precisión humana.
La imagen es `tests/asset/example.jpg` del commit
`1e722b8e460086ee847bdecc19225bf48daff7da`, SHA-256
`edb7f2a23d069087a10b84a4a7cc17ab81cb24d7ea35ed17ab3a4287145757ed`.

GazeFollower, pesos, imagen y adaptaciones conservan **CC-BY-NC-SA 4.0** y
atribución a Gancheng Zhu y colaboradores. Licencia íntegra en
`vendor/gazefollower/LICENSE-CC-BY-NC-SA`; fuentes y hashes en
`vendor/gazefollower/reference-v1.0.1`. Las licencias del motor alternativo
permanecen en sus carpetas.

C7.5: motor/modo sin verificar visibles. C8.8: progreso, cancelación y conservación
del perfil. C4.5: resultados y fallos con texto, además del color.
