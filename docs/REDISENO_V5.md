# Lingua IA v5 · Fundamento y comparación con v2

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Fecha: 12/12/2026. Variante local creada desde `../v2`, conservada sin modificaciones. El alcance sigue siendo aprender inglés con correos y vocabulario contextual. Los HTA, las reglas didácticas, el backend Qwen3, las decisiones de revisión y el eyetracker se conservan.

## Qué cambia para quien practica

| Aspecto | v2 | v5 |
|---|---|---|
| Inicio | Pregunta central y compositor como un chat | Taller con dos entradas descriptivas y consulta libre |
| Navegación | Accesos de cabecera y mapa lateral | Accesos explícitos y mapa agrupados en una zona estable |
| Producción | Borrador entre mensajes anteriores | Versión actual visible junto a la práctica, sincronizada al aceptar o deshacer |
| Vocabulario | Contexto dentro del historial | Palabra y oración accesibles en el panel de material |
| Aportes | Burbujas a izquierda/derecha | Registro de práctica con rótulos, bloques y comparaciones |
| Sin ejemplos | Ocultar mensajes anteriores | Ocultar también el contenido del panel para evitar revelar el material |
| Pantalla pequeña | Una columna conversacional | Una columna con material plegado inicialmente y desplegable a petición |
| Tutor | Mock o Qwen3 | Los mismos modos; mock rotulado «Ejemplos preparados» |

Las tarjetas de inicio preparan el mismo mensaje editable de v2: no envían una consulta ni crean una actividad adicional. Los botones del panel llaman a las acciones existentes. El panel es una vista de lectura del estado actual, no un editor independiente ni una segunda copia persistida del correo. Cerrar el panel conserva el contenido.

## Fuentes académicas consultadas

Se revisaron las fuentes primarias enlazadas el 12/12/2026. `guiaPapers.md` conserva la selección histórica del equipo; sus atribuciones no verificadas no se convierten automáticamente en bibliografía confirmada. Las decisiones que siguen son adaptaciones al dominio lingüístico, no resultados experimentales de Lingua IA.

