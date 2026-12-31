import { useState, useCallback, useEffect, useRef } from 'react';
import confetti from 'canvas-confetti';
import RouletteWheel, { SPIN_MS, WheelHandle } from './components/RouletteWheel';
import { PRIZES, Prize, MISSES, asset } from './types';
import { sfx } from './sound';
import { startKeepAwake, nudgeKeepAwake, isBackKey } from './keepAwake';

const IDLE_MS = 60_000; // 1 minute without use -> DEMO mode
const DEMO_EVERY_MS = 20_000; // pause between DEMO spins
const OVERLAY_MS = 15_000; // prize screen closes by itself after 15 s

export default function App() {
  const [winner, setWinner] = useState<Prize | null>(null);
  const [showOverlay, setShowOverlay] = useState(false);
  const [miss, setMiss] = useState(MISSES[0]);
  const wheel = useRef<WheelHandle>(null);
  const [wheelOn, setWheelOn] = useState(false);

  // Fit the fixed 1920x1080 stage into the TV browser's real viewport (same as the original).
  const measureScale = () => {
    const viewport = window.visualViewport;
    const width = Math.min(window.innerWidth, document.documentElement.clientWidth || window.innerWidth, viewport ? viewport.width : window.innerWidth);
    const height = Math.min(window.innerHeight, document.documentElement.clientHeight || window.innerHeight, viewport ? viewport.height : window.innerHeight);
    return Math.min(width / 1920, height / 1080) * 0.96;
  };
  const [stageScale, setStageScale] = useState(measureScale);

  useEffect(() => {
    const fitStage = () => setStageScale(measureScale());
    fitStage();
    window.addEventListener('resize', fitStage);
    document.addEventListener('fullscreenchange', fitStage);
    const viewport = window.visualViewport;
    if (viewport) viewport.addEventListener('resize', fitStage);
    return () => {
      window.removeEventListener('resize', fitStage);
      document.removeEventListener('fullscreenchange', fitStage);
      if (viewport) viewport.removeEventListener('resize', fitStage);
    };
  }, []);

  // Refs mirror the state so timers and key handlers always see the latest values.
  const spinningRef = useRef(false);
  const overlayRef = useRef(false);
  const demoRef = useRef(false);
  const lastInputRef = useRef(Date.now());
  const lastActionRef = useRef(0);
  const spinTimer = useRef<number | undefined>(undefined);
  const overlayTimer = useRef<number | undefined>(undefined);
  const [isDemo, setIsDemo] = useState(false);

  const closeOverlay = useCallback(() => {
    window.clearTimeout(overlayTimer.current);
    overlayRef.current = false;
    setShowOverlay(false);
    if (wheel.current) wheel.current.pause(false);
    lastInputRef.current = Date.now(); // idle minute counts from when the prize disappears
  }, []);

  const spin = useCallback((demo: boolean) => {
    // A real spin may interrupt a demo spin; nothing interrupts a real spin.
    if (spinningRef.current && (!demoRef.current || demo)) return;

    const w = wheel.current;
    if (!w) return;
    window.clearTimeout(spinTimer.current);
    window.clearTimeout(overlayTimer.current);
    spinningRef.current = true;
    demoRef.current = demo;
    overlayRef.current = false;
    w.pause(false);
    setIsDemo(demo);
    setWinner(null);
    setShowOverlay(false);

    const rotation = w.angle();
    const prizeIndex = Math.floor(Math.random() * PRIZES.length);
    const extraSpins = demo ? 3 + Math.floor(Math.random() * 2) : 6 + Math.floor(Math.random() * 4); // 6-10 spins
    const segmentAngle = 360 / PRIZES.length;

    // The wheel rests near the middle of the slice (between two pegs), so the result is never
    // in doubt. Only looks: the slice was already drawn above.
    const inside = (Math.random() - 0.5) * 5;
    const target = 360 - prizeIndex * segmentAngle - segmentAngle / 2 + inside;
    const current = ((rotation % 360) + 360) % 360;
    const newRotation = rotation - current + extraSpins * 360 + target;

    // DEMO is silent: no ticks, no fanfare, no prize screen.
    w.spinTo(newRotation, 2.2 + Math.random() * 2, demo ? undefined : sfx.peg);

    spinTimer.current = window.setTimeout(() => {
      spinningRef.current = false;
      demoRef.current = false;
      setIsDemo(false);
      if (demo) return;

      const actualWinner = PRIZES[prizeIndex];
      setWinner(actualWinner);
      overlayRef.current = true;
      setShowOverlay(true);
      w.pause(true);
      // The prize disappears by itself after 15 seconds (or earlier with OK).
      overlayTimer.current = window.setTimeout(closeOverlay, OVERLAY_MS);

      try {
        if (actualWinner.isWin) {
          sfx.win();
          const colors = ['#f3b94a', '#fff3d6', '#c8141c', '#e8892b', '#0f6b34'];
          confetti({ particleCount: 40, angle: 60, spread: 55, origin: { x: 0.1, y: 0.7 }, colors, zIndex: 100 });
          confetti({ particleCount: 40, angle: 120, spread: 55, origin: { x: 0.9, y: 0.7 }, colors, zIndex: 100 });
        } else {
          setMiss(MISSES[Math.floor(Math.random() * MISSES.length)]);
          sfx.lose();
        }
      } catch {
        /* never let an effect break the roulette */
      }
    }, SPIN_MS + 100);
  }, [closeOverlay]);

  // Keep the TV awake and the page open (screen saver, Back key, crashes).
  useEffect(() => {
    startKeepAwake();
  }, []);

  // DEMO mode: after 1 minute without anyone using it, the wheel spins by itself
  // (visual only) and keeps doing so every DEMO_EVERY_MS until someone presses a key.
  useEffect(() => {
    let lastDemoEnd = 0;
    const id = window.setInterval(() => {
      if (spinningRef.current || overlayRef.current) return;
      const now = Date.now();
      if (now - lastInputRef.current >= IDLE_MS && now - lastDemoEnd >= DEMO_EVERY_MS) {
        lastDemoEnd = now + SPIN_MS;
        spin(true);
      }
    }, 1000);
    return () => window.clearInterval(id);
  }, [spin]);

  // Any key on the remote / any click spins (or closes the result screen).
  useEffect(() => {
    const handleAction = () => {
      lastInputRef.current = Date.now();
      try {
        const doc = document.documentElement;
        if (doc.requestFullscreen && !document.fullscreenElement) doc.requestFullscreen().catch(() => {});
      } catch (e) {
        /* fullscreen may be blocked */
      }
      sfx.unlock();
      nudgeKeepAwake();

      // Ignore key auto-repeat and OK firing both keydown and click.
      const now = Date.now();
      if (now - lastActionRef.current < 400) return;
      lastActionRef.current = now;

      if (overlayRef.current) {
        closeOverlay();
      } else if (!spinningRef.current || demoRef.current) {
        spin(false);
      }
    };

    const handleKeyDown = (e: KeyboardEvent) => {
      // The Back key would close the TV browser: keep the roulette on screen.
      if (isBackKey(e)) {
        try {
          e.preventDefault();
        } catch {
          /* ignore */
        }
      }
      handleAction();
    };
    const handleClick = () => handleAction();

    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('click', handleClick);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('click', handleClick);
    };
  }, [spin, closeOverlay]);

  const onReady = useCallback(() => {
    setWheelOn(true);
    // Load the prize photos in advance so they appear at once.
    ['win3.jpg', 'win1.jpg', 'winR.jpg', 'lose.jpg'].forEach((f) => { new Image().src = asset('3d/' + f); });
  }, []);

  return (
    <div className="app-bg" style={{ position: 'fixed', top: 0, left: 0, width: '100%', height: '100%' }}>
      {/* ---------- 1920x1080 stage, scaled to fit the TV ---------- */}
      <div className="stage" style={{ transform: `translate(-50%, -50%) scale(${stageScale})` }}>
        {/* The bar: one ray-traced picture, larger than the stage so it fills the screen edges */}
        <img src={asset('3d/bar.jpg')} alt="" className="bar" draggable={false} />

        <div className={`wheel-fade ${wheelOn ? 'is-on' : ''}`}>
          <RouletteWheel ref={wheel} scale={stageScale} onReady={onReady} />
        </div>

        {/* DEMO label while the wheel spins by itself (no real prize) */}
        {isDemo && (
          <div className="demo-chip">
            <span className="demo-dot" /> MODO DEMO <i /> PEDE UMA RÉGUA PARA JOGAR
          </div>
        )}
        <div className="drink">Beba com responsabilidade</div>

        {/* Result screen */}
        {showOverlay && winner && (
          <div className="overlay">
            <img src={asset('3d/' + winner.photo)} alt="" className="photo" />
            <div className="photo-shade" />
            <div className="photo-foot" />
            <div className={`result ${!winner.isWin ? 'result-lose' : winner.award === 'Régua' ? 'result-top' : ''}`}>
              {winner.isWin ? (
                <>
                  <p className="result-small">{winner.shout}</p>
                  <h2 className="result-award gold-text">{winner.award}</h2>
                </>
              ) : (
                <>
                  <p className="result-small">{miss}</p>
                  <h2 className="result-award">Tenta outra vez</h2>
                </>
              )}
            </div>
            <div className="result-foot">
              <div className="result-continue">CARREGA EM OK PARA CONTINUAR</div>
              <div className="result-timer"><span style={{ animationDuration: `${OVERLAY_MS / 1000}s` }} /></div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
