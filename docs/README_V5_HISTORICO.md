# v5 · Taller de inglés

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Variante de presentación creada desde `../v2`, que permanece intacta. Conserva las tareas, el motor de práctica, Qwen3 y el seguimiento de mirada.

```bash
cd /home/misaelp/5to/IHC/v5
python3 start.py
```

Abrir **http://localhost:8005**. Para contrastar, ejecutar `python3 start.py` en `../v2` y abrir **http://localhost:8002**. Cada puerto conserva sus propias conversaciones.

**Insertar ejemplo**, en la esquina del campo de escritura, prepara el correo en cinco pasos: contexto, saludo, petición, otra frase para revisar y cierre con firma. Cada botón **Añadir** incorpora solo la siguiente parte; puedes editar o cerrar la guía sin perder lo escrito. El ejemplo no se envía automáticamente. Al terminar, envía, acepta una sugerencia y abre **Comparar versiones**. Si ya hay texto, el botón lo conserva.

La guía de principios fue reevaluada el 13/12/2026: **43 aplicados, 13 parciales, 2 pendientes y 13 no aplicables**. Mirada se excluye de la evaluación y de los recortes. El Word usa **Times New Roman 11 pt**; el PDF usa Liberation Serif 11 pt porque Times New Roman no está instalada en el entorno de generación. Cada ficha conserva la condición original, una explicación breve y un recorte pequeño de evidencia; la matriz original no se modifica. Fuente de la revisión: `docs/evaluacion-principios-v5.json`. Capturas: `python3 tools/generate_principle_crops.py`; después regenerar HTML/Markdown, Word y PDF con los tres generadores habituales.

La v5 presenta accesos y mapa de ideas, una mesa de práctica y el correo o contexto de vocabulario en un panel plegable. El material se oculta al practicar sin ejemplos. En móvil comienza plegado.

- [Fundamento, cinco papers verificados y correspondencia con los principios](docs/REDISENO_V5.md)
- [Comparación visual con v2](comparar.html)
- [Guía de los 71 principios actualizada](GUIA_PRINCIPIOS_IHC.html)

Los entregables históricos de HTA y presentación se conservan como referencia de v2. La documentación heredada siguiente describe su contexto; las decisiones de presentación de v5 están en el documento anterior.

## Subir esta variante

La rama preparada es `eyetrcaker-bamba`, basada en el historial de v2, con el remoto original del proyecto. Desde esta carpeta:

```bash
git push -u origin eyetrcaker-bamba
```

---

# v2 · Tu interfaz con tu eyetracker WebGazer

Esta carpeta parte de tu interfaz `cb62616` (incluye el mapa de ideas) y de `/home/misaelp/5to/IHC/eyetracker`. No carga el seguimiento WebEyeTrack/BlazeGaze de main.

Ejecuta desde esta carpeta:

```bash
python3 start.py
```

Abre http://localhost:8005. **El modo predeterminado es Mockeado · diseño original**, con sus tarjetas y respuestas inmediatas. Qwen3 sigue disponible como opción en el selector Tutor del pie. El servidor no inicia Ollama ni descarga modelos al arrancar; solo lo hace si seleccionas **Qwen3 local** y hace falta prepararlo. Entonces descarga `qwen3:1.7b` (~1,4 GB, solo la primera vez) y crea `lingua-qwen3:1.7b`. Para la opción Qwen3 necesitas Ollama instalado y espacio adicional para el modelo. El modo mockeado funciona sin Ollama. La interfaz muestra el estado de la descarga; su avance aparece en la terminal. Para usar otro puerto: `python3 start.py --port 8003`. Para preparar Qwen3 anticipadamente: `python3 start.py --prepare-model`.

El tutor usa el modelo preentrenado Qwen3, instrucciones pedagógicas y ejemplos extraídos de los mocks. **No se han modificado sus pesos ni se ha hecho fine-tuning.** `llm/tutor.py` define las reglas y selecciona fichas relacionadas con la consulta; `llm/examples.json` conserva el material original de `js/tutor-data.js`; `llm/Modelfile` configura el modelo derivado. Puedes regenerar la copia de las fichas tras editar el material:

```bash
node -e 'global.window={};require("./js/tutor-data.js");require("fs").writeFileSync("llm/examples.json",JSON.stringify(window.TutorData,null,2)+"\n")'
```

