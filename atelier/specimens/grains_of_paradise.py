"""Aframomum melegueta K.Schum. One ripe pod with its calyx beak and base scales, one leaf, and a scatter of the seeds.
Section: the front half lifted away, seeds in place in the white pulp. A few were sliced by the knife.
Shape, neck, husk and pulp follow field photographs of fresh pods (iNaturalist 1635514, 1635512, 13421635) and dried ones (180108691)."""
from atelier import *
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
DETAIL = float(os.environ.get('ATELIER_DETAIL', 1))   # below 1 for quick proofs
FRAME = (0.68, 0.32, 11.1, 1.14)
AZ, C0, ZC = 57, np.array([0.45, 0.55]), 1.05           # local +x runs from the base scales to the beak
R0 = rot(0, 0, AZ)
LIGHT = np.array([-0.9, 0.95, 1.25]); LIGHT /= np.linalg.norm(LIGHT); HALF = LIGHT + (0, 0, 1); HALF /= np.linalg.norm(HALF)
n_ = lambda k: max(8, int(k * DETAIL))


def spline(pts):
    p = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s /= s[-1]; return PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1])


PROF = [(-2.95, 0), (-2.92, 0.30), (-2.72, 0.78), (-2.2, 1.30), (-1.4, 1.68), (-0.5, 1.80), (0.4, 1.68), (1.2, 1.36), (1.85, 0.99), (2.4, 0.70), (2.85, 0.52), (3.25, 0.425), (3.65, 0.385), (4.0, 0.40), (4.30, 0.46)]
FX, FR = spline(PROF)                                   # outside of the pod, base to mouth, in one piece: the red neck runs on into the withered calyx
TUBE, MOUTH = [(4.33, 0.45), (4.22, 0.38), (3.9, 0.315), (3.5, 0.285), (3.2, 0.25), (3.09, 0.14), (3.07, 0)], 3.05      # inside of the calyx tube, and where the solid neck ends
CX, CR = spline([(-2.60, 0), (-2.54, 0.34), (-2.22, 0.94), (-1.42, 1.45), (-0.5, 1.60), (0.38, 1.46), (1.12, 1.12), (1.74, 0.68), (2.14, 0.30), (2.24, 0)])


def mesh(P, C, **mat):
    nr, na = P.shape[:2]; i = np.arange(nr * na).reshape(nr, na); a, b = i[:-1], i[1:]; return dict(v=P.reshape(-1, 3), f=np.stack([a, b, np.roll(b, -1, 1), np.roll(a, -1, 1)], -1).reshape(-1, 4), c=np.array(C).reshape(-1, 3), **mat)


# ---------------------------------------------------------------- pod


def skin(P, r, a):
    """Low, uneven ribs running from base to beak, with finer cords between them. On the neck they give way to the dry cords of the calyx."""
    x = P[..., 0]; w = a + 0.10 * noise(np.stack([x * 0.5, np.cos(a) * 1.2, np.sin(a) * 1.2], -1), 1.0, 5) + 0.05 * np.sin(x * 0.9); q = w / TAU * 13; h = 0.6 + 0.8 * noise(np.stack([np.cos(np.round(q) / 13 * TAU) * 3, np.sin(np.round(q) / 13 * TAU) * 3, 0.25 * x], -1), 1.0, 9); rib = np.cos((q - np.round(q)) * math.pi) ** 2.4
    fresh = clamp(r / 1.1) ** 0.7 * (0.115 * (rib - 0.45) * h + 0.014 * np.cos(w * 39 + 1.5 * noise(P, 0.8, 3)) + 0.055 * fbm(P, 0.7, 3, 2) + 0.006 * noise(P, 9.0, 4)); dry = r * (0.05 * np.cos(a * 11 + 0.8 * np.sin(x * 2)) + 0.10 * noise(np.stack([x * 1.2, np.cos(a) * 1.5, np.sin(a) * 1.5], -1), 1.0, 8)); return lerp(fresh, dry, neck(x)) + 0.020 * np.exp(-((x - 3.0) / 0.07) ** 2)


def neck(x): return smooth(2.75, 3.30, x)


