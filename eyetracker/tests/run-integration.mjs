// Exercise the actual integration adapter with the original camera scenarios.
// A simulated detector checks behavior, not webcam accuracy.
import {readFile} from 'node:fs/promises';
const read = path => readFile(new URL(path, import.meta.url), 'utf8');
const [mocks, core, report, app, scenarios] = await Promise.all([
  read('./browser-mocks.js'), read('../core.js'), read('../report.js'), read('../integration.js'), read('./scenarios.js'),
]);
const AsyncFunction = Object.getPrototypeOf(async function(){}).constructor;
const execute = new AsyncFunction([
  mocks.replace('getElementById:element', "getElementById:id=>element(id.replace(/^mirada-/,''))")
    .replace('style:{}', 'style:{},dataset:{},setAttribute(){},replaceChildren(...items){this.children=items;if(items.length)this.value=items[0].value;}'),
  "element('panel').hidden=true;",
  core.replaceAll('export ', ''),
  report.replaceAll('export ', ''),
  app.replace(/^import .+;\n/gm, '').replaceAll('import.meta.url', "'http://localhost:8002/eyetracker/integration.js'"),
  scenarios,
  `await runScenarios();
   assert(resource('dependencies.json') === 'http://localhost:8002/eyetracker/dependencies.json', 'Dependencies resolve relative to eyetracker module');
   assert(resource('vendor/mediapipe/face_mesh/').endsWith('/eyetracker/vendor/mediapipe/face_mesh/'), 'Model directory resolves inside eyetracker');
   setPanel(true);
   assert(!element('panel').hidden, 'Integrated panel opens');
   setPanel(false);
   assert(element('panel').hidden, 'Integrated panel closes');
   return checks;`,
].join('\n'));
const checks = await execute();
checks.forEach(check => console.log(`PASS ${check}`));
console.log(`\n${checks.length} checks passed for integration.`);
