// Movimento da roda: arranque com a mão, travagem por atrito, pinos a bater no
// ponteiro e, no fim, a roda quase passa o pino seguinte e volta um pouco atrás.
// É só animação: a fatia onde para já foi sorteada antes (ver App.tsx).

export const PEG_STEP = 10; // 36 pinos, um a cada 10 graus
const RUN = 0.885; // parte do tempo a rodar; o resto é o balanço final
const N = 400;

// Posição normalizada 0..1 obtida somando uma curva de velocidade.
const LUT = (() => {
  const t = [0];
  let s = 0;
  for (let i = 1; i <= N; i++) {
    const u = (i - 0.5) / N;
    const up = Math.min(1, u / 0.07);
    s += up * up * (3 - 2 * up) * Math.pow(1 - u, 1.75);
    t.push(s);
  }
  return t.map((v) => v / s);
})();
const run = (u: number) => {
  if (u >= 1) return 1;
  const x = u * N, i = Math.floor(x);
  return LUT[i] + (LUT[i + 1] - LUT[i]) * (x - i);
};

const drag = (deg: number, u: number) => {
  const w = Math.min(1, Math.max(0, (u - 0.62) / 0.3));
  return w * 1.2 * Math.sin((deg / PEG_STEP) * Math.PI * 2);
};

/** Ângulo da roda (graus) no instante p (0..1). `over` = quanto passa do sítio antes de voltar atrás. */
export function spinAngle(from: number, to: number, over: number, p: number): number {
  if (p <= 0) return from;
  if (p >= 1) return to;
  const span = to + over - from;
  if (p < RUN) {
    const u = p / RUN;
    const a = from + span * run(u);
    return a + drag(a - to, u);
  }
  const start = over + drag(over, 1);
  const t = (p - RUN) * 6; // segundos, para uma volta de 6 s
  const k = 7.5, w = 9;
  const end = (1 - p) / (1 - RUN); // garante que acaba exactamente em `to`
  return to + start * Math.exp(-k * t) * (Math.cos(w * t) + (k / w) * Math.sin(w * t)) * Math.min(1, end * 4);
}

/** Quantos pinos já passaram pelo ponteiro (para o som). */
export const pegCount = (deg: number) => Math.floor((deg - 2.2) / PEG_STEP);

// ---------------------------------------------------------------- ponteiro
const HIT = -2.0, FREE = 2.2; // graus em que o pino toca e larga o ponteiro
export class Flapper {
  angle = 0; // graus, positivo = ponta para a direita
  private vel = 0;
  private noise = 0;
  step(wheelDeg: number, speed: number, dt: number) {
    const gap = Math.abs(speed) * dt; // graus por imagem
    let phi = (((wheelDeg + PEG_STEP / 2) % PEG_STEP) + PEG_STEP) % PEG_STEP - PEG_STEP / 2;
    if (gap > PEG_STEP * 0.45) {
      // depressa demais para ver cada pino: ponteiro empurrado e a vibrar
      this.noise = (this.noise * 7.13 + 0.37) % 1;
      const goal = 11 + 7 * this.noise;
      this.angle += (goal - this.angle) * 0.7;
      this.vel = 0;
      return;
    }
    if (phi > HIT && phi < FREE) {
      const push = Math.atan((0.3435 * ((phi - HIT) * Math.PI) / 180) / 0.0715) * (180 / Math.PI);
      if (push >= this.angle || speed < 0) {
        this.angle = Math.max(push, 0);
        this.vel = 0;
        return;
      }
    }
    // livre: mola com amortecimento
    let left = Math.min(dt, 0.05);
    while (left > 0) {
      const h = Math.min(left, 0.004);
      this.vel += (-3600 * this.angle - 26 * this.vel) * h;
      this.angle += this.vel * h;
      left -= h;
    }
    phi = phi > 0 ? phi - PEG_STEP : phi;
    if (this.angle < -6) this.angle = -6;
  }
  get resting() {
    return Math.abs(this.angle) < 0.05 && Math.abs(this.vel) < 1;
  }
}
