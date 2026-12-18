// Photosynthesis lesson player.
//
// The lesson follows a fixed structure (lessons/photosynthesis.json): the complete process (ISL
// video + animation together), one chapter per idea, key words, recap. Each section has a diagram scene, a caption with
// the important words highlighted, and an ISL slot.
//
// Safety and language rules
// - A section's ISL is ONE recording authored by a signer (the ISLRTC explanation today, an
//   interpreter's recording later) or nothing. While a step has no interpreter recording the
//   page says so; the avatar never strings dictionary signs together to fake a sentence.
// - Key words can be watched one at a time, only when the student taps them.
// - Only motion copied from real ISLRTC recordings that passed every technical check is played.
// - Until an interpreter verifies a sign, the page says "Draft".
// - Students never see the recorded videos; only ?review=1 shows them, for the interpreter.

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { showScene, setBeat, showGallery } from './scenes.js?v=6';
import { ICONS } from './icons.js?v=3';
import { SyncPlayer, lightStage, fmt } from './process.js?v=6';

const ROOT = '../';                       // registry paths are relative to the project root
// Always the current bake (the browser would otherwise keep an old copy without new signs).
// ?avatar=v3 loads the motion-pipeline bake (anatomical finger limits, smoothing) for review;
// the default stays avatar.glb until an interpreter has compared the two.
const AVATAR_PARAM = new URLSearchParams(location.search).get('avatar');
const AVATAR_FILE = AVATAR_PARAM === 'v3' ? 'avatar_v3.glb' : 'avatar.glb';
// Default: Divya's signing videos (sign_videos/index.json, Gemini Omni copies of ISLRTC videos, Draft).
// ?avatar=3d (or ?avatar=v3) plays the Blender avatar instead.
const VIDEO_MODE = !['3d', 'v3'].includes(AVATAR_PARAM);
let signVideos = {};                      // sign_id -> {file, seconds, copies_islrtc, status}
// One source of truth for signs (media/sign_reference.json, measured 18 Dec 2026): which word signs
// really appear in the complete-process video, where, and which part of the take to play. The
// lesson chapter, the dictionary and the complete video all show the same take for these words.
let signRef = { words: {}, not_in_complete_video: {} };
const refBySign = (id) => Object.values(signRef.words).find((w) => w.sign === id) || null;
const IDLE_VIDEO = 'water';               // its first frame is the signer standing still
const AVATAR_URL = ROOT + 'avatar/' + AVATAR_FILE + '?t=' + Date.now();
const LESSON_URL = 'lessons/photosynthesis.json';
const IDLE_CLIP = 'idle';                 // a real signer's neutral standing pose

const $ = (id) => document.getElementById(id);
const REVIEW = new URLSearchParams(location.search).get('review') === '1';
if (REVIEW) { $('review-banner').hidden = false; document.body.classList.add('review'); }

// ---------- 3D stage ----------

const canvas = $('avatar');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, 1, 0.05, 50);
const controls = new OrbitControls(camera, canvas);
controls.enablePan = false;

// Soft, even, front-weighted light: faces and hands must read clearly (facial grammar, handshapes).
scene.add(new THREE.HemisphereLight(0xffffff, 0x8a86a0, 2.0));
const key = new THREE.DirectionalLight(0xffffff, 2.2);
key.position.set(1, 2.5, 2.5);
scene.add(key);
const fill = new THREE.DirectionalLight(0xffffff, 1.0);
fill.position.set(-1.5, 1.5, 3);
scene.add(fill);
// Rim light from behind and above: a bright edge on fingers and arms so they separate from
// the dark T-shirt when the hands are in front of the body.
const rim = new THREE.DirectionalLight(0xfff4e8, 2.6);
rim.position.set(-1.2, 2.2, -2.5);
scene.add(rim);
const rim2 = new THREE.DirectionalLight(0xe8f0ff, 1.6);
rim2.position.set(1.4, 1.6, -2.2);
scene.add(rim2);

let mixer = null;
let clips = new Map();
let current = null;
let timing = {};                          // sign_id -> {start, end} seconds (clip_timing.json)
const clock = new THREE.Clock();
const SIGN_FADE = 0.28;                   // seconds, idle <-> sign, eased in and out

function resize() {
  const { clientWidth: w, clientHeight: h } = canvas;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  frameView();
}
window.addEventListener('resize', resize);
new ResizeObserver(() => resize()).observe(canvas);     // the stage follows the picture's height

// Crossfade with a smoothstep curve (three.js's own crossfade is linear: a visible start/stop).
let fading = null;
const smoothstep = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };

function updateFade(dt) {
  if (!fading) return;
  fading.t += dt;
  const w = smoothstep(fading.t / fading.duration);
  fading.to.setEffectiveWeight(w);
  if (fading.from) fading.from.setEffectiveWeight(1 - w);
  if (fading.t >= fading.duration) {
    if (fading.from && fading.from !== fading.to) fading.from.stop();
    fading = null;
  }
}

// ---------- voice (for hearing teachers only) ----------
// The lesson is for Deaf students: everything is in ISL signs, captions and pictures. A spoken
// voice (tools/make_narration.py) can be switched on for a hearing teacher; it is off by default.
// No lip-sync: removed 13 Nov 2026 (school feedback). Mouth shapes driven by a voice were not
// accurate and replaced the ISLRTC signer's own ISL mouth movements; the avatar keeps the signer's face.
const narrations = {};           // lang -> index.json
let narration = { audio: null };

async function loadNarrations() {
  for (const lang of ['kn', 'en']) {
    try {
      const r = await fetch(`audio/${lang}/index.json`, { cache: 'no-store' });
      if (r.ok) narrations[lang] = await r.json();
    } catch { /* not generated */ }
  }
  const select = $('narration');
  const names = { kn: 'ಕನ್ನಡ (Kannada)', en: 'English' };
  for (const lang of Object.keys(narrations)) {
    select.append(Object.assign(document.createElement('option'), { value: lang, textContent: names[lang] || lang }));
  }
  select.value = '';                                   // off by default
  const note = $('narration-note');
  if (lesson?.narration?.translation_status) {
    note.hidden = false;
    note.textContent = 'Kannada text: ' + lesson.narration.translation_status;
  }
}

