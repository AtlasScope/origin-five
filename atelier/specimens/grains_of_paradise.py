"""Aframomum melegueta K.Schum. One ripe pod with its calyx beak and base scales, one leaf, and a scatter of the seeds.
Section: the front half lifted away, seeds in place in the white pulp. A few were sliced by the knife."""
from atelier import *
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
DETAIL = float(os.environ.get('ATELIER_DETAIL', 1))   # below 1 for quick proofs
FRAME = (0.68, 0.32, 11.1, 1.14)
AZ, C0, ZC = 57, np.array([0.45, 0.55]), 1.05           # local +x runs from the base scales to the beak
R0 = rot(0, 0, AZ); NOD = 13                            # the whole pod nods toward the reader so the mouth of the beak shows
LIGHT = np.array([-0.9, 0.95, 1.25]); LIGHT /= np.linalg.norm(LIGHT); HALF = LIGHT + (0, 0, 1); HALF /= np.linalg.norm(HALF)
n_ = lambda k: max(8, int(k * DETAIL))


def spline(pts):
    p = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s /= s[-1]; return PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1])


FX, FR = spline([(-2.95, 0), (-2.92, 0.30), (-2.72, 0.78), (-2.2, 1.30), (-1.4, 1.68), (-0.5, 1.80), (0.4, 1.66), (1.2, 1.32), (1.85, 0.92), (2.3, 0.62), (2.62, 0.46), (2.80, 0.30), (2.84, 0)])
CX, CR = spline([(-2.60, 0), (-2.54, 0.34), (-2.22, 0.94), (-1.42, 1.45), (-0.5, 1.60), (0.38, 1.46), (1.12, 1.12), (1.74, 0.68), (2.14, 0.30), (2.24, 0)])


def mesh(P, C, **mat):
    nr, na = P.shape[:2]; i = np.arange(nr * na).reshape(nr, na); a, b = i[:-1], i[1:]; return dict(v=P.reshape(-1, 3), f=np.stack([a, b, np.roll(b, -1, 1), np.roll(a, -1, 1)], -1).reshape(-1, 4), c=np.array(C).reshape(-1, 3), **mat)


# ---------------------------------------------------------------- pod


def skin(P, r, a):
    """Low, uneven ribs running from base to beak, with finer cords between them."""
    x = P[..., 0]; w = a + 0.10 * noise(np.stack([x * 0.5, np.cos(a) * 1.2, np.sin(a) * 1.2], -1), 1.0, 5) + 0.05 * np.sin(x * 0.9); q = w / TAU * 13; h = 0.6 + 0.8 * noise(np.stack([np.cos(np.round(q) / 13 * TAU) * 3, np.sin(np.round(q) / 13 * TAU) * 3, 0.25 * x], -1), 1.0, 9); rib = np.cos((q - np.round(q)) * math.pi) ** 2.4
    return clamp(r / 1.1) ** 0.7 * (0.115 * (rib - 0.45) * h + 0.014 * np.cos(w * 39 + 1.5 * noise(P, 0.8, 3)) + 0.055 * fbm(P, 0.7, 3, 2) + 0.006 * noise(P, 9.0, 4))


def skin_color(P, a):
    x = P[..., 0]; n = fbm(P, 0.75, 4, 11); w = a + 0.05 * np.sin(x * 0.9); c = mix('#d8401c', '#b2241a', clamp(0.45 + 1.5 * n)); c = mix(c, '#ee8a2c', 0.75 * smooth(-0.9, -2.9, x + 0.9 * n)); c = mix(c, '#e8662a', 0.50 * smooth(0.05, 0.40, fbm(P, 1.1, 3, 23))); c = mix(c, '#8e2a1c', 0.65 * smooth(1.3, 2.7, x + 0.5 * n))
    st = noise(np.stack([x * 0.7, np.cos(w) * 7, np.sin(w) * 7], -1), 1.0, 7); c = mix(c, '#f0a052', 0.30 * smooth(0.20, 0.55, st)); c = mix(c, '#7f1a18', 0.34 * smooth(0.18, 0.5, -st)); g, _, i = worley(P * (0.7, 1, 1), 4.2, 5); c = mix(c, '#f3b06c', 0.45 * smooth(0.20, 0.09, g) * (i > 0.62)); f, _, j = worley(P * (0.6, 1.4, 1.4), 1.6, 15); return mix(c, '#5d2a1b', 0.60 * smooth(0.13, 0.04, f + 0.06 * noise(P, 6, 2)) * (j > 0.6))


