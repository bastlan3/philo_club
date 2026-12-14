// node bake.js <scene>  -> <scene>-base.png (2000x875), then python converts to webp
const { chromium } = require('/opt/node-tools/node_modules/playwright');
(async () => {
  const name = process.argv[2];
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1600, height: 700 }, deviceScaleFactor: 1.25 });
  await p.goto('file://' + __dirname + '/base-' + name + '.html');
  await p.waitForTimeout(400);
  await p.screenshot({ path: `${__dirname}/${name}-base.png` });
  const fs = require('fs');
  if (fs.existsSync(__dirname + '/mid-' + name + '.html')) {
    await p.goto('file://' + __dirname + '/mid-' + name + '.html');
    await p.waitForTimeout(300);
    await p.screenshot({ path: `${__dirname}/${name}-mid.png`, omitBackground: true });
  }
  await b.close();
})();
