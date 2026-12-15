// SPDX-License-Identifier: GPL-3.0-or-later
import {CALIBRATION_POINTS, VALIDATION_POINTS, MAX_SAMPLES, extractHeadPose, medianHeadPose, compareHeadPose, smoothPoint, summarizeValidation, regionAt, samplesToCSV, formatDuration} from './core.js';
import {selectSamples, groupVisits, densityPixels} from './report.js';

const $ = id => document.getElementById(id.startsWith('webgazer') ? id : 'mirada-' + id);
const resource = path => new URL(path, import.meta.url).href;
const state = {
  ready: false, busy: false, calibrated: false, recording: false,
  samples: [], heat: [], smooth: null, frameAt: 0, eyes: false, frames: [],
  measure: null, lastValidation: null, participant: 0, elapsed: 0, recordAt: 0,
  imageURL: null, trackerWork: null, modelError: null, lastHeat: 0, engine: null,
  headPose: null, headReference: null, headBadSince: null, headBadFrames: 0, headInvalidated: false,
};
let viewId = 1;
let reportRange = {from:0, to:Infinity};
let reportDirty = true;
let viewChanged = false;
let activeContext = '';
let segmentId = 0;
const SAMPLE_INTERVAL = 150;
const SETTLE_MS = 900;
const VALIDATION_MS = 1600;
const MIN_VALIDATION_SAMPLES = 5;
// Operational threshold, not a probability or a claim of scientific accuracy.
const MAX_ERROR_DIAGONAL = .12;
const HEAD_CHANGE_MS = 800;
let libraryPromise;

function notice(message, error = false) {
  $('notice').textContent = message;
  $('notice').classList.toggle('error', error);
}

function updateControls() {
  const measuring = Boolean(state.measure);
  $('toggle-label').textContent = state.ready ? 'Mirada · activa' : state.busy ? 'Mirada · preparando' : 'Mirada';
  $('toggle').dataset.active = String(state.ready);
  $('start').disabled = state.ready || state.busy;
  $('stop').disabled = !state.ready || state.busy;
  $('calibrate').disabled = !state.ready || state.busy || measuring;
  $('calibrate').textContent = state.calibrated ? 'Recalibrar' : 'Calibrar';
  $('new-person').disabled = !state.ready || state.busy || measuring;
  $('validate').disabled = !state.ready || !state.calibrated || state.busy || measuring || state.recording;
  $('record').disabled = !state.ready || !state.calibrated || measuring || state.busy;
  $('record').textContent = state.recording ? 'Detener registro' : 'Iniciar registro';
  $('export').disabled = !state.samples.length;
  $('clear').disabled = !state.samples.length || state.recording || measuring;
  $('image-upload').disabled = state.recording || measuring;
  $('reset-stimulus').disabled = state.recording || measuring;
  $('fullscreen').disabled = measuring || state.busy;
  $('record-status').textContent = state.recording ? 'Registrando la mirada' : 'Registro detenido';
  $('status-badge').textContent = state.busy ? 'Preparando cámara' : state.recording ? 'Registrando' : measuring ? 'Calibrando' : state.ready ? 'Cámara activa' : 'Cámara apagada';
  $('status-badge').className = `badge${state.recording ? ' recording' : state.ready ? ' active' : ''}`;
  $('participant').textContent = state.participant ? `Participante ${String(state.participant).padStart(3,'0')} · identificación anónima` : 'Sin participante activo';
  $('sample-count').textContent = state.samples.length.toLocaleString('es-PE');
}

function appendScript(src) {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    const timeout = setTimeout(() => {script.remove(); reject(new Error('La descarga de WebGazer tardó demasiado. Comprueba tu conexión.'));}, 30000);
    script.src = src;
    script.onload = () => {clearTimeout(timeout); resolve();};
    script.onerror = () => {clearTimeout(timeout); script.remove(); reject(new Error('No se pudo cargar WebGazer. Comprueba internet o ejecuta python3 eyetracker/setup_vendor.py.'));};
    document.head.append(script);
  });
}

async function loadLibrary() {
  if (state.engine) return state.engine;
  if (libraryPromise) return libraryPromise;
  libraryPromise = (async () => {
    const response = await fetch(resource('dependencies.json'));
    if (!response.ok) throw new Error('No se encontró dependencies.json. Ejecuta el servidor desde esta carpeta.');
    const dependency = await response.json();
    let local = false;
    try {local = (await fetch(resource('vendor/ready.json'), {cache:'no-store'})).ok;} catch { /* Remote dependency is available below. */ }
    const base = `https://cdn.jsdelivr.net/gh/${dependency.repository}@${dependency.commit}`;
    await appendScript(local ? resource('vendor/webgazer.js') : `${base}/${dependency.script}`);
    if (!window.webgazer) throw new Error('WebGazer no se inició correctamente.');
    state.engine = window.webgazer;
    state.engine.params.faceMeshSolutionPath = local ? resource('vendor/mediapipe/face_mesh/') : `${base}/${dependency.models}`;
    return state.engine;
  })();
  try {return await libraryPromise;} catch(error) {libraryPromise = null; throw error;}
}

