# GazeFollower · referencia del motor nativo

Gancheng Zhu y colaboradores. **CC-BY-NC-SA 4.0**; licencia íntegra en
LICENSE-CC-BY-NC-SA. No se relicencia como MIT.

Fuentes originales sin modificar en reference-v1.0.1, tag v1.0.1, commit
facea5c0400649aa8a6f4f89e9bea01e198d95aa. Manifiesto por archivo.
Repositorio: https://github.com/GanchengZhu/GazeFollower
Artículo: https://doi.org/10.1145/3729410

base.mnn es el modelo público entrenado con 7M imágenes, distinto del modelo
principal de 32M del artículo. SHA-256:
2f96b95275fe6d7b79e98df3237ebb96e15ef5522c96968f08167da7e1954a96
El manifest.json de los pesos registra su descarga desde main; se comprobó que
es idéntico al peso de v1.0.1. No se modifican los pesos.

El motor usa las clases originales de alineación, MGazeNet, SVR y HeuristicFilter.
La adaptación Linux, IPC, overlay, rutina 16+9, ventanas limitadas por latencia y
persistencia se documenta en tools/gaze-desktop/README.md. El loader solo evita
inicializadores de paquetes con efectos laterales. No abre cámara por importación.
No se usan los recortes estabilizados ni regresores geométricos de adaptaciones
anteriores. La captura conserva la resolución recibida y convierte BGR→RGB una vez.

Fuentes y pesos se verifican con hashes. La paridad de recortes y 258
características con una imagen pública dio diferencia 0; esto no demuestra
precisión humana ni garantiza superar la comprobación independiente.

Imagen de prueba: tools/gaze-desktop/tests/assets/gazefollower-public.jpg,
original tests/asset/example.jpg del commit
1e722b8e460086ee847bdecc19225bf48daff7da, misma autoría/licencia.
SHA-256: edb7f2a23d069087a10b84a4a7cc17ab81cb24d7ea35ed17ab3a4287145757ed.
Las adaptaciones y la imagen conservan atribución y CC-BY-NC-SA 4.0.
