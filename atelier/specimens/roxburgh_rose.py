"""Rosa roxburghii Tratt., cili or chestnut rose, the single-flowered form grown for fruit. A prickly hip
crowned by its sepals, one compound leaf, one flower.
Section: the hip cut through its axis. Firm flesh around a hollow, with hairy achenes on a knob at its base."""
from atelier import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
FRAME = (-0.30, 0.06, 12.2, 1.08)
A, B = 1.52, 1.90                                    # half height and half width of the hip, cm
C, RH = (1.02, -2.28, 1.55), rot(0, 0, 84)           # +x is the crown of sepals, -x the stalk


def base(th):
    """Outline of the hip: x, r and outward normal; th = 0 at the stalk, pi at the crown."""
    def f(t): r = B * np.sin(t) ** 0.88 * (1 + 0.05 * np.cos(t)); x = -A * np.cos(t); return x - 0.16 * np.exp(-(r / 0.45) ** 2) * (t < 1.5) - 0.13 * np.exp(-(r / 0.40) ** 2) * (t > 1.6) + 0.05 * np.exp(-((r - 0.62) / 0.16) ** 2) * (t > 1.6), r
    t = np.clip(th, 1e-4, math.pi - 1e-4); x, r = f(t); x1, r1 = f(np.clip(t + 0.004, 0, math.pi - 1e-5)); x0, r0 = f(np.clip(t - 0.004, 1e-5, math.pi)); dx, dr = x1 - x0, r1 - r0; n = np.hypot(dx, dr) + 1e-9; return x, r, -dr / n, dx / n


def hull(th, a): x, r, nx, nr = base(th); Q = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); o = 0.05 * fbm(Q, 0.7, 3, 2) + 0.022 * np.cos(a * 5 + 0.4) * np.sin(th) ** 2 + 0.008 * fbm(Q, 6, 2, 5); return np.stack([x + nx * o, (r + nr * o) * np.cos(a), (r + nr * o) * np.sin(a)], -1), Q


def skin_color(Q):
    n = fbm(Q, 0.55, 4, 6); c = mix('#e9ae2e', '#df7f22', clamp(0.34 + 1.25 * n + 0.10 * Q[..., 0])); c = mix(c, '#c9561f', 0.45 * smooth(0.15, 0.6, fbm(Q, 0.7, 3, 11))); c = mix(c, '#b3ac3f', 0.55 * smooth(-0.9, -1.55, Q[..., 0] + 0.4 * n)); f, _, _ = worley(Q, 5.0, 3); return mix(c, '#b8742a', 0.35 * smooth(0.13, 0.05, f))


def hip(cut=False):
    st = {}
    def fn(U, V): a = math.pi + V * math.pi if cut else V * TAU; P, st['q'] = hull(U * math.pi, a); return P[..., 0], P[..., 1], P[..., 2]
    return surface(fn, 300, 200 if cut else 380, lambda U, V, P: skin_color(st['q']), close_v=not cut, tag='hip', gloss=0.38)


# ---------------------------------------------------------------- prickles and hairs


def cones(P, D, L, r, bend=0.0, color='#b98a3c', tip='#8a5a2c', n=(14, 10), power=1.15, blunt=0.10, tag='prickle', seed=0, **mat):
    """Many tapering spikes as one mesh: roots P, directions D, lengths L, root radius r."""
    P, D = np.asarray(P, float), np.asarray(D, float); D = D / np.linalg.norm(D, axis=1, keepdims=True); M = len(P); L = np.broadcast_to(L, (M,)); r = np.broadcast_to(r, (M,)); rng = np.random.default_rng(seed); X = np.cross(D, rng.normal(size=(M, 3))); X /= np.linalg.norm(X, axis=1, keepdims=True); Y = np.cross(D, X); t = np.linspace(0, 1, n[0]); a = np.linspace(0, TAU, n[1], endpoint=False)
    rad = ((1 - t) ** power * (1 - blunt) + blunt) * np.sqrt(clamp((1 - t) * 12)); ring = np.cos(a)[None, None, :, None] * X[:, None, None] + np.sin(a)[None, None, :, None] * Y[:, None, None]
    V = P[:, None, None] + D[:, None, None] * (L[:, None] * t)[..., None, None] + X[:, None, None] * (L[:, None] * bend * t ** 2)[..., None, None] + ring * (r[:, None] * rad)[..., None, None]; i = np.arange(M * n[0] * n[1]).reshape(M, n[0], n[1]); a0, a1 = i[:, :-1], np.roll(i, -1, 2)[:, :-1]; b0, b1 = i[:, 1:], np.roll(i, -1, 2)[:, 1:]
    col = np.broadcast_to(mix(color, tip, t[None, :, None] ** 1.2 * np.ones((M, 1, n[1]))) * (1 + 0.16 * rng.uniform(-1, 1, (M, 1, 1, 1))), V.shape); return dict(v=V.reshape(-1, 3), f=np.stack([a0, b0, b1, a1], -1).reshape(-1, 4), c=np.array(col).reshape(-1, 3), tag=tag, **{'gloss': 0.35, **mat})