function trackEyeAvailability(engine) {
  const tracker = engine.getTracker();
  if (tracker.miradaWrapped) return;
  tracker.miradaWrapped = true;
  const original = tracker.getEyePatches.bind(tracker);
  // getPositions() retains old landmarks when a face disappears. Use the actual
  // result of this frame instead, including before a regression is trained.
  tracker.getEyePatches = (...args) => {
    state.trackerWork = (async () => {
      try {
        const eyes = await original(...args);
        state.eyes = Boolean(eyes && eyes.left && eyes.right);
        const canvas = engine.getVideoElementCanvas();
        state.headPose = state.eyes ? extractHeadPose(tracker.getPositions(), canvas?.width, canvas?.height) : null;
        state.frameAt = performance.now();
        state.modelError = null;
        return eyes;
      } catch(error) {
        state.eyes = false;
        state.headPose = null;
        state.modelError = error;
        throw error;
      }
    })();
    return state.trackerWork;
  };
}

async function start() {
  if (state.busy || state.ready) return;
  if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
    notice('Abre http://localhost:8002 en un navegador con acceso a la webcam.', true); return;
  }
  state.busy = true;
  updateControls();
  notice('Cargando el detector. Permite el acceso a tu webcam; después comenzará la calibración automática.');
  try {
    const engine = await loadLibrary();
    engine.saveDataAcrossSessions(false).showPredictionPoints(false).showFaceOverlay(true).showFaceFeedbackBox(true).applyKalmanFilter(true);
    engine.params.videoViewerWidth = 248;
    engine.params.videoViewerHeight = 186;
    trackEyeAvailability(engine);
    engine.setGazeListener(onGaze);
    await engine.begin();
    // Prevent cursor movement or unrelated UI clicks from training the model.
    engine.removeMouseEventListeners();
    const container = $('webgazerVideoContainer');
    $('camera-slot').append(container);
    $('camera-placeholder').hidden = true;
    state.ready = true;
    state.frameAt = performance.now();
    fitPreview();
    state.busy = false;
    await newPerson();
  } catch(error) {
    await releaseCamera();
    const messages = {
      NotAllowedError: 'Se denegó el permiso de cámara. Habilítalo en el navegador y vuelve a comenzar.',
      NotFoundError: 'No se encontró una webcam. Conecta una cámara y vuelve a comenzar.',
      NotReadableError: 'No se puede abrir la cámara. Cierra otras aplicaciones que la estén usando.',
    };
    notice(messages[error.name] || `No se pudo iniciar: ${error.message}`, true);
  } finally {state.busy = false; updateControls();}
}

async function releaseCamera() {
  const engine = state.engine;
  if (engine) {engine.pause(); engine.clearGazeListener(); engine.removeMouseEventListeners();}
  document.querySelectorAll('#webgazerVideoFeed').forEach(video => video.srcObject?.getTracks().forEach(track => track.stop()));
  if (state.trackerWork) {try {await state.trackerWork;} catch { /* Cleanup also runs after model errors. */ }}
  // Let an in-flight WebGazer loop finish before removing its DOM elements.
  await new Promise(resolve => setTimeout(resolve, 0));
  if ($('webgazerVideoContainer')) {
    try {engine.end();} catch { $('webgazerVideoContainer')?.remove(); $('webgazerGazeDot')?.remove(); }
  }
  state.ready = false; state.eyes = false; state.calibrated = false; state.smooth = null;
  state.headPose = null;
  resetPosture();
  $('camera-placeholder').hidden = false;
  $('gaze-dot').hidden = true;
}

async function stop() {
  if (state.busy) return;
  state.busy = true;
  stopRecording();
  closeMeasurement();
  updateControls();
  await releaseCamera();
  state.busy = false;
  $('coordinates').textContent = '— / — px';
  $('frequency').textContent = '— Hz';
  $('face-status').textContent = 'Cámara apagada.';
  notice('Cámara apagada. Los datos registrados siguen disponibles para exportar.');
  updateControls();
}

function fitPreview() {
  if (!state.ready) return;
  const width = $('camera-slot').clientWidth || 248;
  state.engine.setVideoViewerSize(width, width * .75);
}

async function newPerson() {
  if (!state.ready || state.measure) return;
  stopRecording();
  state.participant++;
  state.elapsed = 0;
  $('duration').textContent = '00:00';
  state.heat = [];
  viewId=1; activeContext=''; viewChanged=false;
  setHeatmapVisible(false);
  reportRange = {from:0,to:Infinity};
  $('report-from').value='0'; $('report-to').value='';
  $('report-minute').value='all';
  syncReportOptions(true);
  reportDirty=true;
  paintHeatmap();
  await beginCalibration(0);
}

async function beginCalibration(attempt = 0) {
  if (!state.ready || state.measure) return;
  stopRecording();
  state.calibrated = false;
  state.lastValidation = null;
  state.smooth = null;
  resetPosture();
  $('accuracy').textContent = 'Sin medir';
  $('accuracy-detail').textContent = 'Primero calibración; después validación automática.';
  await state.engine.clearData();
  openMeasurement('calibration', attempt);
}

