"""Último passo: transforma os renders em ficheiros leves para a TV (public/assets/3d)."""
import os, json, numpy as np
from PIL import Image
C = os.environ.get('CHEERS_CACHE', os.path.join(os.path.dirname(__file__), '../../.render-cache')); O = C + '/out/'; T = C + '/tex/'
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/assets/3d/'); os.makedirs(A, exist_ok=True)
def jpg(a, n, q=88): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(A + n, quality=q, subsampling=0, optimize=True, progressive=True)
def png(a, n): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(A + n, optimize=True)
def rs(a, s): return np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((s, s) if isinstance(s, int) else s, Image.LANCZOS)) for i in range(a.shape[-1])], -1)
lin = lambda n: (np.asarray(Image.open(n).convert('RGB')) / 255.).astype(np.float32) ** 2.2
def tm(x): x = np.maximum(x, 0); return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)

# cenário e ecrãs de resultado
for s, d, q in (('plate', 'bar', 88), ('win1', 'win1', 84), ('win3', 'win3', 84), ('winR', 'winR', 84), ('lose', 'lose', 84)):
    if os.path.exists(O + s + '.png'): Image.open(O + s + '.png').convert('RGB').save(A + d + '.jpg', quality=q, subsampling=0, optimize=True, progressive=True)

# face pintada x sombra de contacto, guardada em raiz quadrada (o shader faz v*v)
face = rs(lin(T + 'face.png'), 1024); ao = rs(lin(T + 'ao.png'), 1024); ao = .18 + .82 * np.clip(ao, 0, 1)
jpg(np.sqrt(np.clip(face * ao, 0, 1)), 'face.jpg', 90)
# luz e reflexos do verniz (parados no ecrã), 512x512 lado a lado
L = np.load(O + 'light.npy'); G = np.load(O + 'gloss.npy')
jpg(np.concatenate([np.sqrt(np.clip(rs(L, 512) / 2, 0, 1)), np.sqrt(np.clip(rs(G, 512) / 2, 0, 1))], 1), 'light.jpg', 90)
# ambiente para o relevo: metal | difuso
S = np.load(O + 'matS.npy'); D = np.load(O + 'matD.npy') / .8
jpg(np.concatenate([np.sqrt(np.clip(S / 4, 0, 1)), np.sqrt(np.clip(D / 4, 0, 1))], 1), 'env.jpg', 92)

