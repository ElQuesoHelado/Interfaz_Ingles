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

 type('Quiero escribir un correo a mi profesora');
 check($('#interpretation').textContent.includes('correo'),'Email context explained');
 check($('#composer-area').contains($('#prompt-assist')),'Suggestions grouped with prompt');
 check($('#prompt-assist').textContent.includes('Haz clic'),'Suggestion explains click action');
 click('[data-action="use-prompt"]');
 check(!Lingua.getState().sessions.length,'Adding suggestion never sends');
 click('#send-btn');
 check($('#chat-input').getBoundingClientRect().bottom<=innerHeight,'Composer stays visible after the first send');
 check($('#chat-messages').firstElementChild.getBoundingClientRect().top<$('#chat-messages .assistant').getBoundingClientRect().top,'Sent prompt precedes the response');
 if(innerWidth>=1100) {
  check($('#practice-context').getBoundingClientRect().left>=$('#conversation').getBoundingClientRect().right,'Task and material stay outside the chat column');
 } else {
  check(!$('#practice-context').open,'Small-screen material starts collapsed');
  const top=$('#composer-area').getBoundingClientRect().top;
  click('#context-toggle');
  check(Math.abs($('#composer-area').getBoundingClientRect().top-top)<1,'Opening context does not move the composer');
  click('#context-toggle');
 }
 const before=$('#composer-area').getBoundingClientRect();
 const first=$('#chat-messages').firstElementChild;
 send('Tengo otra pregunta sobre mi correo');
 const after=$('#composer-area').getBoundingClientRect();
 check(Math.abs(before.left-after.left)<1&&Math.abs(before.width-after.width)<1,'Next turn preserves the composer position and width');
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
 check($('#work-panel').open,'Vocabulary context starts expanded');
 check($('#work-preview-content mark').textContent==='dedicated','Current word highlighted inside its sentence');
 if(innerWidth>=1200) {
  const panel=$('#work-preview').getBoundingClientRect(),chat=$('#conversation').getBoundingClientRect();
  check(panel.left>=chat.right,'Vocabulary reference stays beside the conversation');
 }
 check(document.documentElement.scrollWidth<=innerWidth,'No horizontal overflow');
 dump('FOCUS_PASS\n');
} catch(e) { dump('FOCUS_FAIL '+e.message+' '+e.stack+'\n'); }
'''
if __name__=='__main__':
 for width,height in [(1440,1000),(1024,900),(768,1024),(390,844),(320,740)]:
  log=capture(SCRIPT,f'/tmp/lingua-focus-{width}.png',width,height)
  print(width,'\n'.join(l for l in log.splitlines() if 'FOCUS_' in l),flush=True)
  assert 'FOCUS_PASS' in log,log[-2500:]