def lean(x, y, z):
    """The neck curves up toward the reader, so the mouth of the calyx shows. The outline on the paper does not move."""
    u = np.maximum(x - 2.75, 0); th = np.arctan(0.46 * u); return x - z * np.sin(th), y, z * np.cos(th) + 0.23 * u * u


def torn(x, a):
    """The papery mouth is split and frayed."""
    D = np.stack([np.cos(a), np.sin(a), 0 * a], -1); cleft = lambda c, w: np.exp(-(((a - c + math.pi) % TAU - math.pi) / w) ** 2); return x + 0.9 * smooth(3.35, 4.30, x) * (0.34 * noise(D * 1.7, 1.0, 13) + 0.14 * noise(D * 5.0, 1.0, 5) - 0.42 * cleft(4.1, 0.16) - 0.35 * cleft(1.15, 0.14))


def skin_color(P, a):
    x = P[..., 0]; n = fbm(P, 0.75, 4, 11); w = a + 0.05 * np.sin(x * 0.9); c = mix('#d8401c', '#b2241a', clamp(0.45 + 1.5 * n)); c = mix(c, '#ee8a2c', 0.75 * smooth(-0.9, -2.9, x + 0.9 * n)); c = mix(c, '#e8662a', 0.50 * smooth(0.05, 0.40, fbm(P, 1.1, 3, 23))); c = mix(c, '#9c2320', 0.62 * smooth(1.7, 2.9, x + 0.5 * n))
    st = noise(np.stack([x * 0.7, np.cos(w) * 7, np.sin(w) * 7], -1), 1.0, 7); c = mix(c, '#f0a052', 0.30 * smooth(0.20, 0.55, st)); c = mix(c, '#7f1a18', 0.34 * smooth(0.18, 0.5, -st)); g, _, i = worley(P * (0.7, 1, 1), 4.2, 5); c = mix(c, '#f3b06c', 0.45 * smooth(0.20, 0.09, g) * (i > 0.62)); f, _, j = worley(P * (0.6, 1.4, 1.4), 1.6, 15); c = mix(c, '#5d2a1b', 0.60 * smooth(0.13, 0.04, f + 0.06 * noise(P, 6, 2)) * (j > 0.6))
    s = noise(np.stack([x * 0.8, np.cos(a) * 6, np.sin(a) * 6], -1), 1.0, 3); dry = mix(mix('#c08a4c', '#8b5a30', clamp(0.45 + s)), '#e6c48e', 0.60 * smooth(3.75, 4.35, x)); dry = mix(dry, '#a1452a', 0.75 * smooth(3.65, 3.05, x)); return mix(c, dry, smooth(2.85, 3.35, x + 0.30 * s))


def shell(a0=0.0, a1=TAU, nv=640, flat=0.92, drop=0.0):
    """Pod, neck and calyx tube as one surface: base to mouth, then down the inside of the tube."""
    keep = {}; tx, tr = spline(TUBE); K = 0.85
    def fn(U, V):
        a = a0 + V * (a1 - a0); q = clamp(U / K); inner = U > K; w = clamp((U - K) / (1 - K)); x, r = np.where(inner, tx(w), FX(q)), np.maximum(np.where(inner, tr(w), FR(q)), 0); P = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); r = r + skin(P, r, a) * smooth(0, 0.03, q) * smooth(0, 0.3, 1 - w); keep.update(a=a, P=P, inner=inner)
        X, Y, Z = lean(torn(x, a), r * np.cos(a), r * np.sin(a) * flat); return X, Y, Z - drop
    def col(U, V, P): c = skin_color(keep['P'], keep['a']); s = noise(np.stack([P[..., 0] * 0.8, np.cos(keep['a']) * 6, np.sin(keep['a']) * 6], -1), 1.0, 3); return np.where(keep['inner'][..., None], mix('#a87642', '#6a4327', clamp(smooth(4.2, 3.4, P[..., 0]) + 0.5 * s)), c)
    return surface(fn, n_(660), n_(nv), col, close_v=a1 - a0 > 6, tag='pod', gloss=0.45)


