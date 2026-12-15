// Replace cave.svg's widely blurred shadow copies (filter cv-sh2, re-run every frame inside an
// animated SVG image) with pre-blurred bitmaps: node bake_sh2.js <in.svg> <out.svg>
const { chromium } = require('playwright');
const fs = require('fs'), { execFileSync } = require('child_process');
const [inp, outp] = process.argv.slice(2);
let svg = fs.readFileSync(inp, 'utf8');
const filt = svg.match(/<filter id="cv-sh2".*?<\/filter>/)[0];
const re = /<g transform="([^"]*)" fill="#1a0c05" fill-opacity="0.32" filter="url\(#cv-sh2\)">(.*?)<\/g>/g;
const SCALE = 0.5; // pixels per viewBox unit: the blur (std dev ~15 units) hides the lower resolution
(async () => {
  const b = await chromium.launch();
  const groups = [...svg.matchAll(re)];
  const repl = [];
  for (const m of groups) {
    const p = await b.newPage({ deviceScaleFactor: SCALE, viewport: { width: 1600, height: 1000 } });
    await p.setContent(`<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1000"><g transform="${m[1]}">${m[2]}</g></svg>`);
    // filter region: objectBoundingBox of the group's content, -30%..+130%, in the group's coordinates
    const r = await p.evaluate(() => {
      const g = document.querySelector('g'), bb = g.getBBox(), t = g.transform.baseVal.consolidate().matrix;
      const x0 = bb.x - 0.3 * bb.width, y0 = bb.y - 0.3 * bb.height, x1 = bb.x + 1.3 * bb.width, y1 = bb.y + 1.3 * bb.height;
      const pt = (x, y) => [t.a * x + t.c * y + t.e, t.b * x + t.d * y + t.f];
      const [ax, ay] = pt(x0, y0), [bx, by] = pt(x1, y1);
      return { x: Math.floor(Math.min(ax, bx)), y: Math.floor(Math.min(ay, by)), w: Math.ceil(Math.abs(bx - ax)) + 2, h: Math.ceil(Math.abs(by - ay)) + 2 };
    });
    await p.setViewportSize({ width: r.w, height: r.h });
    await p.setContent(`<style>html,body{margin:0;background:transparent}</style><svg xmlns="http://www.w3.org/2000/svg" width="${r.w}" height="${r.h}" viewBox="${r.x} ${r.y} ${r.w} ${r.h}" style="display:block"><defs>${filt}</defs>${m[0]}</svg>`);
    const png = await p.screenshot({ omitBackground: true });
    fs.writeFileSync(require('path').join(require('os').tmpdir(), 'sh2.png'), png);
    execFileSync('python3', ['-I', '-c', 'from PIL import Image;import sys;Image.open(sys.argv[1]).save(sys.argv[2],"WEBP",quality=85,method=6)', require('path').join(require('os').tmpdir(), 'sh2.png'), require('path').join(require('os').tmpdir(), 'sh2.webp')]);
    const data = fs.readFileSync(require('path').join(require('os').tmpdir(), 'sh2.webp')).toString('base64');
    repl.push(`<image x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}" href="data:image/webp;base64,${data}"/>`);
    console.log(r, png.length, data.length);
    await p.close();
  }
  let i = 0;
  svg = svg.replace(re, () => repl[i++]).replace(filt, '');
  fs.writeFileSync(outp, svg);
  await b.close();
})();
