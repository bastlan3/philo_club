"""Export a scene to the live site's format (assets/hero/), as the home page loads it.

    python3 export_site.py <scene>

Needs <scene>-base.webp (run `sh bake.sh <scene>` first). Writes:
  ../../assets/hero/<scene>-base.webp   the baked backdrop (copied)
  ../../assets/hero/<scene>.svg         every animated layer in one self-contained SVG,
                                        with its keyframes and the reduced-motion rules
  site-preview-<scene>.html            the two stacked as <img>, like the live hero
The SVG is shown with <img>, so it can't load anything else: no external images or fonts.
"""
import os, random, re, shutil, sys

import gen
from common import SHARED_KEYFRAMES, f

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'hero')
STILL = ('@media (prefers-reduced-motion: reduce){*{animation-play-state:paused !important}}'
         '#still:target *{animation-play-state:paused !important}')


def export(name):
    mod = gen.load(name)
    sc = mod.scene(random.Random(7))
    if sc.get('mid'):
        sys.exit('export_site.py does not handle a baked "mid" layer; draw it in base or layers instead.')
    body = ''.join(sc['layers'])
    for k, v in sc.get('holes', {}).items():
        body = body.replace('{{hero.%s}}' % k, f(v))
    if '{{' in body:
        sys.exit('template placeholders left in the layers: ' + ', '.join(sorted(set(re.findall(r'\{\{[^}]*\}\}', body)))))
    # keep only the keyframes this scene uses
    blocks = re.findall(r'@keyframes\s+([\w-]+)\s*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}', SHARED_KEYFRAMES + '\n' + mod.KEYFRAMES)
    texts = re.findall(r'(@keyframes\s+[\w-]+\s*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\})', SHARED_KEYFRAMES + '\n' + mod.KEYFRAMES)
    used = ''.join(t for n, t in zip(blocks, texts) if re.search(r'\b' + re.escape(n) + r'\b', body))
    out = (f'<svg id="still" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 700" '
           f'preserveAspectRatio="xMidYMid slice"><style>{used}{STILL}</style>{body}</svg>')
    os.makedirs(SITE, exist_ok=True)
    open(os.path.join(SITE, f'{name}.svg'), 'w').write(out)
    shutil.copyfile(f'{name}-base.webp', os.path.join(SITE, f'{name}-base.webp'))
    img = 'position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block'
    open(f'site-preview-{name}.html', 'w').write(f'''<!doctype html><html><head><meta charset="utf-8"></head>
<body style="margin:0;background:#111"><section style="position:relative;height:640px;overflow:hidden;background:{sc['bg']}">
<img src="../../assets/hero/{name}-base.webp" alt="" style="{img}"><img src="../../assets/hero/{name}.svg" alt="" style="{img}">
<div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(10,7,5,.38) 0%, rgba(10,7,5,0) 18%, rgba(10,7,5,0) 44%, rgba(10,7,5,.84) 100%), linear-gradient(90deg, rgba(10,7,5,.42) 0%, rgba(10,7,5,0) 58%)"></div>
</section></body></html>''')
    kb = os.path.getsize(os.path.join(SITE, f'{name}.svg')) / 1024
    print(f'assets/hero/{name}.svg {kb:.1f} KB, {len(re.findall("@keyframes", used))} keyframes; site-preview-{name}.html')


if __name__ == '__main__':
    export(sys.argv[1])
