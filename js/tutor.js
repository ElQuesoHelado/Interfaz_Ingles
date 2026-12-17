(() => {
  'use strict';
  const D = window.TutorData;
  const $ = (q) => document.querySelector(q);
  const esc = (v = '') => String(v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const normalize = (t) => t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const id = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2));
  const KEY = 'lingua-tutor-v1';
  const clone = v => JSON.parse(JSON.stringify(v));
  let state = {version:1, sessions:[], active:null};
  let chosenTask = null, dismissed = '', promptUndo = null, panel = '', returnFocus = null;
  const input = $('#chat-input');
  let exampleStep = null;
  const exampleLines = D.examples.review.split('\n');
  const exampleParts = [
    {title:'Contexto',text:exampleLines[0],help:'Primero indica qué necesitas y a quién va dirigido el correo. Puedes editarlo antes de añadir el saludo.'},
    {title:'Saludo',text:exampleLines[1],help:'Lee el saludo dirigido a la profesora. La petición se añadirá cuando tú continúes.'},
    {title:'Petición',text:exampleLines[2],help:'Esta petición es directa. Después de enviar podrás compararla con una formulación más cortés.'},
    {title:'Otra frase para revisar',text:exampleLines[3],help:'Esta frase contiene una construcción que la demo permite revisar. Puedes leerla o editarla antes de seguir.'},
    {title:'Cierre y firma',text:exampleLines.slice(4).join('\n'),help:'El correo está preparado. Puedes editarlo y pulsar Enviar cuando quieras; después revisa cada propuesta a tu ritmo.'},
  ];
  function closeExampleGuide() {exampleStep=null;$('#example-guide').hidden=true;}
  function renderExampleGuide() {
    const part=exampleParts[exampleStep];
    $('#example-guide').hidden=false;
    $('#example-step').textContent=`Paso ${exampleStep+1} de ${exampleParts.length} · ${part.title}`;
    $('#example-explanation').textContent=part.help;
    $('#example-next').hidden=exampleStep===exampleParts.length-1;
    $('#example-next').textContent=exampleParts[exampleStep+1] ? `Añadir: ${exampleParts[exampleStep+1].title.toLowerCase()}` : 'Siguiente parte';
    $('#example-guide').scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'});
  }
  function startExampleGuide() {
    if(input.value.trim()){notice('Conservé tu mensaje. Usa un campo vacío para preparar el ejemplo paso a paso.');input.focus();return;}
    chosenTask=null;dismissed='';promptUndo=null;exampleStep=0;
    setInput(exampleParts[0].text,true);renderExampleGuide();
  }
  function nextExamplePart() {
    if(exampleStep===null || exampleStep>=exampleParts.length-1)return;
    if(!input.value.trim()){closeExampleGuide();return;}
    const next=input.value.replace(/\s+$/,'')+'\n'+exampleParts[exampleStep+1].text;
    if(next.length>input.maxLength){notice('El mensaje llegó al límite. Puedes editarlo antes de añadir otra parte.');return;}
    exampleStep++;setInput(next,true);renderExampleGuide();
  }
  const requests = new Set();
  let liveMode = false;
  $('#tutor-mode').value = liveMode ? 'local' : 'examples';
  $('#tutor-mode').addEventListener('change', () => {
    liveMode = $('#tutor-mode').value === 'local';
    $('#tutor-status').textContent = liveMode ? 'Qwen3 local · comprobando conexión…' : 'Modo mockeado · respuestas inmediatas';
    if (liveMode) checkModel(true);
  });
  async function checkModel(prepare = false) {
    if (!liveMode) return;
    try {
      const response = await fetch('/api/health', {signal:AbortSignal.timeout(5000)});
      if (!response.ok) throw Error();
      const health = await response.json();
      if (!liveMode) return;
      if (!health.ready && prepare && ['idle','error','ready'].includes(health.state)) {
        const setup = await fetch('/api/model/prepare', {method:'POST',headers:{'Content-Type':'application/json'},body:'{}',signal:AbortSignal.timeout(5000)});
        if(!setup.ok) throw Error();
        const progress=await setup.json();
        if(liveMode) $('#tutor-status').textContent=progress.detail;
        if(liveMode) setTimeout(checkModel,5000);
        return;
      }
      if (liveMode) $('#tutor-status').textContent = health.ready ? 'Qwen3 1.7B local · listo' : health.detail;
      if (!health.ready && health.state !== 'error') setTimeout(checkModel, 5000);
    } catch {
      if (liveMode) $('#tutor-status').textContent = 'Qwen3 sin conexión · inicia python3 start.py';
    }
  }
  async function askTutor(s, history, context, existing = null) {
    if (requests.has(s.id)) return;
    requests.add(s.id);
    const reply = existing || message(s, 'llm', '', {status:'pending'});
    reply.status = 'pending'; reply.text = '';
    reply.request = {history, context};
    rememberNode(s);
    render();
    try {
      const response = await fetch('/api/chat', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({messages:history, context}), signal:AbortSignal.timeout(250000)
      });
      const answer = await response.json().catch(() => ({}));
      if (!response.ok || !answer.text) throw Error(answer.error || 'Inicia python3 start.py para conectar el tutor local.');
      reply.text = answer.text; reply.status = 'done'; delete reply.request;
    } catch (error) {
      reply.status = 'error';
      reply.text = error.name === 'TimeoutError' ? 'El modelo tardó demasiado. Puedes volver a intentar.' : error.message;
    } finally {
      requests.delete(s.id);
      // Keep an answer attached to the node where it was requested, even if
      // the user browsed to another branch while waiting.
      for(const node of ensureJourney(s).nodes) {
        const index=node.snapshot?.messages?.findIndex(m=>m.id===reply.id) ?? -1;
        if(index>=0)node.snapshot.messages[index]=clone(reply);
      }
      const index=s.messages.findIndex(m=>m.id===reply.id);
      if(index>=0){s.messages[index]=clone(reply);rememberNode(s);}
      save(); if (current()?.id === s.id) render();
    }
  }
  function llmHistory(s) {
    return s.messages.filter(m => m.kind !== 'llm' || m.status === 'done').map(m => {
      const box = document.createElement('div'); box.innerHTML = content(s,m);
      return {role:m.kind === 'user' ? 'user' : 'assistant', content:(m.text || box.textContent).slice(0,12000)};
    }).filter(m => m.content).slice(-12);
  }
  function liveSend(text) {
    let s = current();
    if (s && requests.has(s.id)) {notice('El tutor sigue respondiendo. Conservé tu mensaje sin enviar.');return;}
    const inferred = detect(text), task = chosenTask || (inferred === 'ambiguous' ? 'general' : inferred);
    if (!s) s = session(task, text);
    else rememberNode(s);
    if (s.task === 'general' && task !== 'general') s.task = task;
    const topic=lessonQuery(text);
    if(topic) s.emailTopic=topic;
    const pending = s.pending;
    const context = {task:s.task, stage:s.stage, topic:s.emailTopic, word:s.word, sentence:s.context, draft:s.draft, recall:s.recall, pending:pending?.type};
    if (pending) {
      evidence(s, pending.type === 'recall' ? 'Intento de recuperación' : pending.type === 'transfer' ? 'Producción en otra situación' : 'Producción propia', text);
      s.pending = null;
      if (pending.type === 'draft') saveDraft(s,text);
    } else evidence(s,'Consulta al tutor local',text);
    message(s,'user',text);
    chosenTask=null;dismissed='';promptUndo=null;s.inputDraft='';input.value='';sizeInput();notice('');s.closed=false;
    const history = llmHistory(s);
    addNode(s,text); render();
    void askTutor(s, history, context);
  }
  function current() { return state.sessions.find(s => s.id === state.active); }
  // Each node keeps the UI context of its path; returning never deletes descendants.
  function snapshot(s) { const {journey, ...context} = s; return clone(context); }
  function ensureJourney(s) {
    if (!s.journey?.nodes?.length) {
      const node = {id:id(),parent:null,label:s.title,snapshot:snapshot(s)};
      s.journey = {active:node.id,nodes:[node]};
    }
    return s.journey;
  }
  function rememberNode(s) {
    const journey=ensureJourney(s);
    journey.nodes.find(n=>n.id===journey.active).snapshot=snapshot(s);
  }
  function addNode(s,label) {
    if(!s.journey){ensureJourney(s);return;}
    const node={id:id(),parent:s.journey.active,label:label.slice(0,100),snapshot:snapshot(s)};
    s.journey.nodes.push(node);s.journey.active=node.id;
  }
  function visitNode(nodeId) {
    const s=current();if(!s)return;
    const journey=ensureJourney(s),node=journey.nodes.find(n=>n.id===nodeId);if(!node)return;
    closeExampleGuide();persistInput();rememberNode(s);
    Object.keys(s).filter(k=>k!=='journey').forEach(k=>delete s[k]);
    Object.assign(s,clone(node.snapshot));journey.active=node.id;
    chosenTask=null;dismissed='';promptUndo=null;input.value=s.inputDraft||'';
    $('#task-choice').hidden=true;
    notice('Retomaste este paso. Al continuar crearás un camino desde aquí; las otras ramas se conservan.');
    afterAction(false);sizeInput();
    $('#conversation').scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'});
  }
  function renderMap() {
    const s=current();$('#knowledge-map').hidden=!s;if(!s)return;
    const journey=ensureJourney(s),active=journey.nodes.find(n=>n.id===journey.active);
    const path=new Set();let ancestor=active;
    const lookup=new Map(journey.nodes.map(n=>[n.id,n]));
    while(ancestor){path.add(ancestor.id);ancestor=lookup.get(ancestor.parent);}
    const children=new Map();
    journey.nodes.forEach(n=>{if(!children.has(n.parent))children.set(n.parent,[]);children.get(n.parent).push(n);});
    const rows=[],pending=[{node:journey.nodes[0],depth:0}];
    while(pending.length){const entry=pending.pop();rows.push(entry);const next=children.get(entry.node.id)||[];for(let i=next.length-1;i>=0;i--)pending.push({node:next[i],depth:entry.depth+1});}
    const order=new Map(rows.map(({node},index)=>[node.id,index+1]));
    const renderBranch = (node, depth=0) => {
      const selected=node.id===active.id, siblings=children.get(node.parent)||[];
      const branch=node.parent && siblings.length>1 ? `Rama ${siblings.indexOf(node)+1} de ${siblings.length} · ` : '';
      const origin=node.parent ? `${branch}Desde el paso ${order.get(node.parent)}` : 'Punto de partida';
      const next=children.get(node.id)||[];
      return `<li class="idea-step ${node.parent?'has-parent':''}" data-depth="${depth}"><button class="idea-node ${path.has(node.id)?'on-path':''}" data-action="visit-node" data-node="${esc(node.id)}" ${selected?'aria-current="true"':''} title="${esc(node.label)}"><span class="node-dot" aria-hidden="true"></span><span class="node-copy"><small>${selected?'Estás aquí · ':''}Paso ${order.get(node.id)}</small><span>${esc(node.label)}</span><small class="branch-origin">${origin}</small></span></button>${next.length?`<ol class="idea-children" style="--tree-indent:${depth<3?10:0}px;--expanded-indent:${depth<7?18:0}px">${next.map(child=>renderBranch(child,depth+1)).join('')}</ol>`:''}</li>`;
    };
    $('#idea-tree').innerHTML=`<ol class="idea-list">${renderBranch(journey.nodes[0])}</ol>`;
    const forks=journey.nodes.filter(n=>(children.get(n.id)||[]).length>1).length;
    $('#map-count').textContent=`${journey.nodes.length} ${journey.nodes.length===1?'paso':'pasos'} · ${forks} ${forks===1?'bifurcación':'bifurcaciones'}`;
    scrollMapActive();
    $('#previous-node').disabled=!active.parent;
    $('#current-node-label').textContent=active.parent?'Continúa o explora otra posibilidad':'Tu punto de partida';
  }
  function scrollMapActive() {
    const tree=$('#idea-tree'),node=tree.querySelector('[aria-current="true"]');
    if(!node || !tree.clientHeight) return;
    const area=tree.getBoundingClientRect(),rect=node.getBoundingClientRect();
    if(rect.top<area.top || rect.bottom>area.bottom)
      tree.scrollTop+=rect.top-area.top-Math.max(0,(tree.clientHeight-rect.height)/2);
    tree.scrollLeft=0;
  }
  function expandMap() {
    if(!current())return;
    openDialog('Mapa de ideas',`<p class="small">${esc($('#map-count').textContent)}. Cada paso indica de dónde viene. Elige uno para retomar su contexto; las otras ramas se conservan.</p><nav class="map-expanded" aria-label="Todos los pasos y ramas">${$('#idea-tree').innerHTML}</nav>`,'idea-map');
    const selected=$('#dialog-content [aria-current="true"]');
    if(selected){selected.focus({preventScroll:true});selected.scrollIntoView({block:'nearest',behavior:'instant'});}
  }
  function warnStorage() { const el = $('#storage-status'); el.hidden = false; el.textContent = 'El navegador no permite guardar esta práctica. Puedes continuar y descargar tus notas desde Mi aprendizaje.'; }
  function load() {
    try {
      const parsed = JSON.parse(localStorage.getItem(KEY));
      if (parsed && parsed.version === 1 && Array.isArray(parsed.sessions) && parsed.sessions.every(s => s && typeof s.id === 'string' && s.task in D.tasks && Array.isArray(s.messages) && Array.isArray(s.evidence) && Array.isArray(s.versions) && Array.isArray(s.words) && typeof s.draft === 'string')) state = parsed;
    } catch (_) { warnStorage(); }
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (_) { warnStorage(); } }
  function session(task, title) {
    const s = {id:id(),task,title:title.slice(0,70),created:new Date().toISOString(),messages:[],evidence:[],words:[],versions:[],draft:'',inputDraft:'',stage:0,pending:null,word:'dedicated',context:'',recall:false,recallStart:0,helpUsed:false,closed:false,promptUses:0,promptDismisses:0,stageEvidence:[]};
    state.sessions.push(s); state.active = s.id; return s;
  }
  function message(s, kind, text = '', extra = {}) { const m = {id:id(),kind,text,...extra}; s.messages.push(m); return m; }
  function evidence(s, kind, text) { s.evidence.push({kind,text,date:new Date().toISOString(),stage:s.stage,help:s.helpUsed,topic:s.task==='email'?s.emailTopic:null}); if (!s.stageEvidence.includes(s.stage)) s.stageEvidence.push(s.stage); }
  function emailTopic(text) {
    const t=normalize(text);
    if (/\basunto\b|\bsubject\b|request for|question about/.test(t)) return 'subject';
    if (/salud[oa]|\bdear\b|\bhi\b|tratamiento/.test(t)) return 'greeting';
    if (/\bbecause\b|finalidad|motivo|conector|\brazon\b|to review/.test(t)) return 'reason';
    if (/despedida|\bcierre\b|best regards|\bthanks\b/.test(t)) return 'closing';
    if (/\bcan\b|\bcould\b|\buntil\b|peticion|solicitud|estructura|prorroga/.test(t)) return 'request';
    return null;
  }
  function lessonQuery(text) {
    return /^[¿\s]*(?:(?:quiero|puedes|podrias|me gustaria)\b.*\b(?:aprender|practicar|comprender|entender|compar\w*|explic\w*)\b|(?:compara|explica|ayudame|como|que significa|que diferencia)\b)/.test(normalize(text)) ? emailTopic(text) : null;
  }
  function pastedEmail(text) {
    const greeting=/^[ \t]*(?:Dear|Hi|Hello)\b[^\r\n]*\r?\n/im.exec(text);
    if(!greeting || !text.slice(greeting.index+greeting[0].length).trim())return null;
    const subject=/^[ \t]*(?:Subject|Asunto):[^\r\n]*/im.exec(text.slice(0,greeting.index));
    return text.slice(subject?subject.index:greeting.index).trim();
  }
  function detect(text) {
    const t = normalize(text);
    if(pastedEmail(text)&& !/que significa|que quiere decir|meaning of|acepcion|vocabulario/.test(t))return 'email';
    const email = Boolean(lessonQuery(text)) || /\b(correo|email|e-mail|mail|saludo|despedida|prorroga|peticion)\b|dear\s|best regards|kind regards/.test(t);
    const vocab = /\b(vocabulario|palabra|acepcion|signific\w*|word|meaning|dedicated|productive|deadline)\b|que quiere decir/.test(t);
    if (email && vocab) {
      if (lessonQuery(text)) return 'email';
      if (/que significa|que quiere decir|meaning of|acepcion|vocabulario/.test(t)) return 'vocab';
      if (/redact|revisa|escribir|correo a|tono de/.test(t)) return 'email';
      return 'ambiguous';
    }
    return email ? 'email' : vocab ? 'vocab' : 'general';
  }
  function suggest(text, task) {
    const t = normalize(text);
    if (text.trim().length < 7 || pastedEmail(text) || /\nDear |^Dear /i.test(text)) return null;
    if (task === 'email') {
      const topic=emailTopic(text), lesson=D.emailLessons[topic];
      if (lesson && !/con mis palabras|significado y|patron y|patron e/.test(t)) {
        const adds={
          subject:'Compara request for y question about; quiero explicar su significado con mis palabras y adaptar un asunto a mi intención.',
          greeting:'Compara Dear y Hi con ejemplos según la relación; quiero explicar su significado y elegir sin inventar un tratamiento.',
          request:'Compara can y could; explícame el patrón y quién pide qué para producir una petición con mis palabras.',
          reason:'Compara because + oración y to + verbo; quiero explicar con mis palabras la diferencia entre razón y finalidad.',
          closing:'Compara Best regards y Thanks; quiero explicar con mis palabras su función y cuándo usar cada cierre.'
        };
        return {key:`learn-${topic}`,add:adds[topic],why:'Comprender la expresión y probar una variante permite practicar inglés en esta situación.'};
      }
      if (!/profesor|teacher|amig|companer|jefe|destinatario|professor|colega|universidad/.test(t)) return {key:'recipient', add:'Ayúdame a comparar cómo cambiaría la petición según la confianza con el destinatario.', why:'El destinatario ayuda a elegir el saludo y la cortesía (correo 1.2 y 2).'};
      if (!/compar|explic|por que|diferencia/.test(t)) return {key:'tone', add:'Compara dos formas de pedir lo mismo y explícame qué cambia en el tono; quiero elegir mi propia expresión.', why:'Comparar la misma intención permite comprender el registro antes de redactar (correo 2.1–2.3).'};
      if (!/conserv|sin (cambiar|reescribir)|solo|unicamente/.test(t)) return {key:'preserve', add:'Si propongo un borrador, sugiere cambios solo en la frase que revisemos y conserva el resto.', why:'La revisión localizada permite comprobar cada cambio sin perder tu intención (correo 5).'};
    }
    if (task === 'vocab') {
      if (!/[“"'«:]/.test(text) && !/en esta frase|en la oracion|contexto/.test(t)) return {key:'context', add:'Quiero ver cómo cambia su significado en una oración. Si falta contexto, pídemelo antes de elegir una acepción.', why:'Una palabra puede tener varias acepciones; la oración ayuda a elegir (vocabulario 2 y 3).'};
      if (!/infer|hipotes|antes|deduc|pista/.test(t)) return {key:'infer', add:'Primero dame una pista del contexto para que intente inferir el significado; después lo contrastamos.', why:'Una hipótesis propia permite contrastar y ajustar lo que entiendes (vocabulario 2.3–3.4).'};
      if (!/propia|reutil|otro contexto|recuper|sin definicion/.test(t)) return {key:'reuse', add:'Después quiero usar la palabra en una oración propia y probarla en otra situación.', why:'Usar y recuperar una expresión va más allá de recordar su traducción (vocabulario 6 y 7).'};
    }
    return null;
  }
  function btn(action, label, attrs = '', primary = false) { return `<button data-action="${action}" ${attrs} class="${primary ? 'primary' : ''}">${label}</button>`; }
  function actions(items) { return `<div class="actions">${items.join('')}</div>`; }
  function textBlock(t) { return `<p>${esc(t).replace(/\n/g,'<br>')}</p>`; }
  function introActions(task) {
    return task === 'email' ? actions([btn('compare','Comparar dos peticiones','',true),btn('write','Probar mi propia frase'),btn('model','Ver un modelo')])+lessonChoices() : actions([btn('clue','Dame una pista','',true),btn('definition','Ver significado ahora'),btn('reading','Ver otra lectura')]);
  }
  function lessonChoices() {
    return `<details class="rule language-options"><summary>Explorar expresiones del inglés</summary><p>Elige lo que quieres comprender o pregúntalo en el chat. Puedes practicar una sola expresión.</p>${actions(Object.entries(D.emailLessons).map(([key,lesson])=>btn('email-lesson',lesson.label,`data-topic="${key}"`)))}</details>`;
  }
  function languageLesson(m) {
    const lesson=D.emailLessons[m.topic];
    if(!lesson)return textBlock('Este apoyo ya no está disponible. Puedes elegir otra expresión.');
    return `<section class="card language-lesson" data-topic="${m.topic}"><p class="eyebrow">Inglés en una situación de práctica</p><h2>${esc(lesson.title)}</h2><p>${esc(lesson.intro)}</p><div class="comparison">${lesson.examples.map(([example,meaning])=>`<div><blockquote lang="en">${esc(example)}</blockquote><p>${esc(meaning)}</p></div>`).join('')}</div><details class="rule"><summary>Relacionar significado y estructura</summary><p>${esc(lesson.pattern)}</p></details><p>${esc(lesson.prompt)}</p>${actions([btn('email-practice','Probar con mis palabras',`data-topic="${m.topic}"`,true),btn('recall','Intentar sin ejemplos',`data-topic="${m.topic}"`),btn('model','Ver en un correo'),...(m.topic==='request'?[btn('compare','Comparar dos peticiones')]:[])])}</section>${lessonChoices()}`;
  }
  function correction(s,m) {
    const accepted = m.status === 'accepted', decided = m.status && m.status !== 'pending';
    if(m.status==='outdated') return `<section class="card correction-card"><span class="badge">Propuesta de una versión anterior</span><div class="diff-line"><small>Fragmento revisado entonces</small><p lang="en">${esc(m.before)}</p></div><p class="small">Recuperaste otro borrador. Puedes solicitar una nueva revisión de la versión actual.</p>${actions([btn('review','Revisar versión actual'),btn('versions','Ver versiones')])}</section>`;
    return `<section class="card correction-card" aria-label="Propuesta de revisión"><span class="badge ${m.category === 'Gramática' ? 'grammar' : 'tone'}">${m.category === 'Gramática' ? '△ ' : ''}${esc(m.category)}</span><h2 style="margin-top:12px">${m.category === 'Gramática' ? 'Revisemos esta estructura' : 'Una alternativa de cortesía'}</h2><div class="diff-line"><small>Tu frase</small><p lang="en">${esc(m.before)}</p></div><div class="diff-line proposal"><small>Propuesta · tú decides</small><p lang="en">${esc(m.after)}</p></div><details class="rule"><summary>Por qué se propone este cambio</summary><p>${esc(m.reason)}</p></details><p class="inline-help" style="margin-top:12px">Solo se modifica este fragmento. El resto del correo se conserva.</p>${decided ? `<p class="note">${accepted ? 'Sugerencia aplicada' : 'Conservaste tu frase'} · puedes revisar las versiones.</p>${actions([btn('undo-correction','Deshacer decisión',`data-id="${m.id}"`),btn('justify','Explicar mi decisión','data-stage="1"')])}` : actions([btn('accept','Usar esta sugerencia',`data-id="${m.id}"`,true),btn('reject','Conservar mi frase',`data-id="${m.id}"`),btn('justify','Explicar antes de decidir','data-stage="1"')])}</section>`;
  }
  function wordCard(s, m) {
    const w = D.words[m.word];
    return `<section class="card word-detail"><p class="eyebrow">${esc(w.word)} · en esta oración</p><blockquote class="doc-text" lang="en">${esc(m.context || w.context)}</blockquote>${m.hypothesis ? `<div class="diff-line"><small>Tu interpretación inicial</small><p>${esc(m.hypothesis)}</p></div>` : ''}<div class="diff-line proposal"><small>Acepción del ejemplo</small><p>${esc(w.meaning)}</p></div><details class="rule"><summary>Contrastar acepciones, patrón y ejemplos</summary><p>${esc(w.other)}</p><p lang="en">${esc(w.example)}</p><p>${esc(w.pattern)}</p><p>${esc(w.register)}</p><p class="small">Ficha didáctica de la demo. Contrasta con un diccionario si la usas fuera de este ejemplo.</p></details>${actions([btn('vocab-explain','Explicar con mis palabras','',true),btn('save-word',s.words.includes(w.word)?'Quitar del repaso':'Guardar palabra',`data-word="${w.word}"`),btn('recall','Probar sin definición')])}</section>`;
  }
  function content(s,m) {
    switch (m.kind) {
      case 'llm': return m.status === 'pending'
        ? '<p class="tutor-pending" role="status">Qwen3 está preparando la respuesta…</p>'
        : m.status === 'error'
          ? `<div role="alert">${textBlock(m.text)}${actions([btn('retry-llm','Volver a intentar',`data-id="${m.id}"`)])}</div>`
          : textBlock(m.text) + '<p class="small muted">Respuesta generada por Qwen3 local</p>';
      case 'email-lesson': return languageLesson(m);
      case 'language-attempt': return `<section class="card language-attempt"><p class="eyebrow">Tu práctica · ${esc(D.emailLessons[m.topic]?.label || 'Inglés')}</p><blockquote class="doc-text">${esc(m.text)}</blockquote><p>Quedó guardado tu intento y la explicación que incluiste. Contrasta el significado, la estructura y la adecuación con el ejemplo; puedes señalar una duda o reformular. La demo no califica esta producción.</p>${actions([btn('email-lesson','Contrastar con los ejemplos',`data-topic="${m.topic}"`,true),btn('email-practice','Reformular mi intento',`data-topic="${m.topic}"`),btn('recall','Intentar sin ejemplos',`data-topic="${m.topic}"`),btn('transfer','Usar en otra situación',`data-topic="${m.topic}"`),btn('write','Aplicar en mi correo')])}</section>`;
      case 'text': return textBlock(m.text) + (m.start ? introActions(s.task) : '');
      case 'choice': return textBlock(m.text) + actions([btn('assign','Aprender con un correo','data-task="email"'),btn('assign','Vocabulario en contexto','data-task="vocab"')]);
      case 'compare': return `<p>Las dos peticiones buscan lo mismo: recibir unos apuntes. Cambia la relación con quien los recibe.</p><section class="card"><h2>La misma intención, otra relación</h2><div class="comparison"><div><span class="badge">A un compañero</span><blockquote lang="en">Can you send me the notes?</blockquote><small>Cercanía; una petición directa puede encajar.</small></div><div><span class="badge tone">A una profesora</span><blockquote lang="en">Could you please send me the notes?</blockquote><small>Could y please suavizan la petición.</small></div></div><p>Las dos son gramaticales. La segunda ofrece una opción más cortés; usar palabras difíciles no la hace automáticamente más formal.</p><p>¿Qué cambiarías si le escribieras a alguien de confianza? Puedes explicarlo o probar tu frase.</p>${actions([btn('write','Escribir mi petición','',true),btn('justify','Explicar la diferencia','data-stage="0"'),btn('model','Ver el correo completo')])}</section>`;
      case 'model': return `<section class="card"><p class="eyebrow">Modelo de práctica · no es tu borrador</p><h2>Pedir más tiempo para una entrega</h2><div class="doc-text" lang="en">${esc(D.model)}</div><p>“Dear Professor” abre el mensaje con un tratamiento acorde a la relación; “Could I have…” formula una petición cortés; “until Friday” concreta el plazo. El motivo explica la necesidad y “Best regards” cierra el correo con un tono coherente.</p>${actions([btn('write','Probar con mis recursos','',true),btn('recall','Intentar sin el modelo')])}</section>`;
      case 'draft': return `<section class="card"><p class="eyebrow">Tu producción · versión guardada</p><h2>Un punto de partida propio</h2><div class="doc-text" lang="en">${esc(m.text)}</div>${actions([btn('review','Revisar una frase','',true),btn('versions','Comparar versiones'),btn('write','Escribir otra versión')])}</section>`;
      case 'correction': return correction(s,m);
      case 'reading': return `<section class="card reading-card"><p class="eyebrow">Lectura de práctica · texto creado para la demo</p><h2>Making room for focused work</h2><p>Una nota para estudiantes sobre cómo organizar el estudio. Antes de consultar: ¿qué idea general encuentras?</p><p class="reading" lang="en">A <button class="word-chip" data-action="pick-word" data-word="dedicated">dedicated</button> space helps you focus on your work. Short breaks help students stay <button class="word-chip" data-action="pick-word" data-word="productive">productive</button> during a long study session. Set a <button class="word-chip" data-action="pick-word" data-word="deadline">deadline</button> for each task so you know when to finish.</p><p class="small">Puedes tocar una palabra o compartir tu interpretación en el chat.</p></section>`;
      case 'clue': return `<section class="card"><p class="eyebrow">Antes de consultar · ${esc(m.word)}</p><blockquote class="doc-text" lang="en">${esc(m.context)}</blockquote><p>${esc(m.text)}</p><p>¿Cuál es tu hipótesis y qué parte de la oración te hizo pensar eso?</p>${actions([btn('definition','Prefiero ver el significado')])}</section>`;
      case 'definition': return wordCard(s,m);
      case 'recall': return textBlock(m.text) + actions([btn('reveal-support','Necesito consultar el apoyo')]);
      case 'practice-result': return textBlock(m.text) + `<p class="note">Tu intento quedó registrado${m.help ? ' con apoyo consultado' : ' con el material anterior oculto'}. No se ha calificado su corrección.</p>` + actions([btn(m.topic?'email-lesson':s.task==='email'?'compare':'definition','Contrastar con el ejemplo',m.topic?`data-topic="${m.topic}"`:'',true),btn('transfer','Probar en otra situación',m.topic?`data-topic="${m.topic}"`:''),btn('notebook','Ver mis aportes')]);
      case 'finish': return `<section class="card finish-summary"><h2>Un punto para retomar</h2><p>Guardaste ${s.evidence.length} ${s.evidence.length===1?'aporte':'aportes'} y ${s.words.length} ${s.words.length===1?'palabra':'palabras'}. Puedes volver desde Conversaciones.</p><p>${esc(m.text)}</p>${actions([btn('reflection','Anotar una duda pendiente','',true),btn('export','Descargar mis notas'),btn('transfer','Seguir practicando')])}</section>`;
      default: return textBlock(m.text);
    }
  }
  const presentedReplies = new Set();
  function revealReplies(replies) {
    if (!replies.length || matchMedia('(prefers-reduced-motion:reduce)').matches) return;
    const groups = replies.map(element => {
      const body = element.querySelector('.message-content');
      const walker = document.createTreeWalker(body,NodeFilter.SHOW_TEXT,{
        acceptNode:node => node.textContent.trim() && !node.parentElement.closest('button,summary,pre,code,[aria-hidden="true"],.tutor-pending')
          ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT
      });
      const nodes=[];
      while(walker.nextNode()) nodes.push(walker.currentNode);
      return {element,body,nodes};
    });
    const words = groups.reduce((total,group) => total+group.nodes.reduce((n,node)=>n+(node.textContent.match(/\S+/g)||[]).length,0),0);
    const interval = Math.min(28,6000/Math.max(words,1));
    const previousEnd=[...$('#chat-messages').children].filter(el=>!replies.includes(el))
      .reduce((end,el)=>Math.max(end,el._revealUntil || 0),0);
    let position=0, pause=Math.max(340,previousEnd-performance.now()+120);
    for(const {element,body,nodes} of groups) {
      const start=pause+position*interval;
      const entrance=element.animate([
        {opacity:0,transform:'translateY(8px)'},
        {opacity:1,transform:'translateY(0)'}
      ],{duration:260,delay:start,fill:'backwards',easing:'cubic-bezier(.22,1,.36,1)'});
      entrance.id='tutor-reply';
      element.classList.add('is-revealing');
      for(const node of nodes) {
        const fragment=document.createDocumentFragment();
        for(const token of node.textContent.match(/\s+|\S+/g)||[]) {
          if(!token.trim()) fragment.append(document.createTextNode(token));
          else {
            const span=document.createElement('span');
            span.className='reply-word';span.textContent=token;
            span.style.setProperty('--reveal-delay',`${pause+position++*interval}ms`);
            fragment.append(span);
          }
        }
        node.replaceWith(fragment);
      }
      const end=pause+position*interval;
      element._revealUntil=performance.now()+end;
      // Cards and their controls enter with the text, rather than all at once.
      for(const child of body.children) {
        const first=child.matches('.reply-word')?child:child.querySelector('.reply-word');
        child.classList.add('reply-part');
        child.style.setProperty('--reveal-delay',first?.style.getPropertyValue('--reveal-delay') || `${end}ms`);
      }
      for(const controls of body.querySelectorAll('.actions')) {
        const block=controls.closest('.reply-part');
        const tokens=block?.querySelectorAll('.reply-word');
        const last=tokens?.[tokens.length-1];
        controls.classList.add('reply-controls');
        controls.style.setProperty('--reveal-delay',last?.style.getPropertyValue('--reveal-delay') || `${Math.max(start,end-100)}ms`);
      }
      clearTimeout(element._revealTimer);
      element._revealTimer=setTimeout(()=>{
        element.classList.remove('is-revealing');
        body.querySelectorAll('.reply-word').forEach(span=>span.replaceWith(document.createTextNode(span.textContent)));
        body.querySelectorAll('.reply-part,.reply-controls').forEach(part=>{
          part.classList.remove('reply-part','reply-controls');
          part.style.removeProperty('--reveal-delay');
        });
      },end+400);
      pause+=120;
    }
  }
  function renderMessages() {
    const s = current();
    const log = $('#chat-messages');
    const replies = [];
    const wanted = new Set((s?.messages || []).map(m => m.id));
    for (const element of [...log.children]) if (!wanted.has(element.dataset.message)) {clearTimeout(element._revealTimer);element.remove();}
    for (const [i,m] of (s?.messages || []).entries()) {
      let element = [...log.children].find(el => el.dataset.message === m.id);
      const fresh = !element;
      const firstPresentation = !presentedReplies.has(m.id);
      const completed = !fresh && element.dataset.replyStatus==='pending' && m.status==='done';
      if (fresh) { element = document.createElement('article'); element.dataset.message=m.id; }
      const hidden = s.recall && i<s.recallStart;
      element.className=`message ${m.kind==='user'?'user':'assistant'} ${hidden?'recall-hidden':''} ${fresh?'message-arriving':''} ${element.classList.contains('is-revealing')?'is-revealing':''}`;
      element.dataset.kind=m.kind;
      if(hidden) element.setAttribute('aria-hidden','true'); else element.removeAttribute('aria-hidden');
      const html = m.kind==='user'
        ? `<div class="user-text"><span class="contribution-label">Tu mensaje · enviado</span>${esc(m.text)}</div>`
        : `<div class="assistant-label"><span aria-hidden="true">✦</span> ${m.kind==='llm'?'Tutor local · respuesta de IA':'Tutor · ejemplo preparado'}</div><div class="message-content">${content(s,m)}</div>`;
      if(element._renderedHTML!==html) {
        clearTimeout(element._revealTimer);
        element.classList.remove('is-revealing');
        element.innerHTML=html;
        element._renderedHTML=html;
        if(!fresh && !hidden && m.kind!=='user' && !completed && (m.kind!=='llm' || m.status!=='pending')
            && !matchMedia('(prefers-reduced-motion:reduce)').matches) {
          element.querySelector('.message-content')?.animate([{opacity:.25},{opacity:1}],{
            duration:480,easing:'cubic-bezier(.45,0,.25,1)'
          });
        }
      }
      element.dataset.replyStatus=m.status || '';
      if (!hidden && !['user','draft','language-attempt'].includes(m.kind) && (m.kind!=='llm' || !['pending','error'].includes(m.status))
          && ((fresh && !presentedReplies.has(m.id)) || completed)) replies.push(element);
      presentedReplies.add(m.id);
      if(log.children[i]!==element) log.insertBefore(element,log.children[i]||null);
      if(fresh && firstPresentation && m.kind==='user' && !hidden && !matchMedia('(prefers-reduced-motion:reduce)').matches) {
        const entrance=element.animate([
          {opacity:0,transform:'translateY(14px) scale(.985)'},
          {opacity:1,transform:'translateY(0) scale(1)'}
        ],{duration:280,easing:'cubic-bezier(.22,1,.36,1)'});
        entrance.id='sent-message';
      }
    }
    revealReplies(replies);
    $('#recall-banner').hidden = !s?.recall;
    renderWorkPreview(s);
  }
  // A read-only view of the current session: no separate draft or learning state.
  function contextSentence(text, word) {
    return String(text).split(/([\p{L}][\p{L}’'-]*)/u).map(part =>
      part.toLowerCase() === word.toLowerCase() ? `<mark>${esc(part)}</mark>` : esc(part)
    ).join('');
  }
  function renderWorkPreview(s) {
    const panel = $('#work-preview');
    panel.hidden = !s || s.task === 'general';
    $('#map-empty').hidden = Boolean(s);
    $('#composer-label').textContent = s ? 'Escribe tu siguiente mensaje al tutor' : 'Escribe tu mensaje al tutor';
    if (panel.hidden) return;
    const referenceKey = `${s.id}:${s.task}`;
    if (panel.dataset.reference !== referenceKey) {
      $('#work-panel').open = true;
      panel.dataset.reference = referenceKey;
    }
    $('#work-preview-title').textContent = s.task === 'email' ? 'Tu correo, a la vista' : 'La palabra en su contexto';
    const target = $('#work-preview-content');
    if (s.recall) {
      target.innerHTML = '<div class="work-empty"><span aria-hidden="true">↻</span><h3>Ahora, con tus palabras</h3><p>El material está oculto durante este intento. Puedes consultar el apoyo cuando lo necesites.</p></div>';
      return;
    }
    if (s.task === 'email') {
      target.innerHTML = s.draft
        ? `<div class="paper-meta"><span>VERSIÓN ACTUAL</span><span>${s.versions.length} ${s.versions.length === 1 ? 'versión' : 'versiones'}</span></div><div class="work-document" lang="en">${esc(s.draft)}</div><p class="small">Las propuestas solo cambian tu texto cuando tú las aceptas.</p>${actions([btn('review','Revisar mi texto'),btn('versions','Comparar versiones'),btn('write','Escribir otra versión')])}`
        : `<div class="work-empty"><span aria-hidden="true">✎</span><h3>Un espacio para tu texto</h3><p>Cuando compartas tu correo, lo tendrás aquí mientras contrastas expresiones.</p></div>${actions([btn('write','Escribir mi correo'),btn('model','Consultar un modelo')])}`;
    } else {
      const w = D.words[s.word];
      target.innerHTML = w
        ? `<p class="context-word" lang="en">${esc(w.word)}</p><p class="paper-meta">ORACIÓN DE CONTEXTO</p><blockquote class="work-document" lang="en">${contextSentence(s.context || w.context,w.word)}</blockquote><p class="small">Relaciona la palabra con las pistas de la oración. Contrasta su significado en la conversación.</p>${actions([btn('clue','Consultar una pista'),btn('reading','Ver otra lectura')])}`
        : '<p>Tu contexto aparecerá al elegir una palabra de práctica.</p>';
    }
  }
  let renderedView = null;
  let renderedContext = null;
  function animateViewChange() {
    if(matchMedia('(prefers-reduced-motion:reduce)').matches) return;
    const element = $('#main').classList.contains('home') ? $('#welcome') : $('#practice-context');
    element.animate([{opacity:.4},{opacity:1}],{duration:180,easing:'ease-out'});
  }
  function render() {
    const s = current(), active = Boolean(s);
    const nextView = active ? 'conversation' : 'home';
    const nextContext = s ? `${s.id}:${s.task}:${s.stage}:${s.word || ''}:${s.emailTopic || ''}` : null;
    const firstRender = renderedView === null;
    const viewChanged = !firstRender && renderedView !== nextView;
    const contextChanged = !viewChanged && !firstRender && active && nextContext !== renderedContext;
    $('#main').className = active ? 'active-chat' : 'home';
    $('#main').dataset.task = s?.task || '';
    $('#task-navigation').hidden = !active;
    $('#practice-context').hidden = !active;
    $('#welcome').hidden = active; $('#conversation').hidden = !active;
    $('#starter-actions').hidden = active; $('#notebook-button').hidden = !active;
    if (s) {
      $('#task-label').textContent = D.tasks[s.task]; $('#chat-title').textContent = s.task === 'email' ? 'Trabajar con un correo en inglés' : s.task === 'vocab' ? 'Comprender una palabra en contexto' : 'Busquemos un punto de partida';
      $('#learning-plan').hidden = s.task === 'general';
      const stages = D.stages[s.task] || [];
      $('#compact-stage').textContent = stages.length ? `${s.stage + 1}/${stages.length}` : '';
      $('#stage-position').textContent = stages.length ? `Etapa ${s.stage + 1} de ${stages.length} · ${stages[s.stage]}` : '';
      $('#stagebar').innerHTML = stages.map((title,i)=>`<button class="stage" data-action="stage" data-stage="${i}" ${i===s.stage?'aria-current="step"':''}>${title}<small>${i===s.stage?'Actual · ':''}${s.stageEvidence.includes(i)?'Aporte guardado':'Sin aporte aún'}</small></button>`).join('');
    }
    renderMessages(); renderAssist(); renderMap(); save();
    measureFooter();
    renderedView = nextView;
    renderedContext = nextContext;
    if (viewChanged || firstRender || contextChanged) animateViewChange();
    return viewChanged;
  }
  function renderAssist() {
    const text = input.value, s=current();
    const raw = detect(text), task = chosenTask || ((raw==='general'||raw==='ambiguous') ? s?.task : raw);
    const suggestion = suggest(text,task);
    const show = suggestion && dismissed !== `${task}:${suggestion.key}` && !s?.recall && (!s?.pending || lessonQuery(text));
    $('#send-btn').disabled = !text.trim();
    $('#composer-mode-hint').textContent = s?.pending ? s.pending.label : task && task in D.tasks && task!=='general' ? `${D.tasks[task]} · puedes cambiar de tarea` : raw==='ambiguous'?'Correo o vocabulario · puedes decidir al enviar':'Tu punto de partida, en español o inglés';
    const interpretation = task==='email' ? 'Trabajarás con un correo en inglés' : task==='vocab' ? 'Consultarás una palabra en contexto' : 'La tarea todavía no está clara; indica correo o vocabulario';
    $('#interpretation').textContent = text.trim() ? `Contexto para esta consulta: ${interpretation}. ${s?.word && task==='vocab' ? 'Palabra actual: '+s.word+'. ' : ''}${liveMode?'El tutor recibirá tu mensaje y el contexto de la práctica.':'La demo usa palabras clave para ofrecer ejemplos preparados.'}` : s?.pending ? `Siguiente paso: ${s.pending.label}.` : '';
    $('#prompt-assist').hidden = !show;
    if(show) $('#prompt-assist').innerHTML = `<div class="assist-label">${Icons.sparkles()} Mejora tu mensaje ${btn('dismiss-prompt','Descartar')}</div><span class="assist-suggestion">${esc(suggestion.add)}</span><p class="assist-instruction">Haz clic en «Añadir a mi mensaje» y edítalo antes de enviar.</p><details><summary>¿Por qué esta sugerencia?</summary><p class="assist-reason">${esc(suggestion.why)}</p></details>${actions([btn('use-prompt','Añadir a mi mensaje','',true),btn('edit-prompt','Editar la sugerencia')])}`;
  }
  function notice(t,undo=false) { $('#composer-notice').innerHTML = `${esc(t)} ${undo?btn('undo-prompt','Deshacer'):''}`; $('#live-region').textContent = t; }
  function persistInput() { const s=current(); if(s){s.inputDraft=input.value;save();} }
  function sizeInput() { input.style.height='auto';input.style.height=Math.min(input.scrollHeight,220)+'px'; }
  function setInput(text,keepGuide=false) { if(!keepGuide)closeExampleGuide();input.value=text; sizeInput(); renderAssist(); persistInput();input.focus(); }
  function afterAction(scroll=true,label='') {
    if(label&&current())addNode(current(),label);
    const previousIds = new Set([...$('#chat-messages').children].map(el=>el.dataset.message));
    const viewChanged = render();
    const firstNew = [...$('#chat-messages').children].find(el=>!previousIds.has(el.dataset.message) && !el.classList.contains('recall-hidden'));
    if(scroll && firstNew) {
      const transcript=$('#conversation');
      const top=firstNew.getBoundingClientRect().top-transcript.getBoundingClientRect().top+transcript.scrollTop-16;
      transcript.scrollTo({top:Math.max(0,top),behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'});
    }
    input.focus({preventScroll:true});
  }
  function startIntro(s,text) {
    if(s.task==='general') { message(s,'choice','¿Quieres aprender expresiones para un correo o comprender una palabra en contexto? Puedes elegir o contarme más; tu mensaje ya está guardado.'); return; }
    if(s.task==='email') {
      const pasted=pastedEmail(text);
      if(pasted){saveDraft(s,pasted);review(s);return;}
      const topic=lessonQuery(text);
      if(topic){learnEnglish(s,topic);return;}
      if(/dear\s|best regards|kind regards|i am agree|send me the/i.test(text)) { saveDraft(s,text.replace(/^.*?:\s*\n(?=Dear)/is,'')); review(s); return; }
      message(s,'text','Usaremos el correo para aprender expresiones del inglés: qué significan, cómo se construyen y cuándo usarlas. Puedes comenzar con un intento propio, comparar ejemplos o preguntar por una expresión; no hace falta completar apartados.',{start:true});
    } else {
      const word = Object.keys(D.words).find(w=>new RegExp(`\\b${w}\\b`,'i').test(text));
      if(!word && !/vocabulario|lectura/i.test(text)) { message(s,'text','Comparte la oración y la palabra que te genera duda. La demo ofrece fichas para dedicated, productive y deadline; para otras palabras registra tu hipótesis sin inventar una definición.'); message(s,'reading'); s.pending={type:'custom-context',label:'Comparte tu palabra y su oración'}; return; }
      s.word = word || 'dedicated';
      const quoted = [...text.matchAll(/[“"«]([^”"»]+)[”"»]/g)].map(m=>m[1]).find(t=>t.includes(' ')&&t.toLowerCase().includes(s.word)) || text.match(/(?:en (?:esta |la )?(?:frase|oraci[oó]n)|contexto)\s*:\s*([^\n]+)/i)?.[1];
      s.context = quoted || D.words[s.word].context;
      if(quoted && normalize(quoted).replace(/[^\w]+/g,' ').trim()!==normalize(D.words[s.word].context).replace(/[^\w]+/g,' ').trim()) { message(s,'text',`Conservé tu oración con “${s.word}”. Para este contexto, formula una hipótesis y contrástala con un diccionario. La ficha disponible pertenece al ejemplo de la demo; no confirma la acepción de tu oración.`);message(s,'reading');s.pending={type:'custom-inference',label:'Tu hipótesis y la pista de tu oración'};return; }
      if(!quoted)message(s,'text','Como no hay una oración completa entre comillas, propongo un ejemplo de práctica. Puedes compartir tu propia frase indicando: en esta frase: …');
      message(s,'text','Primero podemos buscar una pista; luego contrastar tu interpretación y usar la palabra en otra situación.',{start:true});
      clue(s);
    }
  }
  function learnEnglish(s,topic) {
    if(!D.emailLessons[topic])return;
    if(s.recall)s.helpUsed=true;
    s.task='email';s.emailTopic=topic;s.recall=false;s.helpUsed=true;s.stage=0;
    s.pending={type:'language-practice',topic,label:'Tu expresión en inglés y lo que significa para esta situación'};
    message(s,'email-lesson','',{topic});
  }
  function saveDraft(s,text) {
    s.stage=1;
    s.messages.filter(m=>m.kind==='correction').forEach(m=>m.status='outdated');
    s.draft=text; s.versions.push({id:id(),label:s.versions.length?'Nueva producción propia':'Original · producción propia',text,date:new Date().toISOString()});
    evidence(s,'Producción propia',text);message(s,'draft',text);s.stage=1;
  }
  function review(s) {
    if(liveMode && s.draft) {
      if(requests.has(s.id)){notice('Espera a que termine la respuesta actual.');return;}
      const history=llmHistory(s);
      history.push({role:'user',content:'Revisa mi producción en inglés. Distingue gramática de cortesía, explica los cambios pertinentes y conserva el resto:\n'+s.draft});
      void askTutor(s,history.slice(-12),{task:s.task,stage:s.stage,draft:s.draft,recall:false});
      return;
    }
    if (s.recall) s.helpUsed = true;
    s.recall=false;s.pending=null;s.stage=1;
    if(!s.draft){message(s,'text','Comparte tu frase o correo en inglés. Revisaremos solo el fragmento pertinente y conservaremos el resto.');s.pending={type:'draft',label:'Escribe tu frase o correo en inglés'};return;}
    const rules=[
      {re:/\bI am agree\b/i,after:'I agree',category:'Gramática',reason:'Agree ya es un verbo: “I agree”. No necesita am en esta estructura. El significado de estar de acuerdo se mantiene.'},
      {re:/\bI want you to send me ([^.!?\n]+)[.!?]?/i,after:m=>`Could you please send me ${m[1]}?`,category:'Tono',reason:'“I want you to…” es gramatical, pero puede sonar exigente. “Could you please…?” suaviza la petición. La conveniencia depende de la relación; no es un error gramatical.'},
      {re:/(?:^|\n)(Send me [^.!?\n]+)[.!?]?/i,group:1,after:m=>`Could you please ${m[1][0].toLowerCase()+m[1].slice(1)}?`,category:'Tono',reason:'El imperativo puede servir entre personas de confianza. Could you please ofrece otra opción de cortesía sin cambiar lo que se solicita.'}
    ];
    let count=0;
    for(const r of rules){const match=s.draft.match(r.re);if(!match)continue;const before=r.group?match[r.group]:match[0]; if(s.messages.some(m=>m.kind==='correction'&&m.before===before&&m.status==='pending'))continue;message(s,'correction','',{before,after:typeof r.after==='function'?r.after(match):r.after,category:r.category,reason:r.reason,status:'pending'});count++;}
    if(!count) message(s,'text','No tengo una revisión automática fiable para este fragmento en la demo. Puedes comparar la intención y la cortesía con los ejemplos, o explicar una elección que quieras contrastar. Tu texto sigue guardado.');
    s.stage=1;
  }
  function clue(s) {const w=D.words[s.word];if(s.recall)s.helpUsed=true;s.recall=false;message(s,'clue',w.clue,{word:s.word,context:s.context||w.context});s.pending={type:'inference',label:'Tu hipótesis de significado y una pista del contexto'};s.stage=0;}
  function definition(s,hypothesis='') {const w=D.words[s.word];if(s.recall)s.helpUsed=true;s.recall=false;s.pending=null;s.stage=1;message(s,'definition','',{word:s.word,context:s.context||w.context,hypothesis});}
  function recall(s,transfer=false) {
    const topic=s.task==='email'&&D.emailLessons[s.emailTopic]?s.emailTopic:null;
    s.pending={type:transfer?'transfer':'recall',topic,label:transfer?'Tu intento en una situación diferente':'Tu intento sin el material anterior'};
    s.stage=transfer?3:2;s.recall=true;s.helpUsed=false;s.recallStart=s.messages.at(-1)?.source==='suggestion' ? s.messages.length-1 : s.messages.length;
    const text=topic?D.emailLessons[topic][transfer?'transfer':'recall']:transfer ? s.task==='email'?'Ahora le escribes a un compañero de confianza para pedir sus apuntes. Redacta un correo breve y explica qué cambiarías respecto al tono con una profesora.':D.words[s.word].transfer : s.task==='email'?'Sin mirar el modelo: pide más tiempo para una entrega en una frase en inglés. Después explica por qué elegirías ese tono.':`Sin mirar la definición: explica “${s.word}” con tus palabras y úsala en una oración propia.`;
    message(s,'recall',text);
  }
  function pendingAnswer(s,text) {
    const pending=s.pending;s.pending=null;
    if(pending.type==='language-practice'){
      s.stage=1;s.emailTopic=pending.topic;
      evidence(s,'Práctica de inglés · '+D.emailLessons[pending.topic].label,text);
      message(s,'language-attempt',text,{topic:pending.topic});return;
    }
    if(pending.type==='draft'){saveDraft(s,text);return;}
    if(pending.type==='inference'){evidence(s,'Hipótesis y pista contextual',text);definition(s,text);return;}
    if(pending.type==='custom-context'){message(s,'text','Tu contexto quedó registrado. Propón un significado y señala una pista; puedes usar un diccionario para contrastarlo. No asignaré la acepción de un ejemplo diferente.');evidence(s,'Contexto propio por contrastar',text);s.pending={type:'custom-inference',label:'Tu hipótesis y una pista de la oración'};return;}
    if(pending.type==='custom-inference'){evidence(s,'Hipótesis propia por contrastar',text);message(s,'text','Guardé tu interpretación como hipótesis, pendiente de contraste. Para explorar una ficha preparada puedes tocar una palabra de la lectura de práctica.');message(s,'reading');return;}
    if(pending.type==='recall'||pending.type==='transfer'){
      evidence(s,pending.type==='transfer'?'Producción en otra situación':'Intento de recuperación',text);
      message(s,'practice-result','Conservé tu producción. Contrasta ahora si expresa la intención que buscabas y qué diferencia encuentras frente al ejemplo.',{help:s.helpUsed,topic:pending.topic});
      s.recall=false;return;
    }
    evidence(s,pending.type==='reflection'?'Duda para retomar':s.task==='vocab'?'Explicación de significado y uso':'Justificación de una elección',text);
    message(s,'text','Tu explicación quedó guardada con tus palabras. Puedes contrastarla con el ejemplo, reformular tu producción o probar otra situación.');
  }
  function send() {
    const text=input.value.trim();if(!text)return;
    closeExampleGuide();
    if(liveMode){liveSend(text);return;}
    let s=current();const inferred=detect(text), task=chosenTask || (inferred==='ambiguous'?'general':inferred);
    if(s){s.inputDraft='';rememberNode(s);}
    if(!s) {s=session(task,text);message(s,'user',text);startIntro(s,text);}
    else {
      message(s,'user',text);
      const topic=lessonQuery(text), pasted=pastedEmail(text);
      const instruction=pasted?text.slice(0,text.indexOf(pasted)):text;
      const explicitReview=/\b(revisa\w*|corrig\w*|correcci\w*|review|proofread)\b/.test(normalize(instruction));
      if(pasted && task==='email' && (explicitReview || !['recall','transfer'].includes(s.pending?.type))){
        if(s.task!=='email')s.stageEvidence=[];
        s.task='email';s.emailTopic=null;saveDraft(s,pasted);review(s);
      }
      else if(topic && (s.task==='email'||task==='email'))learnEnglish(s,topic);
      else if(s.pending)pendingAnswer(s,text);
      else if(s.task==='general' && task!=='general'){s.task=task;startIntro(s,text);}
      else if(s.task==='email' && /dear\s|best regards|kind regards|i am agree|i want you to|^send me\b/i.test(text)){saveDraft(s,text);review(s);}
      else if(s.task==='vocab' && Object.keys(D.words).some(w=>new RegExp(`\\b${w}\\b`,'i').test(text))){startIntro(s,text);}
      else {evidence(s,'Nota o pregunta por revisar',text);message(s,'text','Guardé tu aporte para retomarlo. Puedes elegir el apoyo que necesitas; las respuestas de esta demo están preparadas para ejemplos concretos.',{start:s.task!=='general'});if(s.task==='general')message(s,'choice','¿Con qué actividad se relaciona tu idea?');}
    }
    chosenTask=null;dismissed='';promptUndo=null;s.inputDraft='';input.value='';sizeInput();notice('');s.closed=false;afterAction(true,text);
  }
  function newChat() { closeExampleGuide();persistInput();state.active=null;chosenTask=null;dismissed='';promptUndo=null;input.value='';$('#task-choice').hidden=true;$('#learning-plan').open=false;notice('');render();sizeInput();input.focus({preventScroll:true});window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'}); }
  function openDialog(title,html,type) {
    const dialog=$('#workspace-dialog');if(!dialog.open)returnFocus=document.activeElement;
    dialog.classList.toggle('conversation-drawer', type === 'history');
    dialog.classList.toggle('map-dialog',type==='idea-map');
    panel=type;$('#dialog-title').textContent=title;$('#dialog-content').innerHTML=html;
    if(!dialog.open)dialog.showModal();$('#dialog-content').scrollTop=0;
  }
  function history() {
    const html=['email','vocab','general'].map(task=>`<section class="history-group"><h3>${D.tasks[task]}</h3>${state.sessions.filter(s=>s.task===task).map(s=>`<button class="session-link" data-action="resume" data-id="${s.id}" aria-current="${s.id===state.active}">${esc(s.title)}<span class="sr-only"> · ${s.evidence.length} aportes</span></button>`).join('')||'<p class="small">Aún no hay conversaciones.</p>'}</section>`).join('');
    openDialog('Conversaciones',`<p class="small">Se guardan en este navegador. Retoma el contexto, tu borrador y tus notas.</p>${btn('new','Empezar otro chat')}${html}`,'history');$('[data-action="history"]').setAttribute('aria-expanded','true');
  }
  function notebook() {
    const s=current();if(!s)return;
    openDialog('Mi aprendizaje',`<p>${D.tasks[s.task]} · guardado en este navegador</p><div class="metrics"><div><strong>${s.evidence.length}</strong><span>Aportes escritos</span></div><div><strong>${s.words.length}</strong><span>Palabras guardadas</span></div></div><p class="small">Actividad registrada; no acredita dominio. Las explicaciones y los intentos deben contrastarse. Las sugerencias añadidas (${s.promptUses}) no demuestran una reducción de consultas.</p>${actions([btn('export','Descargar mis notas'),btn('versions','Ver versiones del correo'),btn('finish','Cerrar esta práctica')])}${s.words.length?`<h3>Palabras para repasar</h3><p>${s.words.map(esc).join(' · ')}</p>${btn('repaso','Retomar un repaso sin definición')}`:''}<h3>Mis producciones y reflexiones</h3>${s.evidence.map(e=>`<section class="evidence"><strong>${esc(e.kind)}</strong>${e.topic&&D.emailLessons[e.topic]?`<span class="small"> · ${esc(D.emailLessons[e.topic].label)}</span>`:''}<small>${new Date(e.date).toLocaleString('es-PE')}${/recuper|otra situaci/i.test(e.kind)?e.help?' · consultaste apoyo':' · material anterior oculto':''}</small><p>${esc(e.text)}</p></section>`).join('')||'<p class="empty-note">Todavía no escribiste un aporte propio. Abrir una etapa o guardar una palabra no acredita aprendizaje.</p>'}`,'notebook');
  }
  function versions() {const s=current();if(!s)return;openDialog('Versiones de tu correo',`<p class="small">Recuperar crea una nueva versión; conserva las anteriores. El original sigue disponible.</p>${s.versions.map((v,i)=>`<details class="version-item" ${i===s.versions.length-1?'open':''}><summary>${i+1}. ${esc(v.label)}</summary><pre lang="en">${esc(v.text)}</pre>${btn('restore','Usar esta versión',`data-id="${v.id}"`)}</details>`).join('')||'<p>No hay un correo propio guardado todavía.</p>'}`,'versions');}
  function demo() {
    const groups=[
      ['email','Aprender inglés con un correo',[
        ['email','Comprender el tono','Compara una misma petición según la relación.'],
        ['subject','Comprender el asunto','Aprende request for y question about; adapta una expresión.'],
        ['greeting','Comprender saludos','Compara Dear y Hi según la relación.'],
        ['request','Construir peticiones','Relaciona can/could, sujeto y verbo con la intención.'],
        ['reason','Dar una razón o una finalidad','Compara because + oración y to + verbo.'],
        ['closing','Comprender cierres','Explica la función de Best regards y Thanks.'],
        ['review','Revisar un correo pegado','Compara gramática y cortesía; acepta, conserva o deshaz cada cambio.']
      ]],
      ['vocab','Aprender vocabulario en contexto',[
        ['vocab','Del contexto a una oración propia','Infiere un significado, contrasta acepciones y practica sin la definición.']
      ]],
      ['general','Por explorar',[
        ['ambiguous','Empezar sin saber la tarea','Comprueba cómo se pide contexto sin adivinar.']
      ]]
    ];
    const html=groups.map(([task,title,examples])=>`<section class="demo-group" data-example-group="${task}"><h3>${title}</h3>${examples.map(([key,label,detail])=>`<article class="demo-card"><h4>${label}</h4><p>${detail}</p>${btn('load-demo','Preparar ejemplo',`data-example="${key}"`)}</article>`).join('')}</section>`).join('');
    openDialog('Ideas para explorar',`<p>Los ejemplos de correo y vocabulario están separados. Cada uno prepara un mensaje editable en un chat nuevo; tú decides cuándo enviarlo.</p>${html}<p class="small">No se envían correos ni se consulta una IA externa. Las respuestas son material preparado.</p>`,'demo');
  }
  function closeDialog() {$('#workspace-dialog').close();panel='';$('[data-action="history"]').setAttribute('aria-expanded','false');if(returnFocus?.isConnected)returnFocus.focus();}
  function exportNotes() {const s=current();if(!s)return;const text=`Lingua IA · ${D.tasks[s.task]}\n${s.title}\nActividad registrada; no acredita dominio. Respuestas de ejemplo.\n\n`+s.evidence.map(e=>`${e.kind}${e.topic&&D.emailLessons[e.topic]?' · '+D.emailLessons[e.topic].label:''} · ${e.date}\n${e.text}`).join('\n\n')+`\n\nPalabras guardadas: ${s.words.join(', ')||'ninguna'}\n\nVersiones\n`+s.versions.map(v=>`${v.label}\n${v.text}`).join('\n\n');const url=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='lingua-mis-notas.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  function suggestionPrompt(action, el, s) {
    const prompts = {
      compare:'Compara dos formas de pedir lo mismo y explícame cómo cambia el tono.',
      model:'Muéstrame un modelo de correo en inglés y explícame sus expresiones.',
      write:'Quiero escribir mi propia frase o correo en inglés. Ayúdame a empezar.',
      review:'Revisa mi correo y explícame qué cambios propones.',
      justify:'Ayúdame a explicar cómo cambia el significado o el tono de esta expresión.',
      'vocab-explain':'Quiero explicar con mis palabras el significado y las pistas de esta oración.',
      reading:'Muéstrame otra lectura para practicar vocabulario en contexto.',
      clue:`Dame una pista para comprender “${s.word}” en su oración.`,
      definition:`Muéstrame el significado de “${s.word}” en esta oración.`,
      'pick-word':`Quiero comprender “${el.dataset.word}” en su oración. Dame una pista.`,
      'email-lesson':`Quiero aprender ${D.emailLessons[el.dataset.topic]?.label || 'esta expresión'} en inglés.`,
      'email-practice':`Quiero practicar ${D.emailLessons[el.dataset.topic]?.label || 'esta expresión'} con mis propias palabras.`,
      assign:el.dataset.task==='email'?'Quiero continuar aprendiendo inglés con un correo.':'Quiero comprender una palabra en su contexto.',
      stage:`Ayúdame con esta etapa: ${D.stages[s.task]?.[Number(el.dataset.stage)] || ''}.`,
      recall:s.task==='email'?'Quiero intentar escribir sin mirar el modelo.':'Quiero intentar recordar el significado sin mirar la definición.',
      transfer:'Quiero usar lo aprendido en otra situación. Propón un nuevo contexto.',
      repaso:'Quiero repasar una palabra guardada sin mirar su definición.',
      'reveal-support':'Muéstrame el apoyo anterior para contrastar mi intento.',
      reflection:'Quiero dejar una duda o una idea para mi próxima práctica.',
      finish:'Quiero cerrar esta práctica y ver qué puedo retomar después.'
    };
    if(['email-lesson','email-practice'].includes(action) && !D.emailLessons[el.dataset.topic])return null;
    if(action==='pick-word' && !D.words[el.dataset.word])return null;
    if(action==='assign' && !['email','vocab'].includes(el.dataset.task))return null;
    if(action==='stage' && !D.stages[s.task]?.[Number(el.dataset.stage)])return null;
    return prompts[action] || null;
  }
  function handle(action,el) {
    let s=current();
    if(s)rememberNode(s);
    const suggested = s && suggestionPrompt(action,el,s);
    if(suggested) {
      if(!input.value.trim())notice('');
      message(s,'user',suggested,{source:'suggestion',action});
    }
    switch(action){
      case 'expand-map':expandMap();return;
      case 'visit-node':if(panel==='idea-map')closeDialog();visitNode(el.dataset.node);return;
      case 'previous-node':if(s)visitNode(ensureJourney(s).nodes.find(n=>n.id===s.journey.active).parent);return;
      case 'new-branch':if(!s)return;persistInput();rememberNode(s);addNode(s,'Nueva exploración');notice('Nueva rama abierta. Escribe otra pregunta o elige una sugerencia del chat.');afterAction(false);return;
      case 'send':send();return;
      case 'new':if($('#workspace-dialog').open)closeDialog();newChat();return;
      case 'history':history();return;
      case 'notebook':notebook();return;
      case 'versions':versions();return;
      case 'demo':demo();return;
      case 'export':exportNotes();return;
      case 'close-dialog':closeDialog();return;
      case 'insert-example':startExampleGuide();return;
      case 'example-next':nextExamplePart();return;
      case 'example-close':closeExampleGuide();input.focus();return;
      case 'starter':chosenTask=el.dataset.task;setInput(D.starters[chosenTask]);notice('Puedes editar o enviar esta idea.');return;
      case 'load-demo':closeDialog();newChat();if(el.dataset.example==='review')startExampleGuide();else setInput(D.examples[el.dataset.example]);return;
      case 'resume':closeExampleGuide();persistInput();state.active=el.dataset.id;s=current();chosenTask=null;dismissed='';promptUndo=null;closeDialog();input.value=s.inputDraft||'';notice('Retomaste tu práctica. El contexto y las notas siguen aquí.');afterAction();sizeInput();return;
      case 'use-prompt':case 'edit-prompt':{
        const raw=detect(input.value),task=chosenTask||((raw==='general'||raw==='ambiguous')?s?.task:raw),p=suggest(input.value,task);if(!p)return;
        promptUndo={before:input.value,after:input.value.trim()+' '+p.add};setInput(promptUndo.after);dismissed=`${task}:${p.key}`;if(s)s.promptUses++;notice(action==='edit-prompt'?'Sugerencia añadida para que la edites antes de enviar.':'Sugerencia añadida; puedes editarla o deshacer.',true);save();return;}
      case 'dismiss-prompt':{const raw=detect(input.value),task=chosenTask||((raw==='general'||raw==='ambiguous')?s?.task:raw),p=suggest(input.value,task);dismissed=`${task}:${p?.key}`;if(s)s.promptDismisses++;renderAssist();save();input.focus();return;}
      case 'undo-prompt':if(promptUndo&&input.value===promptUndo.after){setInput(promptUndo.before);promptUndo=null;notice('Sugerencia retirada. Tu mensaje anterior está intacto.');}else notice('Tu mensaje cambió después de añadir la sugerencia. Puedes editarla directamente para conservar lo que escribiste.');return;
      case 'change-task':$('#task-choice').hidden=!$('#task-choice').hidden;$('#task-choice').innerHTML=`<p>¿Dónde quieres continuar este chat?</p>${actions([btn('assign','Correo en inglés','data-task="email"'),btn('assign','Vocabulario en contexto','data-task="vocab"')])}`;return;
      case 'assign':if(!s)return;s.task=el.dataset.task;s.emailTopic=null;s.pending=null;s.recall=false;s.stage=0;s.stageEvidence=[];$('#task-choice').hidden=true;message(s,'text',`Este chat se organizó en ${D.tasks[s.task].toLowerCase()}. Conservé los mensajes y tus aportes.`,{start:true});break;
      case 'email-lesson':if(!s)return;learnEnglish(s,el.dataset.topic);break;
      case 'email-practice':if(!s||!D.emailLessons[el.dataset.topic])return;s.emailTopic=el.dataset.topic;s.recall=false;s.stage=1;s.pending={type:'language-practice',topic:s.emailTopic,label:'Tu expresión en inglés y una explicación de significado o uso'};message(s,'text',D.emailLessons[s.emailTopic].prompt);break;
      case 'compare':if(!s)return;s.emailTopic=null;s.recall=false;s.helpUsed=true;s.pending={type:'justify',label:'Explica qué cambia en el tono o prueba una comparación'};s.stage=0;message(s,'compare');break;
      case 'model':if(!s)return;s.emailTopic=null;s.recall=false;s.helpUsed=true;s.pending=null;s.stage=0;message(s,'model');break;
      case 'write':if(!s)return;s.emailTopic=null;s.pending={type:'draft',label:'Tu propia frase o correo en inglés'};s.stage=1;s.recall=false;message(s,'text','Escribe una petición o un correo con tus recursos. Puedes incluir a quién te diriges y explicar el tono; no tienes que completar apartados.');break;
      case 'review':if(!s)return;review(s);break;
      case 'accept':case 'reject':{
        if(!s)return;const m=s.messages.find(m=>m.id===el.dataset.id);if(!m||m.status!=='pending')return;
        const decisionPrompt=action==='accept' ? `Aplica esta sugerencia: “${m.after}”.` : `Quiero conservar mi frase: “${m.before}”.`;
        if(action==='accept'){
          if(!s.draft.includes(m.before)){notice('Tu borrador cambió. Revisa la versión actual antes de aplicar esta propuesta.');return;}
          m.previous=s.draft;s.draft=s.draft.replace(m.before,m.after);m.applied=s.draft;s.versions.push({id:id(),label:`Cambio de ${m.category.toLowerCase()}`,text:s.draft,date:new Date().toISOString()});m.status='accepted';
        }else m.status='rejected';
        message(s,'user',decisionPrompt,{source:'suggestion',action});
        message(s,'text',action==='accept'?'Apliqué la sugerencia en el fragmento elegido. El resto de tu correo se conserva.':'Conservé tu frase. Puedes explicar por qué encaja con tu intención.');
        notice(action==='accept'?'Cambio aplicado solo en el fragmento elegido. El resto se conserva.':'Conservaste tu frase. Puedes explicar por qué encaja con tu intención.');break;}
      case 'undo-correction':{
        if(!s)return;const m=s.messages.find(m=>m.id===el.dataset.id);if(!m)return;
        if(m.status==='accepted'){
          if(s.draft!==m.applied){notice('Hay cambios posteriores. Recupera una versión para no perderlos.');versions();return;}
          s.draft=m.previous;s.versions.push({id:id(),label:'Decisión deshecha',text:s.draft,date:new Date().toISOString()});
        }m.status='pending';notice('Decisión deshecha; las versiones anteriores siguen disponibles.');break;}
      case 'restore':{if(!s)return;const v=s.versions.find(v=>v.id===el.dataset.id);if(!v)return;s.draft=v.text;s.versions.push({id:id(),label:'Recuperada de '+v.label,text:v.text,date:new Date().toISOString()});s.messages.filter(m=>m.kind==='correction').forEach(m=>m.status='outdated');addNode(s,'Recuperar versión del correo');renderMessages();renderMap();save();versions();notice('Versión recuperada. Las anteriores se conservan.');return;}
      case 'justify':case 'vocab-explain':if(!s)return;if(s.recall)s.helpUsed=true;s.recall=false;s.stage=action==='vocab-explain'?1:Number(el.dataset.stage??s.stage);s.pending={type:'justify',label:action==='justify'?'Tu explicación del cambio o del tono':'Tu explicación del significado y del contexto'};message(s,'text',action==='justify'?'¿Qué efecto tiene la expresión que elegiste en el significado o en el tono? Puedes mantener tu frase si encaja con tu intención.':'Explica con tus palabras qué acepción encaja y qué pista de la oración permite descartar la otra. Puedes añadir un patrón de uso que quieras recordar.');break;
      case 'reading':if(!s)return;s.task='vocab';s.stage=0;s.pending=null;s.recall=false;message(s,'reading');break;
      case 'pick-word':if(!s)return;s.word=el.dataset.word;s.context=D.words[s.word].context;clue(s);break;
      case 'clue':if(!s)return;clue(s);break;
      case 'definition':if(!s)return;if(s.recall)s.helpUsed=true;s.recall=false;definition(s);break;
      case 'save-word':if(!s)return;if(s.words.includes(el.dataset.word)){s.words=s.words.filter(w=>w!==el.dataset.word);notice('Palabra retirada del repaso. Tus producciones siguen guardadas.');}else{s.words.push(el.dataset.word);notice('Palabra guardada para repasar; guardarla no demuestra que ya la dominas.');}break;
      case 'recall':case 'transfer':case 'repaso':if(!s)return;if(D.emailLessons[el.dataset.topic])s.emailTopic=el.dataset.topic;if($('#workspace-dialog').open)closeDialog();if(action==='repaso'&&s.words.length){s.word=s.words[0];s.context=D.words[s.word].context;}recall(s,action==='transfer');break;
      case 'reveal-support':if(!s)return;s.recall=false;s.helpUsed=true;message(s,'text','El apoyo anterior vuelve a estar disponible para que lo contrastes con tu intento.');notice('Apoyo visible. Se registrará que lo consultaste durante este intento.');break;
      case 'stage':if(!s)return;if(s.recall)s.helpUsed=true;s.recall=false;s.stage=Number(el.dataset.stage);if(s.stage>=2)recall(s,s.stage===3);else if(s.stage===0){if(s.task==='email'){if(D.emailLessons[s.emailTopic])learnEnglish(s,s.emailTopic);else{message(s,'compare');s.pending={type:'justify',label:'Tu comparación del tono'};}}else clue(s);}else{if(s.task==='email'){if(D.emailLessons[s.emailTopic]){s.pending={type:'language-practice',topic:s.emailTopic,label:'Tu expresión en inglés y una explicación de significado o uso'};message(s,'text',D.emailLessons[s.emailTopic].prompt);}else{s.pending={type:'draft',label:'Tu propia frase o correo'};message(s,'text','Prueba tu propia petición. Después puedes contrastar una expresión.');}}else definition(s);}break;
      case 'finish':if(!s)return;if($('#workspace-dialog').open)closeDialog();s.closed=true;s.recall=false;s.pending=null;message(s,'finish',s.evidence.length?'Para la próxima práctica: intenta recuperar una expresión antes de volver a los ejemplos.':'Aún no hay producciones propias guardadas. Puedes retomar más adelante o dejar una duda pendiente.');break;
      case 'reflection':if(!s)return;s.pending={type:'reflection',label:'Una duda o una idea para tu próxima práctica'};message(s,'text','¿Qué quieres comprobar o intentar la próxima vez? Lo guardaremos junto a esta práctica.');break;
      default:return;
    }
    afterAction(true,el.textContent.trim());
  }
  document.addEventListener('click',e=>{const el=e.target.closest('[data-action]');if(el&&!el.disabled)handle(el.dataset.action,el);});
  document.addEventListener('click', e => {
    const retry = e.target.closest('[data-action="retry-llm"]');
    if (!retry) return;
    const s = current(), m = s?.messages.find(m => m.id === retry.dataset.id);
    if (m?.request) void askTutor(s,m.request.history,m.request.context,m);
  });
  input.addEventListener('input',()=>{if(!input.value.trim())closeExampleGuide();dismissed='';notice('');sizeInput();renderAssist();persistInput();});
  input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send();}});
  $('#workspace-dialog').addEventListener('close',()=>{panel='';$('[data-action="history"]').setAttribute('aria-expanded','false');});
  $('#workspace-dialog').addEventListener('click',e=>{if(e.target===$('#workspace-dialog')){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeDialog();}});
  document.querySelectorAll('[data-icon]').forEach(el=>{el.innerHTML=Icons[el.dataset.icon]();});
  $('#map-panel').addEventListener('toggle',()=>{if($('#map-panel').open)scrollMapActive();});
  $('#work-panel').open=true;
  $('#practice-context').open=matchMedia('(min-width:1100px)').matches;
  $('#map-panel').open=matchMedia('(min-width:1100px)').matches;
  load();
  for(const s of state.sessions) {
    const histories=[s.messages,...(s.journey?.nodes||[]).map(n=>n.snapshot?.messages||[])];
    for(const messages of histories) for(const m of messages) {
      presentedReplies.add(m.id);
      if(m.kind==='llm' && m.status==='pending') {m.status='error';m.text='La consulta se interrumpió al cerrar la página. Puedes volver a intentar.';}
    }
  }
  const measureFooter=()=>{
    const style=document.documentElement.style;
    style.setProperty('--footer-height',`${$('.app-footer').getBoundingClientRect().height}px`);
    const room=$('#composer-area').getBoundingClientRect().top-$('#practice-context').getBoundingClientRect().bottom-8;
    style.setProperty('--context-room',`${Math.max(100,room)}px`);
    const mapRoom=$('#composer-area').getBoundingClientRect().top-$('.studio-nav').getBoundingClientRect().bottom-8;
    style.setProperty('--map-room',`${Math.max(100,mapRoom)}px`);
  };
  new ResizeObserver(measureFooter).observe($('.app-footer'));
  new ResizeObserver(measureFooter).observe($('#composer-area'));
  measureFooter();
  state.active=null;render();checkModel();
  // API de inspección del prototipo usada por las pruebas del navegador.
  window.Lingua={getState:()=>clone(state),getViewKey:()=>{const s=current();return s?`${s.id}:${s.journey?.active}:${s.messages.length}:${s.messages.at(-1)?.text?.length||0}`:'inicio';},detect,suggest,reset(){state={version:1,sessions:[],active:null};try{localStorage.removeItem(KEY);}catch(_){}newChat();},send,openDemo:demo};
})();