def base(cut=False):
    """Short stalk with dry, papery, overlapping scales. cut=True slices them with the pod: the front one is gone, the two at the sides show in profile."""
    us = np.linspace(0, 1, 3000); fx, fr = FX(us), np.maximum(FR(us), 0)
    def stalk(U, V): a = V * TAU; x = -4.42 + 1.62 * U; r = 0.27 + 0.02 * np.sin(U * 15) + 0.03 * noise(np.stack([x * 2, np.cos(a) * 1.4, np.sin(a) * 1.4], -1), 1.0, 6); r = r * np.sqrt(clamp(U * 40)); z = r * np.sin(a) - 0.04; stalk.lat = np.cos(a); stalk.up = np.sin(a) > 0; return x, r * np.cos(a) - 0.10 * (1 - U) ** 1.5, np.minimum(z, -0.045) if cut else z
    def stalk_c(U, V, P):
        c = mix('#c09a5e', '#8c683c', clamp(0.5 + noise(P * (1, 3, 3), 1.6, 3)))
        if cut: w = ramp(np.abs(stalk.lat), [(0, '#f0dcb0'), (0.62, '#e6cb98'), (0.80, '#c49a62'), (1, '#8c683c')]) * (1 + 0.14 * noise(np.stack([P[..., 0] * 1.2, stalk.lat * 6, 0 * U], -1), 1.0, 3))[..., None]; c = np.where(stalk.up[..., None], w, c)
        return c
    out = [surface(stalk, 130, 60, stalk_c, close_v=True, tag='stalk', gloss=0.2)]
    for k, (a0, x0, L, span, lift) in enumerate([(2.66, -3.30, 2.55, 0.72, 0.07), (0.52, -3.34, 2.40, 0.72, 0.06), (1.66, -3.62, 3.35, 0.80, 0.12)]):
        if cut and k == 2: continue
        side = (math.pi, 0.0, None)[k]
        def rad(U, a, q): x = x0 + U * L; return np.maximum(np.interp(x, fx, fr, left=0), 0.285) + lift * smooth(0, 0.16, U) * (1 - 0.35 * U) + 0.10 * U ** 4 + 0.012 * np.cos(q * 24) + 0.018 * noise(np.stack([x * 1.4, q * 1.5, 0 * x + k], -1), 1.0, 4)
        def turn(U, q): t = np.clip((U - 0.20) / 0.80, 0, 1); w = np.clip(1 - t ** 2.0, 0, 1) ** 1.75 * (1 + 0.05 * np.sin(U * 19 + 2 * (q > 0) + k)); return a0 + q * span * w + (0.10 if k == 2 else 0.05) * np.sin(U * 5.2 + k), w
        top = 1.0
        if cut: u = np.linspace(0, 1, 400); reach = u[(turn(u, 0 * u + 1)[0] > side) if k == 0 else (turn(u, 0 * u - 1)[0] < side)]; top = float(reach.max())          # how far up the scale reaches round the side
        def fn(U, V):
            U = U * top; q = V * 2 - 1; a, _ = turn(U, q)
            if cut: a = np.maximum(a, side) if k == 0 else np.minimum(a, side)
            r = rad(U, a, q); return x0 + U * L, r * np.cos(a), r * np.sin(a) * 0.95 - (0.02 if cut else 0)
        def col(U, V, P, k=k): q = V * 2 - 1; st = 0.6 * np.cos(q * 24) + 0.6 * noise(np.stack([U * 2, q * 9, 0 * U + k], -1), 1.0, 2); c = mix('#e2a570', '#b5623a', clamp(0.42 + 0.6 * st)); c = mix(c, '#c9502c', 0.45 * smooth(0.25, 0.7, U)); c = mix(c, '#f7dfb8', 0.75 * smooth(0.78, 0.98, np.abs(q))); return mix(c, '#7d4526', 0.65 * smooth(0.88, 1.0, U))
        out.append(surface(fn, n_(130), n_(90), col, tag=f'scale{k}', gloss=0.2))
        if cut:                             # its sliced edge
            def edge(U, V): w = U * top; r = rad(w, side, 0 * w + (side - a0) / span); return x0 + w * L, math.cos(side) * (r - 0.045 * (1 - V) * np.sqrt(clamp((1 - U) * 6))), 0 * w - 0.012
            out.append(surface(edge, n_(120), 8, '#e9cda0', tag=f'scale{k}', gloss=0.1))
    return out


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


