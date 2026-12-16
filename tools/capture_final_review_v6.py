"""Capture the current interface for the final observation review, without camera."""
from pathlib import Path
from browser_capture import capture

OUT=Path(__file__).resolve().parents[1]/'docs/revision_v6/capturas'
BASE=r'''
Lingua.reset();document.documentElement.dataset.theme='light';
const click=q=>document.querySelector(q).click();
const send=t=>{const e=document.querySelector('#chat-input');e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));Lingua.send();};
'''
CASES={
 'inicio':'',
 'sugerencia':'''const e=document.querySelector('#chat-input');e.value='Quiero escribir un correo a mi profesora';e.dispatchEvent(new Event('input',{bubbles:true}));click('#prompt-assist-toggle');''',
 'correo':'''send(TutorData.examples.review);const card=document.querySelector('.correction-card');const log=document.querySelector('#conversation');log.scrollTop=card.getBoundingClientRect().top-log.getBoundingClientRect().top+log.scrollTop-8;''',
 'vocabulario':'''send(TutorData.examples.vocab);send('Creo que significa reservado para trabajar, por space y focus.');click('.word-detail summary');const card=document.querySelector('.word-detail');const log=document.querySelector('#conversation');log.scrollTop=card.getBoundingClientRect().top-log.getBoundingClientRect().top+log.scrollTop-8;''',
 'recuperacion':'''send(TutorData.examples.review);click('#learning-plan summary');click('[data-action="stage"][data-stage="2"]');click('#learning-plan summary');''',
}
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 for width,height,keys in [(1440,900,list(CASES)),(390,844,['inicio','correo','vocabulario']),(320,740,['vocabulario'])]:
  for key in keys:
   code=BASE+CASES[key]+'''\ndocument.getAnimations().forEach(a=>a.cancel());dump('CAPTURE_READY '+innerWidth+'\\n');'''
   log=capture(code,OUT/f'despues-{width}-{key}.png',width,height)
   assert 'CAPTURE_READY' in log,log[-1000:]
   print(width,key,flush=True)
