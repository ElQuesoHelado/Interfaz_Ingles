# v6 · Correo y vocabulario en contexto

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

## Revisión final de observaciones · 15/12/2026

Interfaz revisada sobre `abd25ff`: conversación con desplazamiento interno, tarea y contexto persistentes, caja de mensaje visible, material plegable, protección de la acepción frente a otras oraciones y agrupación del lateral a 24 px del contenido. El mismo control de mapa de Mirada pasa a las herramientas laterales para dejar libre el envío.

El título y la respuesta nueva entran con fundidos de 180 ms. El indicador de etapa y el contexto cambian con un realce de 200 ms. Si llega una respuesta mientras lees un turno anterior, **Ir a la respuesta nueva** conserva tu posición hasta que decidas avanzar. La preferencia de movimiento reducido mantiene el cambio inmediato.

Las tarjetas de inicio protegen el texto escrito. **Ver sugerencia** y **Cambiar tarea** abren paneles junto a sus controles y mantienen **Enviar** disponible. Vocabulario conserva la palabra y capta la oración con o sin comillas. Si falta la oración, pide que la escribas y ofrece, por separado, la lectura de práctica. En recuperación, el mapa oculta las etiquetas reveladoras hasta consultar el apoyo anterior.

Verificación en Firefox con `python3 tools/test_final_review_v6.py`, en siete tamaños, temas claro y oscuro y ambos ajustes de movimiento. [Revisión inicial de las observaciones y capturas de referencia](docs/revision_v6/index.html).

Nueva versión basada en `../v5`, conservada sin cambios. La carpeta `../v2` fue eliminada por petición del usuario.

```bash
cd /home/misaelp/5to/IHC/v6
python3 start.py
```

Abrir **http://localhost:8006**. No requiere paquetes de frontend. El modo inicial usa respuestas preparadas. Qwen3 local sigue disponible en el selector Tutor; requiere Ollama y su modelo. Las conversaciones se guardan en el navegador por dirección y puerto; v6 no importa automáticamente las de v5.

- El inicio presenta las opciones **Redactar un correo** y **Entender una palabra**, junto con una caja para empezar con tu propio texto.
- Misma distribución antes y después de enviar; sin una tercera columna repentina.
- Panel lateral oscuro pegado al borde izquierdo; contenido principal centrado en el espacio restante (máximo 820 px) y sugerencias de entrada compactas (grupo de máximo 640 px).
- Zona de prompt destacada mediante un fondo propio en modo claro y oscuro; conserva una caja única de chat.
- Tarea y etapa visibles al desplazar; material junto a la conversación y plegable.
- Una caja de mensaje con acceso a **Escenarios**, **Ejemplo guiado** y **Ver sugerencia** cuando hay una disponible.
- Botón visible Modo oscuro / Modo claro en la cabecera. Guarda la elección en el navegador; inicialmente sigue el tema del sistema.
- Los nueve escenarios originales y sus manejadores son idénticos a v5; datos de tutor y funciones conservados.
- Cada sugerencia explica dónde hacer clic; permite añadir, editar, descartar y deshacer sin enviar.
- Contexto de consulta visible. En la demo se indica que la clasificación usa palabras clave; no se atribuye comprensión semántica al mock.

Prueba el ejemplo paso a paso, envíalo, acepta una corrección y compara versiones. También puedes consultar una palabra, practicar sin modelo y recuperar el apoyo anterior. Mirada conserva su integración.

## Verificación

```bash
python3 tools/test_studio_v5.py
python3 tools/test_learning_flow.py
python3 tools/test_focus_v6.py
python3 tools/test_chat_theme.py
python3 tools/test_navigation_scroll.py
```

Ejecutar las pruebas de navegador **secuencialmente**: comparten un archivo temporal. Firefox debe estar instalado.

Los documentos de HTA, las presentaciones y la guía de principios copiados desde v5 se conservan como antecedentes; no fueron reevaluados para v6. El historial de v5 está en `docs/README_V5_HISTORICO.md` y sus decisiones en `docs/REDISENO_V5.md`.

El mapa de ideas usa pasos de ancho adaptable con el texto completo, referencias al paso de origen y alternativas de cada bifurcación. **Ver mapa completo** abre las ramas y permite retomar un paso. Prueba específica en `tools/test_idea_map_v6.py`.
