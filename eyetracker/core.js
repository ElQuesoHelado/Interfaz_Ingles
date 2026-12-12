// SPDX-License-Identifier: GPL-3.0-or-later
export const CALIBRATION_POINTS = [[.5,.5],[.1,.1],[.5,.1],[.9,.1],[.9,.5],[.9,.9],[.5,.9],[.1,.9],[.1,.5]];
export const VALIDATION_POINTS = [[.3,.3],[.7,.3],[.5,.5],[.3,.7],[.7,.7]];
export const MAX_SAMPLES = 60000;

// Heuristic limits relative to the individual's calibrated face, not gaze
// correction coefficients or clinical measurements of head orientation.
export const HEAD_POSE_LIMITS = {shift:.35, scale:.20, roll:.22, turn:.14, pitch:.16};

export function extractHeadPose(landmarks, width, height) {
  if (!landmarks || !Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) return null;
  // MediaPipe FaceMesh: outer eye corners, nose tip, bottom of chin.
  const points = [33,263,1,152].map(index => landmarks[index]);
  if (points.some(p => !p || !Number.isFinite(p[0]) || !Number.isFinite(p[1]))) return null;
  const [left,right,nose,chin] = points;
  const dx = right[0]-left[0], dy = right[1]-left[1];
  const span = Math.hypot(dx,dy);
  if (span < 10) return null;
  const x = (left[0]+right[0])/2, y = (left[1]+right[1])/2;
  const relative = p => ({u:((p[0]-x)*dx+(p[1]-y)*dy)/(span*span), v:((p[1]-y)*dx-(p[0]-x)*dy)/(span*span)});
  const n = relative(nose), c = relative(chin);
  return {centerX:x/width, centerY:y/width, scale:span/width,
    roll:Math.atan2(dy,dx), turn:.75*n.u+.25*c.u, pitch:.75*n.v+.25*c.v};
}

export function medianHeadPose(poses) {
  if (!poses.length) return null;
  const reference = poses[0];
  return Object.fromEntries(Object.keys(reference).map(key => {
    const values = poses.map(p => key === 'roll' ? reference.roll + Math.atan2(Math.sin(p.roll-reference.roll),Math.cos(p.roll-reference.roll)) : p[key]).sort((a,b) => a-b);
    const middle = Math.floor(values.length/2);
    return [key, values.length%2 ? values[middle] : (values[middle-1]+values[middle])/2];
  }));
}

export function compareHeadPose(reference, current) {
  if (!reference || !current || !(reference.scale > 0)) return {stable:false, reason:'unavailable'};
  const changes = {
    shift:Math.hypot(current.centerX-reference.centerX,current.centerY-reference.centerY)/reference.scale,
    scale:Math.abs(current.scale/reference.scale-1),
    roll:Math.abs(Math.atan2(Math.sin(current.roll-reference.roll),Math.cos(current.roll-reference.roll))),
    turn:Math.abs(current.turn-reference.turn), pitch:Math.abs(current.pitch-reference.pitch),
  };
  const reason = Object.keys(changes).find(key => !Number.isFinite(changes[key]) || changes[key] > HEAD_POSE_LIMITS[key]);
  return {stable:!reason, reason:reason || null};
}

export function smoothPoint(previous, current, retention) {
  if (!previous) return {x: current.x, y: current.y};
  return {x: previous.x * retention + current.x * (1 - retention), y: previous.y * retention + current.y * (1 - retention)};
}

export function summarizeValidation(groups) {
  const perPoint = groups.map(group => {
    const errors = group.samples.map(p => Math.hypot(p.x - group.x, p.y - group.y));
    return {samples: errors.length, meanError: errors.length ? errors.reduce((a,b) => a+b, 0) / errors.length : null};
  });
  const errors = groups.flatMap(g => g.samples.map(p => Math.hypot(p.x-g.x,p.y-g.y)));
  return {perPoint, samples: errors.length, complete: perPoint.length === 5 && perPoint.every(p => p.samples >= 5), meanError: errors.length ? errors.reduce((a,b) => a+b,0)/errors.length : null};
}

export function regionAt(x, y, rect) {
  if (x < rect.left || x >= rect.right || y < rect.top || y >= rect.bottom) return 'fuera';
  const column = Math.floor((x-rect.left)/rect.width*3);
  const row = Math.floor((y-rect.top)/rect.height*3);
  return `fila_${row+1}_col_${column+1}`;
}

export function samplesToCSV(samples) {
  const columns = ['participant_id','elapsed_ms','timestamp_iso','raw_x','raw_y','smooth_x','smooth_y','normalized_x','normalized_y','viewport_width','viewport_height','in_viewport','region','sample_id','view_id','minute','visit_id','scroll_x','scroll_y','segment_id'];
  const cell = value => `"${String(value).replaceAll('"','""')}"`;
  return '\uFEFF' + [columns.join(','), ...samples.map(s => columns.map(k => cell(s[k] ?? '')).join(','))].join('\r\n');
}

export function formatDuration(milliseconds) {
  const seconds = Math.floor(milliseconds/1000);
  return `${Math.floor(seconds/60).toString().padStart(2,'0')}:${(seconds%60).toString().padStart(2,'0')}`;
}
