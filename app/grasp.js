'use strict';

// Front elevation, in drawing units. Each width is measured at the pads.
const specimens = {
  glass: {half: 44, shape: tumbler(false)},
  filled_glass: {half: 44, shape: tumbler(true)},
  phone: {half: 36, shape: `<rect x="-36" y="-69" width="72" height="138" rx="10" fill="#708699" stroke="#dbe2ec" stroke-width="2"/>
    <rect x="-32" y="-65" width="64" height="129" rx="8" fill="#203944"/>
    <path d="M-30 40L30 -38V4L-12 64H-29Z" fill="#395d68"/>
    <rect x="-12" y="-61" width="24" height="5" rx="3" fill="#0a2028"/>
    <path d="M-10 58h20" stroke="#b3c7cb" stroke-width="2"/>`},
  box: {half: 62, shape: `<rect x="-62" y="-44" width="124" height="88" rx="2" fill="#c89b68" stroke="#efcca1" stroke-width="2"/>
    <path d="M-61 -43l15 -12H53l9 12" fill="#ead1a6" stroke="#efcca1"/>
    <path d="M-12 -44l8 -11h20l-6 11v28l-5 -3l-6 3l-5 -3l-6 3Z" fill="#f0d9ad"/>
    <path d="M26 29V12m-4 5l4 -5l4 5m6 12V12m-4 5l4 -5l4 5" stroke="#665338" stroke-width="2" fill="none"/>`},
  custom: {half: 47, shape: '<rect x="-47" y="-48" width="94" height="96" rx="15" fill="#7693ad" stroke="#cbdff4" stroke-width="2"/>'}
};

function tumbler(filled) {
  return `<path d="M-49 -52Q0 -62 49 -52L39 56Q0 68 -39 56Z" fill="#76b8e0" fill-opacity=".25" stroke="#c9edff" stroke-width="2.4"/>
    ${filled ? '<path d="M-46 -20Q-23 -25 0 -20T46 -20L38 55Q0 66 -38 55Z" fill="#57afdf" fill-opacity=".85"/><ellipse cy="-20" rx="45" ry="4" fill="#b8e9ff"/>' : ''}
    <ellipse cy="-52" rx="49" ry="5.5" fill="#426782" stroke="#c5eaff" stroke-width="2"/>
    <path d="M-40 -39l6 69m66 -69l-2 24" stroke="#e3f6ff" opacity=".7" stroke-width="3" stroke-linecap="round"/>
    <path d="M-36 51q36 8 72 0" fill="none" stroke="#afd9f2" stroke-width="2"/>`;
}

function finger(side) {
  // The inner pad face ends at x=0. Mirror the same hardware for the right jaw.
  return `<g class="finger ${side}"><g transform="scale(${side === 'left' ? 1 : -1} 1)">
    <rect x="-38" y="49" width="41" height="17" rx="3" fill="#9db4cc" stroke="#243b52" stroke-width="2"/>
    <path d="M-34 66h25v51l6 12v65h-20v-61l-11 -15Z" fill="#7f9ab6" stroke="#223b51" stroke-width="2"/>
    <path d="M-28 71h5v40l10 19v57" fill="none" stroke="#d7e7f6" stroke-width="3"/>
    <rect x="-8" y="147" width="8" height="38" rx="2" fill="#263a4e" stroke="#c3d7e9"/>
    <circle cx="-19" cy="84" r="4" fill="#415c76" stroke="#d1dfec"/>
    </g></g>`;
}