def pod(a0=0.0, a1=TAU, nv=640, flat=0.92, drop=0.0):
    keep = {}
    def fn(U, V):
        a = a0 + V * (a1 - a0); x, r = FX(U), np.maximum(FR(U), 0); P = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); r = r + skin(P, r, a) * smooth(0, 0.03, U) * smooth(0, 0.05, 1 - U); keep['a'] = a; return x, r * np.cos(a), r * np.sin(a) * flat - drop
    return surface(fn, n_(520), n_(nv), lambda U, V, P: skin_color(P, keep['a']), close_v=a1 - a0 > 6, tag='pod', gloss=0.45)


BEAK = np.array([(2.36, 0.30), (2.62, 0.37), (2.95, 0.375), (3.40, 0.36), (3.85, 0.38), (4.22, 0.46), (4.34, 0.45), (4.22, 0.40), (3.80, 0.31), (3.30, 0.27), (2.95, 0.22), (2.86, 0.10), (2.85, 0.0)])


def beak(cut=False):
    """The withered calyx tube: papery, corded, torn at the mouth."""
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(BEAK, axis=0).T))]); s /= s[-1]; X, Rr = PchipInterpolator(s, BEAK[:, 0]), PchipInterpolator(s, BEAK[:, 1]); um = float(s[6]); a0, a1 = (math.pi, TAU) if cut else (0, TAU)
    def fn(U, V):
        a = a0 + V * (a1 - a0); x, r = X(U), np.maximum(Rr(U), 0); D = np.stack([np.cos(a), np.sin(a), 0 * a], -1); lip = smooth(3.3, 4.34, x); tear = 0.34 * noise(D * 1.7, 1.0, 13) + 0.14 * noise(D * 5.0, 1.0, 5) - 0.42 * np.exp(-(((a - 4.1 + math.pi) % TAU - math.pi) / 0.16) ** 2) - 0.35 * np.exp(-(((a - 1.15 + math.pi) % TAU - math.pi) / 0.14) ** 2); x = x + lip * tear * 0.9; r = r * (1 + 0.05 * np.cos(a * 11 + 0.8 * np.sin(x * 2)) + 0.10 * noise(np.stack([x * 1.2, np.cos(a) * 1.5, np.sin(a) * 1.5], -1), 1.0, 8)); z = r * np.sin(a) * 0.9; return x, r * np.cos(a), np.minimum(z, -0.16 * smooth(2.86, 2.74, x)) if cut else z
    def col(U, V, P):
        a = a0 + V * (a1 - a0); st = noise(np.stack([P[..., 0] * 0.8, np.cos(a) * 6, np.sin(a) * 6], -1), 1.0, 3); c = mix('#c08a4c', '#8b5a30', clamp(0.45 + 1.0 * st)); c = mix(c, '#b2331d', 0.80 * smooth(3.15, 2.65, P[..., 0]) * (U < um)); c = mix(c, '#e3c08a', 0.50 * smooth(3.7, 4.3, P[..., 0]) * (U < um)); return mix(c, '#5b3a24', 0.75 * smooth(um, um + 0.12, U))
    out = [surface(fn, n_(190), n_(220), col, close_v=not cut, tag='beak', gloss=0.2)]
    if cut:
        for sg in (-1, 1):
            def wall(U, V, sg=sg): xo, ro, xi, ri = X(U * um), Rr(U * um), X(1 - U * (1 - um)), Rr(1 - U * (1 - um)); x = lerp(xo, xi, V); return x, sg * lerp(ro, ri, V), 0.006 - 0.166 * smooth(2.86, 2.74, x)
            out.append(surface(wall, 90, 20, lambda U, V, P: ramp(V, [(0, '#8b5a30'), (0.2, '#dcb67e'), (0.8, '#e6c794'), (1, '#8b6238')]) * (1 + 0.14 * noise(P, 9, 2))[..., None], tag='beak', gloss=0.1))
    return out


