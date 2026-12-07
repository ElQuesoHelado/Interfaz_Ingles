# Comparación de seguimiento de mirada · 6 de diciembre de 2026

Actualización posterior a la comparación: el local permite ahora estimación
genérica sin calibración personal con la geometría del equipo, conservando
GazeFollower y su conversión original cm→px. El modo genérico permite registrar
datos identificados como «Sin calibrar»; el perfil verificado y los formatos
históricos se conservan. No se ha medido la precisión humana del modo genérico.
El panel se agrupa en Seguimiento, Entrevista y Diagnóstico. Ver la
[guía vigente](../tools/gaze-desktop/README.md#geometría-y-modo-sin-calibrar).

**Decisión: mantener el tracker local de GazeFollower como base y recuperar las
funciones útiles de la rama del equipo.** Esta es una decisión de arquitectura,
trazabilidad y uso sobre la página actual; no demuestra mayor precisión humana.
No se mezclaron predicciones de los dos estimadores ni se fusionó esa rama.

Se revisó `origin/feat/mi-eyetracker-webgazer` en
`17b79c7264bdc2ef2d6530d6cc47564ccbe4ba90`, especialmente
`eyetracker/{README.md,app.js,core.js,integration.js,dependencies.json}`.
Su base incluye también cambios del tutor ajenos a esta comparación.

| Aspecto | Local, elegido como base | Rama WebGazer revisada |
|---|---|---|
| Estimador | GazeFollower v1.0.1: MGazeNet y SVR originales; ETH-XGaze como alternativa separada | WebGazer 3.5.3, commit `b12701dd7b6d7b00d4b8dbebf87fdec840c24999` |
| Ejecución | CPU en Python; overlay GTK4 sobre cualquier página de la pantalla seleccionada | Navegador; servidor HTTP local o recursos distribuidos por CDN |
| Instalación | Dependencias nativas y entorno aislado; Niri/KDE Wayland | Menos instalación inicial; navegador compatible con webcam/WASM |
| Calibración | 16 objetivos, muestras y cadencia guardadas numéricamente | 9 objetivos, 5 fotogramas distintos por objetivo |
| Validación independiente | 9 objetivos, incluidos bordes; reutilización con 5 puntos | 5 objetivos interiores; mínimo 5 predicciones por objetivo |
| Criterio espacial | Ahora: mediana entre objetivos ≤150 píxeles físicos | Media de error de muestras ≤12 % de la diagonal de ventana CSS |
| Suavizado | Filtros originales; espera medida, selección durante entrenamiento y presupuesto de respuesta | Kalman de WebGazer más suavizado visual adicional por fotograma |
| Perfiles | Versionados por motor, persona y geometría; requieren comprobación en vivo | Se pierde la calibración al cerrar |
| Registro antes de este cambio | Diagnóstico técnico del ajuste | Participantes, CSV, límite de muestras, mapa de calor y estímulo de imagen |
| Postura | Ahora: aviso facial 2D orientativo para GazeFollower | Guardas 2D; cambio persistente invalida calibración y detiene registro |

En 1920×1080, el 12 % de la diagonal equivale aproximadamente a **264 px** si la
ventana CSS ocupa ese tamaño. No es comparable directamente con 150 px físicos:
cambian unidad, estadístico, posiciones y número de objetivos. Aprobar con un
criterio más tolerante no demuestra que un estimador sea más preciso.

## Funciones incorporadas al tracker local

- Inicio, pausa y finalización explícitos del registro, duración y contador.
- Participantes anónimos por apertura (`P001`, `P002`…), con verificación revocada
  al cambiar de persona y conservación de registros anteriores.
- Escenas manuales para separar tarea, pantalla o cambio de scroll.
- CSV con coordenadas originales y filtradas, tiempos, coordenadas normalizadas,
  región 3×3, geometría, latencia, ventana del filtro y avisos de postura.
- Mapa de calor por participante/escena, visualización sobre la pantalla y
  exportación PNG transparente. En la rama era densidad de muestras; aquí se
  ponderan intervalos de señal válida para reducir la dependencia de los FPS.
- Límite de 60 000 muestras, exportación explícita y limpieza confirmada.
- Aviso de postura con extremos de ojos, nariz y mentón. No se aplica como
  corrección de mirada ni se fuerza una nueva calibración por el aviso.

No se necesita cargar una imagen de estímulo en una segunda aplicación para
observar Lingua IA: el overlay actúa sobre la página abierta. El mapa no conoce
el DOM ni sigue contenido al hacer scroll. Hay que crear una escena nueva antes
de registrar otra disposición; los mapas usan normalización de color relativa
por escena y no representan fijaciones detectadas.

La recogida ocurre en el motor antes de agrupar actualizaciones del panel. La
reducción de cuadros que se muestran en la interfaz no descarta muestras del
registro. No se guarda vídeo ni se capturan pantallas. Los datos permanecen en
memoria hasta una exportación solicitada.

## Cambio de dispersión y validación

La política `gazefollower-observed-cadence-v2` compara las ventanas originales
de 2, 1 y 0 cuadros con los tiempos del entrenamiento. Elige menor dispersión
sin empeorar error mediano ni peor objetivo respecto al selector anterior, y
comprueba respuesta de 25–250 px en ambos ejes y sentidos dentro de 150 ms.
Si bajan los FPS, el filtro adaptativo reduce su ventana según timestamps. Las
clases originales permanecen intactas en los perfiles personales.
Los perfiles anteriores conservan su filtro y los nueve puntos finales no
entrenan ni eligen parámetros.

En el modo genérico posterior se añade 1€ original sobre el heurístico a cadencia
sostenida ≥25 FPS; a <20 FPS o intervalos >50 ms se conserva el heurístico solo.
La selección depende de timestamps, sin objetivos ni ajuste personal. El banco
[sintético reproducible](GENERIC_STABILITY_AUDIT.json) reduce P90 ≈15 % a 25–30 FPS,
conserva el anterior a 8–15 FPS y responde al 90 % en ≤133,4 ms en 100 casos de
25–250 px. No es una medición de precisión humana. El modo genérico permite
medir ancho/alto físicos y posición de la lente para corregir la conversión.

Se preparó además [PINTO Screen Eye Tracking](../tools/pinto-screen-eye-tracking/README.md)
como aplicación aislada. Build, typecheck y 35 pruebas originales pasaron sin
abrir cámara. Sus mallas oculares y proyección binocular son una alternativa
concreta, pero dependen de supuestos de FOV y dimensiones de cabeza; además
recortan coordenadas a [0,1]. No se mezclan con Lingua ni se asume que mejoren
precisión sin una comparación humana equivalente.

La política `demo-median-150-v1` exige mediana ≤150 px físicos. P90, máximo y
dispersión son advertencias. Siguen bloqueando cobertura insuficiente, rutina
incompleta, cálculo lento o espera excesiva del filtro. Los informes antiguos
mantienen sus criterios en el replay y nunca se aprueban retrospectivamente.

## Evidencia y límites

En el código revisado de la rama pasaron **55 pruebas JavaScript, 59 de
integración y 4 de Python**, aisladas fuera de la rama de trabajo. En el local
pasaron **33 pruebas de referencia y 68 del motor alternativo y funciones
compartidas**, además de **61 comprobaciones gráficas con cámara apagada**.
La imagen pública de referencia conserva recortes idénticos y diferencia máxima
cero en las 258 características. Estas pruebas comprueban implementación,
protocolo y conservación de datos; no comparan precisión con personas.

No existe todavía una comparación de ambos trackers con las mismas personas,
cámaras y condiciones. No se afirma que el cambio de ventana elimine el ruido
fisiológico, la falta de detalle ocular o el error sistemático. La calibración
habitual 16+9 sigue siendo la comprobación independiente en vivo, sin rondas
adicionales.

Referencias de los componentes: [GazeFollower v1.0.1](https://github.com/GanchengZhu/GazeFollower/releases/tag/v1.0.1)
y [WebGazer](https://github.com/brownhci/WebGazer). Se reutilizaron conceptos de
interacción de la rama del equipo mediante adaptadores locales; no se añadió
WebGazer como dependencia del motor nativo. Se conservan las licencias y la
atribución de los componentes vendorizados. C7.5, C8.8 y C4.5 respaldan modos,
control explícito, conservación y avisos expresados también con texto.
