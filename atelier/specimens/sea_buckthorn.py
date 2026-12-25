"""Hippophae rhamnoides L. Fruiting twig of a female plant in autumn.
Section: the berries that face the reader are cut through the middle. Each is a fleshy cup
(hypanthium) around one glossy brown seed in a papery skin."""
from functools import lru_cache
from atelier import *

FRAME = (0.02, 0.0, 8.6, 1.16)
TWIG = [(-1.42, -4.02, 0.80), (-1.10, -3.00, 0.88), (-0.70, -1.75, 0.92), (-0.34, -0.45, 0.92), (-0.02, 0.85, 0.92), (0.40, 2.10, 0.90), (0.92, 3.18, 0.90), (1.42, 3.98, 0.94)]

# ---------------------------------------------------------------- helpers


def ink(h):
    """Wash hex that prints as the color h: inverts the pigment curve of the plate shader on ivory paper."""
    t = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; w = clamp((t / np.array([.914, .898, .847]) - .1) / 1.008) ** (1 / .66); return '#%02x%02x%02x' % tuple((w * 255 + .5).astype(int))


def pins(t, stops): return ramp(t, [(x, ink(c)) for x, c in stops])
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def spl(pts):
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; c = CubicSpline(s / s[-1], p); c.length = s[-1]; return c


def frame_at(cs, t):
    """Point, tangent, normal toward the reader, side."""
    T = unit(cs(t, 1)); N = unit(np.array([0, 0, 1.0]) - T * T[..., 2:3]); return cs(t), T, N, np.cross(T, N)


def axes(d, roll=0.0):
    """Rotation that lays local +X along d and keeps local +Z as near the reader as it can."""
    d = unit(d); y = np.cross([0, 0, 1.0], d); y = np.array([0, 1.0, 0]) if np.linalg.norm(y) < 1e-6 else unit(y); return np.stack([d, y, np.cross(d, y)], 1) @ rot(roll)


def egg(a, b, k=0.1, n=48):
    th = np.linspace(0, math.pi, n); return [(-a * math.cos(q), max(b * math.sin(q) * (1 + k * math.cos(q)), 0)) for q in th]


def stem(pts, radius, color, bump=None, nu=300, nv=44, slant=0.0, wood=None, tag='twig', **mat):
    """Woody axis. radius(t) and bump(s, a, t) in cm, color(s, a, t, P). slant opens an oblique cut at the start."""
    cs = spl(pts)
    def fn(U, V):
        t = U[:, 0]; C, T, N, B = frame_at(cs, t); a = V * TAU; r = radius(U) + (bump(U * cs.length, a, U) if bump else 0); sh = slant * np.cos(a) * np.exp(-U * cs.length / 0.18) * r / (r.max() + 1e-9)
        q = C[:, None] + (r * np.cos(a))[..., None] * N[:, None] + (r * np.sin(a))[..., None] * B[:, None] + sh[..., None] * T[:, None]; return q[..., 0], q[..., 1], q[..., 2]
    out = [surface(fn, nu, nv, lambda U, V, P: color(U * cs.length, V * TAU, U, P), close_v=True, tag=tag, **mat)]
    if wood:
        C, T, N, B = [q[0] for q in frame_at(cs, np.array([0.0]))]; r0 = float(radius(np.zeros(1))[0])
        def cap(U, V):
            a = V * TAU; r = r0 * U; q = C + (r * np.cos(a))[..., None] * N + (r * np.sin(a))[..., None] * B + (slant * U * np.cos(a) * r0 / (r0 + 1e-9))[..., None] * T; return q[..., 0], q[..., 1], q[..., 2]
        out.append(surface(cap, 40, 60, lambda U, V, P: wood(U, V * TAU, P), close_v=True, tag=tag + '-cut', gloss=0.1))
    return out


