"""Adansonia digitata L. One velvety pod hanging from its woody stalk, a palmate leaf of seven leaflets
and three loose seeds in their dry pulp.
Section: the front of the shell sawn away lengthwise. Chalky blocks of pulp, each around one seed, and
the reddish strands that fed them."""
from atelier import *
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

FRAME = (1.95, 0.05, 23.4, 1.2)
R0, T0 = rot(0, 0, -83), (-2.75, -3.55, 4.75)  # stalk up, tip down
PROF = [(-8.05, 0), (-8.02, 0.75), (-7.72, 1.60), (-6.95, 2.62), (-5.50, 3.62), (-3.4, 4.32), (-0.8, 4.60), (1.9, 4.46), (4.4, 3.84), (6.3, 2.88), (7.6, 1.86), (8.30, 1.02), (8.62, 0.42), (8.68, 0)]
PAPER = np.array([0.914, 0.898, 0.847])


def dye(h):
    """The wash that prints as color h on the ivory paper (inverse of the print's pigment curve)."""
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; w = np.clip((c / PAPER - 0.10) / 1.008, 0.02, 1) ** (1 / 0.66)
    return np.where(w <= 0.04045, w / 12.92, ((w + 0.055) / 1.055) ** 2.4)


# ------------------------------------------------------------ pod


def meridian(p):
    """Smooth profile through (x, r) points, round at both poles. Returns fn(u) -> x, r, normal_x, normal_r."""
    p = np.array(p, float); e = np.concatenate([[(p[1, 0], -p[1, 1])], p, [(p[-2, 0], -p[-2, 1])]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(e, axis=0).T))]); f = CubicSpline(s, e); a, b = s[1], s[-2]
    def at(u):
        q = f(a + (b - a) * u); d = f(a + (b - a) * u, 1); d /= np.linalg.norm(d, axis=-1, keepdims=True); return q[..., 0], np.maximum(q[..., 1], 0), -d[..., 1], d[..., 0]
    return at


MER = meridian(PROF)


def bow(x): return 0.55 * (x / 8.5) ** 2 + 0.16 * np.sin(x * 0.42)  # a hanging pod is never quite straight


def bend(P): x = P[..., 0]; return P + np.stack([0 * x, bow(x), 0 * x], -1)


LIGHT = R0.T @ np.array([-0.497, 0.525, 0.69])  # key light in the frame of the pod


def knife(x, y): return 0.24 * (y - bow(x))  # the cut, tipped a little to the light so its face prints clean


def tip(m): m = dict(m); v = m['v'].copy(); v[:, 2] += knife(v[:, 0], v[:, 1]); m['v'] = v; return m


def base(u, a, inset=0.0):
    x, r, nx, nr = MER(u); c, s = np.cos(a), np.sin(a); P = np.stack(np.broadcast_arrays(x, r * c, r * s), -1); N = np.stack(np.broadcast_arrays(nx, nr * c, nr * s), -1); mid = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.7
    return P + N * (0.10 * np.cos(5 * a + 0.5 + 0.10 * x) * mid + 0.30 * fbm(P, 0.17, 2, 3) - inset)[..., None], N


def worn(P): return smooth(0.10, 0.46, fbm(P * (0.42, 1.25, 1.25), 0.55, 5, 9, 0.62))


def nap(P): return 0.016 * noise(P, 6.0, 4) + 0.010 * noise(P, 11.0, 5) + 0.030 * fbm(P * (0.5, 1, 1), 1.3, 3, 6) - 0.022 * worn(P)


def skin_color(P, N):
    f = fbm(P * (0.7, 1, 1), 0.24, 4, 2); c = mix(dye('#8f8f4c'), dye('#b7a568'), smooth(-0.28, 0.34, f + 0.02 * P[..., 0])); c = c * (1 + 0.16 * noise(P, 6.0, 4) + 0.10 * noise(P, 2.4, 7))[..., None]
    c = mix(c, dye('#6b5d38'), 0.72 * worn(P)); return mix(c, dye('#d8cc97'), 0.62 * (1 - np.abs(N[..., 2])) ** 2.6)  # velvet pales where the nap is seen edge on


def outline(n=1100):
    """The rim of the cut, one closed loop in the plane of the paper, and its outward normals."""
    u = np.linspace(0, 1, n); loops = []
    for a in (0.0, math.pi): P, N = base(u, np.full(n, a)); loops.append((bend(P + N * (nap(P) * smooth(0, 0.01, u) * smooth(1, 0.99, u))[:, None]), N))
    return np.concatenate([loops[0][0], loops[1][0][::-1][1:-1]])[:, :2], np.concatenate([loops[0][1], loops[1][1][::-1][1:-1]])[:, :2]


def pod(half=False):
    def patch(nu, nv, a0, a1):
        def fn(U, V):
            P, N = base(U, a0 + V * (a1 - a0)); fn.P, fn.N = P, N; Q = bend(P + N * (nap(P) * smooth(0, 0.01, U) * smooth(1, 0.99, U))[..., None]); return Q[..., 0], Q[..., 1], np.minimum(Q[..., 2], knife(Q[..., 0], Q[..., 1]) - 0.16) if half else Q[..., 2]
        return surface(fn, nu, nv, lambda U, V, P: skin_color(fn.P, fn.N), tag='pod', gloss=0.05)
    return [patch(300, 300, math.pi - 0.3, TAU + 0.3)] + ([] if half else [patch(900, 560, -0.08, math.pi + 0.08)]) + [fringe()]