function openMeasurement(kind, attempt = 0) {
  const points = kind === 'calibration' ? CALIBRATION_POINTS : VALIDATION_POINTS;
  state.smooth = null;
  state.measure = {kind, attempt, points, index:0, samples:0, lastSample:0, pointAt:performance.now(), groups:[], poseSamples:[]};
  $('gaze-dot').hidden = true;
  $('calibration-overlay').hidden = false;
  document.body.classList.add('mirada-measuring');
  document.querySelectorAll('body > main, body > header, body > footer, #mirada-panel, #workspace-dialog').forEach(el => {el.inert = true;});
  $('calibration-kind').textContent = kind === 'calibration' ? 'CALIBRACIÓN AUTOMÁTICA' : 'VALIDACIÓN INDEPENDIENTE';
  $('calibration-title').textContent = kind === 'calibration' ? 'Sigue el punto con los ojos' : 'Mira al centro de cada punto';
  $('calibration-message').textContent = 'Cabeza quieta. No hagas clic. El avance es automático.';
  $('calibration-progress').max = points.length;
  $('cancel-calibration').focus({preventScroll:true});
  showTarget();
  notice(kind === 'calibration' ? `Participante ${state.participant}: calibración automática en curso.` : 'Comprobando la calibración con cinco puntos de prueba.');
  updateControls();
}

function showTarget() {
  const m = state.measure;
  const [x,y] = m.points[m.index];
  m.x = Math.round(x*innerWidth); m.y = Math.round(y*innerHeight);
  m.samples = 0; m.pointAt = performance.now(); m.lastSample = 0;
  $('target').style.left = `${m.x}px`;
  $('target').style.top = `${m.y}px`;
  // Place instructions at the opposite end so they never cover a target.
  $('calibration-instructions').style.top = m.y > innerHeight*.6 ? '10px' : 'auto';
  $('calibration-instructions').style.bottom = m.y > innerHeight*.6 ? 'auto' : '10px';
  $('calibration-counter').textContent = `Punto ${m.index+1} de ${m.points.length}`;
  $('calibration-progress').value = m.index;
  if (m.kind === 'validation') m.groups.push({x:m.x,y:m.y,samples:[]});
}

function closeMeasurement() {
  state.measure = null;
  state.smooth = null;
  $('calibration-overlay').hidden = true;
  document.body.classList.remove('mirada-measuring');
  document.querySelectorAll('body > main, body > header, body > footer, #mirada-panel, #workspace-dialog').forEach(el => {el.inert = false;});
  if (!$('panel').hidden) $('calibrate').focus(); else $('toggle').focus();
}

function cancelMeasurement(message = 'Proceso cancelado. Vuelve a calibrar para iniciar un registro.') {
  const wasCalibration = state.measure?.kind === 'calibration';
  closeMeasurement();
  if (wasCalibration) state.calibrated = false;
  notice(message, true);
  updateControls();
  $('calibrate').focus();
}

function advanceMeasurement() {
  const m = state.measure;
  m.index++;
  if (m.index < m.points.length) {showTarget(); return;}
  closeMeasurement();
  if (m.kind === 'calibration') {openMeasurement('validation', m.attempt); return;}
  const result = summarizeValidation(m.groups);
  const threshold = Math.hypot(innerWidth, innerHeight) * MAX_ERROR_DIAGONAL;
  const passed = result.complete && result.meanError <= threshold;
  state.lastValidation = {...result, threshold, participant:state.participant, passed};
  $('accuracy').textContent = result.meanError === null ? 'Sin datos' : `${Math.round(result.meanError)} px`;
  $('accuracy-detail').textContent = `${result.samples} muestras · Umbral ${Math.round(threshold)} px · ${passed ? 'Validación aprobada' : 'Necesita recalibración'}`;
  state.calibrated = passed;
  if (!passed && m.attempt < 1) {
    notice('La validación no fue suficiente. Ajusta la postura e iluminación: repetiremos la calibración automáticamente.', true);
    // Both automatic attempts train a fresh model, without old participants' data.
    void beginCalibration(m.attempt+1);
  } else {
    notice(passed ? `Participante ${state.participant} listo. Error medio: ${Math.round(result.meanError)} px. Ya puedes explorar e iniciar el registro.` : 'La precisión sigue siendo insuficiente. Mejora la iluminación, centra el rostro y pulsa Calibrar. No se habilitó el registro.', !passed);
    updateControls();
  }
}

function postureStatus(message, warning = false) {
  $('posture-status').textContent = message;
  $('posture-status').classList.toggle('warning',warning);
}

function resetPosture() {
  state.headReference = null;
  state.headBadSince = null;
  state.headBadFrames = 0;
  state.headInvalidated = false;
  postureStatus('Postura: pendiente de calibración.');
}

