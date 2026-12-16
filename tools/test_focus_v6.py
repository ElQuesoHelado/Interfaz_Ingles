"""Check context, layout continuity and message identity in the v6 browser UI."""
from browser_capture import capture
SCRIPT = r'''
const check=(ok,name)=>{if(!ok)throw Error(name);};
const $=q=>document.querySelector(q);
const click=q=>$(q).click();
const type=text=>{$('#chat-input').value=text;$('#chat-input').dispatchEvent(new Event('input',{bubbles:true}));};
const send=text=>{type(text);click('#send-btn');};
try {
 Lingua.reset();
 const before=$('#composer-area').getBoundingClientRect();
 type('Quiero escribir un correo a mi profesora');
 check($('#interpretation').textContent.includes('correo'),'Email context explained');
 check($('#composer-area').contains($('#prompt-assist')),'Suggestions grouped with prompt');
 click('#prompt-assist-toggle');
 check($('#prompt-assist').textContent.includes('Haz clic'),'Suggestion explains click action');
 click('[data-action="use-prompt"]');
 check(!Lingua.getState().sessions.length,'Adding suggestion never sends');
 click('#send-btn');
 const after=$('#composer-area').getBoundingClientRect();
 check(Math.abs(before.left-after.left)<1&&Math.abs(before.width-after.width)<1,'Input keeps same horizontal position and width');
 const first=$('#chat-messages').firstElementChild;
 send('Tengo otra pregunta sobre mi correo');
 check(first===$('#chat-messages').firstElementChild,'Existing message DOM survives next response');
 check(first.textContent.includes('Tu mensaje · enviado'),'Sent prompt identified');
 check($('.assistant-label').textContent.includes('ejemplo preparado'),'Mock source identified');
 const state=Lingua.getState(),s=state.sessions.find(x=>x.id===state.active);
 check(s.messages.filter(m=>m.kind==='user').length===2,'Both turns preserved');
 send(TutorData.examples.review);
 const old=$('#chat-messages').firstElementChild;
 const button=$('[data-action="accept"]');button.focus();button.click();
 check(document.activeElement===$('#chat-input'),'Focus returns without rebuilding old messages');
 check(old===$('#chat-messages').firstElementChild,'Correction preserves previous turns');
 click('[data-action="new"]');
 send(TutorData.examples.vocab);
 type('Quiero una pista sobre la palabra');
 check($('#interpretation').textContent.includes('Palabra actual:'),'Vocabulary focus retained');
 check($('#work-preview-content').textContent.includes('dedicated'),'Word and context available');
 check(document.documentElement.scrollWidth<=innerWidth,'No horizontal overflow');
 dump('FOCUS_PASS\n');
} catch(e) { dump('FOCUS_FAIL '+e.stack+'\n'); }
'''
if __name__=='__main__':
 for width,height in [(1440,1000),(1024,900),(768,1024),(390,844),(320,740)]:
  log=capture(SCRIPT,f'/tmp/lingua-focus-{width}.png',width,height)
  print(width,'\n'.join(l for l in log.splitlines() if 'FOCUS_' in l),flush=True)
  assert 'FOCUS_PASS' in log,log[-2500:]