def relax(gap, seed):
    """Random points on the hip pushed apart until evenly, not regularly, spaced. Returns angles th, a."""
    t = np.linspace(0.12, math.pi - 0.42, 3000); x, r, _, _ = base(t); ds = np.hypot(np.gradient(x), np.gradient(r)); ar = np.concatenate([[0], np.cumsum((r * ds)[1:])]) * TAU; n = int(ar[-1] / (gap * gap * 0.866)); rng = np.random.default_rng(seed); q, a = np.interp(rng.random(n) * ar[-1], ar, t), rng.random(n) * TAU
    put = lambda q, a: (lambda b: np.stack([b[0], b[1] * np.cos(a), b[1] * np.sin(a)], 1))(base(q)); P = put(q, a)
    for k in range(50):
        d, i = cKDTree(P).query(P, k=8); v = P[:, None] - P[i[:, 1:]]; P = P + (v / (d[:, 1:, None] + 1e-6) * np.maximum(1.12 * gap - d[:, 1:], 0)[..., None]).sum(1) * 0.22; q = np.interp(P[:, 0], x, t); a = np.arctan2(P[:, 2], P[:, 1]); P = put(q, a)
    return q, a


def prickles(cut=False):
    q, a = relax(0.52, 5); rng = np.random.default_rng(2); x, r, nx, nr = base(q); N = np.stack([nx, nr * np.cos(a), nr * np.sin(a)], 1); P = hull(q, a)[0] - N * 0.03; D = N + rng.normal(size=N.shape) * 0.13 + (0.22, 0, 0); L = 0.38 + 0.14 * rng.random(len(q)); k = P[:, 2] < 0.04 if cut else np.ones(len(q), bool); return [cones(P[k], D[k], L[k], 0.097, 0.10, '#e0a63c', '#a4602a', tag='prickle')]


# ---------------------------------------------------------------- sepals


