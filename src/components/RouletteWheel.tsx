import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react';
import { createWheelGL, WheelRenderer } from '../wheelGL';
import { createWheel2D } from '../wheel2d';
import { Flapper, pegCount, spinAngle } from '../spinMotion';

export const SPIN_MS = 6000;

export interface WheelHandle {
  /** Ângulo mostrado agora (graus). */
  angle(): number;
  /** Roda até `to` em SPIN_MS; `onPeg` é chamado quando um pino bate no ponteiro. */
  spinTo(to: number, overshoot: number, onPeg?: (speed: number) => void): void;
  /** Pára de desenhar enquanto o ecrã do prémio tapa a roda. */
  pause(on: boolean): void;
}

const now = () => (window.performance && performance.now ? performance.now() : Date.now());

// ---------------------------------------------------------------- nível gráfico
// 0 = 3D completo, 1 = 3D com menos resolução, 2 = imagens. A roleta mede-se a si própria a cada volta
// e desce de nível se a TV não acompanhar. ?modo=3d / ?modo=leve / ?modo=2d força um nível;
// ?modo=auto esquece o nível guardado e volta a medir do princípio.
const KEY = 'cheers3d-nivel';
const forced = (() => {
  const m = /[?&]modo=(3d|leve|2d)/.exec(location.search);
  return m ? { '3d': 0, leve: 1, '2d': 2 }[m[1] as '3d' | 'leve' | '2d'] : null;
})();
const savedLevel = () => {
  if (forced !== null) return forced;
  try {
    if (/[?&]modo=auto/.test(location.search)) localStorage.removeItem(KEY);
    return Math.min(2, Math.max(0, parseInt(localStorage.getItem(KEY) || '0', 10) || 0));
  } catch {
    return 0;
  }
};
const saveLevel = (l: number) => {
  try {
    localStorage.setItem(KEY, String(l));
  } catch {
    /* sem armazenamento */
  }
};

const RouletteWheel = forwardRef<WheelHandle, { scale: number; onReady: (kind: string) => void }>(({ scale, onReady }, ref) => {
  const host = useRef<HTMLDivElement>(null);
  const [level, setLevel] = useState(savedLevel);
  const ang = useRef(-15); // começa com a fatia 0 no ponteiro
  const job = useRef<{ from: number; to: number; over: number; t0: number; peg: number; onPeg?: (s: number) => void } | null>(null);
  const paused = useRef(false);
  const wake = useRef<() => void>(() => {});
  const scaleRef = useRef(scale);
  scaleRef.current = scale;
  const ready = useRef(onReady);
  ready.current = onReady;

  useImperativeHandle(ref, () => ({
    angle: () => ang.current,
    spinTo(to, over, onPeg) {
      job.current = { from: ang.current, to, over, t0: now(), peg: pegCount(ang.current), onPeg };
      wake.current();
    },
    pause(on) {
      paused.current = on;
      if (!on) wake.current();
    },
  }), []);

  useEffect(() => {
    let dead = false, raf = 0, idle = 0, r: WheelRenderer | null = null;
    const box = host.current!;
    const canvas = document.createElement('canvas');
    canvas.style.cssText = 'position:absolute;left:0;top:0;width:1000px;height:1000px';
    const flap = new Flapper();
    let last = now(), prev = ang.current, bulbs = 0, times: number[] = [], slow = 0, gaps = 0;

    const size = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const px = Math.round(Math.min(1200, 1000 * scaleRef.current * dpr) * (level === 1 ? 0.7 : 1));
      if (Math.abs(canvas.width - px) > 2) canvas.width = canvas.height = Math.max(300, px);
    };

    // Mede a volta que acabou. Só desce de nível depois de duas voltas seguidas lentas.
    const judge = () => {
      const t = times.slice(8).sort((x, y) => x - y), broken = gaps > 0 || document.visibilityState === 'hidden';
      times = [];
      gaps = 0;
      if (broken || !t.length || !r) return;
      const med = t[Math.floor(t.length / 2)];
      try { (window as any).__cheers = { nivel: level, tipo: r.kind, ms: Math.round(med * 10) / 10, p95: Math.round(t[Math.floor(t.length * 0.95)] * 10) / 10 }; } catch { /* ignore */ }
      if (forced !== null || r.kind !== '3d') return;
      const next = med > 70 ? 2 : level === 0 && med > 24 ? 1 : level === 1 && med > 38 ? 2 : level;
      slow = next > level ? slow + 1 : 0;
      if (slow >= 2) { saveLevel(next); setLevel(next); }
    };

    const frame = () => {
      raf = 0;
      if (dead || !r) return;
      const t = now(), dt = Math.min(0.1, Math.max(0.001, (t - last) / 1000));
      const j = job.current;
      if (j) {
        if (t - last < 1000) times.push(t - last); else if (j.t0 < last) gaps++;
        const p = Math.min(1, (t - j.t0) / SPIN_MS);
        ang.current = spinAngle(j.from, j.to, j.over, p);
        const c = pegCount(ang.current), v = (ang.current - prev) / dt;
        if (c > j.peg) { j.peg = c; if (j.onPeg) j.onPeg(v); }
        if (p >= 1) { job.current = null; ang.current = j.to; }
      }
      const speed = (ang.current - prev) / dt;
      flap.step(ang.current, speed, dt);
      bulbs = (bulbs + dt * (j ? 1.6 : 0.45)) % 1000;
      last = t;
      prev = ang.current;
      r.draw({ angle: ang.current, speed, flap: flap.angle, bulbs });
      if (j && !job.current) judge();
      if (dead || (paused.current && !job.current)) return;
      if (job.current || !flap.resting) raf = requestAnimationFrame(frame);
      // parada: só as lâmpadas correm, a ~12 imagens por segundo, para a TV descansar
      else idle = window.setTimeout(() => { idle = 0; if (!raf) raf = requestAnimationFrame(frame); }, 80);
    };
    wake.current = () => {
      if (!r || raf) return;
      window.clearTimeout(idle);
      idle = 0;
      raf = requestAnimationFrame(frame);
    };
    const start = (x: WheelRenderer) => {
      if (dead) { x.destroy(); return; }
      r = x;
      last = now();
      size();
      wake.current();
      ready.current(x.kind);
    };
    const go2d = () => { if (!dead) createWheel2D(box).then(start).catch(() => window.setTimeout(go2d, 3000)); };
    if (level < 2) {
      size();
      box.appendChild(canvas);
      createWheelGL(canvas, () => setLevel(2)).then(start).catch((e) => {
        try { console.warn('3D indisponível, uso imagens:', e && e.message); } catch { /* ignore */ }
        if (canvas.parentNode) box.removeChild(canvas);
        go2d();
      });
    } else go2d();
    window.addEventListener('resize', size);
    return () => {
      dead = true;
      wake.current = () => {};
      cancelAnimationFrame(raf);
      window.clearTimeout(idle);
      window.removeEventListener('resize', size);
      if (r) { try { r.destroy(); } catch { /* ignore */ } }
      if (canvas.parentNode) box.removeChild(canvas);
    };
  }, [level]);

  return <div ref={host} className="wheel-box" />;
});

export default RouletteWheel;