function checkPosture(now) {
  if (!state.eyes || !state.headPose || now-state.frameAt > 1000) {
    state.headBadSince = null;
    state.headBadFrames = 0;
    postureStatus('Postura: buscando nariz y mentón.');
    return false;
  }
  if (!state.headReference) {
    postureStatus('Postura: mantén la cabeza quieta para tomar la referencia.');
    return true;
  }
  const comparison = compareHeadPose(state.headReference,state.headPose);
  if (comparison.stable) {
    state.headBadSince = null;
    state.headBadFrames = 0;
    postureStatus(state.headInvalidated ? 'Postura: pulsa Calibrar para tomar una nueva referencia.' : 'Postura estable · Nariz y mentón detectados.',state.headInvalidated);
    return true;
  }
  if (state.headBadSince === null) state.headBadSince = now;
  state.headBadFrames++;
  const reasons = {shift:'desplazamiento',scale:'cambio de distancia',roll:'inclinación lateral',turn:'giro de cabeza',pitch:'inclinación vertical'};
  postureStatus(`Postura: ${reasons[comparison.reason] || 'cambio importante'}. Mantén la cabeza estable.`,true);
  if (now-state.headBadSince >= HEAD_CHANGE_MS && state.headBadFrames >= 3 && !state.headInvalidated) {
    const message = 'Cambió la postura de tu cabeza. El registro se detuvo; pulsa Calibrar para tomar una nueva referencia.';
    state.headInvalidated = true;
    state.calibrated = false;
    state.smooth = null;
    stopRecording();
    $('gaze-dot').hidden = true;
    $('accuracy-detail').textContent = 'Cambio de postura: la validación anterior ya no aplica.';
    if (state.measure) cancelMeasurement(message);
    else {notice(message,true); updateControls();}
  }
  return false;
}

function processMeasurement(data, now, postureOK = false) {
  const m = state.measure;
  if (!m) return;
  if (now-m.pointAt > 30000) {
    cancelMeasurement(state.modelError ? 'No se pudo cargar o ejecutar el modelo. Comprueba internet o descarga los recursos con python3 eyetracker/setup_vendor.py.' : 'No se detectaron suficientes muestras. Centra el rostro, ilumina tus ojos y vuelve a calibrar.');
    return;
  }
  if (!state.eyes || now-state.frameAt > 1000) {
    $('calibration-message').textContent = 'Buscando tus ojos. Centra el rostro e ilumínalo de frente.';
    // Require a fresh settling period after losing the eyes.
    m.settleUntil = now+SETTLE_MS;
    return;
  }
  if (!state.headPose || !postureOK) {
    $('calibration-message').textContent = state.headPose ? 'Mantén la cabeza en la misma posición, moviendo solo los ojos.' : 'Necesito ver tu nariz y mentón. Centra el rostro completo.';
    m.settleUntil = now+SETTLE_MS;
    return;
  }
  if (m.kind === 'calibration' && !state.headReference) {
    // Capture a stable, short history at the first target. Do not adapt this
    // reference later: gradual movement must not drag the baseline with it.
    if (m.poseSamples.length && !compareHeadPose(m.poseSamples[0],state.headPose).stable) {
      m.poseSamples = [];
      m.settleUntil = now+SETTLE_MS;
    }
    m.poseSamples.push(state.headPose);
    if (m.poseSamples.length > 9) m.poseSamples.shift();
  }
  if (now < Math.max(m.pointAt+SETTLE_MS, m.settleUntil || 0)) return;
  if (!state.headReference) {
    if (m.kind !== 'calibration' || m.poseSamples.length < 5) return;
    state.headReference = medianHeadPose(m.poseSamples);
  }
  $('calibration-message').textContent = 'Sigue mirando el centro del punto. Cabeza quieta.';
  if (m.kind === 'calibration') {
    if (now-m.lastSample < SAMPLE_INTERVAL) return;
    state.engine.recordScreenPosition(m.x,m.y,'click');
    m.lastSample = now;
    m.samples++;
    // 9 targets × 5 frames = 45. WebGazer keeps only 50 training clicks.
    if (m.samples >= 5) advanceMeasurement();
  } else {
    const group = m.groups[m.groups.length-1];
    if (data && Number.isFinite(data.x) && Number.isFinite(data.y)) group.samples.push({x:data.x,y:data.y});
    if (now-m.pointAt >= SETTLE_MS+VALIDATION_MS && group.samples.length >= MIN_VALIDATION_SAMPLES) advanceMeasurement();
  }
}