function drawGrasp(host, profileId, name, result) {
  const item = specimens[profileId] || specimens.custom;
  const limited = result.status === 'below_baseline' || result.status === 'below_estimate';
  if (host.id === 'resultScene') {
    $('resultSceneTitle').textContent = limited ? 'Forces at the required grip' : 'Forces on the object';
  }
  const left = 240 - item.half, right = 240 + item.half;
  host.style.setProperty('--left-pad', left+'px');
  host.style.setProperty('--right-pad', right+'px');
  const wasOpen=host.querySelector('figure')?.dataset.closed==='false';
  const scale=70/Math.max(result.weight_n,result.per_finger_n);
  const gripLength=result.per_finger_n*scale;
  const weightLength=result.weight_n*scale;
  const weight = force(result.weight_n);
  const inward = force(result.per_finger_n);
  const support = force(result.weight_n/2);
  host.innerHTML = `<figure class="rig" data-closed="true">
    <div class="rig-heading"><span>Front view</span><button type="button" class="cycle">Open jaws</button></div>
    <svg class="rig-art" viewBox="0 0 480 278" role="img" aria-label="Parallel gripper holding ${escapeHTML(name)}. Each finger pushes inward with ${inward} newtons.">
      <path d="M240 0v266" class="axis"/>
      <path d="M223 0h34v20h-34z" fill="#809bb5"/><rect x="204" y="15" width="72" height="12" rx="3" fill="#bacde0"/>
      <path d="M111 26h258l9 9v20H102V35z" fill="#7993ad" stroke="#ccdeee" stroke-width="2"/>
      <rect x="115" y="38" width="250" height="8" rx="2" fill="#344b60"/>
      <path d="M118 50h244" stroke="#afc3d5"/><g fill="#2a4155"><circle cx="112" cy="34" r="2"/><circle cx="368" cy="34" r="2"/></g>
      <g transform="translate(240 165)">${item.shape}</g>
      ${finger('left')}${finger('right')}
      <g fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="3.5">
        <g class="contact-arrows"><path stroke="#ffb57e" d="M${left-gripLength} 168H${left}m-6 -4l6 4l-6 4M${right+gripLength} 168H${right}m6 -4l-6 4l6 4"/>
        <path stroke="#8be7b6" d="M${left+3} 162v-${weightLength/2}m-5 7l5 -7l5 7M${right-3} 162v-${weightLength/2}m-5 7l5 -7l5 7"/>
        </g><path stroke="#92caff" d="M240 177v${weightLength}m-6 -8l6 8l6 -8"/>
      </g>
    </svg>
    <figcaption class="rig-caption" aria-live="polite"></figcaption>
    </figure>
    <div class="force-key">
      <div><span class="grip-key">→←</span><b>${inward} N</b><small>${limited ? 'Required grip per finger' : 'Grip per finger'}</small></div>
      <div><span class="friction-key">↑</span><b>${support} N</b><small>${limited ? 'Required support per finger' : 'Support per finger'}</small></div>
      <div><span class="gravity-key">↓</span><b>${weight} N</b><small>Object weight</small></div>
    </div>`;
  const figure=host.querySelector('figure');
  const button=host.querySelector('button');
  const caption=host.querySelector('figcaption');
  const openText='Jaws open · ready to grasp';
  const closedText = limited
    ? 'Required grip exceeds the supplied limit. Arrows show the modelled forces.'
    : 'Holding · upward friction balances weight';
  function setClosed(close) {
    figure.dataset.closed=String(close);
    button.textContent=close?'Open jaws':'Close jaws';
    caption.textContent=close?closedText:openText;
    const readings=host.querySelectorAll('.force-key b');
    readings[0].textContent=(close ? inward : '0')+' N';
    readings[1].textContent=(close ? support : '0')+' N';
    const closedDescription = limited
      ? `Modelled forces on ${name}. Each finger would need ${inward} newtons inward and ${support} newtons upward. The required total grip exceeds the supplied limit.`
      : `Holding ${name}. Each finger applies ${inward} newtons inward.`;
    host.querySelector('svg').setAttribute('aria-label', close ? closedDescription :
      `Open gripper with ${name} between the pads. No finger contact.`);
  }
  setClosed(!wasOpen);
  button.onclick=()=>setClosed(figure.dataset.closed==='false');
}