def loose(center, r, seed, cut=False, n=(74, 110)):
    rng = np.random.default_rng(seed); N, H = facets(rng, 15); R = rot(*(rng.random(3) * 360)); st = np.array([1.0, 0.92, 0.84]); h = rng.random(); hil = R @ np.array([1.0, 0, 0])
    def rad(D): return (np.maximum(np.einsum('...j,kj->...k', D, N), 0) / H) ** 16
    def fn(U, V):
        th, ph = U * math.pi, V * TAU; D = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], -1); q = rad(D); s = q.sum(-1) ** (-1 / 16); w = warts(D * r * 1.0 + seed * 1.7); P = D * (s * (1 + 0.095 * (w - 0.4)))[..., None] * r; fn.w = w; fn.e = 1 - q.max(-1) / q.sum(-1); fn.D = D; P = P * (1, 1, 0.9)
        if cut: P[..., 2] = np.minimum(P[..., 2], 0.0)
        return P[..., 0] + center[0], P[..., 1] + center[1], P[..., 2] + center[2]
    def col(U, V, P):
        c = seed_color(P + seed, h, smooth(0.15, 0.5, fn.e), fn.w, fn.D @ LIGHT); tip = smooth(0.90, 0.97, fn.D @ hil); c = mix(c, '#e6cfa0', 0.85 * tip); g = smooth(0.975, 0.992, fn.D @ HALF); return mix(c, '#f7dcb6', 0.45 * g * fn.w)
    out = [surface(fn, n_(n[0]), n_(n[1]), col, close_v=True, tag=f'seed{seed % 9}', gloss=0.35)]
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


def side(x, sg):
    """Outer radius of the pod in the plane of the cut, on one side of the axis."""
    U = np.linspace(0, 1, 2400); fx, fr = FX(U), np.maximum(FR(U), 0); r = np.interp(x, fx, fr); a = 0 * x + (0 if sg > 0 else math.pi); return r + skin(np.stack([x, sg * r, 0 * x], -1), r, a) * smooth(0, 0.03, np.interp(x, fx, U))


def outline(n):
    """The solid part: from the base to the top of the neck, where the tube of the calyx begins."""
    U = np.linspace(0, 1, 2400); x = FX(U); x = x[x < MOUTH]; q = np.linspace(0, math.pi / 2, 24)[1:]; hi, lo = side(x, 1), side(x, -1); return ring(np.append(x, MOUTH + 0.05 * np.sin(q)), np.append(hi, hi[-1] * np.cos(q)), np.append(lo, lo[-1] * np.cos(q)), n)


def flesh(x, y, d, s, v, e):
    """Husk and neck: red skin, a pink layer under it, then pale fibers that draw together into the neck.
    d = depth under the skin, s = length along it, v = -1..1 across the pod, e = distance into the seed chamber (negative in the husk)."""
    P = np.stack([x, y, 0 * x], -1); dd = lerp(d, (1 - np.abs(v)) * 0.60, smooth(0.9, 2.3, x)); fib = 0.7 * noise(np.stack([s * 1.3, dd * 24, 1.1 * v], -1), 1.0, 3) + 0.6 * noise(np.stack([s * 2.6, dd * 46, 1.7 * v], -1), 1.0, 12)
    c = mix('#fbeeda', '#dba878', clamp(0.26 + 1.05 * fib + 0.35 * noise(P, 5, 2))); c = mix(c, '#e98a62', 0.85 * smooth(0.15, 0.055, d)); c = mix(c, '#fff4e8', 0.65 * smooth(-0.09, -0.02, e)); g, _, i = worley(np.stack([s, dd * 1.2, 0 * d], -1), 5.5, 6); c = mix(c, '#b9793f', 0.60 * smooth(0.24, 0.10, g) * (i > 0.45) * smooth(0.08, 0.12, d))
    c = mix(c, mix('#e2bd86', '#b98a52', clamp(0.4 + fib)), smooth(2.75, 3.25, x)); return mix(c, skin_color(P, np.where(y > 0, 0.0, math.pi)), smooth(0.055, 0.035, d)), fib


def chamber():
    U = np.linspace(0, 1, 900); cx, cr = CX(U), np.maximum(CR(U), 0); o = np.argsort(cx); return ring(cx, cr, cr, 2400), lambda v: np.interp(v, cx[o], cr[o], left=-1, right=-1)


