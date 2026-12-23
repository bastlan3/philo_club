// Home page hero: pick one of the illustrated scenes and load only its files.
// Each scene is a WebP backdrop with, on top, either self-contained animated SVG layers
// (their keyframes, and a prefers-reduced-motion rule, live inside each SVG) or a looping
// video of the same rendered scene. The video is skipped for reduced motion and data saving.
// ?scene=river (etc.) forces a scene. Without JavaScript the hero shows the cave.

const SCENES = {
  cave: {
    title: 'Plato’s cave', source: 'Republic VII',
    line: 'Prisoners take the shadows on the wall for the world itself.',
    alt: 'Firelight on a rough cave wall carries the shadows of a horse, an amphora, a bird and a small statue, drifting slowly past as the fire breathes. In the dark foreground, three seated prisoners watch with their backs to us.',
    layers: ['cave-still.webp', 'cave.mp4'],
  },
  river: {
    title: 'Heraclitus’ river', source: 'c. 500 BC',
    line: 'You cannot step into the same river twice.',
    alt: 'A low sun shines through haze over wide, slow water broken by dark stones. On a flat rock in the foreground lie a pair of leather sandals, a wooden staff and two wet footprints leading to the water, which ripples and glitters past.',
    layers: ['river-still.webp', 'river.mp4'],
  },
  bat: {
    title: 'What is it like to be a bat?', source: 'Nagel, 1974',
    line: 'Every fact about echolocation, and still no idea what it is like from the inside.',
    alt: 'A long-eared bat flies through a moonlit night, moonlight showing the bones and veins in its thin brown wings, with a small pale moth just ahead of it and a misty conifer valley out of focus below. Its wings beat in slow motion while thin cloud drifts past the moon and tiny droplets in the air catch the light for an instant.',
    layers: ['bat-still.webp', 'bat.mp4'],
  },
  mary: {
    title: 'Mary’s room', source: 'Jackson, 1982',
    line: 'She knows every physical fact about colour. Does she learn something when she first sees red?',
    alt: 'A room entirely in greys. On a wooden table stand an old black-and-white television showing an apple, a fan of grey paint swatches, a glass of water and books. Leaf shadows sway on the wall, and a real apple slowly turns from red to grey and back.',
    layers: ['mary-still.webp', 'mary.mp4'],
  },
  vat: {
    title: 'Brain in a vat', source: 'Putnam, 1981',
    line: 'If every signal you received were simulated, could you tell? Could you even say so?',
    alt: 'A brain floats in a lit glass vat on a dark laboratory bench, fine wires running into it, while bubbles rise around it. Beside it a monitor shows the world it is being given: a sunset over a calm sea.',
    layers: ['vat-still.webp', 'vat.mp4'],
  },
  chinese: {
    title: "The Chinese room", source: "Searle, 1980",
    line: "Following rules for symbols can produce the right answers without understanding a word of them.",
    alt: 'A desk at night under a green lamp: an open rulebook pairing Chinese questions with answers, reading glasses, a cup of tea, and a slip asking 你懂中文吗？ (do you understand Chinese?) in a brass mail slot. The slip drops behind the desk, someone’s shadow passes the slot, and the same question slides in again while the tea steams.',
    layers: ['chinese-still.webp', 'chinese.mp4'],
  },
  theseus: {
    title: "The ship of Theseus", source: "Plutarch, c. 100",
    line: "If every plank of a ship is replaced, one by one, is it still the same ship?",
    alt: 'A wooden ship stands in an old boat shed that opens onto a misty harbour, and it is never finished: one after another every plank, post and rail is hoisted off on ropes and a new one let down in its place. Fresh wood is pale, then turns golden, then grey, until its turn comes round again.',
    layers: ['theseus-still.webp', 'theseus.mp4'],
  },
  butterfly: {
    title: "The butterfly dream", source: "Zhuangzi, c. 300 BC",
    line: "Zhuangzi dreamt he was a butterfly. Or is a butterfly now dreaming it is Zhuangzi?",
    alt: 'Late sun falls across an empty reed mat in an open wooden pavilion, with a folded robe left behind and a bamboo-slip book leaning on a headrest. A swallowtail butterfly rests on the edge of the book, slowly opening and closing its glowing wings while leaf shadows sway over the mat.',
    layers: ['butterfly-still.webp', 'butterfly.mp4'],
  },
  trolley: {
    title: "The trolley problem", source: "Foot, 1967",
    line: "A runaway tram will kill five unless you pull a lever that sends it toward one. Should you pull it?",
    alt: 'A wet cast-iron switch lever stands unattended beside a railway line that splits in two in the morning fog; far off, five blurred figures work on one track and one on the other, with the warm lamp of an old tram beyond them. The fog drifts, the lamp glows softly and now and then a drop falls from the lever.',
    layers: ['trolley-still.webp', 'trolley.mp4'],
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

  const video = scene.layers.find((l) => String(l).endsWith('.mp4'));
  const imgs = scene.layers.filter((l) => l !== video).map((layer) => {
    const [file, extra] = Array.isArray(layer) ? layer : [layer];
    const img = document.createElement('img');
    img.className = extra ? `hero-layer ${extra}` : 'hero-layer';
    img.alt = '';
    img.decoding = 'async';
    img.addEventListener('error', () => img.remove()); // plain background rather than a broken-image icon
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

  // The video starts on the frame the still shows, so it can fade in whenever it is ready.
  if (video && !navigator.connection?.saveData) {
    let clip = null;
    let paused = false;
    // Motion that lasts must be possible to stop (WCAG 2.2.2).
    const pause = document.createElement('button');
    pause.type = 'button';
    pause.className = 'hero-pause';
    const label = () => {
      pause.setAttribute('aria-label', paused ? 'Play the animation' : 'Pause the animation');
      pause.classList.toggle('is-paused', paused);
    };
    pause.addEventListener('click', () => {
      paused = !paused;
      if (paused) clip?.pause(); else clip?.play().catch(() => {});
      label();
    });
    label();
    pause.hidden = true;
    hero.append(pause);
    const setVideo = () => {
      if (still.matches) { clip?.remove(); clip = null; pause.hidden = true; return; }
      if (clip) return;
      clip = document.createElement('video');
      paused = false;
      label();
      clip.className = 'hero-layer hero-video';
      Object.assign(clip, { muted: true, loop: true, playsInline: true, autoplay: true, src: new URL(video, dir).href });
      clip.setAttribute('aria-hidden', 'true');
      clip.addEventListener('error', () => { clip?.remove(); clip = null; pause.hidden = true; }, { once: true });
      clip.addEventListener('playing', () => { clip?.classList.add('is-playing'); pause.hidden = false; }, { once: true });
      stage.append(clip);
      clip.play().catch(() => { /* autoplay refused: the still stays */ });
    };
    setVideo();
    still.addEventListener('change', setVideo);
  }
}
