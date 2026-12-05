// Run with Node.js 18+: node tests/run.mjs
// Tests the real application logic with a simulated DOM, clock and camera engine.
// This does not validate the upstream eye detector or real-world gaze accuracy.
import {readFile} from 'node:fs/promises';
const read = path => readFile(new URL(path, import.meta.url), 'utf8');
const [mocks, core, app, scenarios] = await Promise.all([
  read('./browser-mocks.js'), read('../core.js'), read('../app.js'), read('./scenarios.js'),
]);
const AsyncFunction = Object.getPrototypeOf(async function(){}).constructor;
const execute = new AsyncFunction([
  mocks, core.replaceAll('export ', ''), app.replace(/^import .+;\n/m, ''),
  scenarios, 'return await runScenarios();',
].join('\n'));
const checks = await execute();
checks.forEach(check => console.log(`PASS ${check}`));
console.log(`\n${checks.length} checks passed.`);
