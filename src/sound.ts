// Tiny synthesized sound effects (Web Audio, no files to download).
// Disable with ?som=0 in the URL. Everything is wrapped in try/catch so a TV
// browser without Web Audio simply stays silent.

const enabled = (() => {
  try {
    return new URLSearchParams(window.location.search).get('som') !== '0';
  } catch {
    return true;
  }
})();

let ctx: AudioContext | null = null;

function ac(): AudioContext | null {
  if (!enabled) return null;
  try {
    if (!ctx) {
      const C = (window as any).AudioContext || (window as any).webkitAudioContext;
      if (!C) return null;
      ctx = new C();
    }
    if (ctx!.state === 'suspended') ctx!.resume();
    return ctx;
  } catch {
    return null;
  }
}

function tone(freq: number, start: number, dur: number, type: OscillatorType = 'sine', vol = 0.15, slideTo?: number) {
  const c = ac();
  if (!c) return;
  try {
    const t = c.currentTime + start;
    const o = c.createOscillator();
    const g = c.createGain();
    o.type = type;
    o.frequency.setValueAtTime(freq, t);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g);
    g.connect(c.destination);
    o.start(t);
    o.stop(t + dur + 0.02);
  } catch {
    /* ignore */
  }
}

let lastPeg = 0;
let clackBuf: AudioBuffer | null = null;
function clack(vol: number) {
  const c = ac();
  if (!c) return;
  try {
    if (!clackBuf) {
      const len = Math.floor(c.sampleRate * 0.05);
      clackBuf = c.createBuffer(1, len, c.sampleRate);
      const d = clackBuf.getChannelData(0);
      for (let i = 0; i < len; i++) {
        const t = i / c.sampleRate;
        d[i] = ((Math.random() * 2 - 1) * Math.exp(-t * 700) * 0.7 + Math.sin(t * 6283 * 1.15) * Math.exp(-t * 160) * 0.6 + Math.sin(t * 6283 * 2.9) * Math.exp(-t * 260) * 0.35);
      }
    }
    const s = c.createBufferSource(), g = c.createGain();
    s.buffer = clackBuf;
    s.playbackRate.value = 0.94 + Math.random() * 0.12;
    g.gain.value = vol;
    s.connect(g);
    g.connect(c.destination);
    s.start();
  } catch {
    /* ignore */
  }
}

function crowd(dur: number) {
  const c = ac();
  if (!c) return;
  try {
    const len = Math.floor(c.sampleRate * dur);
    const buf = c.createBuffer(1, len, c.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    const src = c.createBufferSource();
    src.buffer = buf;
    const bp = c.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.value = 900;
    bp.Q.value = 0.6;
    const g = c.createGain();
    const t = c.currentTime;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.12, t + 0.35);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(bp);
    bp.connect(g);
    g.connect(c.destination);
    src.start(t);
  } catch {
    /* ignore */
  }
}

export const sfx = {
  unlock() {
    ac();
  },
  /** A brass peg hitting the pointer: short wooden "clack", at most ~25 per second. */
  peg(speed: number) {
    const now = Date.now();
    if (now - lastPeg < 40) return;
    lastPeg = now;
    clack(speed > 200 ? 0.1 : 0.2);
  },
  win() {
    // fanfare, glasses clinking, bar cheering
    [523, 659, 784, 1047].forEach((f, i) => tone(f, i * 0.11, 0.3, 'square', 0.06));
    tone(1047, 0.45, 0.8, 'square', 0.06);
    tone(784, 0.45, 0.8, 'square', 0.04);
    [2637, 3520, 4186].forEach((f, i) => tone(f, 0.02 + i * 0.05, 0.5, 'sine', 0.05));
    crowd(1.8);
  },
  lose() {
    // three soft descending notes
    [392, 349, 294].forEach((f, i) => tone(f, i * 0.2, i === 2 ? 0.6 : 0.2, 'triangle', 0.14, f * 0.94));
  },
};
