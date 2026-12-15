# Guía de principios IHC · evaluación de la interfaz

Revisión: 13/12/2026. Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo.

Evaluación técnica de la interfaz actual de correo y vocabulario. El módulo Mirada queda fuera de la valoración y de todas las capturas. La matriz original (44 Cumple y 27 No cumple) se conserva intacta.

Aplicado: evidencia de diseño inspeccionable. Parcial: cobertura incompleta. Pendiente: comprobación con usuarios o dispositivos. No aplica: situación ausente. No se afirma validación experimental.

Formato: Principio → Por qué → Captura → Relacionados. Evidencias recortadas; las relaciones orientan la lectura y no prueban cumplimiento.

## Resultado

| Estado actual | Cantidad |
|---|---:|
| Aplicado | 43 |
| No aplica | 13 |
| Parcial | 13 |
| Pendiente | 2 |

## Los 71 principios

#### C1.1 · Evitar la ambigüedad

**Principio:** Cada elemento de la interfaz debe tener una sola interpretación plausible para el usuario objetivo.

**Por qué — Aplicado:** Los botones indican qué añaden, conservan o deshacen; el ejemplo anuncia cada parte antes de continuar.

Matriz original: Cumple.

![C1.1: evidencia recortada](docs/screenshots/principios-v5/ejemplo.png)



**Relacionados:** C8.6, C3.8.

#### C1.2 · Mantener consistencia de ubicación y apariencia

**Principio:** La misma función debe aparecer en la misma posición, con el mismo color, tipografía, forma y comportamiento en todas las pantallas donde aparezca.

**Por qué — Aplicado:** Cabecera, navegación y compositor mantienen su ubicación y apariencia entre correo y vocabulario.

Matriz original: Cumple.

![C1.2: evidencia recortada](docs/screenshots/principios-v5/cabecera.png)



**Relacionados:** C2.2, C5.9.

#### C1.3 · Diseñar para las metas del usuario

**Principio:** En cada punto de la interacción, la información necesaria para el objetivo del usuario debe estar disponible, ser prominente y estar claramente ligada a la acción siguiente.

**Por qué — Aplicado:** Las sugerencias aparecen junto al mensaje y orientan la consulta según destinatario e intención.

Matriz original: Cumple.

![C1.3: evidencia recortada](docs/screenshots/principios-v5/sugerencia.png)



**Relacionados:** C5.1, C8.7.

#### C2.1 · Proximidad: agrupar lo relacionado

**Principio:** Los elementos relacionados deben estar más cerca entre sí que de los elementos no relacionados; el espacio en blanco debe separar grupos.

**Por qué — Aplicado:** Cada propuesta reúne original, alternativa, explicación y decisiones dentro de una tarjeta.

Matriz original: Cumple.

![C2.1: evidencia recortada](docs/screenshots/principios-v5/revision.png)



**Relacionados:** C3.4, C3.8.

#### C2.2 · Similitud: mismo aspecto para la misma función

**Principio:** Los elementos que cumplen la misma función deben parecerse; los que cumplen funciones distintas deben diferenciarse visualmente.

**Por qué — Aplicado:** Las decisiones equivalentes reutilizan botones, tarjetas y estados visuales.

Matriz original: Cumple.

![C2.2: evidencia recortada](docs/screenshots/principios-v5/decisiones.png)



**Relacionados:** C1.2, C3.7.

#### C2.3 · Continuidad: alinear y no interrumpir

**Principio:** Los elementos deben alinearse siguiendo líneas, columnas o bordes continuos; una secuencia visual no debe interrumpirse sin motivo.

**Por qué — Aplicado:** Las comparaciones y sus bloques comparten bordes y columnas continuas.

Matriz original: Cumple.

![C2.3: evidencia recortada](docs/screenshots/principios-v5/comparacion.png)



**Relacionados:** C6.8, C2.5.

#### C2.4 · Cierre: formas simples y reconocibles

**Principio:** Las formas deben ser lo bastante simples y completas para que el sistema visual las reconozca como un todo, sin exigir contornos perfectos ni detalles innecesarios.

**Por qué — Aplicado:** Los iconos de documento y libro son simples y acompañan etiquetas legibles.

Matriz original: Cumple.

![C2.4: evidencia recortada](docs/screenshots/principios-v5/entradas.png)



**Relacionados:** C5.10, C2.8.

#### C2.5 · Simetría: reducir complejidad

