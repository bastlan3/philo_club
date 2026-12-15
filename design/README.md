# Design checkpoint

A snapshot of the "Marginalia" design direction as it stood in the Claude Design
canvas. Nothing in this folder is published with the site (`_config.yml` excludes it).

## `canvas/`

The canvas artboards, exactly as published:

| File | Artboard |
|---|---|
| `Main.dc.html` | Home, desktop, with the full-width illustrated hero |
| `Phone.dc.html` | Home on a phone, light |
| `Mobile.dc.html` | Home on a phone, dark |
| `Session.dc.html` | Session page |
| `Discussion.dc.html` | Discussion page: transcript and AI summary (members only) |
| `canvas.json` | Where each artboard sits on the canvas |

The artboards load their pictures from the canvas's own uploads (`/_blob/…`). The same
pictures are in `hero/images/`.

## `hero/`

The hero illustrations. Each scene is drawn in code as SVG:
- `gen.py` draws each scene's static backdrop and its animated layers.
- The backdrop is rendered once to a WebP in `hero/images/`, since live SVG filters were
  too slow to animate over.
- The animated layers, which use no filters, are drawn live on top.
- `gen.py` currently holds the unpublished second detail pass. `images/` and `canvas/`
  still match the first published version, which is commit `e34b2f9`.
- `shot2.js <scene> 3000,9000` takes screenshots at those times and reports frame rate.
  `perf2.js <scene>` measures frame rate with suspect elements switched off.

| Scene | Thought experiment |
|---|---|
| `cave` | Plato's cave |
| `river` | Heraclitus' river |
| `bat` | Nagel, "What is it like to be a bat?" |
| `mary` | Jackson, Mary's room |
| `vat` | Putnam, brain in a vat |

The `vat` scene also has a floating transparent layer, `vat-mid.webp`.

To render a backdrop again (this needs Playwright with Chromium, and Pillow):

```bash
cd design/hero
./bake.sh river
```

This writes `river-base.webp`, plus `preview-river.html` for watching the animation
locally; `node shot.js river 3000` takes a screenshot of it. Rendering can differ in the
last bits between browser versions, so `images/` keeps the exact published files.

`build_main.py` and `build_phone.py` turn the scenes into the canvas artboards. They were
written against a scratch layout (`../canvas/project/`), so read them as a record of how
the artboards were made rather than as scripts that run from here.

## Bringing it to the live site

- Copy the WebPs into `assets/`.
- Self-host Newsreader and Inter: the site's content security policy blocks Google Fonts.
- Load only the chosen scene's backdrop, not all five.
- Keep the `prefers-reduced-motion` rule, which freezes the animation.
