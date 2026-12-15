"""Extract the hero scenes' animated layers from design/canvas/Main.dc.html (commit e34b2f9) into standalone SVGs."""
import re, sys, os, shutil
from xml.dom import minidom
repo, out = sys.argv[1], sys.argv[2]
lines = open(os.path.join(repo, 'design/canvas/Main.dc.html'), encoding='utf-8').read().split('\n')
kf_src = ''.join(lines[14:20])
keyframes = {m.group(1): m.group(0) for m in re.finditer(r'@keyframes (hx-[a-z]+)\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}', kf_src)}
art = lines[42]
blocks = dict(re.findall(r'<sc-if value="\{\{is_(\w+)\}\}"[^>]*>(.*?)</sc-if>', art))
# fixed stand-ins for the artboard's random {{hero.dN}} delays (seed 0.5)
DELAYS = {f'{{{{hero.d{i}}}}}': f'{-(i * 22 + 11)}' for i in range(5)}

def layers(block):
    return [m.group(1) for m in re.finditer(r'<svg [^>]*>(.*?)</svg>', block)]

def doc(body):
    for k, v in DELAYS.items():
        body = body.replace(k, v)
    assert '{{' not in body and '}}' not in body
    used = sorted(set(re.findall(r'animation: (hx-[a-z]+)', body)))
    style = ''.join(keyframes[k] for k in used)
    # Reduced motion freezes the scene where it starts. An SVG shown with <img> may not see the
    # page's preference, so hero.js also asks for it explicitly with the #still fragment.
    style += ('@media (prefers-reduced-motion: reduce){*{animation-play-state:paused !important}}'
              '#still:target *{animation-play-state:paused !important}')
    svg = ('<svg id="still" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 700" preserveAspectRatio="xMidYMid slice">'
           f'<style>{style}</style>{body}</svg>\n')
    minidom.parseString(svg)  # well-formed XML
    return svg

def take(body, pattern):
    m = re.search(pattern, body)
    assert m, pattern
    return body[:m.start()] + body[m.end():], re.sub(r'mix-blend-mode: [a-z-]+; ', '', m.group(0))

files = {}
cv = layers(blocks['cave'])
files['cave-glow'] = cv[0].replace('mix-blend-mode: screen; ', '')
files['cave'] = ''.join(cv[1:])
files['river'] = ''.join(layers(blocks['river']))
files['bat'] = ''.join(layers(blocks['bat']))

def river_unmask(body):
    # The river's ripples are masked so they pass behind the standing figure. A full-frame mask
    # is redrawn offscreen on every frame (about 15 fps); draw the masked group twice instead:
    # clipped to everything outside a box round the figure, and masked only inside that box.
    start = body.index('<g mask="url(#rv-rm)">')
    depth, i = 0, start
    while True:
        o, c = body.find('<g', i), body.find('</g>', i)
        if o != -1 and o < c: depth, i = depth + 1, o + 2
        else:
            depth, i = depth - 1, c + 4
            if depth == 0: break
    inner = body[start + len('<g mask="url(#rv-rm)">'):i - 4]
    x, y, w, h = 1220, 370, 84, 182  # figure: translate(1258 536) scale(0.86) of x -38..47.5, y -186..12
    clip = (f'<defs><clipPath id="rv-out"><path clip-rule="evenodd" '
            f'd="M0,0H1600V700H0Z M{x},{y}h{w}v{h}h-{w}Z"></path></clipPath></defs>')
    body = body[:start] + clip + f'<g clip-path="url(#rv-out)">{inner}</g><g mask="url(#rv-rm)">{inner}</g>' + body[i:]
    return body.replace('maskUnits="userSpaceOnUse" x="0" y="0" width="1600" height="700"',
                        f'maskUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w}" height="{h}"')

files['river'] = river_unmask(files['river'])
mr = layers(blocks['mary'])
rest, light = take(mr[0], r'<defs><radialGradient id="mr-breath".*?</defs><rect [^>]*mix-blend-mode: soft-light[^>]*></rect>')
files['mary-light'], files['mary'] = light, rest + ''.join(mr[1:])
vt = layers(blocks['vat'])
rest, pulse = take(vt[0], r'<defs><radialGradient id="vt-pulse".*?</defs><rect [^>]*mix-blend-mode: screen[^>]*></rect>')
# The floating layer moves inside the SVG: as a separately animated <img> under the blended
# pulse it cost about 10 fps. Its transparent WebP is embedded (an SVG image loads nothing).
import base64
mid = base64.b64encode(open(os.path.join(repo, 'design/hero/images/vat-mid.webp'), 'rb').read()).decode()
mid = ('<image width="1600" height="700" preserveAspectRatio="xMidYMid slice" '
       f'href="data:image/webp;base64,{mid}" style="animation: hx-hover 7s ease-in-out infinite"></image>')
files['vat-pulse'], files['vat'] = pulse, mid + rest + ''.join(vt[1:])
assert len(vt) == 1 and 'mix-blend-mode' not in ''.join(v for k, v in files.items())

os.makedirs(out, exist_ok=True)
for name, body in files.items():
    open(os.path.join(out, name + '.svg'), 'w', encoding='utf-8').write(doc(body))
for name in ['cave', 'river', 'bat', 'mary', 'vat']:
    shutil.copyfile(os.path.join(repo, f'design/hero/images/{name}-base.webp'), os.path.join(out, f'{name}-base.webp'))
print({k: len(v) for k, v in files.items()}, sorted(keyframes))
