# v6 · Correo y vocabulario en contexto

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

## Chat y contexto lateral · 16/12/2026

La conversación ocupa el centro: tu mensaje aparece como una burbuja a la derecha y después llegan las respuestas preparadas, una a una, con texto progresivo. El compositor permanece abajo. La tarea, las etapas y el material de correo o vocabulario están en un lateral; en pantallas menores de 1100 px se abren desde **Contexto y material**, sin mover el chat ni cubrir el envío. La palabra se resalta dentro de su oración.

El mapa lateral conserva forma de árbol: cada continuación cuelga de su paso de origen, con líneas y bifurcaciones. **Ver todos los pasos** abre los textos completos, su origen y las bifurcaciones. Volver a un paso conserva las otras ramas. Se retiran las transiciones de toda la página y las cajas grandes sobre los mensajes. El material sigue ocultándose durante los intentos sin apoyo.

Al pulsar una sugerencia del tutor, su petición aparece primero como un prompt del usuario y después llega la respuesta. El texto todavía sin enviar se conserva; las sugerencias no cuentan como producciones propias. Añadir o editar una sugerencia del compositor sigue preparando el texto sin enviarlo automáticamente.

El historial ya leído no vuelve a animarse. Movimiento reducido muestra todo directamente; las capturas se generan con esa preferencia para registrar el contenido completo. `test_reply_motion.py` comprueba los nueve escenarios y el retorno al historial en escritorio y móvil. Las correcciones pendientes de decisión también reciben el efecto; ese estado no se confunde con esperar una respuesta de IA.

`docs/revision_v6` y `test_final_review_v6.py` documentan una revisión anterior. Las pruebas vigentes están en la sección de verificación inferior. Las guías y los HTA heredados siguen siendo antecedentes, sin una nueva evaluación de aprendizaje.

Nueva versión basada en `../v5`, conservada sin cambios. La carpeta `../v2` fue eliminada por petición del usuario.

```bash
cd /home/misaelp/5to/IHC/v6
python3 start.py
```

Abrir **http://localhost:8006**. No requiere paquetes de frontend. El modo inicial usa respuestas preparadas. Qwen3 local sigue disponible en el selector Tutor; requiere Ollama y su modelo. Las conversaciones se guardan en el navegador por dirección y puerto; v6 no importa automáticamente las de v5.

- Inicio con dos ideas opcionales y un único campo de mensaje.
- Chat central con desplazamiento propio y compositor visible.
- Contexto, etapas y material en el lateral; acceso plegable en móvil.
- Mensajes nuevos animados en secuencia y respeto del movimiento reducido.
- Tema claro u oscuro persistente, con preferencia inicial del sistema.
- Escenarios, versiones, deshacer, notas y seguimiento de mirada conservados.
- Sugerencias editables que se añaden al mensaje sin enviarlo automáticamente.
- Respuestas preparadas identificadas como ejemplos y clasificación limitada a palabras clave.

Prueba el ejemplo paso a paso, envíalo, acepta una corrección y compara versiones. También puedes consultar una palabra, practicar sin modelo y recuperar el apoyo anterior. Mirada conserva su integración.

## Verificación

```bash
python3 tools/test_studio_v5.py
python3 tools/test_learning_flow.py
python3 tools/test_focus_v6.py
python3 tools/test_chat_theme.py
python3 tools/test_navigation_scroll.py
python3 tools/test_idea_map_v6.py
python3 tools/test_reply_motion.py
python3 tools/test_suggestion_prompts.py
```

Ejecutar las pruebas de navegador **secuencialmente**: comparten un archivo temporal. Firefox debe estar instalado.

Los documentos de HTA, las presentaciones y la guía de principios copiados desde v5 se conservan como antecedentes; no fueron reevaluados para v6. El historial de v5 está en `docs/README_V5_HISTORICO.md` y sus decisiones en `docs/REDISENO_V5.md`.

Captura del diseño actual: [chat en modo oscuro](docs/screenshots/v6/chat-simple/correo-oscuro.png).
