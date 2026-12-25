"""Citrus australasica F.Muell. One pink-fleshed fruit on its thorny twig, with spilled vesicles.
Section: lengthwise cut through the axis, vesicles in place."""
from atelier import *
FRAME = (-0.06, 0.72, 11.0, 1.2)
PROF = [(-4.3, 0), (-4.18, 0.30), (-3.6, 0.80), (-2.2, 1.08), (0, 1.17), (2.0, 1.07), (3.3, 0.80), (3.95, 0.46), (4.25, 0.20), (4.38, 0)]
R0, T0 = rot(0, 0, -40), (0.25, -0.55, 1.16)  # hangs from its stalk, upper left


def skin(P, a, t):
    f, _, i = worley(P, 5.2, 2); return -0.040 * smooth(0.36, 0.12, f) + 0.045 * fbm(P, 0.9, 3) + 0.03 * np.cos(a * 6) * 0.5


def skin_color(U, V, P):
    f, _, i = worley(P, 5.2, 2); c = mix('#6f8433', '#8a4b2f', clamp(0.42 + 1.25 * fbm(P, 0.55, 3, 4) + 0.25 * U)); return mix(c, '#33401a', 0.55 * smooth(0.34, 0.10, f))


def bead(rng, c, r, k):
    h = rng.random(); col = ['#e58e8c', '#f0aea0', '#d9696f', '#f3c4b0'][int(h * 4)]
    def tint(U, V, P): d = np.linalg.norm(P - np.array(c), axis=-1); return mix(col, '#fff3e6', 0.55 * smooth(0.2, 1.0, (P[..., 2] - c[2]) / r) * (0.6 + 0.4 * h))
    return ellipsoid(c, (r * (1 + 0.18 * h), r, r), rot(0, 0, rng.random() * 180), tint, n=18, tag=f'bead{k % 23}', gloss=0.75, sss=0.06)


def spilled(n=21, seed=5):
    rng = np.random.default_rng(seed); out = []; P = []; ax = np.array([math.cos(math.radians(-40)), math.sin(math.radians(-40))])
    while len(P) < n:
        q = np.array([-2.35 + rng.normal() * 1.2, -3.75 + rng.normal() * 0.66]); r = 0.135 + 0.055 * rng.random(); d = q - np.array(T0[:2])
        off = abs(d[0] * ax[1] - d[1] * ax[0])  # distance from the fruit's axis
        if off > 1.62 and -4.9 < q[1] < -1.7 and q[0] > -4.7 and all(np.hypot(*(q - p[0])) > r + p[1] + 0.02 for p in P): P.append((q, r)); out.append(bead(rng, (q[0], q[1], r), r, len(P)))
    return out


def twig():
    G = ['#5f7f36', '#6d8a3e', '#55752f']; out = [tube([(-3.42, 4.02, 0.42), (-3.52, 3.25, 0.70), (-3.10, 2.28, 1.14)], 0.062, 90, 12, '#7c8a4a', 'stalk'),
        tube([(-5.0, 3.25, 0.26), (-3.4, 4.02, 0.38), (-1.2, 4.42, 0.42), (1.3, 5.02, 0.38), (3.95, 6.30, 0.30)], lambda t: 0.115 - 0.035 * t, 220, 16, lambda U, V, P: mix('#8b7a52', '#7f8f48', smooth(0.15, 0.9, U)) * (1 + 0.18 * fbm(P, 3.0, 3))[..., None], 'branch')]
    for k, (x, y, a, L) in enumerate([(-4.25, 3.66, 112, 2.0), (-2.20, 4.27, 58, 2.35), (-0.75, 4.52, -44, 2.25), (0.55, 4.83, 96, 1.75), (1.95, 5.27, -32, 2.35), (3.05, 5.82, -8, 1.75)]):
        out.append(move(blade(L, L * 0.44, (110, 60), (0.56, 1.3), 1.0, 0.12, 0.25, 0.03, 1, 8, 42, G[k % 3], '#a7bb6c', True, 14, 0.10, seed=k, thickness_tag=f'leaf{k}', gloss=0.35), rot(0, 0, a) @ rot(10 * (-1) ** k, 0, 0), (x, y, 0.40)))
        q = math.radians(a + (46 if k % 2 else -46)); out.append(tube([(x, y, 0.42), (x + 0.92 * math.cos(q), y + 0.92 * math.sin(q), 0.66)], lambda t: 0.062 * (1 - t) + 0.006, 40, 8, '#c3b36f', f'thorn{k}'))
    return out


def whole(): return twig() + spilled() + [move(lathe(PROF, 300, 340, skin_color, skin, tag='fruit', gloss=0.45), R0, T0)], FRAME


def section():
    def face(x, y, k, t):
        a = np.abs(k); c = ramp(a, [(0, '#f7e3c8'), (0.05, '#f7e3c8'), (0.10, '#eda99a'), (0.80, '#e79a90'), (0.86, '#f5ecc4'), (0.955, '#e3dfa0'), (0.985, '#7d8f3d'), (1, '#55622a')]); return c * (1 + 0.08 * fbm(np.stack([x, y, 0 * x], -1), 3, 2))[..., None]
    from scipy.interpolate import PchipInterpolator
    p = np.array(PROF); rr = PchipInterpolator(p[:, 0] + np.linspace(0, 1e-6, len(p)), p[:, 1]); halves = half_lathe(PROF, face, lambda x, y, k, t: -0.10 * smooth(0.80, 0.70, np.abs(k)) + 0.05 * np.exp(-(k / 0.06) ** 2), color=skin_color, bump=skin, tag='fruit', gloss=0.45)
    rng = np.random.default_rng(11); pts = []; out = []
    for tries in range(9000):
        x = rng.uniform(-3.85, 3.85); lim = float(rr(x)) * 0.80; y = rng.uniform(-lim, lim); r = 0.125 + 0.06 * rng.random()
        if abs(y) < 0.10 or abs(y) + r * 0.7 > lim: continue
        if all((x - a) ** 2 + (y - b) ** 2 > ((r + c) * 0.86) ** 2 for a, b, c in pts): pts.append((x, y, r)); out.append(bead(rng, (x, y, -0.02 + 0.03 * rng.random()), r, len(pts)))
    return twig() + spilled() + [move(m, R0, T0) for m in halves + out], FRAME
