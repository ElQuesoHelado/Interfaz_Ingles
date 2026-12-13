# Guía de principios IHC · taller de inglés v5

Revisión técnica: 12/12/2026 · Correo y vocabulario · Prototipo local

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Versiones: [Word editable](GUIA_PRINCIPIOS_IHC.docx) · [PDF](GUIA_PRINCIPIOS_IHC.pdf) · [HTML](GUIA_PRINCIPIOS_IHC.html).

Documento base: [Matriz en Word](Matriz_reglas_condicion_Lingua_IA.docx) · [Matriz en PDF](Matriz_reglas_condicion_Lingua_IA.pdf).

Variante v5: presentación en taller con mapa, práctica y material plegable. Fundamento académico y comparación en docs/REDISENO_V5.md. El panel oculta su contenido durante los intentos sin ejemplos. La valoración C6.11 pasa a Parcial por la competencia visual potencial del material repetido.

Fuente principal: Matriz_reglas_condicion_Lingua_IA.docx y su PDF de referencia. Cada entrada conserva el identificador, el nombre, la condición completa y la clasificación original de esa matriz (44 Cumple y 27 No cumple). La valoración actual se hace contra la interfaz vigente y se muestra por separado; no hereda automáticamente el cumplimiento anterior.

Aplicado significa una decisión de diseño inspeccionable que responde a la condición de la matriz; no acredita aprobación docente ni validación experimental. Parcial indica cobertura incompleta, Pendiente una comprobación necesaria, Excluido una decisión de alcance y No aplica la ausencia de la situación descrita. Estas categorías no se cuentan como cumplimiento total.

El HTA v8 describe el proceso general ante contenido o expresiones desconocidos. La interfaz lo ilustra con ejemplos preparados de correo y vocabulario en grupos separados, revisión directa de correos pegados y apoyos de asunto, saludo, petición, razón/finalidad y cierre. Los intentos propios, recuperación y transferencia se registran sin calificar su corrección.

Se corrigieron valoraciones que no respondían a la condición exacta: C3.5 se refiere a números largos y no aplica a esta tarea; C4.3, C6.1 y C7.7 quedan parciales por límites de color, tamaño de texto y competencia entre acciones. Se conserva la clasificación original para que la diferencia sea visible.

La matriz original permanece intacta. Los originales anteriores de la guía están en docs/originales/principios-anterior/. Las capturas vigentes se generan con tools/generate_screenshots.py. Los recorridos y límites de la demo están en guia.md y la correspondencia con el HTA en docs/REVISION_HTA_Y_TRAZABILIDAD.md.

Cada ficha sigue este orden: Principio, Por qué, Captura y Principios relacionados. Las relaciones son una interpretación de diseño para esta guía, no una clasificación añadida a la matriz original ni una prueba de cumplimiento entre principios. En los casos excluidos o no aplicables se explica por qué no corresponde una captura demostrativa.

## Resultado de la revisión

| Estado actual | Cantidad |
|---|---:|
| Aplicado | 44 |
| Excluido | 2 |
| Pendiente | 3 |
| Parcial | 10 |
| No aplica | 12 |

La matriz original conserva 44 Cumple y 27 No cumple. La valoración actual no modifica esa fuente ni fuerza que sus 44 casos sigan aplicados; se explican las diferencias por regla. Las pruebas funcionales no acreditan comprensión, accesibilidad completa ni reducción de prompts.

## Recorrido para revisar

1. Abre index.html y escribe una dificultad de inglés: contrasta la sugerencia opcional con C1.3 y C5.1; añádela, edítala o descártala.
2. En Explorar ejemplos comprueba los grupos separados de correo y vocabulario (C3.4 y C8.5). Cada ejemplo prepara un chat independiente sin enviar el mensaje.
3. Pega un correo, incluso con un apoyo pendiente: compara Gramática/Tono, aplica o conserva y deshaz; recupera el original desde Mi aprendizaje (C2.1, C4.5 y C8.2). La revisión es limitada a reglas de ejemplo.
4. Prueba un apoyo lingüístico o vocabulario: escribe una interpretación, contrasta y produce con tus palabras. Intenta recuperar sin ejemplos o definición; consulta apoyo si lo necesitas (C6.2, C7.10 y C8.7).
5. Abre Mi aprendizaje y Conversaciones: comprueba tema, aportes, versiones y ayuda utilizada; retoma después en el mismo navegador (C7.1 y C8.3). Consulta guia.md para los mensajes exactos y los límites.

## Catálogo de los 71 principios

### C1 · La percepción es sesgada

#### C1.1 · Evitar la ambigüedad

**1. Principio**

Cada elemento de la interfaz debe tener una sola interpretación plausible para el usuario objetivo.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Acciones con resultado explícito: Añadir a mi mensaje, Conservar mi frase y Recuperar una versión.

Localización real: `[data-action="use-prompt"]`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C1.1 · Evitar la ambigüedad](docs/screenshots/actual/02_sugerencia.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/02_sugerencia.png).

**4. Principios relacionados**

- **C8.6 · Usar verbos específicos en las confirmaciones**: Los verbos específicos permiten anticipar el resultado de una acción y reducen interpretaciones ambiguas.
- **C3.8 · Mantener las etiquetas junto a sus valores**: Una etiqueta junto a su valor aclara qué representa cada fragmento o propuesta.

#### C1.2 · Mantener consistencia de ubicación y apariencia

**1. Principio**

La misma función debe aparecer en la misma posición, con el mismo color, tipografía, forma y comportamiento en todas las pantallas donde aparezca.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

La cabecera permanece visible durante el desplazamiento; el compositor y las acciones conservan estilo y función entre correo y vocabulario.

Localización real: `.app-header`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C1.2 · Mantener consistencia de ubicación y apariencia](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C2.2 · Similitud: mismo aspecto para la misma función**: La apariencia uniforme ayuda a reconocer una misma función en distintos contextos.
- **C5.9 · No mover los ítems de menús, listas o paletas**: Conservar posiciones y orden permite volver a encontrar controles sin buscarlos de nuevo.

#### C1.3 · Diseñar para las metas del usuario

**1. Principio**

En cada punto de la interacción, la información necesaria para el objetivo del usuario debe estar disponible, ser prominente y estar claramente ligada a la acción siguiente.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Se comienza con una intención libre y la ayuda se deriva de destinatario, contexto y propósito de aprendizaje.

Localización real: `#prompt-assist`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C1.3 · Diseñar para las metas del usuario](docs/screenshots/actual/02_sugerencia.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/02_sugerencia.png).

**4. Principios relacionados**

- **C5.1 · Colocar la información importante donde mira el usuario**: La información útil para la meta debe aparecer junto al lugar donde el usuario trabaja y decide.
- **C8.7 · Diseñar caminos y conceptos basados en la tarea**: Las metas de aprender y producir inglés orientan los conceptos y caminos de la interacción.

### C2 · La visión está optimizada para ver estructura

#### C2.1 · Proximidad: agrupar lo relacionado

**1. Principio**

Los elementos relacionados deben estar más cerca entre sí que de los elementos no relacionados; el espacio en blanco debe separar grupos.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Cada revisión agrupa fragmento, propuesta, motivo y decisión; la consulta léxica conserva su oración.

Localización real: `.correction-card`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C2.1 · Proximidad: agrupar lo relacionado](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C3.4 · Agrupar contenido similar**: La proximidad convierte una agrupación conceptual en un grupo visual reconocible.
- **C3.8 · Mantener las etiquetas junto a sus valores**: Acercar cada rótulo a su contenido evita asociarlo con otro bloque.

#### C2.2 · Similitud: mismo aspecto para la misma función

**1. Principio**

Los elementos que cumplen la misma función deben parecerse; los que cumplen funciones distintas deben diferenciarse visualmente.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Botones, tarjetas y estados equivalentes reutilizan componentes y estilos.

Localización real: `.card`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C2.2 · Similitud: mismo aspecto para la misma función](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C1.2 · Mantener consistencia de ubicación y apariencia**: La apariencia uniforme ayuda a reconocer una misma función en distintos contextos.
- **C3.7 · Usar controles específicos para cada tipo de dato**: Los controles de un mismo tipo deben conservar un aspecto y comportamiento reconocibles.

#### C2.3 · Continuidad: alinear y no interrumpir

**1. Principio**

Los elementos deben alinearse siguiendo líneas, columnas o bordes continuos; una secuencia visual no debe interrumpirse sin motivo.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Lectura, comparación y acciones comparten ejes; la ruta mantiene el orden de las sugerencias.

Localización real: `#stagebar`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C2.3 · Continuidad: alinear y no interrumpir](docs/screenshots/actual/03_comparar.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/03_comparar.png).

