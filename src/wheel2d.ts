// Versão de reserva, sem WebGL: a mesma roda em imagens, inclinada e rodada só com transform 2D.
// O guia oficial do VIDAA avisa que nem todas as TVs garantem WebGL; assim a roleta nunca fica preta.
import CAM from './wheelCam.json';
import { loadImage, WheelFrame, WheelRenderer } from './wheelGL';

export async function createWheel2D(host: HTMLElement): Promise<WheelRenderer> {
  const [face, blur, over, flap] = await Promise.all(['wheel2d.jpg', 'blur2d.jpg', 'over2d.png', 'flap.png'].map(loadImage));
  const root = document.createElement('div');
  root.style.cssText = 'position:absolute;left:0;top:0;width:1000px;height:1000px';
  // plano da roda -> ecrã: matriz 2D (a lente é longa, a perspectiva quase não se nota)
  const S = 0.7 / 700; // metros por píxel da imagem da face
  const plane = document.createElement('div');
  plane.style.cssText = 'position:absolute;left:0;top:0;width:700px;height:700px;border-radius:50%;overflow:hidden;transform-origin:0 0';
  const a = CAM.ex[0] * S, b = CAM.ex[1] * S, c = -CAM.ey[0] * S, d = -CAM.ey[1] * S;
  plane.style.transform = `matrix(${a},${b},${c},${d},${CAM.center[0] - 350 * (a + c)},${CAM.center[1] - 350 * (b + d)})`;
  const spin = document.createElement('div');
  spin.style.cssText = 'position:absolute;left:0;top:0;width:700px;height:700px;will-change:transform';
  [face, blur].forEach((im) => { im.style.cssText = 'position:absolute;left:0;top:0;width:700px;height:700px'; spin.appendChild(im); });
  blur.style.opacity = '0';
  blur.style.willChange = 'opacity';
  plane.appendChild(spin);
  over.style.cssText = 'position:absolute;left:0;top:0;width:1000px;height:1000px';
  const [fx, fy, fX, fY] = CAM.flap;
  flap.style.cssText = `position:absolute;left:${fx}px;top:${fy}px;width:${fX - fx}px;height:${fY - fy}px;will-change:transform;transform-origin:${CAM.pivotPx[0] - fx}px ${CAM.pivotPx[1] - fy}px`;
  root.appendChild(plane);
  root.appendChild(over);
  root.appendChild(flap);
  const groups = [0, 1].map((g) => {
    const el = document.createElement('div');
    el.style.cssText = 'position:absolute;left:0;top:0;width:1000px;height:1000px;will-change:opacity';
    CAM.bulbsPx.forEach(([x, y], i) => {
      if (i % 2 !== g) return;
      const s = document.createElement('i');
      s.className = 'bulb2d';
      s.style.left = x + 'px';
      s.style.top = y + 'px';
      el.appendChild(s);
    });
    root.appendChild(el);
    return el;
  });
  host.appendChild(root);
  let last = '';
  return {
    kind: '2d',
    draw(f: WheelFrame) {
      spin.style.transform = `rotate(${f.angle % 360}deg)`;
      flap.style.transform = `rotate(${-f.flap}deg)`;
      const k = Math.min(1, Math.max(0, (Math.abs(f.speed) / 45 - 3) / 8));
      blur.style.opacity = String(Math.round(k * 50) / 50);
      const on = Math.floor(f.bulbs * 2) % 2 ? 'a' : 'b';
      if (on !== last) {
        last = on;
        groups[0].style.opacity = on === 'b' ? '0.15' : '1';
        groups[1].style.opacity = on === 'a' ? '0.15' : '1';
      }
    },
    destroy() { host.removeChild(root); },
  };
}