**Principio:** Los layouts y las tablas deben usar simetría y equilibrio para reducir la complejidad visual y facilitar la comparación.

**Por qué — Aplicado:** Las alternativas se presentan en columnas equilibradas y se apilan en móvil.

Matriz original: Cumple.

![C2.5: evidencia recortada](docs/screenshots/principios-v5/comparacion.png)



**Relacionados:** C2.3, C6.8.

#### C2.6 · Figura/fondo: separar planos

**Principio:** El primer plano debe distinguirse claramente del fondo; modales, overlays y menús deben percibirse como planos separados.

**Por qué — Aplicado:** El panel solicitado se distingue del fondo, conserva el foco modal y permite cerrarlo.

Matriz original: Cumple.

![C2.6: evidencia recortada](docs/screenshots/principios-v5/modal.png)



**Relacionados:** C5.5, C4.6.

#### C2.7 · Destino común: lo que se mueve junto está relacionado

**Principio:** Los elementos que se mueven juntos se perciben como relacionados; el movimiento debe agrupar lo que pertenece al mismo objeto y separar lo que no.

**Por qué — No aplica:** El flujo de aprendizaje no utiliza objetos animados que necesiten agruparse por movimiento.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C5.7, C2.8.

#### C2.8 · Revisar las agrupaciones combinadas

**Principio:** La pantalla debe revisarse con todos los principios Gestalt actuando a la vez para detectar agrupaciones, jerarquías o relaciones no intencionadas.

**Por qué — Parcial:** La agrupación es reconocible; las acciones repetidas del chat y el material lateral pueden competir visualmente.

Matriz original: No cumple.

![C2.8: evidencia recortada](docs/screenshots/principios-v5/revision.png)



**Relacionados:** C2.4, C2.7.

#### C3.1 · Presentar información tersa y estructurada

**Principio:** La información debe presentarse de forma breve y estructurada: listas, tablas o bloques con etiquetas, en lugar de párrafos largos para instrucciones o datos comparables.

**Por qué — Aplicado:** Original, propuesta y explicación se separan mediante rótulos y bloques breves.

Matriz original: Cumple.

![C3.1: evidencia recortada](docs/screenshots/principios-v5/revision.png)



**Relacionados:** C6.9, C6.10.

#### C3.2 · Establecer una jerarquía visual

**Principio:** La pantalla debe dividirse en secciones y subsecciones con una jerarquía clara de tamaño, prominencia y posición; lo más importante debe estar arriba y tener más peso visual.

**Por qué — Aplicado:** Título, objetivo, tarjetas y acciones forman una jerarquía visual reconocible.

Matriz original: Cumple.

![C3.2: evidencia recortada](docs/screenshots/principios-v5/inicio.png)



**Relacionados:** C2.8, C7.7.

#### C3.3 · Usar encabezados semánticos

**Principio:** Los encabezados deben usar elementos y niveles semánticos reales (`h1`–`h6` o roles equivalentes), de modo que un lector de pantalla pueda navegar por la estructura.

**Por qué — Parcial:** Existen encabezados semánticos; algunos h2 de tarjetas se intercalan con otras secciones y requieren revisar la jerarquía completa.

Matriz original: No cumple.

![C3.3: evidencia recortada](docs/screenshots/principios-v5/revision.png)



**Relacionados:** C3.2, C6.9.

#### C3.4 · Agrupar contenido similar

**Principio:** El contenido del mismo tipo debe compartir estilo visual o estar dentro de un área claramente definida; el contenido de tipos distintos debe separarse.

**Por qué — Aplicado:** Los ejemplos de correo y vocabulario se organizan en grupos y tarjetas del mismo tipo.

Matriz original: Cumple.

![C3.4: evidencia recortada](docs/screenshots/principios-v5/ejemplos.png)



**Relacionados:** C2.1, C8.5.

#### C3.5 · Agrupar los datos en bloques (chunking)

**Principio:** Los números largos deben agruparse en partes legibles; la interfaz debe permitir o aplicar separadores y formato.

**Por qué — No aplica:** Las tareas de aprendizaje no presentan números largos que necesiten separadores.

Matriz original: Cumple.

Sin captura: situación no aplicable.

**Relacionados:** C3.6, C6.9.

#### C3.6 · Usar campos segmentados cuando reduzcan errores

**Principio:** Fechas, teléfonos y números compuestos deben dividirse en campos o segmentos cuando eso reduzca ambigüedad y errores de formato.