def fringe(n=520, seed=6):
    """The nap seen in profile: short hairs standing off the outline."""
    rng = np.random.default_rng(seed); o, m = outline(2400); k = rng.integers(0, len(o), n); a = rng.normal(0.30, 0.40, n); d = m[k] / np.linalg.norm(m[k], axis=1, keepdims=True); d = np.stack([d[:, 0] * np.cos(a) - d[:, 1] * np.sin(a), d[:, 0] * np.sin(a) + d[:, 1] * np.cos(a)], -1); keep = rng.random(n) < 0.15 + 0.85 * smooth(-0.15, 0.35, noise(np.stack([o[k, 0], o[k, 1], 0 * a], -1), 0.9, 5)); L = np.where(keep, rng.uniform(0.05, 0.15, n), 0.0)[:, None]; w = np.stack([-d[:, 1], d[:, 0]], -1) * 0.010; p = o[k] - d * 0.05; z = rng.uniform(-0.6, 0.1, n)
    v = np.stack([p - w, p + w, p + d * (L + 0.05) + w * 0.3, p + d * (L + 0.05) - w * 0.3], 1).reshape(-1, 2); return dict(v=np.concatenate([v, np.repeat(z, 4)[:, None]], 1), f=np.arange(4 * n).reshape(-1, 4), c=np.repeat(mix(dye('#cabb82'), dye('#a89a5e'), rng.random(n)), 4, 0), tag='pod', gloss=0.05)


# ------------------------------------------------------------ stalk and calyx


def rod(path, radius, color, bump=None, tag='stalk', nu=300, nv=72, cut=None, slant=0.0, **mat):
    """Woody shoot. radius(t), bump(t, angle). cut = color of the pruned face at its far end, slant = how obliquely it was cut, open to the viewer."""
    f = CubicSpline(np.linspace(0, 1, len(path)), np.array(path, float))
    def skin(U, a):
        t = U * (1 - slant * (1 + np.sin(a)) / 2); C, T = f(t), f(t, 1); T = T / np.linalg.norm(T, axis=-1, keepdims=True); N = np.cross(T, [0.0, 0.0, 1.0]); N /= np.linalg.norm(N, axis=-1, keepdims=True); B = np.cross(N, T); r = radius(t) + (bump(t, a) if bump else 0); return C + r[..., None] * (np.cos(a)[..., None] * N + np.sin(a)[..., None] * B)
    def fn(U, V): q = skin(U, V * TAU); return q[..., 0], q[..., 1], q[..., 2]
    out = [surface(fn, nu, nv, color, close_v=True, tag=tag, **mat)]
    if cut:
        mid = f(1 - slant / 2); ax = f(1.0, 1); ax = ax / np.linalg.norm(ax)
        def cap(U, V): q = skin(0 * U + 1, V * TAU); q = mid + (q - mid) * U[..., None] + (ax + (0, 0, 0.6)) * (0.05 * (1 - U ** 2) + 0.018 * noise(q * U[..., None] * 3, 1.0, 4))[..., None]; return q[..., 0], q[..., 1], q[..., 2]
        out.append(surface(cap, 36, nv, lambda U, V, P: mix(mix(dye(cut), dye('#c3a271'), smooth(0.0, 0.6, noise(np.stack([U * 7, 0 * U, 0 * U], -1), 1.0, 3)) * 0.7 + 0.5 * np.exp(-(U / 0.16) ** 2)), dye('#806343'), smooth(0.78, 0.92, U)), close_v=True, tag=tag + ' cut', gloss=0.1))
    return out


def stalk(half=False):
    """Woody stalk. In the section the saw runs out obliquely through its base and shows the strands entering the pod."""
    bark = lambda U, V, P: mix(mix(dye('#a8925f'), dye('#7f6b44'), clamp(0.45 + 0.9 * fbm(P * (1, 0.5, 1), 1.5, 4, 3))), dye('#8d8d50'), 0.5 * smooth(0.35, 0.0, U)) * (1 + 0.15 * noise(P, 7.0, 2))[..., None]
    grain = lambda t, a: 0.045 * noise(np.stack([t * 6, np.cos(a) * 2.4, np.sin(a) * 2.4], -1), 1.0, 5) + 0.030 * noise(np.stack([t * 14, np.cos(a) * 4.5, np.sin(a) * 4.5], -1), 1.0, 8) + 0.05 * np.exp(-((t - 0.62) / 0.02) ** 2)
    out = rod([(-7.55, 0.50, 0.0), (-9.4, 0.52, 0.05), (-11.6, 0.15, -0.5), (-13.8, -0.95, -1.5), (-15.9, -2.5, -2.7)], lambda t: 0.40 + 0.30 * np.exp(-(t / 0.13) ** 2) + 0.05 * smooth(0.7, 1, t), bark, grain, 'stalk', 360, 84, '#e4d0a2', 0.085, gloss=0.08)
    if half:
        m = out[0]; v = m['v'].copy(); top = -0.02 + 0.62 * smooth(-8.7, -10.3, v[:, 0]); sawn = smooth(0.0, 0.05, v[:, 2] - top); st = noise(v * (0.5, 5.5, 0), 1.0, 4); v[:, 2] = np.where(v[:, 2] > top, top + 0.03 * st * sawn, v[:, 2]); m['v'] = v; m['c'] = mix(m['c'], mix(mix(dye('#e0c594'), dye('#c09a66'), clamp(0.5 + st)), dye('#a9553c'), 0.8 * smooth(0.42, 0.55, st)), sawn); f = m['f'][(m['v'][m['f']][..., 0] < -7.80).all(1)]; flat = (sawn[f] > 0.5).all(1); out.append({**m, 'f': f[flat], 'tag': 'shell'}); m['f'] = f[~flat]
    return out


