"""Phone artboards (light and dark): the hero picture is cropped around each scene's subject, the text sits below it."""
import random, re, sys
import gen

ASSETS = {
    'cave': '/_blob/9c8cd7654949e0e96327167f6e76bf8a',
    'river': '/_blob/4557e59bcd58be736aa2bb5830dfef34',
    'bat': '/_blob/b33f0864a65a46a88940e2ebb676d41a',
    'mary': '/_blob/a5800198b31dd2227a8892715e9aeea5',
    'vat': '/_blob/4adbdf90f1838c7d263003c76fbb92bb',
    'vat-mid': '/_blob/899d1195db5a99e04cfbfe11b8727590',
}
LOCAL = '--local' in sys.argv
if LOCAL:
    ASSETS = {k: f'{k}-base.webp' if k != 'vat-mid' else 'vat-mid.webp' for k in ASSETS}

PIC_H = 430
IMG = 'position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block'
ORDER = ['cave', 'river', 'bat', 'mary', 'vat']
blocks = []
for i, name in enumerate(ORDER):
    sc = gen.SCENES[name](random.Random(7))
    inner = f'<img src="{ASSETS[name]}" alt="" style="{IMG}">'
    if sc.get('mid'):
        inner += f'<img src="{ASSETS[name + "-mid"]}" alt="" style="{IMG}; animation: {sc["mid_anim"]}">'
    inner += ''.join(gen.svg(l) for l in sc['layers'])
    flag = 'true' if i == 0 else 'false'
    blocks.append(f'<sc-if value="{{{{is_{name}}}}}" hint-placeholder-val="{{{{ {flag} }}}}">{inner}</sc-if>')

kf = gen.KEYFRAMES.split('\n')
packed = [''.join(kf[i:i + 3]) for i in range(0, len(kf), 3)]

THEMES = {
    'light': dict(file='Phone.dc.html', title='Philosophy Club — home on a phone', ground='#F3EDE2', panel='#E9E1D2', rule='#DDD3C2', ink='#1F1B16',
                  body='#4A4238', muted='#5C5347', link='#1F3A8A', linkh='#142660', accent='#9A3412', btn='#1F1B16', btntext='#FFFFFF', menu='#CBBFAA'),
    'dark': dict(file='Mobile.dc.html', title='Philosophy Club — home on a phone, dark', ground='#1C1814', panel='#28221C', rule='#3A322A', ink='#EDE4D3',
                 body='#D2C6B2', muted='#B3A794', link='#A9BDF5', linkh='#C8D5FA', accent='#F0A574', btn='#EDE4D3', btntext='#1C1814', menu='#4A4036'),
}
BAND = '#14100D'

LOGIC = r'''<script type="text/x-dc" data-dc-script data-props='{"scene": {"editor": "enum", "options": ["random", "cave", "river", "bat", "mary", "vat"], "default": "random", "section": "Hero illustration"}, "$preview": {"width": 390, "height": HEIGHT}}'>
class Component extends DCLogic {
  constructor(props) {
    super(props);
    const all = ['cave', 'river', 'bat', 'mary', 'vat'];
    this.state = { pick: all[Math.floor(Math.random() * all.length)], seed: Math.random() };
  }
  renderVals() {
    const scene = (this.props.scene && this.props.scene !== 'random') ? this.props.scene : this.state.pick;
    const info = {
      cave: ['Plato’s cave', 'Republic VII', 'Prisoners take the shadows on the wall for the world itself.', 'Firelight flickers on a rough cave wall. Shadows of a statue, a horse, an amphora, an eagle and a tree pass slowly across it, watched by seated prisoners.', 60],
      river: ['Heraclitus’ river', 'c. 500 BC', 'You cannot step into the same river twice.', 'Dusk over a wide river. A figure with a staff stands in the water facing the low sun while light glitters and drifts on the current.', 76],
      bat: ['What is it like to be a bat?', 'Nagel, 1974', 'Every fact about echolocation, and still no idea what it is like from the inside.', 'A bat flies across a moonlit sky above a pine forest, sending out widening rings of sound towards a moth.', 66],
      mary: ['Mary’s room', 'Jackson, 1982', 'She knows every physical fact about colour. Does she learn something when she first sees red?', 'A grey, panelled room. A woman sits with her back to us by a window; on the table an apple slowly turns red, then grey again.', 74.4],
      vat: ['Brain in a vat', 'Putnam, 1981', 'If every signal you received were simulated, could you tell? Could you even say so?', 'A brain floats in a glowing glass vat, wired to monitors that show a simulated landscape, while bubbles rise and pulses run along the cables.', 75],
    }[scene];
    const s = this.state.seed;
    const hero = {};
    for (let i = 0; i < 5; i++) hero['d' + i] = -((i * 22 + s * 22)).toFixed(1);
    return {
      is_cave: scene === 'cave', is_river: scene === 'river', is_bat: scene === 'bat', is_mary: scene === 'mary', is_vat: scene === 'vat',
      title: info[0], source: info[1], line: info[2], alt: info[3], focus: info[4], hero,
    };
  }
}
</script>
</body>
</html>
'''