**Por qué — No aplica:** No se solicitan teléfonos, fechas ni identificadores compuestos en formularios.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C3.5, C3.7.

#### C3.7 · Usar controles específicos para cada tipo de dato

**Principio:** Los valores con un dominio limitado deben capturarse con controles que impidan datos inválidos: calendario, menús, selectores o controles híbridos.

**Por qué — Aplicado:** Tarea, etapa y decisiones acotadas se eligen mediante botones; el texto libre se reserva para mensajes.

Matriz original: Cumple.

![C3.7: evidencia recortada](docs/screenshots/principios-v5/etapas.png)



**Relacionados:** C2.2, C3.6.

#### C3.8 · Mantener las etiquetas junto a sus valores

**Principio:** Cada etiqueta debe estar arriba o a la izquierda de su valor, y la proximidad debe dejar claro a qué dato pertenece; nunca debe estar debajo del valor.

**Por qué — Aplicado:** Tu frase y Propuesta aparecen encima del texto al que corresponden.

Matriz original: Cumple.

![C3.8: evidencia recortada](docs/screenshots/principios-v5/revision.png)



**Relacionados:** C1.1, C2.1.

#### C3.9 · Evitar el ruido en los resultados de búsqueda

**Principio:** Los resultados de búsqueda deben mostrar información relevante y estructurada, sin repetir navegación, metadatos o texto que dificulte el escaneo.

**Por qué — No aplica:** La interfaz no incluye una página de resultados de búsqueda.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C6.11, C7.6.

#### C4.1 · Usar colores distintivos

**Principio:** Para codificar categorías o estados, se deben preferir colores que producen una señal fuerte en un solo canal: rojo, verde, amarillo, azul, negro y blanco.

**Por qué — Aplicado:** Gramática se distingue en azul y Tono en ocre, con sus nombres escritos.

Matriz original: Cumple.

![C4.1: evidencia recortada](docs/screenshots/principios-v5/gramatica.png)



**Relacionados:** C4.5, C4.3.

#### C4.2 · No yuxtaponer colores opuestos fuertes

**Principio:** No se deben colocar directamente juntos colores opuestos fuertes (rojo/verde, azul/amarillo) porque producen una sensación de vibración o brillo incómodo.

**Por qué — Aplicado:** Las categorías usan fondos suaves, sin pares complementarios saturados en contacto.

Matriz original: No cumple.

![C4.2: evidencia recortada](docs/screenshots/principios-v5/tono.png)



**Relacionados:** C4.4, C6.5.

#### C4.3 · Diferenciar por saturación y brillo, no solo por tono

**Principio:** Los colores que transmiten información deben diferenciarse por saturación y brillo además del tono; no se deben usar diferencias sutiles de tono.

**Por qué — Parcial:** Las categorías cambian de tono; no se demuestra una diferencia suficiente de brillo y saturación en todos los estados.

Matriz original: Cumple.

![C4.3: evidencia recortada](docs/screenshots/principios-v5/gramatica.png)



**Relacionados:** C4.1, C4.4.

#### C4.4 · Evitar pares problemáticos para daltonismo

**Principio:** No se deben usar pares que las personas con daltonismo no distinguen para transmitir información: rojo oscuro/negro, rojo oscuro/verde oscuro, azul/morado y verde claro/blanco.

**Por qué — Parcial:** No se usa rojo/verde para decidir; falta comprobar todos los estados con simulaciones de deficiencia de visión cromática.

Matriz original: Cumple.

![C4.4: evidencia recortada](docs/screenshots/principios-v5/decisiones.png)



**Relacionados:** C4.2, C4.3.

#### C4.5 · No usar color como único canal

**Principio:** Ningún significado debe depender exclusivamente del color; todo estado o categoría codificada por color debe tener una señal redundante: texto, icono, forma, patrón o posición.

**Por qué — Aplicado:** El estado se comunica con nombres, textos y decisiones, además del color.

Matriz original: Cumple.

![C4.5: evidencia recortada](docs/screenshots/principios-v5/decision_aplicada.png)



**Relacionados:** C4.1, C4.4.

#### C4.6 · Asegurar contraste de los elementos no textuales

**Principio:** Iconos, bordes, controles, indicadores de foco y estados no textuales deben tener contraste suficiente con su fondo para ser perceptibles en condiciones normales.

**Por qué — Parcial:** Los controles tienen contornos e indicadores de foco; falta medir todos sus contrastes y estados.

