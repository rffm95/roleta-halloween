// Motor 3D da roda, em WebGL puro (sem bibliotecas), feito para o processador gráfico fraco da TV.
//
// O cenário, a luz e os reflexos foram calculados uma única vez por ray tracing (scripts/cheers3d).
// Aqui só se desenha a parte que roda: a face com a luz do bar por cima (3 leituras de textura por
// ponto) e uma malha pequena (~32 mil triângulos) com os pinos, as letras e a carica, que reflecte o
// bar à medida que gira. Nada disto corre com a roda parada, a não ser as lâmpadas.
import CAM from './wheelCam.json';
import { asset } from './types';

export interface WheelFrame {
  angle: number; // graus
  speed: number; // graus por segundo
  flap: number; // graus
  bulbs: number; // fase da corrida das lâmpadas
}

export interface WheelRenderer {
  kind: '3d' | '2d';
  draw(f: WheelFrame): void;
  destroy(): void;
}

const TONE = `
vec3 tone(vec3 x){ x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14); return pow(clamp(x,0.,1.),vec3(.4545)); }`;
const PREC = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
`;

const FACE_V = `
attribute vec2 a; uniform mat4 uM; uniform vec2 uR; varying vec2 vA;
void main(){ vec2 p=vec2(a.x*uR.x+a.y*uR.y,-a.x*uR.y+a.y*uR.x); vA=vec2(.5+a.x/.7,.5-a.y/.7); gl_Position=uM*vec4(p,0.,1.); }`;
const FACE_F = PREC + `
varying vec2 vA; uniform sampler2D uArt,uBlur,uLight; uniform vec2 uPx; uniform vec4 uQ; uniform vec3 uK;
${TONE}
void main(){
  vec2 s=gl_FragCoord.xy*uPx; s.y=1.-s.y; s.x*=.5;
  vec3 l=texture2D(uLight,s).rgb; vec3 g=texture2D(uLight,s+vec2(.5,0.)).rgb;
  vec3 c;
  if(uK.x>.995) c=vec3(0.); else { c=texture2D(uArt,vA).rgb; c*=c; }
  if(uK.x>.005){
    vec2 h=clamp(vA,.004,.996)*.5;
    vec3 b=mix(texture2D(uBlur,h+uQ.xy).rgb,texture2D(uBlur,h+uQ.zw).rgb,uK.y);
    c=mix(c,b*b,uK.x);
  }
  gl_FragColor=vec4(tone(c*l*l*2.+g*g*2.),1.);
}`;
const REL_V = `
attribute vec3 p; attribute vec4 n; attribute vec4 c; uniform mat4 uM; uniform mat3 uN; uniform vec2 uR;
varying vec3 vN; varying vec4 vC; varying float vO;
void main(){ vec3 q=p*.5; q.xy=vec2(q.x*uR.x+q.y*uR.y,-q.x*uR.y+q.y*uR.x);
  vec3 m=n.xyz; m.xy=vec2(m.x*uR.x+m.y*uR.y,-m.x*uR.y+m.y*uR.x);
  vN=uN*m; vC=vec4(c.rgb*c.rgb,c.a); vO=n.w; gl_Position=uM*vec4(q,1.); }`;
const REL_F = PREC + `
varying vec3 vN; varying vec4 vC; varying float vO; uniform sampler2D uEnv,uLight; uniform vec2 uPx; uniform float uA,uRef;
${TONE}
void main(){
  vec3 n=normalize(vN); vec2 e=vec2(n.x*.485+.5,.5-n.y*.485)*vec2(.5,1.);
  vec2 s=gl_FragCoord.xy*uPx; s.y=1.-s.y; s.x*=.5; vec3 l=texture2D(uLight,s).rgb; float k=min(l.g*l.g*2./uRef,1.4);
  vec3 m=texture2D(uEnv,e).rgb; m*=m*4.; vec3 d=texture2D(uEnv,e+vec2(.5,0.)).rgb; d*=d*4.;
  float f=1.-clamp(n.z,0.,1.); f=.05+.6*f*f*f;
  vec3 c=mix(vC.rgb*d*k+m*f, vC.rgb*(m*1.15+d*.5)*mix(1.,k,.35), vC.a)*vO;
  gl_FragColor=vec4(tone(c),1.)*uA;
}`;
const SHA_V = `
attribute vec4 a; attribute vec3 b; uniform mat4 uM; uniform vec2 uR; varying vec3 v;
void main(){ vec2 p=vec2(a.x*uR.x+a.y*uR.y,-a.x*uR.y+a.y*uR.x)+a.zw; v=b; gl_Position=uM*vec4(p,.0004,1.); }`;
const SHA_F = PREC + `
varying vec3 v; uniform float uA;
void main(){ float r=1.-clamp(dot(v.xy,v.xy),0.,1.); gl_FragColor=vec4(0.,0.,0.,r*r*v.z*uA); }`;
const FLP_V = `
attribute vec4 a; uniform mat4 uM; uniform vec4 uP; uniform vec3 uO; varying vec2 v;
void main(){ vec2 d=a.xy-vec2(0.,uP.x); d=vec2(d.x*uP.y-d.y*uP.z,d.x*uP.z+d.y*uP.y)+vec2(0.,uP.x)+uO.xy; v=a.zw; gl_Position=uM*vec4(d,uO.z,1.); }`;
const FLP_F = PREC + `
varying vec2 v; uniform sampler2D uT; uniform vec2 uS;
void main(){ vec4 t=texture2D(uT,v,uS.y); gl_FragColor=mix(t,vec4(0.,0.,0.,t.a*.5),uS.x); }`;
const BUL_V = `
attribute vec4 a; attribute float i; uniform mat4 uM; uniform vec2 uB; varying vec2 v; varying float vB;
void main(){ float w=.5+.5*cos(6.28318*(i/4.-uB.x)); vB=max(w*w,uB.y); v=a.zw; gl_Position=uM*vec4(a.xy,.022,1.); }`;
const BUL_F = PREC + `
varying vec2 v; varying float vB;
void main(){ float r=length(v); float core=smoothstep(.27,.20,r); float h=max(0.,1.-r); h=h*h*h;
  float off=core*(1.-vB)*.72; gl_FragColor=vec4(vec3(1.,.62,.26)*h*vB*.85+vec3(.86,.47,.19)*off,off); }`;

type Img = HTMLImageElement;
export const loadImage = (file: string) =>
  new Promise<Img>((ok, bad) => {
    const im = new Image();
    im.onload = () => ok(im);
    im.onerror = () => bad(new Error(file));
    im.src = asset('3d/' + file);
  });
const loadBin = (file: string) =>
  new Promise<ArrayBuffer>((ok, bad) => {
    const x = new XMLHttpRequest();
    x.open('GET', asset('3d/' + file));
    x.responseType = 'arraybuffer';
    x.onload = () => (x.response && x.response.byteLength > 16 ? ok(x.response) : bad(new Error(file)));
    x.onerror = () => bad(new Error(file));
    x.send();
  });

/** Cria o motor 3D no canvas. Falha (e a página usa a versão 2D) se a TV não tiver WebGL por hardware. */
export async function createWheelGL(canvas: HTMLCanvasElement, onLost: () => void): Promise<WheelRenderer> {
  const opts: any = { alpha: true, antialias: true, depth: true, stencil: false, premultipliedAlpha: true, powerPreference: 'high-performance', failIfMajorPerformanceCaveat: !/[?&]modo=3d/.test(location.search) };
  const gl = (canvas.getContext('webgl', opts) || canvas.getContext('experimental-webgl', opts)) as WebGLRenderingContext | null;
  if (!gl) throw new Error('sem WebGL');
  const [face, blur, light, env, flap, bin] = await Promise.all([loadImage('face.jpg'), loadImage('blur.jpg'), loadImage('light.jpg'), loadImage('env.jpg'), loadImage('flap.png'), loadBin('wheel.bin')]);

  const prog = (v: string, f: string) => {
    const p = gl.createProgram()!;
    [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(([t, s]) => {
      const sh = gl.createShader(t as number)!;
      gl.shaderSource(sh, s as string);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(sh));
      gl.attachShader(p, sh);
    });
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link: ' + gl.getProgramInfoLog(p));
    const u: Record<string, WebGLUniformLocation | null> = {};
    const nu = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < nu; i++) { const n = gl.getActiveUniform(p, i)!.name; u[n] = gl.getUniformLocation(p, n); }
    return { p, u, a: (n: string) => gl.getAttribLocation(p, n) };
  };
  const tex = (im: Img, mip: boolean, premul = false) => {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, premul ? 1 : 0);
    const fmt = premul ? gl.RGBA : gl.RGB;
    gl.texImage2D(gl.TEXTURE_2D, 0, fmt, fmt, gl.UNSIGNED_BYTE, im);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    return t;
  };
  const buf = (data: ArrayBufferView, target: number = gl.ARRAY_BUFFER) => {
    const b = gl.createBuffer();
    gl.bindBuffer(target, b);
    gl.bufferData(target, data, gl.STATIC_DRAW);
    return b;
  };

  const pFace = prog(FACE_V, FACE_F), pRel = prog(REL_V, REL_F), pSha = prog(SHA_V, SHA_F), pFlp = prog(FLP_V, FLP_F), pBul = prog(BUL_V, BUL_F);
  const tFace = tex(face, true), tBlur = tex(blur, false), tLight = tex(light, false), tEnv = tex(env, false);
  // o ponteiro precisa de mipmaps (sombra desfocada): passa para um tamanho potência de 2
  const c2 = document.createElement('canvas');
  c2.width = c2.height = 256;
  c2.getContext('2d')!.drawImage(flap, 0, 0, 256, 256);
  const tFlap = tex(c2 as any, true, true);

  // relevo
  const [nv, ni, nRing] = new Uint32Array(bin, 0, 3) as any;
  const bRel = buf(new Uint8Array(bin, 16, nv * 16));
  const bIdx = buf(new Uint8Array(bin, 16 + nv * 16, ni * 2), gl.ELEMENT_ARRAY_BUFFER);
  // face
  const fan = [0, 0];
  for (let i = 0; i <= 96; i++) fan.push(0.3502 * Math.sin((i / 96) * Math.PI * 2), 0.3502 * Math.cos((i / 96) * Math.PI * 2));
  const bFace = buf(new Float32Array(fan));
  // sombras: a direcção é a da luz do bar, por isso não rodam com a roda
  const sh: number[] = [];
  const [lx, ly] = CAM.light, ll = Math.hypot(lx, ly), dx = lx / ll, dy = ly / ll;
  const quad = (cx: number, cy: number, len: number, w: number, back: number, k: number) => {
    const pt = (s: number, t: number) => { const al = t > 0 ? len : -back; return [cx, cy, dx * al - dy * s * w, dy * al + dx * s * w, s, t, k]; };
    [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]].forEach(([s, t]) => sh.push(...pt(s, t)));
  };
  for (let i = 0; i < 36; i++) quad(0.3435 * Math.sin((i * Math.PI) / 18), 0.3435 * Math.cos((i * Math.PI) / 18), ll * 0.036, 0.0075, 0.006, 0.7);
  quad(0, 0, 0.082 + ll * 0.02, 0.09, 0.075, 0.8);
  const nSh = sh.length / 7;
  const bSha = buf(new Float32Array(sh));
  // ponteiro: cantos em coordenadas da roda que caem nos cantos da imagem
  const M = CAM.mvp, z0 = 0.0335;
  const toUV = (x: number, y: number) => {
    const X = M[0] * x + M[4] * y + M[8] * z0 + M[12], Y = M[1] * x + M[5] * y + M[9] * z0 + M[13], w = M[3] * x + M[7] * y + M[11] * z0 + M[15];
    return [((X / w * 0.5 + 0.5) * 1000 - CAM.flap[0]) / (CAM.flap[2] - CAM.flap[0]), ((0.5 - Y / w * 0.5) * 1000 - CAM.flap[1]) / (CAM.flap[3] - CAM.flap[1])];
  };
  const fl: number[] = [];
  [[-0.036, 0.312], [0.036, 0.312], [0.036, 0.445], [-0.036, 0.312], [0.036, 0.445], [-0.036, 0.445]].forEach(([x, y]) => fl.push(x, y, ...toUV(x, y)));
  const bFlap = buf(new Float32Array(fl));
  // lâmpadas
  const bl: number[] = [];
  CAM.bulbs.forEach(([x, y]) => {
    const i = Math.round((Math.atan2(x, y) / Math.PI) * 18 - 0.5);
    [[-1, -1], [1, -1], [1, 1], [-1, -1], [1, 1], [-1, 1]].forEach(([s, t]) => bl.push(x + s * 0.029, y + t * 0.029, s, t, i));
  });
  const bBul = buf(new Float32Array(bl));

  const attr = (loc: number, n: number, type: number, norm: boolean, stride: number, off: number) => {
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, n, type, norm, stride, off);
  };
  const bind = (unit: number, t: WebGLTexture | null, u: WebGLUniformLocation | null) => {
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.uniform1i(u, unit);
  };
  const off = (...l: number[]) => l.forEach((x) => gl.disableVertexAttribArray(x));

  const lost = (e: Event) => { e.preventDefault(); onLost(); };
  canvas.addEventListener('webglcontextlost', lost);
  const mvp = new Float32Array(CAM.mvp), nm = new Float32Array(CAM.nm);
  // quadrantes da textura de rasto: 4, 12, 34 graus, nítida
  const Q = [[0, 0], [0.5, 0], [0, 0.5]];

  const draw = (f: WheelFrame) => {
    if (gl.isContextLost()) return;
    const a = (f.angle * Math.PI) / 180, cs = Math.cos(a), sn = Math.sin(a);
    // rasto: cresce com a velocidade (abertura de "câmara" de cerca de 1/45 s)
    const sweep = Math.abs(f.speed) / 45;
    const k = Math.min(1, Math.max(0, (sweep - 1.1) / 2.4));
    let q0 = 0, q1 = 1, t = Math.min(1, Math.max(0, (sweep - 4) / 6));
    if (sweep > 10) { q0 = 1; q1 = 2; t = Math.min(1, (sweep - 10) / 14); }
    const w = canvas.width, h = canvas.height;
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST);
    gl.disable(gl.BLEND);
    gl.disable(gl.CULL_FACE);

    gl.useProgram(pFace.p);
    gl.uniformMatrix4fv(pFace.u.uM, false, mvp);
    gl.uniform2f(pFace.u.uR, cs, sn);
    gl.uniform2f(pFace.u.uPx, 1 / w, 1 / h);
    gl.uniform4f(pFace.u.uQ, Q[q0][0], Q[q0][1], Q[q1][0], Q[q1][1]);
    gl.uniform3f(pFace.u.uK, k, t, 0);
    bind(0, tFace, pFace.u.uArt); bind(1, tBlur, pFace.u.uBlur); bind(2, tLight, pFace.u.uLight);
    gl.bindBuffer(gl.ARRAY_BUFFER, bFace);
    const fa = pFace.a('a');
    attr(fa, 2, gl.FLOAT, false, 8, 0);
    gl.drawArrays(gl.TRIANGLE_FAN, 0, 98);
    off(fa);

    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (k < 1) {
      gl.useProgram(pSha.p);
      gl.uniformMatrix4fv(pSha.u.uM, false, mvp);
      gl.uniform2f(pSha.u.uR, cs, sn);
      gl.uniform1f(pSha.u.uA, 1 - k);
      gl.bindBuffer(gl.ARRAY_BUFFER, bSha);
      const s0 = pSha.a('a'), s1 = pSha.a('b');
      attr(s0, 4, gl.FLOAT, false, 28, 0);
      attr(s1, 3, gl.FLOAT, false, 28, 16);
      gl.drawArrays(gl.TRIANGLES, 0, nSh);
      off(s0, s1);
    }
    gl.useProgram(pRel.p);
    gl.uniformMatrix4fv(pRel.u.uM, false, mvp);
    gl.uniformMatrix3fv(pRel.u.uN, false, nm);
    gl.uniform2f(pRel.u.uR, cs, sn);
    gl.uniform2f(pRel.u.uPx, 1 / w, 1 / h);
    gl.uniform1f(pRel.u.uRef, CAM.ref);
    bind(0, tEnv, pRel.u.uEnv); bind(2, tLight, pRel.u.uLight);
    gl.bindBuffer(gl.ARRAY_BUFFER, bRel);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bIdx);
    const r0 = pRel.a('p'), r1 = pRel.a('n'), r2 = pRel.a('c');
    attr(r0, 3, gl.SHORT, true, 16, 0);
    attr(r1, 4, gl.BYTE, true, 16, 8);
    attr(r2, 4, gl.UNSIGNED_BYTE, true, 16, 12);
    if (k < 1) {
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.uniform1f(pRel.u.uA, 1 - k);
      gl.drawElements(gl.TRIANGLES, ni - nRing, gl.UNSIGNED_SHORT, 0);
      gl.disable(gl.DEPTH_TEST);
    }
    if (k > 0) {
      // pinos em velocidade: um anel de latão translúcido
      gl.uniform1f(pRel.u.uA, 0.3 * k);
      gl.drawElements(gl.TRIANGLES, nRing, gl.UNSIGNED_SHORT, (ni - nRing) * 2);
    }
    off(r0, r1, r2);

    // ponteiro (sombra desfocada + imagem)
    gl.useProgram(pFlp.p);
    const fr = (f.flap * Math.PI) / 180;
    gl.uniformMatrix4fv(pFlp.u.uM, false, mvp);
    gl.uniform4f(pFlp.u.uP, CAM.pivotY, Math.cos(fr), Math.sin(fr), 0);
    bind(0, tFlap, pFlp.u.uT);
    gl.bindBuffer(gl.ARRAY_BUFFER, bFlap);
    const p0 = pFlp.a('a');
    attr(p0, 4, gl.FLOAT, false, 16, 0);
    gl.uniform3f(pFlp.u.uO, lx * 0.024, ly * 0.024, 0.006);
    gl.uniform2f(pFlp.u.uS, 1, 2.6);
    gl.drawArrays(gl.TRIANGLES, 0, 6);
    gl.uniform3f(pFlp.u.uO, 0, 0, z0);
    gl.uniform2f(pFlp.u.uS, 0, -0.6);
    gl.drawArrays(gl.TRIANGLES, 0, 6);
    off(p0);

    // lâmpadas
    gl.useProgram(pBul.p);
    gl.uniformMatrix4fv(pBul.u.uM, false, mvp);
    gl.uniform2f(pBul.u.uB, f.bulbs, 0.06);
    gl.bindBuffer(gl.ARRAY_BUFFER, bBul);
    const b0 = pBul.a('a'), b1 = pBul.a('i');
    attr(b0, 4, gl.FLOAT, false, 20, 0);
    attr(b1, 1, gl.FLOAT, false, 20, 16);
    gl.drawArrays(gl.TRIANGLES, 0, bl.length / 5);
    off(b0, b1);
  };
  if (gl.getError()) throw new Error('erro de WebGL');
  return {
    kind: '3d',
    draw,
    destroy() {
      canvas.removeEventListener('webglcontextlost', lost);
      const e = gl.getExtension('WEBGL_lose_context');
      if (e) e.loseContext();
    },
  };
}
