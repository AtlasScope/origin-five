"""Pouteria lucuma (Ruiz & Pav.) Kuntze, now also Lucuma bifera Molina. One ripening fruit hanging under a
cluster of leaves at the tip of a twig, with a loose seed.
Section: the front half of the fruit lifted away. One seed is left whole in its place, its scar turned to the
axis of the fruit; the other has been lifted out and shows the smooth hollow it lay in."""
from atelier import *
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay, cKDTree

FRAME = (-0.15, 0.0, 20.4, 1.19)
R0, T0 = rot(0, 0, -83), (-0.45, -4.55, 4.62)  # stalk end up, nipple down
PROF = [(-4.90, 0), (-4.87, 0.60), (-4.64, 1.50), (-4.05, 2.62), (-2.98, 3.72), (-1.55, 4.42), (0.05, 4.62), (1.65, 4.38), (3.00, 3.69), (4.00, 2.76), (4.66, 1.80), (5.10, 1.11), (5.44, 0.74), (5.74, 0.49), (5.94, 0.25), (6.0, 0)]
FLAT = 0.68  # the near side is modeled a little flatter than life. Seen from straight above the outline is the same, and the shade keeps its color
PAPER = np.array([0.914, 0.898, 0.847])


def dye(h):
    """The wash that prints as color h on the ivory paper (inverse of the print's pigment curve)."""
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255; w = np.clip((c / PAPER - 0.10) / 1.008, 0.02, 1) ** (1 / 0.66)
    return np.where(w <= 0.04045, w / 12.92, ((w + 0.055) / 1.055) ** 2.4)


# ------------------------------------------------------------ fruit


def meridian(p):
    """Smooth profile through (x, r) points, round at both poles. Returns fn(u) -> x, r, normal_x, normal_r."""
    p = np.array(p, float); e = np.concatenate([[(p[1, 0], -p[1, 1])], p, [(p[-2, 0], -p[-2, 1])]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(e, axis=0).T))]); f = CubicSpline(s, e); a, b = s[1], s[-2]
    def at(u):
        q = f(a + (b - a) * u); d = f(a + (b - a) * u, 1); d /= np.linalg.norm(d, axis=-1, keepdims=True); return q[..., 0], np.maximum(q[..., 1], 0), -d[..., 1], d[..., 0]
    return at


MER = meridian(PROF)


def base(u, a):
    x, r, nx, nr = MER(u); c, s = np.cos(a), np.sin(a); P = np.stack(np.broadcast_arrays(x, r * c, r * s), -1); N = np.stack(np.broadcast_arrays(nx, nr * c, nr * s), -1)
    Q = P + N * (0.20 * fbm(P, 0.16, 2, 5) + 0.05 * np.cos(5 * a + 0.6) * smooth(-2.2, -4.6, x))[..., None]; Q[..., 1] += 0.24 * smooth(2.4, 6.0, P[..., 0]); return Q, N  # the nipple sits a little askew


def lenticels(P):
    f, _, i = worley(P + 0.12 * noise(P, 1.5, 3)[..., None], 4.4, 4); return np.exp(-(f / (0.12 + 0.10 * i)) ** 3) * (i > 0.10), i


def russet(P): return clamp(smooth(3.3, 5.1, P[..., 0] + 1.5 * fbm(P, 0.9, 4, 8)) + 0.9 * smooth(0.40, 0.62, fbm(P * (1, 1.5, 1.5), 0.75, 4, 12)))


def relief(P): l, _ = lenticels(P); return 0.018 * l + 0.012 * noise(P, 2.6, 2) + 0.030 * russet(P) * noise(P, 6.5, 6)


