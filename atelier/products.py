#!/usr/bin/env python3
"""The three finished products, drawn empty of color. The app dyes them with what the evidence supports.

  products.py sparkling|smoothie|snack [--size 1000] [--samples 24]

They stand on a table seen from a little above, so the mouth of the glass reads as an ellipse.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atelier import *
TILT = 17
UP = rot(TILT, 0, 0) @ rot(0, 0, 90)  # a lathe is built along X; stand it up, then lean the top toward the reader


def stand(m, at=(0, 0, 0), turn=0): return move({**m, 'v': m['v'] @ rot(turn, 0, 0).T}, UP, at)
def point(x, r, ang): return np.array([x, r * math.cos(ang), r * math.sin(ang)])


def half_turn(profile, a0, a1, nu=220, nv=200, color='#d9ddd0', tag='glass', dye=None, **mat):
    """Part of a turned surface, from angle a0 to a1. Angle 0 points to the reader's right, 90 toward the reader."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(profile, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s /= s[-1]; fx, fr = PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1]); keep = {}
    def fn(U, V):
        a = np.radians(a0 + (a1 - a0) * V); r = np.maximum(fr(U), 0); keep['u'], keep['a'], keep['x'] = U, a, fx(U); return fx(U), -r * np.cos(a), r * np.sin(a)
    m = surface(fn, nu, nv, color, tag=tag, **mat)
    if dye is not None: m['dye'] = np.broadcast_to(dye(keep['x'], keep['a']) if callable(dye) else dye, keep['x'].shape).reshape(-1)
    return m


def disc(x, r, color, tag, height=None, dye=None, nr=90, na=220, **mat):
    keep = {}
    def fn(U, V): a = V * TAU; q = r * U; keep['u'], keep['a'] = U, a; return x + (height(q, a) if height else 0 * q), -q * np.cos(a), q * np.sin(a)
    m = surface(fn, nr, na, color, close_v=True, tag=tag, **mat)
    if dye is not None: m['dye'] = np.broadcast_to(dye(keep['u'], keep['a']) if callable(dye) else dye, keep['u'].shape).reshape(-1)
    return m


def ring(x, r, w, color, tag, **mat):
    a = np.linspace(0, TAU, 160, endpoint=False)
    def fn(U, V): t, p = U * TAU, V * TAU; q = r + w * np.cos(p); return x + w * np.sin(p), -q * np.cos(t), q * np.sin(t)
    return surface(fn, 220, 14, color, close_u=True, close_v=True, tag=tag, **mat)


def bubbles(n, r_at, lo, hi, seed, size=(0.035, 0.11)):
    """Beads of gas against the front wall, in rising strings."""
    rng = np.random.default_rng(seed); out = []; k = 0
    for s in range(n):
        a, x = math.radians(rng.uniform(22, 158)), rng.uniform(lo, hi); step = rng.uniform(0.28, 0.5); m = rng.integers(2, 7); r = rng.uniform(*size) * 0.7
        for j in range(m):
            if x > hi: break
            q = point(x, r_at(x) - 0.02, 0); p = np.array([x, -(r_at(x) - 0.02) * math.cos(a), (r_at(x) - 0.02) * math.sin(a)])
            b = ellipsoid(p, (r, r, r), None, lambda U, V, P, c=p, r=r: mix('#d8d4c4', '#ffffff', smooth(-0.2, 0.9, (P[..., 0] - c[0]) / r)), n=16, tag=f'gas{k % 5}', gloss=0.9); b['dye'] = np.full(len(b['v']), 0.38); out.append(b); k += 1
            x += step; step *= 1.12; r = min(r * 1.13, size[1]); a += rng.normal() * 0.05
    return out


