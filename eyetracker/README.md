# Mirada Lab · Eyetracker para IHC

Aplicación local de seguimiento de mirada con webcam, basada en [WebGazer de Brown University](https://github.com/brownhci/WebGazer). Usa una interfaz en español y no necesita instalar paquetes Python, Node.js ni compilar nada para ejecutarla. Python solo sirve los archivos; la detección y la estimación se ejecutan en el navegador.

## Ejecutar

Necesitas Python 3.10 o superior, una webcam y un navegador de escritorio con soporte para webcam y WebAssembly. Usa Chrome, Chromium, Edge o Firefox actualizado. El navegador necesita acceso a internet para cargar la biblioteca y el modelo, a menos que descargues antes los recursos.

```bash
cd /home/misaelp/5to/IHC/eyetracker
python3 start.py
```

Se abre **http://localhost:8000**. Permite el acceso a la webcam. No abras `index.html` directamente como archivo.

Opciones:

```bash
python3 start.py --port 8001
python3 start.py --no-browser
```

El servidor escucha únicamente en la computadora local. Ctrl+C lo detiene. El botón «Apagar cámara» o cerrar la pestaña libera la webcam.

## Calibración automática por persona

1. Pulsa **Comenzar y calibrar**. Colócate con el rostro centrado, buena luz frontal y la cabeza estable, aproximadamente a 50–70 cm de la pantalla.
2. Mira el centro del punto verde. El sistema recorre **9 posiciones** y recoge automáticamente **5 muestras de fotogramas distintos por punto**, después de un tiempo de acomodación. No debes hacer clic ni seguir el punto con el mouse.
3. A continuación aparecen **5 puntos de validación**. Estas muestras no entrenan el modelo: se compara la predicción original con la posición conocida del objetivo. Se requieren al menos cinco predicciones por punto.
4. El registro se habilita si el error euclidiano medio es menor o igual al **12% de la diagonal de la ventana**. Este es un umbral práctico configurable, no un porcentaje de exactitud ni un criterio científico universal. El resultado muestra error y umbral en píxeles.
5. Si falla la validación, se repite todo el proceso una vez con el modelo vacío. Si vuelve a fallar, ajusta postura e iluminación y pulsa **Calibrar**. Si no se obtienen suficientes muestras durante 30 segundos en un punto, el proceso se cancela.
6. Para el siguiente participante, pulsa **Cambiar persona**: se detiene el registro, se borra la calibración anterior y vuelve a comenzar la calibración y validación. Los registros existentes se conservan con su identificador `P001`, `P002`, etc. El mapa de calor se reinicia.

La verificación presupone que la persona sigue las instrucciones y mira al objetivo. Una webcam no proporciona una posición real de mirada independiente para demostrarlo. La aplicación tampoco identifica automáticamente quién está frente a la cámara: usa **Cambiar persona** para cada cambio.

Los modelos de calibración no se guardan entre aperturas. Si cambias el tamaño de la ventana, activas pantalla completa o mueves mucho la cabeza, vuelve a calibrar. Cambia a pantalla completa **antes** de comenzar para evitar ese paso extra. Ocultar la pestaña detiene el registro y cancela una calibración en curso.

### Supervisión de postura con nariz y mentón

La aplicación utiliza los puntos de nariz, mentón y extremos de los ojos que ya detecta WebGazer. Durante el primer objetivo toma una referencia individual a partir de al menos cinco fotogramas estables, usando la mediana de hasta nueve. Conserva esa referencia durante los demás objetivos, la validación y el registro; no la adapta mientras la cabeza se mueve.

El indicador **Postura** muestra si se conserva la posición de calibración. Se comparan desplazamiento del rostro, tamaño aparente, inclinación de la línea de los ojos y posición relativa de nariz y mentón. Los movimientos pequeños tienen tolerancia. Si un fotograma supera los límites, no se muestra su estimación ni se añade al CSV, al mapa o al entrenamiento. Si vuelves enseguida a tu postura, el registro puede continuar.

Un cambio que persista al menos **800 ms y tres fotogramas consecutivos** invalida la calibración y detiene el registro. Si ocurre mientras se calibra o valida, cancela ese proceso para evitar mezclar posturas. Pulsa **Calibrar** para tomar una referencia nueva: volver a la posición anterior después del aviso no reactiva automáticamente la calibración. Los datos ya registrados se conservan. Si faltan los ojos o los puntos faciales necesarios, se omiten esas muestras; los puntos antiguos del detector no se reutilizan como si fueran actuales.

Los límites heurísticos están en `HEAD_POSE_LIMITS`, en `core.js`: desplazamiento de 0,35 veces la separación ocular inicial, cambio de escala del 20%, inclinación lateral de 0,22 radianes, cambio horizontal relativo de 0,14 y vertical de 0,16. Estos dos últimos son indicadores geométricos normalizados, no ángulos de cabeza medidos en 3D. Nariz y mentón tienen pesos de 75% y 25% para reducir la influencia de pequeños movimientos aislados de la mandíbula. Los valores necesitan ajustarse con pruebas reales.

Esta función detecta cambios de postura; no corrige las coordenadas de mirada ni demuestra una mejora de precisión. La validación con webcam real sigue siendo necesaria.

## Explorar y exportar

- El indicador verde muestra la estimación mientras la calibración esté aprobada.
- **Iniciar registro / Detener registro** controla qué muestras se guardan en memoria.
- El mapa de calor acumula predicciones originales que caen dentro del área de exploración. Es una visualización de densidad de muestras; no detecta fijaciones ni representa tiempo de permanencia corregido por frecuencia. Refleja el participante y estímulo actuales, con un máximo de 20 000 puntos visualizados.
- **Cargar imagen** permite usar un estímulo local PNG, JPEG, WebP o GIF de hasta 15 MB. No se sube. Cambiar la imagen reinicia el mapa, pero conserva el CSV: exporta y limpia los datos si quieres separar estudios por estímulo.
- **Exportar CSV** descarga las muestras de todos los participantes registrados en esta apertura. **Limpiar datos** borra esos registros y el mapa; conserva la calibración actual.
- Máximo 60 000 muestras en memoria. Al alcanzarlo se detiene el registro para exportar. Al recargar o cerrar la página se pierden los registros sin exportar.

### Columnas CSV

| Columna | Significado |
| --- | --- |
| `participant_id` | Identificador anónimo de cada persona en esta apertura; se reinicia al recargar. |
| `elapsed_ms` | Tiempo acumulado de registro del participante, sin las pausas. |
| `timestamp_iso` | Fecha y hora UTC de la muestra. |
| `raw_x`, `raw_y` | Predicción entregada por WebGazer en píxeles CSS de la ventana, con el filtro Kalman de la biblioteca. |
| `smooth_x`, `smooth_y` | Predicción con el suavizado visual adicional de la interfaz. |
| `normalized_x`, `normalized_y` | Predicción original dividida por ancho y alto de ventana. |
| `viewport_width`, `viewport_height` | Tamaño de la ventana en píxeles CSS. |
| `in_viewport` | Indica si la predicción original cae dentro de la ventana. |
| `region` | Celda de una cuadrícula 3×3 del área de exploración, o `fuera`. |

El origen es la esquina superior izquierda del contenido del navegador. Las predicciones fuera de pantalla se conservan sin recortarlas; sus coordenadas normalizadas pueden ser negativas o mayores que 1. No se guardan fotogramas ni recortes de ojos en el CSV. Mover el mouse y pulsar controles no entrena el modelo: únicamente los puntos de calibración lo hacen.

## Uso sin conexión

Con acceso a internet, ejecuta una vez:

```bash
python3 setup_vendor.py
python3 start.py
```

El instalador descarga el bundle y los archivos MediaPipe/WASM del repositorio oficial a `vendor/`, junto con su licencia. Fija WebGazer 3.5.3 al commit `b12701dd7b6d7b00d4b8dbebf87fdec840c24999`. Escribe un manifiesto con hashes SHA-256 solo cuando termina la descarga; son un registro de los archivos descargados, no una firma externa. Si la descarga falla, conserva la instalación previa. `vendor/` está excluido de Git.

Sin instalación local, el navegador carga esos mismos recursos desde jsDelivr al pulsar comenzar. No se cargan fuentes, analítica ni imágenes externas. La aplicación no envía el video ni el registro de mirada a un servidor; las solicitudes externas se usan para descargar código y modelos.

## Estructura y ajustes

| Archivo | Función |
| --- | --- |
| `index.html`, `styles.css` | Interfaz y área de estudio. |
| `app.js` | Webcam, participantes, calibración, validación, registro y mapa. |
| `core.js` | Geometría de postura, cálculo de error, suavizado, regiones y CSV. |
| `dependencies.json` | Versión, commit y recursos de WebGazer. |
| `start.py` | Servidor local con biblioteca estándar de Python. |
| `setup_vendor.py` | Descarga opcional para trabajar sin conexión. |

En `app.js`, `MAX_ERROR_DIAGONAL` ajusta el criterio de validación; `SETTLE_MS` y `VALIDATION_MS` ajustan los tiempos. La calibración tiene 45 muestras porque el regresor estándar de WebGazer conserva las últimas 50 muestras de entrenamiento: aumentar el número sin ampliar ese búfer descartaría puntos anteriores.

## Verificación

Pruebas del servidor y del instalador sin necesitar red ni webcam:

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Pruebas de la lógica JavaScript con DOM y detector simulados, si tienes Node.js 18 o superior:

```bash
node tests/run.mjs
```

Comprueban el inicio automático, calibración sin clics, validación independiente, rechazo de errores altos, reintento limitado, cambio de persona, registros etiquetados, CSV y cierre de cámara. También comprueban tolerancia a movimientos pequeños, cambios de posición/distancia/inclinación, referencia por persona, rechazo de puntos faciales antiguos y cancelación de registro, calibración o validación por movimiento sostenido. Estas simulaciones no verifican la precisión del detector real.

Prueba manual con webcam: comienza, sigue los puntos, comprueba el error, registra unos segundos mirando varias zonas, exporta el CSV y cambia de persona. Comprueba también denegar permisos, retirar el rostro, cancelar, redimensionar y apagar la cámara. Verifica que mover solamente los ojos mantenga la postura estable, que un movimiento pequeño de mandíbula no invalide la calibración y que desplazar o girar la cabeza de forma sostenida detenga el registro y solicite recalibrar. Repite ese movimiento durante calibración y validación. Para verificar el modo sin conexión, completa `setup_vendor.py`, desconecta internet y vuelve a comenzar.

En el entorno de implementación se comprobaron las pruebas de lógica y los componentes Python. No fue posible abrir sockets locales ni iniciar Chromium por restricciones del entorno, y no había webcam. La descarga de los recursos y la precisión real necesitan comprobarse en la máquina del usuario.

## Alcance y licencia

Este prototipo estima la mirada **dentro de su propia ventana**. No controla el cursor del sistema ni observa otras aplicaciones. La precisión depende de webcam, iluminación, gafas, postura y participante; no equivale a un dispositivo dedicado de seguimiento ocular.

Código del proyecto bajo GPL-3.0-or-later. Atribución y licencia de WebGazer en `THIRD_PARTY_LICENSE.md`; repositorio y fuentes originales en [brownhci/WebGazer](https://github.com/brownhci/WebGazer). El proyecto original anunció el fin del mantenimiento garantizado en febrero de 2026; se usa una revisión fija para evitar cambios imprevistos.