def skin_color(P):
    f = fbm(P, 0.17, 3, 3); ripe = smooth(-0.40, 0.46, f + 0.085 * P[..., 0] - 0.060 * P[..., 1] - 0.02)
    c = mix(mix(dye('#83994a'), dye('#b3a64c'), smooth(0.02, 0.52, ripe)), dye('#bd944c'), smooth(0.45, 1.0, ripe)); c = c * (1 + 0.20 * fbm(P, 0.8, 4, 7))[..., None]
    c = mix(c, dye('#6d8a37'), 0.35 * smooth(-3.0, -4.8, P[..., 0])); l, i = lenticels(P); c = mix(c, dye('#e9d98c'), l * (0.35 + 0.45 * i)); r = russet(P); return mix(c, dye('#8c5f33'), clamp(r * (0.55 + 0.7 * noise(P, 5.0, 9))))


LX, LY, _ = R0.T @ np.array([-0.69, 0.73, 0.0])


def knife(x, y): return -0.19 * (x * LX + y * LY)  # the cut, tipped a few degrees to the light so the face prints clean


def flat(z): return np.where(z > 0, z * FLAT, z)


def fruit(half=False):
    def patch(nu, nv, a0, a1):
        def fn(U, V):
            P, N = base(U, a0 + V * (a1 - a0)); fn.P = P; Q = P + N * (relief(P) * smooth(0, 0.01, U) * smooth(1, 0.99, U))[..., None]
            return Q[..., 0], Q[..., 1], np.minimum(Q[..., 2], knife(Q[..., 0], Q[..., 1]) - 0.10) if half else flat(Q[..., 2])
        return surface(fn, nu, nv, lambda U, V, P: skin_color(fn.P), tag='fruit', gloss=0.26)
    return [patch(260, 300, math.pi - 0.25, TAU + 0.25)] + ([] if half else [patch(640, 560, -0.1, math.pi + 0.1)])


def calyx(half=False):
    """Five dry, blunt, overlapping sepals that stay on the fruit as a low open cup around the stalk. They stand in
    mirror pairs about the plane of the cut, so the outline is the same before and after the knife."""
    out = []; sink = float(knife(-4.9, 0.0)) - 0.05 if half else 0.0
    for k in range(5):
        a0 = math.pi + TAU * k / 5; m = math.cos(a0)
        if half and math.sin(a0) > 0.05: continue
        def fn(U, V, a0=a0, m=m):
            w = 0.66 * np.sqrt(clamp(1 - (U * 0.985) ** 3.0)) * (0.74 + 0.30 * U) * (1 + 0.04 * np.sin(U * 9 + m * 5)); v = (V * 2 - 1) * w; r = 0.27 + (0.62 if m > -0.9 else 0.30) * U ** 0.75 + 0.05 * U ** 3; a = a0 + v / np.maximum(r, 0.42)
            up = 0.02 + (0.63 if m > -0.9 else 0.34) * U ** 1.25 - 0.26 * (v / 0.6) ** 2 * U + 0.018 * np.sin(U * 8 + m * 4); q = np.stack([-4.86 - up, r * np.cos(a), r * np.sin(a)], -1); return q[..., 0], q[..., 1], np.minimum(q[..., 2], 0.02) + sink if half else flat(q[..., 2])
        out.append(surface(fn, 60, 48, lambda U, V, P: mix(mix(dye('#c9a470'), dye('#9c734c'), clamp(0.35 + 0.8 * noise(P, 3.0, 5) + 0.35 * np.exp(-((V - 0.5) / 0.06) ** 2))), dye('#cfae78'), 0.6 * smooth(0.90, 1.0, U)), tag=f'sepal{k}', gloss=0.12))
    return out


# ------------------------------------------------------------ seeds


