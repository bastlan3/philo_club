"""Hero scenes: a pre-rendered static base (SVG -> WebP) plus light animated SVG layers.

Each scene lives in scenes/<name>.py; shared helpers are in common.py. This module gathers them.
Usage: python3 gen.py <scene>  (writes preview-<scene>.html, base-<scene>.html and, for the vat, mid-<scene>.html)
"""
import os, random, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import VB, svg, f, GRAIN, grain_rect, catmull, SHARED_KEYFRAMES  # noqa: E402  (re-exported)
from scenes import cave, river, bat, mary, vat  # noqa: E402

MODULES = {'cave': cave, 'river': river, 'bat': bat, 'mary': mary, 'vat': vat}
SCENES = {name: mod.scene for name, mod in MODULES.items()}
KEYFRAMES = '\n'.join([SHARED_KEYFRAMES] + [mod.KEYFRAMES for mod in MODULES.values()])


def load(name):
    """The scene module scenes/<name>.py, imported on its own: a scene that is being
    edited (and may not even import) never breaks the others."""
    import importlib
    return MODULES.get(name) or importlib.import_module(f'scenes.{name}')


def preview(name):
    mod = load(name)
    keyframes = SHARED_KEYFRAMES + '\n' + mod.KEYFRAMES
    sc = mod.scene(random.Random(7))
    html = f'<img src="{name}-base.webp" alt="" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block">'
    if sc.get('mid'):
        html += f'<img src="{name}-mid.webp" alt="" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block;animation:{sc["mid_anim"]}">'
        open(f'mid-{name}.html', 'w').write(f'<!doctype html><html><body style="margin:0;background:transparent"><svg viewBox="0 0 1600 700" width="1600" height="700" style="display:block">{sc["mid"]}</svg></body></html>')
    html += ''.join(svg(l) for l in sc['layers'])
    for k, v in sc['holes'].items():
        html = html.replace('{{hero.%s}}' % k, f(v))
    page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;background:#111;font-family:Inter,system-ui,sans-serif}}
{keyframes}
</style></head><body>
<section class="phx" style="position: relative; height: 640px; overflow: hidden; background: {sc['bg']}">
{html}
<div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(10,7,5,.45) 0%, rgba(10,7,5,0) 20%, rgba(10,7,5,0) 46%, rgba(10,7,5,.84) 100%)"></div>
<div style="position:absolute;left:0;right:0;bottom:0;max-width:1040px;margin:0 auto;padding:0 32px 48px;color:#F6EFE3">
<p style="margin:0 0 14px;font-size:13px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#F2B98C">A reading group for [lab name]</p>
<h1 style="margin:0;max-width:680px;font-family:Georgia,serif;font-weight:400;font-size:56px;line-height:1.05">We read one text, then argue about it for ninety minutes.</h1>
<p style="margin:18px 0 0;max-width:560px;font-size:18px;line-height:1.6;color:#E6DCCB">Open to everyone in the lab. No preparation beyond the reading.</p></div>
</section></body></html>'''
    open(f'preview-{name}.html', 'w').write(page)
    open(f'base-{name}.html', 'w').write(f'<!doctype html><html><body style="margin:0;background:{sc["bg"]}"><svg viewBox="0 0 1600 700" width="1600" height="700" style="display:block">{sc["base"]}</svg></body></html>')


if __name__ == '__main__':
    preview(sys.argv[1])
    print('ok')
