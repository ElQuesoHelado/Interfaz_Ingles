"""Real Firefox UI/engine tests. Synthetic gaze is confined to this HTTP fixture.

The final engine case loads the actual local models with Firefox's fake webcam.
This checks integration/lifecycle, not tracking accuracy on a person's eyes.
"""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread, Event
import hashlib
import json
import os
import subprocess
import tempfile

BASE = Path(__file__).resolve().parent.parent
SCRIPT = r'''
(async () => {
 const checks=[];
 const $=q=>document.querySelector(q);
 const check=(ok,msg)=>{if(!ok)throw Error(msg);checks.push(msg);};
 const click=q=>$(q).click();
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const paint=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
 const api=window.LinguaEyeTracking;
 const saved=localStorage.getItem('lingua-tutor-v1');
 const profileKey='lingua-gaze-calibration-v1';
 if(sessionStorage.getItem('gaze-reload-checks')) {
  try {
   const previous=JSON.parse(sessionStorage.getItem('gaze-reload-checks'));
   checks.push(...previous);
   check(api.getState().calibration.status==='saved','Recarga recupera el ajuste');
   check(!api.getState().running&&!window.LinguaGazeEngine,'Recuperar ajuste no activa cámara ni modelo');
   window.LinguaGazeEngine=class {async start(){return {deviceId:'test-camera',width:1280,height:720};}stop(){}};
   await api.start();
   check(api.getState().calibration.applied,'Recarga aplica ajuste compatible');
   api.stop();
   localStorage.removeItem(profileKey);sessionStorage.removeItem('gaze-reload-checks');
   await fetch('/__result__',{method:'POST',body:JSON.stringify({ok:true,width:innerWidth,dpr:devicePixelRatio,checks})});
  } catch(error) {api.stop();await fetch('/__result__',{method:'POST',body:JSON.stringify({ok:false,message:error.message,checks})});}
  return;
 }
 let fake, starts=0, stops=0, deny=false;
 try {
  check(api.getState().mode==='off','El seguimiento no se inicia al abrir');
  check(!window.LinguaGazeEngine,'El modelo no se carga al abrir');
  check($('#gaze-overlay').hidden,'No aparece un punto inventado');
  click('#gaze-toggle');
  check(!$('#gaze-panel').hidden&&$('#gaze-toggle').getAttribute('aria-expanded')==='true','Controles con estado accesible');
  check(!window.LinguaGazeEngine,'Abrir controles no activa cámara ni modelo');
  check(!$('#gaze-browser-experiment').open,'Motor anterior cerrado por defecto');
  check($('#gaze-panel a.gaze-native-link').getAttribute('href')==='docs/SEGUIMIENTO_MIRADA_LOCAL.html','Guía del motor local disponible en Pages');
  $('#gaze-browser-experiment').open=true;
  check($('#gaze-panel').getBoundingClientRect().right<=innerWidth,'Panel dentro de la pantalla');
  if(api.getState().reducedMotion) check($('#gaze-show-trail').disabled,'Movimiento reducido desactiva el rastro');
  window.LinguaGazeEngine=class {
   constructor(options){this.options=options;fake=this;}
   async start(device,res){starts++;this.res=res;if(deny)throw new DOMException('denied','NotAllowedError');return {deviceId:'test-camera',width:1280,height:720};}
   stop(){stops++;} pause(value){this.paused=value;}
  };
  await api.start();
  check(api.getState().running&&$('#gaze-actual').textContent==='1280 × 720','Activación y resolución recibida');
  await wait(200); // Let Firefox finish the initial viewport/focus resize.
  let lastStamp=-Infinity;
  const gaze=(extra={})=>{lastStamp=Math.max(performance.now(),lastStamp+.01);fake.options.onResult({normPog:[.25,-.25],rawNormPog:[.25,-.25],timestamp:lastStamp,gazeState:'open',faceDetected:true,...extra});};
  gaze();await paint();
  check(api.getState().mode==='active'&&!$('#gaze-marker').hidden,'Punto visible con mirada válida: '+JSON.stringify({state:api.getState(),hidden:document.hidden,marker:$('#gaze-marker').hidden}));
  const r=$('#gaze-marker').getBoundingClientRect();
  check(Math.abs(r.x+12-innerWidth*.75)<2&&Math.abs(r.y+12-innerHeight*.25)<2,'Coordenadas del viewport, sin fijar 1920 × 1080');
  check(getComputedStyle($('#gaze-overlay')).pointerEvents==='none','Capa no intercepta controles');
  check($('#gaze-trail').width===Math.round(innerWidth*Math.min(devicePixelRatio,2)),'Canvas ajustado al escalado');
  click('#gaze-show-point');await paint();
  check($('#gaze-marker').hidden,'Ocultar punto mantiene seguimiento');
  click('#gaze-show-trail');await paint();
  check($('#gaze-overlay').hidden&&api.getState().running,'Ocultar visualización no apaga cámara');
  click('#gaze-show-point');click('#gaze-show-trail');
  const activeStyle=getComputedStyle($('#gaze-toggle .gaze-indicator')).backgroundColor;
  gaze({gazeState:'closed'});await wait(100);
  check(!$('#gaze-marker').hidden,'Un parpadeo breve no borra el punto');
  check($('#gaze-toggle').dataset.session==='running'&&getComputedStyle($('#gaze-toggle .gaze-indicator')).backgroundColor===activeStyle,'El botón permanece activo durante un parpadeo');
  gaze();gaze({faceDetected:false});await wait(380);await paint();
  check($('#gaze-marker').hidden&&api.getState().mode==='missing','Ausencia sostenida oculta el punto');
  check($('#gaze-toggle').dataset.session==='running','Sin rostro la cámara sigue indicada como activa');
  gaze();gaze({gazeState:'closed'});await wait(380);await paint();
  check($('#gaze-marker').hidden&&api.getState().mode==='closed','Cierre sostenido oculta el marcador');
  gaze();gaze({rawNormPog:[NaN,0]});await wait(380);await paint();
  check($('#gaze-marker').hidden&&api.getState().mode==='stale','Datos inválidos no se dibujan: '+JSON.stringify(api.getState()));
  Object.defineProperty(document,'hidden',{configurable:true,value:true});
  document.dispatchEvent(new Event('visibilitychange'));
  check(fake.paused&&api.getState().mode==='paused'&&$('#gaze-marker').hidden,'Ocultar pestaña pausa y borra visualización');
  delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));
  check(!fake.paused&&api.getState().mode==='stale','Volver espera una nueva estimación');
  gaze();await paint();await wait(api.getState().staleAfter+150);
  check($('#gaze-marker').hidden&&api.getState().mode==='stale','Señal caducada se oculta');
  // Let the existing app open a real modal; overlay must enter its top layer.
  click('#gaze-close');
  click('[data-action="history"]');await paint();
  check($('#gaze-overlay').parentElement===$('#workspace-dialog'),'Marcador en la capa del modal');
  gaze();await paint();
  check(!$('#gaze-marker').hidden,'Mirada visible sobre paneles');
  const close=$('[data-action="close-dialog"]'),cr=close.getBoundingClientRect();
  check(document.elementFromPoint(cr.x+cr.width/2,cr.y+cr.height/2).closest('button')===close,'Marcador no bloquea cerrar el modal');
  close.click();await paint();
  check($('#gaze-overlay').parentElement===document.body,'Capa vuelve al documento');
  click('#gaze-toggle');
  $('#gaze-resolution').value='1080';$('#gaze-resolution').dispatchEvent(new Event('change'));await wait(20);
  check(starts===2&&stops>=1&&fake.res==='1080','Cambiar resolución detiene y reinicia');
  api.stop();check(!api.getState().running&&$('#gaze-overlay').hidden,'Detención limpia');
  deny=true;await api.start();
  check(api.getState().mode==='error'&&!$('#gaze-error').hidden,'Permiso denegado tiene salida recuperable');
  deny=false;await api.start();check(api.getState().running,'Reintento después del error');
  api.stop();
  // Explicit calibration: source timestamps advance without waiting a minute.
  await api.start();
  click('#gaze-calibrate');
  check($('#gaze-calibration').open&&$('#gaze-overlay').hidden,'Rutina modal sin marcador estimado');
  click('#gaze-calibration-cancel');
  check(!$('#gaze-calibration').open&&api.getState().calibration.status==='none'&&!$('#gaze-panel').hidden,'Cancelar primera rutina conserva controles y no guarda ajuste');
  const realNow=performance.now.bind(performance); let clock=realNow();
  Object.defineProperty(performance,'now',{configurable:true,value:()=>clock});
  const targets=[[-.4,-.4],[0,-.4],[.4,-.4],[.4,0],[0,0],[-.4,0],[-.4,.4],[0,.4],[.4,.4],[-.2,-.2],[.2,0],[-.2,.2]];
  function completeCalibration(bad=false) {
   click('#gaze-calibrate');
   for(let point=0;point<targets.length;point++) {
    const dot=$('#gaze-calibration-target'), r=dot.getBoundingClientRect();
    const target=[parseFloat(dot.style.left)/100-.5,parseFloat(dot.style.top)/100-.5];
    if(r.top<$('.gaze-calibration-header').getBoundingClientRect().bottom||r.bottom>$('.gaze-calibration-footer').getBoundingClientRect().top)throw Error('Objetivo superpuesto a instrucciones');
    const begin=clock;
    for(let j=0;j<7;j++) {
     clock=begin+650+j*220;
     gaze({rawNormPog:bad?[.1,.1]:[(target[0]+.35)/.65,(target[1]-.25)/1.2]});
    }
   }
  }
  completeCalibration();
  check(!$('#gaze-calibration').open&&api.getState().calibration.applied,'Ajuste válido se aplica después de comprobación');
  const stored=localStorage.getItem(profileKey);
  check(stored&&JSON.parse(stored).matrix.length===6,'Solo se guarda un perfil compacto de coeficientes');
  check(!/samples|image|pairs|eyePatch/.test(stored),'Perfil no contiene muestras ni imágenes');
  click('#gaze-calibrate');click('#gaze-calibration-cancel');
  check(localStorage.getItem(profileKey)===stored,'Cancelar reemplazo conserva ajuste anterior');
  click('#gaze-calibrate');clock+=13000;await wait(280);
  check(!$('#gaze-calibration').open&&localStorage.getItem(profileKey)===stored,'Falta de muestras interrumpe rutina sin sobrescribir');
  click('#gaze-calibrate');window.dispatchEvent(new Event('resize'));
  check(!$('#gaze-calibration').open&&localStorage.getItem(profileKey)===stored,'Redimensionar interrumpe rutina sin sobrescribir');
  click('#gaze-forget');
  check(localStorage.getItem(profileKey)===null&&api.getState().calibration.status==='none','Eliminar retira ajuste persistido');
  click('#gaze-restore');
  check(localStorage.getItem(profileKey)===stored&&api.getState().calibration.applied,'Deshacer recupera ajuste eliminado');
  completeCalibration(true);
  check(localStorage.getItem(profileKey)===stored&&$('#gaze-calibration-note').textContent.includes('conserva'),'Rutina degenerada conserva ajuste anterior');
  api.stop();
  const storageSet=Storage.prototype.setItem;
  Storage.prototype.setItem=function(key,value){if(key===profileKey)throw new DOMException('blocked','SecurityError');return storageSet.call(this,key,value);};
  await api.start();completeCalibration();
  check(api.getState().calibration.status==='session'&&api.getState().calibration.applied,'Almacenamiento bloqueado permite ajuste de sesión');
  Storage.prototype.setItem=storageSet;
  api.stop();await api.start();completeCalibration();
  check(api.getState().calibration.status==='saved','Nuevo ajuste queda persistido');
  delete performance.now;
  api.stop();
  // A different camera must not consume the saved coefficients.
  window.LinguaGazeEngine=class {async start(){return {deviceId:'other-camera',width:1280,height:720};}stop(){}};
  await api.start();
  check(api.getState().calibration.status==='incompatible'&&!api.getState().calibration.applied,'Otra cámara no recibe el ajuste');
  api.stop();
  // Cancellation during loading must never resurrect a camera/model.
  let release;
  window.LinguaGazeEngine=class {
   constructor(options){this.options=options;}
   start(){return new Promise(resolve=>{release=resolve;});}
   stop(){} pause(){}
  };
  const pending=api.start();await wait(5);api.stop();release({width:640,height:480});await pending;
  check(!api.getState().running&&api.getState().mode==='off','Inicio cancelado no reactiva cámara');
  check(localStorage.getItem('lingua-tutor-v1')===saved,'Seguimiento no modifica prácticas guardadas');
  check(document.documentElement.scrollWidth<=innerWidth,'Sin desbordamiento horizontal');
  if (new URLSearchParams(location.search).has('real')) {
   delete window.LinguaGazeEngine;
   const NativeWorker=window.Worker;
   window.Worker=class extends NativeWorker {constructor(...args){super(...args);this.addEventListener('message',({data})=>{if(data.type==='error')window.workerError=data.message;});}};
   let stream;
   const original=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
   navigator.mediaDevices.getUserMedia=async constraints=>{stream=await original(constraints);return stream;};
   const started=performance.now();
   await api.start();
   check(api.getState().running,'Motor real y modelos cargan: '+$('#gaze-error').textContent);
   await wait(2500);
   check(api.getState().mode!=='error','Worker real procesa la cámara de prueba: '+$('#gaze-error').textContent+' '+(window.workerError||''));
   check(stream.getVideoTracks().every(t=>t.readyState==='live'),'Cámara real del navegador activa (fuente de prueba)');
   api.stop();
   check(stream.getTracks().every(t=>t.readyState==='ended'),'Detener libera las pistas reales');
   checks.push('Tiempo de inicio del motor: '+Math.round(performance.now()-started)+' ms');
  }
  sessionStorage.setItem('gaze-reload-checks',JSON.stringify(checks));location.reload();
 } catch(error) {
  api?.stop();await fetch('/__result__',{method:'POST',body:JSON.stringify({ok:false,message:error.message,stack:error.stack,checks})});
 }
})();
'''


