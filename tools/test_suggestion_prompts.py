"""Suggested tutor actions appear as user prompts without claiming written evidence."""
from browser_capture import capture

SCRIPT=r'''
const $=q=>document.querySelector(q),click=q=>{const e=$(q);if(!e)throw Error('Missing '+q);e.click();};
const active=()=>{const s=Lingua.getState();return s.sessions.find(x=>x.id===s.active);};
const check=(ok,label)=>{if(!ok)throw Error(label);};
const send=t=>{const e=$('#chat-input');e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));click('#send-btn');};
const fresh=key=>{Lingua.reset();send(TutorData.examples[key]);};
const choose=selector=>{
 const before=active(),draft=$('#chat-input').value;
 click(selector);
 const after=active(),turns=after.messages.slice(before.messages.length);
 check(turns[0]?.kind==='user'&&turns[0].source==='suggestion'&&turns[0].text.trim(),'Suggestion appears as an explicit prompt: '+selector);
 check(turns.filter(m=>m.kind==='user').length===1,'Click records the prompt only once: '+selector);
 check(turns.slice(1).some(m=>m.kind!=='user'),'Tutor response follows the prompt: '+selector);
 check(after.evidence.length===before.evidence.length,'Click does not count as an original written attempt: '+selector);
 check($('#chat-input').value===draft,'Click preserves unsent text: '+selector);
 const bubble=$(`[data-message="${turns[0].id}"]`);
 check(!bubble.classList.contains('recall-hidden'),'Prompt remains visible during recall: '+selector);
 if(!matchMedia('(prefers-reduced-motion:reduce)').matches)check(bubble.getAnimations().some(a=>a.id==='sent-message'),'Suggested prompt uses the same sent-message animation');
};
try {
 for(const action of ['compare','model','write']){fresh('email');choose(`[data-action="${action}"]`);}
 fresh('review');choose('[data-action=review]');
 fresh('vocab');
 $('#chat-input').value='Mi consulta todavía sin enviar';$('#chat-input').dispatchEvent(new Event('input',{bubbles:true}));
 choose('[data-action=clue]');choose('[data-action=definition]');choose('[data-action=reading]');
 choose('[data-action=pick-word][data-word=productive]');
 choose('[data-action=recall]');choose('[data-action=reveal-support]');
 send('I want to be productive. Explica que quiero aprovechar mi tiempo.');choose('[data-action=transfer]');
 fresh('request');choose('[data-action=email-practice][data-topic=request]');
 choose('[data-action=stage][data-stage="0"]');
 fresh('ambiguous');click('[data-action=change-task]');choose('[data-action=assign][data-task=email]');
 fresh('review');const original=active().draft;
 choose('[data-action=accept]');check(active().draft!==original,'Accept still changes the selected fragment');
 choose('[data-action=reject]');
 fresh('email');const count=active().messages.length;
 $('#chat-input').value='Quiero escribir un correo a mi profesora';$('#chat-input').dispatchEvent(new Event('input',{bubbles:true}));
 click('[data-action=use-prompt]');
 check(active().messages.length===count,'Composer suggestion remains editable until Send');
 dump('SUGGESTION_PROMPTS_PASS\n');
}catch(e){dump('SUGGESTION_PROMPTS_FAIL '+e.message+' '+e.stack+'\n');}
'''

if __name__=='__main__':
 for reduced in (False,True):
  for width,height in [(1440,900),(390,844)]:
   log=capture(SCRIPT,f'/tmp/lingua-suggestion-prompts-{width}-{reduced}.png',width,height,reduced_motion=reduced)
   print(width,reduced,'\n'.join(line for line in log.splitlines() if 'SUGGESTION_PROMPTS_' in line),flush=True)
   assert 'SUGGESTION_PROMPTS_PASS' in log,log[-2500:]
