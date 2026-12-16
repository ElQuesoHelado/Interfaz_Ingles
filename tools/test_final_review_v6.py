"""Final review: real viewport geometry and complete task interactions in Firefox."""
from pathlib import Path
from tempfile import TemporaryDirectory
from browser_capture import capture

SCRIPT=r'''
const $=q=>document.querySelector(q),click=q=>{const e=$(q);if(!e)throw Error('Missing '+q);e.click();};
const type=t=>{$('#chat-input').value=t;$('#chat-input').dispatchEvent(new Event('input',{bubbles:true}));};
const send=t=>{type(t);click('#send-btn');};
const stage=i=>{if(!$('#learning-plan').open)click('#learning-plan summary');click('[data-action=stage][data-stage="'+i+'"]');if($('#learning-plan').open)click('#learning-plan summary');};
let checks=0;
const check=(ok,label)=>{if(!ok)throw Error(label);checks++;};
const active=()=>{const st=Lingua.getState();return st.sessions.find(s=>s.id===st.active);};
const visible=q=>{const e=$(q),r=e.getBoundingClientRect();return !e.hidden&&r.width>0&&r.top>=0&&r.bottom<=innerHeight+1&&r.left>=0&&r.right<=innerWidth+1;};
const hit=q=>{const e=$(q),r=e.getBoundingClientRect();return visible(q)&&e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));};
const cue=e=>e.getAnimations().find(a=>a.id==='context-cue');
const stable=label=>{
 check(visible('#chat-input'),label+' input in viewport');
 check(visible('#send-btn'),label+' send in viewport');
 check(visible('#task-navigation'),label+' task in viewport');
 check($('#conversation').clientHeight>=80,label+' readable exchange');
 check(document.documentElement.scrollWidth<=innerWidth,label+' no horizontal overflow');
 const e=$('#chat-input'),r=e.getBoundingClientRect();
 check(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e,label+' input not covered');
 const sr=$('#send-btn').getBoundingClientRect();
 check(document.elementFromPoint(sr.x+sr.width/2,sr.y+sr.height/2)?.closest('button')===$('#send-btn'),label+' send not covered');
 check($('#composer-area').getBoundingClientRect().bottom<=$('.app-footer').getBoundingClientRect().top+1,label+' composer and footer cannot overlap');
 check($('#conversation').getBoundingClientRect().bottom<=$('#composer-area').getBoundingClientRect().top+1,label+' response and prompt cannot overlap');
 check($('#task-context').textContent.trim(),label+' retained context');
};
try {
 check(innerWidth===EXPECTED_WIDTH,'Actual narrow viewport, not a cropped desktop');
 check(matchMedia('(prefers-reduced-motion: reduce)').matches===EXPECTED_REDUCED,'Actual motion preference');
 for(const theme of ['light','dark']){
  Lingua.reset();document.documentElement.dataset.theme=theme;
  check(visible('#chat-input'),'Home prompt visible '+theme);
  check(hit('.starter[data-task=email]')&&hit('.starter[data-task=vocab]'),'Both choices are clickable from the first screen');
  type('Mi correo sin enviar.');click('.starter[data-task=vocab]');
  check($('#chat-input').value==='Mi correo sin enviar.','Initial card keeps unsent text');
  type('Quiero escribir un correo a mi profesora');
  check(hit('#prompt-assist-toggle'),'Suggestion action visible');
  click('#prompt-assist-toggle');
  check($('#prompt-assist').textContent.includes('Haz clic'),'Explicit suggestion action');
  check(hit('[data-action=use-prompt]')&&hit('#send-btn'),'Suggestion and send both directly reachable');
  click('[data-action=use-prompt]');
  check(!Lingua.getState().sessions.length,'Suggestion never sends');
  click('#send-btn');stable('First email '+theme);
  check(Boolean(cue($('#chat-title')))===!EXPECTED_REDUCED,'Only the current title receives its entrance cue');
  check(!cue($('#composer-area'))&&!cue($('#conversation')),'Workspace regions are never animated');
  check([...document.querySelectorAll('#chat-messages .assistant .message-content')].every(e=>Boolean(cue(e))===!EXPECTED_REDUCED),'Only fresh responses can fade in');
  type('¿Qué significa dedicated?');check($('#interpretation').textContent.includes('Práctica actual:')&&$('#interpretation').textContent.includes('Cambiar tarea'),'Readback distinguishes current task from a different detected topic');type('');
  type('Es un correo para mi profesora');
  const composerTop=$('#composer-area').getBoundingClientRect().top;
  click('#prompt-assist-toggle');stable('Suggestion open '+theme);
  check(hit('[data-action=use-prompt]')&&hit('[data-action=dismiss-prompt]'),'Suggestion actions remain reachable in an active chat');
  check(Math.abs($('#composer-area').getBoundingClientRect().top-composerTop)<1,'Suggestion opens without moving the composer');
  click('#prompt-assist-toggle');type('');
  type('Mi intento propio de varias líneas.\nUna segunda línea con mi explicación.\nUna tercera línea para comprobar el espacio.');stable('Multiline input '+theme);type('');
  const first=$('#chat-messages').firstElementChild;
  click('[data-action=compare]');stable('Compare '+theme);
  click('#work-panel summary');stable('Expanded material '+theme);click('#work-panel summary');
  if(!$('#map-panel').open){click('#map-panel summary');stable('Expanded map '+theme);click('#map-panel summary');}
  check(first===$('#chat-messages').firstElementChild,'Existing turn DOM preserved');
  type('¿Qué significa dedicated en She is a dedicated teacher?');
  const oldCount=active().messages.length, ownQuery=$('#chat-input').value;
  click('#send-btn');
  check(active().messages.length===oldCount&&$('#chat-input').value===ownQuery,'Different-task question stays in the composer');
  click('#change-task-button');stable('Choose task '+theme);
  check(hit('#task-choice [data-task=vocab]'),'Task options remain accessible with send');
  click('#task-choice [data-task=vocab]');
  check(!$('#task-context').textContent.includes('A dedicated space')&&$('#chat-input').value===ownQuery,'Task switch keeps draft and avoids default example');
  click('#send-btn');stable('Unquoted context '+theme);
  check(active().context==='She is a dedicated teacher'&&$('#task-context').textContent.includes('teacher'),'Unquoted original sentence retained');
  check(!$('.word-detail'),'No prepared definition on the unquoted context');
  click('[data-action=new]');
  send(TutorData.examples.review);stable('Draft '+theme);
  const original=active().draft;
  const correction=active().messages.find(m=>m.kind==='correction'&&m.category==='Gramática');
  click('[data-action=accept][data-id="'+correction.id+'"]');stable('Accept '+theme);
  check(active().draft!==original,'Correction applies');
  click('[data-action=undo-correction][data-id="'+correction.id+'"]');
  check(active().draft===original,'Undo keeps draft');
  const material=$('#work-preview-content').firstElementChild;
  send('Una duda para retomar.');
  check(material===$('#work-preview-content').firstElementChild,'Unchanged material DOM retained');
  stage(2);stable('Recall '+theme);
  check(!$('#work-preview-content').textContent.includes(original),'Recall hides draft');
  check(!$('#task-context').textContent.includes(original),'Context cannot reveal recall answer');
  click('[data-action=reveal-support]');
  check($('#work-preview-content').textContent.includes(original),'Voluntary support restores draft');
  click('[data-action=new]');send(TutorData.examples.vocab);stable('Vocabulary '+theme);
  check($('#task-context').textContent.includes('dedicated'),'Word retained with context');
  click('[data-action=definition]');stable('Meaning '+theme);
  click('[data-action=reading]');click('[data-action=pick-word][data-word=productive]');stable('Other word '+theme);
  check($('#task-context').textContent.includes('productive')&&!$('#task-context').textContent.includes('dedicated'),'Context updates to selected word');
  check(Boolean(cue($('#task-context')))===!EXPECTED_REDUCED,'Word cue respects motion preference');
  send('Este texto distingue mi interpretación de una respuesta preparada.');
  stage(2);stable('Word recall '+theme);
  check(!$('#task-context').textContent.includes('productive'),'Recall does not leak word in persistent context');
  check(!$('#idea-tree').textContent.includes('distingue mi interpretación'),'Map masks the previous explanation');
  check([...$('#idea-tree').querySelectorAll('[data-action=visit-node]')].every(e=>e.disabled),'Map cannot reveal support by navigating backward');
  click('[data-action=reveal-support]');
  check($('#idea-tree').textContent.includes('distingue mi interpretación'),'Explicit support restores the original map labels');
  click('[data-action=new]');send('¿Qué significa dedicated en “She is a dedicated teacher”?');
  stage(1);
  check(!$('.word-detail'),'Prepared definition cannot replace meaning in a different sentence');
  check($('#task-context').textContent.includes('teacher'),'Own sentence remains the context');
  click('[data-action=new]');send('¿Qué significa serendipity?');stable('Unknown word '+theme);
  check(!$('#work-preview-content').textContent.includes('dedicated'),'Unknown query cannot invent dedicated context');
  send('Finding the book was pure serendipity.');
  check($('#task-context').textContent.includes('Finding the book'),'Follow-up fills the original context');
  send('What does stumble mean?');
  check(active().word==='stumble'&&!active().context,'An English query replaces the focus and asks for the sentence');
  send('I stumble when I rush.');
  check($('#task-context').textContent.includes('when I rush'),'The original sentence follows the new word');
  click('[data-action=new]');send(TutorData.examples.email);
  for(let i=0;i<12;i++)send('Nota '+i+': quiero contrastar mi intención y practicar mi propia expresión.');
  const log=$('#conversation');check(log.scrollHeight>log.clientHeight*3,'Long exchange scrolls internally');
  for(const top of [0,log.scrollHeight/2,log.scrollHeight]){log.scrollTop=top;stable('Long exchange '+theme);}
  click('#learning-plan summary');stable('Expanded route '+theme);
  click('#learning-plan summary');
  log.scrollTop=0;
  const heading=$('#chat-title'), before=heading.getBoundingClientRect().top;
  send('Otra nota mientras leo el primer mensaje.');
  check(log.scrollTop===0&&Math.abs(heading.getBoundingClientRect().top-before)<1,'New reply preserves earlier reading position and heading');
  check(hit('[data-action=latest-reply]'),'New reply offers a reachable jump control');
  click('[data-action=latest-reply]');
  check($('#new-reply-control').hidden&&document.activeElement.matches('article.assistant'),'Requested navigation focuses the reply');
  if(EXPECTED_REDUCED)check(log.scrollTop>0,'Jump is immediate with reduced motion');
 }
 dump('FINAL_REVIEW_PASS '+JSON.stringify({width:innerWidth,height:innerHeight,reducedMotion:EXPECTED_REDUCED,checks})+'\n');
}catch(error){dump('FINAL_REVIEW_FAIL '+error.message+' '+error.stack+'\n');}
'''

if __name__=='__main__':
 sizes=[(1920,1080),(1440,900),(1024,768),(768,1024),(390,844),(320,740),(360,640)]
 with TemporaryDirectory(prefix='lingua-final-review-') as directory:
  for reduced in (False,True):
   for width,height in sizes:
    script=SCRIPT.replace('EXPECTED_WIDTH',str(width)).replace('EXPECTED_REDUCED',str(reduced).lower())
    log=capture(script,Path(directory)/f'{width}-{height}.png',width,height,reduced_motion=reduced)
    lines=[line for line in log.splitlines() if 'FINAL_REVIEW_' in line]
    print(width,'\n'.join(lines),flush=True)
    assert any(line.startswith('FINAL_REVIEW_PASS ') for line in lines),log[-3000:]