def sepal(k, az, L=1.85, W=0.98, flare=0.34, seed=0):
    """Leafy sepal, lobed like a feather, prickly outside and felted inside."""
    wf = PchipInterpolator([0, 0.08, 0.22, 0.34, 0.41, 0.46, 0.53, 0.62, 0.67, 0.74, 0.86, 0.95, 1], [0.60, 0.76, 0.84, 1.0, 0.98, 0.58, 0.55, 0.72, 0.68, 0.34, 0.24, 0.13, 0.0])
    def place(p, q, off):
        s = p * L; x = 1.34 + s * (1 - 0.10 * p); out = 0.50 + flare * p ** 1.3 + 0.10 * np.sin(p * 5 + seed) * p + off - 0.10 * q * q * (1 - p); lat = q * W / 2 * wf(p) + 0.12 * np.sin(p * 3 + seed) * p; return np.stack([x + 0.34 * np.abs(q) ** 2 * W / 2 * wf(p), out * math.cos(az) - lat * math.sin(az), out * math.sin(az) + lat * math.cos(az)], -1)
    def fn(U, V): a = V * TAU; q = np.cos(a); fn.o = np.sin(a); P = place(U, q, 0.045 * np.sin(a) * (1 - 0.6 * U) * np.sqrt(clamp(1 - np.abs(q) ** 4)) - 0.03 * np.exp(-(q / 0.18) ** 2) * (np.sin(a) < 0)); return P[..., 0], P[..., 1], P[..., 2]
    def col(U, V, P): n = fbm(P + seed, 1.8, 4); o = mix('#9da34a', '#bd9144', clamp(0.10 + 0.75 * U + 1.0 * n)); o = mix(o, '#cfd08c', 0.55 * np.exp(-(np.cos(V * TAU) / 0.10) ** 2)); o = mix(o, '#8d6a35', 0.45 * smooth(0.88, 1.0, np.abs(np.cos(V * TAU)))); i = mix('#c8c795', '#d9c08a', clamp(0.4 + n)); return np.where((fn.o > 0)[..., None], o, i)
    rng = np.random.default_rng(k + 20); m = 9; p, q = 0.05 + 0.48 * (np.arange(m) + rng.random(m)) / m, rng.uniform(-0.70, 0.70, m); R = place(p, q, 0.03); D = np.stack([0.45 + 0 * p, np.cos(az) + 0 * p, np.sin(az) + 0 * p], 1) + rng.normal(size=(m, 3)) * 0.22
    return [surface(fn, 110, 44, col, close_v=True, tag=f'sepal{k}', gloss=0.15), cones(R, D, 0.17 + 0.09 * rng.random(m), 0.045, 0.1, '#d6b04c', '#a06a30', n=(10, 8), tag=f'sepalprickle{k}')]


SEP = [-90, -20, 52, 126, 199]
def crown(cut=False): return [m for k, a in enumerate(SEP) if not cut or math.sin(math.radians(a)) < 0.1 for m in sepal(k, math.radians(a), 1.86 + 0.16 * math.sin(k * 2.3), 0.98, 0.34 + 0.12 * (k % 2), k * 1.7)]


def styles():
    """Withered styles in the mouth of the hip."""
    rng = np.random.default_rng(9); n = 24; a, r = rng.random(n) * TAU, 0.11 * rng.random(n) ** 0.5; return [cones(np.stack([0.98 + 0.10 * rng.random(n), r * np.cos(a), np.minimum(r * np.sin(a), -0.01)], 1), np.stack([1 + 0 * a, 0.42 * np.cos(a), 0.3 * np.sin(a)], 1), 0.46 + 0.22 * rng.random(n), 0.022, 0.2, '#d2aa66', '#94623a', n=(12, 7), power=0.4, tag='styles')]


# ---------------------------------------------------------------- the cut hip

CX, CAX, CAY = 0.12, 0.90, 1.10                      # hollow: center on the axis, half height, half width


