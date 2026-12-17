"""Check turn order, history stability and reduced motion for prepared scenarios."""
from browser_capture import capture

SCRIPT=r'''
const $=q=>document.querySelector(q),click=q=>$(q).click();
const send=t=>{const input=$('#chat-input');input.value=t;input.dispatchEvent(new Event('input',{bubbles:true}));click('#send-btn');};
const check=(ok,label)=>{if(!ok)throw Error(label);};
const entrances=el=>el.getAnimations().filter(a=>a.id==='sent-message'||a.id==='tutor-reply');
const finish=()=>document.getAnimations().forEach(a=>Number.isFinite(a.effect.getComputedTiming().endTime)?a.finish():a.cancel());
try {
 const reduced=matchMedia('(prefers-reduced-motion:reduce)').matches;
 for(const key of ['email','subject','greeting','request','reason','closing','review','vocab','ambiguous']) {
  Lingua.reset();send(TutorData.examples[key]);
  const turns=[...$('#chat-messages').children],user=turns[0];
  const replies=turns.slice(1).filter(el=>!['draft','language-attempt'].includes(el.dataset.kind));
  check(user.dataset.kind==='user'&&user.textContent.includes(TutorData.examples[key]),'Sent message appears before the replies: '+key);
  check(entrances(user).length===(reduced?0:1),'Sent message respects motion preference: '+key);
  if(!reduced) {
   const times=replies.map(el=>entrances(el)[0]?.effect.getTiming().delay);
   check(times.every(t=>t>=180),'Prepared replies follow the sent message: '+key+' '+JSON.stringify(replies.map((el,i)=>[el.dataset.kind,times[i],el.textContent.slice(0,70)])));
   check(times.every((t,i)=>i===0||t>times[i-1]),'Replies appear in sequence: '+key);
  } else check(!replies.some(el=>entrances(el).length||el.querySelector('.reply-word')),'Reduced motion shows full replies immediately: '+key);
  finish();
  send('Quiero seguir practicando con mis propias palabras.');
  check($('#chat-messages').firstElementChild===user,'Next turn retains the previous sent message: '+key);
  check(!entrances(user).length,'Previous sent message does not replay: '+key);
  click('[data-action=new]');click('[data-action=history]');click('[data-action=resume]');
  check(![...$('#chat-messages').children].some(el=>entrances(el).length),'History resumes without replay: '+key);
 }
 Lingua.reset();send(TutorData.examples.vocab);$('#map-panel').open=true;
 finish();
 window.scrollTo({top:0,behavior:'instant'});
 dump('REPLY_MOTION_PASS\n');
} catch(e) { dump('REPLY_MOTION_FAIL '+e.message+' '+e.stack+'\n'); }
'''

if __name__=='__main__':
 for reduced in (False,True):
  for width,height in [(1440,1000),(390,844)]:
   log=capture(SCRIPT,f'/tmp/lingua-reply-{width}-{reduced}.png',width,height,reduced_motion=reduced)
   lines=[line for line in log.splitlines() if 'REPLY_MOTION_' in line]
   print(width,'reduced='+str(reduced),'\n'.join(lines),flush=True)
   assert 'REPLY_MOTION_PASS' in log,log[-2500:]