Matriz original: No cumple.

![C4.6: evidencia recortada](docs/screenshots/principios-v5/decisiones.png)



**Relacionados:** C2.6, C6.6.

#### C4.7 · Considerar las condiciones externas de visualización

**Principio:** El uso del color debe funcionar en distintas pantallas, modos, ángulos de visión y condiciones de luz; no se puede depender de un monitor calibrado ni de un único modo.

**Por qué — Pendiente:** Una captura no comprueba legibilidad bajo distintas pantallas, reflejos o condiciones de iluminación.

Matriz original: No cumple.

![C4.7: evidencia recortada](docs/screenshots/principios-v5/inicio.png)

Contexto; no demuestra la comprobación pendiente.

**Relacionados:** C6.12, C6.6.

#### C5.1 · Colocar la información importante donde mira el usuario

**Principio:** La información nueva, importante o cambiada debe aparecer en la fóvea o cerca del punto donde el usuario está mirando y actuando, no solo en la periferia.

**Por qué — Aplicado:** La sugerencia se presenta junto a la escritura; las razones aparecen junto al fragmento revisado.

Matriz original: Cumple.

![C5.1: evidencia recortada](docs/screenshots/principios-v5/sugerencia.png)



**Relacionados:** C1.3, C5.2.

#### C5.2 · Mostrar los errores junto a su causa

**Principio:** El mensaje de error debe aparecer en la zona de atención del usuario y quedar asociado al control que lo causó.

**Por qué — Parcial:** El fallo del tutor se muestra dentro del chat con Volver a intentar; falta comprobar el conjunto de errores posibles.

Matriz original: No cumple.

![C5.2: evidencia recortada](docs/screenshots/principios-v5/error.png)

Error del tutor simulado para inspeccionar su presentación.

**Relacionados:** C5.1, C5.3.

#### C5.3 · Marcar el error con símbolo y reservar el rojo

**Principio:** Los errores deben marcarse con un símbolo estándar además del color; el rojo debe reservarse para errores o alertas y no usarse para información no crítica.

**Por qué — Aplicado:** La revisión gramatical incluye un triángulo y su etiqueta; el rojo no se utiliza para preferencias de tono.

Matriz original: No cumple.

![C5.3: evidencia recortada](docs/screenshots/principios-v5/gramatica.png)



**Relacionados:** C4.5, C5.2.

#### C5.4 · Usar señales que “pop” en la periferia

**Principio:** Para que un elemento destaque en la periferia, se deben usar diferencias que la visión periférica detecta: color, movimiento, peso de fuente o forma gruesa. La forma de una letra o el detalle fino no hacen pop-out.

**Por qué — No aplica:** No hay avisos periféricos urgentes dentro del flujo de aprendizaje.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C5.10, C5.8.

#### C5.5 · Reservar los pop-ups para lo crítico

**Principio:** Los diálogos de error o pop-ups deben usarse solo para condiciones críticas o pérdida de datos; no para confirmaciones menores ni para marketing.

**Por qué — Aplicado:** Los paneles se abren por petición del usuario; las confirmaciones menores permanecen en el contexto.

Matriz original: No cumple.

![C5.5: evidencia recortada](docs/screenshots/principios-v5/explicacion.png)



**Relacionados:** C2.6, C8.1.

#### C5.6 · Usar sonido con moderación

**Principio:** El sonido puede atraer la atención, pero debe usarse solo en situaciones controladas, con equivalente visual y respetando el silencio del sistema.

**Por qué — No aplica:** La interfaz de aprendizaje no emplea alertas sonoras.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C5.8, C7.2.

#### C5.7 · Mantener el movimiento o parpadeo breve

**Principio:** Si se usa movimiento o parpadeo para atraer atención, debe durar aproximadamente 0.25–0.5 segundos y detenerse; nunca debe ser persistente.

**Por qué — No aplica:** No hay parpadeos ni avisos animados cuya duración deba limitarse.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C2.7, C5.8.

#### C5.8 · Evitar la habituación a las alertas

**Principio:** Las alertas fuertes (pop-ups, sonidos, movimiento, rojo) deben reservarse para lo crítico; su uso frecuente hace que el usuario las ignore.

**Por qué — Aplicado:** Los cambios se confirman sin sonidos ni ventanas automáticas que interrumpan la práctica.

Matriz original: Cumple.

