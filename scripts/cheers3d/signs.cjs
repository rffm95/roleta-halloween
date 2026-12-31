/* Passo 1: desenha os letreiros (cor + máscara de dourado) usados como textura no cenário 3D.
 *   CHEERS_CACHE=/tmp/w node scripts/cheers3d/signs.cjs
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const CACHE = process.env.CHEERS_CACHE || path.join(__dirname, '../../.render-cache');
const f64 = (n) => fs.readFileSync(path.join(CACHE, 'fonts', n + '.ttf')).toString('base64');
const src = fs.readFileSync(path.join(__dirname, '../../src/brandLogos.ts'), 'utf8');
const logos = JSON.parse(src.slice(src.indexOf('{"sagres"'), src.lastIndexOf('}') + 1));
const fonts = `
@font-face{font-family:Bebas;src:url(data:font/ttf;base64,${f64('bebas-neue-latin-400-normal')})}
@font-face{font-family:Oswald;font-weight:600;src:url(data:font/ttf;base64,${f64('oswald-latin-600-normal')})}
@font-face{font-family:Outfit;font-weight:700;src:url(data:font/ttf;base64,${f64('outfit-latin-700-normal')})}`;
const base = `*{box-sizing:border-box;margin:0}body{background:#000;font-family:Bebas}
.b{position:relative;width:100%;height:100%;color:#f3e7cd;text-align:center;overflow:hidden}
.g{color:#e2a83a} .rule{height:4px;background:#e2a83a;margin:0 auto}
.mask .b{color:#000!important;background:#000!important}.mask .b *{color:#000}.mask .g{color:#fff!important}.mask .rule{background:#fff}.mask img{visibility:hidden}.mask .bdr{border-color:#fff!important}.mask .cr{color:#000!important}`;
const dark = 'background:radial-gradient(ellipse at 50% 30%,#191512 0%,#0e0b09 100%)';
const signs = {
  prizes: { w: 1000, h: 1060, html: `<div class="b" style="${dark}"><div class="bdr" style="position:absolute;inset:26px;border:4px solid #e2a83a"></div>
    <div style="padding-top:66px;font-size:112px;line-height:1;letter-spacing:.2em;text-indent:.2em">PRÉMIOS</div>
    <div class="rule" style="width:420px;margin-top:4px"></div>
    <div style="margin-top:40px;font-family:Oswald;font-weight:600;font-size:46px;letter-spacing:.3em;text-indent:.3em">PRÉMIO MÁXIMO</div>
    <div class="g" style="font-size:310px;line-height:.9;letter-spacing:.03em;margin-top:52px">RÉGUA</div>
    <div class="rule" style="width:760px;margin-top:-6px;height:3px"></div>
    <div style="margin-top:30px;font-size:176px;line-height:.98;letter-spacing:.05em">3 FINOS<br>1 FINO</div></div>` },
  rules: { w: 1000, h: 1000, html: `<div class="b" style="${dark}"><div class="bdr" style="position:absolute;inset:26px;border:4px solid #e2a83a"></div>
    <div style="padding-top:64px;font-size:112px;line-height:1;letter-spacing:.14em;text-indent:.14em">COMO JOGAR</div>
    <div class="rule" style="width:420px;margin-top:4px"></div>
    <div style="margin-top:36px;font-size:122px;line-height:.98;letter-spacing:.03em">PEDE UMA RÉGUA<br>OU UM METRO</div>
    <div style="display:flex;justify-content:space-between;padding:0 92px;margin-top:34px;font-size:150px;line-height:1"><div style="text-align:left"><span class="g">RÉGUA</span><div style="font-family:Oswald;font-weight:600;font-size:52px;letter-spacing:.1em">5 FINOS</div></div><div style="text-align:right">1 GIRO</div></div>
    <div style="display:flex;justify-content:space-between;padding:0 92px;margin-top:20px;font-size:150px;line-height:1"><div style="text-align:left"><span class="g">METRO</span><div style="font-family:Oswald;font-weight:600;font-size:52px;letter-spacing:.1em">11 FINOS</div></div><div style="text-align:right">2 GIROS</div></div></div>` },
  sponsors: { w: 1000, h: 500, html: `<div class="b" style="background:#f4ecdc;color:#1c1510;display:flex;align-items:center;justify-content:space-around;padding:0 30px">
    ${[['sagres', 'CERVEJA OFICIAL', 250, 214], ['heineken', 'SPONSOR GLOBAL', 380, 214]].map(([k, t, w, h]) => `<div style="flex:1"><div style="height:240px;display:flex;align-items:center;justify-content:center"><img src="${logos[k]}" style="width:${w}px;height:${h}px;object-fit:contain"></div><div class="cr" style="font-family:Outfit;font-weight:700;font-size:36px;letter-spacing:.14em;margin-top:26px">${t}</div></div>`).join('')}</div>` },
};
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  for (const [n, s] of Object.entries(signs)) for (const m of ['', 'mask']) {
    await p.setViewportSize({ width: s.w, height: s.h });
    await p.setContent(`<style>${fonts}${base}</style><body class="${m}"><div style="width:${s.w}px;height:${s.h}px">${s.html}</div>`);
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(150);
    await p.screenshot({ path: path.join(CACHE, 'tex', `${n}${m ? '_gold' : ''}.png`) });
  }
  await b.close();
})();