def seed(size=(1.72, 1.22, 1.12), roll=0.0, turn=0.0, at=(0, 0, 0), tag='seed'):
    """Glossy seed with its long axis on X. The pale scar runs along one flattened side, here +Z before the roll."""
    a, b, c = size; R = rot(0, 0, turn) @ rot(roll, 0, 0); light = np.array([-0.50, 0.53, 0.69])
    def fn(U, V):
        th, ph = U * math.pi, V * TAU; x, y, z = np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph); q = np.sign(x) * np.abs(x) ** 0.92; w = 1 - 0.13 * smooth(0.1, 1, x) + 0.03 * np.sin(3 * x)
        fl = smooth(0.52, 1.0, z); X, Y, Z = q * a + 0.10 * smooth(0.90, 1.0, x), y * b * w, (z - 0.17 * fl) * c * w; e = ((X + 0.05) / (a * 0.83)) ** 2 + (Y / (b * (0.44 + 0.07 * np.sin(X * 1.6 + 1)))) ** 2; fn.scar = smooth(1.06, 0.94, e + 0.10 * noise(np.stack([X, Y, Z], -1), 2.6, 4)) * (z > 0); fn.e = e; fn.q = np.stack([X, Y, Z], -1); Z = Z - 0.055 * fn.scar + 0.018 * fn.scar * noise(fn.q * (0.7, 2, 1), 3.0, 3) + 0.010 * noise(fn.q * (0.6, 2, 2), 3.0, 6) * (1 - fn.scar)
        P = np.stack([X, Y, Z], -1) @ R.T + np.array(at); return P[..., 0], P[..., 1], P[..., 2]
    def col(U, V, P):
        q = fn.q; n = q / np.array([a, b, c]) ** 2; n = (n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)) @ R.T; g = noise(q * (0.55, 2.4, 2.4), 1.5, 2); m = mix(dye('#96572c'), dye('#6b3519'), clamp(0.45 + 0.8 * g - 0.35 * n[..., 2])); m = mix(m, dye('#54290f'), 0.6 * np.exp(-((fn.e - 1.12) / 0.10) ** 2) * (q[..., 2] > 0))
        hi = n @ (light / np.linalg.norm(light)); wob = 0.012 * noise(q, 1.8, 9); m = mix(m, dye('#f3dcb4'), 0.80 * smooth(0.965, 0.988, hi + wob) * (1 - fn.scar)); m = mix(m, dye('#c98a52'), 0.35 * smooth(0.80, 0.96, hi) * (1 - fn.scar)); s = mix(dye('#ecdfbd'), dye('#cdb386'), clamp(0.22 + 0.55 * noise(q * (0.8, 2.6, 1), 1.9, 7) + 0.3 * smooth(0.6, 1.0, fn.e))); return mix(m, s, fn.scar)
    return surface(fn, 220, 220, col, close_v=True, tag=tag, gloss=0.62)


SEED = dict(size=(1.70, 1.22, 1.12), roll=38, turn=5, at=(0.10, 1.36, 0.10), tag='seed')
HOLLOW = dict(size=(1.66, 1.20), turn=-6, at=(-0.12, -1.40)); DEEP = 1.05


def oval(x, y, size, at, turn, **_):
    """Place in the outline of a seed: relative radius, cm outside it, and coordinates along and across."""
    t = math.radians(turn); X, Y = x - at[0], y - at[1]; X, Y = X * math.cos(t) + Y * math.sin(t), -X * math.sin(t) + Y * math.cos(t); k = np.hypot(X / size[0], Y / size[1]); return k, (k - 1) * np.minimum(np.hypot(X, Y) / np.maximum(k, 1e-3), 3.0), X, Y


# ------------------------------------------------------------ cut face


def resample(p, step):
    p = np.asarray(p, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); t = np.linspace(0, s[-1], max(int(s[-1] / step), 2) + 1); return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], -1)


