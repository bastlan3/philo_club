// Stress test, part 2: the hero in a real browser, including everything that can go wrong.
// node page.js SITE_DIR [scene ...]   SITE_DIR is a Jekyll build of the site (it is served at /philo_club/).
const { chromium, devices } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const [root, ...only] = process.argv.slice(2);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.mp4': 'video/mp4', '.woff2': 'font/woff2' };
const server = http.createServer((q, r) => {               // like GitHub Pages: byte ranges supported
  let f = path.join(root, decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/^\/philo_club/, ''));
  if (f.endsWith('/')) f += 'index.html';
  if (!f.startsWith(path.resolve(root)) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  const b = fs.readFileSync(f), h = { 'Content-Type': types[path.extname(f)] || 'application/octet-stream', 'Accept-Ranges': 'bytes' };
  const m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || '');
  if (!m) { r.writeHead(200, { ...h, 'Content-Length': b.length }); return r.end(b); }
  const a = +m[1], z = m[2] ? Math.min(+m[2], b.length - 1) : b.length - 1;
  r.writeHead(206, { ...h, 'Content-Range': `bytes ${a}-${z}/${b.length}`, 'Content-Length': z - a + 1 }); r.end(b.subarray(a, z + 1));
});
let bad = 0;
const check = (scene, what, ok, detail = '') => { if (!ok) bad++; console.log(`${ok ? 'ok  ' : 'FAIL'} ${scene.padEnd(10)} ${what.padEnd(42)} ${detail}`); };
const state = (p) => p.evaluate(() => {
  const s = document.getElementById('hero-stage'), v = s.querySelectorAll('video'), i = [...s.querySelectorAll('img')];
  return { videos: v.length, t: v[0]?.currentTime, paused: v[0]?.paused, shown: v[0] ? +getComputedStyle(v[0]).opacity : 0,
    stills: i.filter((x) => x.complete && x.naturalWidth).length, broken: i.filter((x) => x.complete && !x.naturalWidth).length,
    loading: s.classList.contains('is-loading'), opacity: +getComputedStyle(s).opacity };
});
(async () => {
  await new Promise((r) => server.listen(0, r));
  const base = `http://localhost:${server.address().port}/philo_club/`;
  const b = await chromium.launch();
  const src = fs.readFileSync(path.join(root, 'assets/js/hero.js'), 'utf8');
  const all = [...src.matchAll(/'(\w+)\.mp4'/g)].map((m) => m[1]);
  const scenes = only.length ? only : all;
  const open = async (scene, { ctx = {}, before, wait = 1800, init } = {}) => {
    const c = await b.newContext({ viewport: { width: 1440, height: 760 }, ...ctx }); const p = await c.newPage(); p.errs = [];
    p.on('pageerror', (e) => p.errs.push(String(e))); p.on('console', (m) => /Content Security|Refused/.test(m.text()) && p.errs.push(m.text()));
    await p.route(/supabase\.co/, (r) => r.abort()); if (init) await p.addInitScript(init); if (before) await before(p);
    await p.goto(`${base}?scene=${scene}`, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(wait); return p;
  };
  const one = async (n) => {
    const sizes = [['desktop', {}], ['4K-wide', { viewport: { width: 2560, height: 1200 } }], ['small laptop', { viewport: { width: 1024, height: 640 } }], ['narrow phone', { viewport: { width: 320, height: 568 } }], ['iPhone', devices['iPhone 13']], ['tablet', { viewport: { width: 801, height: 1100 } }]];
    for (const [name, ctx] of sizes) {
      const p = await open(n, { ctx }); const s = await state(p);
      const over = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      check(n, `plays: ${name}`, s.videos === 1 && !s.paused && s.shown > .9 && s.t > .2 && !p.errs.length && over <= 0, `t=${s.t?.toFixed(1)} ${p.errs[0] ?? ''}`);
      // contrast: hide the text, look at what is really behind it at several moments
      if (['desktop', '4K-wide', 'iPhone', 'narrow phone', 'tablet'].includes(name)) {
        let worst = [99, ''];
        const dur = await p.evaluate(() => document.querySelector('.hero-video').duration);
        const boxes = await p.evaluate(() => ['.hero-eyebrow', '.hero h1', '.hero-lede', '#hero-title', '#hero-source', '#hero-line'].map((q) => { const e = document.querySelector(q), rg = document.createRange(); rg.selectNodeContents(e);
          return { q, big: parseFloat(getComputedStyle(e).fontSize) >= 24, c: getComputedStyle(e).color.match(/[\d.]+/g).map(Number), r: [...rg.getClientRects()].map((r) => [r.x, r.y + scrollY, r.width, r.height]) }; }));
        const st = await p.evaluateHandle(() => { const s = new CSSStyleSheet(); s.replaceSync('.hero-text *{color:transparent!important;border-color:transparent!important}.hero-video{transition:none!important}'); document.adoptedStyleSheets = [s]; });
        for (const f of [0, .2, .4, .6, .8]) {
          await p.evaluate((t) => new Promise((r) => { const v = document.querySelector('.hero-video'); v.pause(); v.addEventListener('seeked', () => requestAnimationFrame(() => requestAnimationFrame(r)), { once: true }); v.currentTime = t; }), f * dur + .01);
          const png = (await p.screenshot({ fullPage: true, scale: 'css' })).toString('base64');
          const w = await p.evaluate(async ([png, boxes]) => {
            const im = await createImageBitmap(new Blob([Uint8Array.from(atob(png), (c) => c.charCodeAt(0))])); const c = new OffscreenCanvas(im.width, im.height), x = c.getContext('2d'); x.drawImage(im, 0, 0);
            const L = (r, g, b) => { const f = (v) => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
            let worst = [99, ''];
            for (const e of boxes) for (const [a, t, w, h] of e.r) { if (w < 2) continue; const d = x.getImageData(a, t, w, h).data, l = []; for (let i = 0; i < d.length; i += 4) l.push(L(d[i], d[i + 1], d[i + 2])); l.sort((p, q) => p - q);
              const bg = l[Math.floor(l.length * .99)], ratio = (L(...e.c) + .05) / (bg + .05) * (e.big ? 1.5 : 1); if (ratio < worst[0]) worst = [ratio, e.q]; }
            return worst; }, [png, boxes]);
          if (w[0] < worst[0]) worst = w;
        }
        check(n, `text contrast 4.5:1: ${name}`, worst[0] >= 4.5, `worst ${worst[0].toFixed(1)} at ${worst[1]}`);
      }
      await p.context().close();
    }
    let p = await open(n, { ctx: { reducedMotion: 'reduce' } }), s = await state(p);
    check(n, 'reduced motion: still only', s.videos === 0 && s.stills === 1 && s.opacity === 1);
    for (let i = 0; i < 12; i++) await p.emulateMedia({ reducedMotion: i % 2 ? 'reduce' : 'no-preference' });
    await p.emulateMedia({ reducedMotion: 'no-preference' }); await p.waitForTimeout(1500); s = await state(p);
    check(n, 'preference flipped 13 times', s.videos === 1 && !s.paused && s.shown > .9, `${s.videos} video`); await p.context().close();
    p = await open(n, { init: () => Object.defineProperty(navigator, 'connection', { value: { saveData: true } }) }); s = await state(p);
    check(n, 'data saver: no video', s.videos === 0 && s.stills === 1); await p.context().close();
    p = await open(n, { init: () => { HTMLMediaElement.prototype.play = () => Promise.reject(new DOMException('no', 'NotAllowedError')); Object.defineProperty(HTMLMediaElement.prototype, 'autoplay', { set() {}, get: () => false }); } }); s = await state(p);
    check(n, 'autoplay refused: still stays', s.stills === 1 && s.shown === 0 && !p.errs.length, p.errs[0]); await p.context().close();
    for (const [what, fn] of [['missing', (r) => r.fulfill({ status: 404 })], ['corrupt', (r) => r.fulfill({ contentType: 'video/mp4', body: Buffer.alloc(9e4, 7) })], ['cut off', (r) => r.abort('connectionreset')]]) {
      p = await open(n, { before: (p) => p.route(/\.mp4/, fn) }); s = await state(p);
      check(n, `video ${what}: still stays`, s.stills === 1 && s.shown === 0 && !p.errs.length && s.opacity === 1, p.errs[0]); await p.context().close(); }
    p = await open(n, { before: (p) => p.route(/-still\.webp/, (r) => r.fulfill({ status: 404 })) }); s = await state(p);
    check(n, 'still missing: video, no broken icon', s.broken === 0 && s.videos === 1 && s.shown > .9 && !s.loading, `${s.broken} broken`); await p.context().close();
    p = await open(n, { before: (p) => p.route(/-still\.webp|\.mp4/, (r) => r.fulfill({ status: 404 })) }); s = await state(p);
    check(n, 'both missing: plain dark, text readable', s.broken === 0 && !s.loading && !p.errs.length); await p.context().close();
    p = await open(n, { wait: 0, before: async (p) => { const c = await p.context().newCDPSession(p); await c.send('Network.enable'); await c.send('Network.emulateNetworkConditions', { offline: false, latency: 300, downloadThroughput: 90e3, uploadThroughput: 50e3 }); } });
    const t0 = Date.now(); await p.waitForFunction(() => { const i = document.querySelector('#hero-stage img'); return i?.complete && i.naturalWidth && !document.getElementById('hero-stage').classList.contains('is-loading'); }, null, { timeout: 30000 }).catch(() => {}); const t = (Date.now() - t0) / 1000; s = await state(p);
    check(n, 'slow 3G: picture first, video later', s.stills === 1 && t < 12, `still after ${t.toFixed(1)} s`); await p.context().close();
    p = await open(n); await p.evaluate(() => { const v = document.querySelector('.hero-video'); v.playbackRate = Math.min(16, Math.max(8, v.duration / 2.5)); v.wraps = 0; let l = 0; setInterval(() => { if (v.currentTime < l) v.wraps++; l = v.currentTime; }, 30); }); await p.waitForFunction(() => document.querySelector('.hero-video').wraps >= 2, null, { timeout: 25000 }).catch(() => {}); // as long as it takes: a busy machine decodes slower
    let w = await p.evaluate(() => { const v = document.querySelector('.hero-video'); return [v.wraps, v.paused, v.error?.message]; });
    check(n, 'loops again and again (sped up)', w[0] >= 2 && !w[1] && !w[2], `${w[0]} loops`); await p.context().close();
    p = await open(n, { ctx: { viewport: { width: 1440, height: 760 } } });
    for (const x of [320, 2560, 801, 800, 600, 1440]) await p.setViewportSize({ width: x, height: 700 });
    await p.waitForTimeout(400); s = await state(p); check(n, 'resized through every layout', s.videos === 1 && !s.paused && !p.errs.length); await p.context().close();
    p = await open(n); const q0 = await p.evaluate(() => { const q = document.querySelector('.hero-video').getVideoPlaybackQuality(); return [q.totalVideoFrames, q.droppedVideoFrames]; }); await p.waitForTimeout(4000);
    const q1 = await p.evaluate(() => { const q = document.querySelector('.hero-video').getVideoPlaybackQuality(); return [q.totalVideoFrames, q.droppedVideoFrames]; }); const tot = q1[0] - q0[0], drop = q1[1] - q0[1];
    check(n, 'smooth, on this CPU without a GPU', tot / 4 > 20 && drop / tot < .25, `${(tot / 4).toFixed(0)} fps, ${drop} of ${tot} dropped`); await p.context().close();
  };
  for (const n of scenes) await one(n);
  // whole-page checks
  const c = await b.newContext({ javaScriptEnabled: false }); let p = await c.newPage(); await p.goto(base); await p.waitForTimeout(800);
  const bare = await p.locator('#hero-stage img').first().getAttribute('src'); const got = await p.request.get(new URL(bare, base).href);
  check('page', 'without JavaScript a picture shows', got.ok(), bare); await c.close();
  p = await open(all[0] ?? 'cave', { wait: 300 }); const seen = new Set();
  for (let i = 0; i < 60; i++) { await p.goto(base, { waitUntil: 'domcontentloaded' }); seen.add(await p.evaluate(() => document.getElementById('hero').className)); }
  check('page', '60 fast reloads, all scenes turn up', !p.errs.length && seen.size >= 7, `${seen.size} different scenes ${p.errs[0] ?? ''}`);
  await p.goto(`${base}?scene=<img>`); await p.waitForTimeout(500); check('page', 'nonsense ?scene= falls back', (await p.locator('#hero-stage .hero-layer').count()) > 0 && !p.errs.length);
  await b.close(); server.close(); console.log(bad ? `\n${bad} FAILED` : '\nall passed'); process.exit(bad ? 1 : 0);
})();