function stopNarration() {
  if (narration.audio) narration.audio.pause();
  narration = { audio: null };
}

// Starts this section's narration; resolves with its length in ms (0 if none).
async function startNarration(id) {
  stopNarration();
  const lang = $('narration').value;
  const entry = lang && narrations[lang]?.sections[id];
  if (!entry) return 0;
  const audio = new Audio(`audio/${lang}/${entry.audio}`);
  audio.playbackRate = speed();
  audio.preservesPitch = true;
  narration = { audio };
  try { await audio.play(); } catch { narration = { audio: null }; return 0; }
  return (entry.duration * 1000) / speed();
}

function loop() {
  requestAnimationFrame(loop);
  const dt = clock.getDelta() * speed();
  if (mixer) {
    mixer.update(dt);
    updateFade(dt);
    // A sign stops at the end of its movement (the rest frames after it are skipped) and the
    // avatar eases back to idle.
    if (current && current.userData?.end !== undefined && current.time >= current.userData.end && !fading) playIdle();
  }
  controls.update();
  renderer.render(scene, camera);
}

let model = null;
async function loadAvatar() {
  try {
    const gltf = await new GLTFLoader().loadAsync(AVATAR_URL);
    model = gltf.scene;
    scene.add(model);
    mixer = new THREE.AnimationMixer(model);
    clips = new Map(gltf.animations.map((c) => [c.name, c]));
    playIdle();
    mixer.update(0);
    frameView();
  } catch (err) {
    console.warn('No avatar model:', err.message);
    $('no-model').hidden = false;
  }
}

function bonePosition(suffix) {
  let found = null;
  model.traverse((o) => { if (!found && o.isBone && o.name.endsWith(suffix)) found = o; });
  return found ? found.getWorldPosition(new THREE.Vector3()) : null;
}

// Framing measured on the ISLRTC videos (median over the signs): shoulders at 48% of the picture
// height from the top, hips at the bottom edge (99%). So the picture is (shoulder - hip) / 0.51
// tall, from just above the head down to the hips, which makes the hands as large as in the
// dictionary videos. Signing space: at least 1.6 shoulder widths each side of the middle.
// "Hands close-up" is tighter but keeps the whole face (facial grammar).
const ISLRTC = { shoulder: 0.48, hip: 0.99 };

function frameView() {
  if (!model) return;
  model.updateMatrixWorld(true);
  model.traverse((o) => { if (o.isSkinnedMesh) o.skeleton.update(); });
  const head = new THREE.Box3().setFromObject(model).max.y;
  const ls = bonePosition('LeftArm'), rs = bonePosition('RightArm');
  const lh = bonePosition('LeftUpLeg'), rh = bonePosition('RightUpLeg');
  if (!ls || !rs || !lh || !rh) return;
  const shoulder = (ls.y + rs.y) / 2, hip = (lh.y + rh.y) / 2;
  const shoulderWidth = ls.distanceTo(rs);
  const close = $('closeup').checked;
  let view, centreY;
  if (close) {
    const top = head + 0.04 * (head - hip), bottom = shoulder - 0.5 * (shoulder - hip);
    view = top - bottom;
    centreY = (top + bottom) / 2;
  } else {
    view = (shoulder - hip) / (ISLRTC.hip - ISLRTC.shoulder);
    centreY = shoulder - (0.5 - ISLRTC.shoulder) * view;          // shoulder sits 48% from the top
  }
  view = Math.max(view, (3.2 * shoulderWidth) / camera.aspect);
  const centre = new THREE.Vector3((ls.x + rs.x) / 2, centreY, (ls.z + rs.z) / 2);
  const distance = view / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
  controls.target.copy(centre);
  camera.position.set(centre.x, centre.y, centre.z + distance);
  camera.near = distance / 50;
  camera.far = distance * 20;
  camera.updateProjectionMatrix();
  // For checking the framing: the shoulder width on screen as a fraction of the picture height
  // (ISLRTC videos: about 0.36).
  const a = ls.clone().project(camera), b = rs.clone().project(camera);
  window.ISL_FRAME = { shoulderWidthOfHeight: Math.abs(a.x - b.x) / 2 * camera.aspect };
}

function play(name, { once }) {
  if (!mixer || !clips.has(name)) return false;
  const action = mixer.clipAction(clips.get(name));
  const span = once ? timing[name] : undefined;
  action.reset();
  action.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat);
  action.clampWhenFinished = once;
  action.time = span ? span.start : 0;
  action.userData = span ? { end: span.end } : {};
  action.play();
  if (current && current !== action) {
    action.setEffectiveWeight(0);
    fading = { from: current, to: action, t: 0, duration: SIGN_FADE };
  } else {
    action.setEffectiveWeight(1);
  }
  current = action;
  return true;
}

function playIdle() {
  if (current && current.getClip().name === IDLE_CLIP) return;
  if (!play(IDLE_CLIP, { once: false }) && current) {
    current.stop();
    current = null;
  }
}

// Seconds the sign's movement lasts (without the skipped rest frames), at 1x.
function signSeconds(id) {
  const span = timing[id];
  return span ? span.end - span.start : clips.get(id).duration;
}

// ---------- signs ----------

const bySign = new Map();       // sign_id -> registry entry

// Real ISLRTC motion that passed extraction QC and retargeting. Not yet interpreter-verified = draft.
function canPlay(id) {
  if (VIDEO_MODE) return Boolean(id && signVideos[id]);
  const st = bySign.get(id)?.stages;
  return Boolean(id && clips.has(id) && st && st.motion_extraction_passed && st.retargeting_passed);
}

function isDraft(id) {
  return bySign.get(id)?.status !== 'VERIFIED';
}

