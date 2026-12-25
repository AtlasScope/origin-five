"""Prunus cerasus L. 'Montmorency'. Three cherries hanging from one spur with two leaves, and a cleaned stone.
Section: the front cherry halved through stalk and stone; the kernel lies in the open half-shell.
Form after Hedrick, The Cherries of New York (1915): roundish-oblate, abrupt cavity, very shallow suture, small russet dots,
smooth roundish-ovate pointed stone; leaves oval to obovate, doubly crenate, petiole tinged red with small glands."""
from atelier import *
from scipy.interpolate import PchipInterpolator, CubicSpline
FRAME = (0.32, 0.40, 8.55, 1.12)
RX, RR = 0.86, 0.985                                    # half height and half width of the fruit, cm

# ---------------------------------------------------------------- fruit
# Axis along local X, stalk end at +X. The cut plane of the front cherry is local z = 0.


def profile(ph):
    """Outline of the fruit for a polar angle: 0 at the blossom end, pi in the stalk cavity."""
    r = RR * np.sin(ph) ** 0.94; x = -RX * np.cos(ph); return x - 0.33 * np.exp(-(r / 0.27) ** 2) * (np.cos(ph) < 0) + 0.035 * np.exp(-(r / 0.10) ** 2) * (np.cos(ph) > 0), r


def dent(x, r, a): return 1 - 0.020 * np.exp(-(((a - 4.9 + math.pi) % TAU - math.pi) * np.maximum(r, 0.05) / 0.085) ** 2) * smooth(0.05, 0.4, r) - 0.028 * np.cos(2 * (a - 4.9))