def cut_face():
    t = np.linspace(0, math.pi, 1200); x, r, _, _ = base(t); tree = cKDTree(np.concatenate([np.stack([x, r], 1), np.stack([x, -r], 1)])); st = {}
    def fn(U, V):
        s = V * 2; th = np.where(s < 1, s, 2 - s) * math.pi; rim = hull(th[0], np.where(s[0] < 1, 0.0, math.pi))[0]; x, y = CX + (rim[None, :, 0] - CX) * U, rim[None, :, 1] * U; d = tree.query(np.stack([x, y], -1))[0]; Q = np.stack([x, y, 0 * x], -1); an = np.arctan2(y, x - CX); S = np.stack([np.cos(an), np.sin(an), 0 * an], -1)
        e = np.sqrt(((x - CX) / CAX) ** 2 + (y / CAY) ** 2) * (1 + 0.035 * noise(S, 1.6, 5) + 0.012 * noise(S, 6, 7)) + 0.24 * np.exp(-(y / 0.30) ** 2) * smooth(CX - 0.45, CX - 0.85, x); mouth = clamp(1 - (y / (0.155 + 0.03 * np.sin(x * 7))) ** 2) * (x > CX); gap = np.maximum(e - 1, 0) * 1.0; k = np.where(e < 1, 1 + (1 - e), d / np.maximum(d + gap, 1e-3)); fib = np.maximum(0, noise(np.stack([an * 11, k * 0.9, 0 * k], -1), 1.0, 14) - 0.2) * smooth(0.10, 0.3, k) * smooth(1.0, 0.85, k)
        bowl = -np.maximum(CAY * 0.74 * np.sqrt(clamp(1 - np.minimum(e, 1) ** 2)) * smooth(1.0, 0.985, e), 0.15 * np.sqrt(mouth)); tx, ty = x - (CX - CAX + 0.10), y; tr = np.hypot(tx * 1.15, ty); ta = np.arctan2(ty, tx); lock = noise(np.stack([ta * 7, tr * 2.0, 0 * tr], -1), 1.0, 31) + 0.5 * noise(np.stack([ta * 19, tr * 3.0, 0 * tr], -1), 1.0, 33); wool = np.exp(-(tr / (0.74 + 0.10 * lock)) ** 4) * (e < 1); bowl = bowl + wool * (0.30 + 0.055 * lock); st.update(k=k, Q=Q, fib=fib, an=an, mouth=mouth, e=e, wool=wool, lock=lock); return x, y, -0.03 * smooth(0, 0.05, k) + 0.035 * fbm(Q, 2.2, 4, 8) + 0.03 * fib + 0.03 * np.exp(-((e - 1.05) / 0.05) ** 2) * (mouth <= 0) + bowl
    def col(U, V, P):
        k, Q, e = st['k'], st['Q'], st['e']; s = noise(np.stack([st['an'] * 13, k * 1.2, 0 * k], -1), 1.0, 4); c = ramp(np.clip(k + 0.04 * s, 0, 1), [(0, '#c46d18'), (0.05, '#d9841d'), (0.13, '#eaa62c'), (0.42, '#f0b63c'), (0.50, '#dca53c'), (0.58, '#f1be48'), (0.90, '#f5cf6c'), (1, '#f2dc9c')]) * (1 + 0.08 * s + 0.09 * fbm(Q, 1.9, 3, 9))[..., None]
        c = mix(c, '#fdeab0', clamp(1.1 * st['fib'])); w = noise(np.stack([st['an'] * 15, P[..., 2] * 2.4, 0 * k], -1), 1.0, 21); lin = mix('#ecd08c', '#faeecb', clamp(0.5 + 1.1 * w)); c = np.where(((e < 1) | (st['mouth'] > 0))[..., None], lin, c); return mix(c, mix('#e2c88f', '#fffaea', clamp(0.62 + 1.1 * st['lock'])), 0.9 * st['wool'])
    return surface(fn, 330, 900, col, close_v=True, tag='flesh', gloss=0.35)


def achenes():
    """Nutlets on the raised torus, fanned upward in three rows and nested in silky hair."""
    rng = np.random.default_rng(14); out, R, D = [], [], []; T = np.array([CX - CAX + 0.08, 0, 0]); k = 0
    for row, (n, spread, rad, z) in enumerate([(8, 88, 0.74, -0.40), (7, 80, 0.53, -0.20), (4, 62, 0.31, -0.03)]):
        for j in range(n):
            a = math.radians(-spread + 2 * spread * (j + 0.5) / n + rng.uniform(-5, 5)); u = np.array([math.cos(a), math.sin(a), 0.10 + 0.10 * rng.random()]); u /= np.linalg.norm(u); c = T + u * rad * (1 + rng.uniform(-0.07, 0.07)) + (0, 0, z); v = np.cross(u, (0.1, 0.2, 1)); v /= np.linalg.norm(v); M = np.stack([u, v, np.cross(u, v)], 1); rr = np.array([0.225, 0.132, 0.118]) * (0.90 + 0.18 * rng.random()); h = rng.random()
            def col(U, V, P, h=h): s = noise(np.stack([V * 9, U * 0.8 + h * 9, 0 * U], -1), 1.0, 5); return mix(mix('#ecd6a4', '#c9995a', clamp(0.12 + 0.6 * h + 0.9 * s)), '#fbf1d3', 0.45 * smooth(0.45, 1.0, U))
            out.append(ellipsoid(c, rr, M, col, lambda D: -0.16 * smooth(0.2, 1.0, D[..., 0]) + 0.05 * np.cos(np.arctan2(D[..., 2], D[..., 1]) * 2), 40, f'achene{k}', gloss=0.25)); k += 1
            for _ in range(2 if row == 0 else 0): R.append(c + u * rr[0] * 0.85 + rng.normal(size=3) * 0.02); D.append(u + rng.normal(size=3) * 0.30 - (0, 0, 0.45))
    return out + [cones(R, D, 0.17 + 0.10 * rng.random(len(R)), 0.014, 0.30, '#f6ebcb', '#fffaea', n=(12, 5), power=0.5, tag='flesh', gloss=0.2)]


