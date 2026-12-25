"""Adansonia digitata L. One velvety pod hanging from its woody stalk, a palmate leaf of seven leaflets
and three loose seeds, two of them still in their dry pulp.
Section: the front of the shell sawn away lengthwise. One chalky mass of pulp, cracked into lumps with a seed
in each, and the reddish strands that fed them fanning out from the stalk."""
from atelier import *
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay, cKDTree

FRAME = (1.95, 0.05, 23.4, 1.2)
R0, T0 = rot(0, 0, -83), (-2.75, -3.55, 4.75)  # stalk up, tip down
PROF = [(-8.05, 0), (-8.02, 0.75), (-7.72, 1.60), (-6.95, 2.62), (-5.50, 3.62), (-3.4, 4.32), (-0.8, 4.60), (1.9, 4.46), (4.4, 3.84), (6.3, 2.88), (7.6, 1.86), (8.30, 1.02), (8.62, 0.42), (8.68, 0)]
FLAT = 0.80  # the near side is modeled a little flatter than life. Seen from straight above the outline is the same, and the shade keeps its color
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


def knife(x, y): return 0.24 * (y - bow(x))  # the cut, tipped a little to the light so its face prints clean


def tip(m): m = dict(m); v = m['v'].copy(); v[:, 2] += knife(v[:, 0], v[:, 1]); m['v'] = v; return m


def base(u, a, inset=0.0):
    x, r, nx, nr = MER(u); c, s = np.cos(a), np.sin(a); P = np.stack(np.broadcast_arrays(x, r * c, r * s), -1); N = np.stack(np.broadcast_arrays(nx, nr * c, nr * s), -1); mid = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.7
    return P + N * (0.10 * np.cos(5 * a + 0.5 + 0.10 * x) * mid + 0.30 * fbm(P, 0.17, 2, 3) - inset)[..., None], N


def worn(P): return smooth(0.235, 0.315, fbm(P * (0.36, 1.25, 1.25), 0.55, 4, 9, 0.55) + 0.050 * noise(P * (0.6, 1, 1), 4.0, 3) + 0.030 * noise(P, 9.0, 8))  # where the velvet has rubbed off


def nap(P): return 0.016 * noise(P, 6.0, 4) + 0.010 * noise(P, 11.0, 5) + 0.030 * fbm(P * (0.5, 1, 1), 1.3, 3, 6) - 0.022 * worn(P)


def skin_color(P, N):
    """Olive to tan felt: short pale hairs combed along the pod, thinner where it has been rubbed."""
    f = fbm(P * (0.7, 1, 1), 0.24, 4, 2); c = mix(dye('#8b8953'), dye('#b3a06b'), smooth(-0.30, 0.30, f + 0.02 * P[..., 0])); c = c * (1 + 0.14 * noise(P, 6.0, 4) + 0.10 * noise(P, 2.4, 7))[..., None]
    w = worn(P); hair = smooth(0.0, 0.45, noise(P * (3.4, 15, 15) + 0.5 * noise(P, 1.1, 21)[..., None], 1.0, 22)); c = mix(c, dye('#cfc292'), 0.26 * hair * (1 - 0.7 * w)); c = mix(c, dye('#c4b888'), 0.30 * smooth(0.0, 0.45, fbm(P, 0.9, 3, 23)) * (1 - w))
    c = mix(c, dye('#5f5131'), 0.80 * w * (1 - 0.35 * hair)); return mix(c, dye('#d8cc97'), 0.62 * (1 - np.abs(N[..., 2])) ** 2.6)  # velvet pales where the nap is seen edge on


def outline(n=1100):
    """The rim of the cut, one closed loop in the plane of the paper, and its outward normals."""
    u = np.linspace(0, 1, n); loops = []
    for a in (0.0, math.pi): P, N = base(u, np.full(n, a)); loops.append((bend(P + N * (nap(P) * smooth(0, 0.01, u) * smooth(1, 0.99, u))[:, None]), N))
    return np.concatenate([loops[0][0], loops[1][0][::-1][1:-1]])[:, :2], np.concatenate([loops[0][1], loops[1][1][::-1][1:-1]])[:, :2]