def base(cut=False):
    """Short stalk with dry, papery, overlapping scales. cut=True slices them with the pod."""
    us = np.linspace(0, 1, 3000); fx, fr = FX(us), np.maximum(FR(us), 0)
    def stalk(U, V): a = V * TAU; x = -4.42 + 1.62 * U; r = 0.27 + 0.02 * np.sin(U * 15) + 0.03 * noise(np.stack([x * 2, np.cos(a) * 1.4, np.sin(a) * 1.4], -1), 1.0, 6); r = r * np.sqrt(clamp(U * 40)); z = r * np.sin(a) - 0.04; stalk.lat = np.cos(a); stalk.up = np.sin(a) > 0; return x, r * np.cos(a) - 0.10 * (1 - U) ** 1.5, np.minimum(z, -0.045) if cut else z
    def stalk_c(U, V, P):
        c = mix('#c09a5e', '#8c683c', clamp(0.5 + noise(P * (1, 3, 3), 1.6, 3)))
        if cut: w = ramp(np.abs(stalk.lat), [(0, '#f0dcb0'), (0.62, '#e6cb98'), (0.80, '#c49a62'), (1, '#8c683c')]) * (1 + 0.14 * noise(np.stack([P[..., 0] * 1.2, stalk.lat * 6, 0 * U], -1), 1.0, 3))[..., None]; c = np.where(stalk.up[..., None], w, c)
        return c
    out = [surface(stalk, 130, 60, stalk_c, close_v=True, tag='stalk', gloss=0.2)]
    for k, (a0, x0, L, span, lift) in enumerate([(2.66, -3.30, 2.55, 0.72, 0.07), (0.52, -3.34, 2.40, 0.72, 0.06), (1.66, -3.62, 3.35, 0.80, 0.12)]):
        def fn(U, V, a0=a0, x0=x0, L=L, span=span, lift=lift, k=k):
            q = V * 2 - 1; t = np.clip((U - 0.20) / 0.80, 0, 1); w = np.clip(1 - t ** 2.0, 0, 1) ** 1.75 * (1 + 0.05 * np.sin(U * 19 + 2 * (q > 0) + k)); a = a0 + q * span * w + (0.10 if k == 2 else 0.05) * np.sin(U * 5.2 + k); x = x0 + U * L; r = np.maximum(np.interp(x, fx, fr, left=0), 0.285) + lift * smooth(0, 0.16, U) * (1 - 0.35 * U) + 0.10 * U ** 4 + 0.012 * np.cos(q * 24) + 0.018 * noise(np.stack([x * 1.4, q * 1.5, 0 * x + k], -1), 1.0, 4); return x, r * np.cos(a), r * np.sin(a) * 0.95
        def col(U, V, P, k=k): q = V * 2 - 1; st = 0.6 * np.cos(q * 24) + 0.6 * noise(np.stack([U * 2, q * 9, 0 * U + k], -1), 1.0, 2); c = mix('#e2a570', '#b5623a', clamp(0.42 + 0.6 * st)); c = mix(c, '#c9502c', 0.45 * smooth(0.25, 0.7, U)); c = mix(c, '#f7dfb8', 0.75 * smooth(0.78, 0.98, np.abs(q))); return mix(c, '#7d4526', 0.65 * smooth(0.88, 1.0, U))
        out.append(surface(fn, n_(130), n_(90), col, tag=f'scale{k}', gloss=0.2))
    return out[:1] if cut else out          # the scales come away with the front of the husk