# ---------------------------------------------------------------- twig, leaf, flower


def bark(U, V, P): f, _, h = worley(P * (1, 1.6, 1.6), 3.4, 6); return mix(mix(mix('#94804f', '#775f45', clamp(0.5 + 1.1 * fbm(P, 1.3, 4))), '#a59a5c', 0.5 * smooth(0.2, 0.6, fbm(P, 0.8, 3, 5))), '#d2bd8c', 0.7 * smooth(0.17, 0.09, f) * (h > 0.4))
NL, NH, NF = np.array([-1.75, -5.28, 0.42]), np.array([0.62, -5.12, 0.48]), np.array([3.35, -5.30, 0.42])   # nodes: leaf, hip, flower


def twig(cut=False):
    out = [tube([(-4.72, -5.86, 0.28), (-3.3, -5.62, 0.34), NL - (0.35, 0.05, 0.02), NL + (0.25, 0.0, 0.02), (-0.6, -5.02, 0.46), NH - (0.30, -0.02, 0), NH + (0.30, -0.07, 0), (2.0, -5.46, 0.46), NF - (0.32, 0.03, 0), NF + (0.28, 0.05, 0), (4.30, -4.92, 0.34)], lambda t: 0.190 - 0.045 * t + sum(0.050 * np.exp(-((t - c) / 0.011) ** 2) for c in (0.330, 0.588, 0.893)) + 0.010 * np.sin(t * 90) * np.sin(t * 31), 420, 26, bark, 'twig', gloss=0.2)]
    P, D = [], []
    for n in (NL, NH, NF):
        for sx in (-1, 1): P.append(n + (sx * 0.05 + 0.02, -0.10, 0.04)); D.append((sx * 0.62, -0.85, 0.25))
    out.append(cones(P, D, 0.50, 0.075, 0.08, '#c2a062', '#8f5f36', n=(16, 12), power=1.0, tag='thorn')); base_w = np.array(C) + RH @ np.array([-A - 0.10, 0, 0]); q = lambda p: (np.asarray(p) - C) @ RH
    pts = [(-A + 0.02, 0, 0), (-A - 0.30, 0, -0.03), tuple(q((base_w + NH) / 2 + (0.05, 0, 0.05))), tuple(q(NH + (0.0, 0.02, 0.05)))]; m = tube(pts, lambda t: 0.150 + 0.05 * np.exp(-(t / 0.12) ** 2) + 0.01 * np.sin(t * 40), 110, 26, lambda U, V, P: mix('#a3a04e', '#8d7a45', clamp(0.35 + 0.6 * U + fbm(P, 2, 3))), 'stalk', gloss=0.25); rng = np.random.default_rng(3); n = 15; t = rng.uniform(0.16, 0.9, n); a = rng.random(n) * TAU; v = m['v'].reshape(110, 26, 3)
    i, j = (t * 109).astype(int), (a / TAU * 26).astype(int) % 26; S = v[i, j]; N = S - v[i].mean(1); keep = (S[:, 2] < 0.0) if cut else np.ones(n, bool); sp = cones(S[keep], N[keep] + (0.03, 0, 0), 0.20, 0.035, 0.1, '#c9a045', '#94602a', n=(10, 8), tag='stalkprickle')
    if cut: v = m['v'].copy(); face = 0.008 + 0.9 * clamp(-A - 0.42 - v[:, 0]); top = v[:, 2] > face; off = np.abs(v[:, 1]) / 0.16; v[top, 2] = face[top]; m['v'] = v; m['c'] = np.where(top[:, None], ramp(off, [(0, '#f3e7b8'), (0.40, '#ecdda0'), (0.50, '#c9bd72'), (0.85, '#c3b463'), (1, '#979048')]), m['c'])
    return out + [move(m, RH, C), move(sp, RH, C)]


