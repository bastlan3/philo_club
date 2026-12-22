"""Put a finished scene on the page: python install.py SCENE OUT FOCUS BG "ALT TEXT"   (OUT.mp4, OUT-still.webp)"""
import glob, os, re, shutil, sys
n, out, focus, bg, alt = sys.argv[1:]
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
shutil.copy(out + '.mp4', f'assets/hero/{n}.mp4'); shutil.copy(out + '-still.webp', f'assets/hero/{n}-still.webp')
def sub(path, pat, new):
    t = open(path).read(); t2, k = re.subn(pat, lambda m: new, t, flags=re.S); assert k == 1, (path, pat, k); open(path, 'w').write(t2)
q = alt.replace("'", '’'); assert '"' not in q
t = open('assets/js/hero.js').read(); i = t.index(f'  {n}: {{'); j = t.index('\n  },', i); b = t[i:j]
b, k = re.subn(r'    alt: .*?,\n    layers: .*', lambda m: f"    alt: '{q}',\n    layers: ['{n}-still.webp', '{n}.mp4'],", b, flags=re.S); assert k == 1
open('assets/js/hero.js', 'w').write(t[:i] + b + t[j:])
sub('assets/css/home.css', rf'\.hero-{n}\s*\{{ --hero-bg[^}}]*\}}', f'.hero-{n} {{ --hero-bg: {bg}; --hero-focus: {focus}; }}')
if n == 'cave':  # also the scene shown without JavaScript
    sub('_includes/hero.html', r'(?<=id="hero-art" )role="img" aria-label="[^"]*"', f'role="img" aria-label="{q}"')
for f in glob.glob(f'assets/hero/{n}-*') + glob.glob(f'assets/hero/{n}.svg'):
    if not f.endswith('-still.webp'): os.remove(f); print('removed', f)
