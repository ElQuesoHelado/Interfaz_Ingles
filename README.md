# Lingua IA · práctica conversacional de inglés

Prototipo frontend local para **aprender inglés mediante correos académicos** y **vocabulario en contexto**, ampliado según `HTA_correo_vocabulario_v8` y el feedback docente recibido el 24/11/2026. El correo proporciona la situación para comprender, comparar, producir y reutilizar recursos del inglés.

El HTA describe el proceso ante contenido y expresiones que pueden desconocerse: identificar la dificultad, consultar, contrastar y probar un uso propio. Los textos y palabras preparados de la interfaz ilustran ese proceso; no son contenidos presupuestos por el análisis ni agotan sus alternativas.

Abre `index.html` o ejecuta `python3 -m http.server 8000` desde esta carpeta y visita `http://localhost:8000`. No hay dependencias de frontend, backend, claves ni llamadas a un LLM. El navegador guarda conversaciones, notas y versiones en localStorage; recupera las prácticas desde el icono de conversaciones, que abre un panel lateral izquierdo. La disponibilidad de almacenamiento en archivos locales depende del navegador; con HTTP se conserva por dirección y puerto.

El inicio es un chat vacío. Las ideas de inicio preparan un mensaje editable y las sugerencias contextuales pueden añadirse, editarse, ignorarse o descartarse. El usuario escribe hipótesis, producciones y explicaciones en el mismo chat. El menú y la etapa actual permanecen visibles al desplazarse. La ruta es opcional y sus etapas se pueden abrir desde ese indicador. El progreso describe actividad, no dominio.

**Seguimiento visual opcional:** motor de escritorio Linux/Wayland con GazeFollower v1.0.1 en CPU, usando sus componentes originales de estimación y filtro, con calibración SVR personal opcional. ETH-XGaze sigue disponible con `--backend ethxgaze`. Su overlay aparece sobre el navegador mientras la página continúa en GitHub Pages. Instalación: `bash tools/gaze-desktop/setup.sh`; inicio: `bash tools/gaze-desktop/run.sh`. Para crear un perfil personal al cambiar de motor se utilizan 16 + 9 puntos; también se puede usar el modo genérico sin ese ajuste. No graba vídeo ni modifica las conversaciones. El control **Mirada** enlaza la guía y conserva el motor del navegador en un desplegable experimental. [Instalación y uso](docs/SEGUIMIENTO_MIRADA_LOCAL.html) · [Arquitectura y verificación](tools/gaze-desktop/README.md). La precisión humana todavía debe medirse en ambos portátiles.

El panel local se organiza en **Seguimiento**, **Entrevista** y **Diagnóstico**. Al activar la cámara puede mostrar el punto **Sin calibrar**, con la salida genérica de MGazeNet y la geometría física de la pantalla; detecta el tamaño o permite indicar 14″, 15,6″ o una diagonal personalizada. La posición de webcam es editable. Permite registrar entrevistas y exportar CSV/mapas rotulados por modo. La calibración personal sigue disponible con 16+9 puntos, y el modo genérico tiene una comprobación opcional de nueve puntos que no lo entrena. El criterio espacial del perfil personal es mediana ≤150 píxeles físicos; no se considera demostrado para el modo genérico. [Comparación de los dos trackers y decisión](docs/COMPARACION_EYETRACKERS.md).

El modo genérico también admite ancho/alto físicos medidos y posición de la lente. A ≥25 FPS añade el filtro 1€ original sobre el heurístico; a baja cadencia conserva el anterior para no añadir retraso. La mejora sintética de dispersión no acredita precisión humana. Se preparó una [alternativa 3D PINTO aislada](tools/pinto-screen-eye-tracking/README.md), sin sustituir el motor local.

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

`index.html` carga `js/icons.js`, `js/tutor-data.js` y `js/tutor.js`; el diseño está en `css/style.css`. Los demás archivos JS corresponden a la implementación anterior y no se cargan. Las respuestas y reglas son material didáctico preparado. La revisión de texto arbitrario, evaluación automática de aprendizaje, diccionario en vivo y predicción generativa quedan fuera del prototipo.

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
