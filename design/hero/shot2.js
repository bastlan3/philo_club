// node shot2.js <scene> t1,t2 -> shot-<scene>-<t>.png at 1280x640, plus fps over 3s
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
  for (const t of times) { await p.waitForTimeout(t - last); last = t; await p.screenshot({ path: `${__dirname}/shot-${name}-${t}.png` }); }
  const fps = await p.evaluate(() => new Promise((res) => { let n = 0; const s = performance.now(); function f() { n++; if (performance.now() - s < 3000) requestAnimationFrame(f); else res(n / 3); } requestAnimationFrame(f); }));
  console.log(name, 'fps', fps.toFixed(1), errs.join('|'));
  await b.close();
})();
