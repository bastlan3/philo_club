// usage: node shot.js <scene> [t1,t2,...ms]  -> shot-<scene>-<t>.png
const { chromium } = require('/opt/node-tools/node_modules/playwright');
(async () => {
  const name = process.argv[2];
  const times = (process.argv[3] || '1500').split(',').map(Number);
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 640 } });
  const errs = [];
  p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
  await p.goto('file://' + __dirname + '/preview-' + name + '.html');
  let last = 0;
  for (const t of times) {
    await p.waitForTimeout(t - last); last = t;
    await p.screenshot({ path: `${__dirname}/shot-${name}-${t}.png` });
  }
  // rough frame-time measure
  const fps = await p.evaluate(() => new Promise((res) => { let n = 0; const s = performance.now(); function f() { n++; if (performance.now() - s < 2000) requestAnimationFrame(f); else res(n / 2); } requestAnimationFrame(f); }));
  console.log('fps', fps, errs.join('|'));
  await b.close();
})();