def collar(half=False):
    """What is left of the calyx: a felted, ragged cuff around the base of the stalk."""
    a0, a1 = (math.pi - 0.05, TAU + 0.05) if half else (0.0, TAU)
    def fn(U, V):
        a = a0 + V * (a1 - a0); rag = 0.20 * np.sin(5 * a + 1.0) + 0.13 * np.sin(11 * a + 2) + 0.08 * np.sin(23 * a); t = U; r = 0.47 + 1.09 * smooth(0, 0.9, t) + 0.10 * np.sin(5 * a + 0.4) * t + 0.06 * noise(np.stack([t * 3, np.cos(a) * 3, np.sin(a) * 3], -1), 1.0, 3); x = -8.75 + (1.12 + rag) * t ** 1.25 - 0.18 * np.exp(-((t - 0.88) / 0.12) ** 2); P = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); Q = bend(P); return Q[..., 0], Q[..., 1], Q[..., 2]
    if half:
        def face(U, V): k = V * 2 - 1; a = np.where(k < 0, math.pi, 0.0); t = U; rag = 0.20 * np.sin(5 * a + 1.0) + 0.13 * np.sin(11 * a + 2) + 0.08 * np.sin(23 * a); r = 0.47 + 1.09 * smooth(0, 0.9, t) + 0.10 * np.sin(5 * a + 0.4) * t; x = -8.75 + (1.12 + rag) * t ** 1.25; Q = bend(np.stack([x, r * k, 0 * x], -1)); return Q[..., 0], Q[..., 1], -0.05 + 0.03 * noise(Q * 5, 1.0, 2)
        return [surface(face, 60, 90, lambda U, V, P: mix(dye('#cdb27a'), dye('#a98a56'), clamp(0.45 + 0.9 * noise(P * (1.5, 4, 1), 1.0, 5))), tag='calyx', gloss=0.05)]
    return [surface(fn, 70, 260, lambda U, V, P: mix(mix(dye('#b09d66'), dye('#8d7a4c'), clamp(0.4 + 0.9 * fbm(P, 1.4, 3, 6))), dye('#cdbb84'), 0.7 * smooth(0.90, 1.0, U)) * (1 + 0.14 * noise(P, 7, 1))[..., None], tag='calyx', gloss=0.05)]


# ------------------------------------------------------------ inside the pod


def block(center, planes, rng, tint, tag, rough=1.0, n=(46, 72), soft=0.05, low=2.2):
    """A broken lump of dry pulp: the convex body inside planes = [(unit normal, distance)], with crumbled faces."""
    K = np.array([p[0] for p in planes]); H = np.array([p[1] for p in planes]); s = rng.random() * 40; c0 = np.array(center, float)
    def fn(U, V):
        th, ph = U * low, V * TAU; D = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1); q = np.maximum(D @ K.T, 1e-3) / H; r = 1 / (q ** (1 / soft)).sum(-1) ** soft; P = D * r[..., None]; r = r * (1 + rough * (0.070 * fbm(P + s, 1.5, 3, 2) + 0.030 * noise(P + s, 5.0, 3) + 0.014 * noise(P + s, 11.0, 6) - 0.08 * smooth(0.25, 0.50, noise(P + s, 2.6, 5)))); fn.r = r; fn.q = np.sort(q, -1); P = D * r[..., None]; fn.P = P; return P[..., 0] + c0[0], P[..., 1] + c0[1], P[..., 2] + c0[2]
    def col(U, V, P):
        q = fn.P + s; c = mix(dye('#f8f1de'), dye('#eadcbc'), clamp(0.35 + 0.9 * fbm(q, 0.9, 3, 4) + 0.35 * (tint - 0.5))); c = mix(c, dye('#dfc39a'), 0.60 * smooth(0.10, 0.50, fbm(q, 1.7, 3, 8)) + 0.45 * smooth(0.1, -0.9, fn.P[..., 2])); c = mix(c, dye('#b98f66'), 0.62 * np.exp(-(noise(q, 1.35, 12) / 0.045) ** 2) * smooth(-0.05, 0.25, noise(q, 0.9, 14))); return mix(c, dye('#fbf6e8'), 0.5 * smooth(0.90, 0.985, fn.q[..., -2] / fn.q[..., -1]))  # rubbed, floury edges
    return surface(fn, n[0], n[1], col, close_v=True, tag=tag, gloss=0.03)