def packing(ri, gap=0.385):
    """Seeds in two bands beside the central placenta, relaxed until they just fit."""
    rng = np.random.default_rng(5); gx = np.linspace(-2.6, 2.24, 400); n = int(2 * np.sum(np.maximum(ri(gx) - 0.29, 0)) * (gx[1] - gx[0]) / (0.835 * gap * gap)); Q = []
    while len(Q) < n:
        a, b = rng.uniform(-2.35, 1.90), rng.uniform(-1.45, 1.45)
        if 0.26 < abs(b) < float(ri(a)) - 0.18: Q.append((a, b))
    Q = np.array(Q); sg = np.sign(Q[:, 1])
    for it in range(420):
        D = Q[:, None] - Q[None]; l = np.linalg.norm(D, axis=-1) + np.eye(n) * 9; Q = Q + 0.35 * ((np.maximum(gap - l, 0) / l)[..., None] * D).sum(1); Q[:, 0] = np.clip(Q[:, 0], -2.34, 1.90); Q[:, 1] = sg * np.clip(np.abs(Q[:, 1]), 0.225, np.maximum(ri(Q[:, 0]) - 0.175, 0.225))
    l = np.linalg.norm(Q[:, None] - Q[None], axis=-1) + np.eye(n) * 9; return [(a, b, min(max(0.485 * m, 0.150), 0.188)) for (a, b), m in zip(Q, l.min(1)) if float(ri(a)) - abs(b) > 0.13]


def cut_pod():
    O = outline(n_(1400)); K, ri = chamber(); u = np.linspace(0, 1, n_(440))[:, None, None] ** 0.90; XY = u * O[None]; sh = XY.shape[:2]; x, y = XY[..., 0], XY[..., 1]; P = np.stack([x, y, 0 * x], -1); step = np.hypot(*np.diff(O, axis=0).T).mean()
    d, ix = cKDTree(O).query(XY.reshape(-1, 2)); d = d.reshape(sh); arc = ix.reshape(sh) * step; arc = np.minimum(arc, len(O) * step - arc); q = XY + 0.035 * np.stack([noise(P, 1.9, 3), noise(P, 1.9, 8)], -1); e = cKDTree(K).query(q.reshape(-1, 2))[0].reshape(sh); e = e * np.where(np.abs(q[..., 1]) < ri(q[..., 0]), 1, -1)
    U = np.linspace(0, 1, 2400); c, fib = flesh(x, y, d, arc, y / np.maximum(np.interp(x, FX(U), np.maximum(FR(U), 0)), 0.08), e); c = mix(c, '#c98a56', 0.45 * smooth(-0.030, 0.0, e)); z = 0.016 * fib - 0.035 * smooth(0.06, 0.0, d) - 0.03 * smooth(-0.05, 0.0, e)
    # pulp: white and cottony. Every seed has its own coat of it, so fine creases run where two coats meet
    S = packing(ri); (d1, d2), _ = (q.reshape(sh + (2,)).transpose(2, 0, 1) for q in cKDTree(np.array(S)[:, :2]).query(XY.reshape(-1, 2) + 0.03 * np.stack([noise(P, 3.0, 21), noise(P, 3.0, 23)], -1).reshape(-1, 2), k=2)); gap = d2 - d1; crease = np.exp(-gap / 0.035) * smooth(0.45, 0.25, d1)
    core = np.exp(-(y / (0.085 + 0.03 * noise(P, 2.0, 3))) ** 2) * smooth(2.30, 1.7, np.abs(x + 0.2)); cot = noise(np.stack([(x - 0.35 * np.abs(y)) * 7, y * 2.2, 0 * x], -1), 1.0, 11) + 0.7 * noise(P, 9.0, 14); pz = -0.055 + 0.075 * smooth(0, 0.17, gap) * smooth(0.40, 0.22, d1) + 0.022 * fbm(P, 2.2, 3, 7) + 0.008 * cot + 0.050 * core
    pc = mix('#fffaf0', '#eadccb', clamp(0.24 + 0.8 * fbm(P, 2.4, 3, 9) + 0.30 * cot)); pc = mix(pc, '#f3dcae', 0.60 * core); pc = mix(pc, '#c9a08c', 0.50 * crease * (1 - core)); pc = mix(pc, '#e9b79c', 0.40 * smooth(0.16, 0.0, e)); pc = mix(pc, '#ffffff', 0.75 * smooth(0.30, 0.55, noise(np.stack([x * 3, y * 5, 0 * x], -1), 1.0, 29)))
    rng = np.random.default_rng(8); seeds = []
    for k, (a, b, r) in enumerate(S):                       # some pulp clings to the flank of most seeds
        if rng.random() < 0.65: w = rng.random() * TAU; px, py = a + 0.93 * r * np.cos(w), b + 0.93 * r * np.sin(w); m = (np.abs(x - px) < 0.3) & (np.abs(y - py) < 0.3); u_, v_ = (x[m] - px) * np.cos(w) + (y[m] - py) * np.sin(w), -(x[m] - px) * np.sin(w) + (y[m] - py) * np.cos(w); pz[m] += 0.125 * np.exp(-(u_ / 0.065) ** 2 - (v_ / 0.12) ** 2)
        sliced = rng.random() < 0.11; at = R0 @ np.array([a, b, 0.0]) + (*C0, ZC + (0.050 if sliced else 0.005 + 0.035 * rng.random())); seeds += loose(at, r * (1.04 if sliced else 1.0), 300 + k, sliced, (54, 80))
    c = np.where((e > 0)[..., None], pc, c); z = np.where(e > 0, pz, z); return [move(mesh(np.stack([x, y, z], -1), c, tag='cut', gloss=0.45, sss=0.03), R0, (*C0, ZC))] + seeds