def static_checks():
    out = BASE/'assets/eye-tracking'
    manifest = json.loads((out/'manifest.json').read_text())
    for entry in manifest['files']:
        data = (out/entry['path']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry['sha256'], entry['path']
    model = json.loads((out/'web/model.json').read_text())
    for group in model['weightsManifest']:
        for rel in group['paths']:
            assert (out/'web'/rel).is_file(), rel
    worker = (BASE/'tools/eye-tracking/worker.ts').read_text()
    assert not any(x in worker for x in ['handleClick(', '.adapt(', 'localStorage', "type === 'click'"])
    assert not any(x in (BASE/'js/eye-tracking.js').read_text() for x in ['mousemove', 'pointermove'])
    assert manifest['calibration'] == 'explicit-browser-affine-v1'
    assert manifest['clickAdaptation'] is False
    print('Integridad: modelos y hashes locales; worker sin adaptación por clics ni persistencia de muestras.', flush=True)


def run(width, dpr=1, real=False, reduced=False, subpath=False, chromium=None):
    done = Event()
    result = {}
    requests = []
    prefix = '/Guia_Principios_IHC' if subpath else ''
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(BASE), **kwargs)
        def log_message(self, *args): pass
        def do_GET(self):
            requests.append(self.path)
            if prefix and self.path.startswith(prefix + '/'):
                self.path = self.path[len(prefix):]
            if self.path.startswith('/__test__.html'):
                html = (BASE/'index.html').read_text().replace('</body>', '<script>'+SCRIPT+'</script></body>')
                self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.end_headers(); self.wfile.write(html.encode())
            else: super().do_GET()
        def do_POST(self):
            result.update(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(200); self.end_headers(); done.set()
    server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    server.daemon_threads = True
    thread = Thread(target=server.serve_forever,daemon=True); thread.start()
    try:
        with tempfile.TemporaryDirectory(prefix='lingua-eye-browser-', ignore_cleanup_errors=True) as profile:
            prefs = f'''user_pref("browser.dom.window.dump.enabled", true);
user_pref("media.navigator.streams.fake", true);
user_pref("media.navigator.permission.disabled", true);
user_pref("layout.css.devPixelsPerPx", "{dpr}");
user_pref("ui.prefersReducedMotion", {1 if reduced else 0});
user_pref("datareporting.policy.dataSubmissionEnabled", false);
'''
            Path(profile,'user.js').write_text(prefs)
            env = dict(os.environ,MOZ_CRASHREPORTER_DISABLE='1',MOZ_DISABLE_CONTENT_SANDBOX='1',MOZ_DISABLE_GMP_SANDBOX='1',MOZ_HEADLESS_WIDTH=str(width),MOZ_HEADLESS_HEIGHT='1080')
            with tempfile.TemporaryFile(mode='w+') as log:
                url=f'http://localhost:{server.server_port}{prefix}/__test__.html'+('?real=1' if real else '')
                args = [chromium, '--headless', '--no-sandbox', '--enable-unsafe-swiftshader', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage', '--no-first-run', '--user-data-dir='+profile, '--window-size='+str(round(width/dpr))+','+str(round(1080/dpr)), '--force-device-scale-factor='+str(dpr)] if chromium else ['firefox','--headless','--no-remote','--profile',profile,'--width',str(round(width/dpr)),'--height',str(round(1080/dpr))]
                if chromium and reduced: args.append('--force-prefers-reduced-motion')
                proc = subprocess.Popen(args+[url],stdout=log,stderr=log,env=env)
                try:
                    if not done.wait(85):
                        log.seek(0); raise AssertionError('Firefox no terminó: '+log.read()[-4500:])
                    if not result.get('ok'):
                        log.seek(0); raise AssertionError(json.dumps(result,ensure_ascii=False)+'\n'+log.read()[-4500:])
                    if real:
                        for asset in ['/assets/eye-tracking/worker.js','/assets/eye-tracking/web/model.json','/assets/eye-tracking/face_landmarker.task']:
                            assert prefix + asset in requests,asset
                    assert abs(result['width']-width/dpr)<30,('Viewport inesperado',result['width'],width,dpr)
                    assert abs(result['dpr']-dpr)<.01,('Escalado inesperado',result['dpr'])
                    print(f"{'Chromium' if chromium else 'Firefox'} {width}px DPR {dpr}: {len(result['checks'])} comprobaciones OK; viewport {result['width']}px; motor real={real}",flush=True)
                finally:
                    proc.terminate()
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
    finally:server.shutdown();server.server_close()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--chromium', help='Ruta a Chromium; omitir para Firefox')
    chromium = parser.parse_args().chromium
    static_checks()
    run(1920,real=True,chromium=chromium)
    run(1920,dpr=1.25,subpath=True,real=True,chromium=chromium)
    # A normal Firefox window has a 500px minimum; the existing screenshot
    # regressions separately exercise the layout at 390 and 320px.
    run(500,reduced=True,chromium=chromium)