def kidney(center, R, size=1.0, dust=0.0, tag='seed', n=60, up=None):
    """Kidney-shaped seed about 1.1 cm long, dark brown. up = direction it faces: pulp clings to the side turned away."""
    def fn(U, V):
        th, ph = U * math.pi, V * TAU; x, y, z = np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph); X = 0.60 * x; Y = 0.41 * y * (1 - 0.10 * x) + 0.17 * x ** 2 - 0.06 - 0.13 * np.exp(-(x / 0.30) ** 2) * clamp(y); Z = 0.36 * z * (1 - 0.12 * np.abs(x)); q = np.stack([X, Y, Z], -1) * size; fn.q = q; P = q @ R.T + np.array(center); return P[..., 0], P[..., 1], P[..., 2]
    def col(U, V, P):
        q = fn.q / size; nz = (q / np.array([0.60, 0.41, 0.36]) ** 2) @ R.T; nz = nz / (np.linalg.norm(nz, axis=-1, keepdims=True) + 1e-9); c = mix(dye('#7a4a31'), dye('#553323'), clamp(0.45 + 0.9 * noise(q, 3.2, 2))); c = mix(c, dye('#c79a72'), 0.55 * smooth(0.90, 0.99, nz @ np.array([-0.50, 0.53, 0.69]))); d = np.array(up if up is not None else (0, 0, 1.0)); h = ((P - np.array(center)) @ (d / np.linalg.norm(d))) / (0.36 * size); film = h + 0.55 * fbm(P, 2.2, 3, 5); return mix(c, dye('#efe2c4'), clamp(smooth(0.42 + dust, 0.18 + dust, film)) * (0.75 + 0.25 * noise(P, 7, 3)))
    return surface(fn, n, n, col, close_v=True, tag=tag, gloss=0.35)


def cavity(n=4000):
    """Outer rim, inner rim of the shell (both n x 2) and an inside test."""
    o, m = outline(); m = m / np.linalg.norm(m, axis=1, keepdims=True); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.concatenate([o, o[:1]]), axis=0).T))]); s /= s[-1]; q = np.linspace(0, 1, n, endpoint=False); O = np.stack([np.interp(q, s, np.append(o[:, k], o[0, k])) for k in (0, 1)], -1); M = np.stack([np.interp(q, s, np.append(m[:, k], m[0, k])) for k in (0, 1)], -1)
    P3 = np.stack([O[:, 0], O[:, 1], 0 * q], -1); w = 0.78 + 0.10 * fbm(P3, 0.8, 3, 7) + 0.42 * np.exp(-((O[:, 0] + 8.0) / 0.6) ** 2) + 0.18 * np.exp(-((O[:, 0] - 8.6) / 1.0) ** 2); return O, O - M * w[:, None]


def shell_face(O, I):
    """The sawn wall: dark skin, corky outer band, denser fibrous wood, pale lining."""
    n, m = len(O), 34; t = np.linspace(0, 1, m); P = O[:, None] * (1 - t)[None, :, None] + I[:, None] * t[None, :, None]; T = np.broadcast_to(t, P.shape[:2]); W = np.linalg.norm(O - I, axis=1)[:, None] * T; q = np.stack([P[..., 0], P[..., 1], 0 * T], -1); s = np.broadcast_to(np.linspace(0, 1, n)[:, None], T.shape)
    g = noise(q, 4.2, 3); fib = noise(np.stack([s * 160, T * 5, 0 * T], -1), 1.0, 5); z = 0.045 * g + 0.045 * fib + 0.028 * noise(q, 9, 4) - 0.05 * np.exp(-((W - 0.27) / 0.045) ** 2) - 0.16 * smooth(0.86, 1.0, T)
    c = mix(dye('#c19a64'), dye('#a3794a'), clamp(0.45 + 0.7 * g + 0.5 * fib)); c = mix(c, dye('#d6b781'), smooth(0.34, 0.62, W) * 0.55); c = mix(c, dye('#8e6a40'), 0.8 * np.exp(-((W - 0.27) / 0.05) ** 2)); c = mix(c, dye('#e3c6a0'), smooth(0.84, 0.97, T)); c = mix(c, dye('#a9553c'), 0.8 * smooth(0.30, 0.48, noise(q * (0.5, 5.5, 0), 1.0, 4)) * smooth(-7.0, -7.5, q[..., 0]) * smooth(1.0, 0.5, np.abs(q[..., 1] - 0.5))); c = mix(c, dye('#7b6b3f'), smooth(0.13, 0.05, W) * smooth(0.4, 0.8, np.abs(q[..., 1] - 0.5) + (q[..., 0] > 0))); idx = np.arange(n * m).reshape(n, m); nx = np.roll(idx, -1, 0)
    return dict(v=np.stack([P[..., 0], P[..., 1], z], -1).reshape(-1, 3), f=np.stack([idx[:, :-1], idx[:, 1:], nx[:, 1:], nx[:, :-1]], -1).reshape(-1, 4), c=c.reshape(-1, 3), tag='shell', gloss=0.06)