def page(t, height):
    style = f'body{{margin:0;background:{t["ground"]}}}\na{{color:{t["link"]}}}a:hover{{color:{t["linkh"]}}}\n' + '\n'.join(packed)
    row = (lambda date, title: f'<a href="#" style="display: flex; flex-direction: column; gap: 2px; padding: 14px 0; border-top: 1px solid {t["rule"]}; text-decoration: none; color: {t["ink"]}">'
           f'<span style="font-size: 13px; color: {t["muted"]}">{date}</span><span style="font-family: Newsreader, Georgia, serif; font-size: 18px; line-height: 1.3">{title}</span></a>')
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{t["title"]}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;1,6..72,400&amp;family=Inter:wght@400;500;600&amp;display=swap">
<style>
{style}
</style>
</helmet>
<div style="width: 390px; box-sizing: border-box; font-family: Inter, system-ui, sans-serif; background: {t["ground"]}; color: {t["ink"]}">
  <header style="display: flex; align-items: center; justify-content: space-between; padding: 12px 20px; background: {t["ground"]}; border-bottom: 1px solid {t["rule"]}">
    <span style="display: flex; flex-direction: column"><span style="font-family: Newsreader, Georgia, serif; font-size: 22px; font-weight: 600; line-height: 1.1">Philosophy Club</span><span style="font-size: 12px; color: {t["muted"]}">[Lab name]</span></span>
    <button type="button" aria-label="Open menu" style="width: 44px; height: 44px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid {t["menu"]}; border-radius: 999px; background: transparent; color: {t["ink"]}"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"></path></svg></button>
  </header>
  <section aria-labelledby="m-hero" style="background: {BAND}; color: #F6EFE3">
    <div class="phx" role="img" aria-label="{{{{alt}}}}" style="position: relative; height: {PIC_H}px; overflow: hidden; animation: hx-fade 1.4s ease-out both">
      <div style="position: absolute; top: 0; left: 50%; height: 100%; aspect-ratio: 1600 / 700; transform: translateX(-{{{{focus}}}}%)">
        {"".join(blocks)}
      </div>
      <div style="position: absolute; inset: 0; background: linear-gradient(180deg, rgba(20,16,13,.3) 0%, rgba(20,16,13,0) 16%, rgba(20,16,13,0) 62%, {BAND} 100%)"></div>
    </div>
    <div style="position: relative; margin-top: -36px; padding: 0 20px 30px; display: flex; flex-direction: column; gap: 14px">
      <p style="margin: 0; font-size: 12px; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase; color: #F2B98C">A reading group for [lab name]</p>
      <h1 id="m-hero" style="margin: 0; font-family: Newsreader, Georgia, serif; font-weight: 400; font-size: 36px; line-height: 1.06; letter-spacing: -0.02em; color: #F6EFE3">We read one text, then argue about it for ninety minutes.</h1>
      <p style="margin: 0; font-size: 16px; line-height: 1.55; color: #E6DCCB">Open to everyone in the lab. No preparation beyond the reading. [Day], 17:00–18:30, [room].</p>
      <p style="margin: 6px 0 0; display: flex; flex-direction: column; gap: 3px; padding-top: 12px; border-top: 1px solid rgba(246,239,227,.28); font-size: 13px; line-height: 1.5; color: #D9CEBC">
        <span style="font-family: Newsreader, Georgia, serif; font-style: italic; font-size: 16px; color: #F6EFE3">{{{{title}}}}<span style="font-style: normal; font-family: Inter, system-ui, sans-serif; font-size: 12px; color: #BFB3A0"> · {{{{source}}}}</span></span>{{{{line}}}}</p>
    </div>
  </section>
  <main style="padding: 30px 20px 36px; display: flex; flex-direction: column; gap: 34px">
    <section aria-labelledby="m-next" style="display: flex; flex-direction: column; gap: 12px; padding-top: 16px; border-top: 2px solid {t["ink"]}">
      <h2 id="m-next" style="margin: 0; font-size: 12px; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase; color: {t["muted"]}">Next · Thu 8 Jan · 17:00</h2>
      <p style="margin: 0; font-family: Newsreader, Georgia, serif; font-size: 27px; font-weight: 600; line-height: 1.15">Where does the mind stop?</p>
      <p style="margin: 0; font-size: 15px; line-height: 1.55; color: {t["body"]}">Is Otto’s notebook part of his memory? We take the extended-mind thesis seriously, then try to break it. Led by [name], [room].</p>
      <div style="display: flex; flex-direction: column; gap: 6px; padding: 14px 16px; background: {t["panel"]}; border-radius: 8px; font-size: 14px; line-height: 1.5">
        <span style="font-size: 11px; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; color: {t["muted"]}">Read before</span>
        <span><span style="font-family: Newsreader, Georgia, serif; font-style: italic; font-size: 16px">The Extended Mind</span> — Clark &amp; Chalmers, 1998 · <a href="#">PDF</a></span>
      </div>
      <div style="display: flex; flex-direction: column; gap: 10px; margin-top: 4px">
        <a href="#" style="display: inline-flex; justify-content: center; align-items: center; min-height: 48px; background: {t["btn"]}; color: {t["btntext"]}; border-radius: 999px; text-decoration: none; font-size: 15px; font-weight: 600">Session details</a>
        <a href="#" style="display: inline-flex; justify-content: center; align-items: center; min-height: 48px; border: 1px solid {t["menu"]}; color: {t["ink"]}; border-radius: 999px; text-decoration: none; font-size: 15px; font-weight: 500">Add to calendar</a>
      </div>
    </section>
    <section aria-labelledby="m-up" style="display: flex; flex-direction: column">
      <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px"><h2 id="m-up" style="margin: 0; font-family: Newsreader, Georgia, serif; font-size: 23px; font-weight: 600">After that</h2><a href="#" style="font-size: 14px; font-weight: 500">All sessions →</a></div>
      {row('Thu 22 Jan', 'Can a language model mean anything?')}
      {row('Thu 5 Feb', 'Predictive processing: theory or framework?')}
      <div style="display: flex; flex-direction: column; gap: 2px; padding: 14px 0; border-top: 1px solid {t["rule"]}; border-bottom: 1px solid {t["rule"]}"><span style="font-size: 13px; color: {t["accent"]}; text-decoration: line-through">Thu 19 Feb</span><span style="font-family: Newsreader, Georgia, serif; font-size: 18px; color: {t["muted"]}; text-decoration: line-through">What is it like to be a bat?</span><span style="font-size: 13px; font-weight: 500; color: {t["accent"]}">Cancelled — moved to 26 Feb</span></div>
    </section>
  </main>
  <footer style="padding: 22px 20px 28px; border-top: 1px solid {t["rule"]}; display: flex; flex-direction: column; gap: 6px; font-size: 14px; color: {t["muted"]}">
    <span>Philosophy Club · [Lab name]</span><span>Questions: <a href="#">[contact email]</a></span>
  </footer>
</div>
</x-dc>
''' + LOGIC.replace('HEIGHT', str(height))


H = int(dict(a.split('=') for a in sys.argv[1:] if '=' in a).get('h', 1500))
for key, t in THEMES.items():
    out = page(t, H)
    path = (f'phone-{key}-local.html' if LOCAL else f'../canvas/project/{t["file"]}')
    open(path, 'w').write(out)
    print(path, len(out))