def cut_tube():
    """The two sliced walls of the calyx tube, running out of the flesh of the neck."""
    tx, tr = spline(TUBE); t = np.linspace(0, 1, 600); out = []
    for sg in (-1, 1):
        keep = {}
        def fn(U, V, sg=sg):
            x = lerp(3.0, 4.31, U); a = 0 * x + (0 if sg > 0 else math.pi); ri = np.interp(x, tx(t)[::-1], np.maximum(tr(t), 0)[::-1]); ri = ri + skin(np.stack([x, sg * ri, 0 * x], -1), ri, a) * (x > 3.09); r = lerp(side(x, sg), np.maximum(ri, 0), V); keep.update(x=x, y=sg * r, d=(side(x, sg) - r)); X, Y, Z = lean(torn(x, a), sg * r, 0 * x + 0.006); return X, Y, Z
        def col(U, V, P): x, y, d = keep['x'], keep['y'], keep['d']; return flesh(x, y, d, 7.4 + x - MOUTH, y / side(x, sg), 0 * x - 1)[0]
        out.append(surface(fn, n_(150), 26, col, tag='cut', gloss=0.2))
    return out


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


def snug(parts, guide, res=0.005):
    """Draw whatever overhangs the outline of the section back onto it, so the two views register."""
    from scipy.ndimage import binary_closing, distance_transform_edt
    V = np.concatenate([m['v'][:, :2] for m in guide]); lo = V.min(0) - 0.3; ij = ((V - lo) / res).astype(int); M = np.zeros(ij.max(0) + int(0.3 / res), bool); M[ij[:, 0], ij[:, 1]] = True; M = binary_closing(M, iterations=4); near = distance_transform_edt(~M, return_distances=False, return_indices=True); out = []
    for m in parts: m = dict(m); v = m['v'].copy(); ij = np.clip(((v[:, :2] - lo) / res).astype(int), 0, np.array(M.shape) - 1); off = ~M[ij[:, 0], ij[:, 1]]; v[off, :2] = lo + (near[:, ij[off, 0], ij[off, 1]].T + 0.5) * res; m['v'] = v; out.append(m)
    return out


def halved(): return [move(m, R0, (*C0, ZC)) for m in [shell(math.pi, TAU, 260, 0.92, 0.02)] + cut_tube() + base(True)] + cut_pod()
def whole(): return leaf() + scatter() + snug([move(m, R0, (*C0, ZC)) for m in [shell()] + base()], halved()), FRAME
def section(): return leaf() + scatter() + halved(), FRAME