![C5.8: evidencia recortada](docs/screenshots/principios-v5/decision_aplicada.png)



**Relacionados:** C5.4, C5.6.

#### C5.9 · No mover los ítems de menús, listas o paletas

**Principio:** Los ítems de menús, listas y paletas deben mantener posiciones estables; no se deben reordenar dinámicamente por frecuencia de uso.

**Por qué — Aplicado:** El historial conserva categorías y conversaciones en orden estable, sin priorizarlas por frecuencia.

Matriz original: Cumple.

![C5.9: evidencia recortada](docs/screenshots/principios-v5/historial.png)



**Relacionados:** C1.2, C7.10.

#### C5.10 · Diseñar iconos distintivos para la periferia

**Principio:** Los iconos deben distinguirse por color y forma gruesa, no por detalles finos, para que puedan reconocerse a tamaño pequeño o en visión periférica.

**Por qué — Aplicado:** Documento, libro e historial tienen siluetas diferentes y nombres accesibles.

Matriz original: Cumple.

![C5.10: evidencia recortada](docs/screenshots/principios-v5/entradas.png)



**Relacionados:** C2.4, C5.4.

#### C6.1 · Usar un tamaño de texto legible

**Principio:** El texto de cuerpo debe poder leerse sin zoom al 100 % en el dispositivo objetivo; el texto esencial no debe estar por debajo del tamaño base del sistema.

**Por qué — Parcial:** El cuerpo es legible a tamaño normal, pero el compositor usa 15 px y algunas etiquetas y botones son más pequeños.

Matriz original: No cumple.

![C6.1: evidencia recortada](docs/screenshots/principios-v5/movil.png)



**Relacionados:** C6.3, C6.12.

#### C6.2 · Usar lenguaje llano y vocabulario familiar

**Principio:** La interfaz debe usar palabras familiares para el usuario objetivo, un vocabulario consistente y frases directas; la jerga, las abreviaturas no explicadas y los términos legales innecesarios deben eliminarse o explicarse.

**Por qué — Aplicado:** Las instrucciones usan español directo y explican las expresiones inglesas en contexto.

Matriz original: Cumple.

![C6.2: evidencia recortada](docs/screenshots/principios-v5/expresion.png)



**Relacionados:** C8.7, C8.6.

#### C6.3 · Usar tipografías familiares y legibles

**Principio:** El texto de cuerpo debe usar tipografías familiares, con formas de letra claras; se deben evitar fuentes decorativas, outline o script para texto largo.

**Por qué — Aplicado:** El texto utiliza una familia sans serif familiar, sin fuentes decorativas en los párrafos.

Matriz original: Cumple.

![C6.3: evidencia recortada](docs/screenshots/principios-v5/lectura.png)



**Relacionados:** C6.1, C6.4.

#### C6.4 · No usar TODO EN MAYÚSCULAS en el cuerpo

**Principio:** El texto de cuerpo y las instrucciones deben usar mayúsculas y minúsculas; las mayúsculas sostenidas se reservan para etiquetas cortas, siglas o títulos breves.

**Por qué — Aplicado:** Las instrucciones y los párrafos combinan mayúsculas y minúsculas; las versales quedan en rótulos breves.

Matriz original: Cumple.

![C6.4: evidencia recortada](docs/screenshots/principios-v5/inicio.png)



**Relacionados:** C6.3, C6.9.

#### C6.5 · Evitar fondos ruidosos detrás del texto

**Principio:** El texto debe ir sobre un fondo sólido o lo bastante tranquilo; no se debe colocar texto esencial sobre patrones, imágenes detalladas o gradientes que dificulten el reconocimiento.

**Por qué — Aplicado:** La lectura y las explicaciones se presentan sobre fondos sólidos y tranquilos.

Matriz original: Cumple.

![C6.5: evidencia recortada](docs/screenshots/principios-v5/lectura.png)



**Relacionados:** C4.2, C6.6.

#### C6.6 · Asegurar contraste de texto suficiente

**Principio:** El texto debe tener una relación de contraste de al menos 4.5:1 con su fondo (3:1 para texto grande), en todos los estados.

**Por qué — Parcial:** Predomina texto oscuro sobre fondo claro; falta medir la relación de contraste de todos los estados.

Matriz original: No cumple.

![C6.6: evidencia recortada](docs/screenshots/principios-v5/lectura.png)



**Relacionados:** C4.6, C4.7.

#### C6.7 · No centrar párrafos de texto

