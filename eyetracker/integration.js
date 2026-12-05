// SPDX-License-Identifier: GPL-3.0-or-later
import {CALIBRATION_POINTS, VALIDATION_POINTS, MAX_SAMPLES, extractHeadPose, medianHeadPose, compareHeadPose, smoothPoint, summarizeValidation, regionAt, samplesToCSV, formatDuration} from './core.js';

const $ = id => document.getElementById(id.startsWith('webgazer') ? id : 'mirada-' + id);
const resource = path => new URL(path, import.meta.url).href;
const state = {
  ready: false, busy: false, calibrated: false, recording: false,
  samples: [], heat: [], smooth: null, frameAt: 0, eyes: false, frames: [],
  measure: null, lastValidation: null, participant: 0, elapsed: 0, recordAt: 0,
  imageURL: null, trackerWork: null, modelError: null, lastHeat: 0, engine: null,
  headPose: null, headReference: null, headBadSince: null, headBadFrames: 0, headInvalidated: false,
};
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
    state.samples.push({participant_id:`P${String(state.participant).padStart(3,'0')}`,elapsed_ms:Math.round(state.elapsed+now-state.recordAt),timestamp_iso:new Date().toISOString(),raw_x:round(data.x),raw_y:round(data.y),smooth_x:round(p.x),smooth_y:round(p.y),normalized_x:round(data.x/innerWidth,5),normalized_y:round(data.y/innerHeight,5),viewport_width:innerWidth,viewport_height:innerHeight,in_viewport:inViewport,region:regionAt(data.x,data.y,rect)});
    if (regionAt(data.x,data.y,rect) !== 'fuera') {
      const point = {x:(data.x-rect.left)/rect.width,y:(data.y-rect.top)/rect.height};
      state.heat.push(point);
      if (state.heat.length > 20000) state.heat.shift();
      drawHeatPoint(point);
    }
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
  updateControls();
}

function toggleRecording() {
  if (state.recording) {stopRecording(); notice('Registro detenido. Puedes exportar el CSV o continuar el registro.'); return;}
  if (!state.ready || !state.calibrated || state.measure) return;
  if (state.samples.length >= MAX_SAMPLES) {notice('Exporta y limpia los datos antes de registrar más muestras.',true); return;}
  if (!state.eyes || performance.now()-state.frameAt>1000) {notice('No se detectan tus ojos. Centra el rostro antes de registrar.',true); return;}
  if (!checkPosture(performance.now()) || !state.calibrated || !state.headReference) {notice('Mantén la postura de calibración antes de registrar.',true); return;}
  state.recordAt = performance.now(); state.recording = true;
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

function drawHeatPoint(p) {
  const canvas = $('heatmap'), ctx = canvas.getContext('2d');
  const x = p.x*canvas.width, y=p.y*canvas.height;
  const radius = 32*Math.min(devicePixelRatio || 1,2);
  const gradient = ctx.createRadialGradient(x,y,0,x,y,radius);
  gradient.addColorStop(0,'rgba(255,65,35,0.055)');
  gradient.addColorStop(.35,'rgba(255,166,35,0.025)');
  gradient.addColorStop(1,'rgba(255,210,65,0)');
  ctx.fillStyle = gradient; ctx.fillRect(x-radius,y-radius,radius*2,radius*2);
}

function paintHeatmap() {
  const canvas = $('heatmap');
  canvas.getContext('2d').clearRect(0,0,canvas.width,canvas.height);
  state.heat.forEach(drawHeatPoint);
}

function exportCSV() {
  if (!state.samples.length) return;
  const url = URL.createObjectURL(new Blob([samplesToCSV(state.samples)],{type:'text/csv;charset=utf-8'}));
  const link = document.createElement('a'); link.href=url;
  link.download = `mirada-${new Date().toISOString().replaceAll(':','-')}.csv`;
  link.click(); setTimeout(() => URL.revokeObjectURL(url),1000);
}

function clearData() {
  if (state.recording || state.measure) return;
  state.samples=[]; state.heat=[]; state.elapsed=0;
  $('duration').textContent='00:00'; paintHeatmap(); updateControls();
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
$('show-heat').addEventListener('change',() => {$('heatmap').hidden=!$('show-heat').checked;});
$('show-gaze').addEventListener('change',() => {if (!$('show-gaze').checked) $('gaze-dot').hidden=true;});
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
  resizeHeatmap(); fitPreview();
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
  $('sample-count').textContent=state.samples.length.toLocaleString('es-PE');
  $('export').disabled=!state.samples.length;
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
  if (state.heat.length) {state.heat = []; paintHeatmap();}
}, {passive: true});
