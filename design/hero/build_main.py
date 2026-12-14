"""Assemble project/Main.dc.html: full-width realistic hero (5 scenes) + the existing lower sections."""
import random, json, sys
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

kf = [l for l in gen.KEYFRAMES.split('\n')]
# pack keyframes three to a line to keep the helmet style short
packed = []
for i in range(0, len(kf), 3):
    packed.append(''.join(kf[i:i + 3]))
style = 'body{margin:0;background:#F3EDE2}\na{color:#1F3A8A}a:hover{color:#142660}\n' + '\n'.join(packed)

src = open('../canvas/project/Main.dc.html').read()
head = src[:src.index('<helmet>')]
header = src[src.index('<div style="font-family: Inter'):src.index('<main ')]
tail = open('../canvas/main_tail.html').read()
footer = src[src.index('  <footer'):src.index('</x-dc>')]

hero = f'''<section aria-labelledby="hero-h" style="position: relative; height: 640px; overflow: hidden; background: {{{{bg}}}}; color: #F6EFE3">
    <div class="phx" role="img" aria-label="{{{{alt}}}}" style="position: absolute; inset: 0; animation: hx-fade 1.4s ease-out both">
      {"".join(blocks)}
    </div>
    <div style="position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,7,5,.38) 0%, rgba(10,7,5,0) 18%, rgba(10,7,5,0) 44%, rgba(10,7,5,.84) 100%), linear-gradient(90deg, rgba(10,7,5,.42) 0%, rgba(10,7,5,0) 58%)"></div>
    <div style="position: absolute; left: 0; right: 0; bottom: 0; max-width: 1040px; margin: 0 auto; padding: 0 32px 52px; display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 24px 48px">
      <div style="display: flex; flex-direction: column; gap: 18px; max-width: 660px">
        <p style="margin: 0; font-size: 13px; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase; color: #F2B98C">A reading group for [lab name]</p>
        <h1 id="hero-h" style="margin: 0; font-family: Newsreader, Georgia, serif; font-weight: 400; font-size: 58px; line-height: 1.04; letter-spacing: -0.02em; color: #F6EFE3; text-wrap: balance">We read one text, then argue about it for ninety minutes.</h1>
        <p style="margin: 0; max-width: 540px; font-size: 18px; line-height: 1.6; color: #E6DCCB">Open to everyone in the lab. No preparation beyond the reading; no background in philosophy needed. [Day], 17:00–18:30, [room].</p>
      </div>
      <p style="margin: 0; width: 260px; display: flex; flex-direction: column; gap: 4px; padding-top: 12px; border-top: 1px solid rgba(246,239,227,.35); font-size: 13px; line-height: 1.5; color: #D9CEBC">
        <span style="font-family: Newsreader, Georgia, serif; font-style: italic; font-size: 17px; color: #F6EFE3">{{{{title}}}}<span style="font-style: normal; font-family: Inter, system-ui, sans-serif; font-size: 12px; color: #BFB3A0"> · {{{{source}}}}</span></span>{{{{line}}}}</p>
    </div>
  </section>

  <main style="max-width: 1040px; margin: 0 auto; padding: 0 32px 96px">
    '''

logic = r'''<script type="text/x-dc" data-dc-script data-props='{"scene": {"editor": "enum", "options": ["random", "cave", "river", "bat", "mary", "vat"], "default": "random", "section": "Hero illustration"}, "$preview": {"width": 1280, "height": 1740}}'>
class Component extends DCLogic {
  constructor(props) {
    super(props);
    const all = ['cave', 'river', 'bat', 'mary', 'vat'];
    this.state = { pick: all[Math.floor(Math.random() * all.length)], seed: Math.random() };
  }
  renderVals() {
    const scene = (this.props.scene && this.props.scene !== 'random') ? this.props.scene : this.state.pick;
    const info = {
      cave: ['Plato’s cave', 'Republic VII', 'Prisoners take the shadows on the wall for the world itself.', 'Firelight flickers on a rough cave wall. Shadows of a statue, a horse, an amphora, an eagle and a tree pass slowly across it, watched by seated prisoners.', '#110704'],
      river: ['Heraclitus’ river', 'c. 500 BC', 'You cannot step into the same river twice.', 'Dusk over a wide river. A figure with a staff stands in the water facing the low sun while light glitters and drifts on the current.', '#46506c'],
      bat: ['What is it like to be a bat?', 'Nagel, 1974', 'Every fact about echolocation, and still no idea what it is like from the inside.', 'A bat flies across a moonlit sky above a pine forest, sending out widening rings of sound towards a moth.', '#0b1426'],
      mary: ['Mary’s room', 'Jackson, 1982', 'She knows every physical fact about colour. Does she learn something when she first sees red?', 'A grey, panelled room. A woman sits with her back to us by a window; on the table an apple slowly turns red, then grey again.', '#5f5f5d'],
      vat: ['Brain in a vat', 'Putnam, 1981', 'If every signal you received were simulated, could you tell? Could you even say so?', 'A brain floats in a glowing glass vat, wired to monitors that show a simulated landscape, while bubbles rise and pulses run along the cables.', '#0b1a1d'],
    }[scene];
    const s = this.state.seed;
    const hero = {};
    for (let i = 0; i < 5; i++) hero['d' + i] = -((i * 22 + s * 22)).toFixed(1);
    return {
      is_cave: scene === 'cave', is_river: scene === 'river', is_bat: scene === 'bat', is_mary: scene === 'mary', is_vat: scene === 'vat',
      title: info[0], source: info[1], line: info[2], alt: info[3], bg: info[4], hero,
    };
  }
}
</script>
</body>
</html>
'''

tail = tail.replace('<section aria-labelledby="next-h" style="margin-top: 64px;', '<section aria-labelledby="next-h" style="margin-top: 72px;', 1)
out = head + '<helmet>\n' + src[src.index('<link rel="stylesheet"'):src.index('<style>')] + '<style>\n' + style + '\n</style>\n</helmet>\n' + header + hero + tail.strip() + '\n</x-dc>\n' + logic
open('../canvas/Main.new.dc.html' if not LOCAL else 'main-local.html', 'w').write(out)
print(len(out), 'bytes;', style.count('\n') + 1, 'style lines')