# ---------------------------------------------------------------- seeds


def facets(rng, k=11, up=False):
    """Random outward planes of a rounded polyhedron: unit normals and distances."""
    N = []
    while len(N) < k:
        v = rng.normal(size=3); v /= np.linalg.norm(v)
        if up and v[2] < 0.12: continue
        if all(v @ w < 0.74 for w in N): N.append(v)
        elif rng.random() < 0.02: N.append(v)
    return np.array(N), 0.86 + 0.12 * rng.random(k)


def seed_color(P, h, ridge, wart, lit):
    """Reddish brown testa, paler on the edges and the warts. h varies the tone from seed to seed."""
    c = mix(mix('#9c4524', '#6c2a18', clamp(h * 1.1)), '#b96a34', 0.60 * (h > 0.84)); c = c * (1 + 0.16 * noise(P, 5.0, 3))[..., None]; c = mix(c, '#4a1d12', 0.55 * smooth(0.40, 0.05, wart)); c = mix(c, '#d99a62', clamp(0.45 * ridge + 0.62 * smooth(0.45, 0.95, wart))); return mix(c, '#451a12', 0.40 * smooth(0.55, 0.0, lit))


def warts(P): f, _, _ = worley(P, 7.6, 3, 0.7); return np.exp(-(f / 0.36) ** 2)


def loose(center, r, seed, cut=False):
    rng = np.random.default_rng(seed); N, H = facets(rng, 15); R = rot(*(rng.random(3) * 360)); st = np.array([1.0, 0.92, 0.84]); h = rng.random(); hil = R @ np.array([1.0, 0, 0])
    def rad(D): return (np.maximum(np.einsum('...j,kj->...k', D, N), 0) / H) ** 16
    def fn(U, V):
        th, ph = U * math.pi, V * TAU; D = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1); q = rad(D); s = q.sum(-1) ** (-1 / 16); w = warts(D * r * 1.0 + seed * 1.7); P = D * (s * (1 + 0.095 * (w - 0.4)))[..., None] * r; fn.w = w; fn.e = 1 - q.max(-1) / q.sum(-1); fn.D = D; P = P * (1, 1, 0.9)
        if cut: P[..., 2] = np.minimum(P[..., 2], 0.0)
        return P[..., 0] + center[0], P[..., 1] + center[1], P[..., 2] + center[2]
    def col(U, V, P):
        c = seed_color(P + seed, h, smooth(0.15, 0.5, fn.e), fn.w, fn.D @ LIGHT); tip = smooth(0.90, 0.97, fn.D @ hil); c = mix(c, '#e6cfa0', 0.85 * tip); g = smooth(0.975, 0.992, fn.D @ HALF); return mix(c, '#f7dcb6', 0.45 * g * fn.w)
    out = [surface(fn, n_(74), n_(110), col, close_v=True, tag=f'seed{seed % 9}', gloss=0.35)]
    if cut:
        def face(U, V):
            a = V * TAU; D = np.stack([np.cos(a), np.sin(a), 0 * a], -1); s = rad(D).sum(-1) ** (-1 / 16) * r * 1.01; return center[0] + D[..., 0] * s * U, center[1] + D[..., 1] * s * U, center[2] + 0.012 - 0.012 * smooth(0.75, 0.95, U)
        def fcol(U, V, P): c = ramp(U + 0.03 * noise(P, 7, 2), [(0, '#fffaf0'), (0.70, '#f6ecd8'), (0.80, '#e9d4ae'), (0.84, '#7a3a20'), (1, '#8d4a28')]); x, y = (P[..., 0] - center[0]) / r, (P[..., 1] - center[1]) / r; e = np.hypot(x / 0.34, (y - 0.02) / 0.15); return mix(c, '#dcb878', 0.75 * smooth(1.15, 0.85, e))
        out.append(surface(face, n_(60), n_(120), fcol, close_v=True, tag=f'seed{seed % 9}', gloss=0.2))
    return out