Las consultas van a un backend Python local y de allí a Ollama en `127.0.0.1:11434`. El historial reciente, el borrador y la etapa actual se envían al modelo; no se envían imágenes de cámara ni muestras de mirada al LLM. El backend no necesita paquetes de pip. En el pie puedes elegir **Mockeado · diseño original** o **Qwen3 local**. Los apoyos y fichas de los botones siguen disponibles como material didáctico. Las respuestas del chat en modo local y la revisión del borrador son generadas; los fallos muestran un botón para reintentar, sin sustituir silenciosamente la respuesta por un mock. La velocidad y la calidad requieren probarse con el equipo y las consultas reales.

Pulsa **Mirada → Comenzar y calibrar**, permite la cámara y sigue los 9 puntos de calibración y 5 de validación. Después cierra el panel para probar el chat. El punto aparece tras aprobar la validación. **Ocultar punto / Mostrar punto**, en la cabecera, y **Mostrar punto de mirada**, en el panel, controlan solo el indicador: no detienen la cámara ni el registro. El estado de cámara y registro permanece visible en sus controles. Abre Mirada para iniciar/detener el registro, exportar CSV o apagar la cámara. Cerrar el panel mantiene activa la cámara. Calibra por persona y después de cambiar el tamaño de la ventana.

Requiere internet para descargar WebGazer y sus modelos. Para instalar los recursos locales: `python3 eyetracker/setup_vendor.py`. También puedes abrir http://localhost:8005/eyetracker/ para comparar el laboratorio original sin integración.

`eyetracker/app.js` y `core.js` conservan el original; `eyetracker/integration.js` adapta los IDs, las rutas, el panel y el mapa a la interfaz. Los datos del CSV siguen en memoria y se pierden al recargar. El mapa usa densidad localizada: azul/cian en zonas de menor concentración, amarillo/rojo en las de mayor concentración y transparencia donde no hubo muestras. La superposición en la pantalla comienza desactivada para no alterar la tarea; el reporte del panel siempre permite consultar el mapa. Los colores son relativos a la selección y no representan precisión ni comprensión.

En **Reporte de atención** selecciona participante, vista y **Primer minuto**, **Segundo minuto**, etc., o escribe **Desde/Hasta** en segundos y pulsa **Aplicar intervalo**. El tiempo mide registro activo: las pausas no cuentan. Cada intervalo incluye su inicio y excluye su fin. **Ver todo** recupera el registro completo para la vista seleccionada. Al desplazar, cambiar de conversación o rama, modificar el contenido del chat o redimensionar, se inicia otra vista; las vistas anteriores siguen disponibles en el reporte. El CSV incluye coordenadas, desplazamiento, vista, minuto, segmento de registro y número de mirada.

**Recorrido numerado** muestra el orden de miradas y su duración aproximada. Agrupa muestras a menos de 55 px, sin huecos de más de 250 ms y con al menos 120 ms de duración. Es una heurística, no detección científica de fijaciones. No mezcla participantes, vistas ni segmentos separados por una pausa. Las muestras sobre el panel de control se etiquetan `controles` y se excluyen del mapa y del recorrido. **Exportar intervalo CSV** exporta solo la selección; **Exportar CSV** conserva todos los registros. Los datos se mantienen en memoria y se pierden al recargar. No se guarda calibración entre aperturas.

El código incorporado de Mirada Lab conserva su licencia GPL-3.0-or-later y atribuciones en `eyetracker/LICENSE` y `eyetracker/THIRD_PARTY_LICENSE.md`.

**Mostrar mapa de calor** queda siempre disponible como botón flotante y dentro de Mirada. Permite mostrar u ocultar la superposición antes, durante o después del registro, sin cambiar el participante, recorrido ni intervalo seleccionados. El botón **Aplicar intervalo** muestra directamente ese periodo sobre la interfaz; **Ver todo** recupera todo el tiempo del recorrido seleccionado. **Todo el recorrido** reúne todas las vistas del participante y también puedes elegir una vista individual. Las posiciones se acumulan en coordenadas relativas de pantalla y permanecen visibles al desplazar o cambiar el contenido. **Cobertura del punto** ajusta el radio entre 30 y 300 px, con 150 px de inicio; cada punto conserva su centro caliente y añade un halo frío ligeramente más amplio, con un borde transparente gradual. Sin muestras, el mapa queda transparente. Estos ajustes visuales conservan las muestras originales. **Descargar mapa de calor PNG**, en el reporte, guarda únicamente las muestras del participante, recorrido e intervalo aplicados y respeta la cobertura actual. El PNG tiene fondo transparente y la resolución de la ventana registrada; el nombre identifica participante e intervalo. No incluye una captura de la interfaz. Sin muestras dibujables en la selección, el botón queda deshabilitado.