1. **Lehmann, F. y Buschek, D. (2024), Functional Flexibility in Generative AI Interfaces: Text Editing with LLMs through Conversations, Toolbars, and Prompts.** [Versión de autores v1](https://arxiv.org/abs/2410.10644v1). Examina conversación, funciones predefinidas y prompting en edición de texto. Motiva ofrecer accesos comprensibles junto a consulta libre. En v5: `.studio-links`, `#starter-actions` y acciones del panel. No se replica su editor ni se mide su efecto aquí.
2. **Zhao y colaboradores, LightVA: Lightweight Visual Analytics with LLM Agent-Based Task Planning and Execution.** [Artículo, versión revisada de 2025](https://arxiv.org/abs/2411.05651). Combina flujo de tareas, visualizaciones y chat. Adaptación: separar mapa, material y práctica, con el lenguaje natural como un canal más. En v5: `.studio-nav`, `#work-preview`, `#conversation`. No se incorpora su arquitectura multiagente ni se transforma la actividad en análisis de datos.
3. **Kazemitabaar y colaboradores (2024), Improving Steering and Verification in AI-Assisted Data Analysis with Interactive Task Decomposition. UIST 2024.** [PDF de los autores](https://advait.org/files/kazemitabaar_2024_steering.pdf). Estudia formas de intervenir y verificar resultados por pasos o fases. Adaptación: ubicación visible, ruta voluntaria, antes/después y acceso a versiones junto al texto. Se mantienen las cuatro etapas existentes; no se reescribe el HTA ni se añade una secuencia obligatoria. El estudio original trata análisis de datos; sus resultados no demuestran aprendizaje de inglés.
4. **Amershi y colaboradores (2019), Guidelines for Human-AI Interaction. CHI 2019.** [Publicación y artículo](https://www.microsoft.com/en-us/research/publication/guidelines-for-human-ai-interaction/). Propone 18 pautas de interacción con IA. Orienta la claridad de las capacidades, la corrección y el control del usuario. En v5 se conservan la distinción mock/Qwen3, los errores y reintentos del tutor, aceptar/conservar/deshacer y las versiones. Estas pautas complementan la matriz del curso; no sustituyen sus 71 condiciones.
5. **Han y colaboradores (2023), RECIPE: How to Integrate ChatGPT into EFL Writing Education.** [Artículo](https://arxiv.org/abs/2305.11583). Presenta una plataforma de revisión de escritura en inglés como lengua extranjera y conversaciones que incorporan lo aprendido por el estudiante. Motiva mantener visibles producción, revisión y reflexión. En v5 la producción tiene una superficie propia; se conservan las explicaciones e intentos existentes. No se incorporan calificaciones ni se acredita dominio.

## Principios del proyecto y evidencia

| Principios | Decisión concreta | Evidencia |
|---|---|---|
| C1.1, C8.5, C8.6 | Accesos con propósito y verbos específicos | `.starter`, `.studio-link`, acciones de `#work-preview` |
| C1.2, C2.1, C3.4 | Zonas consistentes para navegar, practicar y consultar material | `.studio-nav`, `#conversation`, `#work-preview` |
| C3.8, C4.5 | Rótulos junto al contenido; gramática y tono escritos | `.paper-meta`, `.diff-line`, `.badge` |
| C5.1, C7.1 | Mantener el texto actual cerca de la revisión para poder contrastar | `renderWorkPreview()`, `.work-document`, `.correction-card` |
| C6.3, C6.7, C6.9 | Tipografía del sistema, lectura alineada y títulos con jerarquía | `css/studio.css`, `.practice-record-heading`, `.contribution-label` |
| C6.10, C6.11 | Material plegable, sin métricas decorativas; explicaciones bajo demanda | `#work-panel`, `.rule`, `#learning-plan` |
| C7.5, C8.3 | Mantener tarea y etapa actuales; abrir no acredita aprendizaje | `.task-navigation`, `#stage-position` |
| C7.10 | Ocultar material durante recuperación, con retorno voluntario al apoyo | `renderWorkPreview()`, `.recall-hidden`, `reveal-support` |
| C8.2 | Mostrar el efecto de aceptar y deshacer, conservando versiones | `.work-document`, `accept`, `undo-correction`, `restore` |

El panel conserva una porción del texto que también existe en el registro. Esto favorece la comparación, pero puede añadir competencia visual: C6.11 se valora **Parcial** en v5 hasta observar su uso con estudiantes. Se puede plegar y comienza cerrado en pantallas de hasta 900 px. También siguen pendientes las comprobaciones de lectura y percepción de la guía. No se afirma cumplimiento total de los 71 principios ni mejora empírica.

## Comparación reproducible

1. Ejecutar `python3 start.py` desde `../v2` y abrir `http://localhost:8002`.
2. Ejecutar `python3 start.py` desde `v5` y abrir `http://localhost:8005`.
3. En ambas, explorar el ejemplo «Revisar un correo pegado» y enviarlo. Comparar ubicación del texto, propuestas y versiones. Aceptar Gramática, deshacer y recuperar el original.
4. Abrir vocabulario, escribir una hipótesis y contrastar. Comprobar qué contenido queda visible durante el intento sin definición.
5. Retomar desde conversaciones y explorar otra rama del mapa. Repetir en móvil.

Los puertos mantienen almacenamientos de navegador separados: cada variante conserva sus prácticas sin compartirlas automáticamente. Para comparar conviene comenzar con el mismo ejemplo en las dos. La cámara no se activa al abrir ninguna variante.

## Límites y validación

Las pruebas de navegador comprueban funciones y geometría; no miden aprendizaje. Las pruebas del tutor y del eyetracker usan respuestas y muestras simuladas: no acreditan la calidad de Qwen3 ni la precisión real de la webcam. Los Word/PDF de HTA y las presentaciones heredadas describen la versión anterior; se conservan como referencia, no se presentan como documentación visual de v5. La guía de principios sí se regenera con capturas de esta variante.

### Resultados de comprobación

- Flujo de aprendizaje: 266 comprobaciones por tamaño, en 1440, 390 y 320 px.
- Navegación y desplazamiento: 94 comprobaciones por tamaño, en 1440, 390 y 320 px.
- Tutor/reporte en navegador: 25 comprobaciones por tamaño, en 1440, 390 y 320 px.
- Backend: siete pruebas unitarias; reporte y 59 comprobaciones de integración de mirada.
- Guía: 71 condiciones, matriz original 44/27 intacta, autoría y 44 selectores presentes. Word, PDF y HTML regenerados con capturas de v5. Valoración: 44 aplicados, 10 parciales, tres pendientes, dos excluidos y 12 no aplicables.
- La prueba heredada `test_hta_complete.py` falla en su primera expectativa de sugerir «Dear Professor». Se reprodujo el mismo fallo con el código original de v2 en una carpeta temporal. Exige la ampliación histórica `tutor-hta` que el index actual no carga. Se registra como limitación heredada; no se altera el alcance para hacerla pasar.
- Vista del taller: pruebas adicionales a 1440, 1024, 768, 390 y 320 px para sincronización del borrador al aceptar/deshacer/restaurar, apertura del panel sin registrar aprendizaje, ocultación durante recuperación y ausencia de desbordamiento.
- La ejecución de `python3 start.py` dentro del entorno del agente fue impedida al abrir el puerto por `Operation not permitted`. Ejecutar el comando en la terminal del usuario para acceder a http://localhost:8005. El modo de ejemplos y la página de comparación también se pueden abrir como archivos locales.

### Atajo de demostración

El botón discreto **Insertar ejemplo** (`[data-action="insert-example"]`) coloca el correo de revisión preparado en el campo de escritura. Es editable y no se envía automáticamente. No sustituye un mensaje ya escrito. Al enviar, el flujo existente guarda el original; aceptar una sugerencia añade una versión y **Comparar versiones** permite contrastarlas o recuperar una anterior. El material se identifica como ejemplo, sin atribuirle autoría real ni evidencia de aprendizaje.