function onGaze(data) {
  if (!state.ready) return;
  const now = performance.now();
  state.frames.push(now);
  state.frames = state.frames.filter(t => t >= now-2000);
  const postureOK = checkPosture(now);
  processMeasurement(data,now,postureOK);
  if (state.measure || !state.calibrated || !postureOK || !state.eyes || !data || !Number.isFinite(data.x) || !Number.isFinite(data.y)) {
    $('gaze-dot').hidden = true;
    if (!state.eyes || !postureOK) {state.smooth = null; $('coordinates').textContent = '— / — px';}
    return;
  }
  const retention = Number($('smoothing').value)/100;
  state.smooth = smoothPoint(state.smooth,data,retention);
  const p = state.smooth;
  const inViewport = data.x >= 0 && data.x < innerWidth && data.y >= 0 && data.y < innerHeight;
  $('gaze-dot').hidden = !$('show-gaze').checked || p.x<0 || p.x>=innerWidth || p.y<0 || p.y>=innerHeight;
  $('gaze-dot').style.left = `${p.x}px`;
  $('gaze-dot').style.top = `${p.y}px`;
  $('coordinates').textContent = `${Math.round(data.x)} / ${Math.round(data.y)} px`;
  if (state.recording) {
    const rect = $('stage').getBoundingClientRect();
    const context = window.Lingua?.getViewKey() || 'inicio';
    const changed=viewChanged || (activeContext && context !== activeContext);
    if(changed) viewId++;
    viewChanged=false;activeContext=context;
    const panelRect=$('panel').getBoundingClientRect();
    const controls=!$('panel').hidden && data.x>=panelRect.left && data.x<panelRect.right && data.y>=panelRect.top && data.y<panelRect.bottom;
    const sample={sample_id:state.samples.length+1, participant_id:`P${String(state.participant).padStart(3,'0')}`,view_id:viewId,elapsed_ms:Math.round(state.elapsed+now-state.recordAt),timestamp_iso:new Date().toISOString(),raw_x:round(data.x),raw_y:round(data.y),smooth_x:round(p.x),smooth_y:round(p.y),normalized_x:round(data.x/innerWidth,5),normalized_y:round(data.y/innerHeight,5),viewport_width:innerWidth,viewport_height:innerHeight,scroll_x:window.scrollX||0,scroll_y:window.scrollY||0,in_viewport:inViewport,region:controls?'controles':regionAt(data.x,data.y,rect)};
    sample.minute=Math.floor(sample.elapsed_ms/60000)+1;
    sample.segment_id=segmentId;
    state.samples.push(sample);
    if (inViewport && !controls) state.heat.push({x:sample.normalized_x,y:sample.normalized_y});
    reportDirty=true;
    if (state.samples.length >= MAX_SAMPLES) {
      stopRecording();
      notice(`Se alcanzaron ${MAX_SAMPLES.toLocaleString('es-PE')} muestras. Exporta el CSV y limpia los datos para continuar.`);
    }
  }
}

function round(n,digits=2) {return Number(n.toFixed(digits));}

function stopRecording() {
  if (state.recording) state.elapsed += performance.now()-state.recordAt;
  state.recording = false;
  reportDirty=true;
  updateControls();
}

function toggleRecording() {
  if (state.recording) {stopRecording(); notice('Registro detenido. Puedes exportar el CSV o continuar el registro.'); return;}
  if (!state.ready || !state.calibrated || state.measure) return;
  if (state.samples.length >= MAX_SAMPLES) {notice('Exporta y limpia los datos antes de registrar más muestras.',true); return;}
  if (!state.eyes || performance.now()-state.frameAt>1000) {notice('No se detectan tus ojos. Centra el rostro antes de registrar.',true); return;}
  if (!checkPosture(performance.now()) || !state.calibrated || !state.headReference) {notice('Mantén la postura de calibración antes de registrar.',true); return;}
  state.recordAt = performance.now(); state.recording = true; segmentId++;
  notice(`Registrando participante ${state.participant}. El mapa muestra las miradas dentro del área de exploración.`);
  updateControls();
}

function resizeHeatmap() {
  const rect = $('stage').getBoundingClientRect();
  const ratio = Math.min(devicePixelRatio || 1,2);
  $('heatmap').width = Math.round(rect.width*ratio);
  $('heatmap').height = Math.round(rect.height*ratio);
  paintHeatmap();
}

function reportSelection() {
  return selectSamples(state.samples, {participant:$('report-person').value,view:$('report-view').value,...reportRange});
}

function renderDensity(canvas,samples) {
  const ctx=canvas.getContext('2d');
  ctx.clearRect(0,0,canvas.width,canvas.height);
  if(!samples.length)return;
  const layer=document.createElement('canvas');
  layer.width=240;
  layer.height=Math.max(1,Math.round(240*canvas.height/canvas.width));
  const lctx=layer.getContext('2d');
  const image=lctx.createImageData(layer.width,layer.height);
  const sourceWidth=samples[0]?.viewport_width || innerWidth;
  const radius=Number($('heat-radius').value) || 150;
  image.data.set(densityPixels(samples,layer.width,layer.height,Math.max(1,240*radius/sourceWidth)));
  lctx.putImageData(image,0,0);
  ctx.imageSmoothingEnabled=true;
  ctx.drawImage(layer,0,0,canvas.width,canvas.height);
}

function paintHeatmap() {
  // Accumulate viewport-relative positions across the participant's full route.
  renderDensity($('heatmap'),reportSelection());
}

function setHeatmapVisible(visible) {
  $('show-heat').checked=visible;
  $('heatmap').hidden=!visible;
  for (const control of [$('show-result'),$('hide-result')]) {
    control.textContent=visible?'Ocultar mapa de calor':'Mostrar mapa de calor';
    control.setAttribute('aria-pressed',String(visible));
  }
  if (visible) {refreshReport(); setPanel(false); $('hide-result').focus();}
}