def wheel(R=2.15, thick=0.42):
    """A slice of lemon with ten segments."""
    N = 10
    def seg(x, y): a = np.arctan2(y, x); k = (a / TAU * N) % 1; return np.minimum(k, 1 - k) * TAU / N
    def color(x, y, rho, ang):
        d = seg(x, y) * rho * R; pulp = smooth(0.045, 0.11, d) * smooth(0.83, 0.79, rho) * smooth(0.07, 0.14, rho); P = np.stack([x, y, 0 * x], -1); q = np.stack([np.cos(ang) * 0 + rho * 3.2, seg(x, y) * 40, 0 * x], -1)
        c = mix('#f6efcf', '#e9cf55', pulp); c = c * (1 + 0.16 * pulp * noise(np.stack([x * 1.2, y * 1.2, 0 * x], -1), 5, 3))[..., None]; return mix(c, '#e3b72c', smooth(0.905, 0.965, rho))
    def h(x, y, rho, ang): d = seg(x, y) * rho * R; return -0.045 * smooth(0.05, 0.12, d) * smooth(0.83, 0.79, rho) + 0.02 * noise(np.stack([x, y, 0 * x], -1), 4, 2)
    face = section_disc(lambda a: R * (1 + 0.006 * np.cos(9 * a)), h, color, 150, 360, z=thick / 2, tag='slice', gloss=0.55, sss=0.08); back = move(face, rot(0, 180, 0))
    rim = surface(lambda U, V: (R * np.cos(U * TAU), R * np.sin(U * TAU), (V - 0.5) * thick), 300, 10, '#dfae28', close_u=True, tag='rind', gloss=0.4)
    return [face, back, rim]


def sparkling():
    H, LV = 13.6, 10.7; out = [(0.0, 2.55), (0.12, 2.86), (0.5, 3.0), (4, 3.12), (9, 3.30), (H, 3.46)]; from scipy.interpolate import PchipInterpolator
    ro = PchipInterpolator(*np.array(out).T); ri = lambda x: ro(x) - 0.24; LO = 1.18
    liquid = [(LO, 0), (LO + 0.02, 1.2), (LO + 0.12, 2.3), (LO + 0.5, float(ri(LO + 0.5)))] + [(x, float(ri(x))) for x in np.linspace(LO + 1.0, LV, 12)]
    streak = lambda a, c, w: np.exp(-((np.degrees(a) - c) / w) ** 2)
    def shine(x, a): return 0.96 - 0.66 * clamp(streak(a, 38, 5.0) * smooth(LO + 0.4, LO + 1.6, x) * smooth(LV - 0.1, LV - 1.3, x)) - 0.42 * clamp(streak(a, 139, 3.0) * smooth(LO + 1, LO + 3, x) * smooth(LV - 1, LV - 3, x))
    def body(U, V, P):
        x = P[..., 0]; a = np.arctan2(P[..., 2], -P[..., 1]); c = mix('#9d968a', '#d9d2c4', smooth(LO, LV, x)); return mix(c, '#ffffff', clamp(streak(a, 38, 5) + 0.5 * streak(a, 139, 3)))
    glass = lambda U, V, P: mix('#c3cbbf', '#eef0e6', 0.5 + 0.5 * np.sin(P[..., 0] * 0.4 + P[..., 1] * 1.7))
    m = [half_turn(out, 180, 360, color=glass, tag='glass', gloss=0.7),
         half_turn([(LV - 0.1, float(ri(LV)) + 0.02), (H, float(ri(H)))], 180, 360, color='#dfe3d8', tag='inside', gloss=0.7),
         half_turn(liquid, -4, 184, 240, 260, body, 'liquid', shine, gloss=0.75),
         disc(LV, float(ri(LV)), lambda U, V, P: mix('#d6cfc0', '#ffffff', smooth(0.86, 0.99, U)), 'surface', lambda q, a: 0.10 * smooth(float(ri(LV)) - 0.35, float(ri(LV)), q) + 0.012 * np.sin(q * 7), lambda u, a: 0.86 - 0.36 * smooth(0.86, 0.98, u), gloss=0.7),
         half_turn([(0.0, 0.0), (0.0, 2.55), (0.12, 2.86), (0.5, 3.0), (0.95, 3.02), (LO, 2.84), (LO + 0.02, 0)], -4, 184, 160, 220, lambda U, V, P: mix('#aeb8ad', '#f1f3ea', 0.5 + 0.5 * np.sin(P[..., 0] * 9 + 0.8 * np.cos(P[..., 1] * 2.2))), 'foot', gloss=0.85),
         ring(H, float(ro(H)) - 0.12, 0.12, '#e6eae0', 'rim', gloss=0.85)]
    rng = np.random.default_rng(3)
    for k in range(70):  # the collar of small bubbles where drink meets glass
        a, r = rng.uniform(0, TAU), rng.uniform(0.05, 0.14); q = float(ri(LV)) - 0.12 - abs(rng.normal()) * 0.28; b = ellipsoid((LV + 0.05, -q * math.cos(a), q * math.sin(a)), (r * 0.7, r, r), None, '#f2efe4', n=14, tag=f'foam{k % 4}', gloss=0.8); b['dye'] = np.full(len(b['v']), 0.30); m.append(b)
    m += bubbles(34, lambda x: float(ri(x)), LO + 0.6, LV - 0.3, 5)
    s = [move(x, rot(0, 0, 18), (0, 0, 0)) for x in wheel()]; out_m = [stand(x) for x in m]
    top = UP @ np.array([H, -3.34, 0.0]); out_m += [move(x, rot(-6, 24, 0), top + np.array([0.55, 0.75, 0.25])) for x in s]
    return out_m, (0.55, 7.45, 15.4, 1.16)