def leaf(pts, width, prof, top, under, roll=lambda t: 0 * t, fold=0.10, wave=0.0, n=(230, 44), seed=0, tag='leaf', **mat):
    """Leaf swept along a curved midrib. prof = [(t, half width 0..1)], roll(t) in degrees turns the blade about the midrib,
    top/under(u, s, P) color the two faces. s runs -1..1 across the blade."""
    from scipy.interpolate import PchipInterpolator
    cs = spl(pts); w = PchipInterpolator(*np.array(prof).T); L = cs.length
    def fn(U, V):
        t = U[:, 0]; C, T, N, B = frame_at(cs, t); q = np.radians(roll(t))[:, None]; S = np.cos(q) * -B + np.sin(q) * N; M = np.cross(T, S); s = V * 2 - 1
        h = width / 2 * w(U) * (1 + 0.05 * noise(np.stack([U * L * 1.3, np.sign(s) * 3.0 + seed, 0 * U], -1)))
        z = fold * width * (np.abs(s) ** 1.25 - 0.55 * np.abs(s) ** 2.6) * w(U) - 0.045 * width * np.exp(-(s / 0.11) ** 2) * w(U) + wave * width * np.sin(U * L * 2.1 + seed) * s * np.abs(s) + 0.012 * noise(np.stack([U * L, s * h, 0 * U + seed], -1), 2.6)
        p = C[:, None] + (s * h)[..., None] * S[:, None] + z[..., None] * M[:, None]; fn.s = s; return p[..., 0], p[..., 1], p[..., 2]
    def col(U, V, P):
        g = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); up = smooth(-0.02, 0.02, g[..., 2] / (np.linalg.norm(g, axis=-1) + 1e-12))[..., None]; return top(U, fn.s, P) * up + under(U, fn.s, P) * (1 - up)
    return surface(fn, n[0], n[1], col, tag=tag, **mat)


GLINT = unit(unit([-0.9, 0.95, 1.25]) + np.array([0, 0, 1.0]))


def glint(m, size=9.0, soft=6.0, color='#fff4e0', amt=0.9, spare=False, lit=None):
    """Leave the paper almost bare where a polished surface faces the light, as a colorist would. lit(points) is 1 in light, 0 in shade."""
    m = dict(m); v, f = m['v'], m['f']; n = np.zeros_like(v); q = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    for k in range(4): np.add.at(n, f[:, k], q)
    n = unit(n); n = n * np.sign(((v - v.mean(0)) * n).sum(1).mean()); d = np.degrees(np.arccos(clamp(n @ GLINT, -1, 1))) + 2.2 * noise(v, 5.0); m['c'] = mix(m['c'], ink(color), amt * smooth(size + soft, size, d) * (smooth(0.03, 0.12, m['c'].mean(-1)) if spare else 1) * (lit(v) if lit else 1)); return m


# ---------------------------------------------------------------- berries