function replaceOptions(el, items, preferred) {
  const previous=preferred ?? el.value;
  const signature=items.map(i=>i[0]+':'+i[1]).join('|');
  if(el.dataset.options!==signature) {
    el.replaceChildren(...items.map(([value,label])=>{const o=document.createElement('option');o.value=value;o.textContent=label;return o;}));
    el.dataset.options=signature;
  }
  el.value=items.some(([v])=>String(v)===String(previous)) ? previous : items.at(-1)?.[0] || '';
}

function syncReportOptions(currentPerson=false) {
  const persons=[...new Set([...state.samples.map(s=>s.participant_id),`P${String(state.participant||1).padStart(3,'0')}`])];
  replaceOptions($('report-person'),persons.map(p=>[p,`Participante ${p.slice(1)}`]),currentPerson?`P${String(state.participant).padStart(3,'0')}`:undefined);
  const personSamples=state.samples.filter(s=>s.participant_id===$('report-person').value);
  const views=[...new Set(personSamples.map(s=>s.view_id))];
  replaceOptions($('report-view'),[['all','Todo el recorrido'],...views.map(v=>[String(v),`Solo vista ${v}`])]);
  const end=Math.max(0,...personSamples.map(s=>s.elapsed_ms),$('report-person').value===`P${String(state.participant).padStart(3,'0')}`?state.elapsed+(state.recording?performance.now()-state.recordAt:0):0);
  const count=Math.floor(end/60000)+1;
  const minutes=[['all','Todo el registro']];
  for(let m=0;m<count;m++)minutes.push([String(m),`${m===0?'Primer':m===1?'Segundo':m+1+'.º'} minuto · ${formatDuration(m*60000)}–${formatDuration((m+1)*60000)}`]);
  replaceOptions($('report-minute'),minutes);
}

function selectedVisits() {
  const view=$('report-view').value;
  return groupVisits(state.samples.filter(s=>s.participant_id===$('report-person').value)).filter(v=>(view==='all' || String(v.view)===view) && v.end>=reportRange.from && v.start<reportRange.to);
}

function refreshReport() {
  syncReportOptions();
  const samples=reportSelection();
  const visits=selectedVisits();
  const canvas=$('report-canvas');
  const first=samples[0];
  canvas.width=480;
  canvas.height=Math.round(480*(first?.viewport_height||innerHeight)/(first?.viewport_width||innerWidth));
  const ctx=canvas.getContext('2d');
  ctx.clearRect(0,0,canvas.width,canvas.height);
  if($('report-mode').value==='path') {
    ctx.strokeStyle='#9bb7d1';ctx.lineWidth=2;
    ctx.beginPath();
    visits.forEach((v,i)=>{const x=v.nx*canvas.width,y=v.ny*canvas.height;if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);});
    ctx.stroke();
    visits.forEach(v=>{
      const x=v.nx*canvas.width,y=v.ny*canvas.height;
      ctx.beginPath();ctx.arc(x,y,11,0,Math.PI*2);ctx.fillStyle='#bded80';ctx.fill();ctx.strokeStyle='#101817';ctx.stroke();
      ctx.fillStyle='#101817';ctx.font='bold 11px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(String(v.number),x,y);
    });
  } else renderDensity(canvas,samples);
  $('report-summary').textContent=`${samples.length} muestras · ${visits.length} miradas agrupadas · ${formatDuration(reportRange.from)} a ${Number.isFinite(reportRange.to)?formatDuration(reportRange.to):'fin del registro'}`;
  $('hide-result').title=$('report-summary').textContent;
  $('export-selection').disabled=!samples.length;
  $('export-png').disabled=!samples.some(s=>s.in_viewport && s.region!=='controles');
  $('visit-list').replaceChildren(...visits.slice(0,200).map(v=>{
    const li=document.createElement('li');li.value=v.number;
    li.textContent=`Mirada ${v.number} · ${formatDuration(v.start)} · ${Math.round(v.end-v.start)} ms · (${Math.round(v.x)}, ${Math.round(v.y)}) px`;
    return li;
  }));
  if(visits.length>200){const li=document.createElement('li');li.textContent='Se muestran las primeras 200 miradas. Acota el intervalo para consultar las siguientes.';$('visit-list').append(li);}
  paintHeatmap();
  reportDirty=false;
}

function setGazeVisible(visible) {
  $('show-gaze').checked=visible;
  if(!visible)$('gaze-dot').hidden=true;
  $('visibility').textContent=visible?'Ocultar punto':'Mostrar punto';
  $('visibility').setAttribute('aria-pressed',String(visible));
  $('visibility').title=visible?'Ocultar el punto sin detener el registro':'Mostrar el punto de mirada';
}

function applyReportRange(showOverlay=false) {
  const from=Number($('report-from').value),to=$('report-to').value===''?Infinity:Number($('report-to').value);
  if(!Number.isFinite(from)||from<0||to<=from||Number.isNaN(to)){$('report-error').textContent='El fin debe ser mayor que el inicio; usa segundos desde el inicio del registro.';return;}
  reportRange={from:from*1000,to:to*1000};
  $('report-error').textContent='';refreshReport();
  if (showOverlay) setHeatmapVisible(true);
}