**Principio:** Los párrafos de varias líneas deben alinearse a la izquierda en idiomas LTR y a la derecha en RTL; no se deben centrar ni usar alineación irregular que obligue a recalcular el inicio de cada línea.

**Por qué — Aplicado:** Los párrafos, ejemplos y explicaciones se alinean a la izquierda.

Matriz original: Cumple.

![C6.7: evidencia recortada](docs/screenshots/principios-v5/lectura.png)



**Relacionados:** C6.8, C6.12.

#### C6.8 · Mantener una alineación consistente

**Principio:** La alineación debe ser consistente dentro de cada bloque y entre bloques equivalentes; no se debe mezclar izquierda, centro y derecha sin una razón de jerarquía.

**Por qué — Aplicado:** Los bloques de comparación mantienen alineación y márgenes consistentes.

Matriz original: Cumple.

![C6.8: evidencia recortada](docs/screenshots/principios-v5/comparacion.png)



**Relacionados:** C2.3, C2.5.

#### C6.9 · Formatear el texto para escaneo

**Principio:** El texto debe formatearse para facilitar el escaneo: encabezados, listas, tablas, negritas selectivas y párrafos cortos.

**Por qué — Aplicado:** Encabezados, rótulos y separación permiten localizar el original, la propuesta y su explicación.

Matriz original: Cumple.

![C6.9: evidencia recortada](docs/screenshots/principios-v5/revision.png)



**Relacionados:** C3.1, C3.3.

#### C6.10 · Minimizar la prosa

**Principio:** La interfaz debe usar la menor cantidad de texto necesaria para que el usuario complete su objetivo; el texto sobrante se elimina, se acorta o se mueve a divulgación progresiva.

**Por qué — Parcial:** El inicio es breve y la guía avanza por partes; al acumular mensajes permanecen instrucciones y acciones repetidas.

Matriz original: Cumple.

![C6.10: evidencia recortada](docs/screenshots/principios-v5/ejemplo.png)



**Relacionados:** C3.1, C6.11.

#### C6.11 · Eliminar la repetición que entierra información

**Principio:** Se deben eliminar palabras, líneas o metadatos repetidos que dificulten distinguir la información importante.

**Por qué — Parcial:** El borrador lateral repite material del chat y las tarjetas conservan acciones anteriores; el panel puede plegarse.

Matriz original: Cumple.

![C6.11: evidencia recortada](docs/screenshots/principios-v5/material.png)



**Relacionados:** C3.9, C6.10.

#### C6.12 · Probar la lectura con usuarios reales

**Principio:** La legibilidad y la comprensión del texto esencial deben probarse con la población objetivo; si hay captcha, debe ofrecer alternativa legible o no visual.

**Por qué — Pendiente:** Falta probar legibilidad y comprensión con estudiantes del público objetivo.

Matriz original: No cumple.

![C6.12: evidencia recortada](docs/screenshots/principios-v5/lectura.png)

Contexto; no demuestra la comprobación pendiente.

**Relacionados:** C4.7, C6.1.

#### C7.1 · No exigir recordar el estado o las acciones previas

**Principio:** La interfaz debe mostrar el estado del sistema, el contexto actual y lo que el usuario ya hizo, en lugar de exigir que lo recuerde.

**Por qué — Aplicado:** Historial, aportes y versiones permiten retomar el contexto y las acciones anteriores.

Matriz original: Cumple.

![C7.1: evidencia recortada](docs/screenshots/principios-v5/aportes.png)



**Relacionados:** C8.3, C8.8.

#### C7.2 · Mantener la salida de voz breve y segmentada

**Principio:** Las interfaces de voz deben limitar la cantidad de información por turno, usar frases cortas y dividir la interacción en segmentos.

**Por qué — No aplica:** No existe una interacción de voz que deba segmentarse en turnos breves.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C5.6, C7.3.

#### C7.3 · Limitar las listas de opciones en VUI

**Principio:** Las listas de opciones o resultados por voz no deben superar las 4–5 opciones por turno, salvo que los elementos sean muy familiares.

**Por qué — No aplica:** No se presentan listas de opciones mediante voz.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C7.2, C7.4.

#### C7.4 · Apoyar la VUI con salida visual cuando haya pantalla

**Principio:** Si el dispositivo de voz tiene pantalla, la información debe mostrarse también de forma visual para reducir la carga de memoria.

