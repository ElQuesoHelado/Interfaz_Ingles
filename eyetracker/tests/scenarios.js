async function runScenarios() {
function landmarks({shiftX=0,shiftY=0,scale=1,roll=0,noseX=0,noseY=0,chinY=0} = {}) {
  const points = Array(468).fill(null);
  for (const [index,x,y] of [[33,-60,0],[263,60,0],[1,noseX,40+noseY],[152,0,140+chinY]]) {
    points[index] = [320+shiftX+scale*(x*Math.cos(roll)-y*Math.sin(roll)),200+shiftY+scale*(x*Math.sin(roll)+y*Math.cos(roll)),0];
  }
  return points;
}
const poseOf = options => extractHeadPose(landmarks(options),640,480);
const reference = poseOf();
assert(extractHeadPose(null,640,480)===null,'missing landmarks cannot establish head posture');
assert(extractHeadPose(landmarks(),0,480)===null,'invalid camera dimensions cannot establish head posture');
assert(!compareHeadPose(reference,null).stable,'missing posture is not stable');
assert(compareHeadPose(reference,poseOf({shiftX:3,shiftY:2,roll:.02})).stable,'small head jitter is tolerated');
assert(compareHeadPose(reference,poseOf({chinY:20})).stable,'small isolated chin movement is tolerated');
assert(compareHeadPose(reference,poseOf({shiftX:50})).reason==='shift','lateral translation is detected');
assert(compareHeadPose(reference,poseOf({shiftY:50})).reason==='shift','vertical translation is detected');
assert(compareHeadPose(reference,poseOf({scale:1.3})).reason==='scale','distance change is detected');
assert(compareHeadPose(reference,poseOf({roll:.3})).reason==='roll','head roll is detected');
assert(compareHeadPose(reference,poseOf({noseX:30})).reason==='turn','relative nose movement detects turning');
assert(compareHeadPose(reference,poseOf({noseY:40})).reason==='pitch','relative nose and chin geometry detects vertical tilt');
const doubled=landmarks().map(p=>p ? p.map(value=>value*2) : null);
assert(compareHeadPose(reference,extractHeadPose(doubled,1280,960)).stable,'posture features are invariant to camera resolution');
assert(compareHeadPose({...reference,roll:Math.PI-.01},{...reference,roll:-Math.PI+.01}).stable,'angle wrapping does not create false motion');
const median=medianHeadPose([reference,{...reference,centerX:99},{...reference,centerX:reference.centerX+.001}]);
assert(Math.abs(median.centerX-reference.centerX)<.002,'median reference resists a single outlier');
const p=smoothPoint({x:0,y:0},{x:100,y:200},.5);
assert(p.x===50&&p.y===100,'smoothing');
assert(regionAt(300,200,{left:300,top:200,right:600,bottom:500,width:300,height:300})==='fila_1_col_1','AOI inside');
assert(regionAt(600,200,{left:300,top:200,right:600,bottom:500,width:300,height:300})==='fuera','AOI outside');
assert(summarizeValidation([]).meanError===null,'empty validation cannot pass');
assert(!summarizeValidation([{x:0,y:0,samples:[{x:0,y:0}]}]).complete,'incomplete validation cannot pass');
assert(formatDuration(65000)==='01:05','duration formatting');
assert(samplesToCSV([{participant_id:'P001',region:'a"b'}]).includes('"a""b"'),'CSV quoting');
let training=[],clears=0;
let cameraLandmarks=landmarks();
let cameraEyes=true;
const tracker={async getEyePatches(){return cameraEyes ? {left:{},right:{}} : null;},getPositions(){return cameraLandmarks;}};
const engine={
getTracker(){return tracker;},async clearData(){clears++;training=[];},
getVideoElementCanvas(){return {width:640,height:480};},
recordScreenPosition(x,y){training.push({x,y});},setVideoViewerSize(){},
saveDataAcrossSessions(){return this;},showPredictionPoints(){return this;},showFaceOverlay(){return this;},showFaceFeedbackBox(){return this;},applyKalmanFilter(){return this;},
params:{},setGazeListener(fn){this.listener=fn;return this;},async begin(){await tracker.getEyePatches();},removeMouseEventListeners(){},pause(){},clearGazeListener(){},end(){}
};
state.engine=engine;
await start();
assert(state.ready&&state.participant===1&&state.measure.kind==='calibration','startup automatically calibrates');
assert(clears===1,'new participant clears old calibration');
cameraEyes=false;
await tracker.getEyePatches();
assert(state.headPose===null&&!state.eyes,'missing face discards stale nose and chin landmarks');
cameraEyes=true;
await tracker.getEyePatches();
assert(state.headPose!==null&&state.eyes,'fresh face restores posture extraction');
state.eyes=false;
now+=100;state.frameAt=now;onGaze(null);
assert(training.length===0,'no eyes cannot train');
state.eyes=true;
let guard=0;
while(state.measure && guard++<300){
now+=200;state.frameAt=now;
const m=state.measure;
onGaze(m.kind==='validation'?{x:m.x,y:m.y}:null);
}
assert(guard<300,'automatic calibration and validation finish');
assert(training.length===45,'45 calibration samples preserve all 9 points within 50-click window');
assert(state.calibrated&&state.lastValidation.passed,'independent validation passes for exact gaze');
assert(state.lastValidation.samples>=25,'each validation point has enough samples');
assert(state.headReference!==null,'calibration captures an individual head reference');
toggleRecording();
assert(state.recording,'valid calibration enables recording');
now+=200;state.frameAt=now;onGaze({x:450,y:350});
assert(state.samples.length===1&&state.samples[0].participant_id==='P001','recording has participant ID');
assert(state.heat.length===1,'heatmap records gaze in study area');
now+=200;state.frameAt=now;onGaze({x:-100,y:-200});
assert(state.samples[1].raw_x===-100&&!state.samples[1].in_viewport,'offscreen coordinates preserved without clamping');
const beforeMovement=state.samples.length;
state.headPose=poseOf({shiftX:50});
now+=200;state.frameAt=now;onGaze({x:450,y:350});
assert(state.recording&&state.calibrated&&state.samples.length===beforeMovement,'transient movement skips samples without invalidating calibration');
state.headPose=reference;
now+=200;state.frameAt=now;onGaze({x:450,y:350});
assert(state.recording&&state.samples.length===beforeMovement+1,'returning immediately to reference resumes samples');
state.headPose=poseOf({shiftX:50});
for(let i=0;i<6;i++){now+=200;state.frameAt=now;onGaze({x:450,y:350});}
assert(!state.recording&&!state.calibrated&&state.headInvalidated,'sustained motion stops recording and invalidates calibration');
assert(state.samples.length===beforeMovement+1,'no moved-head samples enter CSV');
state.headPose=reference;
now+=200;state.frameAt=now;onGaze({x:450,y:350});
toggleRecording();
assert(!state.recording&&!state.calibrated,'returning after sustained movement still requires recalibration');
stopRecording();
const saved=state.samples.length;
await newPerson();
assert(state.participant===2&&!state.calibrated&&training.length===0,'changing participant resets model');
assert(state.headReference===null&&!state.headInvalidated,'changing participant resets the posture reference');
assert(state.samples.length===saved,'changing participant preserves tagged records');
guard=0;
while(state.measure && guard++<600){
now+=200;state.frameAt=now;
const m=state.measure;
onGaze(m.kind==='validation'?{x:-5000,y:-5000}:null);
}
assert(guard<600&&!state.calibrated,'bad validation refuses recording after bounded retry');
assert(clears===3,'failed validation retries once with a fresh model');
toggleRecording();
assert(!state.recording,'failed calibration cannot record');
await beginCalibration();
for(let i=0;i<10;i++){now+=200;state.frameAt=now;onGaze(null);}
assert(state.headReference!==null&&training.length>0,'new calibration establishes a fresh head reference');
const beforeBadTraining=training.length;
state.headPose=poseOf({scale:1.3});
for(let i=0;i<6;i++){now+=200;state.frameAt=now;onGaze(null);}
assert(!state.measure&&!state.calibrated&&state.headInvalidated,'sustained posture change cancels calibration');
assert(training.length===beforeBadTraining,'posture change cannot contaminate calibration samples');
state.headPose=reference;
await beginCalibration();
state.headPose=null;
for(let i=0;i<12;i++){now+=200;state.frameAt=now;onGaze(null);}
assert(training.length===0&&state.measure!==null,'missing nose and chin cannot train calibration');
state.headPose=reference;
cancelMeasurement();
assert(!state.measure&&!state.calibrated,'cancelling calibration invalidates model');
await beginCalibration();
guard=0;
while(state.measure?.kind==='calibration' && guard++<200){now+=200;state.frameAt=now;onGaze(null);}
assert(state.measure?.kind==='validation','posture reference persists into independent validation');
state.headPose=poseOf({roll:.3});
for(let i=0;i<6;i++){now+=200;state.frameAt=now;onGaze({x:600,y:400});}
assert(!state.measure&&!state.calibrated&&state.headInvalidated,'head movement cancels validation before it can pass');
await stop();
assert(!state.ready&&!state.calibrated,'stopping camera resets tracking state');
assert(state.headReference===null&&state.headPose===null,'stopping camera clears head posture state');
return checks;
}
