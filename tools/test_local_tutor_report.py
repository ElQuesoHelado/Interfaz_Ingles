"""Firefox integration: real DOM/canvas, simulated LLM and gaze samples."""
from pathlib import Path
import re
from browser_capture import capture

ROOT=Path(__file__).resolve().parents[1]
integration=(ROOT/'eyetracker/integration.js').read_text()
integration=re.sub(r'^import .+;\n','',integration,flags=re.M)
integration=integration.replace('import.meta.url',repr((ROOT/'eyetracker/integration.js').as_uri()))
sources='\n'.join((ROOT/f'eyetracker/{name}.js').read_text().replace('export ','') for name in ('core','report'))
tests=r'''
(async()=>{
  let checks=0;
  const check=(value,name)=>{if(!value)throw Error(name);checks++;};
  const tick=async()=>{for(let i=0;i<12;i++)await Promise.resolve();};
  const calls=[];
  let fail=false;
  window.fetch=async(path,options)=>{
    if(path==='/api/health')return {ok:true,json:async()=>({ready:true})};
    calls.push(JSON.parse(options.body));
    if(fail)return {ok:false,json:async()=>({error:'Modelo desconectado'})};
    return {ok:true,json:async()=>({text:'Prueba “I agree”. <img src=x onerror=alert(1)>'})};
  };
  Lingua.reset();
  check(document.querySelector('#tutor-mode').value==='examples','mock mode is default');
  document.querySelector('#tutor-mode').value='local';
  document.querySelector('#tutor-mode').dispatchEvent(new Event('change'));
  const send=text=>{document.querySelector('#chat-input').value=text;Lingua.send();};
  send('¿Cómo puedo pedir apuntes en inglés?');
  await tick();
  let session=Lingua.getState().sessions[0];
  check(session.messages.at(-1).status==='done','LLM reply persisted');
  check(calls[0].messages.at(-1).role==='user','user request reaches backend');
  check(!document.querySelector('#chat-messages img'),'model output safely escaped');
  fail=true;send('Explica could');await tick();
  check(document.querySelector('[data-action="retry-llm"]'),'failed request offers retry');
  check(document.querySelector('#chat-messages').textContent.includes('Modelo desconectado'),'explicit error visible');
  fail=false;document.querySelector('[data-action="retry-llm"]').click();await tick();
  session=Lingua.getState().sessions[0];
  check(session.messages.filter(m=>m.kind==='user').length===2,'retry does not duplicate user messages');
  check(session.messages.at(-1).status==='done','retry generates answer');
  check(calls[1].messages.some(m=>m.role==='assistant'&&m.content.includes('I agree')),'history sent to model');
  check(document.documentElement.scrollWidth<=innerWidth,'chat fits viewport');
  const previousCalls=calls.length;
  document.querySelector('#tutor-mode').value='examples';
  document.querySelector('#tutor-mode').dispatchEvent(new Event('change'));
  document.querySelector('[data-action="new"]').click();
  send(TutorData.examples.request);
  check(document.querySelector('.card.language-lesson .comparison'),'mock response preserves original cards and comparisons');
  check(calls.length===previousCalls,'mock response does not call Qwen');
  check(Lingua.getState().sessions.length===2,'switching mode preserves existing conversations');

  state.participant=1;state.elapsed=61000;
  const make=(id,time,x=.4,y=.45,extra={})=>({sample_id:id,participant_id:'P001',view_id:1,segment_id:1,elapsed_ms:time,raw_x:x*innerWidth,raw_y:y*innerHeight,normalized_x:x,normalized_y:y,viewport_width:innerWidth,viewport_height:innerHeight,in_viewport:true,region:'fila_2_col_2',...extra});
  state.samples=[...Array(20)].map((_,i)=>make(i+1,i*50));
  state.samples.push(make(21,30000,.8,.8),make(22,60000,.7,.35),make(23,60150,.7,.35));
  state.samples.push(make(24,500,.1,.1,{participant_id:'P002'}));
  state.samples.push(make(25,500,.2,.7,{view_id:2}),make(26,650,.2,.7,{view_id:2}));
  syncReportOptions(true);refreshReport();
  check($('report-view').value==='all'&&reportSelection().length===25,'full route is selected by default and combines views');
  $('report-view').value='2';$('report-view').dispatchEvent(new Event('change'));
  check(reportSelection().length===2,'individual view remains available');
  $('report-view').value='all';refreshReport();
  check($('report-person').options.length===2,'participants available');
  check($('report-minute').options.length===3,'first and second minute available');
  const canvas=$('report-canvas'),ctx=canvas.getContext('2d');
  check(ctx.getImageData(0,0,1,1).data[3]===0,'unobserved corner stays transparent');
  const hot=ctx.getImageData(Math.floor(.4*canvas.width),Math.floor(.45*canvas.height),1,1).data;
  check(hot[0]>hot[2]&&hot[3]>0,'dense cluster has warm color');
  $('report-minute').value='1';$('report-minute').dispatchEvent(new Event('change'));
  check(reportSelection().length===2,'second minute selects its samples only');
  $('report-mode').value='path';refreshReport();
  check($('visit-list').textContent.includes('Mirada 2'),'numbering preserved across minute filter');
  $('report-from').value='65';$('report-to').value='60';applyReportRange();
  check($('report-error').textContent.length>0&&reportRange.from===60000,'invalid range cannot replace selection');
  $('report-all').click();check(reportSelection().length===25,'all interval restored across views for selected participant');
  state.recording=true;setGazeVisible(false);
  check(state.recording&&$('gaze-dot').hidden&&!$('show-gaze').checked,'hide point keeps recording');
  check($('visibility').textContent==='Mostrar punto','visibility button reflects hidden state');
  setGazeVisible(true);check(state.recording&&$('show-gaze').checked,'point can be re-enabled without stopping recording');
  state.recording=false;setPanel(true);
  check($('heat-radius').value==='150'&&$('heat-radius').max==='300','heatmap starts larger and allows extra coverage');
  resizeHeatmap();
  state.recording=true;updateControls();
  check(!$('show-result').disabled&&!$('show-heat').disabled,'overlay controls remain available while recording');
  $('hide-result').click();
  check(!$('heatmap').hidden&&state.recording,'floating button shows map without stopping recording');
  $('hide-result').click();
  check($('heatmap').hidden&&state.recording,'floating button hides map without stopping recording');
  stopRecording();
  check(!$('show-result').disabled,'stopped recording enables overlay button');
  $('report-view').value='1';refreshReport();
  const sampleCount=state.samples.length;
  $('show-result').click();
  check(!$('heatmap').hidden&&!$('hide-result').hidden&&$('panel').hidden,'overlay button displays map and closes panel');
  check($('report-person').value==='P001'&&$('report-view').value==='1','overlay preserves selected participant and view');
  check(!state.recording&&state.samples.length===sampleCount,'overlay never restarts or modifies recording');
  const overlay=$('heatmap');
  check(overlay.getContext('2d').getImageData(Math.floor(.4*overlay.width),Math.floor(.45*overlay.height),1,1).data[3]>0,'recorded heat is painted over interface');
  $('report-view').value='all';refreshReport();
  check(overlay.getContext('2d').getImageData(Math.floor(.2*overlay.width),Math.floor(.7*overlay.height),1,1).data[3]>0,'overlay also paints samples from another view');
  $('hide-result').click();setPanel(true);
  $('report-from').value='60';$('report-to').value='60.2';$('report-apply').click();
  check(!$('heatmap').hidden&&$('panel').hidden&&reportSelection().length===2,'apply interval directly displays selected period on interface');
  check(overlay.getContext('2d').getImageData(Math.floor(.2*overlay.width),Math.floor(.7*overlay.height),1,1).data[3]===0,'interval excludes heat from another time');
  check(overlay.getContext('2d').getImageData(Math.floor(.7*overlay.width),Math.floor(.35*overlay.height),1,1).data[3]>0,'interval paints its own heat');
  const originalClick=HTMLAnchorElement.prototype.click;
  const originalPNG=HTMLCanvasElement.prototype.toDataURL;
  let downloaded=null,exportCanvas=null;
  try {
    HTMLAnchorElement.prototype.click=function(){downloaded={name:this.download,url:this.href};};
    HTMLCanvasElement.prototype.toDataURL=function(...args){exportCanvas=this;return originalPNG.apply(this,args);};
    check(!$('export-png').disabled,'PNG export enabled for the chosen interval');
    $('export-png').click();
  } finally {
    HTMLAnchorElement.prototype.click=originalClick;
    HTMLCanvasElement.prototype.toDataURL=originalPNG;
  }
  check(downloaded?.name.includes('P001-todo-60s-60-2s-')&&downloaded.name.endsWith('.png'),'PNG filename identifies participant, route and applied interval');
  check(downloaded.url.startsWith('data:image/png;base64,'),'download contains encoded PNG');
  const png=Uint8Array.from(atob(downloaded.url.split(',')[1]),c=>c.charCodeAt(0));
  check(png.slice(0,8).join(',')==='137,80,78,71,13,10,26,10','export is a valid PNG file');
  const header=new DataView(png.buffer);
  check(header.getUint32(16)===innerWidth&&header.getUint32(20)===innerHeight,'PNG preserves recorded viewport resolution');
  const pngContext=exportCanvas.getContext('2d');
  check(pngContext.getImageData(0,0,1,1).data[3]===0,'PNG background is transparent');
  check(pngContext.getImageData(Math.floor(.2*exportCanvas.width),Math.floor(.7*exportCanvas.height),1,1).data[3]===0,'PNG excludes samples outside the applied interval');
  check(pngContext.getImageData(Math.floor(.7*exportCanvas.width),Math.floor(.35*exportCanvas.height),1,1).data[3]>0,'PNG includes selected heat even when report shows numbered path');
  check(reportRange.from===60000&&reportRange.to===60200&&$('report-mode').value==='path','PNG export preserves filters and visualization');
  $('hide-result').click();$('hide-result').click();
  check(reportRange.from===60000&&reportRange.to===60200&&reportSelection().length===2,'hide and show preserve selected interval');
  state.recording=true;updateControls();
  state.samples.push(make(27,60100,.7,.35));refreshReport();
  check(!$('heatmap').hidden&&state.recording&&reportSelection().length===3,'live updates retain visible map and interval');
  state.samples.pop();stopRecording();$('report-all').click();
  check(reportSelection().length===25&&!$('heatmap').hidden,'all time restores accumulated heat without hiding map');
  $('heat-radius').value='30';$('heat-radius').dispatchEvent(new Event('input'));
  const coverage=()=>{
    const pixels=overlay.getContext('2d').getImageData(0,0,overlay.width,overlay.height).data;
    let count=0;for(let i=3;i<pixels.length;i+=4)if(pixels[i])count++;
    return count;
  };
  const smaller=coverage();
  $('heat-radius').value='300';$('heat-radius').dispatchEvent(new Event('input'));
  check(coverage()>smaller&&$('heat-radius-value').textContent==='300 px','larger point covers more interface area');
  check(state.samples.length===sampleCount,'changing coverage preserves original samples');
  $('heat-radius').value='150';$('heat-radius').dispatchEvent(new Event('input'));
  $('hide-result').click();
  check($('heatmap').hidden&&!$('hide-result').hidden&&$('hide-result').getAttribute('aria-pressed')==='false','floating button stays available after hiding overlay');
  $('show-result').click();window.dispatchEvent(new Event('scroll'));
  check(!$('heatmap').hidden&&reportSelection().length===25,'scrolling keeps the full accumulated route visible');
  send('Otra consulta para cambiar la pantalla');
  paintHeatmap();
  check(!$('heatmap').hidden&&reportSelection().length===25,'chat changes preserve the accumulated map');
  clearData();
  check($('export-png').disabled,'PNG export disabled when no samples remain');
  check($('heatmap').hidden&&!$('show-result').disabled&&!state.samples.length,'clearing data hides overlay but keeps toggle available');
  $('hide-result').click();
  check(!$('heatmap').hidden&&!state.recording,'map can be shown before any samples exist');
  check(overlay.getContext('2d').getImageData(0,0,overlay.width,overlay.height).data.every(v=>v===0),'empty map never retains old heat');
  $('hide-result').click();
  setPanel(true);
  $('report-mode').value='heat';refreshReport();
  $('report-title')?.scrollIntoView();
  $('report-canvas').scrollIntoView({block:'center'});
  check(document.documentElement.scrollWidth<=innerWidth,'report fits viewport');
  dump('LOCAL_TUTOR_REPORT_PASS '+checks+'\n');
})().catch(error=>{dump('LOCAL_TUTOR_REPORT_FAIL '+error.stack+'\n');document.body.textContent=error.stack;});
'''

if __name__=='__main__':
    code='(()=>{\n'+sources+'\n'+integration+'\n'+tests+'\n})();'
    for width in (1440,390,320):
        log=capture(code,f'/tmp/lingua-local-report-{width}.png',width,1000)
        lines=[line for line in log.splitlines() if 'LOCAL_TUTOR_REPORT_' in line]
        print(width,'\n'.join(lines))
        assert any('LOCAL_TUTOR_REPORT_PASS' in line for line in lines),log[-5000:]
