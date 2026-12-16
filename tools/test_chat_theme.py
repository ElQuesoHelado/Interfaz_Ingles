"""Verify theme switching retains drafts and all original scenarios work in both themes."""
from pathlib import Path
import subprocess
from browser_capture import capture

BASE = Path(__file__).resolve().parent.parent
SCRIPT = r'''
const $=q=>document.querySelector(q),click=q=>$(q).click();
const check=(ok,name)=>{if(!ok)throw Error(name);};
const keys=['email','subject','greeting','request','reason','closing','review','vocab','ambiguous'];
try {
 Lingua.reset();
 for(const theme of ['light','dark']) {
  if(document.documentElement.dataset.theme!==theme)click('#theme-toggle');
  check($('#theme-toggle').getAttribute('aria-pressed')===String(theme==='dark'),'Theme toggle state');
  check(localStorage.getItem('lingua-color-theme')===theme || theme==='light','Preference saved');
  const input=$('#chat-input');input.value='Mi mensaje todavía sin enviar';input.dispatchEvent(new Event('input',{bubbles:true}));
  const old=input.value;
  click('#theme-toggle');click('#theme-toggle');
  check(input.value===old,'Theme preserves unsent input');
  check(getComputedStyle(input).borderTopWidth==='0px','Unified chat surface');
  for(const key of keys) {
   click('.composer-tools [data-action="demo"]');
   check($('#workspace-dialog').open,'Scenario picker opens');
   check(document.querySelectorAll('[data-action="load-demo"]').length===keys.length,'All nine original scenarios');
   check($('[data-example-group="email"]')&&$('[data-example-group="vocab"]'),'Email and vocabulary groups preserved');
   click(`[data-action="load-demo"][data-example="${key}"]`);
   if(key==='review')for(let i=0;i<4;i++)click('#example-next');
   check(input.value===TutorData.examples[key],'Exact original scenario input: '+key);
   click('#send-btn');
   const st=Lingua.getState(),s=st.sessions.find(x=>x.id===st.active);
   check(s&&s.messages.some(m=>m.kind==='user'),'Scenario sends: '+key);
   check(s.messages.some(m=>m.kind!=='user'),'Scenario responds: '+key);
  }
  check(document.documentElement.scrollWidth<=innerWidth,'No horizontal overflow in '+theme);
  const btn=$('#theme-toggle'),r=btn.getBoundingClientRect();
  check(r.width>0&&r.right<=innerWidth,'Theme control visible');
 }
 dump('THEME_SCENARIOS_PASS\n');
} catch(e) { dump('THEME_SCENARIOS_FAIL '+e.message+' '+e.stack+'\n'); }
'''
if __name__=='__main__':
 assert (BASE/'js/tutor-data.js').read_bytes()==subprocess.run(['git','show','abd25ff:js/tutor-data.js'],cwd=BASE,capture_output=True,check=True).stdout, 'Incoming scenario data changed'
 for width,height in [(1440,1000),(768,1024),(390,844),(320,740)]:
  log=capture(SCRIPT,f'/tmp/lingua-theme-{width}.png',width,height)
  print(width,'\n'.join(l for l in log.splitlines() if 'THEME_SCENARIOS_' in l),flush=True)
  assert 'THEME_SCENARIOS_PASS' in log,log[-2500:]