El documento `HTA_INTERFAZ_MOCKEADA_LINGUA_IA_V1.pdf` y su Word presentan primero el HTA completo y limpio, con 83 nodos y 20 planes. El orden vigente es preparación, vocabulario y correo; la antigua tarea de continuidad fue retirada. Después, la sección 4 reúne las estimaciones de tiempo para los mismos 83 nodos, usando sus identificadores originales y sin mezclar tiempos en el HTA. La sección 5 conserva las entrevistas y las cinco imágenes añadidas manualmente. El generador preserva este Word editado y utiliza sus imágenes para el PDF; no reconstruye el Word desde cero. Las operaciones breves indican su tiempo incluido en la tarea superior. Los rangos consideran alternativas, apoyos opcionales y repeticiones; no se suman padres e hijos. Son estimaciones para planificar una práctica, sin mediciones de usuarios. Regenerar con `python3 tools/build_hta_interfaz_mockeada.py`; fuente: `docs/hta_interfaz_mockeada_v1/contenido.json`.

---

# Lingua IA · práctica conversacional de inglés

Prototipo frontend local para **aprender inglés mediante correos académicos** y **vocabulario en contexto**, ampliado según `HTA_correo_vocabulario_v8` y el feedback docente recibido el 24/11/2026. El correo proporciona la situación para comprender, comparar, producir y reutilizar recursos del inglés.

El HTA describe el proceso ante contenido y expresiones que pueden desconocerse: identificar la dificultad, consultar, contrastar y probar un uso propio. Los textos y palabras preparados de la interfaz ilustran ese proceso; no son contenidos presupuestos por el análisis ni agotan sus alternativas.

Para el tutor generativo ejecuta `python3 start.py` y visita `http://localhost:8005`. Abrir `index.html` directamente conserva el modo de ejemplos preparados. No hay dependencias de frontend ni claves de API; el backend usa la biblioteca estándar de Python y Ollama local. El navegador guarda conversaciones, notas y versiones en localStorage; recupera las prácticas desde el icono de conversaciones, que abre un panel lateral izquierdo. La disponibilidad de almacenamiento en archivos locales depende del navegador; con HTTP se conserva por dirección y puerto.

El inicio es un chat vacío. Las ideas de inicio preparan un mensaje editable y las sugerencias contextuales pueden añadirse, editarse, ignorarse o descartarse. El usuario escribe hipótesis, producciones y explicaciones en el mismo chat. El menú y la etapa actual permanecen visibles al desplazarse. La ruta es opcional y sus etapas se pueden abrir desde ese indicador. El progreso describe actividad, no dominio.

Puedes preguntar por asuntos (`request for`, `question about`), saludos (`Dear`, `Hi`), peticiones (`can`, `could`, sujeto y verbo), razón/finalidad (`because`, `to + verbo`) y cierres (`Best regards`, `Thanks`). También están en **Explorar expresiones del inglés** dentro del chat y en **Explorar ejemplos**. Cada apoyo permite una producción y explicación propias, recuperación sin ejemplos y transferencia de ese mismo recurso. Practicar una expresión conserva aparte el borrador del correo.

- [Guía de demostración y mensajes exactos](guia.md)
- Entrega basada en el **HTA v11**: [presentación editable (191 diapositivas)](PRESENTACION_HTA_V11_INTERFAZ.pptx) · [informe Word editable](INFORME_USUARIOS_HTA_V11_INTERFAZ.docx) · [fuente Markdown](INFORME_USUARIOS_HTA_V11_INTERFAZ.md) · [HTA v11 original](HTA_correo_vocabulario_v11.pdf). La presentación y el Word conservan las 309 tareas y los 75 planes completos del v11, con el análisis de usuarios en los nueve apartados a)–i) del HTA v8. Las diapositivas se generan directamente del DOCX, mantienen el orden, todos los párrafos, las sangrías de la jerarquía y las 17 capturas. [Versión HTML para visualizar](PRESENTACION_HTA_V11_INTERFAZ.html). El Word incorpora 17 capturas únicas: pantallas compartidas y vistas complementarias de inicio, ejemplos, historial, etapas y móvil. Regenerar con `python3 tools/build_informe_hta_v11_interfaz.py` y `python3 tools/build_slides_from_docx.py`.
- [Revisión del HTA, planes complementarios y trazabilidad](docs/REVISION_HTA_Y_TRAZABILIDAD.md)
- HTA v8 con enfoque de aprendizaje de inglés mediante tareas: [PDF](HTA_correo_vocabulario_v8.pdf) · [Word editable](HTA_correo_vocabulario_v8.docx) · [Fuente y regeneración](docs/hta_v8/LEEME.txt). Documentación e interfaz ampliadas el 26/11/2026; la cobertura y sus límites se detallan en la revisión.
- [Ideas de papers y límites de su adaptación](guiaPapers.md)
- [Guía vigente de los 71 principios](GUIA_PRINCIPIOS_IHC.html) · [Word editable](GUIA_PRINCIPIOS_IHC.docx) · [Markdown](GUIA_PRINCIPIOS_IHC.md) · [PDF](GUIA_PRINCIPIOS_IHC.pdf). Cada ficha presenta **Principio → Por qué → Captura → Principios relacionados**, con las capturas incorporadas y una explicación de cada relación. Los casos excluidos o no aplicables explican por qué no corresponde una captura demostrativa.
- Fuente de la guía: [Matriz de reglas y condiciones en Word](Matriz_reglas_condicion_Lingua_IA.docx) · [PDF](Matriz_reglas_condicion_Lingua_IA.pdf). Cada condición se conserva completa y se contrasta con la interfaz actual, manteniendo separadas la clasificación original y la valoración nueva.
- [Capturas actuales](docs/screenshots/actual/)
- [Guía anterior preservada](docs/originales/principios-anterior/)

