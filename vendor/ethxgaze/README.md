# ETH-XGaze ResNet18 y detector local

Modelo: https://huggingface.co/hysts/ptgaze-eth-xgaze-resnet18
Revisión fija: `5b6aebd02c7a612b50afb2e48c453f23533b8de3`.
Pesos safetensors, licencia MIT en LICENSE. MODEL_CARD.md conserva la ficha
original y su nota sobre el dataset de entrenamiento. No se distribuye el dataset.

Detector: FaceLandmarker MediaPipe, float16/1, procedencia exacta y SHA-256 de
ambos modelos en manifest.json. Licencia Apache-2.0 en LICENSE-MEDIAPIPE.
https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker

`tools/gaze-desktop/fetch_ethxgaze.py` verifica o recupera los activos durante la
instalación. La captura no descarga pesos ni sube imágenes. No modificar los
hashes para omitir un fallo de integridad. Cambiar los activos invalida perfiles.

Entrada neural: rostro normalizado 224×224 RGB con normalización ImageNet.
Salida: pitch/yaw normalizados; se aplica la rotación inversa de ptgaze antes de
proyectar el rayo. La referencia y sus hashes están en ../ptgaze.
