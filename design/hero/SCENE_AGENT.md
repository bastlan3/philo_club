# Improving one hero scene

The hero is five scenes: `cave` (Plato), `river` (Heraclitus), `bat` (Nagel), `mary` (Mary's room) and `vat` (Putnam).
Each one is a static backdrop baked to WebP, with light animated SVG layers on top. Work from `design/hero/`.

## Files
- Edit only `scenes/<scene>.py`. It holds `def scene(rnd)`, the scene's own helpers and constants, and its `KEYFRAMES` string.
- Never edit `common.py` (shared helpers and shared keyframes), `gen.py`, or any other scene module.
  Other agents are editing those other scenes at the same time.
- Name any new `@keyframes` `hx-<scene>-...` (for example `hx-bat-glide`) and add it to the `KEYFRAMES` string in your scene file.
  Several rules can share one line. The page builders pack all keyframe lines into a short style block, so add as few new lines as you can.
- `scene(rnd)` returns a dict with `base` (static SVG, baked to WebP), `layers` (animated SVG strings), `holes`, `bg`,
  and optionally `mid` and `mid_anim` (a transparent baked layer, used by the vat), `period` and `n`.
  Keep these keys.
- The scene is always generated with `random.Random(7)`. Adding or moving `rnd` calls changes everything drawn after them, which is fine for your own scene.

## Build and check
- `python3 gen.py <scene>` writes `preview-<scene>.html`, `base-<scene>.html` and, for the vat, `mid-<scene>.html`.
- `sh bake.sh <scene>` runs `gen.py`, then bakes the static backdrop to `<scene>-base.webp`, and for the vat also the transparent `mid` layer to `vat-mid.webp`. Run it again after every change to `base` or `mid`.
- `node shot2.js <scene> 3000,9000` opens the preview at 1280×640, saves `shot-<scene>-3000.png` and `shot-<scene>-9000.png`, and prints fps.
- `node perf2.js <scene>` prints fps with chosen elements disabled. Edit its `variants` list to test what costs frames.
- A scene must hold at least 45 fps in `shot2.js`.

## Performance rules learned so far
- No SVG filters on anything inside animated layers. Put filtered or static detail in the baked `base`.
- No full-frame `mix-blend-mode` rectangles beyond the one the scene already has.
- Animate only `transform` and `opacity`.
- A CSS transform replaces the element's `transform` attribute. Nest groups: put the animation on an outer `<g>` and the placement on an inner one.
- Use `transform-box: fill-box` (with a suitable `transform-origin`) when rotating or skewing around the element itself.

## Composition
- Canvas: viewBox 1600×700, drawn with `preserveAspectRatio="xMidYMid slice"`.
- Desktop hero: 1280×640, which shows about viewBox x 100–1500.
- The headline block covers about viewBox x 230–930, y 440–645, under a dark gradient. Detail there is mostly hidden, so keep the scene's main subject out of it.
- Phone: shows only a window around a focus point. Visible viewBox x ranges:

  | scene | visible x |
  |-------|-----------|
  | cave  | 642–1278  |
  | river | 898–1534  |
  | bat   | 738–1374  |
  | mary  | 872–1508  |
  | vat   | 882–1518  |

## Visual standard
- Realistic and painterly, not toy or icon drawings.
- Look at the screenshots, and at crops of them at 2×, before calling anything done.
- Things that went wrong before: neon outlines, uniform rims, pictogram figures, regular stripes, and objects hidden under the headline.

## Deliverable
- The edited `scenes/<scene>.py`.
- The baked WebP files: `<scene>-base.webp`, and `vat-mid.webp` for the vat.
- Two screenshots from `shot2.js`.
- The fps that `shot2.js` measured.