@lru_cache(None)
def layout():
    """Berries crowd the older wood. Start each on its stalk, then relax until none overlap.
    Deterministic, so both views share it. E limits how far a berry may point at the reader."""
    rng = np.random.default_rng(33); cs = spl(TWIG); A, X, H, E, S = [], [], [], [], []
    for t0, t1, n in ((0.120, 0.275, 13), (0.440, 0.705, 28)):
        for k in range(n):
            t = t0 + (t1 - t0) * (k + 0.8 * rng.random()) / n; a = (k * 2.39996 + rng.normal() * 0.35 + math.pi) % TAU - math.pi
            if abs(a) > 2.35: a = np.sign(a) * (1.0 + 1.3 * rng.random())
            C, T, N, B = [q[0] for q in frame_at(cs, np.array([t]))]; e = math.cos(a) * N + math.sin(a) * B; lean = rng.choice([1, 1, -1]) * (0.3 + 1.0 * rng.random()); g = rng.random(); hf = np.array([0.385 + 0.095 * g, 0.305 + 0.060 * g + 0.012 * rng.normal()])
            A.append(C + e * 0.15); X.append(C + e * (0.30 + hf[0]) + T * lean * 0.45); H.append(hf); E.append(0.78 if rng.random() < 0.42 else 0.12); S.append(0.08 + 0.26 * rng.random() ** 2)
    A, X, H, E, S = map(np.array, (A, X, H, E, S)); line = cs(np.linspace(0, 1, 260)); n = len(A); wall = np.concatenate([m['v'].reshape(230, 44, 3)[::8, ::14].reshape(-1, 3) for m in leaves()] + [m['v'][::40] for m in twig()[2:]]); near_ = wall[np.linalg.norm(wall[:, None] - line[None, ::20], axis=-1).min(1) < 1.7]
    for it in range(700):
        ax = unit(X - A); lim = np.where(ax[:, 2] < 0, 0.12, E); fl = np.linalg.norm(ax[:, :2], axis=1) + 1e-9; z = np.clip(ax[:, 2], -lim, lim); ax = np.stack([ax[:, 0] / fl * np.sqrt(1 - z * z), ax[:, 1] / fl * np.sqrt(1 - z * z), z], 1)
        sup = lambda d, i: np.sqrt((H[i, 0] * (d * ax[i]).sum(-1)) ** 2 + (H[i, 1] ** 2) * np.maximum(1 - (d * ax[i]).sum(-1) ** 2, 0))
        D = X[:, None] - X[None]; dist = np.linalg.norm(D, axis=-1) + np.eye(n); u = D / dist[..., None]; I, J = np.meshgrid(range(n), range(n), indexing='ij'); gap = dist - sup(u, I) - sup(u, J) - 0.002; np.fill_diagonal(gap, 1); X = X + (u * np.maximum(-gap, 0)[..., None]).sum(1) * 0.32
        d = X[:, None] - line[None]; m = np.linalg.norm(d, axis=-1); k = m.argmin(1); near = d[np.arange(n), k]; md = m.min(1)[:, None]; u = near / md; X = X + u * np.maximum(0.195 + sup(u, np.arange(n))[:, None] - md, 0) * 0.6
        d = X[:, None] - near_[None]; along = (d * ax[:, None]).sum(-1); q = np.sqrt((along / (H[:, :1] + 0.03)) ** 2 + np.maximum((d ** 2).sum(-1) - along ** 2, 0) / (H[:, 1:] + 0.03) ** 2); w = np.maximum(1 - q, 0); X = X + (unit(d) * w[..., None]).sum(1) / (w.sum(1)[:, None] + 1e-9) * w.max(1)[:, None] * H[:, 1:] * 0.5
        pull = X - A; far = np.linalg.norm(pull, axis=1, keepdims=True); X = X - pull / far * np.maximum(far - H[:, :1] - S[:, None], 0) * 0.10; X[:, 2] += np.maximum(sup(np.tile([0, 0, 1.0], (n, 1)), np.arange(n)) + 0.01 - X[:, 2], 0)
    loose = [((2.52, -2.98), 160), ((1.36, -4.02), 24), ((2.98, -3.94), 206)]
    out = [dict(x=X[i], ax=ax[i], a=H[i, 0], b=H[i, 1], at=A[i], k=i) for i in range(n)]
    for j, (p, g) in enumerate(loose): g = math.radians(g); out.append(dict(x=np.array([p[0], p[1], 0.350]), ax=np.array([math.cos(g), math.sin(g), 0.10]), a=0.46, b=0.352, at=None, k=n + j))
    for i, b in enumerate(out):  # neighbors on the page never share a tag, so every berry keeps its contour
        used = {c['tag'] for c in out[:i] if np.linalg.norm(c['x'][:2] - b['x'][:2]) < c['a'] + b['a'] + 0.05}; b['tag'] = next(q for q in range(12) if q not in used)
    for b in out:  # a highlight belongs only where nothing else stands in the light
        M = b['a'] ** 2 * np.outer(b['ax'], b['ax']) + b['b'] ** 2 * (np.eye(3) - np.outer(b['ax'], b['ax'])); e1 = unit(np.cross(GLINT, [0, 1.0, 0])); e2 = np.cross(GLINT, e1); N = np.array([GLINT] + [unit(GLINT + g * (math.cos(q) * e1 + math.sin(q) * e2)) for g in (0.12, 0.24) for q in np.arange(8) * TAU / 8])
        b['walls'] = wall; b['lit'] = sunlit(b['x'] + (N @ M) / np.sqrt(((N @ M) * N).sum(1))[:, None], b['k'], out).mean() > 0.62
    return out