**4. Principios relacionados**

- **C6.8 · Mantener una alineación consistente**: Los ejes y márgenes constantes sostienen la continuidad del recorrido visual.
- **C2.5 · Simetría: reducir complejidad**: La alineación y el equilibrio facilitan comparar alternativas sin perder su correspondencia.

#### C2.4 · Cierre: formas simples y reconocibles

**1. Principio**

Las formas deben ser lo bastante simples y completas para que el sistema visual las reconozca como un todo, sin exigir contornos perfectos ni detalles innecesarios.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Iconos lineales simples acompañan etiquetas; el envío tiene un nombre accesible.

Localización real: `#send-btn`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C2.4 · Cierre: formas simples y reconocibles](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C5.10 · Diseñar iconos distintivos para la periferia**: Las siluetas simples favorecen reconocer iconos y distinguirlos entre sí.
- **C2.8 · Revisar las agrupaciones combinadas**: El cierre debe revisarse junto con las demás leyes Gestalt para evitar formas o grupos no previstos.

#### C2.5 · Simetría: reducir complejidad

**1. Principio**

Los layouts y las tablas deben usar simetría y equilibrio para reducir la complejidad visual y facilitar la comparación.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Columna central y comparaciones de igual peso; en móvil las alternativas se apilan sin perder su asociación.

Localización real: `.comparison`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C2.5 · Simetría: reducir complejidad](docs/screenshots/actual/03_comparar.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/03_comparar.png).

**4. Principios relacionados**

- **C2.3 · Continuidad: alinear y no interrumpir**: La alineación y el equilibrio facilitan comparar alternativas sin perder su correspondencia.
- **C6.8 · Mantener una alineación consistente**: El equilibrio de una comparación depende de mantener alineados sus bloques equivalentes.

#### C2.6 · Figura/fondo: separar planos

**1. Principio**

El primer plano debe distinguirse claramente del fondo; modales, overlays y menús deben percibirse como planos separados.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Conversaciones se abre en un panel lateral izquierdo de alto completo; los paneles solicitados usan dialog con fondo separado, foco modal y cierre.

Localización real: `#workspace-dialog`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C2.6 · Figura/fondo: separar planos](docs/screenshots/actual/07_aprendizaje.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/07_aprendizaje.png).

**4. Principios relacionados**

- **C5.5 · Reservar los pop-ups para lo crítico**: Un panel solicitado debe distinguirse del fondo y reservar la interrupción para un propósito claro.
- **C4.6 · Asegurar contraste de los elementos no textuales**: Bordes, foco y contraste ayudan a separar el plano activo de lo que queda detrás.

#### C2.7 · Destino común: lo que se mueve junto está relacionado

**1. Principio**

Los elementos que se mueven juntos se perciben como relacionados; el movimiento debe agrupar lo que pertenece al mismo objeto y separar lo que no.

Matriz original: **No cumple**. Estado actual: **Excluido**.

**2. Por qué**

No hay contenido en movimiento que deba agruparse. Se evita añadir animación sin una función de aprendizaje.

Localización real: `body`.

**3. Captura**

No corresponde una captura demostrativa: el principio se excluye del alcance actual.

**4. Principios relacionados**

- **C5.7 · Mantener el movimiento o parpadeo breve**: Si se incorporara movimiento para agrupar elementos, también habría que limitar su duración y distracción.
- **C2.8 · Revisar las agrupaciones combinadas**: El destino común forma parte de las leyes Gestalt cuya combinación debe revisarse; aquí no se implementa movimiento.

#### C2.8 · Revisar las agrupaciones combinadas

**1. Principio**

La pantalla debe revisarse con todos los principios Gestalt actuando a la vez para detectar agrupaciones, jerarquías o relaciones no intencionadas.

Matriz original: **No cumple**. Estado actual: **Pendiente**.

**2. Por qué**

La agrupación se ha inspeccionado en capturas; faltan revisión por dos personas y pruebas de percepción con usuarios.

Localización real: `.comparison`.

**3. Captura**

Captura de contexto para la comprobación pendiente; no demuestra validación con usuarios ni en dispositivos reales.

![C2.8 · Revisar las agrupaciones combinadas](docs/screenshots/actual/03_comparar.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/03_comparar.png).

**4. Principios relacionados**

- **C2.4 · Cierre: formas simples y reconocibles**: El cierre debe revisarse junto con las demás leyes Gestalt para evitar formas o grupos no previstos.
- **C2.7 · Destino común: lo que se mueve junto está relacionado**: El destino común forma parte de las leyes Gestalt cuya combinación debe revisarse; aquí no se implementa movimiento.
- **C3.2 · Establecer una jerarquía visual**: La revisión conjunta de agrupaciones permite detectar jerarquías visuales involuntarias.

### C3 · Buscamos y usamos estructura visual

#### C3.1 · Presentar información tersa y estructurada

**1. Principio**

La información debe presentarse de forma breve y estructurada: listas, tablas o bloques con etiquetas, en lugar de párrafos largos para instrucciones o datos comparables.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Los apoyos lingüísticos se solicitan en el chat; el patrón que conecta significado y estructura se despliega bajo demanda.

Localización real: `.rule`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C3.1 · Presentar información tersa y estructurada](docs/screenshots/actual/14_expresiones.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/14_expresiones.png).

**4. Principios relacionados**

- **C6.9 · Formatear el texto para escaneo**: Los bloques breves y rotulados facilitan localizar la información al escanear el contenido.
- **C6.10 · Minimizar la prosa**: Estructurar una explicación permite reducir prosa sin quitar la información necesaria.

#### C3.2 · Establecer una jerarquía visual

**1. Principio**

La pantalla debe dividirse en secciones y subsecciones con una jerarquía clara de tamaño, prominencia y posición; lo más importante debe estar arriba y tener más peso visual.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

La intención precede a los mensajes; las propuestas y acciones se distinguen por tamaño, espacio y contraste.

Localización real: `.conversation-heading`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C3.2 · Establecer una jerarquía visual](docs/screenshots/actual/03_comparar.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/03_comparar.png).

**4. Principios relacionados**

- **C2.8 · Revisar las agrupaciones combinadas**: La revisión conjunta de agrupaciones permite detectar jerarquías visuales involuntarias.
- **C7.7 · Mantener una sola llamada a la acción dominante**: La jerarquía visual debe hacer reconocible la acción principal frente a opciones secundarias.
- **C3.3 · Usar encabezados semánticos**: Los encabezados semánticos expresan en la estructura del documento la jerarquía que se ve en pantalla.

#### C3.3 · Usar encabezados semánticos

**1. Principio**

Los encabezados deben usar elementos y niveles semánticos reales (`h1`–`h6` o roles equivalentes), de modo que un lector de pantalla pueda navegar por la estructura.

Matriz original: **No cumple**. Estado actual: **Parcial**.

**2. Por qué**

Hay encabezados semánticos h1/h2/h3, labels, dialog y log. Falta comprobar toda la interacción con un lector de pantalla real.

Localización real: `#chat-title`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C3.3 · Usar encabezados semánticos](docs/screenshots/actual/14_expresiones.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/14_expresiones.png).

**4. Principios relacionados**

- **C3.2 · Establecer una jerarquía visual**: Los encabezados semánticos expresan en la estructura del documento la jerarquía que se ve en pantalla.
- **C6.9 · Formatear el texto para escaneo**: Los títulos permiten recorrer secciones tanto visualmente como mediante tecnologías de asistencia.

#### C3.4 · Agrupar contenido similar

**1. Principio**

El contenido del mismo tipo debe compartir estilo visual o estar dentro de un área claramente definida; el contenido de tipos distintos debe separarse.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Explorar ejemplos separa correo, vocabulario y Por explorar en grupos con encabezados; el historial mantiene esas categorías. Elegir un ejemplo prepara otro chat y conserva las demás conversaciones.

Localización real: `.demo-group`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C3.4 · Agrupar contenido similar](docs/screenshots/actual/17_ejemplos_separados.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/17_ejemplos_separados.png).

**4. Principios relacionados**

- **C2.1 · Proximidad: agrupar lo relacionado**: La proximidad convierte una agrupación conceptual en un grupo visual reconocible.
- **C8.5 · Proporcionar un rastro de información claro (information scent)**: Separar ejemplos de correo y vocabulario ayuda a anticipar qué se encontrará en cada grupo.

