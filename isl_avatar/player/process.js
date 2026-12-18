// Complete-process page: the ISL signing video and the animation, played together on one clock.
//
// media/process_sync.json splits both videos into matching parts (measured from the files: the ISL
// clip cuts, the animation's scene changes and titles). A part starts in both videos at the same
// moment. Inside a part each video plays at normal speed: nothing is stretched or sped up. The video
// that finishes its part first waits on its last frame (with a "watch the other side" cue) until the
// other one finishes; then both start the next part together. Seeking, pausing, restarting and
// switching chapters all go through this one controller, so the two videos can never run apart.
//
// Both videos are muted: the files on the page have no sound track at all (the temporary voice
// in the supplied ISL file was used only to check the alignment).

const SEEK_TOLERANCE = 0.2;     // s: a running video further than this from its target is re-seeked
const START_TOLERANCE = 0.04;   // s: when a waiting video starts again it is put on its exact frame
const HOLD_TOLERANCE = 0.08;    // s: a waiting video is parked on its target frame within this
const ISL_HOLD_BACK = 0.07;     // s before an ISL clip ends: its last frame (the signer at rest)
const ANIM_HOLD_BACK = 0.1;     // s before an animation part ends, when no hold frame is given

export class SyncPlayer {
  constructor({ isl, animation, map, onUpdate }) {
    this.v = { isl, animation };
    this.onUpdate = onUpdate || (() => {});
    this.rate = 1;
    this.raf = 0;
    this.last = 0;
    this.endWaiters = [];
    this.load(map);
    for (const el of [isl, animation]) {
      el.muted = true;
      el.defaultMuted = true;
      el.volume = 0;
      el.playbackRate = 1;
      // A new source starts at 1x in the browser: put the chosen speed back, then the frame.
      el.addEventListener('loadedmetadata', () => { el.playbackRate = this.rate; this.apply(true); });
      // A seek asked for while another was still running is skipped; check again when it lands.
      el.addEventListener('seeked', () => { if (!this.playing) this.apply(false); });
    }
    this.onVisibility = () => { if (document.hidden) this.pause(); };
    document.addEventListener('visibilitychange', this.onVisibility);
  }

  // (Re)build the shared timeline from a map: the complete process, or one word sign with the
  // matching stretch of the animation (a component chapter). Pauses first; keeps the speed.
  load(map) {
    if (this.playing) this.pause();
    this.map = map;
    this.parts = [];
    let t = 0;
    for (const p of map.parts) {
      const li = p.isl[1] - p.isl[0], la = p.animation[1] - p.animation[0];
      const d = Math.max(li, la);
      this.parts.push({ ...p, start: t, dur: d,
        hold: { isl: p.isl[1] - ISL_HOLD_BACK, animation: p.animation_hold ?? p.animation[1] - ANIM_HOLD_BACK } });
      t += d;
    }
    this.duration = t;
    // Stage timeline (a part may switch stage part-way, e.g. carbon dioxide -> making food).
    this.marks = [];
    for (const p of this.parts) {
      this.marks.push({ t: p.start, stage: p.stage });
      if (p.then) this.marks.push({ t: p.start + p.then.at, stage: p.then.stage });
    }
    this.stageRanges = {};
    this.marks.forEach((m, i) => {
      const end = i + 1 < this.marks.length ? this.marks[i + 1].t : this.duration;
      const r = this.stageRanges[m.stage];
      if (r && Math.abs(r[1] - m.t) < 1e-6) r[1] = end; else if (!r) this.stageRanges[m.stage] = [m.t, end];
    });
    this.t = 0;
    this.range = [0, this.duration];
    this.playing = false;
    this.stalled = false;
    this.wasRunning = { isl: false, animation: false };
  }

  // Playback speed for BOTH videos (the browser's own playbackRate: the files are not changed).
  // Each video still plays its own stretch at the same rate, so the parts stay matched; the clock
  // follows the playing video, so it runs at this speed too. Returns false (and keeps the old
  // speed) if the browser refuses the rate.
  setRate(r) {
    const old = this.rate;
    try {
      for (const el of Object.values(this.v)) { el.defaultPlaybackRate = r; el.playbackRate = r; }
      this.rate = r;
      return true;
    } catch {
      for (const el of Object.values(this.v)) { try { el.playbackRate = old; } catch { el.playbackRate = 1; } }
      return false;
    }
  }

  partAt(t) {
    for (const p of this.parts) if (t < p.start + p.dur) return p;
    return this.parts[this.parts.length - 1];
  }

  stageAt(t) {
    let s = this.marks[0].stage;
    for (const m of this.marks) if (m.t <= t + 1e-6) s = m.stage;
    return s;
  }

  // Where each video should be at lesson time t, and whether it should be running.
  targets(t) {
    const p = this.partAt(t);
    const rel = Math.max(0, t - p.start);
    const out = {};
    for (const side of ['isl', 'animation']) {
      const [a, b] = p[side];
      out[side] = rel < b - a ? { time: a + rel, run: true } : { time: p.hold[side], run: false };
    }
    return out;
  }

  // Play only part of the timeline (a component chapter plays its own part).
  setRange(from = 0, to = this.duration) {
    this.pause();
    this.range = [Math.max(0, from), Math.min(this.duration, to)];
    this.t = this.range[0];
    this.apply(true);
  }

