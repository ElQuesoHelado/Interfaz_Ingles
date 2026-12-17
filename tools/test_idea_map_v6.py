"""Check long labels, deep branches and navigation in sidebar and expanded map."""
from browser_capture import capture
SCRIPT=r'''
const $=q=>document.querySelector(q),click=q=>$(q).click();
const check=(ok,label)=>{if(!ok)throw Error(label);};
const send=text=>{const input=$('#chat-input');input.value=text;input.dispatchEvent(new Event('input',{bubbles:true}));click('#send-btn');};
const active=()=>{const st=Lingua.getState();return st.sessions.find(s=>s.id===st.active);};
try {
 Lingua.reset();send(TutorData.examples.email);
 $('#map-panel').open=true;
 for(let i=0;i<9;i++)send('Paso '+i+': Quiero comprender esta expresión del correo y explicar con mis propias palabras qué cambia en el tono.');
 const original=active(),root=original.journey.nodes[0].id;
 click(`#idea-tree [data-node="${root}"]`);
 send('Una alternativa desde el inicio para aprender a formular otra petición y revisar su significado.');
 const journey=active().journey,selected=journey.active;
 const tree=$('#idea-tree');
 check(tree.querySelectorAll('.idea-node').length===journey.nodes.length,'Every node preserved');
 for(const node of journey.nodes) {
  const item=tree.querySelector(`[data-node="${node.id}"]`).parentElement;
  const parent=item.parentElement.closest('.idea-step');
  check((parent?.querySelector(':scope>.idea-node').dataset.node || null)===node.parent,'Tree visually nests each continuation under its original parent');
 }
 check([...tree.querySelectorAll('.idea-children')].every(e=>getComputedStyle(e).backgroundImage!=='none'),'Branch connectors remain visible');
 check(tree.scrollWidth<=tree.clientWidth+1,'Tree fits sidebar without horizontal scrolling');
 for(const node of tree.querySelectorAll('.idea-node')) {
  const label=node.querySelector('.node-copy>span');
  check(label.scrollWidth<=label.clientWidth+1,'Long node label fits');
  check(node.title===label.textContent,'Compact step retains its complete label');
 }
 check(tree.textContent.includes('Rama 1 de 2')&&tree.textContent.includes('Rama 2 de 2'),'Both fork alternatives identified');
 check(tree.querySelectorAll('[aria-current=true]').length===1,'One current step');
 click('[data-action="expand-map"]');
 check($('#workspace-dialog').open&&$('#workspace-dialog').classList.contains('map-dialog'),'Expanded map opens');
 check($('.map-expanded').querySelectorAll('.idea-node').length===journey.nodes.length,'Expanded map includes every node');
 check(document.activeElement.dataset.node===selected,'Current step focused in expanded map');
 check($('#workspace-dialog').scrollWidth<=$('#workspace-dialog').clientWidth+1,'Expanded view fits');
 for(const label of $('.map-expanded').querySelectorAll('.node-copy>span')) check(label.scrollHeight<=label.clientHeight+1,'Expanded map shows full labels');
 click(`.map-expanded [data-node="${root}"]`);
 check(!$('#workspace-dialog').open&&active().journey.active===root,'Expanded map returns to selected context');
 check(active().journey.nodes.length===journey.nodes.length,'Returning keeps other branches');
 click(`#idea-tree [data-node="${selected}"]`);
 check(active().journey.active===selected,'Sidebar navigation still works');
 check(document.documentElement.scrollWidth<=innerWidth,'Page fits viewport');
 dump('MAP_PASS\n');
} catch(e){dump('MAP_FAIL '+e.message+' '+e.stack+'\n');}
'''
if __name__=='__main__':
 for width,height in [(1440,1000),(1024,900),(768,1024),(390,844),(320,740)]:
  log=capture(SCRIPT,f'/tmp/lingua-map-{width}.png',width,height)
  print(width,'\n'.join(line for line in log.splitlines() if 'MAP_' in line),flush=True)
  assert 'MAP_PASS' in log,log[-2500:]