def sheet(outline, height, color, step=0.05, tag='cut', **mat):
    """Thin sheet filling a closed outline (k, 2). height and color take (x, y, margin distance)."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt, map_coordinates
    o = resample(np.concatenate([outline, outline[:1]]), step * 0.8)[:-1]; lo, hi = o.min(0) - 4 * step, o.max(0) + 4 * step; px = 4 / step; im = Image.new('1', tuple(int(q) for q in np.ceil((hi - lo) * px) + 1)); ImageDraw.Draw(im).polygon([tuple(q) for q in (o - lo) * px], fill=1); M = np.array(im); D = distance_transform_edt(M) / px
    look = lambda A, q: map_coordinates(A.astype(float), [(q[:, 1] - lo[1]) * px, (q[:, 0] - lo[0]) * px], order=1); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * 0.866)); gx[1::2] += step / 2; G = np.stack([gx.ravel(), gy.ravel()], -1); G = G[look(D, G) > 0.6 * step]
    Q = np.concatenate([o, G]); f = Delaunay(Q).simplices; f = f[look(M, Q[f].mean(1)) > 0.5]; a, b, c = Q[f[:, 0]], Q[f[:, 1]], Q[f[:, 2]]; flip = ((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]) < 0; f[flip] = f[flip][:, ::-1]; d = np.concatenate([np.zeros(len(o)), look(D, G)])
    return dict(v=np.stack([Q[:, 0], Q[:, 1], height(Q[:, 0], Q[:, 1], d)], -1), f=f, c=color(Q[:, 0], Q[:, 1], d), tag=tag, **mat)


def cut_face():
    u = np.linspace(0, 1, 900)
    def side(a): P, N = base(u, np.full_like(u, a)); return (P + N * (relief(P) * smooth(0, 0.01, u) * smooth(1, 0.99, u))[..., None])[:, :2]
    rim = np.concatenate([side(0.0), side(math.pi)[::-1][1:-1]])
    AXIS = [np.array(q, float) for q in ([(-4.85, 0.0), (-3.9, 0.05), (-2.9, -0.02), (-2.0, 0.10), (-1.45, 0.42)], [(-2.9, -0.02), (-2.1, -0.32), (-1.6, -0.72)], [(-1.9, 0.02), (-0.6, -0.04), (0.8, -0.02), (2.1, 0.05), (3.4, 0.10)])]; tree = cKDTree(np.concatenate([resample(CubicSpline(np.linspace(0, 1, len(q)), q)(np.linspace(0, 1, 60)), 0.02) for q in AXIS]))
    def strands(x, y):
        """Faint vessels: a central strand from the stalk that sends a branch to each seed, and fine ones running out to the skin."""
        q = np.stack([x, y, 0 * x], -1); mid = np.exp(-((tree.query(np.stack([x, y], -1) + 0.05 * np.stack([noise(q, 1.2, 1), noise(q, 1.2, 2)], -1))[0]) / (0.055 + 0.020 * smooth(-2, -5, x))) ** 2)
        r, a = np.hypot(x * 0.84, y), np.arctan2(y, x * 0.84); w = (a * 13 + 1.5 * noise(q, 0.6, 3)) / math.pi; j = np.round(w); h = (j * 0.618) % 1; ray = np.exp(-((w - j) / 0.035) ** 2) * smooth(2.0 + h * 0.6, 2.9 + h * 0.4, r) * smooth(4.5 - h * 1.1, 3.0, r) * (0.25 + 0.5 * h); return np.maximum(ray * 0.7, 0.95 * mid * smooth(3.4, 1.2, x))
    def beds(x, y):
        q = np.stack([x, y, 0 * x], -1); rough = 0.045 * noise(q, 1.6, 8) + 0.015 * noise(q, 5.0, 3); k, b, _, _ = oval(x, y, **SEED); e, h, X, Y = oval(x, y, **HOLLOW); return k, b + rough, e + rough * 0.8, h + rough, X, Y
    def height(x, y, d):
        q = np.stack([x, y, 0 * x], -1); k, b, e, h, X, Y = beds(x, y); near = np.minimum(b, h); meal = 0.012 * noise(q, 5.5, 6) + 0.009 * noise(q, 11, 7) - 0.024 * smooth(0.36, 0.66, noise(q, 3.4, 11)) - 0.018 * smooth(0.35, 0.6, noise(q, 7.0, 12))  # dry and mealy: fine grain and small crumbled pits
        hole = np.sqrt(clamp(1 - e ** 2)) ** 1.15; attach = np.exp(-(X / 0.95) ** 2 - ((Y - 0.62 + 0.10 * X ** 2) / 0.17) ** 2)
        z = 0.05 * smooth(0, 0.25, d) + 0.045 * fbm(q, 0.30, 2, 5) + meal * smooth(-0.02, 0.10, near) + 0.05 * np.exp(-((near - 0.22) / 0.15) ** 2) - 0.012 * strands(x, y); return knife(x, y) + z - 0.70 * smooth(0.0, -0.16, b) - DEEP * hole + 0.035 * attach * noise(q, 5, 2) + 0.010 * noise(q, 2.2, 4) * (hole > 0)
    def color(x, y, d):
        q = np.stack([x, y, 0 * x], -1); k, b, e, h, X, Y = beds(x, y); near = np.minimum(b, h); c = mix(dye('#f6bf3f'), dye('#e59c2c'), clamp(0.40 + 1.2 * fbm(q, 0.33, 4, 2) + 0.32 * noise(q, 3.4, 4) + 0.22 * noise(q, 8, 5))); c = mix(c, dye('#dc9229'), 0.30 * smooth(0.36, 0.66, noise(q, 3.4, 11))); c = mix(c, dye('#f7d271'), 0.75 * smooth(0.70, 0.08, near)); c = mix(c, dye('#f9e29a'), 0.50 * strands(x, y)); c = mix(c, dye('#f4e6b4'), 0.85 * smooth(0.13, 0.05, near)); c = mix(c, dye('#a87a3c'), smooth(0.02, -0.10, b))
        inner = mix(dye('#f3dfa6'), dye('#e2bd6c'), clamp(0.30 + 0.7 * fbm(q, 1.1, 3, 6) + 0.35 * smooth(0.55, 0.0, e))); joined = smooth(0.0, 0.16, 1 - (X / 1.02) ** 2 - ((Y - 0.62 + 0.10 * X ** 2) / 0.19) ** 2 + 0.22 * noise(q, 3.2, 14)); inner = mix(inner, mix(dye('#c99a5a'), dye('#a87742'), clamp(0.4 + noise(np.stack([X * 1.2, Y * 9, 0 * X], -1), 1.0, 15))), 0.85 * joined); c = mix(c, inner, smooth(1.02, 0.96, e))  # thin pale lining, darker where the seed was joined to the fruit
        c = mix(c, dye('#dcc650'), 0.8 * smooth(0.42, 0.16, d)); c = mix(c, dye('#98994a'), smooth(0.17, 0.09, d)); return mix(c, dye('#6f6a30'), smooth(0.07, 0.03, d))
    return [sheet(rim, height, color, 0.030, 'cut', gloss=0.10), seed(**SEED)]


# ------------------------------------------------------------ twig and leaves


def lance(path, W=2.6, tag='leaf', hue=0.5, nv=13, wave=0.05, fold=0.16, seedn=0, n=(300, 130), scorch=0.0):
    """Oblanceolate leaf along a curved midrib path [(x, y, z), ...], widest beyond the middle, wedge-shaped at the base."""
    p = np.array(path, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); L = s[-1]; f = CubicSpline(s / L, p); rng = np.random.default_rng(seedn + 40); jit = rng.uniform(-0.18, 0.18, (2, 40))
    def fn(U, V):
        t = 0.02 + 0.98 * U ** 0.94; S = V * 2 - 1; m = f(t); d = f(t, 1); d = d / np.linalg.norm(d, axis=-1, keepdims=True); N = np.stack([-d[..., 1], d[..., 0], 0 * t], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); B = np.cross(d, N)
        k = clamp((t - 0.13) / 0.87); w = np.where(k < 0.60, np.sin(clamp(k / 0.60) * math.pi / 2) ** 1.35, np.cos(clamp((k - 0.60) / 0.40) * math.pi / 2) ** 0.72); w = W / 2 * w * (1 + 0.035 * np.sin(t * 17 + seedn + S * 0.8)) + 0.075; y = S * w; A = np.abs(S)
        side = (S > 0).astype(int); ph = (t - 0.10 * A - 0.055 * A ** 2.2) * nv + 0.5 * side; j = np.clip(np.round(ph).astype(int), 0, 39); dv = (ph - j - 0.6 * jit[side, j] * A * 0.5) / nv * L * 0.80; ends = smooth(0.95, 0.78, A) * smooth(0.17, 0.25, t) * smooth(0.975, 0.93, t); fn.vein = np.exp(-(dv / 0.042) ** 2) * ends; quilt = (1 - np.exp(-(dv / 0.20) ** 2)) * ends
        fn.mid = clamp(1 - np.abs(y) / (0.105 * (1 - 0.72 * t) + 0.012)); q = m + N * y[..., None]; fn.t, fn.S, fn.edge = t, S, w - np.abs(y); h = fold * np.abs(y) - 0.055 * y ** 2 + wave * np.sin(t * 9 + seedn * 1.7 + 0.9 * S) * A ** 2 * np.sign(S) * W * 0.5 + 0.075 * quilt + 0.030 * fn.vein + 0.10 * np.sqrt(fn.mid) + 0.006 * noise(q, 5.0, 3); q = q + B * h[..., None]; return q[..., 0], q[..., 1], q[..., 2]
    def col(U, V, P):
        c = mix(dye('#7da650'), dye('#58883f'), clamp(hue + 0.9 * fbm(P + seedn * 3, 0.45, 4, 5))); c = mix(c, dye('#a3c06c'), 0.62 * fn.vein); c = mix(c, dye('#a3ad58'), 0.60 * np.exp(-fn.edge / 0.05)); c = mix(c, dye('#e0e0a4'), smooth(0.0, 0.45, fn.mid)); c = mix(c, dye('#a5763f'), scorch * smooth(0.955, 0.985, fn.t + 0.02 * noise(P, 1.5, 8))); return mix(c, dye('#a08a55'), 0.7 * smooth(0.10, 0.02, fn.t))
    return surface(fn, n[0], n[1], col, tag=tag, gloss=0.32)


def rod(path, radius, color, bump=None, tag='twig', nu=240, nv=64, cut=None, slant=0.0, **mat):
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


NODE = np.array([-0.75, 2.45, 2.9])


def pedicel(half=False):
    """The stalk of the fruit. In the section the knife runs out obliquely through its base, so the vessels are seen entering the flesh."""
    top = base(np.array(0.0), np.array(0.0))[0] @ R0.T + np.array(T0); face = T0[2] + float(knife(-4.9, 0.0)); z = (face - 0.10, face - 0.16, face - 0.35) if half else (T0[2] - 0.12, T0[2] - 0.20, T0[2] - 0.60)
    m = rod([(*(top[:2] + (0.0, -0.03)), z[0]), (*(top[:2] + (-0.03, 0.60)), z[1]), (*(top[:2] + (-0.10, 1.23)), z[2]), NODE + (0.16, -0.02, 0.05)], lambda t: 0.23 + 0.07 * np.exp(-(t / 0.12) ** 2) + 0.10 * smooth(0.75, 1, t), lambda U, V, P: mix(dye('#94934f'), dye('#8b7147'), clamp(0.4 + 0.9 * noise(P, 2.2, 6))), lambda t, a: 0.02 * noise(np.stack([t * 9, np.cos(a) * 2, np.sin(a) * 2], -1), 1.0, 9), 'stalk', 220, 72, gloss=0.2)[0]
    if not half: return [m]
    v = m['v'].copy(); level = face + 0.01 + 0.75 * smooth(0.25, 1.35, v[:, 1] - top[1]); cut = smooth(0.0, 0.03, v[:, 2] - level); v[:, 2] = np.minimum(v[:, 2], level); st = noise(np.stack([v[:, 0] * 7, v[:, 1] * 0.8, 0 * cut], -1), 1.0, 4); m['v'] = v
    m['c'] = mix(m['c'], mix(dye('#e9d79c'), dye('#c9a868'), clamp(0.4 + st)), cut); f = m['f']; flat_ = (cut[f] > 0.5).all(1); return [{**m, 'f': f[~flat_]}, {**m, 'f': f[flat_], 'tag': 'cut', 'gloss': 0.1}]


def shoot(half=False):
    """Twig, stalk and the leaf cluster. Leaves are listed back to front: (heading, length, width, bend, hue, drop)."""
    out = []; scars = [(0.12, 1.1), (0.21, 2.3), (0.29, 0.6), (0.38, 1.9), (0.49, 1.0), (0.61, 2.5), (0.75, 1.4)]
    def bump(t, a): return sum(0.085 * np.exp(-((t - s) / 0.013) ** 2) * (0.25 + 0.75 * smooth(-0.3, 0.9, np.cos(a - b))) for s, b in scars) + 0.035 * noise(np.stack([t * 22, np.cos(a) * 1.6, np.sin(a) * 1.6], -1), 1.0, 4)
    def bark(U, V, P):
        a = V * TAU; c = mix(mix(dye('#b3a07a'), dye('#836e4e'), clamp(0.45 + 0.9 * fbm(P, 1.4, 4, 3))), dye('#7f8f4b'), 0.60 * smooth(0.24, 0.0, U)); g, _, i = worley(P * (1, 1, 1), 2.6, 6); c = mix(c, dye('#d8c79d'), 0.85 * np.exp(-(g / 0.13) ** 4) * (i > 0.35))  # leaf scars and corky lenticels
        return mix(c, dye('#5f4a33'), clamp(sum(np.exp(-(((U - s) / 0.011) ** 2 + ((np.cos(a - b) - 1) / 0.32) ** 2)) for s, b in scars)) * 0.85)
    out += rod([NODE + (0.10, -0.12, 0), NODE + (-1.70, 1.35, -0.10), NODE + (-3.9, 3.75, -0.45), NODE + (-6.05, 6.35, -0.95)], lambda t: 0.36 + 0.06 * t + 0.10 * np.exp(-(t / 0.05) ** 2), bark, bump, 'twig', 420, 72, '#e9dab0', 0.10, gloss=0.12)
    out += pedicel(half)
    L = [(112, 6.6, 2.10, 10, 0.72, 0.1), (61, 8.3, 2.55, -10, 0.62, 0.3), (164, 7.6, 2.35, 20, 0.50, 0.5), (88, 7.7, 2.35, 9, 0.40, 0.7), (-9, 7.9, 2.45, -22, 0.68, 0.0), (28, 8.8, 2.75, -26, 0.42, 0.6), (193, 7.5, 2.40, 24, 0.62, 0.1), (70, 3.2, 1.00, -8, 0.10, 1.0), (176, 2.9, 0.95, 10, 0.12, 0.9), (104, 2.6, 0.85, 6, 0.05, 1.1), (45, 4.6, 1.35, 10, 0.05, 1.3), (138, 3.4, 1.05, -14, 0.0, 1.5)]
    for k, (h, n, w, bend, hue, lift) in enumerate(L):
        pts = []; q = NODE + (0.12 * math.cos(math.radians(h)), 0.12 * math.sin(math.radians(h)) + 0.15, 0.10 + 0.10 * k)
        for i in range(9):
            e = i / 8; pts.append(q.copy()); a = math.radians(h + bend * (e ** 1.2)); climb = (0.42 + 0.25 * lift) * (1 - e * 2.1); q = q + n / 8 * np.array([math.cos(a), math.sin(a), 0.62 * climb])
        out.append(lance(pts, w, f'leaf{k}', hue, 14 if n > 5 else 9, 0.05, 0.20, k, (300, 130) if n > 5 else (200, 90), 0.8 * (k in (4, 6))))
    out.append(ellipsoid(NODE + (0.10, 0.42, 1.95), (0.42, 0.19, 0.19), rot(0, 0, 78), lambda U, V, P: mix(dye('#a48a52'), dye('#7d6a3c'), clamp(0.5 + 0.8 * noise(P, 4, 2))), n=40, tag='bud', gloss=0.15))
    return out


def loose_seed(): return [seed((1.62, 1.16, 1.02), 30, 212, (-7.35, -8.35, 1.08), 'loose seed')]  # on the lit side, so the scar prints pale


def whole(): return shoot() + loose_seed() + [move(m, R0, T0) for m in fruit() + calyx()], FRAME
def section(): return shoot(True) + loose_seed() + [move(m, R0, T0) for m in fruit(True) + calyx(True) + cut_face()], FRAME
