# v6 · Correo y vocabulario en contexto

Alumnos: Misael Palomino Rivadeneyra, Jose Alva Cornejo

Nueva versión basada en `../v5`, conservada sin cambios. La carpeta `../v2` fue eliminada por petición del usuario.

```bash
cd /home/misaelp/5to/IHC/v6
python3 start.py
```

Abrir **http://localhost:8006**. No requiere paquetes de frontend. El modo inicial usa respuestas preparadas. Qwen3 local sigue disponible en el selector Tutor; requiere Ollama y su modelo. Las conversaciones se guardan en el navegador por dirección y puerto; v6 no importa automáticamente las de v5.

- Inicio centrado primero en entender una palabra y después en redactar un correo; tarjetas en ese mismo orden.
- Misma distribución antes y después de enviar; sin una tercera columna repentina.
- Panel lateral oscuro pegado al borde izquierdo; contenido principal centrado en el espacio restante (máximo 820 px) y sugerencias de entrada compactas (grupo de máximo 640 px).
- Zona de prompt destacada mediante un fondo propio en modo claro y oscuro; conserva una caja única de chat.
- Tarea y etapa visibles al desplazar; material junto a la conversación y plegable.
- Caja de chat con una sola superficie, sin borde interno ni encabezado de formulario; envío con flecha y accesos a Escenarios e Insertar ejemplo.
- Botón visible Modo oscuro / Modo claro en la cabecera. Guarda la elección en el navegador; inicialmente sigue el tema del sistema.
- Los nueve escenarios originales y sus manejadores son idénticos a v5; datos de tutor y funciones conservados.
- Cada sugerencia explica dónde hacer clic; permite añadir, editar, descartar y deshacer sin enviar.
- Contexto de consulta visible. En la demo se indica que la clasificación usa palabras clave; no se atribuye comprensión semántica al mock.
- Mensajes enviados y respuestas del tutor diferenciados. Los mensajes anteriores conservan sus elementos al añadir otra respuesta; animación breve solo para elementos nuevos y desplazamiento suave hacia el inicio del nuevo turno.
- Transición de inicio a conversación y regreso: desvanecimiento del inicio de 500 ms, entrada superpuesta del chat de 900 ms y movimiento de la caja del prompt de 1000 ms; el lateral mantiene su posición. Los títulos comparten tipografía y tamaño.
- La transición de vista se ejecuta solo al cambiar entre inicio y conversación. Los mensajes posteriores mantienen su propia animación breve.
- Respuestas nuevas reveladas palabra por palabra (28 ms por palabra, hasta 6 s por grupo), con tarjetas y acciones que entran suavemente en 340 ms. No vuelve a animar el historial ni los mensajes ya presentados. En Qwen3 es un efecto de presentación una vez recibida la respuesta completa, no transmisión de tokens desde el servidor.
- Respeto de la preferencia de movimiento reducido.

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

El mapa de ideas usa pasos de ancho adaptable con el texto completo, referencias al paso de origen y alternativas de cada bifurcación. **Ver mapa completo** abre todas las ramas en un panel amplio y permite volver a cualquier paso conservando las demás. Prueba específica: `python3 tools/test_idea_map_v6.py`.

El suavizado se aplica a los escenarios de correo y vocabulario y al cambiar de tarea, etapa, palabra o tema. En estos cambios se animan cabecera y material sin reanimar el chat anterior. Las tarjetas actualizadas entran con un fundido breve.