function showReference(id) {
  if (!REVIEW) return;
  const sign = bySign.get(id);
  const video = $('ref-video');
  if (sign?.review_reference_video) {
    video.src = ROOT + sign.review_reference_video;
    $('ref-credit').textContent = `${sign.english_term}: ${sign.source.attribution}`;
    $('reference').hidden = false;
  }
}

const termName = (id) => (bySign.get(id)?.english_term || id).replace(/ \((Sign 2|Academic)\)$/, '');

// ---------- lesson ----------
// Each chapter (lessons/photosynthesis.json) is about one idea: the Sun, soil, water, the leaf,
// chlorophyll, carbon dioxide, oxygen ... It is played like a short teaching video:
//   1. the idea's ISLRTC sign, once, as a single word (shown with the word on screen);
//   2. the ISL explanation, if a real recording exists (never assembled from dictionary signs);
//   3. numbered steps: each step changes the animated picture (scenes.js), shows its caption in
//      English and Kannada, and shows word cards (word, meaning, picture). The step's main word is
//      signed by the avatar, on its own, with its card lit up; words without a checked ISLRTC
//      sign are shown as picture cards. (Voice narration only if a hearing teacher turns it on.)

let lesson = null;
let index = 0;                  // current section
let beat = 1;                   // current step in the section (1-based)
let run = 0;                    // bumping it cancels whatever is playing
let lastSign = null;            // for "Replay sign"
let view = 'lesson';            // lesson | signs | quiz (tabs)
let playing = false;
const done = new Set();         // chapters finished (shown in the chapter list)

// Remember where the student stopped, their speed and finished chapters (this browser only).
const store = {
  get(k, d) { try { const v = localStorage.getItem('isl-' + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem('isl-' + k, JSON.stringify(v)); } catch { /* private mode */ } },
};

// Where to look: a Deaf student cannot watch the picture and the signer at the same time, so the
// lesson shows the picture first ("Watch the picture"), then the avatar signs ("Watch the signs").
// (Idea from the ISL-STEM-Bridge2 version, 24 Nov 2026.)
function cue(where) {
  $('picture-frame').classList.toggle('on', where === 'picture');
  $('sign-frame').classList.toggle('on', where === 'signs');
}
// The word being signed, under the avatar.
const glossFor = (sign) => Object.values(lesson?.glossary || {}).find((g) => g.sign === sign)?.en || termName(sign);
function setGloss(text) { $('gloss').textContent = text ? text.toUpperCase() : ''; }

const speed = () => Number($('speed').value) || 1;
const wait = (ms, token) => new Promise((done) => setTimeout(() => done(token === run), ms));
const section = () => lesson.sections[index];
const beatsOf = (s) => s.beats?.length || 1;

// Caption text with the section's key words highlighted (no HTML from the lesson is trusted).
function setCaption(text, emphasis = []) {
  const el = $('lesson-caption');
  el.replaceChildren();
  const words = [...emphasis].sort((a, b) => b.length - a.length).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
  if (!words.length) { el.textContent = text; return; }
  const re = new RegExp(`\\b(${words.join('|')})\\b`, 'gi');
  let last = 0;
  for (const m of text.matchAll(re)) {
    el.append(text.slice(last, m.index));
    const mark = document.createElement('mark');
    mark.textContent = m[0];
    el.append(mark);
    last = m.index + m[0].length;
  }
  el.append(text.slice(last));
}

function renderNav() {
  const nav = $('section-nav');
  nav.replaceChildren(...lesson.sections.map((s, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    const num = document.createElement('i');
    num.textContent = done.has(s.id) && i !== index ? '✓' : i + 1;
    b.append(num, s.heading);
    if (s.kn_heading) b.title = s.kn_heading;
    if (i === index) b.setAttribute('aria-current', 'step');
    if (done.has(s.id)) b.classList.add('done');
    b.addEventListener('click', () => { stop(); setView('lesson'); index = i; beat = 1; render(); });
    return b;
  }));
}

function renderConcept(s, activeSign) {
  const box = $('concept');
  const c = s.concept;
  box.hidden = !c;
  if (!c) return;
  $('concept-term').textContent = c.term;
  $('concept-kn').textContent = c.kn || '';
  const btn = $('concept-sign');
  const ok = c.sign && canPlay(c.sign);
  btn.hidden = !ok;
  btn.classList.toggle('now', ok && activeSign === c.sign);
  btn.onclick = ok ? () => playOne(c.sign) : null;
  // Sign status and reasons are for the team (review mode); students just see the button or not.
  const why = $('concept-why');
  why.hidden = !REVIEW;
  why.textContent = ok
    ? (isDraft(c.sign) ? 'ISLRTC sign · draft, not yet checked by an interpreter' : 'ISLRTC sign · checked by an interpreter')
    : 'No checked ISL sign yet: ' + (c.why || 'no quality-checked recording.');
}

function islStatus(s) {
  const el = $('isl-status');
  el.hidden = !s.isl;
  if (!s.isl) return;
  if (!REVIEW) {                         // students: only a short line when a real ISL explanation plays
    el.hidden = !(s.isl.status === 'available' && canPlay(s.isl.sign));
    el.className = 'isl-status available';
    el.textContent = VIDEO_MODE
      ? 'ISL signing video made to copy the ISLRTC (Indian Sign Language Research and Training Centre) sign. Draft: not yet checked by an interpreter.'
      : 'ISL explanation by ISLRTC (Indian Sign Language Research and Training Centre)';
    return;
  }
  if (s.isl.status === 'available' && canPlay(s.isl.sign)) {
    el.className = 'isl-status available';
    el.textContent = `ISL explanation by the ${s.isl.author}` + (s.isl.note ? ` (${s.isl.note})` : '') +
      (isDraft(s.isl.sign) ? '. Draft: not yet checked by an interpreter.' : '. Checked by an interpreter.');
  } else {
    el.className = 'isl-status awaiting';
    el.textContent = 'The ISL explanation of these steps is coming: an ISL interpreter will record it. ' +
      'Until then, watch the picture, read the captions and tap the signs.';
    if (REVIEW) el.textContent += ' [Team: what to record is in INTERPRETER_RECORDING_SHEET.md' +
      (s.isl.note ? '; ' + s.isl.note : '') + ']';
  }
}

// Words of the current step (or chapter): picture, word in English and Kannada, meaning, and
// the ISL sign when a checked ISLRTC recording exists (played on its own, one word at a time).
const wordsOf = (s) => s.beats?.[beat - 1]?.words || s.words || [];
const mainWord = (s) => wordsOf(s).find((w) => canPlay(lesson.glossary?.[w]?.sign));

function wordCard(id, activeSign, onSign) {
  const g = lesson.glossary[id];
  const signed = canPlay(g.sign);
  const card = document.createElement('div');
  card.className = 'word-card' + (signed ? ' signed' : '') + (signed && g.sign === activeSign ? ' now' : '');
  card.innerHTML = `<svg viewBox="0 0 100 100" aria-hidden="true">${ICONS[g.icon] || ''}</svg>`;
  const text = document.createElement('div');
  text.className = 'word-text';
  for (const [cls, t, lang] of [['w-en', g.en], ['w-kn', g.kn, 'kn'], ['w-mean', g.meaning], ['w-mean-kn', g.meaning_kn, 'kn']]) {
    const el = document.createElement('span');
    el.className = cls;
    el.textContent = t;
    if (lang) el.lang = lang;
    text.append(el);
  }
  card.append(text);
  const ref = signed ? refBySign(g.sign) : null;
  if (ref) {
    const note = Object.assign(document.createElement('small'), { className: 'w-same' });
    note.textContent = `Same sign as in the complete video (${fmt(ref.complete_video[0])})`;
    text.append(note);
  } else if (signed && REVIEW && signRef.not_in_complete_video?.[g.sign]) {
    const note = Object.assign(document.createElement('small'), { className: 'w-nosign' });
    note.textContent = 'Not in the complete video: ISLRTC copy, needs interpreter check';
    text.append(note);
  }
  if (signed) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = '✋ Sign';
    b.setAttribute('aria-label', `Watch the ISL sign for ${g.en}`);
    b.addEventListener('click', () => onSign(g.sign));
    card.append(b);
  } else if (REVIEW) {
    const tag = document.createElement('small');
    tag.className = 'w-nosign';
    tag.textContent = 'no ISL sign yet';
    card.append(tag);
  }
  return card;
}

