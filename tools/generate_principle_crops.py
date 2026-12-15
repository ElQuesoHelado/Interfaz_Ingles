"""Recortes nuevos de la interfaz real, excluyendo por alcance el módulo Mirada."""
import json
import struct
import sys
import subprocess
from pathlib import Path
from browser_capture import BASE, capture

OUT=BASE/'docs/screenshots/principios-v5'
SETUP=r'''
const scopeStyle=document.createElement('style');
scopeStyle.textContent='.mirada-root,#mirada-toggle,#mirada-visibility{display:none!important}';document.head.append(scopeStyle);
Lingua.reset();
const click=q=>{const e=document.querySelector(q);if(!e)throw Error(q);e.click();};
const type=t=>{const e=document.querySelector('#chat-input');e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));};
const send=t=>{type(t);click('#send-btn');};
'''
REVIEW='send(TutorData.examples.review);'
VOCAB="send(TutorData.examples.vocab);send('Reservado para una función, por space y focus.');"
SPECS=[
 ('inicio','', ['#welcome-title','#welcome .welcome-copy'],1440),
 ('entradas','', ['#starter-actions'],1440),
 ('cabecera','', ['.header-actions'],1440),
 ('sugerencia',"type('Quiero aprender a escribir un correo a mi profesora');", ['#prompt-assist'],1440),
 ('ejemplo',"click('[data-action=insert-example]');click('[data-action=example-next]');", ['#example-guide'],1440),
 ('comparacion',"send(TutorData.examples.email);click('[data-action=compare]');", ['.comparison'],1440),
 ('revision',REVIEW, ['.correction-card .badge','.correction-card h2','.correction-card .diff-line','.correction-card .diff-line.proposal'],1440),
 ('gramatica',REVIEW, ['.badge.grammar'],1440),
 ('tono',REVIEW, ['.badge.tone'],1440),
 ('explicacion',REVIEW+"document.querySelector('.correction-card .rule').open=true;", ['.correction-card .rule'],1440),
 ('decisiones',REVIEW, ['.correction-card .actions'],1440),
 ('decision_aplicada',REVIEW+"click('[data-action=accept]');", ['.correction-card .note','.correction-card .actions'],1440),
 ('vocabulario',VOCAB, ['.word-detail .eyebrow','.word-detail blockquote','.word-detail .diff-line'],1440),
 ('lectura',VOCAB+"click('[data-action=reading]');", ['.reading-card .reading'],1440),
 ('recuperacion',VOCAB+"click('[data-action=recall]');", ['#recall-banner'],1440),
 ('etapas',REVIEW+"document.querySelector('#learning-plan').open=true;", ['#learning-plan'],1440),
 ('historial',"send(TutorData.examples.email);click('[data-action=new]');"+VOCAB+"click('[data-action=history]');", ['.history-group'],1440),
 ('modal',VOCAB+"click('[data-action=notebook]');", ['.dialog-header','.metrics'],1440),
 ('aportes',VOCAB+"click('[data-action=notebook]');", ['.evidence'],1440),
 ('ejemplos',"click('[data-action=demo]');", ['.demo-group>h3','.demo-group .demo-card'],1440),
 ('expresion',"send(TutorData.examples.reason);", ['.language-lesson .comparison'],1440),
 ('cierre',VOCAB+"click('[data-action=notebook]');click('[data-action=finish]');", ['.finish-summary'],1440),
 ('atajos','', ['.composer-footnote'],1440),
 ('modo',REVIEW, ['#stage-position','#task-label'],1440),
 ('mapa',REVIEW+"document.querySelector('#map-panel').open=true;", ['.idea-tree'],1440),
 ('movil',"click('[data-action=insert-example]');", ['.composer-heading','#example-guide'],390),
 ('guardar',VOCAB, ['.word-detail .actions'],1440),
 ('material',REVIEW, ['#work-preview .paper-meta','#work-preview .work-document'],1440),
 ('error',"window.fetch=async()=>({ok:false,json:async()=>({error:'No se pudo conectar con el tutor local.'})});document.querySelector('#tutor-mode').value='local';document.querySelector('#tutor-mode').dispatchEvent(new Event('change'));send('Necesito ayuda con una petición');for(let i=0;i<15;i++)await Promise.resolve();", ['[role=alert]'],1440),
]
# Some selectors repeat: capture the first relevant card/group, not the whole chat.
FIRST_PARENT={
 'revision':'.correction-card','decision_aplicada':'.correction-card',
 'decisiones':'.correction-card','explicacion':'.correction-card',
 'historial':'.history-group','ejemplos':'.demo-group',
}

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 manifest={}
 for name,script,selectors,width in SPECS:
  path=OUT/(name+'.png')
  if sys.argv[1:] and name not in sys.argv[1:] and path.exists():
   w,h=struct.unpack('>II',path.read_bytes()[16:24])
   manifest[name]={'path':str(path.relative_to(BASE)),'width':w,'height':h,'selectors':selectors,'excludes':'Mirada'}
   continue
  parent=FIRST_PARENT.get(name)
  crop=r'''
window.scrollTo({top:0,behavior:'instant'});
const selectors=SELECTORS;
const root=PARENT ? document.querySelector(PARENT) : document;
const elements=selectors.map(s=>root.matches?.(s)?root:root.querySelector(s)).filter(Boolean);
if(!elements.length)throw Error('No hay evidencia visible');
const boxes=elements.map(e=>e.getBoundingClientRect());
const left=Math.max(0,Math.floor(Math.min(...boxes.map(b=>b.left))-6));
const top=Math.max(0,Math.floor(Math.min(...boxes.map(b=>b.top))-6));
const right=Math.min(innerWidth,Math.ceil(Math.max(...boxes.map(b=>b.right))+6));
const bottom=Math.ceil(Math.max(...boxes.map(b=>b.bottom))+6);
if(bottom>innerHeight||right<=left||bottom<=top)throw Error('Recorte fuera de pantalla');
dump('PRINCIPLE_CROP '+JSON.stringify([left,top,right-left,bottom-top])+'\n');
'''.replace('SELECTORS',json.dumps(selectors)).replace('PARENT',json.dumps(parent))
  path=OUT/(name+'.png')
  log=capture(SETUP+"(async()=>{"+script+crop+"})().catch(e=>dump(\"CROP_ERROR \"+e.stack+\"\\n\"));",path,width,3400)
  lines=[l for l in log.splitlines() if l.startswith('PRINCIPLE_CROP ')]
  if not lines:raise RuntimeError(name+': '+log[-1600:])
  x,y,w,h=json.loads(lines[-1].split(' ',1)[1])
  subprocess.run(['magick',str(path),'-crop',f'{w}x{h}+{x}+{y}','+repage',str(path)],check=True)
  manifest[name]={'path':str(path.relative_to(BASE)),'width':w,'height':h,'selectors':selectors,'excludes':'Mirada'}
  print(name,w,h,flush=True)
 (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')

if __name__=='__main__':main()