def smoothie():
    H = 15.2; out = [(0, 2.3), (0.10, 2.72), (0.45, 2.92), (3, 2.98), (7.6, 2.98), (9.3, 2.72), (11.0, 1.92), (12.0, 1.58), (12.9, 1.52), (13.5, 1.52)]; from scipy.interpolate import PchipInterpolator
    ro = PchipInterpolator(*np.array(out).T); ri = lambda x: ro(x) - 0.20; LO, LV = 0.55, 12.3
    fill = [(LO, 0), (LO + 0.02, 1.4), (LO + 0.15, 2.35), (LO + 0.5, float(ri(LO + 0.5)))] + [(x, float(ri(x))) for x in np.linspace(1.4, LV, 22)]
    streak = lambda a, c, w: np.exp(-((np.degrees(a) - c) / w) ** 2)
    shine = lambda x, a: 0.97 - 0.70 * clamp(streak(a, 36, 5.0) * smooth(1.2, 2.2, x) * smooth(8.6, 7.4, x)) - 0.5 * clamp(streak(a, 42, 6) * smooth(9.4, 10.0, x) * smooth(11.4, 10.8, x)) - 0.35 * clamp(streak(a, 142, 2.6) * smooth(2, 3, x) * smooth(8, 6, x))
    def body(U, V, P):
        a = np.arctan2(P[..., 2], -P[..., 1]); f, _, i = worley(P, 2.6, 4); fleck = smooth(0.15, 0.07, f) * (i > 0.45); c = mix('#cfc8ba', '#a79f92', 0.5 + 0.8 * fbm(P, 0.7, 3)); c = mix(c, '#6d655a', 0.6 * fleck); return mix(c, '#ffffff', clamp(streak(a, 36, 5)))
    glass = lambda U, V, P: mix('#c6cec2', '#eef0e6', 0.5 + 0.5 * np.sin(P[..., 0] * 0.5 + P[..., 1] * 1.7))
    cap = [(12.75, 0), (12.76, 1.6), (12.86, 1.78), (14.35, 1.76), (14.52, 1.62), (14.56, 0)]
    m = [half_turn(out, 180, 360, color=glass, tag='glass', gloss=0.7), half_turn(fill, -4, 184, 260, 260, body, 'liquid', shine, gloss=0.6),
         half_turn([(0, 0), (0, 2.3), (0.10, 2.72), (0.42, 2.9), (LO, 2.8), (LO + 0.01, 0)], -4, 184, 120, 200, '#d3dacf', 'foot', gloss=0.85),
         half_turn([(LV, float(ri(LV))), (12.9, 1.34)], 180, 360, color='#dfe3d8', tag='inside', gloss=0.6), ring(12.1, 1.60, 0.10, '#e2e6dc', 'bead', gloss=0.85),
         disc(LV, float(ri(LV)), '#cfc8ba', 'surface', None, 0.8, gloss=0.4),
         lathe(cap, 200, 300, lambda U, V, P: mix('#4c453d', '#6b6257', 0.5 + 0.5 * fbm(P, 2, 3)), lambda P, a, t: 0.035 * np.cos(a * 44) * smooth(12.95, 13.05, P[..., 0]) * smooth(14.35, 14.25, P[..., 0]), tag='cap', gloss=0.35)]
    return [stand(x) for x in m], (0.5, 6.9, 14.6, 1.16)