def scatter():
    rng = np.random.default_rng(31); P, out = [], []
    while len(P) < 21:
        x, y = 3.15 + rng.normal() * 1.15, -3.25 + rng.normal() * 0.85; r = 0.178 + 0.030 * rng.random()
        if not (0.9 < x < 5.0 and -4.95 < y < -1.5) or (x - 0.45) * 0.839 - (y - 0.55) * 0.545 < 2.9: continue
        if all(np.hypot(x - a, y - b) > r + c + 0.10 for a, b, c in P): P.append((x, y, r))
    for k, (x, y, r) in enumerate(P): c = k in (2, 3); r *= 0.86; out += loose((x, y, (0.10 if c else r * 0.86)), r * (1.06 if c else 1), 100 + k, c)
    return out


# ---------------------------------------------------------------- the cut face


def ring(x, hi, lo, n):
    p = np.concatenate([np.stack([x, hi], -1), np.stack([x, -lo], -1)[::-1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); t = np.linspace(0, s[-1], n, endpoint=False); return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], -1)


def outline(n):
    U = np.linspace(0, 1, 1400); x, r = FX(U), np.maximum(FR(U), 0); w = smooth(0, 0.03, U) * smooth(0, 0.05, 1 - U); f = lambda s: r + skin(np.stack([x, s * r, 0 * x], -1), r, 0 * x + (0 if s > 0 else math.pi)) * w; return ring(x, f(1), f(-1), n)


