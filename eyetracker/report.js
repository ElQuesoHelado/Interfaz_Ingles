// SPDX-License-Identifier: GPL-3.0-or-later
// Pure report functions. Times are active recording time (pauses excluded).
export function selectSamples(samples, {participant, view, from = 0, to = Infinity}) {
  return samples.filter(s => s.participant_id === participant && (view == null || view === 'all' || String(s.view_id) === String(view)) && s.elapsed_ms >= from && s.elapsed_ms < to);
}

export function groupVisits(samples) {
  const visits = [];
  const counts = new Map();
  let group = null;
  const finish = () => {
    if (group && group.end - group.start >= 120) {
      const number=(counts.get(group.participant)||0)+1;
      counts.set(group.participant,number);
      visits.push({...group,number});
    }
  };
  for (const s of samples) {
    if (!s.in_viewport || s.region === 'controles') {finish();group=null;continue;}
    const same = group && group.participant === s.participant_id && group.view === s.view_id && group.segment === s.segment_id && s.elapsed_ms - group.end <= 250 && Math.hypot(s.raw_x - group.x, s.raw_y - group.y) <= 55;
    if (!same) {
      finish();
      group = {participant:s.participant_id, view:s.view_id, segment:s.segment_id, start:s.elapsed_ms, end:s.elapsed_ms, x:s.raw_x, y:s.raw_y, nx:s.normalized_x, ny:s.normalized_y, count:1, sampleIds:[s.sample_id]};
    } else {
      group.count++;
      group.x += (s.raw_x-group.x)/group.count;
      group.y += (s.raw_y-group.y)/group.count;
      group.nx += (s.normalized_x-group.nx)/group.count;
      group.ny += (s.normalized_y-group.ny)/group.count;
      group.end = s.elapsed_ms;
      group.sampleIds.push(s.sample_id);
    }
  }
  finish();
  return visits;
}

export function densityPixels(samples, width, height, radius = 10) {
  const density = new Float32Array(width*height);
  // Extend the cool, translucent fringe without enlarging the hot core.
  const outerRadius = radius * 1.15;
  let peak = 0;
  for (let i=0;i<samples.length;i++) {
    const s=samples[i];
    if (!s.in_viewport || s.region === 'controles') continue;
    const x=s.normalized_x*width, y=s.normalized_y*height;
    const next=samples[i+1];
    // Cap gaps: a lost face must not turn into sustained attention.
    const weight=next ? Math.min(100,Math.max(1,next.elapsed_ms-s.elapsed_ms))/50 : 1;
    for(let yy=Math.max(0,Math.floor(y-outerRadius)); yy<Math.min(height,Math.ceil(y+outerRadius)); yy++) {
      for(let xx=Math.max(0,Math.floor(x-outerRadius)); xx<Math.min(width,Math.ceil(x+outerRadius)); xx++) {
        const d=((xx-x)**2+(yy-y)**2)/(radius*radius);
        if(d>1.15**2)continue;
        const at=yy*width+xx;
        density[at]+=Math.exp(-d*4.5)*weight;
        peak=Math.max(peak,density[at]);
      }
    }
  }
  const pixels=new Uint8ClampedArray(width*height*4);
  const colors=[[46,109,246],[0,201,224],[57,209,133],[250,215,60],[249,118,39],[224,42,56]];
  if(!peak)return pixels;
  for(let i=0;i<density.length;i++) {
    if(!density[i])continue;
    const intensity=density[i]/peak;
    if(intensity<.008)continue;
    const position=Math.min(colors.length-1,intensity*(colors.length-1));
    const low=Math.floor(position),high=Math.min(colors.length-1,low+1),mix=position-low;
    for(let c=0;c<3;c++)pixels[i*4+c]=colors[low][c]*(1-mix)+colors[high][c]*mix;
    const edgeFade=Math.min(1,(intensity-.008)/.012);
    pixels[i*4+3]=Math.round(210*Math.min(1,Math.sqrt(intensity*5))*edgeFade);
  }
  return pixels;
}