def sunlit(P, k, bs):
    """1 where a ray from P toward the light clears every berry but k, every leaf and every thorn."""
    L = unit([-0.9, 0.95, 1.25]); ok = np.ones(len(P))
    for c in bs:
        if c['k'] == k: continue
        A = np.eye(3) / c['b'] ** 2 - (1 / c['b'] ** 2 - 1 / c['a'] ** 2) * np.outer(c['ax'], c['ax']); o = P - c['x']; qa = L @ A @ L; qb = o @ A @ L; qc = ((o @ A) * o).sum(1) - 1; D = qb ** 2 - qa * qc; ok[(D > 0) & (-qb + np.sqrt(np.maximum(D, 0)) > 0.02 * qa)] = 0
    near = bs[0]['walls'] if 'walls' in bs[0] else np.zeros((0, 3))
    for w in range(0, len(P), 4000): e = near[None] - P[w:w + 4000, None]; q = e @ L; ok[w:w + 4000] *= ~((q > 0.12) & (np.linalg.norm(e - q[..., None] * L, axis=-1) < 0.11)).any(1)
    return ok


def skin_color(k):
    r = np.random.default_rng(k + 90); h = r.random(); o = r.random(3) * 40
    def c(U, V, P):
        q = P + o; t = clamp(0.62 * U + 0.42 * h + 0.34 * fbm(q, 1.7, 3)); c = pins(t, [(0, '#f8c04a'), (0.30, '#f8a52c'), (0.62, '#f18a1b'), (1, '#e36a14')])
        f, _, i = worley(q, 13, 3); c = mix(c, ink('#b4571c'), 0.55 * smooth(0.24, 0.10, f) * (i > 0.62)); f, _, i = worley(q, 8.5, 9); c = mix(c, ink('#fbd58a'), 0.5 * smooth(0.22, 0.08, f) * (i > 0.70))
        c = mix(c, ink('#d9b45a'), 0.75 * smooth(0.055, 0.0, U)); return mix(c, ink('#4e3120'), smooth(0.935, 0.960, U))
    return c


def dimple(a):
    """Slight unevenness, a pucker at the tip."""
    return lambda P, ang, t: 0.010 * fbm(P + a * 31, 3.0, 2) - 0.018 * np.exp(-((t - 0.935) / 0.022) ** 2) + 0.004 * np.cos(ang * 7) * smooth(0.80, 0.93, t)


def whole_berry(b, n=112): m = move(lathe(egg(b['a'], b['b'], 0.09), n, n, skin_color(b['k']), dimple(b['a']), tag=f"berry{b['tag']}", gloss=0.72), axes(b['ax']), b['x']); return glint(m, spare=True, lit=lambda P: sunlit(P, b['k'], layout())) if b['lit'] else m


def seed(L=0.44, W=0.245, H=0.20, tag='seed'):
    """Ovoid, a little flattened, polished brown, with a pale line down one side."""
    def bump(P, a, t): return -0.012 * np.exp(-((a - 1.25) / 0.10) ** 2) * smooth(0.05, 0.2, t) * smooth(0.98, 0.8, t)
    def c(U, V, P): c = pins(clamp(0.45 + 0.6 * fbm(P + 3, 5, 3)), [(0, '#4f3120'), (0.5, '#683f26'), (1, '#845434')]); c = mix(c, ink('#b98a58'), 0.8 * np.exp(-((V * TAU - 1.25) / 0.09) ** 2)); return mix(c, ink('#c79c66'), smooth(0.07, 0.0, U))
    return lathe(egg(L / 2, W / 2, -0.13), 70, 80, c, bump, squash=(1, H / W), tag=tag, gloss=0.80)