#### C3.5 · Agrupar los datos en bloques (chunking)

**1. Principio**

Los números largos deben agruparse en partes legibles; la interfaz debe permitir o aplicar separadores y formato.

Matriz original: **Cumple**. Estado actual: **No aplica**.

**2. Por qué**

La condición de la matriz trata de separar números largos para hacerlos legibles. La interfaz no presenta ese tipo de dato. Agrupar tarjetas, aportes o métricas no demuestra esta condición.

Localización real: `.metrics`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C3.6 · Usar campos segmentados cuando reduzcan errores**: Ambos tratan la división de datos compuestos en partes manejables; esta interfaz no pide esos datos.
- **C6.9 · Formatear el texto para escaneo**: Si hubiera números largos, separarlos en bloques facilitaría su lectura y exploración visual.

#### C3.6 · Usar campos segmentados cuando reduzcan errores

**1. Principio**

Fechas, teléfonos y números compuestos deben dividirse en campos o segmentos cuando eso reduzca ambigüedad y errores de formato.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No se piden identificadores, teléfonos ni fechas compuestas. Fragmentar el mensaje libre volvería a introducir el formulario que se quiere evitar.

Localización real: `#chat-input`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C3.5 · Agrupar los datos en bloques (chunking)**: Ambos tratan la división de datos compuestos en partes manejables; esta interfaz no pide esos datos.
- **C3.7 · Usar controles específicos para cada tipo de dato**: Segmentar un dato solo tiene sentido cuando el control se ajusta a su estructura y reduce errores.

#### C3.7 · Usar controles específicos para cada tipo de dato

**1. Principio**

Los valores con un dominio limitado deben capturarse con controles que impidan datos inválidos: calendario, menús, selectores o controles híbridos.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Los valores limitados de tarea, etapa y decisión se eligen con botones que ofrecen las opciones disponibles; el mensaje, que admite contenido abierto, usa texto libre. No se piden fechas o teléfonos mediante controles genéricos.

Localización real: `#task-choice`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C3.7 · Usar controles específicos para cada tipo de dato](docs/screenshots/actual/11_etapas.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/11_etapas.png).

**4. Principios relacionados**

- **C2.2 · Similitud: mismo aspecto para la misma función**: Los controles de un mismo tipo deben conservar un aspecto y comportamiento reconocibles.
- **C3.6 · Usar campos segmentados cuando reduzcan errores**: Segmentar un dato solo tiene sentido cuando el control se ajusta a su estructura y reduce errores.

#### C3.8 · Mantener las etiquetas junto a sus valores

**1. Principio**

Cada etiqueta debe estar arriba o a la izquierda de su valor, y la proximidad debe dejar claro a qué dato pertenece; nunca debe estar debajo del valor.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Tu frase, Propuesta y la categoría se encuentran junto a sus valores, también en la comparación léxica.

Localización real: `.diff-line`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C3.8 · Mantener las etiquetas junto a sus valores](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C1.1 · Evitar la ambigüedad**: Una etiqueta junto a su valor aclara qué representa cada fragmento o propuesta.
- **C2.1 · Proximidad: agrupar lo relacionado**: Acercar cada rótulo a su contenido evita asociarlo con otro bloque.

#### C3.9 · Evitar el ruido en los resultados de búsqueda

**1. Principio**

Los resultados de búsqueda deben mostrar información relevante y estructurada, sin repetir navegación, metadatos o texto que dificulte el escaneo.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No existe una página de resultados de búsqueda. Las fichas preparadas no se presentan como resultados de una búsqueda.

Localización real: `.word-detail`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C6.11 · Eliminar la repetición que entierra información**: En una eventual búsqueda, quitar ruido y repetición evitaría enterrar los resultados relevantes.
- **C7.6 · Mostrar los términos de búsqueda en los resultados**: Una página de resultados clara debería conservar la consulta que explica esos resultados; aquí no existe búsqueda.

### C4 · La visión del color es limitada

#### C4.1 · Usar colores distintivos

**1. Principio**

Para codificar categorías o estados, se deben preferir colores que producen una señal fuerte en un solo canal: rojo, verde, amarillo, azul, negro y blanco.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Gramática usa azul y Tono usa ocre, con nombres visibles. La decisión no depende del color.

Localización real: `.badge.grammar`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C4.1 · Usar colores distintivos](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C4.5 · No usar color como único canal**: Los colores de categoría ayudan a distinguir información, pero deben acompañarse de nombres o símbolos.
- **C4.3 · Diferenciar por saturación y brillo, no solo por tono**: La diferencia de tono debe revisarse también en términos de brillo y saturación.

#### C4.2 · No yuxtaponer colores opuestos fuertes

**1. Principio**

No se deben colocar directamente juntos colores opuestos fuertes (rojo/verde, azul/amarillo) porque producen una sensación de vibración o brillo incómodo.

Matriz original: **No cumple**. Estado actual: **Aplicado**.

**2. Por qué**

La revisión utiliza azul y ocre sobre fondos suaves, separados por espacio; no hay rojo y verde saturados yuxtapuestos.

Localización real: `.badge`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C4.2 · No yuxtaponer colores opuestos fuertes](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C4.4 · Evitar pares problemáticos para daltonismo**: Evitar pares opuestos intensos y pares problemáticos para daltonismo orienta la selección de la paleta.
- **C6.5 · Evitar fondos ruidosos detrás del texto**: Una paleta moderada y un fondo tranquilo reducen interferencias alrededor del texto.

#### C4.3 · Diferenciar por saturación y brillo, no solo por tono

**1. Principio**

Los colores que transmiten información deben diferenciarse por saturación y brillo además del tono; no se deben usar diferencias sutiles de tono.

Matriz original: **Cumple**. Estado actual: **Parcial**.

**2. Por qué**

Hay texto, bordes y fondos diferenciados, pero no se ha comprobado que todas las categorías y estados codificados por color se distingan por saturación y brillo además del tono. Las etiquetas redundantes apoyan C4.5 y no sustituyen esta comprobación.

Localización real: `.badge`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C4.3 · Diferenciar por saturación y brillo, no solo por tono](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C4.1 · Usar colores distintivos**: La diferencia de tono debe revisarse también en términos de brillo y saturación.
- **C4.4 · Evitar pares problemáticos para daltonismo**: Diferenciar más que el tono ayuda cuando algunas diferencias cromáticas no se perciben.

#### C4.4 · Evitar pares problemáticos para daltonismo

**1. Principio**

No se deben usar pares que las personas con daltonismo no distinguen para transmitir información: rojo oscuro/negro, rojo oscuro/verde oscuro, azul/morado y verde claro/blanco.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

No se depende del par rojo/verde; categorías y estados se repiten en texto. No equivale a una validación con personas con daltonismo.

Localización real: `.badge.tone`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C4.4 · Evitar pares problemáticos para daltonismo](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C4.2 · No yuxtaponer colores opuestos fuertes**: Evitar pares opuestos intensos y pares problemáticos para daltonismo orienta la selección de la paleta.
- **C4.3 · Diferenciar por saturación y brillo, no solo por tono**: Diferenciar más que el tono ayuda cuando algunas diferencias cromáticas no se perciben.
- **C4.5 · No usar color como único canal**: Las etiquetas redundantes conservan el significado aunque el usuario no distinga un par de colores.

#### C4.5 · No usar color como único canal

**1. Principio**

Ningún significado debe depender exclusivamente del color; todo estado o categoría codificada por color debe tener una señal redundante: texto, icono, forma, patrón o posición.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Categoría, antes/después, decisión y estado se expresan mediante rótulos, no solo color.

Localización real: `.badge`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C4.5 · No usar color como único canal](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C4.1 · Usar colores distintivos**: Los colores de categoría ayudan a distinguir información, pero deben acompañarse de nombres o símbolos.
- **C4.4 · Evitar pares problemáticos para daltonismo**: Las etiquetas redundantes conservan el significado aunque el usuario no distinga un par de colores.
- **C5.3 · Marcar el error con símbolo y reservar el rojo**: Un error se comunica mediante texto y símbolo, además del tratamiento cromático que corresponda.
- **C8.2 · Hacer altamente salientes los cambios importantes**: Los estados de una decisión deben comunicarse de forma visible sin depender únicamente del color.

#### C4.6 · Asegurar contraste de los elementos no textuales

**1. Principio**

Iconos, bordes, controles, indicadores de foco y estados no textuales deben tener contraste suficiente con su fondo para ser perceptibles en condiciones normales.

Matriz original: **No cumple**. Estado actual: **Parcial**.

**2. Por qué**

Foco visible de 3 px e iconos oscuros. No se declara una medición exhaustiva de contraste para todos los bordes y estados.

Localización real: `#send-btn`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C4.6 · Asegurar contraste de los elementos no textuales](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C2.6 · Figura/fondo: separar planos**: Bordes, foco y contraste ayudan a separar el plano activo de lo que queda detrás.
- **C6.6 · Asegurar contraste de texto suficiente**: La legibilidad requiere comprobar el contraste tanto de los controles como de sus textos.

#### C4.7 · Considerar las condiciones externas de visualización

**1. Principio**

El uso del color debe funcionar en distintas pantallas, modos, ángulos de visión y condiciones de luz; no se puede depender de un monitor calibrado ni de un único modo.

Matriz original: **No cumple**. Estado actual: **Pendiente**.

**2. Por qué**

Falta comprobar pantallas, brillo, reflejos y dispositivos reales del público objetivo. Las capturas de un navegador no sustituyen esa prueba.

Localización real: `body`.

**3. Captura**

Captura de contexto para la comprobación pendiente; no demuestra validación con usuarios ni en dispositivos reales.

![C4.7 · Considerar las condiciones externas de visualización](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C6.12 · Probar la lectura con usuarios reales**: La lectura debe contrastarse con usuarios y condiciones reales de pantalla, brillo y reflejos.
- **C6.6 · Asegurar contraste de texto suficiente**: El contraste calculado no sustituye la comprobación de cómo se ve el texto en el entorno de uso.

### C5 · La visión periférica es pobre

#### C5.1 · Colocar la información importante donde mira el usuario

**1. Principio**

La información nueva, importante o cambiada debe aparecer en la fóvea o cerca del punto donde el usuario está mirando y actuando, no solo en la periferia.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

La sugerencia de consulta aparece junto al compositor y la explicación junto al fragmento que se revisa.

Localización real: `#prompt-assist`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C5.1 · Colocar la información importante donde mira el usuario](docs/screenshots/actual/02_sugerencia.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/02_sugerencia.png).

**4. Principios relacionados**

- **C1.3 · Diseñar para las metas del usuario**: La información útil para la meta debe aparecer junto al lugar donde el usuario trabaja y decide.
- **C5.2 · Mostrar los errores junto a su causa**: Situar el aviso junto a su causa permite comprenderlo sin desplazar la atención a otra zona.

#### C5.2 · Mostrar los errores junto a su causa

**1. Principio**

El mensaje de error debe aparecer en la zona de atención del usuario y quedar asociado al control que lo causó.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No hay errores de validación de formularios. El envío vacío se deshabilita y las limitaciones de revisión aparecen junto al texto.

Localización real: `#composer-notice`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C5.1 · Colocar la información importante donde mira el usuario**: Situar el aviso junto a su causa permite comprenderlo sin desplazar la atención a otra zona.
- **C5.3 · Marcar el error con símbolo y reservar el rojo**: Si hubiera errores de validación, su localización y una marca comprensible deberían actuar juntas.

#### C5.3 · Marcar el error con símbolo y reservar el rojo

**1. Principio**

Los errores deben marcarse con un símbolo estándar además del color; el rojo debe reservarse para errores o alertas y no usarse para información no crítica.

Matriz original: **No cumple**. Estado actual: **Aplicado**.

**2. Por qué**

La propuesta gramatical muestra un símbolo y el rótulo Gramática; la elección de tono usa su propia etiqueta. No se emplea rojo para señalar una preferencia estilística.

Localización real: `.badge.grammar`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C5.3 · Marcar el error con símbolo y reservar el rojo](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C4.5 · No usar color como único canal**: Un error se comunica mediante texto y símbolo, además del tratamiento cromático que corresponda.
- **C5.2 · Mostrar los errores junto a su causa**: Si hubiera errores de validación, su localización y una marca comprensible deberían actuar juntas.

#### C5.4 · Usar señales que “pop” en la periferia

**1. Principio**

Para que un elemento destaque en la periferia, se deben usar diferencias que la visión periférica detecta: color, movimiento, peso de fuente o forma gruesa. La forma de una letra o el detalle fino no hacen pop-out.

Matriz original: **No cumple**. Estado actual: **Excluido**.

**2. Por qué**

No existen avisos periféricos urgentes. Las sugerencias se sitúan junto a la escritura y pueden ignorarse.

Localización real: `#prompt-assist`.

**3. Captura**

No corresponde una captura demostrativa: el principio se excluye del alcance actual.

**4. Principios relacionados**

- **C5.10 · Diseñar iconos distintivos para la periferia**: Las señales periféricas y las siluetas distintivas buscan facilitar detección fuera del foco central; aquí no hay alertas periféricas urgentes.
- **C5.8 · Evitar la habituación a las alertas**: Una señal llamativa solo sería útil si su uso limitado evitara acostumbrarse a ignorarla.

#### C5.5 · Reservar los pop-ups para lo crítico

**1. Principio**

Los diálogos de error o pop-ups deben usarse solo para condiciones críticas o pérdida de datos; no para confirmaciones menores ni para marketing.

Matriz original: **No cumple**. Estado actual: **Aplicado**.

**2. Por qué**

No se abren ventanas automáticas. Los paneles se solicitan expresamente; reglas y explicaciones se despliegan en el mismo contexto.

Localización real: `.rule`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C5.5 · Reservar los pop-ups para lo crítico](docs/screenshots/actual/14_expresiones.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/14_expresiones.png).