def cut_pod():
    O = outline(n_(1500)); U = np.linspace(0, 1, 900); K = ring(CX(U), np.maximum(CR(U), 0), np.maximum(CR(U), 0), 2400); u = np.linspace(0, 1, n_(480))[:, None, None] ** 0.90; XY = u * O[None]; sh = XY.shape[:2]; x, y = XY[..., 0], XY[..., 1]; P = np.stack([x, y, 0 * x], -1)
    d, ix = cKDTree(O).query(XY.reshape(-1, 2)); d = d.reshape(sh); arc = ix.reshape(sh) * np.hypot(*np.diff(O, axis=0).T).mean(); q = XY + 0.035 * np.stack([noise(P, 1.9, 3), noise(P, 1.9, 8)], -1); e = cKDTree(K).query(q.reshape(-1, 2))[0].reshape(sh); cx = CX(U); o = np.argsort(cx); ri = lambda v: np.interp(v, cx[o], np.maximum(CR(U), 0)[o], left=-1, right=-1); e = e * np.where(np.abs(q[..., 1]) < ri(q[..., 0]), 1, -1); t = d / (d + np.maximum(-e, 0) + 1e-6)
    # husk: red skin, orange under it, then pale fibers
    fib = 0.7 * noise(np.stack([arc * 1.3, d * 24, 0 * d], -1), 1.0, 3) + 0.6 * noise(np.stack([arc * 2.6, d * 46, 0 * d], -1), 1.0, 12); c = mix('#f6e2bc', '#cf9a5e', clamp(0.34 + 1.15 * fib + 0.4 * noise(P, 5, 2))); c = mix(c, '#e88a4a', smooth(0.50, 0.12, t)); c = mix(c, '#fbf0dc', 0.65 * smooth(0.70, 0.95, t)); g, _, i = worley(np.stack([arc, d * 1.2, 0 * d], -1), 5.5, 6); c = mix(c, '#b9793f', 0.65 * smooth(0.24, 0.10, g) * (i > 0.45) * smooth(0.25, 0.4, t)); c = mix(c, skin_color(P, np.where(y > 0, 0.0, math.pi)), smooth(0.065, 0.040, d)); c = mix(c, '#c98a56', 0.5 * smooth(-0.035, 0.0, e)); z = 0.018 * fib - 0.045 * smooth(0.07, 0.0, d) - 0.03 * smooth(-0.05, 0.0, e)
    # pulp: white, stringy, wet, drawn out from the core toward each seed
    core = np.exp(-(y / (0.10 + 0.03 * noise(P, 2.0, 3))) ** 2) * smooth(2.35, 1.7, np.abs(x + 0.2)); str_ = noise(np.stack([(x - 0.35 * np.abs(y)) * 7, y * 1.6, 0 * x], -1), 1.0, 11); pz = -0.022 + 0.022 * fbm(P, 2.2, 3, 7) + 0.007 * str_ + 0.045 * core; pc = mix('#fbf5e9', '#e9d9c4', clamp(0.35 + 0.9 * fbm(P, 2.4, 3, 9) + 0.35 * str_)); pc = mix(pc, '#f1d9a8', 0.55 * core); pc = mix(pc, '#eab79a', 0.45 * smooth(0.22, 0.0, e))
    rng = np.random.default_rng(5); gx = np.linspace(-2.6, 2.24, 400); area = 2 * np.sum(np.maximum(ri(gx) - 0.30, 0)) * (gx[1] - gx[0]); n = int(area / 0.099); Q = []
    while len(Q) < n:
        a, b = rng.uniform(-2.35, 1.90), rng.uniform(-1.45, 1.45)
        if 0.26 < abs(b) < float(ri(a)) - 0.18: Q.append((a, b))
    Q = np.array(Q); sg = np.sign(Q[:, 1])
    for it in range(420):
        D = Q[:, None] - Q[None]; l = np.linalg.norm(D, axis=-1) + np.eye(n) * 9; Q = Q + 0.35 * (np.maximum(0.366 - l, 0) / l)[..., None].__mul__(D).sum(1); Q[:, 0] = np.clip(Q[:, 0], -2.34, 1.86); Q[:, 1] = sg * np.clip(np.abs(Q[:, 1]), 0.235, np.maximum(ri(Q[:, 0]) - 0.180, 0.235))
    l = np.linalg.norm(Q[:, None] - Q[None], axis=-1) + np.eye(n) * 9; S = [(a, b, min(max(0.53 * m, 0.158), 0.200)) for (a, b), m in zip(Q, l.min(1)) if float(ri(a)) - abs(b) > 0.13]
    top = np.full(sh, -9.0); hue, edge, wart, lit, rho, sliced = (np.zeros(sh) for _ in range(6)); tip = np.zeros(sh)
    for k, (a, b, r) in enumerate(S):
        m = (np.abs(x - a) < 0.33) & (np.abs(y - b) < 0.33) & (e > 0.0); N, H = facets(rng, 10, up=True); N = np.concatenate([N, [[0.10 * rng.normal(), 0.10 * rng.normal(), 1.0]]]); N /= np.linalg.norm(N, axis=1, keepdims=True); H = np.append(H, 0.86) * r * 1.06; th = np.linspace(0, TAU, 9, endpoint=False) + rng.random() * 0.7; side = np.stack([np.cos(th), np.sin(th), np.full(9, 0.10)], -1); N = np.concatenate([N, side]); H = np.append(H, r * (0.90 + 0.16 * rng.random(9))); dx, dy = x[m] - a, y[m] - b; zi = (H - np.outer(dx, N[:, 0]) - np.outer(dy, N[:, 1])) / N[:, 2]; so = np.sort(zi, 1); zz = -0.013 * np.log(np.exp(-np.clip(zi - so[:, :1], 0, 1) / 0.013).sum(1)) + so[:, 0]; lift = -0.10 + 0.05 * rng.random(); w = warts(np.stack([dx, dy, zz], -1) + k * 1.3); zz = zz + 0.016 * (w - 0.4); is_cut = rng.random() < 0.11
        if is_cut: lift, zz = lift + 0.02, np.minimum(zz, 0.075)
        zz = zz + lift; n = N[np.argmin(zi, 1)] @ R0.T; up = zz > top[m]; idx = np.nonzero(m); ii = (idx[0][up], idx[1][up]); top[ii] = zz[up]; hue[ii] = rng.random(); edge[ii] = np.exp(-((so[:, 1] - so[:, 0]) / 0.022))[up]; wart[ii] = w[up]; lit[ii] = (n @ LIGHT)[up]; flat = np.sort(H[-9:] - dx[:, None] * side[:, 0] - dy[:, None] * side[:, 1], 1)[:, 0] / r; rho[ii] = flat[up]; sliced[ii] = is_cut; tip[ii] = (np.exp(-(((dx - r * 0.55 * np.cos(k)) ** 2 + (dy - r * 0.55 * np.sin(k)) ** 2) / (0.05 ** 2))) * (k % 3 == 0))[up]
    for k, (a, b, r) in enumerate(S):                                           # pulp clinging to the flank of about half the seeds
        if rng.random() < 0.5: w = rng.random() * TAU; px, py = a + 0.92 * r * np.cos(w), b + 0.92 * r * np.sin(w); m = (np.abs(x - px) < 0.3) & (np.abs(y - py) < 0.3); u_, v_ = (x[m] - px) * np.cos(w) + (y[m] - py) * np.sin(w), -(x[m] - px) * np.sin(w) + (y[m] - py) * np.cos(w); pz[m] += 0.12 * np.exp(-(u_ / 0.075) ** 2 - (v_ / 0.115) ** 2)
    is_seed = (top > pz) & (e > 0); near = np.exp(-np.abs(top - pz) / 0.05) * (e > 0); sc = seed_color(P, hue, edge, wart, lit); sc = sc * np.array([0.80, 0.56, 0.50]); sc = mix(sc, '#ecd6a8', 0.7 * tip); sc = mix(sc, '#d99463', 0.34 * smooth(0.86, 0.98, lit)); inner = ramp(rho, [(0, '#6c2a18'), (0.20, '#8a3f22'), (0.25, '#e2cba2'), (0.36, '#f8f0de'), (1, '#fffaf0')]); inner = mix(inner, '#dcb878', 0.7 * smooth(0.80, 0.92, rho)); sc = np.where((sliced > 0)[..., None] & (rho > 0.02)[..., None], inner, sc)
    pc = mix(pc, '#b98468', 0.45 * near * ~is_seed); hN = np.stack([np.gradient(pz, axis=1), np.gradient(pz, axis=0)], -1); gl = smooth(0.30, 0.55, noise(np.stack([x * 3, y * 5, 0 * x], -1), 1.0, 29)); pc = mix(pc, '#ffffff', 0.7 * gl * (1 - near)); c = np.where((e > 0)[..., None], np.where(is_seed[..., None], sc, pc), c); z = np.where(e > 0, np.maximum(top, pz), z)
    return mesh(np.stack([x, y, z], -1), c, tag='cut', gloss=0.45, sss=0.03)


