"""Capture both variants from the same prompts, without writing to v2."""
from pathlib import Path
import tempfile,shutil
import browser_capture as browser
BASE=Path(__file__).resolve().parent.parent
OUT=BASE/'docs/screenshots/comparacion-v5'
SCENES={
 'inicio': '',
 'revision': "send(TutorData.examples.review);window.scrollTo(0,0);",
 'vocabulario': "send(TutorData.examples.vocab);send('Creo que significa reservado para trabajar, porque habla de space y focus.');window.scrollTo(0,0);",
 'movil': ''
}
SETUP="Lingua.reset();const send=t=>{const e=document.querySelector('#chat-input');e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('#send-btn').click();};"
if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='ihc-comparar-') as tmp:
  old=Path(tmp);src=BASE.parent/'v2'
  shutil.copyfile(src/'index.html',old/'index.html')
  for folder in ['css','js','eyetracker']:(old/folder).symlink_to(src/folder,target_is_directory=True)
  for version,root in [('v2',old),('v5',BASE)]:
   browser.BASE=root
   for name,script in SCENES.items():
    width,height=(390,1100) if name=='movil' else (1440,2400 if name in ('revision','vocabulario') else 1000)
    log=browser.capture(SETUP+script,OUT/f'{version}-{name}.png',width,height)
    assert 'JavaScript error:' not in log,log[-1500:]
    print(version,name,flush=True)
