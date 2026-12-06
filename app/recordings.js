'use strict';
const modelNames = [['mamdani_fuzzy','Mamdani fuzzy detector'],['decision_tree','Decision tree']];
let recordings;
const runSelect = $('runSelect');
const sampleSelect = $('sampleSelect');
function showFrame() {
  const frames = recordings.runs[runSelect.value];
  const index = Number(sampleSelect.value) - 1;
  const frame = frames[index];
  $('frameNumber').textContent = (index+1).toLocaleString()+' of '+frames.length.toLocaleString();
  sampleSelect.setAttribute('aria-valuetext', $('frameNumber').textContent);
  $('referenceLabel').textContent = frame[0] ? 'Slip' : 'No slip';
  $('frameModels').innerHTML = modelNames.map(([key,name],i)=>{
    const model=recordings.models[key];
    const score=frame[i+1];
    const alarm=score>=model.threshold;
    const correct = alarm === Boolean(frame[0]);
    const outcome = correct ? 'Correct' : alarm ? 'False alarm' : 'Missed slip';
    const style = correct ? 'correct' : alarm ? 'false-alarm' : 'missed';
    return `<tr><th scope="row">${name}</th><td>${score.toFixed(5)}</td><td>${model.threshold.toFixed(5)}</td><td>${alarm?'Slip':'No slip'}</td><td class="outcome ${style}">${outcome}</td></tr>`;
  }).join('');
}
function showRun() {
  const frames=recordings.runs[runSelect.value];
  sampleSelect.max=frames.length;
  sampleSelect.value=1;
  $('runStats').innerHTML=modelNames.map(([key,name],i)=>{
    let slip=0, hits=0, falseAlarms=0;
    for(const frame of frames){
      const alarm=frame[i+1]>=recordings.models[key].threshold;
      slip+=frame[0];
      if(alarm && frame[0]) hits++;
      if(alarm && !frame[0]) falseAlarms++;
    }
    return `<tr><th scope="row">${name}</th><td>${hits} / ${slip}</td><td>${slip-hits}</td><td>${falseAlarms} / ${frames.length-slip}</td></tr>`;
  }).join('');
  showFrame();
}
async function openRecordings() {
  $('estimator').hidden=true;
  $('recordings').hidden=false;
  $('showGrips').setAttribute('aria-pressed','false');
  $('showSlips').setAttribute('aria-pressed','true');
  if(recordings) return;
  try {
    const response=await fetch('/api/recordings');
    if(!response.ok) throw new Error('Saved results are unavailable. Extract the complete project and reopen GripLab.');
    const data=await response.json();
    if(!Object.keys(data.runs).length) throw new Error('There are no saved test samples.');
    recordings=data;
    runSelect.replaceChildren(...Object.keys(data.runs).map(run=>new Option(run.split('/').slice(-2).join(' / '),run)));
    $('replayControls').hidden=false;
    const trials = Object.values(data.runs);
    const samples = trials.reduce((total, trial) => total + trial.length, 0);
    $('replayStatus').textContent = `${trials.length} held-out grasps · ${samples.toLocaleString()} recorded samples`;
    showRun();
  } catch(error) { $('replayStatus').textContent=error.message; }
}
$('showSlips').onclick=openRecordings;
$('showGrips').onclick=()=>{
  $('recordings').hidden=true; $('estimator').hidden=false;
  $('showGrips').setAttribute('aria-pressed','true'); $('showSlips').setAttribute('aria-pressed','false');
};
runSelect.onchange=showRun;
sampleSelect.oninput=showFrame;


$('tactileForm').onsubmit=async event=>{
  event.preventDefault();
  const button=event.target.querySelector('button');
  button.disabled=true;
  try {
    const response=await fetch('/api/classify-slip',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({shear_normal_ratio:Number($('shearRatio').value),
                           relative_shear_change:Number($('shearChange').value)})});
    const data=await response.json();
    if(!response.ok) throw new Error(data.error || 'Scoring failed.');
    const featureNames = {shear_normal_ratio: 'shear-to-normal ratio', relative_shear_change: 'relative shear change'};
    const clipped = (data.clipped_features || []).map(key => featureNames[key] || key);
    const message = `${data.label} · score ${data.score.toFixed(6)} · cutoff ${data.threshold.toFixed(6)}`;
    $('liveScore').textContent = clipped.length
      ? message + '. Scoring used the training-range limit for ' + clipped.join(' and ') + '.'
      : message;
  } catch(error) {
    $('liveScore').textContent=error.message;
  } finally {
    button.disabled=false;
  }
};