## Código activo

`index.html` carga `js/icons.js`, `js/tutor-data.js` y `js/tutor.js`; el diseño está en `css/style.css`. Los demás archivos JS corresponden a la implementación anterior y no se cargan. Los ejemplos y apoyos conservan material didáctico preparado. El chat local y la revisión del borrador usan Qwen3 con ese estilo. Sus respuestas pueden contener errores; no constituyen una evaluación automática de aprendizaje ni un diccionario verificado.

## Comprobación y regeneración

```bash
python3 tools/test_navigation_scroll.py
python3 tools/test_learning_flow.py
python3 tools/test_guide_integrity.py
python3 tools/generate_screenshots.py
python3 tools/build_guides.py
python3 tools/build_guide_docx.py
python3 tools/build_pdf.py
```

Ejecutar secuencialmente: las comprobaciones de navegador comparten un archivo temporal. Requieren Firefox; el PDF usa pdflatex. El Word usa únicamente la biblioteca estándar de Python y contiene textos editables e imágenes incrustadas. Las relaciones de diseño se editan en `docs/relaciones-principios.json`; los tres generadores comparten el contenido de `tools/build_guides.py`. Las pruebas recorren la app real a 1440, 390 y 320 px. No sustituyen una evaluación con estudiantes.

Presentación corregida: [PowerPoint](PRESENTACION_HTA_V11_CORREGIDA.pptx) · [PDF de revisión](PRESENTACION_HTA_V11_CORREGIDA.pdf). Se corrigieron los tipos de contenido internos del PPTX; el PDF se genera desde sus textos, imágenes y posiciones mediante `python3 tools/render_presentation_pdf.py`.

Nueva versión del Word: [Informe v2 en orden del HTA](INFORME_USUARIOS_HTA_V11_INTERFAZ_V2_ORDEN_HTA.docx). Ordena las tareas 1.1–1.7 y 2.1–2.6, con 17 capturas colocadas junto a la primera tarea que ilustran y enlaces internos desde tareas que comparten pantalla. Regenerar con `python3 tools/build_word_v2_orden_hta.py` después del informe base.

Actualización del Word v2: se sustituyeron todos los enlaces «Ver captura» por la imagen incrustada junto a la tarea. Contiene 24 inserciones de imagen (17 archivos únicos), conservando el orden del HTA. Regenerar con `python3 tools/build_word_v2_orden_hta.py`.

PDF y Word v2 con logo de Lingua IA en portada y capturas corregidas: `INFORME_USUARIOS_HTA_V11_INTERFAZ_V2_ORDEN_HTA.pdf` / `.docx`. Regenerar con `python3 tools/build_informe_v2_pdf.py` para conservar logo y PDF. Se recapturaron `07_aprendizaje.png` y `17_ejemplos_separados.png` mostrando el panel completo y `15_razon_finalidad_movil.png` mostrando la comparación completa. El PDF divide las capturas largas en partes consecutivas para facilitar su lectura.

## Comprobación del tutor local y del reporte

```bash
python3 tools/test_llm_backend.py
node eyetracker/tests/report.mjs
node eyetracker/tests/run-integration.mjs
python3 tools/test_local_tutor_report.py
```

Las pruebas del backend simulan Ollama sin descargar el modelo ni abrir puertos. Las de Firefox ejercitan el DOM y los canvas reales con respuestas y muestras simuladas, en 1440, 390 y 320 px. No comprueban calidad del modelo ni precisión de la webcam. Ejecuta las pruebas de Firefox secuencialmente porque comparten un archivo temporal.