function renderWords(s, activeSign) {
  const list = $('key-terms-list');
  const words = wordsOf(s).filter((w) => lesson.glossary?.[w]);
  list.replaceChildren(...words.map((id) => wordCard(id, activeSign, (sign) => playOne(sign))));
  list.classList.toggle('all', s.kind === 'key_terms');
  $('key-terms').hidden = !words.length;
  $('key-terms-label').textContent = s.kind === 'key_terms'
    ? 'All words · ✋ = watch the ISL sign'
    : 'Words';
}

function renderSteps(s) {
  const el = $('steps');
  const n = s.beats?.length || 0;
  el.hidden = n < 2;
  el.replaceChildren(...Array.from({ length: n }, (_, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = i + 1;
    b.setAttribute('aria-label', `Step ${i + 1}`);
    if (i + 1 === beat) b.setAttribute('aria-current', 'step');
    if (i + 1 < beat) b.className = 'done';
    b.addEventListener('click', () => { stop(); beat = i + 1; render(); });
    return b;
  }));
}

function render(activeSign = null) {
  const s = section();
  renderNav();
  renderProcess(s);
  if (s.kind === 'process') { store.set('chapter', index); return; }
  const svg = $('diagram');
  const step = s.beats?.[beat - 1];
  if (step?.gallery) showGallery(svg, `${s.id}.${beat}`, step.gallery);   // examples
  else {
    showScene(svg, s.scene || 'recap');
    // The picture's own step number: example (gallery) steps do not count.
    setBeat(svg, s.beats ? s.beats.slice(0, beat).filter((b) => !b.gallery).length : 99);
  }
  $('lesson-part').textContent = `${s.heading}${s.kn_heading ? ' · ' + s.kn_heading : ''}`;
  setCaption(step ? step.text : s.caption, s.emphasis);
  const kn = $('lesson-caption-kn');
  const knText = step ? step.kn : (s.kn ? [s.kn.caption, ...(s.kn.points || [])].join(' ') : '');
  kn.textContent = knText;
  kn.hidden = !knText;
  const points = $('recap-points');
  points.replaceChildren(...(s.points || []).map((p) => Object.assign(document.createElement('li'), { textContent: p })));
  points.hidden = !s.points;
  renderConcept(s, activeSign);
  renderSteps(s);
  islStatus(s);
  renderWords(s, activeSign);
  $('lesson-prev').disabled = index === 0 && beat === 1;
  const last = index === lesson.sections.length - 1;
  $('lesson-next').disabled = last && beat >= beatsOf(s);
  // At the end of a chapter the Next button pulses; before a chapter starts, a big ▶ sits on the picture.
  $('lesson-next').classList.toggle('pulse', !playing && !last && beat >= beatsOf(s));
  $('bigplay').hidden = playing || beat !== 1 || view !== 'lesson';
  $('replay').disabled = !lastSign;
  store.set('chapter', index);
}

async function performSign(id, token) {
  if (!canPlay(id)) return 0;               // no quality-checked ISLRTC motion: skip, never fake
  lastSign = id;
  if (view === 'lesson') render(id);
  showReference(id);
  cue('signs');
  setGloss(glossFor(id));
  let ms, ok;
  if (VIDEO_MODE) {
    const r = refBySign(id);
    ms = ((r ? r.play[1] - r.play[0] : signVideos[id].seconds) * 1000) / speed() + 400;
    playVideo(id);
    ok = await wait(ms, token);
  } else {
    play(id, { once: true });
    ms = ((signSeconds(id) + SIGN_FADE) * 1000) / speed() + 200;
    ok = await wait(ms, token);
  }
  setGloss('');
  cue(null);
  if (!ok) return null;
  if (view === 'lesson') render();
  if (!VIDEO_MODE) playIdle();
  return ms;
}