# ---------------------------------------------------------------- leaf


def leaf():
    """Long, narrow and pointed, side veins running close to the midrib. Folded over near the tip, so the paler underside shows."""
    path = np.array([(-2.45, -4.95), (-3.02, -2.8), (-3.12, -0.5), (-2.62, 1.8), (-1.62, 3.85), (-0.25, 5.55), (1.35, 6.85)]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); L = s[-1]; cs = CubicSpline(s / L, path); W = 1.66; half = PchipInterpolator([0, 0.03, 0.10, 0.22, 0.40, 0.58, 0.74, 0.86, 0.94, 0.985, 1.0], np.array([0.10, 0.16, 0.42, 0.80, 1.0, 0.97, 0.80, 0.52, 0.25, 0.08, 0.0]) * W / 2); keep = {}; F = cs(0.665); ang = math.radians(33); l = np.array([math.cos(ang), math.sin(ang)]); nl = np.array([-l[1], l[0]]); rho = 0.24
    def fn(U, V):
        u, q = U, V * 2 - 1; C = cs(u); T = cs(u, 1); T = T / np.linalg.norm(T, axis=-1, keepdims=True); h = half(u) * (1 + 0.030 * np.sin(u * 23 + (q > 0) * 1.7) + 0.018 * np.sin(u * 51 + (q > 0) * 0.6)); y = q * h; X = C[..., 0] - T[..., 1] * y; Y = C[..., 1] + T[..., 0] * y
        ph = (u * L - np.abs(y) * 2.6) * 2.7; fr = ph - np.round(ph); v = np.exp(-(fr / 0.16) ** 2) * smooth(0.02, 0.12, np.abs(q)) * smooth(1.0, 0.92, np.abs(q)); mid = np.exp(-(y / 0.040) ** 2); f = 0.26 * np.abs(q) ** 1.2 * h + 0.12 * np.abs(q) ** 3 * np.sin(u * 17 + (q > 0) * 2.0) * h - 0.030 * v - 0.075 * np.exp(-(y / 0.10) ** 2) + 0.07 * mid
        t = (X - F[0]) * nl[0] + (Y - F[1]) * nl[1]; w = (X - F[0]) * l[0] + (Y - F[1]) * l[1]; p = clamp(t / rho, 0, math.pi); tt = np.where(t < 0, t, np.where(t < math.pi * rho, rho * np.sin(p), -(t - math.pi * rho))); zc = rho * (1 - np.cos(p)) * (1 + 0.5 * smooth(0, 1.2, t)) - 0.42 * smooth(1.4, 3.2, t); f = f * np.where(t > 0, lerp(1, 0.75, smooth(0, 0.8, t)), 1); tt = tt - np.sin(p) * f; keep.update(u=u, q=q, v=v, mid=mid, under=p > math.pi / 2)
        return F[0] + w * l[0] + tt * nl[0], F[1] + w * l[1] + tt * nl[1], np.maximum(0.22 + 0.30 * np.sin(math.pi * clamp(u * 1.3)) + zc + np.cos(p) * f, 0.03)
    def col(U, V, P):
        g = np.stack([keep['u'] * 9, keep['q'], 0 * U], -1); top = mix('#5d9440', '#37702f', clamp(0.45 + 1.1 * fbm(g, 0.8, 4, 3))); top = mix(top, '#9fb552', 0.35 * smooth(0.10, 0.45, fbm(g, 0.6, 3, 9))); top = mix(top, '#a9c878', 0.62 * keep['v']); und = mix('#a3bd7a', '#86a763', clamp(0.45 + 1.0 * fbm(g, 0.9, 3, 5))); und = mix(und, '#6d9150', 0.45 * keep['v']); c = np.where(keep['under'][..., None], und, top); c = mix(c, '#d9dc9f', 0.95 * keep['mid']); c = mix(c, '#b98d4c', 0.85 * smooth(0.955, 0.985, keep['u'] + 0.02 * noise(g, 3, 2))); c = mix(c, '#b8ae62', 0.5 * smooth(0.955, 1.0, np.abs(keep['q']))); return mix(c, '#c9b57a', 0.7 * smooth(0.05, 0.0, keep['u']))
    return [surface(fn, n_(1000), n_(150), col, tag='leaf', gloss=0.38)]


def whole(): R = R0 @ rot(0, -NOD, 0); return leaf() + scatter() + [move(m, R, (*C0, ZC)) for m in [pod()] + beak() + base()], FRAME
def section(): return leaf() + scatter() + [move(m, R0, (*C0, ZC)) for m in [cut_pod(), pod(math.pi, TAU, 220, 0.92, 0.02)] + beak(True) + base(True)], FRAME