**Por qué — No aplica:** No existe una interfaz de voz que necesite apoyo visual.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C7.2, C7.3.

#### C7.5 · Evitar modos o hacer visible el modo actual

**Principio:** Si una acción produce efectos distintos según el estado del sistema, el modo actual debe ser visible de forma persistente. La opción preferida es no introducir modos.

**Por qué — Aplicado:** La tarea y la etapa permanecen visibles; el intento sin modelo muestra un aviso explícito.

Matriz original: Cumple.

![C7.5: evidencia recortada](docs/screenshots/principios-v5/modo.png)



**Relacionados:** C8.11, C8.3.

#### C7.6 · Mostrar los términos de búsqueda en los resultados

**Principio:** La página de resultados debe mostrar la consulta que los generó y permitir editarla.

**Por qué — No aplica:** No hay una pantalla de resultados de búsqueda externa.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C3.9, C7.1.

#### C7.7 · Mantener una sola llamada a la acción dominante

**Principio:** Cada página o pantalla debe tener una llamada a la acción dominante por objetivo; no debe haber varias acciones primarias compitiendo.

**Por qué — Parcial:** Cada tarjeta prioriza una acción, pero varias tarjetas anteriores pueden conservar botones primarios simultáneos.

Matriz original: Cumple.

![C7.7: evidencia recortada](docs/screenshots/principios-v5/decisiones.png)



**Relacionados:** C3.2, C8.5.

#### C7.8 · Preferir una navegación amplia y poco profunda

**Principio:** La navegación debe organizarse en jerarquías amplias y poco profundas; se deben evitar las jerarquías estrechas y profundas.

**Por qué — Aplicado:** Las dos actividades principales y los paneles se abren directamente, sin menús profundos.

Matriz original: Cumple.

![C7.8: evidencia recortada](docs/screenshots/principios-v5/entradas.png)



**Relacionados:** C7.9, C8.9.

#### C7.9 · Mostrar la ruta de navegación (breadcrumbs) en jerarquías profundas

**Principio:** En jerarquías de más de dos niveles, la interfaz debe mostrar una ruta de navegación que indique dónde está el usuario.

**Por qué — No aplica:** La navegación no presenta una jerarquía de páginas de más de dos niveles.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C7.8, C7.5.

#### C7.10 · No exigir el recuerdo de datos o procedimientos

**Principio:** La interfaz no debe exigir que el usuario recuerde datos o procedimientos arbitrarios; las instrucciones, los datos y las ayudas deben estar disponibles en el momento de uso.

**Por qué — Aplicado:** Reglas y modelos siguen disponibles; la recuperación sin apoyo es voluntaria y permite volver a consultarlos.

Matriz original: Cumple.

![C7.10: evidencia recortada](docs/screenshots/principios-v5/recuperacion.png)



**Relacionados:** C5.9, C7.11.

#### C7.11 · Permitir autenticación sin datos arbitrarios

**Principio:** La autenticación debe permitir preguntas de seguridad creadas por el usuario o métodos alternativos de recuperación, en lugar de imponer datos arbitrarios.

**Por qué — No aplica:** El prototipo no gestiona autenticación ni recuperación de contraseñas.

Matriz original: No cumple.

Sin captura: situación no aplicable.

**Relacionados:** C7.10, C8.9.

#### C8.1 · Hacer que el software pase a segundo plano

**Principio:** La interfaz debe permitir que el usuario se concentre en su objetivo, no en la herramienta; el software no debe llamar la atención sobre sí mismo.

**Por qué — Parcial:** La práctica ocupa el centro, pero mapa, material lateral y acciones acumuladas pueden competir con la tarea.

Matriz original: Cumple.

![C8.1: evidencia recortada](docs/screenshots/principios-v5/material.png)



**Relacionados:** C5.5, C6.10.

#### C8.2 · Hacer altamente salientes los cambios importantes

**Principio:** Los cambios importantes deben ser evidentes: resaltarse, animarse brevemente o anunciarse; no se debe confiar en que el usuario los note por sí solo.

**Por qué — Aplicado:** Aplicar una sugerencia cambia el texto y deja un estado explícito con opción de deshacer.

Matriz original: Cumple.

![C8.2: evidencia recortada](docs/screenshots/principios-v5/decision_aplicada.png)



**Relacionados:** C8.8, C4.5.

#### C8.3 · Mostrar lo hecho y lo pendiente