**4. Principios relacionados**

- **C2.6 · Figura/fondo: separar planos**: Un panel solicitado debe distinguirse del fondo y reservar la interrupción para un propósito claro.
- **C8.1 · Hacer que el software pase a segundo plano**: Mostrar apoyo a petición reduce interrupciones y mantiene el contenido de aprendizaje en primer plano.

#### C5.6 · Usar sonido con moderación

**1. Principio**

El sonido puede atraer la atención, pero debe usarse solo en situaciones controladas, con equivalente visual y respetando el silencio del sistema.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

La práctica seleccionada es textual y no necesita sonidos de alerta ni audio.

Localización real: `#chat-messages`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C5.8 · Evitar la habituación a las alertas**: Si se añadieran alertas sonoras, su frecuencia debería evitar saturación y habituación.
- **C7.2 · Mantener la salida de voz breve y segmentada**: Ambos regulan carga auditiva, aunque un sonido de alerta y una salida de voz tienen funciones distintas y están fuera del alcance actual.

#### C5.7 · Mantener el movimiento o parpadeo breve

**1. Principio**

Si se usa movimiento o parpadeo para atraer atención, debe durar aproximadamente 0.25–0.5 segundos y detenerse; nunca debe ser persistente.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No hay parpadeos ni animaciones de aviso; no existe una duración de movimiento que limitar.

Localización real: `body`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C2.7 · Destino común: lo que se mueve junto está relacionado**: Si se incorporara movimiento para agrupar elementos, también habría que limitar su duración y distracción.
- **C5.8 · Evitar la habituación a las alertas**: Limitar movimiento o parpadeo evitaría que un aviso persistente se convierta en distracción habitual.

#### C5.8 · Evitar la habituación a las alertas

**1. Principio**

Las alertas fuertes (pop-ups, sonidos, movimiento, rojo) deben reservarse para lo crítico; su uso frecuente hace que el usuario las ignore.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Sin sonidos, ventanas automáticas ni avisos repetitivos; la confirmación permanece junto al mensaje.

Localización real: `#composer-notice`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C5.8 · Evitar la habituación a las alertas](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C5.4 · Usar señales que “pop” en la periferia**: Una señal llamativa solo sería útil si su uso limitado evitara acostumbrarse a ignorarla.
- **C5.6 · Usar sonido con moderación**: Si se añadieran alertas sonoras, su frecuencia debería evitar saturación y habituación.
- **C5.7 · Mantener el movimiento o parpadeo breve**: Limitar movimiento o parpadeo evitaría que un aviso persistente se convierta en distracción habitual.

#### C5.9 · No mover los ítems de menús, listas o paletas

**1. Principio**

Los ítems de menús, listas y paletas deben mantener posiciones estables; no se deben reordenar dinámicamente por frecuencia de uso.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Las categorías del historial mantienen el orden Correo, Vocabulario y Por explorar; las conversaciones conservan su orden de creación.

Localización real: `.history-group`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C5.9 · No mover los ítems de menús, listas o paletas](docs/screenshots/actual/08_historial.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/08_historial.png).

**4. Principios relacionados**