def leaflet(L, W, seed, tag):
    """Small elliptic leaflet with sharp, forward-pointing teeth."""
    pk = (0.75 / 1.37) ** 0.75 * (0.62 / 1.37) ** 0.62; G = [('#457f39', '#6fa24a'), ('#4d8740', '#7dab54'), ('#3f7636', '#659a47')][seed % 3]
    def fn(U, V):
        x, s = U, V * 2 - 1; k = np.abs(s); o = x ** 0.75 * (1 - x) ** 0.62 / pk; saw = (x * 13.5 + 0.3 * (s > 0)) % 1.0; w = W / 2 * o * (1 + 0.115 * (saw ** 1.2 - 0.5) * smooth(0.06, 0.16, x) * smooth(1.0, 0.94, x)); y = s * w; q = (x - (0.60 * k + 0.22 * k ** 2) * w / L) * 7.5 + 0.5 * (s > 0); ph = np.abs(q - np.round(q)); fade = smooth(0.03, 0.12, k); fn.v = np.exp(-(ph / 0.075) ** 2) * fade; fn.m = np.exp(-(y / (0.034 * (1 - 0.6 * x))) ** 2); fn.k = k
        z = 0.10 + 0.20 * k ** 1.1 * o + 0.018 * np.sin(ph * math.pi) * fade - 0.02 * fn.m - 0.008 * fn.v - 0.05 * x ** 2 + 0.03 * np.sin(x * 7 + seed + s) * k; return x * L, y + 0.05 * L * np.sin(x * 2.6 + seed) * x, z
    def col(U, V, P): n = fbm(P + seed * 3.1, 1.3, 4); c = mix(*G, clamp(0.38 + 1.2 * n)); c = mix(c, '#b3b659', 0.40 * smooth(0.90, 1.0, fn.k)); c = mix(c, '#a5c475', clamp(0.60 * fn.v)); return mix(c, '#d0da98', 0.9 * fn.m)
    return surface(fn, 200, 90, col, tag=tag, gloss=0.4)


def leaf():
    from scipy.interpolate import CubicSpline
    pts = np.array([tuple(NL + (0, 0.08, 0.05)), (-2.42, -4.0, 0.62), (-3.20, -2.0, 0.60), (-3.58, 0.3, 0.50), (-3.46, 2.5, 0.38), (-3.02, 4.30, 0.30)]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); cs = CubicSpline(d / d[-1], pts); out = [tube(pts, lambda t: 0.098 - 0.050 * t, 260, 16, lambda U, V, P: mix('#9aa552', '#b3c169', U), 'rachis', gloss=0.3)]; rng = np.random.default_rng(8)
    for k, t in enumerate([0.235, 0.385, 0.530, 0.670, 0.800, 0.922]):
        p, u = cs(t), cs(t, 1); a = math.degrees(math.atan2(u[1], u[0])); L = [1.45, 1.80, 1.95, 1.88, 1.62, 1.34][k]
        for sg in (-1, 1): ang = a + sg * (66 - 5 * k + (9 if sg < 0 and k > 2 else 0) + rng.uniform(-4, 4)); e = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0]); out.append(move(leaflet(L * (0.96 + 0.08 * rng.random()), L * 0.54, k * 2 + (sg > 0), f'leaflet{k}{sg}'), rot(0, 0, ang) @ rot(rng.uniform(-9, 9), rng.uniform(-3, 5), 0), p + e * 0.05 + (0, 0, 0.0)))
    u = cs(1.0, 1); a = math.degrees(math.atan2(u[1], u[0])); out.append(move(leaflet(1.72, 0.96, 5, 'leafletT'), rot(0, 0, a - 4), cs(1.0) + (0, 0, -0.02)))
    t = rng.uniform(0.10, 0.9, 13); P = cs(t); u = cs(t, 1); u /= np.linalg.norm(u, axis=1, keepdims=True); N = np.stack([-u[:, 1], u[:, 0], 0 * t], 1) * np.where(rng.random(13) > 0.5, 1, -1)[:, None]; out.append(cones(P + N * 0.05, N + (0, 0, 0.3), 0.13, 0.028, 0.1, '#c0a552', '#94602a', n=(8, 7), tag='rachisprickle'))
    for sg in (-1, 1):  # stipule: a narrow wing fused to the leaf stalk, free at its tip
        def st(U, V, sg=sg): q = cs(0.012 + 0.115 * U); u = cs(0.012 + 0.115 * U, 1); u = u / np.linalg.norm(u, axis=-1, keepdims=True); w = (0.05 + 0.10 * np.sin(clamp(U / 0.8) * math.pi / 2) * (U < 0.8) + 0.10 * np.where(U >= 0.8, 1 + (U - 0.8) * 5.5, 0)); inner = np.where(U >= 0.8, (U - 0.8) / 0.2 * w * 0.86, 0); o = inner + (w - inner) * V; return q[..., 0] - u[..., 1] * o * sg, q[..., 1] + u[..., 0] * o * sg, q[..., 2] - 0.05 * V
        out.append(surface(st, 80, 12, lambda U, V, P: mix('#93a552', '#b7b96a', V), tag=f'stipule{sg}', gloss=0.25))
    return out


