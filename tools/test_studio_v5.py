"""Regression checks for the workshop's view of existing session state."""
from browser_capture import capture
SCRIPT=r'''
const check=(ok,name)=>{if(!ok)throw Error(name);};
const click=q=>{const e=document.querySelector(q);if(!e)throw Error('Missing '+q);e.click();};
const send=t=>{const e=document.querySelector('#chat-input');e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));click('#send-btn');};
const active=()=>{const st=Lingua.getState();return st.sessions.find(s=>s.id===st.active);};
const preview=()=>document.querySelector('#work-preview-content');
try{
 Lingua.reset();
 check(document.querySelector('#work-preview').hidden,'No material in an empty session');
 check(document.querySelectorAll('textarea').length===1,'One input and no independent editor state');
 click('[data-action="insert-example"]');
 check(document.querySelector('#chat-input').value===TutorData.examples.review.split('\n')[0],'Example starts with context only');
 check(!document.querySelector('#example-guide').hidden&&document.querySelector('#example-step').textContent.includes('1 de 5'),'Guide shows first step');
 click('[data-action="example-next"]');
 check(document.querySelector('#chat-input').value.endsWith('Dear Professor,')&&!document.querySelector('#chat-input').value.includes('I want'),'Next click adds only the greeting');
 for(let i=0;i<3;i++)click('[data-action="example-next"]');
 check(document.querySelector('#chat-input').value===TutorData.examples.review&&document.querySelector('#example-next').hidden,'Five steps prepare the full editable draft');
 check(Lingua.getState().sessions.length===0,'Example never sends automatically');
 const typed='Mi consulta sin enviar';document.querySelector('#chat-input').value=typed;
 click('[data-action="insert-example"]');
 check(document.querySelector('#chat-input').value===typed,'Example preserves existing input');
 click('[data-action="example-close"]');
 check(document.querySelector('#example-guide').hidden&&document.querySelector('#chat-input').value===typed,'Closing guide preserves text');
 document.querySelector('#chat-input').value='';click('[data-action="insert-example"]');
 const custom=document.querySelector('#chat-input').value+' Mi indicación adicional.';
 document.querySelector('#chat-input').value=custom;
 document.querySelector('#chat-input').dispatchEvent(new Event('input',{bubbles:true}));
 click('[data-action="example-next"]');
 check(document.querySelector('#chat-input').value.startsWith(custom),'Next part preserves edits');
 click('[data-action="new"]');
 check(document.querySelector('#example-guide').hidden,'New conversation closes guide');
 click('[data-action="insert-example"]');
 for(let i=0;i<4;i++)click('[data-action="example-next"]');
 click('#send-btn');
 check(document.querySelector('#example-guide').hidden,'Sending closes guide');
 const original=active().draft;
 check(preview().querySelector('.work-document').textContent===original,'Full current draft visible');
 const correction=active().messages.find(m=>m.kind==='correction'&&m.category==='Gramática');
 click('[data-action="accept"][data-id="'+correction.id+'"]');
 check(preview().querySelector('.work-document').textContent===original.replace('I am agree','I agree'),'Accept synchronizes current draft');
 click('[data-action="undo-correction"][data-id="'+correction.id+'"]');
 check(preview().querySelector('.work-document').textContent===original,'Undo synchronizes preview');
 click('[data-action="versions"]');click('[data-action="restore"]');click('[data-action="close-dialog"]');
 check(preview().querySelector('.work-document').textContent===active().draft,'Restored version synchronizes preview');
 const count=active().evidence.length;
 click('#work-panel summary');click('#work-panel summary');
 check(active().evidence.length===count,'Toggling material never records learning');
 click('[data-action="stage"][data-stage="2"]');
 check(!preview().querySelector('.work-document')&&!preview().textContent.includes(original),'Recall cannot reveal the previous draft');
 click('[data-action="reveal-support"]');
 check(preview().querySelector('.work-document').textContent===original,'Voluntary support restores preview');
 click('[data-action="new"]');send(TutorData.examples.vocab);
 check(preview().textContent.includes(active().word),'Word material reflects current session');
 click('[data-action="definition"]');
 click('[data-action="stage"][data-stage="2"]');
 check(!preview().querySelector('.work-document')&&!preview().querySelector('.context-word'),'Recall hides vocabulary material');
 click('[data-action="new"]');send('Quiero mejorar mi inglés');
 check(document.querySelector('#work-preview').hidden,'Unknown task does not invent material');
 check(document.documentElement.scrollWidth<=innerWidth,'No horizontal overflow');
 dump('STUDIO_PASS\n');
}catch(e){dump('STUDIO_FAIL '+e.message+' '+e.stack+'\n');}
'''
if __name__=='__main__':
 for width,height in [(1440,1000),(1024,900),(768,1024),(390,844),(320,740)]:
  log=capture(SCRIPT,f'/tmp/lingua-studio-{width}.png',width,height)
  lines=[l for l in log.splitlines() if 'STUDIO_' in l]
  print(width,'\n'.join(lines),flush=True)
  assert any('STUDIO_PASS' in l for l in lines),log[-2000:]