- **C1.2 · Mantener consistencia de ubicación y apariencia**: Conservar posiciones y orden permite volver a encontrar controles sin buscarlos de nuevo.
- **C7.10 · No exigir el recuerdo de datos o procedimientos**: El orden estable permite reconocer dónde está una opción sin recordar cambios de posición.

#### C5.10 · Diseñar iconos distintivos para la periferia

**1. Principio**

Los iconos deben distinguirse por color y forma gruesa, no por detalles finos, para que puedan reconocerse a tamaño pequeño o en visión periférica.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Iconos de documento, libro, nuevo chat y conversaciones mantienen siluetas diferentes, acompañadas de etiquetas o nombres accesibles.

Localización real: `.header-actions`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C5.10 · Diseñar iconos distintivos para la periferia](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C2.4 · Cierre: formas simples y reconocibles**: Las siluetas simples favorecen reconocer iconos y distinguirlos entre sí.
- **C5.4 · Usar señales que “pop” en la periferia**: Las señales periféricas y las siluetas distintivas buscan facilitar detección fuera del foco central; aquí no hay alertas periféricas urgentes.

### C6 · Leer no es natural

#### C6.1 · Usar un tamaño de texto legible

**1. Principio**

El texto de cuerpo debe poder leerse sin zoom al 100 % en el dispositivo objetivo; el texto esencial no debe estar por debajo del tamaño base del sistema.

Matriz original: **No cumple**. Estado actual: **Parcial**.

**2. Por qué**

El cuerpo y el compositor usan 16 px, pero algunas etiquetas y botones de tarea bajan de ese tamaño, sobre todo en móvil. La ausencia de desbordamiento no demuestra que todo el texto esencial respete el tamaño base exigido por la matriz. Falta probar lectura con el público objetivo.

Localización real: `body`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C6.1 · Usar un tamaño de texto legible](docs/screenshots/actual/15_razon_finalidad_movil.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/15_razon_finalidad_movil.png).

**4. Principios relacionados**

- **C6.3 · Usar tipografías familiares y legibles**: El tamaño y la forma tipográfica deben combinarse para facilitar distinguir letras y palabras.
- **C6.12 · Probar la lectura con usuarios reales**: La suficiencia del tamaño de texto necesita contrastarse con la lectura del público objetivo.

#### C6.2 · Usar lenguaje llano y vocabulario familiar

**1. Principio**

La interfaz debe usar palabras familiares para el usuario objetivo, un vocabulario consistente y frases directas; la jerga, las abreviaturas no explicadas y los términos legales innecesarios deben eliminarse o explicarse.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Las expresiones de asunto, saludo, petición, razón/finalidad y cierre aparecen en inglés con explicaciones de significado y uso en español.

Localización real: `.language-lesson`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.2 · Usar lenguaje llano y vocabulario familiar](docs/screenshots/actual/14_expresiones.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/14_expresiones.png).

**4. Principios relacionados**

- **C8.7 · Diseñar caminos y conceptos basados en la tarea**: El lenguaje familiar debe nombrar las acciones y conceptos de la tarea del estudiante.
- **C8.6 · Usar verbos específicos en las confirmaciones**: Las confirmaciones se entienden mejor cuando sus verbos son específicos y familiares.

#### C6.3 · Usar tipografías familiares y legibles

**1. Principio**

El texto de cuerpo debe usar tipografías familiares, con formas de letra claras; se deben evitar fuentes decorativas, outline o script para texto largo.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Se usa una tipografía sans serif del sistema sin depender de descargas ni fuentes decorativas para la lectura.

Localización real: `body`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.3 · Usar tipografías familiares y legibles](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C6.1 · Usar un tamaño de texto legible**: El tamaño y la forma tipográfica deben combinarse para facilitar distinguir letras y palabras.
- **C6.4 · No usar TODO EN MAYÚSCULAS en el cuerpo**: Una tipografía familiar y el uso de caja mixta conservan formas de palabra reconocibles.

#### C6.4 · No usar TODO EN MAYÚSCULAS en el cuerpo

**1. Principio**

El texto de cuerpo y las instrucciones deben usar mayúsculas y minúsculas; las mayúsculas sostenidas se reservan para etiquetas cortas, siglas o títulos breves.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Títulos e instrucciones utilizan mayúsculas y minúsculas; no hay párrafos en mayúsculas sostenidas.

Localización real: `#welcome-title`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.4 · No usar TODO EN MAYÚSCULAS en el cuerpo](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C6.3 · Usar tipografías familiares y legibles**: Una tipografía familiar y el uso de caja mixta conservan formas de palabra reconocibles.
- **C6.9 · Formatear el texto para escaneo**: La caja mixta permite destacar títulos sin convertir todos los párrafos en mayúsculas.

#### C6.5 · Evitar fondos ruidosos detrás del texto

**1. Principio**

El texto debe ir sobre un fondo sólido o lo bastante tranquilo; no se debe colocar texto esencial sobre patrones, imágenes detalladas o gradientes que dificulten el reconocimiento.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Los textos se leen sobre fondos sólidos; no hay imágenes ni patrones detrás de las explicaciones.

Localización real: `.reading-card`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.5 · Evitar fondos ruidosos detrás del texto](docs/screenshots/actual/05_vocabulario.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/05_vocabulario.png).

**4. Principios relacionados**

- **C4.2 · No yuxtaponer colores opuestos fuertes**: Una paleta moderada y un fondo tranquilo reducen interferencias alrededor del texto.
- **C6.6 · Asegurar contraste de texto suficiente**: Un fondo sólido facilita mantener una diferencia de luminancia clara respecto del texto.

#### C6.6 · Asegurar contraste de texto suficiente

**1. Principio**

El texto debe tener una relación de contraste de al menos 4.5:1 con su fondo (3:1 para texto grande), en todos los estados.

Matriz original: **No cumple**. Estado actual: **Parcial**.

**2. Por qué**

Se usa texto oscuro sobre fondos claros; falta una auditoría completa de todos los pares, estados, zoom y ajustes del usuario. No se afirma conformidad WCAG global.

Localización real: `body`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C6.6 · Asegurar contraste de texto suficiente](docs/screenshots/actual/05_vocabulario.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/05_vocabulario.png).

**4. Principios relacionados**

- **C4.6 · Asegurar contraste de los elementos no textuales**: La legibilidad requiere comprobar el contraste tanto de los controles como de sus textos.
- **C4.7 · Considerar las condiciones externas de visualización**: El contraste calculado no sustituye la comprobación de cómo se ve el texto en el entorno de uso.
- **C6.5 · Evitar fondos ruidosos detrás del texto**: Un fondo sólido facilita mantener una diferencia de luminancia clara respecto del texto.

#### C6.7 · No centrar párrafos de texto

**1. Principio**

Los párrafos de varias líneas deben alinearse a la izquierda en idiomas LTR y a la derecha en RTL; no se deben centrar ni usar alineación irregular que obligue a recalcular el inicio de cada línea.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

El inicio, los aportes, los correos, la lectura y las explicaciones se alinean a la izquierda.

Localización real: `.message-content`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.7 · No centrar párrafos de texto](docs/screenshots/actual/05_vocabulario.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/05_vocabulario.png).

**4. Principios relacionados**

- **C6.8 · Mantener una alineación consistente**: Alinear párrafos a la izquierda proporciona un inicio de línea estable dentro de una composición consistente.
- **C6.12 · Probar la lectura con usuarios reales**: La alineación elegida también debe comprobarse mediante lectura real, especialmente en bloques largos.

#### C6.8 · Mantener una alineación consistente

**1. Principio**

La alineación debe ser consistente dentro de cada bloque y entre bloques equivalentes; no se debe mezclar izquierda, centro y derecha sin una razón de jerarquía.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Las tarjetas equivalentes comparten márgenes y las comparaciones mantienen alineación.

Localización real: `.comparison`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.8 · Mantener una alineación consistente](docs/screenshots/actual/03_comparar.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/03_comparar.png).

**4. Principios relacionados**

- **C2.3 · Continuidad: alinear y no interrumpir**: Los ejes y márgenes constantes sostienen la continuidad del recorrido visual.
- **C2.5 · Simetría: reducir complejidad**: El equilibrio de una comparación depende de mantener alineados sus bloques equivalentes.
- **C6.7 · No centrar párrafos de texto**: Alinear párrafos a la izquierda proporciona un inicio de línea estable dentro de una composición consistente.

#### C6.9 · Formatear el texto para escaneo

**1. Principio**

