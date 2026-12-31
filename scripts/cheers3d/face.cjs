/* Passo 3: pinta a face da roda (madeira das fatias + filetes dourados + copos). Resultado: tex/face.png */
const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
const T = path.join(process.env.CHEERS_CACHE || path.join(__dirname, '../../.render-cache'), 'tex');
const u = (n) => 'data:image/png;base64,' + fs.readFileSync(path.join(T, n + '.png')).toString('base64');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1536, height: 1536 } });
  await p.setContent('<style>*{margin:0}</style><canvas id=c width=1536 height=1536></canvas>');
  await p.evaluate(async (src) => {
    const S = ['3', 'T', '3', 'T', '1', 'T', 'R', 'T', '3', 'T', '1', 'T'], R = 0.35, k = 768 / R;
    const im = {}; for (const n in src) { im[n] = new Image(); im[n].src = src[n]; await im[n].decode(); }
    const g = document.getElementById('c').getContext('2d');
    g.drawImage(im.facebase, 0, 0, 1536, 1536);
    g.translate(768, 768);
    // verniz mais escuro nas bordas e junto ao centro
    let v = g.createRadialGradient(0, 0, 0, 0, 0, 768);
    v.addColorStop(0, 'rgba(0,0,0,.45)'); v.addColorStop(.35, 'rgba(0,0,0,0)'); v.addColorStop(.88, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.45)');
    g.fillStyle = v; g.beginPath(); g.arc(0, 0, 768, 0, 7); g.fill();
    S.forEach((s, i) => {
      g.save(); g.rotate((i * 30 + 15) * Math.PI / 180); g.scale(k, -k);
      // filete: fatia recuada d metros das divisórias
      const h = Math.PI / 12, d = .0075, r1 = .3305, r0 = .088;
      const pt = (r, sgn) => { const y = Math.sqrt(r * r - d * d); // ponto na recta paralela à divisória
        const a = h * sgn, ux = Math.sin(a), uy = Math.cos(a), nx = -Math.cos(a) * sgn, ny = Math.sin(a) * sgn; return [ux * y + nx * d, uy * y + ny * d]; };
      const A = pt(r0, -1), B = pt(r1, -1), C = pt(r1, 1), D = pt(r0, 1), an = (q) => Math.atan2(q[1], q[0]);
      g.beginPath(); g.moveTo(...A); g.lineTo(...B); g.arc(0, 0, r1, an(B), an(C), true); g.lineTo(...D); g.arc(0, 0, r0, an(D), an(A), false); g.closePath();
      g.lineWidth = .0013; g.strokeStyle = s === 'R' ? 'rgba(60,28,6,.9)' : s === 'T' ? 'rgba(176,122,52,.75)' : 'rgba(236,186,88,.95)'; g.stroke();
      g.scale(1, -1);
      const put = (n, r, hgt, cx = 0) => { const I = im[n], w = hgt * I.width / I.height; g.drawImage(I, cx - w / 2, -r - hgt / 2, w, hgt); };
      if (s === '3') put('i3', .1475, .102); if (s === '1') put('i1', .1475, .094);
      if (s === 'R') { put('iR', .2235, .132); }
      g.restore();
    });
  }, Object.fromEntries(['facebase', 'i1', 'i3', 'iR'].map((n) => [n, u(n)])));
  await p.screenshot({ path: path.join(T, 'face.png') });
  await b.close();
})();
