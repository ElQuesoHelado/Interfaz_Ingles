"""Capture and check the chat-first presentation without transient animations."""
from pathlib import Path
from browser_capture import BASE, capture

SETUP=r'''
const $=q=>document.querySelector(q),click=q=>$(q).click();
const send=t=>{const e=$('#chat-input');e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));click('#send-btn');};
const check=(ok,label)=>{if(!ok)throw Error(label);};
const hit=q=>{const e=$(q),r=e.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));};
Lingua.reset();
'''
CHECK=r'''
check(hit('#chat-input')&&hit('#send-btn'),'Composer remains visible and uncovered');
const log=$('#conversation'),first=$('#chat-messages').firstElementChild;
check(first.dataset.kind==='user','Sent prompt appears first');
check(log.getBoundingClientRect().top>=0,'Conversation remains on screen');
check(document.documentElement.scrollWidth<=innerWidth,'No horizontal overflow');
if(innerWidth>=1100)check($('#practice-context').getBoundingClientRect().left>=log.getBoundingClientRect().right,'Material remains outside the message column');
dump('CHAT_LAYOUT_PASS\n');
'''

CASES=[
 ('correo-oscuro',1440,900,"if(document.documentElement.dataset.theme!=='dark')click('#theme-toggle');send('Quiero aprender a hacer peticiones en inglés usando un correo');"),
 ('correo-claro',1440,900,"if(document.documentElement.dataset.theme!=='light')click('#theme-toggle');send('Quiero aprender a hacer peticiones en inglés usando un correo');"),
 ('vocabulario-oscuro',1440,900,"if(document.documentElement.dataset.theme!=='dark')click('#theme-toggle');send(TutorData.examples.vocab);"),
 ('correo-movil',390,844,"if(document.documentElement.dataset.theme!=='dark')click('#theme-toggle');send('Quiero aprender a hacer peticiones en inglés usando un correo');"),
 ('contexto-movil',390,844,"if(document.documentElement.dataset.theme!=='light')click('#theme-toggle');send(TutorData.examples.vocab);click('#context-toggle');"),
 ('mapa-movil',320,740,"if(document.documentElement.dataset.theme!=='dark')click('#theme-toggle');send(TutorData.examples.email);$('#map-panel').open=true;"),
 ('arbol-y-sugerencia',1440,1000,"if(document.documentElement.dataset.theme!=='dark')click('#theme-toggle');send(TutorData.examples.email);const root=$('#idea-tree .idea-node').dataset.node;click('[data-action=compare]');click('[data-action=model]');click('#idea-tree [data-node=\"'+root+'\"]');click('[data-action=write]');$('#map-panel').open=true;"),
]

if __name__=='__main__':
 output=BASE/'docs/screenshots/v6/chat-simple'
 output.mkdir(parents=True,exist_ok=True)
 for name,width,height,code in CASES:
  script='try{'+SETUP+code+CHECK+"}catch(e){dump('CHAT_LAYOUT_FAIL '+e.message+' '+e.stack+'\\n');}"
  log=capture(script,output/(name+'.png'),width,height,reduced_motion=True)
  print(name,'\n'.join(line for line in log.splitlines() if 'CHAT_LAYOUT_' in line),flush=True)
  assert 'CHAT_LAYOUT_PASS' in log,log[-2500:]