// Video mode: the sign's video plays once and stops on its last frame (the signer at rest).
function playVideo(id) {
  const v = $('sign-video');
  const src = signVideos[id].file;
  if (!v.src.endsWith(src)) v.src = src;
  v.playbackRate = speed();
  v.currentTime = refBySign(id)?.play[0] ?? 0;      // skip only the still frames before the sign
  v.play().catch(() => {});
}

function showIdleVideo() {
  const v = $('sign-video');
  if (!signVideos[IDLE_VIDEO]) return;
  v.src = signVideos[IDLE_VIDEO].file;
  v.addEventListener('loadeddata', () => { v.currentTime = 0; }, { once: true });
}

// ---------- complete process: ISL video + animation on one clock (process.js) ----------
// One SyncPlayer and one pair of <video> elements. On the complete-process chapter they play the
// whole explanation; in a component chapter (Sun, Water, ...) the same block moves into that chapter
// and plays only its own part. Changing chapter or tab always pauses it first.
let sync = null;
let syncMap = null;
let syncChapter = null;                   // the section id the block is set up for
let syncSeen = new Set();                 // stages already watched (ticks on the stage buttons)
const STAGE_ORDER = ['intro', 'plant', 'sun', 'soil', 'water', 'leaf', 'chlorophyll', 'co2', 'food', 'oxygen', 'growth', 'light', 'end'];

async function setupProcess() {
  try { syncMap = await (await fetch('media/process_sync.json', { cache: 'no-store' })).json(); } catch { syncMap = null; }
  if (!syncMap) return;
  try { signRef = await (await fetch('media/sign_reference.json', { cache: 'no-store' })).json(); } catch { /* keep empty */ }
  const isl = $('sync-isl'), anim = $('sync-anim');
  isl.src = syncMap.isl.file;
  anim.src = syncMap.animation.file;
  sync = new SyncPlayer({ isl, animation: anim, map: syncMap, onUpdate: syncUI });
  sync.setRate(speed());
  $('sync-play').addEventListener('click', () => sync.toggle());
  $('sync-restart').addEventListener('click', () => sync.restart());
  $('sync-seek').addEventListener('input', (e) => sync.seek(sync.range[0] + Number(e.target.value)));
  for (const el of [isl, anim]) el.addEventListener('click', () => sync.toggle());
  $('process-next').addEventListener('click', () => { stop(); index = 1; beat = 1; render(); scrollTo({ top: 0, behavior: 'smooth' }); });
  $('chapter-video-whole').addEventListener('click', () => { stop(); index = 0; beat = 1; render(); scrollTo({ top: 0, behavior: 'smooth' }); });
  // Stage buttons: each jumps both videos to the start of that part.
  const stages = STAGE_ORDER.filter((st) => sync.stageRanges[st]);
  $('sync-stages').replaceChildren(...stages.map((st, i) => {
    const info = syncMap.stages[st] || { label: st };
    const li = document.createElement('li');
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.stage = st;
    b.innerHTML = '<i></i><span></span> <small lang="kn"></small>';
    b.querySelector('i').textContent = i + 1;
    b.querySelector('span').textContent = info.label;
    b.querySelector('small').textContent = info.label_kn || '';
    b.addEventListener('click', () => { sync.seek(sync.stageRanges[st][0]); sync.play(); });
    li.append(b);
    return li;
  }));
  sync.apply(true);
}

function syncUI({ t, range, playing, stage, waiting }) {
  const len = range[1] - range[0];
  const seek = $('sync-seek');
  seek.max = len.toFixed(2);
  if (document.activeElement !== seek) seek.value = (t - range[0]).toFixed(2);
  $('sync-time').textContent = `${fmt(t - range[0])} / ${fmt(len)}`;
  $('sync-play').textContent = playing ? '❚❚ Pause' : (t >= range[1] - 0.05 && t > range[0] ? '↻ Play again' : '▶ Play both');
  const word = sync.map.word;
  const info = word ? { en: `ISL sign: ${word.en}`, kn: word.kn } : (syncMap.stages[stage] || {});
  $('sync-caption').textContent = info.en || '';
  $('sync-caption-kn').textContent = info.kn || '';
  for (const cap of [$('sync-caption'), $('sync-caption-kn')]) cap.classList.toggle('off', !$('captions').checked);
  // While one video waits for the other, point the student to the side that is still moving.
  const holdIsl = playing && waiting.isl && !waiting.animation;
  const holdAnim = playing && waiting.animation && !waiting.isl;
  $('sync-isl-side').classList.toggle('waiting', holdIsl);
  $('sync-anim-side').classList.toggle('watch', holdIsl);
  $('sync-anim-side').classList.toggle('waiting', holdAnim);
  $('sync-isl-side').classList.toggle('watch', holdAnim);
  if (playing) syncSeen.add(stage);
  for (const b of $('sync-stages').querySelectorAll('button')) {
    if (b.dataset.stage === stage) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
    b.classList.toggle('done', syncSeen.has(b.dataset.stage) && b.dataset.stage !== stage);
  }
  const lit = t <= range[0] + 0.01 && !playing && range[0] === 0 ? 'intro' : stage;
  lightStage($('process-map'), lit);
  lightStage(document.querySelector('.equation'), lit);
  if (!word && range[0] === 0 && playing && t >= sync.duration - 0.05 && lesson) { done.add('process'); store.set('done', [...done]); }
}

