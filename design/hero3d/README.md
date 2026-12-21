# Path-traced hero scenes

These scenes are real 3D models rendered with Blender's Cycles path tracer, then looped as a short video over
a still. Everything is modelled in code: no downloaded models, textures or photographs.

- `kit.py`: shared helpers (materials, meshes, lights, camera).
- `mary.py`, `vat.py`: one scene each. `brain.py` grows the folded brain surface that `vat.py` needs.
- `post.py`: turns the frames into `<scene>.mp4` and `<scene>-still.webp`.

## Rendering

```bash
python3 -m venv blv && blv/bin/pip install bpy numpy scipy pillow
```

```bash
blv/bin/python mary.py draft.png --w 1000 --spp 32 --red 1
```

A draft takes well under a minute on 4 cores. Final frames for one scene take 20 to 40 minutes:

| scene | stills | frames |
|-------|--------|--------|
| mary | `red.png` (`--red 1`), `grey.png` (`--red 0`), both `--spp 96` | `--spp 28 --frames 0:32:32` |
| vat | `still.png` at `--spp 110` | `--spp 24 --part .628,.900,.215,.945 --frames 0:120:120` |

Then `python post.py <scene> <folder of frames> <output name>`, and copy the two files to `assets/hero/`.

The frame is 1600×700. Keep the subject's centre near x = 1200 and above y = 550: the headline covers the lower left
and the caption the lower right. On phones only a window about 636 wide around `--hero-focus` shows.
