# Referencia ptgaze sin modificaciones

Fuente: https://github.com/hysts/pytorch_mpiigaze_demo
Commit: `7993db777ac0fae4f976213bfc4b1b8741ba164d`.
Licencia MIT en LICENSE. manifest.json enumera los hashes de los archivos
originales de ptgaze copiados de esa revisión. No editar los archivos vendorizados:
las adaptaciones de integración están en tools/gaze-desktop/lingua_gaze/vision.py.

Se utiliza ETH-XGaze ResNet18, normalización de perspectiva de la referencia,
cara canónica MediaPipe, pose solvePnP y desnormalización del rayo. El adaptador
establece rutas locales, CPU, intrínsecos nominales y timestamps de captura.

No se invoca la CLI de descarga automática ni la cámara de la referencia.
Prueba pública de equivalencia: assets/inputs/image00.jpg en el repositorio
original, misma revisión. verify_reference.py acepta su ruta local, sin descargar
ni abrir cámaras. La equivalencia técnica no acredita precisión con personas.
