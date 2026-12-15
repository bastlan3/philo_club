# Site export of the five original scenes

`assets/hero/` holds the five original scenes (cave, river, bat, mary, vat) as the home
page loads them. They were extracted from the approved artboard, not regenerated:

- `extract.py <repo> <out>` pulls each scene's animated layers out of
  `design/canvas/Main.dc.html` (version e34b2f9) into standalone SVGs. It fixes the random
  delays, keeps only the keyframes used, and adds the `#still:target` and
  reduced-motion rules.
- `bake_sh2.js` pre-renders the blurred moving shadows of the cave into the SVG, because
  live blur was too slow.

New scenes are made with `../export_site.py <scene>` from their `scenes/<scene>.py`.