def cut_berry(b, with_seed=True):
    """Lower half of a berry with its wet cut face: skin, juicy cup, papery seed jacket, seed."""
    a, w, k = b['a'], b['b'], b['k']; r = np.random.default_rng(k + 400); o = r.random(3) * 30; sa, sb, sx = 0.50 * a, 0.375 * w, 0.02 * r.normal() * a
    def pit(x, y): return np.sqrt(((x - sx) / sa) ** 2 + (y / sb) ** 2)
    def parts(x, y):
        P = np.stack([x, y, 0 * x], -1) + o; rho = np.sqrt((x / a) ** 2 + (y / w) ** 2); return P, pit(x, y) + 0.035 * noise(P, 7), rho, fbm(P, 3.2, 3), worley(P, 15, 5)
    def face(x, y, q, t):
        P, d, rho, m, (f, g, i) = parts(x, y); sac = smooth(0.40, 0.10, f)
        c = pins(clamp(rho + 0.16 * m), [(0, '#ffcf62'), (0.50, '#feba44'), (0.78, '#fa9f28'), (0.91, '#f28514'), (0.97, '#e0700c'), (1, '#c95b08')]); c = mix(c, ink('#ffe3a0'), 0.38 * sac * (0.35 + 0.65 * i) * smooth(0.97, 0.80, rho)); c = mix(c, ink('#ee8c1c'), 0.42 * smooth(0.10, 0.0, g - f) * smooth(0.98, 0.85, rho) * smooth(1.05, 1.3, d))
        c = mix(c, ink('#fff0cc'), 0.85 * np.exp(-((d - 1.07) / 0.055) ** 2)); return mix(c, ink('#c07a2e'), smooth(1.0, 0.92, d))
    def height(x, y, q, t):
        P, d, rho, m, (f, g, i) = parts(x, y); return (0.013 * (0.5 - f) + 0.012 * m) * smooth(1.0, 0.88, rho) * smooth(1.02, 1.25, d) - 0.026 * smooth(0.88, 1.0, rho) - (0.045 if with_seed else 0.11) * smooth(1.03, 0.72, d) + 0.010 * np.exp(-((d - 1.07) / 0.06) ** 2)
    m = half_lathe(egg(a, w, 0.09), face, height, 130, 80, skin_color(k), dimple(a), tag=f"berry{b['tag']}", face_tag=f"berry{b['tag']}", nr=140, gloss=0.66); R = axes(b['ax']); out = [move(q, R, b['x']) for q in m]
    if with_seed: out.append(glint(move(seed(1.94 * sa, 1.90 * sb, 1.5 * sb), R @ rot(20 + 50 * r.random(), 0, 0), b['x'] + R @ np.array([sx, 0, 0.022])), 4, 5, '#e2c39a', 0.7))
    return out


def stalks(bs):
    out = []
    for b in bs:
        base = b['x'] - b['ax'] * b['a'] * 0.97
        if b['at'] is None: at = base - b['ax'] * 0.17 + np.array([0.02, 0.03, -0.20]); at[2] = 0.09
        else: at = b['at']
        mid = base - b['ax'] * 0.07; out.append(tube([at, mid * 0.6 + at * 0.4, base + b['ax'] * 0.03], 0.034, 26, 10, lambda U, V, P: mix(ink('#a98d55'), ink('#c9b56c'), U), 'stalk'))
    return out


# ---------------------------------------------------------------- wood and leaves


def bark(s, a, t, P=None):
    q = np.stack([np.cos(a) * 1.5, np.sin(a) * 1.5, s * 1.1], -1); return fbm(q, 1.6, 4, 2), noise(np.stack([np.cos(a) * 3.2, np.sin(a) * 3.2, s * 0.8], -1), 1.6, 5)