  play() {
    if (this.t >= this.range[1] - 0.05) this.t = this.range[0];
    this.playing = true;
    this.last = performance.now();
    this.apply(true);
    if (!this.raf) this.raf = requestAnimationFrame((n) => this.tick(n));
    // Backup tick: when the browser slows animation frames (page not in focus) the two videos
    // are still checked five times a second, so neither can run past its part.
    clearInterval(this.iv);
    this.iv = setInterval(() => { if (this.playing) this.step(performance.now()); }, 200);
  }

  pause() {
    this.playing = false;
    cancelAnimationFrame(this.raf);
    clearInterval(this.iv);
    this.raf = 0;
    this.apply(false);
    this.flushWaiters(false);
  }

  toggle() { if (this.playing) this.pause(); else this.play(); }

  restart() { this.seek(this.range[0]); this.play(); }

  seek(t) {
    this.t = Math.min(Math.max(t, this.range[0]), this.range[1]);
    this.apply(true);
  }

  // Resolves true when playback reaches the end of the range, false if paused or stopped first.
  playToEnd() {
    return new Promise((resolve) => { this.endWaiters.push(resolve); this.play(); });
  }

  flushWaiters(value) {
    const w = this.endWaiters;
    this.endWaiters = [];
    for (const r of w) r(value);
  }

  tick(now) {
    this.raf = 0;
    if (!this.playing) return;
    this.step(now);
    if (this.playing) this.raf = requestAnimationFrame((n) => this.tick(n));
  }

  step(now) {
    const dt = Math.min(0.25, (now - this.last) / 1000) * this.rate;   // without a playing video, never jump ahead
    this.last = now;
    if (!this.stalled) {
      // The clock follows the video that is really playing (so a slow or throttled page cannot
      // let the clock and the pictures part); the browser's frame time is only the fallback.
      let next = this.t + dt;
      const p = this.partAt(this.t), tg = this.targets(this.t);
      const lead = ['animation', 'isl'].find((s) => tg[s].run && this.wasRunning[s] && !this.v[s].paused && !this.v[s].seeking);
      if (lead) {
        const tv = p.start + (this.v[lead].currentTime - p[lead][0]);
        // Trust the playing video when it is ahead by up to 2 s (a slow or background page ticks
        // rarely); a bigger difference means a seek is still settling, so keep the timer.
        if (tv > this.t - 0.05 && tv < this.t + 2 * Math.max(1, this.rate)) next = tv;
      }
      this.t = Math.max(this.t, next);
    }
    if (this.t >= this.range[1]) {
      this.t = this.range[1];
      this.playing = false;
      clearInterval(this.iv);
      this.apply(false);
      this.flushWaiters(true);
      return;
    }
    this.apply(false);
  }

  // Bring both video elements to the shared clock. `hard`: re-park even small differences.
  apply(hard) {
    const tg = this.targets(this.t);
    // A running video that has not got enough data holds the clock (and the other video) still.
    this.stalled = this.playing && ['isl', 'animation'].some((s) => tg[s].run &&
      (this.v[s].readyState < 3 || this.v[s].seeking));
    for (const side of ['isl', 'animation']) {
      const el = this.v[side], { time, run } = tg[side];
      if (el.readyState === 0) continue;
      const off = Math.abs(el.currentTime - time);
      if (this.playing && run && !this.stalled) {
        const starting = el.paused || !this.wasRunning[side];
        if ((off > SEEK_TOLERANCE || (starting && off > START_TOLERANCE)) && !el.seeking) el.currentTime = time;
        if (el.playbackRate !== this.rate) el.playbackRate = this.rate;
        if (el.paused) el.play().catch(() => {});
        this.wasRunning[side] = true;
      } else {
        this.wasRunning[side] = false;
        if (!el.paused) el.pause();
        if ((hard || off > HOLD_TOLERANCE) && off > 0.02 && !el.seeking) el.currentTime = time;
      }
    }
    this.onUpdate({
      t: this.t, range: this.range, duration: this.duration, playing: this.playing, stalled: this.stalled,
      stage: this.stageAt(this.t), waiting: { isl: !tg.isl.run, animation: !tg.animation.run },
    });
  }
}

// Which parts of the one-picture process map light up for each stage.
export const STAGE_GROUPS = {
  intro: null, end: null,                  // null: the whole picture
  plant: ['plant', 'leaf', 'roots'],
  sun: ['sun'],
  soil: ['roots', 'water'],
  water: ['water', 'roots'],
  leaf: ['leaf'],
  chlorophyll: ['chlorophyll', 'leaf'],
  co2: ['co2', 'leaf'],
  food: ['food', 'sun', 'water', 'co2', 'chlorophyll', 'leaf'],
  oxygen: ['oxygen'],
  growth: ['growth', 'food'],
  light: ['sun', 'food'],
};

export function lightStage(root, stage) {
  const groups = STAGE_GROUPS[stage];
  root.toggleAttribute('data-active', !!groups);
  for (const el of root.querySelectorAll('[data-g]')) el.classList.toggle('on', !!groups && groups.includes(el.dataset.g));
}

export const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