function exportSelection() {
  const visits=selectedVisits();
  const ids=new Map(visits.flatMap(v=>v.sampleIds.map(id=>[id,v.number])));
  const samples=reportSelection().map(s=>({...s,visit_id:ids.get(s.sample_id)||''}));
  if(samples.length)downloadCSV(samples,'mirada-intervalo');
}

function exportHeatmapPNG() {
  const samples=reportSelection();
  const first=samples.find(s=>s.in_viewport && s.region!=='controles');
  if (!first) {notice('El intervalo seleccionado no tiene muestras para guardar un mapa de calor.',true);return;}
  try {
    const canvas=document.createElement('canvas');
    canvas.width=first.viewport_width || innerWidth;
    canvas.height=first.viewport_height || innerHeight;
    renderDensity(canvas,samples);
    const seconds=value=>String(value/1000).replaceAll('.','-');
    const period=`${seconds(reportRange.from)}s-${Number.isFinite(reportRange.to)?seconds(reportRange.to)+'s':'fin'}`;
    const view=$('report-view').value==='all'?'todo':`vista-${$('report-view').value}`;
    const stamp=new Date().toISOString().replaceAll(':','-');
    const link=document.createElement('a');
    link.href=canvas.toDataURL('image/png');
    link.download=`mapa-calor-${$('report-person').value}-${view}-${period}-${stamp}.png`;
    link.click();
    notice('Mapa de calor guardado como PNG del intervalo aplicado, con fondo transparente.');
  } catch {
    notice('No se pudo generar el PNG. Prueba de nuevo con el intervalo seleccionado.',true);
  }
}

function downloadCSV(samples,prefix) {
  const url=URL.createObjectURL(new Blob([samplesToCSV(samples)],{type:'text/csv;charset=utf-8'}));
  const link=document.createElement('a');link.href=url;
  link.download=`${prefix}-${new Date().toISOString().replaceAll(':','-')}.csv`;
  link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}

function exportCSV() {
  const visits=groupVisits(state.samples);
  const ids=new Map(visits.flatMap(v=>v.sampleIds.map(id=>[id,v.number])));
  if(state.samples.length)downloadCSV(state.samples.map(s=>({...s,visit_id:ids.get(s.sample_id)||''})),'mirada');
}

function clearData() {
  if (state.recording || state.measure) return;
  state.samples=[]; state.heat=[]; state.elapsed=0; viewId=1;activeContext='';viewChanged=false;
  setHeatmapVisible(false);
  reportRange={from:0,to:Infinity}; $('report-from').value='0';$('report-to').value='';$('report-minute').value='all';
  $('duration').textContent='00:00'; reportDirty=true;refreshReport(); updateControls();
  notice('Datos de registro limpiados. La calibración actual se conserva.');
}

function resetStimulus() {
  if (state.recording || state.measure) return;
  if (state.imageURL) URL.revokeObjectURL(state.imageURL);
  state.imageURL=null;
  $('custom-stimulus').hidden=true; $('custom-stimulus').removeAttribute('src');
  $('default-stimulus').hidden=false; $('reset-stimulus').hidden=true;
  $('image-upload').value=''; state.heat=[]; paintHeatmap();
}

