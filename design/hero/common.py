"""Shared helpers for the hero scenes: SVG wrapper, number format, grain, smoothing, shared keyframes.

Do not edit from a scene task: every scene imports this module."""

VB = 'viewBox="0 0 1600 700" preserveAspectRatio="xMidYMid slice"'


def svg(inner, extra=''):
    return (f'<svg {VB} aria-hidden="true" style="position: absolute; inset: 0; width: 100%; height: 100%; display: block;{extra}">'
            f'{inner}</svg>')


def f(x):
    return f'{x:.1f}'.rstrip('0').rstrip('.')


# @keyframes used by more than one scene (or by the page builders), plus the reduced-motion rule.
# Keyframes used by a single scene live in that scene module.
SHARED_KEYFRAMES = """@keyframes hx-fade{from{opacity:0}to{opacity:1}}
@keyframes hx-sway{0%,100%{transform:skewX(-1.5deg) scaleY(1)}33%{transform:skewX(1deg) scaleY(1.02)}66%{transform:skewX(2deg) scaleY(.99)}}
@keyframes hx-proc{from{transform:translateX(-420px)}to{transform:translateX(1900px)}}
@keyframes hx-float{0%,100%{transform:translate(0,0)}50%{transform:translate(26px,-18px)}}
@keyframes hx-tw{0%,100%{opacity:.15}50%{opacity:.95}}
@keyframes hx-ring{from{transform:scale(.04);opacity:.75}to{transform:scale(1);opacity:0}}
@keyframes hx-drift{0%,100%{transform:translateX(-50px)}50%{transform:translateX(50px)}}
@keyframes hx-wy{0%,100%{transform:translateY(-46px)}50%{transform:translateY(38px)}}@keyframes hx-breathe{0%,100%{opacity:.35}50%{opacity:1}}
@keyframes hx-blink{0%,100%{opacity:0}7%{opacity:1}15%{opacity:.1}20%{opacity:0}}@keyframes hx-pend{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(3.5deg)}}@keyframes hx-scan{from{transform:translateY(0)}to{transform:translateY(90px)}}
@media (prefers-reduced-motion: reduce){.phx *{animation:none !important}}"""


GRAIN = ('<filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.85" '
         'numOctaves="2" seed="3"></feTurbulence><feColorMatrix values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 0.10"></feColorMatrix></filter>')


def grain_rect():
    return '<rect width="1600" height="700" fill="#fff" filter="url(#grain)" style="mix-blend-mode: overlay"></rect>'


# ---- smooth outline through points (used by the cave and the river)
def catmull(pts, closed=True):
    """Smooth closed path through pts (Catmull-Rom converted to cubic Beziers)."""
    n = len(pts)
    out = f'M {f(pts[0][0])},{f(pts[0][1])} '
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed or i > 0 else pts[0]
        p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if closed or i + 2 < n else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out += f'C {f(c1[0])},{f(c1[1])} {f(c2[0])},{f(c2[1])} {f(p2[0])},{f(p2[1])} '
    return out + ('Z' if closed else '')