def bark_color(s, a, t, P):
    f, g = bark(s, a, t); c = pins(clamp(0.52 + 0.75 * f), [(0, '#85796c'), (0.5, '#a89e90'), (1, '#cdc6b8')]); c = mix(c, ink('#6b5747'), 0.55 * smooth(0.22, 0.52, g)); L, _, i = worley(np.stack([np.cos(a) * 0.9, np.sin(a) * 0.9, s * 3.0], -1), 1.7, 6); c = mix(c, ink('#e2d8c2'), 0.75 * smooth(0.26, 0.14, L) * (i > 0.5)); return mix(c, ink('#a47b52'), 0.55 * smooth(0.72, 0.96, t))


def twig():
    kn = [0.06, 0.15, 0.23, 0.30, 0.36, 0.42, 0.50, 0.57, 0.65, 0.722, 0.765, 0.80]
    rad = lambda t: (0.178 - 0.066 * smooth(0.1, 0.85, t)) * clamp((1.0 - t) / 0.20) ** 0.80 + 0.007 + sum(0.022 * np.exp(-((t - k) / 0.010) ** 2) for k in kn)
    def relief(s, a, t): f, g = bark(s, a, t); return (0.010 * f - 0.014 * smooth(0.22, 0.52, g)) * smooth(1.0, 0.85, t)
    def wood(u, a, P): return mix(pins(clamp(u + 0.05 * np.sin(a * 9)), [(0, '#a8794c'), (0.14, '#c79d68'), (0.22, '#ecdcb4'), (0.55, '#e3cf9f'), (0.86, '#d9c08c'), (0.92, '#8e7a55'), (1, '#6b5a48')]), ink('#c3a874'), 0.35 * smooth(0.6, 1, np.cos(u * 40)))
    out = stem(TWIG, rad, bark_color, relief, 460, 56, slant=0.40, wood=wood, tag='twig', gloss=0.15)
    cs = spl(TWIG)
    for k, (t, ang, L, r) in enumerate([(0.362, 152, 2.00, 0.095), (0.728, 13, 1.80, 0.085), (0.800, 141, 1.35, 0.072), (0.052, 160, 1.15, 0.075)]):
        c = cs(t); d = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0.06]); q = np.array([-d[1], d[0], 0]); p = [c, c + d * L * 0.45 + q * 0.035, c + d * L + q * -0.05]
        out += stem(p, lambda t, r=r, L=L: r * (1 - t) ** 0.75 + 0.007 + 0.055 * np.exp(-(t * L / 0.12) ** 2), lambda s, a, t, P: mix(pins(clamp(t + 0.2 * fbm(P, 4, 3)), [(0, '#a79a8a'), (0.55, '#bda685'), (0.85, '#93694a'), (1, '#5a4030')]), ink('#e0d6c4'), 0.35 * smooth(0.1, 0.5, noise(P, 7))), None, 130, 26, tag=f'thorn{k % 2}', gloss=0.3)
    return out


LANCE = [(0, 0.10), (0.03, 0.17), (0.09, 0.46), (0.22, 0.82), (0.42, 1.0), (0.62, 0.93), (0.80, 0.66), (0.92, 0.36), (0.975, 0.17), (1, 0.02)]


def silver(k):
    """Upper face dull gray-green under a wearing coat of scales, lower face silver with a few rusty scales."""
    def top(u, s, P):
        c = pins(clamp(0.5 + 0.7 * fbm(P + k * 7, 1.4, 3) - 0.18 * np.abs(s)), [(0, '#839580'), (0.5, '#98a893'), (1, '#b2bfab')]); f, _, i = worley(P + k, 17, 4); c = mix(c, ink('#d3d9c9'), 0.40 * smooth(0.34, 0.14, f) * (i > 0.45)); c = mix(c, ink('#d0d8bd'), 0.9 * np.exp(-(s / 0.085) ** 2)); return mix(c, ink('#bf9f63'), 0.75 * smooth(0.955, 1.0, u + 0.02 * noise(P, 4)))
    def under(u, s, P):
        c = pins(clamp(0.55 + 0.6 * fbm(P + k * 7, 1.6, 3)), [(0, '#c3cabb'), (0.5, '#d5d9cd'), (1, '#e4e5da')]); f, _, i = worley(P + k, 12, 4); c = mix(c, ink('#b07c4c'), 0.7 * smooth(0.22, 0.10, f) * (i > 0.5)); return mix(c, ink('#b3a070'), 0.8 * np.exp(-(s / 0.095) ** 2))
    return top, under