def cracker(R, seed, cut=None):
    rng = np.random.default_rng(seed); ph = rng.random(6) * TAU; outline = lambda a: R * (1 + 0.012 * np.cos(3 * a + ph[0]) + 0.010 * np.cos(5 * a + ph[1]) + 0.006 * np.cos(11 * a + ph[2])); holes = [(0, 0)] + [(R * 0.40 * math.cos(k * TAU / 6 + ph[3]), R * 0.40 * math.sin(k * TAU / 6 + ph[3])) for k in range(6)] + [(R * 0.74 * math.cos(k * TAU / 11 + ph[4]), R * 0.74 * math.sin(k * TAU / 11 + ph[4])) for k in range(11)]
    dip = lambda x, y: sum(np.exp(-((x - a) ** 2 + (y - b) ** 2) / 0.011) for a, b in holes); P = lambda x, y: np.stack([x, y, 0 * x + seed], -1)
    blister = lambda x, y: clamp(fbm(P(x, y), 0.95, 2, seed) * 1.7, 0, 1)
    def h(x, y, rho, a): return 0.30 + 0.17 * blister(x, y) + 0.035 * fbm(P(x, y), 5, 3) - 0.24 * clamp(dip(x, y)) - 0.26 * smooth(0.94, 1.0, rho) ** 2 - 0.10 * rho ** 2 + 0.22 * np.cos(2 * a + ph[5]) * rho ** 2 * 0.5
    def color(x, y, rho, a): t = clamp(0.55 * blister(x, y) + 0.55 * smooth(0.80, 1.0, rho) + 0.35 * fbm(P(x, y), 2.2, 3)); c = mix('#e7dfcc', '#a8987c', t); f, _, i = worley(P(x, y), 3.4, seed); c = mix(c, '#7a6a52', 0.55 * smooth(0.13, 0.07, f) * (i > 0.55)); return mix(c, '#4a3d2c', 0.75 * clamp(dip(x, y)))
    m = section_disc(outline, h, color, 200, 460, tag=f'chip{seed}', gloss=0.2); q = m['v']; rho = np.hypot(q[:, 0], q[:, 1]) / R; m['dye'] = 0.80 - 0.42 * smooth(0.82, 1.0, rho)
    if cut is not None:
        n = np.array([math.cos(cut), math.sin(cut)]); d = q[:, :2] @ n; j = 0.10 * noise(np.stack([q[:, 0] * n[1] - q[:, 1] * n[0], 0 * d, 0 * d + seed], -1), 2.2) + 0.05 * noise(np.stack([q[:, 0] * n[1] - q[:, 1] * n[0], 0 * d, 0 * d + seed], -1), 7); ok = d < 0.2 + j; m['f'] = m['f'][ok[m['f']].all(1)]
    return m


def snack():
    out = []; spec = [(0.0, 2.9, 0.0, 2.75, 7, (-6, 5, 10), None), (3.7, 1.35, 0.30, 2.7, 2, (9, -12, 70), None), (-3.4, 0.35, 0.42, 2.72, 5, (12, 10, 140), None), (0.75, -1.75, 0.86, 2.7, 9, (6, -7, 30), None), (-4.6, 4.6, 0.02, 2.65, 4, (0, 0, 0), 0.5), (4.9, -3.3, 0.02, 2.6, 6, (3, 2, 0), 2.3)]
    for x, y, z, R, s, r, cut in spec: out.append(move(cracker(R, s, cut), rot(*r), (x, y, z + 0.32)))
    rng = np.random.default_rng(12)
    for k in range(26):
        a = rng.uniform(0, TAU); q = np.array([rng.normal() * 3.4 + 0.6, -4.7 + rng.normal() * 0.75]); r = rng.uniform(0.05, 0.19); b = ellipsoid((q[0], q[1], r * 0.6), (r * 1.3, r, r * 0.7), rot(0, 0, math.degrees(a)), '#c9bb9f', lambda D, k=k: 0.45 * noise(D, 1.8, k), 18, f'crumb{k % 6}', gloss=0.15); b['dye'] = np.full(len(b['v']), 0.6); out.append(b)
    return out, (0.15, 0.35, 15.6, 0.94)


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('id', choices=['sparkling', 'smoothie', 'snack']); a.add_argument('--size', type=int, default=1000); a.add_argument('--samples', type=int, default=24); o = a.parse_args()
    meshes, frame = globals()[o.id](); render(meshes, os.path.join(OUT, f'{o.id}-product'), frame, size=o.size, samples=o.samples, table=None if o.id == 'snack' else TILT)