def pod(half=False):
    def patch(nu, nv, a0, a1):
        def fn(U, V):
            P, N = base(U, a0 + V * (a1 - a0)); fn.P, fn.N = P, N; Q = bend(P + N * (nap(P) * smooth(0, 0.01, U) * smooth(1, 0.99, U))[..., None]); return Q[..., 0], Q[..., 1], np.minimum(Q[..., 2], knife(Q[..., 0], Q[..., 1]) - 0.16) if half else np.where(Q[..., 2] > 0, Q[..., 2] * FLAT, Q[..., 2])
        return surface(fn, nu, nv, lambda U, V, P: skin_color(fn.P, fn.N), tag='pod', gloss=0.05)
    return [patch(300, 300, math.pi - 0.3, TAU + 0.3)] + ([] if half else [patch(900, 560, -0.08, math.pi + 0.08)])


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
        def face(U, V): k = V * 2 - 1; a = np.where(k < 0, math.pi, 0.0); t = U; rag = 0.20 * np.sin(5 * a + 1.0) + 0.13 * np.sin(11 * a + 2) + 0.08 * np.sin(23 * a); r = 0.47 + 1.09 * smooth(0, 0.9, t) + 0.10 * np.sin(5 * a + 0.4) * t; x = -8.75 + (1.12 + rag) * t ** 1.25; Q = bend(np.stack([x, r * k, 0 * x], -1)); return Q[..., 0], Q[..., 1], -0.26 + 0.03 * noise(Q * 5, 1.0, 2)
        return [surface(face, 60, 90, lambda U, V, P: mix(dye('#cdb27a'), dye('#a98a56'), clamp(0.45 + 0.9 * noise(P * (1.5, 4, 1), 1.0, 5))), tag='calyx', gloss=0.05)]
    return [surface(fn, 70, 260, lambda U, V, P: mix(mix(dye('#b09d66'), dye('#8d7a4c'), clamp(0.4 + 0.9 * fbm(P, 1.4, 3, 6))), dye('#cdbb84'), 0.7 * smooth(0.90, 1.0, U)) * (1 + 0.14 * noise(P, 7, 1))[..., None], tag='calyx', gloss=0.05)]


# ------------------------------------------------------------ inside the pod


def block(center, planes, seed, tint, tag, hairs=(), n=(110, 190), soft=0.030, low=2.6):
    """A broken lump of dry pulp: the convex body inside planes = [(normal, distance)], its faces crumbled, with torn strands (polylines in the plane of the paper) lying on it."""
    K = np.array([np.array(p[0], float) / np.linalg.norm(p[0]) for p in planes]); H = np.array([p[1] for p in planes]); c0 = np.array(center, float); s = 7.3 * seed
    hair = [CubicSpline(np.linspace(0, 1, len(h)), np.array(h, float))(np.linspace(0, 1, 160)) for h in hairs]
    def fn(U, V):
        th, ph = U * low, V * TAU; D = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1); q = np.maximum(D @ K.T, 1e-3) / H; r = 1 / (q ** (1 / soft)).sum(-1) ** soft; P = D * r[..., None]
        r = r * (1 + 0.095 * fbm(P + s, 1.0, 3, 2) + 0.026 * noise(P + s, 4.6, 3) + 0.013 * noise(P + s, 11.0, 6) - 0.085 * smooth(0.22, 0.34, noise(P + s, 2.0, 5))); P = D * r[..., None]; fn.P = P; fn.face = np.argmax(D @ K.T / H, -1); return P[..., 0] + c0[0], P[..., 1] + c0[1], P[..., 2] + c0[2]
    def col(U, V, P):
        q = fn.P + s; c = mix(dye('#f8f1de'), dye('#ecdfc1'), clamp(0.30 + 0.9 * fbm(q, 0.9, 3, 4) + 0.35 * (tint - 0.5))); c = mix(c, dye('#dcc39b'), 0.45 * smooth(0.25, 0.40, noise(q, 2.6, 5)) + 0.35 * smooth(0.12, 0.50, fbm(q, 1.7, 3, 8)) + 0.45 * smooth(0.0, -0.7, fn.P[..., 2]))
        for k, h in enumerate(hair): c = mix(c, dye('#ad5a40'), 0.88 * smooth(0.042, 0.022, cKDTree(h).query(P[..., :2].reshape(-1, 2))[0].reshape(U.shape)) * smooth(-0.2, 0.1, noise(q, 1.5, 20 + k) + 0.15))
        return c
    return surface(fn, n[0], n[1], col, close_v=True, tag=tag, gloss=0.03)