// Show the process page, or put this chapter's part of the video under the chapter.
// A chapter whose word sign really appears in the complete video (media/sign_reference.json) plays
// that sign with the matching stretch of the animation; the other chapters play their signed
// sentence from the complete video (their word boundaries are not marked yet: interpreter).
function useIsl(file, poster) {
  const isl = $('sync-isl');
  if (!isl.getAttribute('src') || isl.getAttribute('src') !== file) {
    isl.poster = poster || '';
    isl.src = file;
  }
}
function wordFor(chapterId) {
  return Object.values(signRef.words || {}).find((w) => w.chapter === chapterId && signVideos[w.sign]) || null;
}
function renderProcess(s) {
  const isProcess = s.kind === 'process' && view === 'lesson';
  document.body.classList.toggle('process-mode', isProcess);
  $('process-view').hidden = !isProcess;
  const stages = (syncMap?.chapters || {})[s.id];
  const word = view === 'lesson' && !isProcess ? wordFor(s.id) : null;
  const showPart = view === 'lesson' && !isProcess && sync && (word || stages);
  $('chapter-video').hidden = !showPart;
  if (!sync || syncChapter === s.id) return;
  syncChapter = s.id;
  sync.pause();
  if (isProcess) {
    $('process-host').append($('sync-block'));
    useIsl(syncMap.isl.file, 'media/process_isl_poster.jpg');
    if (sync.map !== syncMap) sync.load(syncMap);
    sync.setRange(0, sync.duration);
  } else if (word) {
    $('chapter-host').append($('sync-block'));
    useIsl(word.take);
    sync.load({ word, parts: [{ stage: (stages || [])[0] || s.id, isl: word.play, animation: word.animation }] });
    sync.setRange(0, sync.duration);
    $('chapter-video-title').textContent = 'The ISL sign and the picture';
    $('chapter-video-title-kn').textContent = '· ಐಎಸ್‌ಎಲ್ ಸಂಜ್ಞೆ ಮತ್ತು ಚಿತ್ರ';
    $('chapter-video-where').textContent = `${word.en} · ${word.kn} — the same sign as at ${fmt(word.complete_video[0])} in the complete video`;
  } else if (showPart) {
    $('chapter-host').append($('sync-block'));
    useIsl(syncMap.isl.file, 'media/process_isl_poster.jpg');
    if (sync.map !== syncMap) sync.load(syncMap);
    const r = stages.map((st) => sync.stageRanges[st]).filter(Boolean);
    sync.setRange(Math.min(...r.map((x) => x[0])), Math.max(...r.map((x) => x[1])));
    const n = STAGE_ORDER.filter((st) => sync.stageRanges[st]).indexOf(stages[0]) + 1;
    const info = syncMap.stages[stages[0]] || {};
    $('chapter-video-title').textContent = 'This part in the full video';
    $('chapter-video-title-kn').textContent = '· ಪೂರ್ಣ ವೀಡಿಯೊದಲ್ಲಿ ಈ ಭಾಗ';
    $('chapter-video-where').textContent = `Part ${n} of the complete process: ${info.label || ''} · ${info.label_kn || ''} — a signed sentence`;
  }
}

// One vocabulary sign, on request.
async function playOne(id, times = 1) {
  const token = ++run;
  setPlaying(false);
  stopNarration();
  for (let i = 0; i < times; i++) {
    if ((await performSign(id, token)) === null) return;
    if (i < times - 1 && !(await wait(500, token))) return;
  }
}

// Reading time for a caption: about 3.5 words a second at 1x, at least 4 seconds.
const readingMs = (text) => Math.max(4000, (text.split(/\s+/).length / 3.5) * 1000) / speed();

async function playSection(s, token, fromBeat) {
  if (s.kind === 'process') {
    render();
    if (!sync) return true;
    sync.setRange(0, sync.duration);
    const ended = await sync.playToEnd();
    if (!ended || token !== run) return false;
    done.add(s.id);
    store.set('done', [...done]);
    return true;
  }
  if (fromBeat === 1) {
    // 1. The idea's sign, as one word.
    if (s.concept?.sign && canPlay(s.concept.sign)) {
      if ((await performSign(s.concept.sign, token)) === null) return false;
      if (!(await wait(500, token))) return false;
    }
    // 2. A real ISL explanation, when there is one (and it is not the same clip just shown).
    if (s.isl?.status === 'available' && s.isl.sign !== s.concept?.sign) {
      if ((await performSign(s.isl.sign, token)) === null) return false;
    }
  }
  if (!s.beats) {
    render();
    const spoken = await startNarration(s.id);
    if (token !== run) return false;
    const text = s.caption + ' ' + (s.points || []).join(' ');
    return wait(Math.max(readingMs(text), spoken + 400), token);
  }
  // 3. The steps.
  for (beat = fromBeat; beat <= s.beats.length; beat++) {
    render();
    const spoken = await startNarration(`${s.id}.${beat}`);
    if (token !== run) return false;
    // The step's main word in ISL, on its own (skipped when it is the sign just shown for the chapter).
    let signed = 0;
    const w = mainWord(s);
    const sign = w && lesson.glossary[w].sign;
    cue('picture');                                           // 1. watch the picture (and caption)
    if (sign && !(beat === 1 && sign === s.concept?.sign)) {
      const look = 2200 / speed();
      if (!(await wait(look, token))) return false;
      signed = await performSign(sign, token);                // 2. watch the sign
      if (signed === null) return false;
      signed += look;
      cue('picture');
    }
    if (!(await wait(Math.max(readingMs(s.beats[beat - 1].text) - signed, spoken + 700 - signed, 1500), token))) return false;
  }
  beat = s.beats.length;
  cue(null);
  done.add(s.id);
  store.set('done', [...done]);
  return true;
}

// Plays from this chapter to the end of the lesson; stops after the chapter when `once`.
async function playFrom(start, fromBeat = 1, once = false) {
  const token = ++run;
  setPlaying(true);
  for (index = start; index < lesson.sections.length; index++) {
    if (!(await playSection(section(), token, index === start ? fromBeat : 1))) return;
    if (once) break;
    if (index < lesson.sections.length - 1) beat = 1;
  }
  index = Math.min(index, lesson.sections.length - 1);
  setPlaying(false);
}