# rastos: roda de frente borrada em ângulo (3 níveis) + nítida
B = np.load(O + 'beauty.npy'); n = B.shape[0]
yy, xx = np.mgrid[0:n, 0:n]; r = np.hypot(xx - n / 2 + .5, yy - n / 2 + .5) / (n / 2)
m = (r > .25) & (r < .9); flat = np.load(O + 'beauty.npy')[..., :3]
k = (rs(lin(T + 'face.png'), n)[m].mean()) / flat[m].mean(); print('escala', k)
flat = flat * k
NA = 1440; ra = np.arange(n // 2) + .5
def polar(a):
    th = np.arange(NA) / NA * 2 * np.pi; X = n / 2 - .5 + np.outer(ra, np.sin(th)); Y = n / 2 - .5 - np.outer(ra, np.cos(th))
    x0 = np.clip(np.floor(X).astype(int), 0, n - 2); y0 = np.clip(np.floor(Y).astype(int), 0, n - 2); fx = np.clip(X - x0, 0, 1)[..., None]; fy = np.clip(Y - y0, 0, 1)[..., None]
    return (a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy
def unpolar(p, s):
    yy, xx = np.mgrid[0:s, 0:s]; X = (xx + .5) / s * 2 - 1; Y = (yy + .5) / s * 2 - 1
    R = np.clip(np.hypot(X, Y) * n / 2 - .5, 0, n // 2 - 1.001); TH = (np.arctan2(X, -Y) / (2 * np.pi)) % 1 * NA
    r0 = np.floor(R).astype(int); t0 = np.floor(TH).astype(int) % NA; fr = (R - r0)[..., None]; ft = (TH - np.floor(TH))[..., None]; t1 = (t0 + 1) % NA
    return (p[r0, t0] * (1 - ft) + p[r0, t1] * ft) * (1 - fr) + (p[r0 + 1, t0] * (1 - ft) + p[r0 + 1, t1] * ft) * fr
P = polar(flat[..., :3]); F = np.fft.rfft(P, axis=1)
def blur(deg):
    w = deg / 360 * NA; f = np.arange(F.shape[1]) / NA; h = np.sinc(f * w) * np.exp(-(f * w * .5) ** 2)
    return np.maximum(np.fft.irfft(F * h[None, :, None], NA, axis=1), 0)
q = [unpolar(blur(d), 512) for d in (4, 12, 34)]
q.append(rs(flat, 512))
jpg(np.sqrt(np.clip(np.concatenate([np.concatenate(q[:2], 1), np.concatenate(q[2:], 1)], 0), 0, 1)), 'blur.jpg', 86)

# ponteiro
Image.open(O + 'flap.png').crop((420, 0, 580, 250)).save(A + 'flap.png', optimize=True)

# malha do relevo + anel de pinos em movimento
v = np.load(O + 'mesh_v.npy'); i = np.load(O + 'mesh_i.npy').astype('<u2'); cam = json.load(open(O + 'cam.json'))
seg = 96; ring = np.zeros(seg * 2, v.dtype); a = np.arange(seg) / seg * 2 * np.pi
for j, z in enumerate((.002, .0305)):
    ring['p'][j::2] = np.round(np.stack([.3435 * np.sin(a), .3435 * np.cos(a), a * 0 + z], 1) / .5 * 32767)
    ring['n'][j::2] = np.round(np.stack([np.sin(a) * .55, np.cos(a) * .55, a * 0 + .83], 1) * 127)
ring['f'] = 110; ring['c'] = np.round(np.sqrt([.86, .56, .19]) * 1 * 255); ring['m'] = 255
s = np.arange(seg); e = (s + 1) % seg; b = len(v)
ri = np.stack([s * 2, e * 2, e * 2 + 1, s * 2, e * 2 + 1, s * 2 + 1], 1).ravel() + b
allv = np.concatenate([v, ring]); alli = np.concatenate([i, ri.astype('<u2')]); assert len(allv) < 65536
# 16 bytes por vértice, alinhado
rec = np.zeros(len(allv), dtype=[('p', '<i2', 3), ('pad', '<i2'), ('n', 'i1', 3), ('o', 'i1'), ('c', 'u1', 3), ('m', 'u1')])
rec['p'] = allv['p']; rec['n'] = allv['n']; rec['o'] = allv['f'].reshape(len(allv)); rec['c'] = allv['c']; rec['m'] = allv['m'].reshape(len(allv))
open(A + 'wheel.bin', 'wb').write(np.array([len(rec), len(alli), len(ri), 0], '<u4').tobytes() + rec.tobytes() + alli.tobytes())

# câmara -> píxeis do canvas (1000x1000) e versão 2D
MVP = np.array(cam['mvp']); x0, y0, x1, y1 = cam['crop']; W, H = cam['W'], cam['H']
sx, sy = W / (x1 - x0), H / (y1 - y0); K = np.eye(4)
K[0, 0] = sx; K[0, 3] = (W - x0 - x1) / (x1 - x0); K[1, 1] = sy; K[1, 3] = -(H - y0 - y1) / (y1 - y0)
M = K @ MVP
def px(p): q = M @ np.array([*p, 1.]); return ((q[0] / q[3] * .5 + .5) * 1000, (.5 - q[1] / q[3] * .5) * 1000)
o = np.array(px((0, 0, 0))); ex = (np.array(px((.35, 0, 0))) - np.array(px((-.35, 0, 0)))) / .7; ey = (np.array(px((0, .35, 0))) - np.array(px((0, -.35, 0)))) / .7
pv = px((0, cam['pivot'][1], .029)); kk = cam['key']
json.dump({'mvp': [round(float(x), 7) for x in M.T.ravel()], 'nm': [round(float(x), 6) for x in np.array(cam['nm']).T.ravel()], 'light': [-kk[0] / kk[2], -kk[1] / kk[2]],
    'pivotY': cam['pivot'][1], 'bulbs': [[round(x, 5) for x in b] for b in cam['bulbs']], 'bulbsPx': [[round(float(x), 1) for x in px((*b, .02))] for b in cam['bulbs']],
    'crop': cam['crop'], 'center': [float(x) for x in o], 'ex': [float(x) for x in ex], 'ey': [float(x) for x in ey], 'pivotPx': [float(x) for x in pv], 'flap': [420, 0, 580, 250], 'ref': round(float(L[150:350, 150:350, 1].mean()), 4)},
    open(os.path.join(A, '../../../src/wheelCam.json'), 'w'), separators=(',', ':'))

# versão 2D: face nítida, rasto, e luz parada por cima
Image.fromarray((tm(rs(flat, 1024) * L[150:350, 150:350].mean()) * 255).astype(np.uint8)).save(A + 'wheel2d.jpg', quality=88, subsampling=0, optimize=True)
Image.fromarray((tm(q[2] * L[150:350, 150:350].mean()) * 255).astype(np.uint8)).save(A + 'blur2d.jpg', quality=85, subsampling=0, optimize=True)
lum = rs(L, 500).mean(-1); ref = L[150:350, 150:350].mean(); sh = np.clip(1 - (lum / ref) ** .6, 0, .85); gl = np.clip(tm(rs(G, 500)).mean(-1) * .55, 0, 1)
al = sh + gl * (1 - sh); col = np.where(al > 1e-4, gl * (1 - sh) / np.maximum(al, 1e-4), 0)
yy, xx = np.mgrid[0:500, 0:500] * 2. + 1; iv = np.linalg.inv(np.stack([ex, ey], 1)); d = np.stack([xx - o[0], yy - o[1]], -1) @ iv.T; rad = np.hypot(d[..., 0], d[..., 1])
al = al * np.clip((.3525 - rad) / .004, 0, 1)
png(np.stack([col, col * .93, col * .82, al], -1), 'over2d.png')
for f in sorted(os.listdir(A)): print(f, os.path.getsize(A + f) // 1024, 'KB')