El texto debe formatearse para facilitar el escaneo: encabezados, listas, tablas, negritas selectivas y párrafos cortos.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Títulos reales, rótulos, separación y detalles facilitan recorrer original, alternativa y razón.

Localización real: `.correction-card`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.9 · Formatear el texto para escaneo](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C3.1 · Presentar información tersa y estructurada**: Los bloques breves y rotulados facilitan localizar la información al escanear el contenido.
- **C3.3 · Usar encabezados semánticos**: Los títulos permiten recorrer secciones tanto visualmente como mediante tecnologías de asistencia.
- **C3.5 · Agrupar los datos en bloques (chunking)**: Si hubiera números largos, separarlos en bloques facilitaría su lectura y exploración visual.
- **C6.4 · No usar TODO EN MAYÚSCULAS en el cuerpo**: La caja mixta permite destacar títulos sin convertir todos los párrafos en mayúsculas.

#### C6.10 · Minimizar la prosa

**1. Principio**

La interfaz debe usar la menor cantidad de texto necesaria para que el usuario complete su objetivo; el texto sobrante se elimina, se acorta o se mueve a divulgación progresiva.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

El inicio agrupa dos propósitos de práctica y una consulta libre; la ruta y las explicaciones se despliegan a petición. El material se pliega inicialmente hasta 900 px.

Localización real: `#welcome`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C6.10 · Minimizar la prosa](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C3.1 · Presentar información tersa y estructurada**: Estructurar una explicación permite reducir prosa sin quitar la información necesaria.
- **C6.11 · Eliminar la repetición que entierra información**: Acortar la prosa y eliminar duplicaciones ayudan a que la información útil no quede enterrada.
- **C8.1 · Hacer que el software pase a segundo plano**: La información breve y el detalle bajo demanda dejan más atención disponible para la tarea.

#### C6.11 · Eliminar la repetición que entierra información

**1. Principio**

Se deben eliminar palabras, líneas o metadatos repetidos que dificulten distinguir la información importante.

Matriz original: **Cumple**. Estado actual: **Parcial**.

**2. Por qué**

La v5 mantiene el texto actual junto a la práctica para contrastarlo. Esa duplicación puede competir por la atención; el panel se puede plegar y comienza cerrado hasta 900 px. Falta evaluar el balance con estudiantes.

Localización real: `#work-panel`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C6.11 · Eliminar la repetición que entierra información](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C3.9 · Evitar el ruido en los resultados de búsqueda**: En una eventual búsqueda, quitar ruido y repetición evitaría enterrar los resultados relevantes.
- **C6.10 · Minimizar la prosa**: Acortar la prosa y eliminar duplicaciones ayudan a que la información útil no quede enterrada.

#### C6.12 · Probar la lectura con usuarios reales

**1. Principio**

La legibilidad y la comprensión del texto esencial deben probarse con la población objetivo; si hay captcha, debe ofrecer alternativa legible o no visual.

Matriz original: **No cumple**. Estado actual: **Pendiente**.

**2. Por qué**

No se ha realizado una prueba de comprensión y lectura con estudiantes del público objetivo. Las pruebas automáticas no cubren este principio.

Localización real: `.reading-card`.

**3. Captura**

Captura de contexto para la comprobación pendiente; no demuestra validación con usuarios ni en dispositivos reales.

![C6.12 · Probar la lectura con usuarios reales](docs/screenshots/actual/05_vocabulario.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/05_vocabulario.png).

**4. Principios relacionados**

- **C4.7 · Considerar las condiciones externas de visualización**: La lectura debe contrastarse con usuarios y condiciones reales de pantalla, brillo y reflejos.
- **C6.1 · Usar un tamaño de texto legible**: La suficiencia del tamaño de texto necesita contrastarse con la lectura del público objetivo.
- **C6.7 · No centrar párrafos de texto**: La alineación elegida también debe comprobarse mediante lectura real, especialmente en bloques largos.

### C7 · La atención es limitada; la memoria es imperfecta

#### C7.1 · No exigir recordar el estado o las acciones previas

**1. Principio**

La interfaz debe mostrar el estado del sistema, el contexto actual y lo que el usuario ya hizo, en lugar de exigir que lo recuerde.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Contexto, mensajes, borrador y versiones se conservan por conversación y se recuperan desde el historial local.

Localización real: `.session-link`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C7.1 · No exigir recordar el estado o las acciones previas](docs/screenshots/actual/08_historial.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/08_historial.png).

**4. Principios relacionados**

- **C8.3 · Mostrar lo hecho y lo pendiente**: Mostrar etapa y aportes guardados evita exigir que el estudiante recuerde qué hizo y qué sigue disponible.
- **C8.8 · Dar feedback, progreso y opción de volver atrás**: El feedback y las versiones conservadas permiten comprender una decisión y volver a un estado anterior.
- **C7.6 · Mostrar los términos de búsqueda en los resultados**: Si hubiera búsqueda, conservar sus términos permitiría reconocer el contexto previo sin reconstruirlo de memoria.
- **C8.4 · Permitir marcar, mover o colorear elementos**: Guardar una palabra externaliza una selección para poder recuperarla después sin memorizarla.

#### C7.2 · Mantener la salida de voz breve y segmentada

**1. Principio**

Las interfaces de voz deben limitar la cantidad de información por turno, usar frases cortas y dividir la interacción en segmentos.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No hay salida de voz; el contenido se comunica por texto al ritmo del estudiante.

Localización real: `#chat-messages`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C5.6 · Usar sonido con moderación**: Ambos regulan carga auditiva, aunque un sonido de alerta y una salida de voz tienen funciones distintas y están fuera del alcance actual.
- **C7.3 · Limitar las listas de opciones en VUI**: En una eventual interfaz de voz, mensajes breves y pocas opciones reducirían la carga de memoria auditiva.
- **C7.4 · Apoyar la VUI con salida visual cuando haya pantalla**: Una salida visual podría conservar información que deja de estar disponible al terminar un mensaje hablado.

#### C7.3 · Limitar las listas de opciones en VUI

**1. Principio**

Las listas de opciones o resultados por voz no deben superar las 4–5 opciones por turno, salvo que los elementos sean muy familiares.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No hay interfaz de voz ni listas de opciones habladas.

Localización real: `#chat-input`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C7.2 · Mantener la salida de voz breve y segmentada**: En una eventual interfaz de voz, mensajes breves y pocas opciones reducirían la carga de memoria auditiva.
- **C7.4 · Apoyar la VUI con salida visual cuando haya pantalla**: Si se ofrecieran opciones por voz, mostrarlas también permitiría revisarlas sin recordarlas todas.

#### C7.4 · Apoyar la VUI con salida visual cuando haya pantalla

**1. Principio**

Si el dispositivo de voz tiene pantalla, la información debe mostrarse también de forma visual para reducir la carga de memoria.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No existe una interfaz de voz que deba acompañarse de salida visual.

Localización real: `#chat-messages`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C7.2 · Mantener la salida de voz breve y segmentada**: Una salida visual podría conservar información que deja de estar disponible al terminar un mensaje hablado.
- **C7.3 · Limitar las listas de opciones en VUI**: Si se ofrecieran opciones por voz, mostrarlas también permitiría revisarlas sin recordarlas todas.

#### C7.5 · Evitar modos o hacer visible el modo actual

**1. Principio**

Si una acción produce efectos distintos según el estado del sistema, el modo actual debe ser visible de forma persistente. La opción preferida es no introducir modos.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

La tarea y la etapa se muestran en una franja fija; el compositor indica la actividad pendiente. Cambiar tarea permite corregir la clasificación y la recuperación sin ejemplos tiene un aviso persistente. Al abrir un apoyo o revisar un correo se actualiza esa ubicación.

Localización real: `#task-label`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C7.5 · Evitar modos o hacer visible el modo actual](docs/screenshots/actual/11_etapas.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/11_etapas.png).

**4. Principios relacionados**

- **C8.11 · Revertir automáticamente los modos especiales**: Un modo especial debe ser reconocible y disponer de una salida; aquí la práctica sin modelo termina por decisión del usuario.
- **C8.3 · Mostrar lo hecho y lo pendiente**: La etapa actual visible sitúa al estudiante respecto de la actividad y de sus aportes guardados.
- **C7.9 · Mostrar la ruta de navegación (breadcrumbs) en jerarquías profundas**: La ruta y el indicador de modo son recursos de orientación distintos, elegidos según la estructura de navegación.

#### C7.6 · Mostrar los términos de búsqueda en los resultados

**1. Principio**