**Principio:** La interfaz debe indicar qué ha hecho el usuario y qué queda pendiente: leído/no leído, visitado/no visitado, completado/pendiente.

**Por qué — Aplicado:** La ruta identifica etapa actual y aportes guardados, sin confundir navegación con dominio.

Matriz original: Cumple.

![C8.3: evidencia recortada](docs/screenshots/principios-v5/etapas.png)



**Relacionados:** C7.1, C7.5.

#### C8.4 · Permitir marcar, mover o colorear elementos

**Principio:** La interfaz debe permitir que el usuario marque, mueva, etiquete o coloree elementos para indicar qué ya trabajó y qué no.

**Por qué — Aplicado:** Guardar palabra y Quitar del repaso permiten marcar qué vocabulario se desea trabajar después.

Matriz original: No cumple.

![C8.4: evidencia recortada](docs/screenshots/principios-v5/guardar.png)



**Relacionados:** C7.1, C8.8.

#### C8.5 · Proporcionar un rastro de información claro (information scent)

**Principio:** En cada punto de decisión, las opciones deben indicar claramente a qué objetivo llevan; cada objetivo importante debe tener un camino visible.

**Por qué — Aplicado:** Las ideas y sus botones anticipan la actividad; la guía indica qué parte añadirá el siguiente paso.

Matriz original: Cumple.

![C8.5: evidencia recortada](docs/screenshots/principios-v5/ejemplo.png)



**Relacionados:** C3.4, C7.7.

#### C8.6 · Usar verbos específicos en las confirmaciones

**Principio:** Los botones de confirmación deben usar verbos específicos que describan la acción y su consecuencia, no “OK” y “Cancelar” genéricos.

**Por qué — Aplicado:** Usar esta sugerencia, Conservar mi frase y Deshacer decisión nombran acciones concretas.

Matriz original: Cumple.

![C8.6: evidencia recortada](docs/screenshots/principios-v5/decisiones.png)



**Relacionados:** C1.1, C6.2.

#### C8.7 · Diseñar caminos y conceptos basados en la tarea

**Principio:** El software debe ofrecer caminos claros y usar conceptos y acciones basados en la tarea del usuario, no en la implementación interna.

**Por qué — Aplicado:** Los caminos siguen comprender, producir, revisar, recordar y transferir, con acceso libre a los apoyos.

Matriz original: Cumple.

![C8.7: evidencia recortada](docs/screenshots/principios-v5/expresion.png)



**Relacionados:** C1.3, C6.2.

#### C8.8 · Dar feedback, progreso y opción de volver atrás

**Principio:** La interfaz debe mostrar el progreso hacia la meta, confirmar los resultados y permitir volver atrás o deshacer.

**Por qué — Parcial:** Hay confirmaciones, versiones y deshacer decisiones; no existe una reversión global de todas las acciones.

Matriz original: No cumple.

![C8.8: evidencia recortada](docs/screenshots/principios-v5/decision_aplicada.png)



**Relacionados:** C7.1, C8.2.

#### C8.9 · Preferir caminos familiares y mostrar atajos

**Principio:** La interfaz debe apoyar los caminos familiares y los hábitos del usuario, y mostrar atajos para que los expertos puedan acelerar sin perder la comprensión.

**Por qué — Aplicado:** El compositor muestra Enter y Shift+Enter; los paneles admiten Escape.

Matriz original: No cumple.

![C8.9: evidencia recortada](docs/screenshots/principios-v5/atajos.png)



**Relacionados:** C7.8, C7.11.

#### C8.10 · Gestionar los pasos de cierre

**Principio:** La interfaz debe recordar o automatizar los pasos que el usuario tiende a olvidar al terminar la tarea principal.

**Por qué — Aplicado:** El cierre resume la actividad y ofrece dejar una duda y descargar las notas.

Matriz original: Cumple.

![C8.10: evidencia recortada](docs/screenshots/principios-v5/cierre.png)



**Relacionados:** C8.3, C8.6.

#### C8.11 · Revertir automáticamente los modos especiales

**Principio:** Los modos especiales deben volver al estado normal automáticamente, por tiempo o por liberación, o recordar de forma persistente que siguen activos.

**Por qué — Aplicado:** El intento sin modelo mantiene un aviso visible y ofrece consultar apoyo para salir de ese estado.

Matriz original: No cumple.

![C8.11: evidencia recortada](docs/screenshots/principios-v5/recuperacion.png)



**Relacionados:** C7.5, C7.10.