THICK = 0.27  # half the thickness of a seed: it is flattened, some 11 by 9 by 5 mm


def kidney(center, R, size=1.0, tag='seed', n=60, hue=('#7d4a30', '#583022')):
    """Kidney-shaped seed about 1.1 cm long, dark brown, with a few flecks of dry pulp on it. hue = its two browns (deeper where it lies in full light, so that all seeds print alike)."""
    def fn(U, V):
        th, ph = U * math.pi, V * TAU; x, y, z = np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph); X = 0.58 * x; Y = 0.42 * y * (1 - 0.07 * x) + 0.10 * x ** 2 - 0.04 - 0.085 * np.exp(-(x / 0.24) ** 2) * clamp(y); Z = THICK * z * (1 - 0.10 * np.abs(x)); q = np.stack([X, Y, Z], -1) * size; fn.q = q; P = q @ R.T + np.array(center); return P[..., 0], P[..., 1], P[..., 2]
    def col(U, V, P):
        q = fn.q / size; nz = (q / np.array([0.58, 0.41, THICK]) ** 2) @ R.T; nz = nz / (np.linalg.norm(nz, axis=-1, keepdims=True) + 1e-9); c = mix(dye(hue[0]), dye(hue[1]), clamp(0.45 + 0.9 * noise(q, 3.2, 2) + 0.35 * noise(q, 9.0, 4))); c = mix(c, dye('#d3ab86'), 0.62 * smooth(0.950, 0.985, nz @ np.array([-0.50, 0.53, 0.69]) + 0.012 * noise(q, 5, 7))); return mix(c, dye('#e6d3b0'), 0.75 * smooth(0.42, 0.56, noise(q + np.array(center), 4.5, 3)))
    return surface(fn, n, n, col, close_v=True, tag=tag, gloss=0.16)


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


def inside(I):
    """True where a point lies in the closed loop I."""
    a, b = I, np.roll(I, -1, 0)
    def test(q):
        out = np.zeros(len(q), bool)
        for s in range(0, len(a), 500): x, y = a[s:s + 500], b[s:s + 500]; hit = (x[None, :, 1] > q[:, None, 1]) != (y[None, :, 1] > q[:, None, 1]); xs = x[None, :, 0] + (q[:, None, 1] - x[None, :, 1]) * (y - x)[None, :, 0] / ((y - x)[None, :, 1] + 1e-12); out ^= ((hit & (q[:, None, 0] < xs)).sum(1) % 2).astype(bool)
        return out
    return test


def packing(I, n, gap, seed, even=2):
    """Even, irregular centers inside the cavity, kept off the wall."""
    I = I[::8]; rng = np.random.default_rng(seed); lo, hi = I.min(0), I.max(0); S = rng.uniform(lo, hi, (26000, 2)); S = S[inside(I)(S)]; S = S[cKDTree(I).query(S)[0] > gap]; C = S[:n].copy()
    for _ in range(even): k = cKDTree(C).query(S)[1]; w = np.maximum(np.bincount(k, minlength=n), 1); C = np.stack([np.bincount(k, S[:, j], n) / w for j in (0, 1)], -1)
    return C + rng.normal(0, 0.05, C.shape)