La página de resultados debe mostrar la consulta que los generó y permitir editarla.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

No existe búsqueda externa ni una página de resultados. El mensaje original sí se conserva en el chat.

Localización real: `#chat-messages`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C3.9 · Evitar el ruido en los resultados de búsqueda**: Una página de resultados clara debería conservar la consulta que explica esos resultados; aquí no existe búsqueda.
- **C7.1 · No exigir recordar el estado o las acciones previas**: Si hubiera búsqueda, conservar sus términos permitiría reconocer el contexto previo sin reconstruirlo de memoria.

#### C7.7 · Mantener una sola llamada a la acción dominante

**1. Principio**

Cada página o pantalla debe tener una llamada a la acción dominante por objetivo; no debe haber varias acciones primarias compitiendo.

Matriz original: **Cumple**. Estado actual: **Parcial**.

**2. Por qué**

Enviar y algunos botones de práctica comparten énfasis verde; además pueden permanecer acciones primarias de mensajes anteriores. Hay prioridad local dentro de cada propuesta, pero no se garantiza una única acción dominante en toda la pantalla.

Localización real: `.primary`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C7.7 · Mantener una sola llamada a la acción dominante](docs/screenshots/actual/14_expresiones.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/14_expresiones.png).

**4. Principios relacionados**

- **C3.2 · Establecer una jerarquía visual**: La jerarquía visual debe hacer reconocible la acción principal frente a opciones secundarias.
- **C8.5 · Proporcionar un rastro de información claro (information scent)**: La acción destacada debe indicar con claridad el destino o resultado que propone.

#### C7.8 · Preferir una navegación amplia y poco profunda

**1. Principio**

La navegación debe organizarse en jerarquías amplias y poco profundas; se deben evitar las jerarquías estrechas y profundas.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Dos ideas de inicio y acceso directo al historial, ruta y notas; no hay un asistente secuencial obligatorio.

Localización real: `#starter-actions`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C7.8 · Preferir una navegación amplia y poco profunda](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C7.9 · Mostrar la ruta de navegación (breadcrumbs) en jerarquías profundas**: La profundidad de navegación determina si una ruta jerárquica aporta orientación; el chat actual es poco profundo.
- **C8.9 · Preferir caminos familiares y mostrar atajos**: El acceso directo y las convenciones conocidas permiten llegar a una acción con menos pasos de navegación.

#### C7.9 · Mostrar la ruta de navegación (breadcrumbs) en jerarquías profundas

**1. Principio**

En jerarquías de más de dos niveles, la interfaz debe mostrar una ruta de navegación que indique dónde está el usuario.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

La navegación es poco profunda: chat y panel solicitado. El encabezado identifica la actividad sin necesitar una ruta de carpetas.

Localización real: `#task-label`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C7.8 · Preferir una navegación amplia y poco profunda**: La profundidad de navegación determina si una ruta jerárquica aporta orientación; el chat actual es poco profundo.
- **C7.5 · Evitar modos o hacer visible el modo actual**: La ruta y el indicador de modo son recursos de orientación distintos, elegidos según la estructura de navegación.

#### C7.10 · No exigir el recuerdo de datos o procedimientos

**1. Principio**

La interfaz no debe exigir que el usuario recuerde datos o procedimientos arbitrarios; las instrucciones, los datos y las ayudas deben estar disponibles en el momento de uso.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Reglas, ejemplos y versiones siguen accesibles. La recuperación sin apoyo es una práctica explícita y voluntaria, con opción de consultar.

Localización real: `#recall-banner`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C7.10 · No exigir el recuerdo de datos o procedimientos](docs/screenshots/actual/06_recuperar.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/06_recuperar.png).

**4. Principios relacionados**

- **C5.9 · No mover los ítems de menús, listas o paletas**: El orden estable permite reconocer dónde está una opción sin recordar cambios de posición.
- **C7.11 · Permitir autenticación sin datos arbitrarios**: Evitar datos arbitrarios de autenticación sería un caso de reducir exigencias innecesarias de memoria; aquí no hay cuentas.
- **C8.11 · Revertir automáticamente los modos especiales**: Durante la recuperación sin modelo debe seguir disponible una vía explícita para volver al apoyo anterior.

#### C7.11 · Permitir autenticación sin datos arbitrarios

**1. Principio**

La autenticación debe permitir preguntas de seguridad creadas por el usuario o métodos alternativos de recuperación, en lugar de imponer datos arbitrarios.

Matriz original: **No cumple**. Estado actual: **No aplica**.

**2. Por qué**

El prototipo no administra cuentas, contraseñas ni recuperación de autenticación.

Localización real: `.app-header`.

**3. Captura**

No corresponde una captura demostrativa: la situación descrita no existe en este prototipo.

**4. Principios relacionados**

- **C7.10 · No exigir el recuerdo de datos o procedimientos**: Evitar datos arbitrarios de autenticación sería un caso de reducir exigencias innecesarias de memoria; aquí no hay cuentas.
- **C8.9 · Preferir caminos familiares y mostrar atajos**: Si se añadiera autenticación, convendría seguir mecanismos reconocibles sin imponer credenciales difíciles de recordar.

### C8 · Los límites de la atención moldean pensamiento y acción

#### C8.1 · Hacer que el software pase a segundo plano

**1. Principio**

La interfaz debe permitir que el usuario se concentre en su objetivo, no en la herramienta; el software no debe llamar la atención sobre sí mismo.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

La intención, la lectura y la producción propia ocupan el centro. La ruta permanece plegada inicialmente.

Localización real: `#main`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.1 · Hacer que el software pase a segundo plano](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C5.5 · Reservar los pop-ups para lo crítico**: Mostrar apoyo a petición reduce interrupciones y mantiene el contenido de aprendizaje en primer plano.
- **C6.10 · Minimizar la prosa**: La información breve y el detalle bajo demanda dejan más atención disponible para la tarea.

#### C8.2 · Hacer altamente salientes los cambios importantes

**1. Principio**

Los cambios importantes deben ser evidentes: resaltarse, animarse brevemente o anunciarse; no se debe confiar en que el usuario los note por sí solo.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Aplicar, conservar y deshacer un fragmento muestran una confirmación junto al compositor y un estado en la propuesta. Al pegar otro borrador, las propuestas antiguas se identifican como pertenecientes a una versión anterior; no se borran las versiones.

Localización real: `#composer-notice`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.2 · Hacer altamente salientes los cambios importantes](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C8.8 · Dar feedback, progreso y opción de volver atrás**: Un cambio importante debe percibirse y acompañarse de feedback y una vía de recuperación cuando corresponda.
- **C4.5 · No usar color como único canal**: Los estados de una decisión deben comunicarse de forma visible sin depender únicamente del color.

#### C8.3 · Mostrar lo hecho y lo pendiente

**1. Principio**

La interfaz debe indicar qué ha hecho el usuario y qué queda pendiente: leído/no leído, visitado/no visitado, completado/pendiente.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

El indicador siempre visible muestra Etapa actual de cuatro. La ruta distingue Actual, Aporte guardado y Sin aporte aún. Cambiar de actividad actualiza la etapa; abrirla no registra una producción ni certifica dominio.

Localización real: `#stagebar`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.3 · Mostrar lo hecho y lo pendiente](docs/screenshots/actual/11_etapas.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/11_etapas.png).

**4. Principios relacionados**

- **C7.1 · No exigir recordar el estado o las acciones previas**: Mostrar etapa y aportes guardados evita exigir que el estudiante recuerde qué hizo y qué sigue disponible.
- **C7.5 · Evitar modos o hacer visible el modo actual**: La etapa actual visible sitúa al estudiante respecto de la actividad y de sus aportes guardados.
- **C8.10 · Gestionar los pasos de cierre**: El cierre debe apoyarse en la actividad registrada y permitir reconocer qué queda pendiente.

#### C8.4 · Permitir marcar, mover o colorear elementos

**1. Principio**

La interfaz debe permitir que el usuario marque, mueva, etiquete o coloree elementos para indicar qué ya trabajó y qué no.

Matriz original: **No cumple**. Estado actual: **Parcial**.

**2. Por qué**

Se pueden guardar y retirar palabras del repaso. No se añaden colores personales ni reordenamiento de elementos; no es necesario para demostrar las dos tareas.

Localización real: `[data-action="save-word"]`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C8.4 · Permitir marcar, mover o colorear elementos](docs/screenshots/actual/05_vocabulario.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/05_vocabulario.png).

**4. Principios relacionados**

