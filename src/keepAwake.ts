// Keeps the TV browser on the roulette for hours without anyone touching it.
//
// Smart TVs close or hide a web page on their own for a few reasons:
//  - the screen saver / energy saving kicks in when "nothing is playing";
//  - the Back / Return key on the remote navigates away (and closes the browser);
//  - a JavaScript error leaves the page blank.
// Everything here is best-effort and wrapped in try/catch: an old browser that
// lacks a feature simply skips it.

import { asset } from './types';

let wakeLock: any = null;

async function requestWakeLock() {
  try {
    const nav: any = navigator;
    if (!nav.wakeLock || document.visibilityState !== 'visible') return;
    if (wakeLock && !wakeLock.released) return;
    wakeLock = await nav.wakeLock.request('screen');
  } catch {
    /* not allowed or not supported */
  }
}

// A tiny, invisible, muted video playing in a loop. Most TVs (and phones) do not
// start the screen saver while a video is playing. This is the trick NoSleep.js uses.
let video: HTMLVideoElement | null = null;

function ensureVideo() {
  try {
    if (!video) {
      const v = document.createElement('video');
      v.setAttribute('muted', '');
      v.setAttribute('playsinline', '');
      v.setAttribute('webkit-playsinline', '');
      v.setAttribute('loop', '');
      v.setAttribute('aria-hidden', 'true');
      v.muted = true;
      v.loop = true;
      v.style.cssText = 'position:fixed;left:0;bottom:0;width:2px;height:2px;opacity:0.01;pointer-events:none;z-index:-1;';
      const webm = document.createElement('source');
      webm.src = asset('keepawake.webm');
      webm.type = 'video/webm';
      const mp4 = document.createElement('source');
      mp4.src = asset('keepawake.mp4');
      mp4.type = 'video/mp4';
      v.appendChild(mp4);
      v.appendChild(webm);
      document.body.appendChild(v);
      video = v;
    }
    if (video.paused) {
      const p = video.play();
      if (p && p.catch) p.catch(() => {});
    }
  } catch {
    /* ignore */
  }
}

// Remote control keys that would leave the page: Backspace / browser back,
// Samsung Tizen "Return" (10009), LG webOS "Back" (461), Android TV "Back".
const BACK_KEYS = [8, 27, 166, 461, 10009];
export const isBackKey = (e: KeyboardEvent) =>
  BACK_KEYS.indexOf(e.keyCode) !== -1 || e.key === 'GoBack' || e.key === 'BrowserBack' || e.key === 'Backspace';

function trapBack() {
  try {
    // Two extra history entries: if the Back key slips through, the browser only
    // goes "back" to the roulette itself and we push the entry again.
    history.pushState({ roleta: 1 }, '');
    history.pushState({ roleta: 2 }, '');
    window.addEventListener('popstate', () => {
      try {
        history.pushState({ roleta: 2 }, '');
      } catch {
        /* ignore */
      }
    });
  } catch {
    /* ignore */
  }
}

// If the page breaks (blank screen), reload it instead of staying dead on the TV.
let reloadScheduled = false;
export function scheduleReload(ms = 5000) {
  if (reloadScheduled) return;
  reloadScheduled = true;
  window.setTimeout(() => {
    try {
      window.location.reload();
    } catch {
      /* ignore */
    }
  }, ms);
}

function watchForCrash() {
  const check = () => {
    const root = document.getElementById('root');
    if (root && root.childElementCount === 0) scheduleReload();
  };
  window.addEventListener('error', () => window.setTimeout(check, 1000));
  window.addEventListener('unhandledrejection', () => window.setTimeout(check, 1000));
  // Safety net: every minute make sure the app is still on screen.
  window.setInterval(check, 60000);
}

/** Call on every remote key / click: some TVs only allow video/wake lock after a user gesture. */
export function nudgeKeepAwake() {
  requestWakeLock();
  ensureVideo();
}

export function startKeepAwake() {
  trapBack();
  watchForCrash();
  nudgeKeepAwake();
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') nudgeKeepAwake();
  });
  // Wake locks get dropped silently by some browsers; re-check now and then.
  window.setInterval(nudgeKeepAwake, 30000);
}
