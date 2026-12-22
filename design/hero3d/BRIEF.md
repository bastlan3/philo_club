# Building one path-traced hero scene

You build ONE scene for the home page of a philosophy club: a photorealistic, professional-looking picture that loops as a
short silent video behind the headline. Everything is modelled in code with Blender's `bpy` (Cycles, CPU). No downloads:
no models, textures, photos or HDRIs. Original work only; do not imitate a particular film, photograph or artist.

Work in `/home/user/philo_club/design/hero3d/`. Read `kit.py` (helpers), `loop.py` (grain, encoding), then `mary.py`, `vat.py`
and `post.py`, which are finished scenes at the required standard. See them in `assets/hero/mary-still.webp` and `vat-still.webp`
(convert to JPG to view). The old drawn version of your scene is `/tmp/claude-0/s/521330577260/scratchpad/cur-<scene>.png`: keep its idea, not its look.

## You may write only
- `<scene>.py`: the scene. Same command line as `vat.py`: `OUT.png [--t 0..1] [--w 1600] [--spp N] [--frames a:b:n] [--part x0,x1,y0,y1]`.
- `<scene>_post.py`: `python <scene>_post.py FRAMES_DIR OUT` turns frames into the loop with `loop.encode`.
- `<scene>.job`: a `sh` script, run with `$BLPY` and a frames directory `$1`, that makes every final frame `<scene>_post.py` needs.
- Drafts, in your own folder `/tmp/claude-0/s/521330577260/scratchpad/<scene>/`.
Do NOT edit `kit.py`, `loop.py`, any other scene, the site, or git (no add, commit or push). Need a helper? Put it in your own file.

## Rendering
- `export BLPY=/tmp/claude-0/s/521330577260/scratchpad/blv/bin/python`, then ALWAYS `./draft.sh <scene>.py OUT.png --w 900 --spp 32`.
  Give the Bash call a 600000 ms timeout. It queues, because 4 CPU cores are shared with other agents. Never call `$BLPY scene.py` directly, and never run final-quality renders.
- Drafts must take under about 60 s of rendering. Denoising is on (OpenImageDenoise), so 24 to 40 samples are enough to judge.
- Save the PNG, convert to JPG, and LOOK at it with the Read tool every time. Look at 2x crops of the subject before you finish.
- Budget for the final job: 35 minutes in total on this machine, stills included. At 1600x700 a frame costs roughly (900-wide time) x 3.2.
  Ways to stay inside it, best first: re-render only the moving window with `--part` and composite onto a high-quality still (as the vat does);
  render few frames of slow, soft motion and cross-blend them (Mary: 32 frames for 8 s); do small things (dust, sparks, glints, mist drift,
  flicker as a mix of separately rendered lights) in numpy in the post step. Avoid heavy volumetrics; fake mist with a soft depth pass in post,
  or one thin low-density volume if you have measured it.

## Picture
- 1600x700 (16:7). Subject centre near x = 1200 (allowed 1120 to 1260), and everything that matters above y = 550.
  The headline covers about x 230 to 930, y 440 to 645, in cream text; the caption x 1040 to 1350, y 560 to 690. The page adds dark gradients at the left
  and bottom. Keep the lower left calm and fairly dark. On phones only x (centre - 318) to (centre + 318) is visible: the picture must still work there.
- Photographic: a real lens (35 to 85 mm), real depth of field, motivated light sources, one clear focal point, restrained colour, deep but not crushed shadows.
  Imperfect surfaces: roughness variation, bevels on every edge, bump, slight disorder. Nothing perfectly straight, regular or clean unless it would be.
- People: close-up humans will look fake. Keep any figure distant, silhouetted, out of focus, cropped or implied by objects.
- First-glance test: would someone take it for a photograph or a film still at first glance? If not, find the single worst thing and fix it. Repeat.
  Expect 8 to 15 drafts. Usual culprits: scale errors, textures too big, uniform materials, floating objects, flat frontal light, plastic look.

## Motion
- A loop of 8 to 16 s at 24 fps, frame count a multiple of 8, with no jump at the seam (use whole numbers of cycles). Slow and calm; nothing flashes
  (no 10% brightness swings more than 3 times a second). Parts that should be still must not shimmer. Frame 0 is the still, so it must be a good picture.
- The file must come out under 2.5 MB (aim for under 1.5 MB).
- Test the motion with a cheap version: `--w 640 --spp 12`, 8 to 12 frames spread over the loop, in a contact sheet. Test `<scene>_post.py` end to end on
  small upscaled frames if needed. Fix seams and popping before you finish.

## Finish with a short report
The path of your best full-frame draft JPG, the exact estimated time of the final job and how you measured it, `--hero-focus` (subject centre x / 1600),
a `--hero-bg` colour (a dark colour from the picture), a one- or two-sentence `alt` text describing the picture and its motion, and what is still weak, honestly.