- **C7.1 · No exigir recordar el estado o las acciones previas**: Guardar una palabra externaliza una selección para poder recuperarla después sin memorizarla.
- **C8.8 · Dar feedback, progreso y opción de volver atrás**: Marcar o retirar una palabra del repaso requiere feedback y una forma comprensible de cambiar la decisión.

#### C8.5 · Proporcionar un rastro de información claro (information scent)

**1. Principio**

En cada punto de decisión, las opciones deben indicar claramente a qué objetivo llevan; cada objetivo importante debe tener un camino visible.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Los grupos distinguen aprender inglés con correo y aprender vocabulario. Preparar ejemplo anticipa un mensaje editable, y Revisar un correo pegado, Probar con mis palabras e Intentar sin ejemplos describen objetivos diferentes.

Localización real: `[data-action="load-demo"]`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.5 · Proporcionar un rastro de información claro (information scent)](docs/screenshots/actual/17_ejemplos_separados.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/17_ejemplos_separados.png).

**4. Principios relacionados**

- **C3.4 · Agrupar contenido similar**: Separar ejemplos de correo y vocabulario ayuda a anticipar qué se encontrará en cada grupo.
- **C7.7 · Mantener una sola llamada a la acción dominante**: La acción destacada debe indicar con claridad el destino o resultado que propone.
- **C8.7 · Diseñar caminos y conceptos basados en la tarea**: El rastro de información resulta más claro cuando los destinos se describen con objetivos de la tarea.

#### C8.6 · Usar verbos específicos en las confirmaciones

**1. Principio**

Los botones de confirmación deben usar verbos específicos que describan la acción y su consecuencia, no “OK” y “Cancelar” genéricos.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Confirmaciones y decisiones usan verbos concretos, incluida la acción de deshacer o usar una versión.

Localización real: `[data-action="undo-correction"]`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.6 · Usar verbos específicos en las confirmaciones](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C1.1 · Evitar la ambigüedad**: Los verbos específicos permiten anticipar el resultado de una acción y reducen interpretaciones ambiguas.
- **C6.2 · Usar lenguaje llano y vocabulario familiar**: Las confirmaciones se entienden mejor cuando sus verbos son específicos y familiares.
- **C8.10 · Gestionar los pasos de cierre**: Un verbo explícito permite reconocer el cierre y distinguirlo de seguir practicando o descargar notas.

#### C8.7 · Diseñar caminos y conceptos basados en la tarea

**1. Principio**

El software debe ofrecer caminos claros y usar conceptos y acciones basados en la tarea del usuario, no en la implementación interna.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Los caminos usan conceptos del aprendizaje: comprender una expresión, comparar, producir, revisar, recordar y reutilizar. Pegar un correo permite revisar directamente; los ejemplos son casos del HTA general y no obligan a seguir una secuencia fija.

Localización real: `#learning-plan`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.7 · Diseñar caminos y conceptos basados en la tarea](docs/screenshots/actual/14_expresiones.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/14_expresiones.png).

**4. Principios relacionados**

- **C1.3 · Diseñar para las metas del usuario**: Las metas de aprender y producir inglés orientan los conceptos y caminos de la interacción.
- **C6.2 · Usar lenguaje llano y vocabulario familiar**: El lenguaje familiar debe nombrar las acciones y conceptos de la tarea del estudiante.
- **C8.5 · Proporcionar un rastro de información claro (information scent)**: El rastro de información resulta más claro cuando los destinos se describen con objetivos de la tarea.

#### C8.8 · Dar feedback, progreso y opción de volver atrás

**1. Principio**

La interfaz debe mostrar el progreso hacia la meta, confirmar los resultados y permitir volver atrás o deshacer.

Matriz original: **No cumple**. Estado actual: **Parcial**.

**2. Por qué**

Hay confirmaciones, notas persistentes y reversión de decisiones y versiones. No existe deshacer global de mensajes o todas las acciones; no se declara cumplimiento total.

Localización real: `[data-action="undo-correction"]`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C8.8 · Dar feedback, progreso y opción de volver atrás](docs/screenshots/actual/04_revision.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/04_revision.png).

**4. Principios relacionados**

- **C7.1 · No exigir recordar el estado o las acciones previas**: El feedback y las versiones conservadas permiten comprender una decisión y volver a un estado anterior.
- **C8.2 · Hacer altamente salientes los cambios importantes**: Un cambio importante debe percibirse y acompañarse de feedback y una vía de recuperación cuando corresponda.
- **C8.4 · Permitir marcar, mover o colorear elementos**: Marcar o retirar una palabra del repaso requiere feedback y una forma comprensible de cambiar la decisión.
- **C8.9 · Preferir caminos familiares y mostrar atajos**: Los atajos conocidos para actuar o cerrar paneles deben conservar un feedback comprensible.

#### C8.9 · Preferir caminos familiares y mostrar atajos

**1. Principio**

La interfaz debe apoyar los caminos familiares y los hábitos del usuario, y mostrar atajos para que los expertos puedan acelerar sin perder la comprensión.

Matriz original: **No cumple**. Estado actual: **Aplicado**.

**2. Por qué**

Se usan Enter para enviar, Shift+Enter para otra línea y Escape nativo para cerrar dialog. El compositor muestra los atajos familiares.

Localización real: `.composer-footnote`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.9 · Preferir caminos familiares y mostrar atajos](docs/screenshots/actual/01_inicio.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/01_inicio.png).

**4. Principios relacionados**

- **C7.8 · Preferir una navegación amplia y poco profunda**: El acceso directo y las convenciones conocidas permiten llegar a una acción con menos pasos de navegación.
- **C7.11 · Permitir autenticación sin datos arbitrarios**: Si se añadiera autenticación, convendría seguir mecanismos reconocibles sin imponer credenciales difíciles de recordar.
- **C8.8 · Dar feedback, progreso y opción de volver atrás**: Los atajos conocidos para actuar o cerrar paneles deben conservar un feedback comprensible.

#### C8.10 · Gestionar los pasos de cierre

**1. Principio**

La interfaz debe recordar o automatizar los pasos que el usuario tiende a olvidar al terminar la tarea principal.

Matriz original: **Cumple**. Estado actual: **Aplicado**.

**2. Por qué**

El cierre es una acción explícita en Mi aprendizaje: resume actividad, permite descargar notas y dejar una duda para retomar. No declara una tarea dominada por navegar hasta el final.

Localización real: `[data-action="finish"]`.

**3. Captura**

Captura del escenario descrito en «Por qué». Es evidencia de diseño del prototipo.

![C8.10 · Gestionar los pasos de cierre](docs/screenshots/actual/07_aprendizaje.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/07_aprendizaje.png).

**4. Principios relacionados**

- **C8.3 · Mostrar lo hecho y lo pendiente**: El cierre debe apoyarse en la actividad registrada y permitir reconocer qué queda pendiente.
- **C8.6 · Usar verbos específicos en las confirmaciones**: Un verbo explícito permite reconocer el cierre y distinguirlo de seguir practicando o descargar notas.

#### C8.11 · Revertir automáticamente los modos especiales

**1. Principio**

Los modos especiales deben volver al estado normal automáticamente, por tiempo o por liberación, o recordar de forma persistente que siguen activos.

Matriz original: **No cumple**. Estado actual: **Parcial**.

**2. Por qué**

La práctica sin modelo se indica de forma explícita y permite salir con Consultar el apoyo anterior. No expira por tiempo: una salida automática interrumpiría la recuperación al ritmo del estudiante.

Localización real: `#recall-banner`.

**3. Captura**

Captura del escenario descrito. Muestra la cobertura parcial; las limitaciones indicadas en «Por qué» siguen pendientes.

![C8.11 · Revertir automáticamente los modos especiales](docs/screenshots/actual/06_recuperar.png)

[Abrir captura en tamaño completo](docs/screenshots/actual/06_recuperar.png).

**4. Principios relacionados**

- **C7.5 · Evitar modos o hacer visible el modo actual**: Un modo especial debe ser reconocible y disponer de una salida; aquí la práctica sin modelo termina por decisión del usuario.
- **C7.10 · No exigir el recuerdo de datos o procedimientos**: Durante la recuperación sin modelo debe seguir disponible una vía explícita para volver al apoyo anterior.

## Límites de la evaluación

Las fichas, escenarios y reglas son material de demostración, no consultas a una IA o diccionario en vivo. Las fechas de aportes son registros locales; la adquisición de conocimiento debe evaluarse mediante explicaciones, transferencia y recuperación posterior con usuarios. No se declara una mejora medida de consultas, tiempo, tokens ni aprendizaje.