def leaves():
    """(t on the twig, heading, length, width, bend in degrees, z at base, middle and tip, roll at base and tip)"""
    cs = spl(TWIG); out = []
    rows = [(0.13, 170, 2.80, 0.45, -36, 0.45, 0.60, 0.30, 8, -24), (0.25, -2, 3.45, 0.48, 46, 0.40, 0.58, 0.34, -8, 30), (0.28, 158, 3.20, 0.46, -28, 0.45, 0.66, 0.42, 158, 196), (0.395, 126, 3.35, 0.48, 36, 0.70, 0.80, 0.34, 8, 30), (0.375, 2, 3.30, 0.50, 34, 0.80, 1.00, 0.44, -12, -26),
            (0.50, 166, 3.20, 0.50, -46, 0.40, 0.64, 0.40, 10, -18), (0.55, 32, 3.85, 0.48, -30, 0.42, 0.60, 0.42, 200, 168), (0.62, 110, 3.75, 0.49, 40, 0.45, 0.62, 0.34, 10, 34), (0.665, 60, 2.75, 0.47, -52, 0.40, 0.60, 0.34, -12, -28), (0.725, 152, 2.80, 0.44, -36, 0.95, 1.10, 0.60, 10, 24),
            (0.765, 24, 1.95, 0.38, 44, 0.80, 1.00, 0.62, -8, -30), (0.835, 96, 1.65, 0.34, 34, 0.86, 1.00, 0.78, 8, 36), (0.385, -52, 3.15, 0.47, 34, 1.06, 1.66, 0.50, -12, 18)]
    for k, (t, h, L, w, bend, z0, z1, z2, r0, r1) in enumerate(rows):
        c = cs(t); u = np.linspace(0, 1, 9); g = np.radians(h + bend * (u - 0.35)); d = np.stack([np.cos(g), np.sin(g)], 1); xy = np.concatenate([[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * L / 8, axis=0)]) + c[:2]; z = np.where(u <= 0.5, z0 + (z1 - z0) * np.sin(clamp(u * 2) * math.pi / 2), z1 + (z2 - z1) * (1 - np.cos(clamp(u * 2 - 1) * math.pi / 2)))
        top, under = silver(k); out.append(leaf(np.column_stack([xy, z]), w, LANCE, top, under, lambda t, a=r0, b=r1: a + (b - a) * smooth(0.05, 1.0, t), 0.15, 0.02, seed=k * 3.7, tag=f'leaf{k % 5}', gloss=0.30))
    return out


def whole():
    bs = layout(); return [whole_berry(b) for b in bs] + leaves() + twig() + stalks(bs), FRAME


def section():
    """Every well-lit berry that faces the reader with its long axis in the plane of the page is opened, and two loose ones."""
    bs = layout(); last = bs[-1]['k']; out = []
    for b in bs:
        cut = b['k'] in (last, last - 2) if b['at'] is None else b['lit'] and b['x'][2] > 0.98 and b['ax'][2] < 0.2; out += cut_berry(b, b['k'] != last) if cut else [whole_berry(b)]
    return out + [glint(move(seed(), rot(0, 0, 32) @ rot(50, 0, 0), (3.66, -3.24, 0.105)), 4, 5, '#e2c39a', 0.7)] + leaves() + twig() + stalks(bs), FRAME