def filled(outline, step):
    """Even triangle mesh inside a closed outline (k, 2): points, faces, distance to the outline."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt, map_coordinates
    p = np.concatenate([outline, outline[:1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); t = np.linspace(0, s[-1], int(s[-1] / step / 0.8))[:-1]; o = np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], -1); lo, hi = o.min(0) - 4 * step, o.max(0) + 4 * step; px = 4 / step; im = Image.new('1', tuple(int(q) for q in np.ceil((hi - lo) * px) + 1)); ImageDraw.Draw(im).polygon([tuple(q) for q in (o - lo) * px], fill=1); M = np.array(im); D = distance_transform_edt(M) / px
    look = lambda A, q: map_coordinates(A.astype(np.float32), [(q[:, 1] - lo[1]) * px, (q[:, 0] - lo[0]) * px], order=1); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * 0.866)); gx[1::2] += step / 2; G = np.stack([gx.ravel(), gy.ravel()], -1); G = G[look(D, G) > 0.6 * step]
    Q = np.concatenate([o, G]); f = Delaunay(Q).simplices; f = f[look(M, Q[f].mean(1)) > 0.5]; a, b, c = Q[f[:, 0]], Q[f[:, 1]], Q[f[:, 2]]; flip = ((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]) < 0; f[flip] = f[flip][:, ::-1]; return Q, f, np.concatenate([np.zeros(len(o)), look(D, G)])


ROOT = np.array([-7.9, 0.5])  # where the strands enter from the stalk


def lumps(I, n, seed):
    """Plan of the pulp. Returns the centers of the lumps and fn(points, distance to the wall) -> depth inside a lump, its number, how open the nearest crack is."""
    C = packing(I, n, 0.50, seed, 1); C = C[np.hypot(*(C - ROOT).T) > 2.6]; tree = cKDTree(C)
    def at(Q, d):
        q = np.concatenate([Q, 0 * Q[:, :1]], 1); w = Q + 0.15 * np.stack([fbm(q, 1.1, 3, k) for k in (1, 2)], -1) + 0.018 * np.stack([noise(q, 7.0, k) for k in (3, 4)], -1); dd, ii = tree.query(w, k=2); i, j = ii.T; b = (dd[:, 1] ** 2 - dd[:, 0] ** 2) / (2 * np.linalg.norm(C[i] - C[j], axis=1))
        edge = np.minimum(d - 0.17 - 0.12 * noise(q, 1.3, 5), 0.8 * (np.hypot(*(Q - ROOT).T) - 2.0 - 0.45 * noise(q, 0.9, 8))); h = np.sin(np.minimum(i, j) * 12.9898 + np.maximum(i, j) * 78.233) * 43758.5453; h = h - np.floor(h); return np.minimum(b, edge), i, np.where(edge < b, 1.0, 0.30 + 0.70 * h)  # the lumps stop short of the wall and of the tuft of strands at the stalk
    return C, at


def routes(I, at, n=17, seed=8):
    """Paths of the strands: from the stalk along the cracks between the lumps, each looking for its own way."""
    from scipy.ndimage import gaussian_filter, gaussian_filter1d
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    rng = np.random.default_rng(seed); st = 0.12; lo, hi = I.min(0), I.max(0); gx = np.arange(lo[0], hi[0], st); gy = np.arange(lo[1], hi[1], st); G = np.stack(np.meshgrid(gx, gy, indexing='ij'), -1).reshape(-1, 2); ok = inside(I[::8])(G); d = cKDTree(I[::6]).query(G)[0]; b = at(G, d)[0]; shape = (len(gx), len(gy)); ids = np.arange(len(G)).reshape(shape); used = np.zeros(shape); out = []; near = lambda q: ids[np.clip(int((q[0] - lo[0]) / st), 0, shape[0] - 1), np.clip(int((q[1] - lo[1]) / st), 0, shape[1] - 1)]
    for k in range(n):
        cost = 0.30 + 3.2 * smooth(0.02, 0.28, b) * rng.uniform(0.35, 1.3) + 0.6 * rng.random(len(G)) + 2.6 * used.ravel(); cost[~ok] = 80; r, c, w = [], [], []
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)): A = ids[:shape[0] - dx, max(0, -dy):shape[1] - max(0, dy)].ravel(); B = ids[dx:, max(0, dy):shape[1] + min(0, dy)].ravel(); e = (cost[A] + cost[B]) / 2 * math.hypot(dx, dy); r += [A, B]; c += [B, A]; w += [e, e]
        side = 2 * (k + 0.5) / n - 1; x1 = rng.uniform(-3.0, 7.0); y1 = float(bow(x1)) + side * 3.5 * math.sqrt(max(1 - (x1 / 7.7) ** 2, 0.02)); s, e = near(ROOT + (0.75, side * 0.55)), near((x1, y1)); pr = dijkstra(coo_matrix((np.concatenate(w), (np.concatenate(r), np.concatenate(c))), shape=(len(G),) * 2).tocsr(), indices=s, return_predecessors=True)[1]; path = [e]
        while path[-1] != s and pr[path[-1]] >= 0: path.append(pr[path[-1]])
        mark = np.zeros(len(G)); mark[path] = 1; used = np.maximum(used, clamp(gaussian_filter(mark.reshape(shape), 1.8) * 5) * smooth(-6.4, -5.0, gx)[:, None]); p = G[path[::-1]]
        if len(p) < 12: continue
        p = np.stack([gaussian_filter1d(p[:, j], 2.0, mode='nearest') for j in (0, 1)], -1); p = p + 0.05 * np.stack([noise(np.stack([p[:, 0], p[:, 1], 0 * p[:, 0] + k], -1), 1.6, j) for j in (1, 2)], -1); s1 = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); out.append((CubicSpline(s1, p)(np.arange(0, s1[-1], 0.02)), rng.uniform(0.030, 0.052)))
    return out


def pulp(I, n=50, seed=4):
    """The pulp as one crumbling mass: broken faces on every lump, narrow cracks lined with fibers, seeds sitting in it to different depths."""
    rng = np.random.default_rng(seed); C, at = lumps(I, n, seed); n = len(C); Q, F, d = filled(I, 0.026); q = np.concatenate([Q, 0 * Q[:, :1]], 1); b, i, wide = at(Q, d); x, y = Q.T; K = 5
    turn = rng.uniform(0, TAU, (n, 1)) + np.arange(K) * TAU / K + rng.normal(0, 0.30, (n, K)); steep = rng.uniform(0.25, 1.05, (n, K)); L = R0.T @ np.array([-0.497, 0.525, 0.69]); steep *= np.where(np.cos(turn) * L[0] + np.sin(turn) * L[1] < 0, 0.55, 1.0); off = rng.uniform(0.12, 0.52, (n, K)); top = rng.uniform(-0.15, 0.0, n); e = Q - C[i] + 0.05 * np.stack([noise(q, 2.2, k) for k in (5, 6)], -1)
    z = top[i] - np.stack([np.maximum(steep[i, k] * (e[:, 0] * np.cos(turn[i, k]) + e[:, 1] * np.sin(turn[i, k]) - off[i, k]), 0) for k in range(K)], -1).max(-1); seeds, bare = [], []
    for k in rng.permutation(n):  # lumps that have broken open on their seed, never two side by side
        if len(bare) < 21 and all(np.hypot(*(C[k] - C[j])) > 1.72 for j in bare): bare.append(k)
    for k in bare:
        c = C[k] + rng.normal(0, 0.05, 2); th = rng.uniform(0, 360); size = rng.uniform(0.94, 1.10); zc = top[k] - 0.06; a = math.radians(th); X, Y = (Q - c) @ (math.cos(a), math.sin(a)), (Q - c) @ (-math.sin(a), math.cos(a)); far = np.hypot(X / 0.58, Y / 0.42) / size; f = rng.uniform(0, TAU)
        lip = zc + 0.03 + rng.uniform(0.14, 0.32) * ((Q - c) @ (math.cos(f), math.sin(f))) / 0.55 + 0.040 * noise(q + k, 2.4, 2) + 0.030 * noise(q, 6.0, 3); z = lerp(z, lip, smooth(1.75, 1.15, far)); seeds.append(kidney((c[0], c[1], zc), rot(0, 0, th) @ rot(rng.uniform(-30, 30), rng.uniform(-22, 22), 0), size, f'seed{k}', hue=('#6a3d29', '#46271a')))
    lost = np.zeros(n); spare = [k for k in rng.permutation(n) if k not in bare and np.hypot(*(C[k] - ROOT)) > 5]; gone = []
    for k in spare:
        if len(gone) < 4 and all(np.hypot(*(C[k] - C[j])) > 4.2 for j in gone): gone.append(k)
    lost[gone] = 1
    fiber = noise(np.stack([x * 0.45, (y - bow(x)) * 5.0 + 0.9 * noise(q, 0.8, 9), 0 * x], -1), 1.0, 6); rad = np.hypot(*(Q - ROOT).T); fan = noise(np.stack([rad * 0.55, np.arctan2(y - ROOT[1], x - ROOT[0]) * 7.5 + 0.5 * noise(q, 1.1, 3), 0 * x], -1), 1.0, 11); tuft = smooth(3.2, 1.8, rad); fiber = lerp(fiber, fan, tuft)
    gap = (0.010 + 0.075 * smooth(-0.05, 0.55, noise(q, 0.8, 6))) * wide; whole = (1 - (1 - smooth(gap, gap + 0.11, b)) * wide) * (1 - lost[i] * smooth(0.0, 0.10, b)); flake = smooth(0.24, 0.34, noise(q, 2.3, 9)); fine = np.exp(-(noise(q, 1.25, 15) / 0.030) ** 2) * smooth(0.0, 0.25, noise(q, 0.8, 16)); crumb = 0.034 * fbm(q, 2.4, 3, 2) + 0.014 * noise(q, 6.5, 3) + 0.009 * noise(q, 14.0, 6) - 0.060 * flake - 0.050 * fine; level = z + crumb
    z = level - (0.16 + 0.06 * noise(q, 0.9, 7)) * (1 - whole) ** 1.2 + 0.04 * fiber * (1 - whole); wall = smooth(0.42, 0.10, d); z = lerp(z, -0.25 + 0.06 * fiber, wall * (1 - whole)); z = lerp(z, -0.12 + 0.09 * fiber, tuft * (1 - whole))
    paths = routes(I, at); T = cKDTree(np.concatenate([p for p, _ in paths])); W = np.concatenate([np.linspace(w, 0.55 * w, len(p)) for p, w in paths]); dt, it = T.query(Q); near = dt / W[it]; strand = smooth(1.25, 0.75, near) * (0.50 + 0.50 * smooth(-0.30, 0.15, noise(q, 1.7, 13))); z = lerp(z, np.maximum(z, level - 0.10) + 0.035 * np.sqrt(clamp(1 - near ** 2)), smooth(1.25, 0.75, near))
    tint = rng.uniform(-0.20, 0.20, n)[i]; c = mix(dye('#f8f2e0'), dye('#ebddbf'), clamp(0.30 + 0.8 * fbm(q, 0.9, 3, 4) + tint)); c = mix(c, dye('#dcc39b'), 0.45 * flake + 0.30 * smooth(0.15, 0.5, fbm(q, 1.7, 3, 8))); c = mix(c, dye('#c79c74'), 0.70 * fine); c = mix(c, dye('#e4c8a6'), 0.60 * smooth(0.20, 0.03, b - gap) * wide)
    c = mix(c, mix(dye('#e6c09c'), dye('#c07c5c'), clamp(0.34 + 0.95 * fiber)), 1 - whole); c = mix(c, dye('#ad5a40'), 0.88 * strand); return [dict(v=np.stack([x, y, z], -1), f=F, c=c, tag='pulp', gloss=0.03)] + seeds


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


SPOTS = [(6.55, -6.15), (8.55, -7.85), (6.45, -9.25)]  # where the loose seeds lie, clear of the shadow of the pod


def loose():
    """Three seeds that fell out: one still hidden in its lump of pulp, one lump broken open, one seed rubbed clean. The lumps are as large as those in the pod."""
    g = 0.76; side = lambda f, d, t: ((math.cos(math.radians(f)), math.sin(math.radians(f)), t), d * g); face = lambda *n, d: (n, d * g); hairs = lambda x, y, *h: [[(x + g * a, y + g * b) for a, b in p] for p in h]; out = []
    x, y = SPOTS[0]; out.append(block((x, y, 0.58 * g), [face(0, 0, -1, d=0.60), face(-0.30, 0.42, 0.86, d=0.56), face(0.60, 0.16, 0.78, d=0.66), face(-0.10, -0.62, 0.78, d=0.70), side(166, 0.80, 0.15), side(84, 1.20, 0.30), side(14, 0.84, 0.45), side(-52, 1.16, 0.20), side(-108, 1.12, 0.50)], 1, 0.4, 'loose0', hairs(x, y, [(-1.1, 0.10), (-0.4, 0.28), (0.2, 0.10), (0.75, 0.42)], [(-0.62, -0.9), (-0.30, -0.35), (0.10, -0.10), (0.2, 0.10)])))
    x, y = SPOTS[1]; out.append(block((x, y, 0.62 * g), [face(0, 0, -1, d=0.60), face(-0.16, 0.22, 0.96, d=0.62), face(0.66, 0.24, 0.72, d=0.92), face(0.16, -0.70, 0.70, d=0.88), side(172, 1.08, 0.45), side(104, 1.06, 0.12), side(28, 1.22, 0.30), side(-44, 1.06, 0.55), side(-118, 1.14, 0.20)], 2, 0.6, 'loose1', hairs(x, y, [(-1.2, 0.62), (-0.65, 0.74), (0.1, 0.86), (0.55, 1.2)], [(1.2, -0.62), (0.75, -0.62), (0.45, -0.75), (0.1, -1.2)])))
    out.append(kidney((x - 0.06, y + 0.04, 0.90), rot(8, -10, 38), 1.06, 'loose seed', 80)); out.append(kidney((*SPOTS[2], 0.31), rot(8, 6, -28), 1.12, 'loose seed 2', 90)); return out


def catch(m, at, g=0.13, lift=0.0):
    """Shear a part toward the light. The closed pod is so bright that the leaf beside it would print darker than in the section; this keeps the two views alike under the wipe."""
    m = dict(m); v = m['v'].copy(); v[:, 2] += lift - g * ((v[:, 0] - at[0]) * -0.69 + (v[:, 1] - at[1]) * 0.73); m['v'] = v; return m


def whole(): return [catch(m, PALM) for m in leaf()] + [catch(m, min(SPOTS, key=lambda q: np.hypot(*(m['v'].mean(0)[:2] - q))), lift=0.12) for m in loose()] + [move(m, R0, T0) for m in pod() + stalk() + collar()], FRAME


def section():
    O, I = cavity(); return leaf() + loose() + [move(m, R0, T0) for m in pod(True) + stalk(True) + [tip(m) for m in collar(True) + [shell_face(O, I)] + pulp(I)]], FRAME
