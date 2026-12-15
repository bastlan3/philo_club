// Home page hero: pick one of the five illustrated scenes and load only its files.
// Each scene is a WebP backdrop with self-contained animated SVG layers on top
// (their keyframes, and a prefers-reduced-motion rule, live inside each SVG).
// ?scene=river (etc.) forces a scene. Without JavaScript the hero shows the cave.

const SCENES = {
  cave: {
    title: 'Plato’s cave', source: 'Republic VII',
    line: 'Prisoners take the shadows on the wall for the world itself.',
    alt: 'Firelight flickers on a rough cave wall. Shadows of a statue, a horse, an amphora, an eagle and a tree pass slowly across it, watched by seated prisoners.',
    layers: ['cave-base.webp', ['cave-glow.svg', 'hero-screen'], 'cave.svg'],
  },
  river: {
    title: 'Heraclitus’ river', source: 'c. 500 BC',
    line: 'You cannot step into the same river twice.',
    alt: 'Dusk over a wide river. A figure with a staff stands in the water facing the low sun while light glitters and drifts on the current.',
    layers: ['river-base.webp', 'river.svg'],
  },
  bat: {
    title: 'What is it like to be a bat?', source: 'Nagel, 1974',
    line: 'Every fact about echolocation, and still no idea what it is like from the inside.',
    alt: 'A bat flies across a moonlit sky above a pine forest, sending out widening rings of sound towards a moth.',
    layers: ['bat-base.webp', 'bat.svg'],
  },
  mary: {
    title: 'Mary’s room', source: 'Jackson, 1982',
    line: 'She knows every physical fact about colour. Does she learn something when she first sees red?',
    alt: 'A grey, panelled room. A woman sits with her back to us by a window; on the table an apple slowly turns red, then grey again.',
    layers: ['mary-base.webp', ['mary-light.svg', 'hero-soft-light'], 'mary.svg'],
  },
  vat: {
    title: 'Brain in a vat', source: 'Putnam, 1981',
    line: 'If every signal you received were simulated, could you tell? Could you even say so?',
    alt: 'A brain floats in a glowing glass vat, wired to monitors that show a simulated landscape, while bubbles rise and pulses run along the cables.',
    layers: ['vat-base.webp', 'vat.svg', ['vat-pulse.svg', 'hero-screen']],
  },
};

const hero = document.getElementById('hero');
const stage = document.getElementById('hero-stage');

if (hero && stage) {
  const names = Object.keys(SCENES);
  const asked = new URLSearchParams(location.search).get('scene');
  const name = names.includes(asked) ? asked : names[Math.floor(Math.random() * names.length)];
  const scene = SCENES[name];
  const dir = new URL('../hero/', import.meta.url);

  for (const n of names) hero.classList.toggle(`hero-${n}`, n === name);
  document.getElementById('hero-art').setAttribute('aria-label', scene.alt);
  document.getElementById('hero-title').textContent = scene.title;
  document.getElementById('hero-source').textContent = scene.source;
  document.getElementById('hero-line').textContent = scene.line;

  // An SVG shown with <img> does not always see the page's reduced-motion preference,
  // so ask for the still version (the SVG's #still:target rule) explicitly. The query
  // makes it a separate image: Chromium reuses a loaded SVG image whose URL differs only
  // by its fragment, which would keep it moving after the preference changes.
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const svgs = [];
  const setMotion = () => {
    for (const [img, url] of svgs) img.src = still.matches ? `${url}?still#still` : url;
  };

  const imgs = scene.layers.map((layer) => {
    const [file, extra] = Array.isArray(layer) ? layer : [layer];
    const img = document.createElement('img');
    img.className = extra ? `hero-layer ${extra}` : 'hero-layer';
    img.alt = '';
    img.decoding = 'async';
    const url = new URL(file, dir).href;
    if (file.endsWith('.svg')) svgs.push([img, url]);
    else img.src = url;
    return img;
  });
  imgs[0].fetchPriority = 'high';
  setMotion();
  still.addEventListener('change', setMotion);

  // Fade the scene in once its pictures are ready, not while they are still arriving.
  stage.classList.add('is-loading');
  stage.replaceChildren(...imgs);
  Promise.allSettled(imgs.map((img) => img.decode())).then(() => stage.classList.remove('is-loading'));
}