def lining(I):
    """Inner wall of the shell, felted with pale and reddish strands that run lengthwise."""
    n = len(I); half = I.mean(0); m = 60; t = np.linspace(0, 1, m); ctr = np.stack([I[:, 0], np.interp(I[:, 0], np.linspace(-8, 8.6, 200), bend(np.stack([np.linspace(-8, 8.6, 200), np.zeros(200), np.zeros(200)], -1))[:, 1])], -1); P = I[:, None] + (ctr - I)[:, None] * t[None, :, None]; D = np.linalg.norm(ctr - I, axis=1)[:, None]; T = np.broadcast_to(t, P.shape[:2]); z = -np.sqrt(clamp(1 - (1 - T) ** 2)) * D * 0.95; q = np.stack([P[..., 0], P[..., 1], z], -1); st = noise(q * (0.30, 3.2, 3.2), 1.0, 6); z = z + 0.05 * st + 0.03 * noise(q * (0.7, 5, 5), 1.0, 7)
    c = mix(dye('#ead2b0'), dye('#cda27a'), clamp(0.45 + 0.8 * st)); c = mix(c, dye('#a4553a'), 0.75 * smooth(0.36, 0.52, noise(q * (0.35, 4.2, 4.2), 1.0, 9))); idx = np.arange(n * m).reshape(n, m); nx = np.roll(idx, -1, 0); return dict(v=np.stack([P[..., 0], P[..., 1], z], -1).reshape(-1, 3), f=np.stack([idx[:, :-1], idx[:, 1:], nx[:, 1:], nx[:, :-1]], -1).reshape(-1, 4), c=c.reshape(-1, 3), tag='lining', gloss=0.05)


def inside(I):
    """True where a point lies in the closed loop I."""
    a, b = I, np.roll(I, -1, 0)
    def test(q):
        out = np.zeros(len(q), bool)
        for s in range(0, len(a), 500): x, y = a[s:s + 500], b[s:s + 500]; hit = (x[None, :, 1] > q[:, None, 1]) != (y[None, :, 1] > q[:, None, 1]); xs = x[None, :, 0] + (q[:, None, 1] - x[None, :, 1]) * (y - x)[None, :, 0] / ((y - x)[None, :, 1] + 1e-12); out ^= ((hit & (q[:, None, 0] < xs)).sum(1) % 2).astype(bool)
        return out
    return test


def packing(I, n, gap, seed):
    """Even, irregular centers inside the cavity, kept off the wall."""
    I = I[::8]; rng = np.random.default_rng(seed); lo, hi = I.min(0), I.max(0); S = rng.uniform(lo, hi, (26000, 2)); S = S[inside(I)(S)]; S = S[cKDTree(I).query(S)[0] > gap]; C = S[:n].copy()
    for _ in range(2): k = cKDTree(C).query(S)[1]; w = np.maximum(np.bincount(k, minlength=n), 1); C = np.stack([np.bincount(k, S[:, j], n) / w for j in (0, 1)], -1)
    return C + rng.normal(0, 0.05, C.shape)


def pulp(I, n=62, seed=4):
    """Two courses of blocks. The upper one reaches the plane of the cut, some blocks broken open on their seed."""
    rng = np.random.default_rng(seed); J = I[::60]; t = np.roll(J, -1, 0) - np.roll(J, 1, 0); M = np.stack([t[:, 1], -t[:, 0]], -1) / np.linalg.norm(t, axis=1, keepdims=True); M *= np.sign(((J - J.mean(0)) * M).sum(1, keepdims=True)); out = []
    for course, (m, z0, lift) in enumerate(((44, -1.45, 0.20), (n, -0.72, 0.30))):
        C = packing(I, m, 0.10, seed + course); tr = cKDTree(C); bare = []
        for i in rng.permutation(m): bare += [i] if all(np.hypot(*(C[i] - C[j])) > 1.62 for j in bare) else []
        for i, c in enumerate(C):
            pl = []; dist, near = tr.query(c, k=10)
            for d, j in zip(dist[1:], near[1:]):  # split faces shared with the neighbours, slightly out of true
                e = (C[j] - c) / d; nrm = np.array([e[0], e[1], rng.normal(0, 0.16)]); nrm /= np.linalg.norm(nrm); pl.append((nrm, max(d / 2 - 0.03 - 0.06 * rng.random(), 0.22)))
            near = np.linalg.norm(J - c, axis=1) < 3.2; pl += [(np.array([m[0], m[1], -0.30]) / math.hypot(1, 0.30), max(float((q - c) @ m) * 0.95 - 0.03, 0.12)) for q, m in zip(J[near], M[near])]; pl += [(np.array([math.cos(f), math.sin(f), 0.0]), rng.uniform(1.0, 1.25)) for f in np.arange(8) * TAU / 8 + rng.random()]; h = 0.62 + lift * rng.random()
            g = LIGHT + rng.normal(0, 0.16, 3); pl.append((g / np.linalg.norm(g), h * rng.uniform(0.80, 0.98)))
            for _ in range(3): t = rng.uniform(0.05, 0.60); f = rng.random() * TAU; pl.append((np.array([math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t)]), h * (0.92 + 0.25 * rng.random())))
            pl.append((np.array([0, 0, -1.0]), 0.8)); center = (c[0], c[1], z0 + 0.24 * rng.normal() * (1 if course else 0.3)); out.append(block(center, pl, rng, rng.random(), f'pulp{i % 4}' if course else 'lining', n=(48, 76) if course else (30, 48)))
            if course and i in bare:  # a seed laid bare on the broken face
                f = rng.random() * TAU; t = rng.uniform(0.05, 0.55); d = np.array([math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t)]); K = np.array([p[0] for p in pl]); H = np.array([p[1] for p in pl]); r = (H / np.maximum(K @ d, 1e-3)).min(); out.append(kidney(np.array(center) + d * (r - 0.13), rot(rng.uniform(-24, 24), rng.uniform(-20, 20), rng.random() * 360), rng.uniform(0.98, 1.12), rng.uniform(-0.05, 0.12), f'seed{i}', up=d))
    return out