function setPlaying(on) {
  playing = on;
  $('lesson-play').textContent = on ? '■ Stop' : '▶ Play';
  $('lesson-play').dataset.playing = on ? '1' : '';
  if (lesson && view === 'lesson') render();
}

function stop() {
  run++;
  sync?.pause();
  setPlaying(false);
  stopNarration();
  setGloss('');
  cue(null);
  if (VIDEO_MODE) $('sign-video').pause(); else playIdle();
}

function step(dir) {
  stop();
  const s = section();
  if (dir > 0) {
    if (beat < beatsOf(s)) beat++;
    else if (index < lesson.sections.length - 1) { index++; beat = 1; }
  } else if (beat > 1) beat--;
  else if (index > 0) { index--; beat = beatsOf(section()); }
  render();
}

$('lesson-play').addEventListener('click', () => {
  if ($('lesson-play').dataset.playing) return stop();
  const atEnd = index >= lesson.sections.length - 1 && beat >= beatsOf(section());
  playFrom(atEnd ? 0 : index, atEnd ? 1 : beat);
  if (atEnd) beat = 1;
});
$('lesson-prev').addEventListener('click', () => step(-1));
$('lesson-next').addEventListener('click', () => step(1));
$('replay').addEventListener('click', () => lastSign && playOne(lastSign));
$('captions').addEventListener('change', () => {
  for (const cap of [$('sync-caption'), $('sync-caption-kn')]) cap.classList.toggle('off', !$('captions').checked);
  $('lesson-caption').classList.toggle('off', !$('captions').checked);
  $('lesson-caption-kn').classList.toggle('off', !$('captions').checked);
});
$('narration').addEventListener('change', stopNarration);
$('closeup').addEventListener('change', frameView);
$('bigplay').addEventListener('click', () => playFrom(index, 1));

// Speed (remembered): one setting for the signing everywhere. The synced pair always changes
// together (SyncPlayer.setRate); the dictionary sign video follows it too. Only the browser's
// playbackRate changes: the video files are never altered.
const SPEEDS = [[0.5, 'Very slow'], [0.75, 'Slow'], [1, 'Normal'], [1.25, 'Slightly fast'], [1.5, 'Fast'], [2, 'Very fast']];
function setSpeed(v) {
  v = Number(v);
  if (!SPEEDS.some(([s]) => s === v)) v = 1;
  if (sync && !sync.setRate(v)) v = sync.rate;          // browser refused: keep what works
  try { $('sign-video').playbackRate = v; } catch { /* unsupported: stays as it was */ }
  $('speed').value = String(v);
  for (const m of document.querySelectorAll('.speed-menu')) {
    m.querySelector('.speed-btn').textContent = `${v}×`;
    m.querySelector('.speed-btn').setAttribute('aria-label', `Signing speed ${v}×`);
    for (const o of m.querySelectorAll('[role=option]')) o.setAttribute('aria-selected', String(Number(o.dataset.s) === v));
  }
  store.set('speed', v);
}
function speedMenu(host) {
  const box = document.createElement('div');
  box.className = 'speed-menu';
  const btn = Object.assign(document.createElement('button'), { type: 'button', className: 'speed-btn', textContent: '1×' });
  btn.setAttribute('aria-haspopup', 'listbox');
  btn.setAttribute('aria-expanded', 'false');
  btn.title = 'Signing speed';
  const list = document.createElement('ul');
  list.setAttribute('role', 'listbox');
  list.hidden = true;
  for (const [v, label] of SPEEDS) {
    const li = document.createElement('li');
    li.setAttribute('role', 'option');
    li.tabIndex = 0;
    li.dataset.s = v;
    li.innerHTML = `<b>${v}×</b> <span>${label}</span>`;
    list.append(li);
  }
  const close = () => { list.hidden = true; btn.setAttribute('aria-expanded', 'false'); };
  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    const open = list.hidden;
    for (const m of document.querySelectorAll('.speed-menu ul')) m.hidden = true;
    list.hidden = !open;
    btn.setAttribute('aria-expanded', String(open));
    if (open) list.querySelector('[aria-selected=true]')?.focus();
  });
  list.addEventListener('click', (e) => { const o = e.target.closest('[role=option]'); if (o) { setSpeed(o.dataset.s); close(); btn.focus(); } });
  list.addEventListener('keydown', (e) => {
    const o = e.target.closest('[role=option]');
    if (e.key === 'Escape') { close(); btn.focus(); }
    else if ((e.key === 'Enter' || e.key === ' ') && o) { e.preventDefault(); setSpeed(o.dataset.s); close(); btn.focus(); }
    else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); (e.key === 'ArrowDown' ? o?.nextElementSibling : o?.previousElementSibling)?.focus(); }
  });
  document.addEventListener('click', (e) => { if (!box.contains(e.target)) close(); });
  box.append(btn, list);
  host.append(box);
}
for (const host of document.querySelectorAll('[data-speed-menu]')) speedMenu(host);

// ---------- tabs: Lesson / Signs / Quiz ----------
function setView(v) {
  if (!['lesson', 'signs', 'quiz'].includes(v)) v = 'lesson';
  if (v !== view) stop();
  view = v;
  document.body.dataset.view = v;
  if (v !== 'lesson') { document.body.classList.remove('process-mode'); $('process-view').hidden = true; $('chapter-video').hidden = true; }
  $('picture-frame').hidden = v !== 'lesson';
  $('view-signs').hidden = v !== 'signs';
  $('view-quiz').hidden = v !== 'quiz';
  for (const a of document.querySelectorAll('.tabs a')) {
    if (a.dataset.v === v) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  }
  if (location.hash.slice(1) !== v) history.replaceState(null, '', '#' + v);
  if (v === 'signs') renderSignWall();
  if (v === 'quiz') showQuestion();
  if (v === 'lesson' && lesson) render();
}
window.addEventListener('hashchange', () => setView(location.hash.slice(1)));