def flower(at=(1.95, 3.60, 0.62), tilt=(-10, 14, 0), spin=20, size=0.92):
    out = []; R = rot(*tilt)
    for k in range(5):
        def fn(U, V, k=k):
            u, v = U ** 0.8, V * 2 - 1; ed = 2.42 * (1 - 0.105 * np.exp(-(np.abs(v + 0.05 * math.sin(k * 2.1)) / 0.25) ** 1.5) - 0.22 * np.abs(v) ** 3.0 + 0.010 * np.sin(v * 5.5 + k * 2) + 0.004 * np.sin(v * 17 + k)); w = 1.36 * np.sin(clamp(u * 1.04) ** 0.85 * math.pi / 2) ** 1.12 * (1 - 0.06 * u ** 6) + 0.05; r = u * ed; y = v * w; q = np.stack([r, y, 0 * r + k * 5], -1); a = np.arctan2(y, r + 0.6); f1 = a * 17 + 0.5 * noise(q, 0.9, 3); fn.v = np.exp(-((f1 - np.round(f1)) / 0.13) ** 2) * smooth(0.12, 0.3, u); fn.u, fn.w, fn.q = u, v, q
            z = 0.72 * smooth(0, 0.62, u) - 0.34 * smooth(0.60, 1, u) + 0.16 * v * u + 0.16 * np.abs(v) ** 1.6 * u * (1 - 0.8 * u) + 0.085 * np.sin(v * 5.2 + k * 1.9) * u ** 3 + 0.10 * noise(q, 0.75, 7) * u - 0.012 * fn.v; return r + 0.10, y, z
        def col(U, V, P, k=k): n = fbm(fn.q, 0.9, 4, 3); c = ramp(clamp(fn.u + 0.10 * n), [(0, '#f7ecc4'), (0.14, '#fbf2e6'), (0.36, '#fae3e6'), (0.72, '#f4c4d2'), (1, '#eba6bd')]); c = mix(c, '#dd84a3', 0.28 * smooth(0.55, 1.0, fn.u) * smooth(0.0, 0.5, n)); return mix(c, '#cf6f92', 0.24 * fn.v * smooth(0.2, 0.6, fn.u))
        out.append(move(surface(fn, 150, 150, col, tag=f'petal{k}', gloss=0.15, sss=0.05), R @ rot(0, 0, spin + 72 * k)))
    rng = np.random.default_rng(12); n = 74; a = np.arange(n) * 2.39996 + rng.uniform(-0.1, 0.1, n); rr = 0.42 + 0.60 * np.sqrt((np.arange(n) + 0.5) / n) + rng.uniform(-0.05, 0.05, n); h = 0.98 - 0.42 * ((rr - 0.4) / 0.6) + rng.uniform(-0.06, 0.06, n); E = np.stack([rr * np.cos(a), rr * np.sin(a), h], 1); S = np.stack([0.24 * np.cos(a), 0.24 * np.sin(a), 0.28 + 0 * a], 1); D = E - S; out.append(move(cones(S, D, np.linalg.norm(D, axis=1), 0.022, 0.05, '#f2dfa0', '#efc75c', n=(8, 6), power=0.3, blunt=0.7, tag='filament'), R))
    A0 = [ellipsoid(E[i], (0.092, 0.060, 0.052), rot(0, 0, math.degrees(a[i]) + 90 + rng.uniform(-40, 40)), '#e3a62c' if i % 3 else '#c98a24', lambda D: -0.22 * np.exp(-(D[..., 1] / 0.22) ** 2) * (D[..., 2] > 0), 14, 'anther', gloss=0.2) for i in range(n)]; off = np.cumsum([0] + [len(m['v']) for m in A0]); out.append(move(dict(v=np.concatenate([m['v'] for m in A0]), f=np.concatenate([m['f'] + o for m, o in zip(A0, off)]), c=np.concatenate([m['c'] for m in A0]), tag='anther', gloss=0.2), R))
    out.append(move(ellipsoid((0, 0, 0.42), (0.27, 0.27, 0.30), None, lambda U, V, P: mix('#c3c96c', '#e9e2a2', smooth(0.45, 0.72, P[..., 2])), lambda D: 0.12 * worley(D, 3.2, 3)[0], 60, 'style', gloss=0.25), R)); up = rot(0, 0, 0)
    for k in range(5): out.append(move(sepal_back(k), R @ rot(0, 0, spin + 36 + 72 * k)))
    out = [move(m, up, at, size) for m in out]; f = np.array(at)
    st = tube([NF + (0.02, 0.05, 0.05), (4.42, -3.6, 0.62), (4.72, -1.2, 0.58), (3.95, 1.35, 0.46), f + (0.30, -0.35, -0.12), f + (0, 0, -0.10)], lambda t: 0.135 - 0.045 * t + 0.035 * np.exp(-((t - 0.42) / 0.016) ** 2) + 0.008 * np.sin(t * 37) * np.sin(t * 11), 260, 18, lambda U, V, P: mix(mix('#8f7a4a', '#93984b', smooth(0.05, 0.45, U)), '#a7b45c', U), 'pedicel', gloss=0.3); v = st['v'].reshape(260, 18, 3); i = np.linspace(18, 168, 13).astype(int); j = rng.integers(0, 18, 13); N = v[i, j] - v[i].mean(1); N[:, 2] = np.abs(N[:, 2])
    o = v[109].mean(0); cut = lambda U, V, P: mix(mix('#93a552', '#a9b862', U), '#e0d9a4', smooth(0.90, 0.95, U)); node = [tube([o, o + (0.22, 0.24, 0.06), o + (0.34, 0.55, 0.08)], lambda t: 0.085 - 0.012 * t, 40, 16, cut, 'stub', gloss=0.25), cones([o + (0.04, -0.12, 0.05), o + (-0.04, -0.12, 0.05)], [(0.75, -0.55, 0.25), (-0.80, -0.50, 0.25)], 0.40, 0.062, 0.08, '#c2a062', '#8f5f36', n=(14, 10), power=1.0, tag='thorn2')]
    return out + node + [st, cones(v[i].mean(1) + N * 0.9, N + (0, 0.02, 0), 0.17, 0.036, 0.1, '#c0a552', '#94602a', n=(8, 8), tag='pedicelprickle')]


def sepal_back(k):
    """Green tip of a sepal behind the petals."""
    def fn(U, V): v = V * 2 - 1; w = 0.26 * (1 - U) ** 0.7 * (1 + 0.5 * np.exp(-((U - 0.62) / 0.05) ** 2)) + 0.012; return 0.2 + 2.05 * U, v * w, 0.10 + 0.30 * U - 0.30 * U ** 2 - 0.05 * v * v
    return surface(fn, 70, 20, lambda U, V, P: mix('#8fa04c', '#a9a653', U), tag=f'calyx{k}', gloss=0.2)


def place(ms): return [move(m, RH, C) for m in ms]
def whole(): return twig() + leaf() + flower() + place([hip()] + prickles() + crown() + styles()), FRAME
def section(): return twig(True) + leaf() + flower() + place([hip(True), cut_face()] + achenes() + prickles(True) + crown(True) + styles()), FRAME
