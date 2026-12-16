# Revisión de las observaciones de interfaz · v6 · 15/12/2026

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Esta página registra la primera revisión y las capturas de esa versión. Los ajustes posteriores de continuidad, contexto y movimiento reducido se describen en el [README](../../README.md#revisión-final-de-observaciones--15122026) y se comprueban en `tools/test_final_review_v6.py`.

Fuente de entrada: commit abd25ff, Actualizar interfaz a v6, recibido mediante git pull --ff-only desde origin/eyetrcaker-bamba. No había cambios locales en archivos versionados antes del pull.

Conclusión: el commit entrante mejoró la presentación, pero no resolvía todas las observaciones. Esta revisión corrige continuidad, geometría móvil, contexto lingüístico y agrupación. Los cambios se vinculan a fallos reproducibles o a la jerarquía solicitada.

Alcance: interfaz actual de correo y vocabulario, especialmente el modo de respuestas preparadas usado en las entrevistas. No se modificaron el motor del tracker, sus modelos o la calibración; se recolocó su mismo botón de mapa. Los HTA y documentos manuales entrantes permanecen intactos. Las entrevistas simuladas previas no se usan como evidencia de usabilidad.

Estado: correcciones aplicadas y verificadas técnicamente. Las afirmaciones sobre menor confusión o mejor aprendizaje deben comprobarse con usuarios; esta revisión no acredita aprobación docente ni calidad de respuestas de Qwen3 real.

## Revisión punto por punto

| Nº | Observación | Commit entrante | Corrección o conservación justificada |
|---|---|---|---|
| 1 | Inicio poco claro | Parcial: nombres de tareas y tarjetas más claros; el prompt seguía bajo todo el contenido en móvil. | Objetivo de aprender inglés explícito, campo con etiqueta visible y mensaje antes de las ideas en móvil. |
| 2 | Logo o título con demasiado énfasis | Resuelto en el commit entrante: marca de texto compacta, sin símbolo grande. | Se conserva la marca discreta. El título de la tarea y el mensaje tienen jerarquías distintas. |
| 3 | Dar más énfasis al trabajo con un correo | Parcial: el título decía trabajar con un correo, pero predominaba el material vacío. | Título de tarea persistente, estado del borrador y acceso plegable a correo/versiones; el intercambio ocupa el espacio principal. |
| 4 | Sugerencias demasiado planas | Mejorado: bloque diferenciado, explicación y acción principal. | Se conserva la sugerencia agrupada con el mensaje, con propósito, texto propuesto, explicación desplegable y botones de distinta prioridad. |
| 5 | Tarea y prompt con la misma jerarquía | Parcial: títulos y textarea distintos, pero faltaba una etiqueta visible del campo. | Tarea en cabecera, contexto debajo, respuesta en el área central y campo identificado como Tu siguiente mensaje. |
| 6 | No se explica que las sugerencias requieren clic | Resuelto en el commit entrante. | Se conserva Haz clic para preparar tu mensaje y Haz clic en Añadir a mi mensaje. Añadir, editar, descartar y deshacer conservan el control del envío. |
| 7 | Cambios bruscos de interfaz y pérdida de enfoque | Pendiente: después del primer envío el input quedaba a y≈969 px en una ventana de 900 px; había transiciones de hasta 1,3 s. | Solo se desplaza el intercambio; tarea y mensaje permanecen disponibles. Se conservan los nodos DOM de los turnos y del material sin cambios. Fundidos breves sin desplazar el compositor. |
| 8 | Mantener el enfoque en la palabra | Parcial: el material tenía la palabra, pero se perdía al desplazar. | Palabra y oración se mantienen en la cabecera de contexto; se actualizan al cambiar de palabra. Una consulta desconocida no hereda dedicated. |
| 9 | Cada respuesta aparece demasiado bruscamente | Parcial: el revelado palabra por palabra añadía hasta seis segundos de efecto. | Texto completo con fundido de 200 ms; las acciones no esperan una simulación de escritura. Se respeta movimiento reducido y el historial no vuelve a animarse. |
| 10 | Falta contexto en cada momento | Parcial: contexto y borrador estaban arriba y desaparecían al avanzar. | Tarea, etapa, palabra/oración o estado del correo permanecen visibles. El material se consulta en el mismo espacio; en recuperación se oculta deliberadamente y se puede revelar. |
| 11 | Feedback sobre cómo interpreta la IA la consulta | Parcial: había aviso por palabras clave, pero podía asociarse una ficha de otro contexto al abrir una etapa. | Se conserva la identificación de ejemplos preparados y el contexto de consulta. Si se escribe sobre otro tema, se distingue la práctica actual y se indica Cambiar tarea antes de continuar. Se bloquea la acepción preparada si la oración es distinta; se solicita contraste en lugar de afirmar otro significado. |
| 12 | Demasiados elementos; prompt y jerarquía poco claros | Parcial: el material abierto, varios textos repetidos y el botón flotante competían con el mensaje. | Material plegable, jerarquía visible y eliminación visual de accesos repetidos. Escenarios, versiones, etapas, historial y seguimiento siguen disponibles. El control del mapa se agrupa en las herramientas laterales y deja libre el envío. |
| 13 | Panel lateral muy separado; agrupación Gestalt insuficiente | Parcial: el lateral estaba agrupado, pero en 1440 px quedaban unos 195 px hasta el contenido. | Espacio de trabajo centrado con separación de 24 px. Dentro del lateral se distinguen accesos y contexto de la práctica; paso activo, origen y ramas conservan su identificación. |

## Evidencia y comprobaciones

- `verificacion.json`: resultados de seis tamaños reales (1920×1080, 1440×900, 1024×768, 768×1024, 390×844, 320×740), en claro y oscuro.
- Se comprueban caja y envío visibles, ausencia de solapamientos, contexto, conservación del DOM, revisión/deshacer, recuperación y protección frente a contextos léxicos diferentes.
- Regresiones: `test_focus_v6.py`, `test_studio_v5.py`, `test_learning_flow.py`, `test_navigation_scroll.py`, `test_chat_theme.py`, `test_idea_map_v6.py` y `test_local_tutor_report.py`.
- Se corrigió una dependencia de pruebas que comparaba escenarios con una carpeta ../v5 de otro equipo; ahora se contrasta con el commit entrante.
- La prueba de navegación mide ahora el desplazamiento del intercambio, en lugar de exigir que toda la página crezca. Mantiene las comprobaciones de accesibilidad de los controles.

### Inicio

![Captura actual: inicio](capturas/despues-1440-inicio.png)

### Correo

![Captura actual: correo](capturas/despues-1440-correo.png)

### Vocabulario

![Captura actual: vocabulario](capturas/despues-1440-vocabulario.png)

### Recuperacion

![Captura actual: recuperacion](capturas/despues-1440-recuperacion.png)

Última verificación: 2222 comprobaciones específicas en seis tamaños reales, en claro y oscuro. También pasaron focus_v6 (5 tamaños), studio_v5 (5), learning_flow (266 comprobaciones por cada uno de 3 tamaños), navigation_scroll (94 por cada uno de 3), chat_theme (9 escenarios en ambos temas y 4 tamaños), idea_map_v6 (5) y local_tutor_report (61 por cada uno de 3). Se verificaron enlaces de evidencia, sintaxis JS y ausencia de errores de diff. El tracker, tutor-data.js y el HTA Word entrante conservan los bytes de abd25ff.

## Límites de entrega

Los cambios están en el workspace, sin commit ni push nuevo. Las guías históricas de principios y las capturas de entrevistas anteriores no se regeneraron ni se presentan como evidencias de esta versión. El informe describe la aplicación vigente y sus capturas nuevas.