class Fruit:
    def __init__(s, c, up, pitch, roll, k, warm=0.0):
        s.c, s.k, s.R, s.warm = np.array(c, float), k, rot(0, 0, up) @ rot(0, -pitch, 0) @ rot(roll, 0, 0), warm

    def tint(s, x, r, a, P):
        """Translucent red: deep where the skin turns to the light, glowing where the light leaves the fruit."""
        d = (P @ s.R.T) / 0.95; out = d @ np.array([0.60, -0.62, 0.12]); m = fbm(P + 5 * s.k, 1.4, 3, 2); st = noise(np.stack([x * 1.2, 5 * np.cos(a), 5 * np.sin(a)], -1), 1.0, s.k)
        c = ramp(clamp(0.40 + 0.44 * out + 0.20 * m + 0.10 * st + s.warm), [(0, '#a10f1f'), (0.35, '#c4161f'), (0.65, '#dc2b22'), (1, '#f0612f')]); c = mix(c, '#e8894a', 0.55 * np.exp(-(r / 0.20) ** 2) * (x > 0)); c = mix(c, '#8d0e1d', 0.42 * np.exp(-(((a - 4.9 + math.pi) % TAU - math.pi) * np.maximum(r, 0.05) / 0.030) ** 2) * smooth(0.12, 0.4, r))
        f, _, i = worley(P, 8.5, s.k + 1); c = mix(c, '#f3a274', 0.42 * smooth(0.20, 0.08, f) * (i > 0.35)); c = mix(c, '#5a2a1c', 0.85 * np.exp(-((r / 0.045) ** 2)) * (x < 0))
        g = P @ s.R.T; n = g / np.linalg.norm(g, axis=-1, keepdims=True); u, v = n @ np.array([0.707, 0.707, 0.0]) - 0.035, n @ np.array([-0.707, 0.707, 0.0]) - 0.422; shine = smooth(1.45, 0.55, (np.abs(u + 0.15 * v) / 0.150) ** 2.6 + (np.abs(v + 1.1 * u * u) / 0.078) ** 2.6) * (n[..., 2] > 0); halo = np.exp(-(u / 0.26) ** 2 - (v / 0.17) ** 2) * (n[..., 2] > 0)
        c = mix(c, '#ec6a55', 0.45 * halo); return mix(c, '#fff1ea', 0.88 * shine)

    def skin(s, cut=False, n=(250, 340)):
        def fn(U, V):
            ph, a = U * math.pi, (math.pi + V * math.pi) if cut else V * TAU; x, r = profile(ph); fn.x, fn.r, fn.a = x, r, a; q = r * dent(x, r, a); L = np.stack([x, q * np.cos(a), q * np.sin(a)], -1); q = q * (1 + 0.012 * noise(L, 1.5, s.k)); return x * (1 + 0.012 * noise(L, 1.2, s.k + 4)), q * np.cos(a), q * np.sin(a)
        return move(surface(fn, n[0], n[1] // 2 if cut else n[1], lambda U, V, P: s.tint(fn.x, fn.r, fn.a, P), close_v=not cut, tag=f'fruit{s.k}', gloss=0.56, sss=0.10), s.R, s.c)

    def at(s, x, y=0.0, z=0.0): return s.R @ np.array([x, y, z]) + s.c


FRONT = Fruit((0.42, -1.62, 1.42), 96, 4, 11, 1)
LEFT = Fruit((-1.42, -0.98, 0.98), 101, 27, 70, 2, 0.06)
RIGHT = Fruit((2.12, -0.62, 0.98), 74, 24, 200, 3, -0.05)


def stone_q(x, y): return np.hypot((x + 0.035) / (0.470 + 0.035 * (x < -0.035)), y / 0.420) * (1 - 0.05 * np.exp(-(y / 0.10) ** 2) * (x < -0.2))


def cut_face():
    """Flesh, stone wall and the hollow of the stone, drawn outward from the middle of the fruit.
    The face is rolled 11 degrees to the light, so its raised edge is drawn out to the whole fruit's outline: the two views then register."""
    LIFT = math.radians(11)
    def fn(U, V):
        ph = np.where(V < 0.5, V * 2, 2 - V * 2) * math.pi; sg = np.where(V < 0.5, 1.0, -1.0); a = np.where(sg > 0, 0.0, math.pi - LIFT); xo, ro = profile(ph); ro = ro * dent(xo, ro, a); ro = ro * (1 + 0.012 * noise(np.stack([xo, ro * np.cos(a), ro * np.sin(a)], -1), 1.5, FRONT.k)) * np.where(sg > 0, 1, 1 / math.cos(LIFT)); xo = xo * (1 + 0.012 * noise(np.stack([xo, ro * sg, 0 * xo], -1), 1.2, FRONT.k + 4)); x, y = xo * U, ro * sg * U; q = stone_q(x, y); edge = (1 - U) * np.hypot(xo, ro)
        th = np.arctan2(y, x + 0.035); fib = noise(np.stack([7.5 * np.cos(th), 7.5 * np.sin(th), 0.9 * q], -1), 1.0, 3); fib2 = noise(np.stack([17 * np.cos(th), 17 * np.sin(th), 1.6 * q], -1), 1.0, 5); fl = smooth(1.02, 1.12, q)
        fn.q, fn.edge, fn.f, fn.f2, fn.fl, fn.th = q, edge, fib, fib2, fl, th; z = fl * (0.030 * fib + 0.020 * fib2 + 0.030 * smooth(0.0, 0.22, edge) - 0.045 * smooth(0.05, 0.0, edge)) - 0.050 * np.exp(-((q - 1.045) / 0.035) ** 2) + 0.028 * smooth(1.03, 0.98, q); bowl = clamp(1 - (q / 0.77) ** 2); return x, y, np.where(q < 0.77, 0.028 - 0.30 * np.sqrt(bowl), z)
    def col(U, V, P):
        q, e, x, y = fn.q, fn.edge, P[..., 0], P[..., 1]; m = fbm(P, 1.8, 3, 2); c = ramp(clamp((q - 1.05) / 1.05 + 0.10 * m), [(0, '#eda77c'), (0.14, '#f2c184'), (0.42, '#f6dd98'), (0.72, '#f4d08e'), (1, '#efae78')]); c = mix(c, '#fbf0c4', 0.65 * smooth(0.12, 0.6, 0.7 * fn.f + 0.6 * fn.f2)); c = mix(c, '#e58f66', 0.42 * smooth(0.10, 0.6, -0.7 * fn.f - 0.5 * fn.f2)); c = mix(c, '#e2573a', smooth(0.13, 0.035, e)); c = mix(c, '#b3141f', smooth(0.045, 0.020, e))
        c = mix(c, '#fdf3d0', 0.8 * np.exp(-(y / 0.035) ** 2) * smooth(0.36, 0.44, x) * smooth(0.03, 0.06, e)); c = mix(c, '#a5452f', 0.80 * np.exp(-((q - 1.045) / 0.032) ** 2)); w = clamp((q - 0.77) / 0.24); wall = ramp(w + 0.08 * m, [(0, '#9c6636'), (0.25, '#c9955b'), (0.70, '#d9ad74'), (1, '#a8713f')]); c = mix(wall, c, smooth(1.0, 1.03, q)); return mix('#a9713f', c, smooth(0.76, 0.78, q)) * (1 + 0.06 * noise(P, 9.0, 3))[..., None]
    return move(surface(fn, 300, 760, col, close_v=True, tag='cut', gloss=0.42), FRONT.R, FRONT.c)


def kernel():
    """The seed itself, in its thin brown coat with fine lengthwise veins."""
    def fn(U, V):
        th, a = U * math.pi, V * TAU; r = np.sin(th) ** 0.9; x = -np.cos(th); D = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); fn.v = noise(np.stack([x * 0.8, 7 * np.cos(a), 7 * np.sin(a)], -1), 1.0, 4); k = 1 + 0.030 * fn.v * r; return x * (0.322 + 0.028 * (x < 0)) - 0.040, D[..., 1] * 0.264 * k, D[..., 2] * 0.215 * k - 0.045
    m = surface(fn, 110, 130, lambda U, V, P: mix(mix('#c98e58', '#e3bb85', clamp(0.45 + 1.1 * fbm(P, 5, 3))), '#94603a', clamp(0.75 * smooth(0.12, 0.55, fn.v) + 0.7 * smooth(0.90, 1.0, U))), close_v=True, tag='kernel', gloss=0.35); return move(m, FRONT.R, FRONT.c)


def loose_stone(c=(-1.72, -3.18), a=-24):
    """A cleaned stone: smooth, roundish-ovate, pointed, with the low triple keel of the ventral suture."""
    def fn(U, V):
        th, an = U * math.pi, V * TAU; r = np.sin(th) ** 0.90 * (1 - 0.10 * (1 - np.cos(th)) / 2); x = -np.cos(th); d = (an - 1.12 + math.pi) % TAU - math.pi; keel = 0.075 * np.exp(-(d / 0.075) ** 2) + 0.045 * np.exp(-((np.abs(d) - 0.33) / 0.065) ** 2) - 0.030 * np.exp(-((np.abs(d) - 0.19) / 0.06) ** 2); k = 1 + keel * r + 0.008 * noise(np.stack([x, r * np.cos(an), r * np.sin(an)], -1), 2.2, 2); fn.k = keel; return x * 0.46 + 0.085 * smooth(0.72, 1, x) ** 1.5, r * np.cos(an) * 0.405 * k, r * np.sin(an) * 0.35 * k
    return move(surface(fn, 170, 260, lambda U, V, P: mix(mix(mix('#c99b66', '#e2c391', clamp(0.5 + 1.1 * fbm(P, 2.2, 4))), '#b5634a', 0.38 * smooth(0.05, 0.6, fbm(P, 1.6, 3, 8))), '#8f5d36', clamp(np.maximum(-fn.k, 0) / 0.022) * 0.75), close_v=True, tag='stone', gloss=0.45), rot(0, 0, a), (c[0], c[1], 0.35))


# ---------------------------------------------------------------- stalks, spur, twig
SPUR = np.array([-0.40, 3.18, 0.62])


def stalks():
    out = []
    for f, sp, mid in ((FRONT, (0.00, 0.10, 0.05), (0.02, 1.15, 1.75)), (LEFT, (-0.10, 0.12, -0.02), (-1.22, 1.45, 1.35)), (RIGHT, (0.09, 0.12, 0.00), (1.36, 1.72, 1.45))):
        a = f.at(0.515); b = f.at(1.00); tip = SPUR + np.array(sp); pts = [a, lerp(a, b, 0.55), b, np.array(mid), lerp(np.array(mid), tip, 0.62) + np.array([0.02, 0.05, 0.08]), tip]; r = lambda t: 0.050 + 0.055 * np.exp(-(t / 0.018) ** 2) + 0.030 * smooth(0.90, 1.0, t); out.append(tube(pts, r, 240, 20, lambda U, V, P: mix(mix('#87a04a', '#b3bd66', 0.5 + 0.5 * np.cos(V * TAU + 2)), '#a5523c', clamp(0.25 + 0.55 * smooth(0.65, 1, U) + 0.7 * fbm(P, 1.2, 3, f.k))), f'stalk{f.k}', gloss=0.35))
    return out


def wood():
    """Two-year twig and the ringed spur that carries the cluster."""
    def bark(U, V, P): n = fbm(P, 2.4, 4, 3); f, _, i = worley(P * np.array([3.4, 7.5, 7.5]), 1.0, 4); c = mix('#7a5a48', '#a4897a', clamp(0.45 + 1.1 * n)); c = mix(c, '#b9a79a', 0.55 * smooth(0.1, 0.6, noise(P, 1.1, 7))); return mix(c, '#d0b08c', 0.75 * smooth(0.26, 0.12, f) * (i > 0.45))
    path = [(-2.80, 3.80, 0.26), (-1.8, 3.97, 0.30), (-0.62, 4.06, 0.34), (0.50, 4.24, 0.30), (1.45, 4.34, 0.26)]; out = [tube(path, lambda t: (0.185 - 0.055 * t + 0.030 * np.exp(-((t - 0.52) / 0.03) ** 2) + 0.022 * np.exp(-((t - 0.80) / 0.012) ** 2)) * (t > 0.002) * (1 - 0.35 * smooth(0.95, 1, t)), 420, 40, bark, 'twig', False, gloss=0.2)]
    sp = [(-0.67, 4.08, 0.20), (-0.61, 3.76, 0.40), (-0.49, 3.43, 0.54), tuple(SPUR)]; out.append(tube(sp, lambda t: 0.160 + 0.050 * np.exp(-((t - 0.16) / 0.13) ** 2) + 0.010 * np.cos(t * TAU * 10.5 + 2.2 * np.sin(t * 7)) + 0.018 * np.sin(t * 9 + 1) + 0.040 * smooth(0.72, 0.97, t), 260, 44, lambda U, V, P: mix(bark(U, V, P), '#5f4030', 0.60 * clamp(-np.cos(U * TAU * 10.5 + 2.2 * np.sin(U * 7) + 0.5 * np.sin(V * TAU * 2)))), 'spur', gloss=0.2))
    for k, (dx, dy, a, L) in enumerate([(-0.20, 0.02, 238, 0.21), (0.17, 0.03, 306, 0.20), (-0.02, 0.00, 268, 0.17)]):   # persistent bud scales at the foot of the cluster
        def sc(U, V, L=L): w = np.sin(clamp(U * 0.93 + 0.07) * math.pi) ** 0.6 * (1 - 0.45 * U); y = (V * 2 - 1); return U * L, y * w * 0.092, 0.055 * (1 - y * y) * w - 0.10 * U * U * L
        out.append(move(surface(sc, 50, 40, lambda U, V, P: mix('#b07a50', '#74422c', clamp(0.15 + 0.75 * U + 0.4 * fbm(P, 6.0, 3))), tag=f'scale{k}', gloss=0.3), rot(0, 0, a), SPUR + np.array([dx, dy + 0.06, 0.165])))
    for k, (x, y, z, a, L) in enumerate([(-0.70, 3.22, 0.70, 236, 0.30), (-0.10, 3.36, 0.72, 322, 0.26), (1.42, 4.335, 0.28, 10, 0.38), (0.74, 4.33, 0.36, 58, 0.29)]):
        def fn(U, V, L=L): r = np.sin(math.pi * U ** 0.76) ** 0.74 * (1 - 0.16 * U); sc = (U * 3.0 + 0.62 * np.abs(np.cos(1.5 * V * TAU + 0.5))) % 1; fn.e = smooth(0.80, 0.97, sc) * smooth(0.03, 0.2, U); return U * L * 1.12, r * np.cos(V * TAU) * L * 0.42 * (1 + 0.13 * sc), r * np.sin(V * TAU) * L * 0.42 * (1 + 0.13 * sc)
        out.append(move(surface(fn, 120, 110, lambda U, V, P: mix(mix('#a86c46', '#7a4630', clamp(U + 0.3 * fbm(P, 5.0, 3))), '#4a2a1e', 0.85 * fn.e), close_v=True, tag=f'bud{k}', gloss=0.3), rot(0, 0, a), (x, y, z)))
    return out


# ---------------------------------------------------------------- leaves


def along(m, path, roll=0.0, twist=0.0, k=240):
    """Lay a flat blade (length along +X) onto a space curve given by plate points. roll tips it about its midrib, in degrees."""
    p = np.array(path, float); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); cs = CubicSpline(q, p); t = np.linspace(0, q[-1], k); C = cs(t); T = np.gradient(C, t, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross([0, 0, 1.0], T); N /= np.linalg.norm(N, axis=1, keepdims=True); B = np.cross(T, N); a = np.radians(roll + twist * t / q[-1])[:, None]; N, B = N * np.cos(a) + B * np.sin(a), B * np.cos(a) - N * np.sin(a)
    x = m['v'][:, 0]; I = lambda A: np.stack([np.interp(x, t, A[:, j]) for j in range(3)], -1); over = (x - np.clip(x, 0, q[-1]))[:, None]; m = dict(m); m['v'] = I(C) + over * I(T) + m['v'][:, 1:2] * I(N) + m['v'][:, 2:3] * I(B); return m


OVAL = PchipInterpolator([0, 0.02, 0.06, 0.13, 0.24, 0.38, 0.51, 0.62, 0.71, 0.78, 0.84, 0.885, 0.925, 0.96, 1.0], [0.02, 0.16, 0.36, 0.60, 0.83, 0.97, 1.0, 0.95, 0.81, 0.61, 0.385, 0.22, 0.115, 0.055, 0.0])


def cherry_leaf(L, W, k, veins=9, teeth=21, fold=0.24):
    """Every mesh line runs along a side vein, from the midrib to a doubly toothed margin."""
    def fn(U, V):
        s = V * 2 - 1; w = np.abs(s); sg = np.sign(s) + (s == 0); t = U; tm = t - 0.105 * np.sin(math.pi * t) ** 0.9; tb = t + 0.085 * np.sin(math.pi * t) ** 0.9; half = W / 2 * OVAL(tb) * (1 + 0.035 * sg * np.sin(3 * t + k) + 0.018 * np.sin(9 * t + 2 * k + sg)); xm, xb = tm * L, tb * L
        p = (t * (1 - 0.06 * t) * teeth + 0.31 * (sg > 0)); f = p % 1; big = np.where(f < 0.80, (f / 0.80) ** 1.2, ((1 - f) / 0.20)); g = (p * 3) % 1; small = np.where(g < 0.74, (g / 0.74) ** 1.2, ((1 - g) / 0.26)); tooth = (0.078 * big + 0.030 * small) * smooth(0.02, 0.10, t) * smooth(1.0, 0.93, t) * (0.70 + 0.30 * OVAL(tb)); near = smooth(0.80, 1.0, w) ** 1.6
        x = xm + (xb - xm) * w ** 1.18 + 0.75 * tooth * near; y = sg * (half * w + tooth * near); q = t * veins + 0.42 * (sg > 0); fr = np.abs((q + 0.5) % 1 - 0.5); gap = L / veins; d = fr * gap; vein = np.exp(-(d / (0.030 * (1.25 - 0.75 * w))) ** 2) * smooth(1.0, 0.90, w) * smooth(0.02, 0.10, t); mid = np.exp(-(half * w / (0.050 * (1.15 - 0.75 * t))) ** 2)
        lad = (w * half / 0.115 + 1.1 * noise(np.stack([x * 1.6, y * 1.6, 0 * x + k], -1), 1.0, 3)); tert = np.exp(-((np.abs((lad + 0.5) % 1 - 0.5)) / 0.13) ** 2) * smooth(0.0, 0.12, d) * smooth(1.0, 0.92, w) * smooth(0.02, 0.12, w)
        fn.vein, fn.mid, fn.tert, fn.w, fn.t, fn.tip = vein, mid, tert, w, t, big * (f > 0.5) * smooth(0.955, 1.0, w); puff = np.sqrt(clamp(d / (0.5 * gap))) * smooth(0, 0.12, w) * smooth(1.02, 0.85, w)
        z = fold * np.abs(y) ** 1.1 + 0.052 * puff - 0.012 * vein - 0.030 * mid - 0.007 * tert + 0.055 * w ** 3 * np.sin(t * 15 + 2 * k + sg) + 0.05 * noise(np.stack([x, y, 0 * x + k], -1), 0.8, 5); return x, y, z
    def col(U, V, P):
        c = mix('#457336', '#70994b', clamp(0.42 + 0.9 * fbm(P, 1.3, 4, k) + 0.12 * fn.w)); c = mix(c, '#8fb060', 0.30 * fn.tert); c = mix(c, '#b4c981', clamp(0.80 * fn.vein)); c = mix(c, mix('#b06a4e', '#c9d69b', smooth(0.0, 0.30, fn.t)), clamp(fn.mid)); return mix(c, '#7d3a2a', 0.70 * fn.tip)
    return surface(fn, 1100, 121, col, tag=f'leaf{k}', gloss=0.42)


def leaf(k, petiole, path, L, W, roll, twist):
    pt = np.array(petiole, float); out = [tube(pt, lambda t: 0.052 + 0.03 * np.exp(-t * 9), 110, 18, lambda U, V, P: mix('#a4553f', '#8fa354', clamp(0.35 + 0.8 * fbm(P, 1.5, 3, k) + 0.25 * np.cos(V * TAU))), f'petiole{k}', gloss=0.35), along(cherry_leaf(L, W, k), path, roll, twist)]
    d = pt[-1] - pt[-2]; d /= np.linalg.norm(d); n = np.array([-d[1], d[0], 0])
    for s in (-1, 1): out.append(ellipsoid(pt[-1] - d * (0.10 + 0.05 * s) + n * s * 0.062 + np.array([0, 0, 0.03]), (0.040, 0.040, 0.036), None, '#a04a34', n=18, tag=f'gland{k}{s}', gloss=0.5))
    return out


def leaves():
    return leaf(1, [SPUR + (0.10, 0.10, 0.02), (0.12, 3.32, 0.72), (0.58, 3.28, 0.70)], [(0.56, 3.28, 0.70), (1.45, 3.24, 0.92), (2.55, 2.78, 0.88), (3.62, 1.72, 0.30)], 4.25, 2.0, -8, 8) + leaf(2, [SPUR + (-0.10, 0.02, -0.06), (-0.86, 3.02, 0.50), (-1.20, 2.66, 0.46)], [(-1.18, 2.68, 0.46), (-1.74, 1.82, 0.56), (-2.17, 0.48, 0.50), (-2.60, -1.34, 0.16)], 4.45, 2.0, 6, -8)


def common(): return wood() + leaves() + stalks() + [LEFT.skin(), RIGHT.skin(), loose_stone()]
def whole(): return common() + [FRONT.skin()], FRAME
def section(): return common() + [FRONT.skin(True), cut_face(), kernel()], FRAME