$('start').addEventListener('click',start);
$('stop').addEventListener('click',stop);
$('new-person').addEventListener('click',newPerson);
$('calibrate').addEventListener('click',() => void beginCalibration());
$('validate').addEventListener('click',() => {if(state.ready && state.calibrated && !state.measure) openMeasurement('validation',1);});
$('cancel-calibration').addEventListener('click',() => cancelMeasurement());
$('record').addEventListener('click',toggleRecording);
$('export').addEventListener('click',exportCSV);
$('clear').addEventListener('click',clearData);
$('show-heat').addEventListener('change',() => setHeatmapVisible($('show-heat').checked));
$('show-result').addEventListener('click',() => setHeatmapVisible($('heatmap').hidden));
$('hide-result').addEventListener('click',() => setHeatmapVisible($('heatmap').hidden));
$('heat-radius').addEventListener('input',() => {
  $('heat-radius-value').textContent=`${$('heat-radius').value} px`;
  refreshReport();
});
document.addEventListener('scroll',event => {
  if (event.target === document || event.target?.closest?.('.mirada-root')) return;
  viewChanged=true; reportDirty=true;
},true);
$('show-gaze').addEventListener('change',()=>setGazeVisible($('show-gaze').checked));
$('visibility').addEventListener('click',()=>setGazeVisible(!$('show-gaze').checked));
$('report-person').addEventListener('change',()=>{reportRange={from:0,to:Infinity};$('report-from').value='0';$('report-to').value='';$('report-minute').value='all';syncReportOptions();refreshReport();});
$('report-view').addEventListener('change',refreshReport);
$('report-mode').addEventListener('change',refreshReport);
$('report-apply').addEventListener('click',()=>{$('report-minute').value='all';applyReportRange(true);});
$('report-all').addEventListener('click',()=>{$('report-minute').value='all';$('report-from').value='0';$('report-to').value='';applyReportRange();});
$('report-minute').addEventListener('change',()=>{
  const minute=$('report-minute').value;
  $('report-from').value=minute==='all'?'0':String(Number(minute)*60);
  $('report-to').value=minute==='all'?'':String((Number(minute)+1)*60);
  applyReportRange();
});
$('export-selection').addEventListener('click',exportSelection);
$('export-png').addEventListener('click',exportHeatmapPNG);
$('smoothing').addEventListener('input',() => {$('smoothing-value').textContent=`${$('smoothing').value}%`;});
$('fullscreen').addEventListener('click',async () => {
  try {if(document.fullscreenElement) await document.exitFullscreen(); else await document.documentElement.requestFullscreen();}
  catch {notice('Tu navegador no permitió la pantalla completa. Puedes continuar en esta ventana.',true);}
});
$('image-upload').addEventListener('change',() => {
  const file=$('image-upload').files[0];
  if (!file) return;
  if (!['image/png','image/jpeg','image/webp','image/gif'].includes(file.type) || file.size>15*1024*1024) {notice('Elige una imagen PNG, JPEG, WebP o GIF de hasta 15 MB.',true); return;}
  resetStimulus();
  state.imageURL=URL.createObjectURL(file);
  $('custom-stimulus').src=state.imageURL;
  $('custom-stimulus').hidden=false; $('default-stimulus').hidden=true; $('reset-stimulus').hidden=false;
  notice('Imagen cargada localmente. El CSV conserva los registros anteriores; limpia los datos si quieres un estudio nuevo.');
});
$('custom-stimulus').addEventListener('error',() => {resetStimulus();notice('No se pudo leer la imagen. Prueba con otra.',true);});
$('reset-stimulus').addEventListener('click',resetStimulus);
document.addEventListener('keydown',event => {if(event.key==='Escape' && state.measure) cancelMeasurement();});
document.addEventListener('visibilitychange',() => {
  if(document.hidden) {
    stopRecording();
    if(state.measure) cancelMeasurement('La pestaña se ocultó. Vuelve a iniciar la calibración.');
    $('gaze-dot').hidden=true;
  }
});
window.addEventListener('resize',() => {
  viewChanged=true; reportDirty=true; resizeHeatmap(); fitPreview();
  if(state.ready) {
    stopRecording(); state.calibrated=false;
    if(state.measure) closeMeasurement();
    state.smooth=null; $('gaze-dot').hidden=true;
    notice('Cambió el tamaño de ventana. Pulsa Calibrar para ajustar las coordenadas.',true); updateControls();
  }
});
window.addEventListener('pagehide',() => {
  state.engine?.pause();
  $('webgazerVideoFeed')?.srcObject?.getTracks().forEach(track => track.stop());
});
new ResizeObserver(resizeHeatmap).observe($('stage'));
setInterval(() => {
  const now=performance.now();
  if(state.measure && now-state.measure.pointAt>30000) processMeasurement(null,now);
  if(state.ready) {
    const visible=state.eyes && now-state.frameAt<1200;
    $('face-status').textContent=visible ? 'Ojos detectados · Mantén esta postura.' : state.modelError ? 'No se pudo cargar el modelo. Revisa la conexión.' : 'Buscando tus ojos · Mira hacia la pantalla.';
    const frames=state.frames.filter(t=>t>=now-2000);
    const hz=frames.length>1 ? (frames.length-1)*1000/(frames.at(-1)-frames[0]) : 0;
    $('frequency').textContent=`${Math.round(hz)} Hz`;
    if(!visible) {
      $('gaze-dot').hidden=true;
      $('coordinates').textContent='— / — px';
      postureStatus('Postura: esperando rostro completo.');
    }
  }
  $('duration').textContent=formatDuration(state.elapsed+(state.recording ? now-state.recordAt : 0));
  const elapsed=state.elapsed+(state.recording?now-state.recordAt:0);
  $('current-minute').textContent=`Minuto ${Math.floor(elapsed/60000)+1} · ${formatDuration(elapsed)}${state.recording?' · registrando':''}`;
  $('sample-count').textContent=state.samples.length.toLocaleString('es-PE');
  $('export').disabled=!state.samples.length;
  if(reportDirty && (state.lastHeat===0 || now-state.lastHeat>=750)) {refreshReport();state.lastHeat=now;}
},250);
updateControls();

function setPanel(open) {
  $('panel').hidden = !open;
  $('toggle').setAttribute('aria-expanded', String(open));
  if (open) {fitPreview(); $('close-panel').focus();} else $('toggle').focus();
}
$('toggle').addEventListener('click', () => setPanel($('panel').hidden));
$('close-panel').addEventListener('click', () => setPanel(false));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && !state.measure && !$('panel').hidden) setPanel(false);
});
window.addEventListener('scroll', () => {
  viewChanged=true; reportDirty=true;
}, {passive: true});
