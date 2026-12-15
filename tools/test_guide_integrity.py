"""Verifica catálogo, evidencias y selectores de la app cargada, sin código histórico."""
from pathlib import Path
import re,json,tempfile,html as html_lib
from collections import Counter
from build_guides import BASE,get_rows,AUTHORS
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from browser_capture import capture

def static_checks():
    md=(BASE/'GUIA_PRINCIPIOS_IHC.md').read_text()
    html=(BASE/'GUIA_PRINCIPIOS_IHC.html').read_text()
    rows=get_rows()
    expected={f'C{c}.{i}' for c,n in enumerate([3,8,9,7,10,12,11,11],1) for i in range(1,n+1)}
    assert {r['id'] for r in rows}==expected
    assert len(re.findall(r'^#### C[1-8]\.\d+ ',md,re.M))==71
    assert all(f'id="{code}"' in html for code in expected)
    assert Counter(r['baseline'] for r in rows)=={'Cumple':44,'No cumple':27}
    assert all(r['condition'] in md and html_lib.escape(r['condition']) in html for r in rows)
    assert 'Localización:' not in md and '<code>' not in html
    assert AUTHORS in md and html_lib.escape(AUTHORS) in html
    assert (BASE/'guia.html').read_text()==html
    for rel in re.findall(r'\]\((docs/screenshots/[^)]+)\)',md):
        assert (BASE/rel).is_file(),rel
    for rel in re.findall(r'(?:src|href)="((?:js|css)/[^\"]+)"',(BASE/'index.html').read_text()):
        assert (BASE/rel).is_file(),rel
    with ZipFile(BASE/'GUIA_PRINCIPIOS_IHC.docx') as z:
        styles=ET.fromstring(z.read('word/styles.xml'))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        assert all(e.attrib['{'+ns['w']+'}val']=='22' for e in styles.findall('.//w:sz',ns))
        assert all(e.attrib['{'+ns['w']+'}ascii']=='Times New Roman' for e in styles.findall('.//w:rFonts',ns))
        assert len(z.namelist())>10
    manifest=json.loads((BASE/'docs/screenshots/principios-v5/manifest.json').read_text())
    assert all(m['excludes']=='Mirada' for m in manifest.values())
    assert all(not any(x in r['selector'].lower() for x in ('mirada','heatmap','gaze')) for r in rows)
    assert len(rows)==71 and all(len(r['reason'].split())<=40 for r in rows)
    print('71 condiciones de la matriz presentes; clasificación original 44/27 conservada; autoría y referencias verificadas.',flush=True)
    return rows

def browser_checks(rows):
    selectors=sorted({r['selector'] for r in rows})
    script='(async()=>{const selectors='+json.dumps(selectors)+';'+r'''
const seen=new Set();
const scan=()=>selectors.forEach(s=>{if(document.querySelector(s))seen.add(s);});
const click=q=>{const e=document.querySelector(q);if(!e)throw Error(q);e.click();scan();};
const send=t=>{const e=document.querySelector('#chat-input');e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));scan();click('#send-btn');};
try{
 Lingua.reset();scan();click('[data-action=insert-example]');scan();click('[data-action=new]');
 click('[data-action="demo"]');scan();click('[data-action="close-dialog"]');
 send(TutorData.examples.email);click('[data-action="change-task"]');scan();click('[data-action="change-task"]');click('[data-action="compare"]');click('[data-action="new"]');
 send(TutorData.examples.review);
 click('[data-action="accept"]');
 click('[data-action="undo-correction"]');
 click('[data-action="notebook"]');click('[data-action="finish"]');scan();
 click('[data-action="stage"][data-stage="2"]');
 scan();
 click('[data-action="new"]');send(TutorData.examples.subject);scan();
 click('[data-action="new"]');send(TutorData.examples.vocab);
 send('Reservado para una función, por la pista space.');scan();
 click('[data-action="save-word"]');click('[data-action="reading"]');
 click('[data-action="history"]');click('[data-action="close-dialog"]');
 window.fetch=async()=>({ok:false,json:async()=>({error:'Tutor sin conexión'})});
 document.querySelector('#tutor-mode').value='local';document.querySelector('#tutor-mode').dispatchEvent(new Event('change'));
 send('Necesito ayuda con un correo');for(let i=0;i<15;i++)await Promise.resolve();scan();
 const missing=selectors.filter(s=>!seen.has(s));
 if(missing.length)throw Error('Selectores sin evidencia: '+missing.join(', '));
 for(const el of document.querySelectorAll('[aria-controls]'))for(const target of el.getAttribute('aria-controls').split(' '))if(!document.getElementById(target))throw Error('aria-controls inexistente: '+target);
 dump('LINGUA_GUIDE_PASS '+seen.size+' selectores reales\n');
}catch(e){dump('LINGUA_GUIDE_FAIL '+e.message+' '+e.stack+'\n');}
})();
'''
    log=capture(script,Path(tempfile.gettempdir())/'lingua-guide-check.png')
    lines=[l for l in log.splitlines() if 'LINGUA_GUIDE_' in l]
    print('\n'.join(lines),flush=True)
    assert any('LINGUA_GUIDE_PASS' in l for l in lines),log[-3000:]

if __name__=='__main__':browser_checks(static_checks())
