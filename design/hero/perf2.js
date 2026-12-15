// node perf2.js <scene> : fps under a list of DOM tweaks (each applied alone on a fresh load)
const { chromium } = require('/opt/node-tools/node_modules/playwright');
const variants = {
  none: '',
  noGlow2: `document.querySelectorAll('rect').forEach(r=>{if((r.getAttribute('fill')||'').includes('cv-glow2'))r.remove()})`,
  noSmoke: `document.querySelectorAll('ellipse').forEach(e=>{if((e.getAttribute('fill')||'').includes('cv-smoke'))e.parentNode.remove()})`,
  noShFilters: `document.querySelectorAll('[filter="url(#cv-sh)"],[filter="url(#cv-sh2)"]').forEach(e=>e.removeAttribute('filter'))`,
  noSh2: `document.querySelectorAll('[filter="url(#cv-sh2)"]').forEach(e=>e.remove())`,
  noLayerFlick: `document.querySelectorAll('[style*="hx-flick"]').forEach(e=>e.style.animation='none')`,
  noBlend: `document.querySelectorAll('[style*="mix-blend"]').forEach(e=>e.style.mixBlendMode='normal')`,
};
(async () => {
  const name = process.argv[2];
  const b = await chromium.launch();
  for (const [k, js] of Object.entries(variants)) {
    const p = await b.newPage({ viewport: { width: 1280, height: 640 } });
    await p.goto('file://' + __dirname + '/preview-' + name + '.html');
    if (js) await p.evaluate(js);
    await p.waitForTimeout(600);
    const r = [];
    for (let i = 0; i < 2; i++) r.push(await p.evaluate(() => new Promise((res) => { let n = 0; const s = performance.now(); function f() { n++; if (performance.now() - s < 1500) requestAnimationFrame(f); else res(Math.round(n / 1.5)); } requestAnimationFrame(f); })));
    console.log(k.padEnd(14), r.join(' '));
    await p.close();
  }
  await b.close();
})();