// Sign wall: every word with a checked ISLRTC sign; the avatar signs it twice, to copy.
function renderSignWall() {
  const ids = Object.keys(lesson.glossary).filter((id) => canPlay(lesson.glossary[id].sign));
  $('sign-wall').replaceChildren(...ids.map((id) => {
    const card = wordCard(id, null, (sign) => { markNow(card); playOne(sign, 2).then(() => card.classList.remove('now')); });
    return card;
  }));
  function markNow(card) { for (const c of $('sign-wall').children) c.classList.toggle('now', c === card); }
}

// Picture quiz: answers are pictures; the avatar signs the question's key word (one ISLRTC sign).
let qi = 0, qRight = 0, qTried = false;
function showQuestion() {
  const quiz = lesson.quiz || [];
  $('qdots').replaceChildren(...quiz.map((_, i) => Object.assign(document.createElement('i'), { className: i < qi ? 'ok' : i === qi ? 'cur' : '' })));
  $('qmsg').textContent = '';
  $('qmsg').className = 'qmsg';
  if (qi >= quiz.length) {
    $('qtext').textContent = `Quiz finished: ${qRight} of ${quiz.length} right first time.`;
    $('qtext-kn').textContent = `ರಸಪ್ರಶ್ನೆ ಮುಗಿಯಿತು: ${quiz.length}ರಲ್ಲಿ ${qRight} ಮೊದಲ ಪ್ರಯತ್ನದಲ್ಲೇ ಸರಿ.`;
    $('qopts').replaceChildren();
    $('qsign').hidden = true;
    $('qnext').hidden = false;
    $('qnext').textContent = 'Start the quiz again';
    $('qnext').onclick = () => { qi = 0; qRight = 0; showQuestion(); };
    return;
  }
  const q = quiz[qi];
  qTried = false;
  $('qtext').textContent = q.q;
  $('qtext-kn').textContent = q.kn;
  const g = lesson.glossary[q.word];
  const sign = g && canPlay(g.sign) ? g.sign : null;
  $('qsign').hidden = !sign;
  $('qsign').textContent = sign ? `✋ Sign: ${g.en}` : '';
  $('qsign').onclick = () => sign && playOne(sign);
  $('qnext').hidden = true;
  $('qopts').replaceChildren(...q.options.map((o) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.innerHTML = `<svg viewBox="0 0 100 100" aria-hidden="true">${ICONS[o.icon] || ''}</svg>`;
    const en = Object.assign(document.createElement('span'), { className: 'o-en', textContent: o.en });
    const kn = Object.assign(document.createElement('span'), { className: 'o-kn', textContent: o.kn, lang: 'kn' });
    b.append(en, kn);
    b.addEventListener('click', () => answer(b, o));
    return b;
  }));
  if (sign) playOne(sign);
}
function answer(btn, o) {
  if (!$('qnext').hidden) return;
  if (o.correct) {
    if (!qTried) qRight++;
    btn.classList.add('right');
    $('qmsg').className = 'qmsg good';
    $('qmsg').textContent = `✓ Yes! ${o.en} is right. · ಸರಿ!`;
    $('qnext').hidden = false;
    $('qnext').textContent = qi === lesson.quiz.length - 1 ? 'Finish' : 'Next question';
    $('qnext').onclick = () => { qi++; showQuestion(); };
  } else {
    qTried = true;
    btn.classList.remove('wrong'); void btn.offsetWidth; btn.classList.add('wrong');
    $('qmsg').className = 'qmsg bad';
    $('qmsg').textContent = '✗ Not this one. Try again. · ಇದಲ್ಲ, ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.';
  }
}

window.addEventListener('keydown', (e) => {
  if (e.target.closest('input, select, textarea')) return;
  if (view !== 'lesson') return;
  if (e.key === 'ArrowRight') $('lesson-next').click();
  else if (e.key === 'ArrowLeft') $('lesson-prev').click();
  else if (e.key === ' ') { e.preventDefault(); $('lesson-play').click(); }
});

// ---------- start ----------

async function main() {
  if (VIDEO_MODE) {
    document.body.classList.add('video-mode');
    try { signVideos = (await (await fetch('sign_videos/index.json', { cache: 'no-store' })).json()).signs; } catch { signVideos = {}; }
    $('draft-note').title = 'These signing videos follow real ISLRTC Indian Sign Language recordings, one word at a time. ' +
      'Draft: an ISL interpreter has not yet checked them.';
    showIdleVideo();
  } else {
    resize();
    loop();
    await loadAvatar();
  }
  try {
    const registry = await (await fetch('registry.json', { cache: 'no-store' })).json();
    registry.signs.forEach((s) => bySign.set(s.sign_id, s));
    lesson = await (await fetch(LESSON_URL, { cache: 'no-store' })).json();
    try { timing = await (await fetch('clip_timing.json', { cache: 'no-store' })).json(); } catch { timing = {}; }
  } catch {
    $('lesson-caption').textContent = 'Lesson data not found: run tools/check_registry.py';
    return;
  }
  if (!Object.keys(signVideos).length) {           // chapters with a word sign use the sign videos
    try { signVideos = (await (await fetch('sign_videos/index.json', { cache: 'no-store' })).json()).signs; } catch { signVideos = {}; }
  }
  await setupProcess();
  $('lesson-title').textContent = lesson.title;
  $('lesson-note').textContent = lesson.language_rule;
  const used = lesson.sections.flatMap((s) => [s.isl?.sign, s.concept?.sign, ...(s.key_terms || []), ...(s.terms || []).map((x) => x.sign)])
    .concat(Object.values(lesson.glossary || {}).map((g) => g.sign))
    .filter(canPlay);
  $('draft-note').hidden = !used.some(isDraft);
  await loadNarrations();
  for (const id of store.get('done', [])) done.add(id);
  setSpeed(store.get('speed', 1));
  // Teachers' feedback (18 Dec 2026): the lesson always opens on the complete process.
  index = 0;
  beat = 1;
  setView(location.hash.slice(1) || 'lesson');
  render();
}

main();