def ribbon(q, half_width, tone=0.5, tag='lining'):
    """Flat fibrous strand along points (m, 3). Flat, so that it prints as color and not as two contours."""
    q = np.asarray(q, float); m = len(q); T = np.gradient(q[:, :2], axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; N = np.stack([-T[:, 1], T[:, 0], 0 * T[:, 0]], -1); w = half_width * (1 - 0.50 * np.linspace(0, 1, m)); v = np.stack([q + N * (w * a)[:, None] + (0, 0, b) for a, b in ((-1, -0.02), (-0.45, 0.018), (0.45, 0.018), (1, -0.02))], 1); idx = np.arange(m * 4).reshape(m, 4); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    return dict(v=v.reshape(-1, 3), f=F, c=np.repeat(mix(dye('#c9704f'), dye('#a04c36'), clamp(tone + noise(q, 0.8, 3))), 4, 0), tag=tag, gloss=0.1)


def height_map(meshes, lo, hi, step=0.05):
    """Highest point of the meshes over a grid, holes filled, for draping threads."""
    from scipy.ndimage import grey_closing
    nx, ny = [int(q) for q in np.ceil((hi - lo) / step) + 1]; Z = np.full((nx, ny), -9.0); V = np.concatenate([m['v'] for m in meshes]); i = np.clip(((V[:, 0] - lo[0]) / step).round().astype(int), 0, nx - 1); j = np.clip(((V[:, 1] - lo[1]) / step).round().astype(int), 0, ny - 1); np.maximum.at(Z, (i, j), V[:, 2]); return grey_closing(Z, (3, 3))


def threads(I, blocks, n=26, seed=8):
    """Reddish strands: they leave the stalk end, slip along the joints between blocks and reach the wall."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
    rng = np.random.default_rng(seed); lo, hi = I.min(0) - 0.1, I.max(0) + 0.1; Z = height_map(blocks, lo, hi); st = 0.15; gx = np.arange(lo[0], hi[0], st); gy = np.arange(lo[1], hi[1], st); G = np.stack(np.meshgrid(gx, gy, indexing='ij'), -1); ok = inside(I[::8])(G.reshape(-1, 2)).reshape(G.shape[:2]); zz = map_coordinates(Z, [(G[..., 0] - lo[0]) / 0.05, (G[..., 1] - lo[1]) / 0.05], order=1); out = []; ids = np.arange(G[..., 0].size).reshape(G.shape[:2]); used = np.zeros(G.shape[:2])
    for k in range(n):
        cost = 0.45 + clamp(zz + 1.1, 0, 2) ** 1.6 * rng.uniform(0.6, 1.8) + 0.9 * rng.random(zz.shape) + 0.8 * clamp(noise(np.stack([G[..., 0], G[..., 1], 0 * zz + k * 3.1], -1), 0.9, 2)); cost = cost + 2.6 * used; cost[~ok] = 60; r, c, w = [], [], []
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)): A = ids[:ids.shape[0] - dx, max(0, -dy):ids.shape[1] - max(0, dy)]; B = ids[dx:, max(0, dy):ids.shape[1] + min(0, dy)]; r += [A.ravel(), B.ravel()]; c += [B.ravel(), A.ravel()]; e = (cost.ravel()[A.ravel()] + cost.ravel()[B.ravel()]) / 2 * math.hypot(dx, dy); w += [e, e]
        M = coo_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), shape=(ids.size,) * 2).tocsr(); t = (k + 0.5) / n; side = 2 * t - 1; x0 = -6.75 if k % 3 else rng.uniform(-5.5, 1.5); x1 = min(x0 + rng.uniform(4.0, 11.0), 7.2); span = lambda x: 0.88 * math.sqrt(max(1 - (x / 7.6) ** 2, 0.02)) * 3.7; mid = lambda x: 0.55 * (x / 8.5) ** 2 + 0.16 * math.sin(x * 0.42); a = np.array([x0, mid(x0) + side * span(x0)]); b = np.array([x1, mid(x1) + (side + rng.normal(0, 0.12)) * span(x1)]); near = lambda q: ids[np.clip(int((q[0] - lo[0]) / st), 0, len(gx) - 1), np.clip(int((q[1] - lo[1]) / st), 0, len(gy) - 1)]; s, e = near(a), near(b); pr = dijkstra(M, indices=s, return_predecessors=True)[1]; path = [e]
        while path[-1] != s and pr[path[-1]] >= 0: path.append(pr[path[-1]])
        mark = np.zeros(ids.size); mark[path] = 1; used = np.maximum(used, clamp(gaussian_filter(mark.reshape(ids.shape), 1.6) * 5)); p = G.reshape(-1, 2)[path[::-1]]
        if len(p) < 12: continue
        p = np.stack([gaussian_filter1d(p[:, j], 1.6, mode='nearest') for j in (0, 1)], -1); p = p + 0.05 * np.stack([noise(np.stack([p[:, 0], p[:, 1], 0 * p[:, 0] + k], -1), 1.6, j) for j in (1, 2)], -1); s1 = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); f = CubicSpline(s1, p); m = int(s1[-1] / 0.035); t = np.linspace(0, s1[-1], m); q = f(t); z = map_coordinates(Z, [(q[:, 0] - lo[0]) / 0.05, (q[:, 1] - lo[1]) / 0.05], order=1); z = np.maximum(z, -1.6); z = gaussian_filter1d(np.maximum(z, gaussian_filter1d(z, 7)), 2.5) + 0.02 + 0.10 * np.sin(t * 1.3 + k * 1.7); out.append(ribbon(np.concatenate([q, z[:, None]], 1), rng.uniform(0.030, 0.058), 0.5))
    return out


# ------------------------------------------------------------ leaf and loose seeds


def leaflet(path, W, tag, hue, nv, k, n=(260, 116)):
    """Obovate leaflet with a drawn-out tip along a curved midrib path [(x, y, z), ...]."""
    p = np.array(path, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); L = s[-1]; f = CubicSpline(s / L, p); jit = np.random.default_rng(k + 70).uniform(-0.18, 0.18, (2, 40))
    def fn(U, V):
        t = 0.01 + 0.99 * U; S = V * 2 - 1; m = f(t); d = f(t, 1); d = d / np.linalg.norm(d, axis=-1, keepdims=True); N = np.stack([-d[..., 1], d[..., 0], 0 * t], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); B = np.cross(d, N)
        c = clamp((t - 0.60) / 0.40); w = np.where(t < 0.60, (0.05 + 0.95 * np.sin(clamp((t + 0.02) / 0.62) * math.pi / 2) ** 2.3), (1 - c ** 1.75) ** 1.2 + 0.05 * c * (1 - c)); w = W / 2 * w * (1 + 0.03 * np.sin(t * 15 + k * 2 + S)) + 0.045 * (1 - t); y = S * w; A = np.abs(S)
        side = (S > 0).astype(int); ph = (t - 0.085 * A - 0.06 * A ** 2.3) * nv + 0.5 * side; j = np.clip(np.round(ph).astype(int), 0, 39); dv = (ph - j - 0.3 * jit[side, j] * A) / nv * L * 0.80; ends = smooth(0.95, 0.76, A) * smooth(0.07, 0.14, t) * smooth(0.95, 0.88, t); fn.vein = np.exp(-(dv / 0.040) ** 2) * ends; quilt = (1 - np.exp(-(dv / 0.19) ** 2)) * ends
        fn.mid = clamp(1 - np.abs(y) / (0.085 * (1 - 0.75 * t) * smooth(-0.10, 0.12, t) + 0.010)); fn.t, fn.edge = t, w - np.abs(y); q = m + N * y[..., None]; h = 0.20 * np.abs(y) - 0.055 * y ** 2 + 0.055 * np.sin(t * 8 + k * 1.9 + S) * A ** 2 * np.sign(S) * W * 0.5 + 0.065 * quilt + 0.026 * fn.vein + 0.085 * np.sqrt(fn.mid); q = q + B * h[..., None]; return q[..., 0], q[..., 1], q[..., 2]
    def col(U, V, P):
        c = mix(dye('#84a852'), dye('#5b8a41'), clamp(hue + 0.9 * fbm(P + k * 3, 0.45, 4, 5))); c = mix(c, dye('#a8c273'), 0.60 * fn.vein); c = mix(c, dye('#a9ac5c'), 0.55 * np.exp(-fn.edge / 0.05)); return mix(c, dye('#d9d89a'), smooth(0.0, 0.45, fn.mid) * (0.35 + 0.65 * smooth(0.02, 0.22, fn.t)))
    return surface(fn, n[0], n[1], col, tag=tag, gloss=0.28)


PALM = np.array([4.75, 4.55, 1.15])


def leaf():
    """Palmate leaf. The petiole passes behind the pod."""
    out = rod([PALM + (-6.0, -5.6, -0.5), PALM + (-3.4, -2.9, -0.35), PALM + (-1.2, -1.05, -0.1), PALM + (0.02, 0.0, 0.05)], lambda t: 0.125 + 0.06 * smooth(0.90, 1, t), lambda U, V, P: mix(dye('#a7ad62'), dye('#8b9450'), clamp(0.5 + noise(P, 1.2, 4))), None, 'petiole', 160, 24, gloss=0.25)
    L = [(-68, 4.4, 1.60, -12, 0.65), (177, 4.2, 1.50, 14, 0.60), (-26, 5.8, 2.10, -14, 0.45), (135, 5.7, 2.10, 13, 0.50), (15, 6.8, 2.50, -11, 0.62), (94, 7.1, 2.55, 9, 0.38), (55, 7.7, 2.75, -3, 0.50)]
    for k, (h, n, w, bow, hue) in enumerate(L):
        pts = []; q = PALM + (0.10 * math.cos(math.radians(h)), 0.10 * math.sin(math.radians(h)), 0.06 + 0.05 * k)
        for i in range(9): e = i / 8; pts.append(q.copy()); a = math.radians(h + bow * e ** 1.2); q = q + n / 8 * np.array([math.cos(a), math.sin(a), 0.20 * (1 - e * 2.4)])
        out.append(leaflet(pts, w, f'leaflet{k}', hue, int(6 + n * 0.85), k))
    return out


SPOTS = [(6.45, -5.75), (8.95, -8.05), (6.35, -9.75)]  # where the loose seeds lie, clear of the shadow of the pod


def loose():
    """Three seeds that fell out: one still a block of pulp, one split open, one rubbed nearly clean."""
    out = []
    for k, (x, y, r, turn) in enumerate([(*SPOTS[0], 1.02, 20), (*SPOTS[1], 1.10, 75)]):
        rng = np.random.default_rng(31 + k); pl = []
        for j in range(15): f = TAU * (j * 0.618 % 1) + rng.normal(0, 0.10); t = (0.95, 1.50, 0.40)[j % 3] + rng.normal(0, 0.10); pl.append((np.array([math.sin(t) * math.cos(f), math.sin(t) * math.sin(f), math.cos(t)]), r * rng.uniform(0.80, 0.98) * (0.80 if j % 3 == 2 else 1)))
        g = rot(0, 0, -turn) @ np.array([-0.42, 0.46, 0.78]); pl += [(np.array([0, 0, -1.0]), 0.62), (g / np.linalg.norm(g), r * 0.66)]; out.append(move(block((0, 0, 0), pl, rng, 0.35 + 0.2 * k, f'loose{k}', 1.5, (90, 140), 0.06, 2.6), rot(0, 0, turn), (x, y, 0.60)))
    out.append(kidney((SPOTS[1][0] - 0.05, SPOTS[1][1] + 0.13, 1.16), rot(10, -14, 40), 1.12, 0.02, 'loose seed', 80)); out.append(kidney((*SPOTS[2], 0.40), rot(14, 8, -28), 1.22, -0.06, 'loose seed 2', 90))
    from scipy.ndimage import gaussian_filter1d, map_coordinates
    for k, (f, d, off) in enumerate([(2.5, 0.25, 0.30), (2.9, -0.35, -0.25), (-0.5, 0.3, 0.42), (0.9, -0.25, -0.52)]):  # strands still clinging to the two blocks
        j = k // 2; c = np.array(SPOTS[j]); body = [m for m in out if m['tag'] == f'loose{j}'][:1]; Z = height_map(body, c - 2.5, c + 2.5); u = np.array([math.cos(f), math.sin(f)]); w = np.array([-u[1], u[0]]); q = CubicSpline([0, 0.45, 0.8, 1], [c - u * 0.90 + w * off, c + w * (off + 0.12), c + u * 0.72 + w * (off + d * 0.4), c + u * 0.92 + w * (off + d * 0.7)])(np.linspace(0, 1, 110)); z = map_coordinates(Z, ((q - c + 2.5) / 0.05).T, order=1); out.append(ribbon(np.concatenate([q, (gaussian_filter1d(np.maximum(z, 0.02), 3.5) + 0.035)[:, None]], 1), 0.048, 0.4, f'loose{j}'))
    return out


def catch(m, at, g=0.13, lift=0.0):
    """Shear a part toward the light. The closed pod is so bright that the leaf beside it would print darker than in the section; this keeps the two views alike under the wipe."""
    m = dict(m); v = m['v'].copy(); v[:, 2] += lift - g * ((v[:, 0] - at[0]) * -0.69 + (v[:, 1] - at[1]) * 0.73); m['v'] = v; return m


def whole(): return [catch(m, PALM) for m in leaf()] + [catch(m, min(SPOTS, key=lambda q: np.hypot(*(m['v'].mean(0)[:2] - q))), lift=0.12) for m in loose()] + [move(m, R0, T0) for m in pod() + stalk() + collar()], FRAME


def section():
    O, I = cavity(); blocks = pulp(I); cut = [shell_face(O, I), lining(I)] + blocks + threads(I, blocks); return leaf() + loose() + [move(m, R0, T0) for m in pod(True) + stalk(True) + [tip(m) for m in collar(True) + cut]], FRAME
