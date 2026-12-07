// Exercise the installed WASM fallback with zero tensors, never a camera.
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '.runtime/upstream');
const ort = require(path.join(root, 'node_modules/onnxruntime-web'));
ort.env.wasm.numThreads = 1;

async function main() {
  for (const [name, shape] of [
    ['retinaface_mbn025_with_postprocess_480x640_max1000_th0.70.onnx', [1, 3, 480, 640]],
    ['gaze_1x3x160x160.onnx', [1, 3, 160, 160]]
  ]) {
    const session = await ort.InferenceSession.create(
      fs.readFileSync(path.join(root, 'public/models', name)), { executionProviders: ['wasm'] });
    const values = new Float32Array(shape.reduce((a, b) => a * b));
    const output = await session.run({ [session.inputNames[0]]: new ort.Tensor('float32', values, shape) });
    for (const tensor of Object.values(output)) {
      if (!Array.from(tensor.data).every(Number.isFinite)) throw new Error(`Salida no finita: ${name}`);
    }
    if (name.startsWith('gaze_') && JSON.stringify(output.output.dims) !== '[1,962,3]') {
      throw new Error('La malla ocular no tiene la forma original esperada.');
    }
    console.log(JSON.stringify({ model: name, backend: 'wasm', camera_opened: false,
      outputs: Object.fromEntries(Object.entries(output).map(([key, value]) => [key, value.dims])) }));
    await session.release();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
