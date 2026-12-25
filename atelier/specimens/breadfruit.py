"""Artocarpus altilis (Parkinson) Fosberg. One mature fruit on its cut stalk, a single lobed leaf behind it.
Section: lengthwise through the axis. The stalk runs on inside as a club-shaped core, and each of the
many fused flowers shows as one ray from the core to its own face on the rind."""
from atelier import *
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import Delaunay, cKDTree

FRAME = (2.0, 1.25, 36.0, 1.16)
R0, T0 = rot(0, 0, -68), (-3.5, -7.0, 9.25)  # stalk points up and to the left
PROF = [(-8.55, 0), (-8.75, 0.8), (-9.02, 1.8), (-8.85, 3.1), (-7.95, 4.9), (-6.1, 6.85), (-3.6, 8.35), (-0.6, 9.02), (2.6, 8.75), (5.6, 7.35), (7.9, 5.1), (9.15, 2.6), (9.5, 0)]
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


def lumpy(P): return 0.42 * fbm(P, 0.10, 2, 4)


def base(u, a):
    x, r, nx, nr = MER(u); c, s = np.cos(a), np.sin(a); P = np.stack(np.broadcast_arrays(x, r * c, r * s), -1); N = np.stack(np.broadcast_arrays(nx, nr * c, nr * s), -1); return P + N * lumpy(P)[..., None], N


def flowers(n=1500, seed=3):
    """Centers of the faces: one per flower (a fruit has some 1500 to 2000), spread evenly over the rind by Lloyd relaxation."""
    rng = np.random.default_rng(seed); u = np.linspace(0, 1, 2000); x, r, _, _ = MER(u); w = np.cumsum(r); w /= w[-1]; m = 90000; S, _ = base(np.interp(rng.random(m), w, u), rng.random(m) * TAU); C = S[rng.choice(m, n, False)]
    for _ in range(14):
        i = cKDTree(C).query(S)[1]; k = np.maximum(np.bincount(i, minlength=n), 1); C = np.stack([np.bincount(i, S[:, j], n) / k for j in range(3)], -1)
    return C[np.argsort(C[:, 0])]


C0 = flowers()
TREE = cKDTree(C0)


def face_field(P):
    """Distance to the border between two faces, distance to the face center, face number."""
    q = P + 0.05 * np.stack([noise(P, 1.3, s) for s in (1, 2, 3)], -1); d, i = TREE.query(q, k=2); b = (d[..., 1] ** 2 - d[..., 0] ** 2) / (2 * np.linalg.norm(C0[i[..., 0]] - C0[i[..., 1]], axis=-1)); return b, d[..., 0], i[..., 0]


def relief(P, low=1):
    """Each face is a low cushion with a small point, the withered tip of one flower. low < 1 flattens the cushions but not the seams or the points."""
    b, d, i = face_field(P); h = (i * 0.61803) % 1; e = d / (d + b + 1e-6); return low * (0.15 + 0.06 * h) * (1 - e ** 2.4) - 0.045 * np.exp(-b / 0.045) + 0.075 * np.exp(-(d / 0.080) ** 2) + 0.012 * noise(P, 3.0, 5)


def rind_color(P):
    b, d, i = face_field(P); h = (i * 0.75488) % 1; f = fbm(P, 0.16, 3, 2)
    c = mix(dye('#a9b443'), dye('#c9bd4e'), smooth(-0.15, 0.45, f + 0.12 * P[..., 0] / 9)); c = mix(c, dye('#8aa03a'), smooth(0.05, 0.5, -f + 0.25 * (h - 0.5)))
    c = c * (0.88 + 0.24 * h)[..., None]; rus = smooth(0.20, 0.52, fbm(P, 0.33, 4, 9) + 0.10 * (h - 0.5)); c = mix(c, dye('#b08a4a'), 0.55 * rus)
    c = mix(c, dye('#7c8636'), 0.62 * np.exp(-(b / 0.085) ** 2)); return mix(c, dye('#5f4526'), 0.9 * np.exp(-(d / 0.085) ** 4))


FLAT = 0.52  # the near side is modeled a little flatter than life. Seen from straight above the outline is the same, and the shade keeps its color


def outlined(m, P):
    """The faces as separate pieces in alternating tags, so the border of every face prints as one fine drawn line."""
    i = face_field(P)[2].reshape(-1); n = len(C0); a, b = i[m['f'][:, 0]], i[m['f'][:, 2]]; near = [set() for _ in range(n)]
    for x, y in np.unique(np.stack([a, b], -1)[a != b], axis=0): near[x].add(y); near[y].add(x)
    c = np.zeros(n, int)
    for k in np.unique(a): c[k] = min(set(range(1, 12)) - {c[j] for j in near[k]})
    out = []
    for t in np.unique(c[a]): f = m['f'][c[a] == t]; used, inv = np.unique(f, return_inverse=True); out.append(dict(m, v=m['v'][used], f=inv.reshape(f.shape), c=m['c'][used], tag=f'face {t}'))
    return out


def surface_shell():
    """Far side of the fruit. It is never seen, it only casts the shadow."""
    def fn(U, V): P, N = base(U, math.pi + V * math.pi); Q = P + N * (relief(P) * smooth(0, 0.01, U))[..., None]; fn.P = P; return Q[..., 0], Q[..., 1], Q[..., 2]
    return surface(fn, 420, 420, lambda U, V, P: rind_color(fn.P), tag='fruit', gloss=0.30)


def rind(half=False):
    """Fine mesh where the light falls, a coarse shell underneath to cast the shadow."""
    def patch(nu, nv, a0, a1):
        def fn(U, V):
            a = a0 + V * (a1 - a0); P, N = base(U, a); fn.P = P; h = relief(P, 1 if half else lerp(1, 0.62, smooth(0.10, 0.45, N[..., 2])))
            if half: e = np.where(V < 0.5, a0, a1); h = lerp(relief(base(U, e)[0]), h, smooth(0.02, 0.3, np.minimum(a - a0, a1 - a)))  # nothing juts past the knife edge
            Q = P + N * (h * smooth(0, 0.01, U))[..., None]; z = Q[..., 2]; return Q[..., 0], Q[..., 1], z - 0.28 if half else np.where(z > 0, z * FLAT, z)
        m = surface(fn, nu, nv, lambda U, V, P: rind_color(fn.P), tag='fruit', gloss=0.30); return [m] if half else outlined(m, fn.P)
    return patch(420, 420, math.pi, TAU) if half else [surface_shell()] + patch(800, 820, -0.12, math.pi + 0.12)


def stalk(half=False):
    """The peduncle, stout and bent, cut obliquely at the top. half = split by the same knife as the fruit."""
    path = CubicSpline([0, 0.3, 0.65, 1], [(-7.9, 0.0), (-10.7, 0.12), (-14.0, -0.55), (-17.2, -2.05)]); slant = 0.115
    def frame(U): p, d = path(U), path(U, 1); d = d / np.linalg.norm(d, axis=-1, keepdims=True); return p, d
    def wide(U): return 0.72 + 0.22 * np.exp(-((U - 0.10) / 0.09) ** 2) + 0.15 * smooth(0.55, 1, U)
    def skin(U, a):
        W = U * (1 - slant * (1 + np.sin(a)) / 2); p, d = frame(W); r = wide(W) * (1 + 0.045 * noise(np.stack([W * 9, np.cos(a) * 2.2, np.sin(a) * 2.2], -1), 1.0, 2) + 0.022 * np.cos(a * 9 + W * 3)); return p[..., 0] - d[..., 1] * r * np.cos(a), p[..., 1] + d[..., 0] * r * np.cos(a), r * np.sin(a) * 0.98
    ang = lambda V: math.pi + V * math.pi if half else V * TAU
    col = lambda U, V, P: mix(mix(dye('#93a24a'), dye('#b9b169'), smooth(-0.2, 0.5, fbm(P, 0.5, 3, 6))), dye('#8a6b45'), clamp(0.8 * smooth(0.95, 1, U) + 0.6 * smooth(0.25, 0.6, fbm(P * (0.5, 1, 1), 1.6, 3, 8))))
    out = [surface(lambda U, V: skin(U, ang(V)), 200, 90 if half else 160, col, close_v=not half, tag='stalk', gloss=0.3)]; mid, _ = frame(np.array(1 - slant / 2))
    def cap(U, V):
        x, y, z = skin(0 * U + 1, ang(V)); bul = 0.05 * (1 - U ** 2) + 0.02 * noise(np.stack([x * U * 3, y * U * 3, z * U * 3], -1), 1.0, 4); return mid[0] + (x - mid[0]) * U - bul, mid[1] + (y - mid[1]) * U, z * U + bul
    out.append(surface(cap, 40, 90, lambda U, V, P: mix(mix(dye('#efe6bd'), dye('#d2b98a'), smooth(-0.1, 0.6, noise(P, 5, 3))), dye('#8f8a4a'), smooth(0.80, 0.93, U)), close_v=not half, tag='cap', gloss=0.2))
    if half:
        def face(U, V):
            W = U * (1 - slant / 2); p, d = frame(W); k = V * 2 - 1; xa, ya, _ = skin(U, np.where(k < 0, math.pi, 0.0)); m = np.abs(k); return p[..., 0] + (xa - p[..., 0]) * m, p[..., 1] + (ya - p[..., 1]) * m, 0.045 * noise(np.stack([U * 8, k * 7, 0 * U], -1), 1.0, 4) - 0.02 * smooth(0.7, 1, m)
        def fcol(U, V, P):
            k = V * 2 - 1; st = noise(np.stack([U * 6, k * 8, 0 * U], -1), 1.0, 7); c = mix(dye('#ece0b4'), dye('#cdb27a'), smooth(-0.05, 0.6, st)); k = np.abs(k); return mix(mix(c, dye('#c5cf86'), smooth(0.70, 0.84, k)), dye('#8d9c46'), smooth(0.90, 0.98, k))
        out.append(surface(face, 220, 60, fcol, tag='cut', gloss=0.15))
    return out


# ------------------------------------------------------------ cut face


def silhouette(n=2600):
    """Outline of the whole fruit from above, starting at the stalk: in every direction the farthest point of any face. The cut takes the same outline, so the two views lie exactly on top of each other."""
    r = np.zeros(n)
    for side in (0.0, math.pi):
        for c in np.array_split(np.linspace(0, 1, 2400), 8):
            U, A = np.meshgrid(c, side + np.linspace(-0.55, 0.55, 141), indexing='ij'); P, N = base(U, A); Q = P + N * (relief(P, np.where(P[..., 2] > 0, lerp(1, 0.62, smooth(0.10, 0.45, N[..., 2])), 1)) * smooth(0, 0.01, U))[..., None]; k = np.clip(((math.pi - np.arctan2(Q[..., 1], Q[..., 0])) / TAU * n).astype(int), 0, n - 1); np.maximum.at(r, k.ravel(), np.hypot(Q[..., 0], Q[..., 1]).ravel())
    u = np.linspace(0, 1, 1400); lip = []
    for side in (0.0, math.pi): P, N = base(u, np.full_like(u, side)); lip.append((P + N * (relief(P) * smooth(0, 0.01, u))[..., None])[:, :2])
    p = np.concatenate([lip[0], lip[1][::-1][1:]]); t = math.pi - np.arctan2(p[:, 1], p[:, 0]); t[0], t[-1] = 0, TAU; o = np.argsort(t); th = (np.arange(n) + 0.5) / n * TAU; cut = np.interp(th, t[o], np.hypot(*p[o].T)); r = np.where(r > 0, r, cut)
    r = gaussian_filter1d(r, 1.6, mode='wrap'); near = smooth(2.3, 1.3, np.abs(r * np.sin(th))) * (np.cos(th) > 0); r = lerp(r, cut, near); a = math.pi - th  # beside the stalk the knife opens the dimple that the near lip hides
    return np.concatenate([[[-cut[0], 0]], np.stack([r * np.cos(a), r * np.sin(a)], -1), [[-cut[-1], 0]]])


def cut_face(nq=2100, nt=230, rays=68):
    """Flesh between the core outline and the rind outline, meshed along the rays. The core is a second patch."""
    R = silhouette(); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(R, axis=0).T))]); s /= s[-1]
    q = np.linspace(0, 1, nq); rim = np.stack([np.interp(q, s, R[:, 0]), np.interp(q, s, R[:, 1])], -1)
    # core outline, same direction: down one side, around the blunt end, back up the other side
    cp = np.array([(-8.7, 0.72), (-7.2, 0.86), (-5.4, 1.22), (-3.2, 1.72), (-1.0, 2.02), (0.9, 1.95), (2.2, 1.40), (2.85, 0.70), (3.02, 0)]); cp = np.concatenate([cp, (cp * (1, -1))[::-1][1:]]); cs = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(cp, axis=0).T))]); cs /= cs[-1]
    core = CubicSpline(cs, cp)(q); core = core + (0.07 * noise(np.stack([core[:, 0], core[:, 1], 0 * q], -1), 1.1, 3))[:, None] * np.sign(core[:, 1:2]) * (0, 1)
    t = np.linspace(0, 1, nt) ** 0.92; Q, T = np.meshgrid(q, t, indexing='ij'); L = np.linalg.norm(rim - core, axis=1)[:, None]
    bow = 0.045 * L * np.sin(T * math.pi) * np.sign(0.5 - Q) * smooth(0, 0.1, np.abs(Q - 0.5)); d = (rim - core) / L; P = core[:, None] + d[:, None] * (T * L)[..., None] + np.stack([-d[:, None, 1] * bow, d[:, None, 0] * bow], -1)
    # rays: one per flower along the cut, each slit open near the core and closed toward the rind
    rng = np.random.default_rng(12); edge = (np.arange(rays) + 0.5 + rng.uniform(-0.24, 0.24, rays)) / rays; i = np.clip(np.searchsorted(edge, Q), 1, rays - 1); i = np.where(np.abs(Q - edge[i - 1]) < np.abs(Q - edge[i]), i - 1, i); wob = 0.045 * noise(np.stack([Q * rays * 0.6, T * 4, 0 * T], -1), 1.0, 6)
    h = rng.random((rays, 4)); off = (Q - edge[i]) * rays + wob; W = np.linalg.norm(np.diff(P, axis=0, append=P[-1:]), axis=-1) * nq / rays; x = off * W  # cm across the ray
    t0, t1 = 0.03 + 0.10 * h[i, 0], 0.50 + 0.34 * h[i, 1]; lens = smooth(t0, t0 + 0.12, T) * smooth(t1, t1 - 0.30, T) * (0.35 + 0.65 * h[i, 2]); w = 0.045 + 0.070 * lens; slit = np.exp(-(x / w) ** 2) * lens; seam = np.exp(-(x / 0.05) ** 2) * smooth(0.02, 0.12, T) * smooth(1.0, 0.86, T)
    cush = np.cos(clamp(off, -0.5, 0.5) * TAU) * 0.5 - 0.5; grain = noise(np.stack([Q * rays * 3, T * 5, 0 * T], -1), 1.0, 8); depth = T * L; skin = (1 - T) * L
    z = 0.10 * np.exp(-(depth / 0.8) ** 2) - 0.13 * slit - 0.030 * seam + 0.05 * (1 + cush) * smooth(1, 0.75, T) * smooth(0, 0.1, T) + 0.022 * grain + 0.05 * fbm(np.stack([P[..., 0], P[..., 1], 0 * T], -1), 0.45, 3, 3) - 0.10 * smooth(0.40, 0, skin)
    xyz = np.stack([P[..., 0], P[..., 1], 0 * T], -1); c = mix(dye('#f7f0cf'), dye('#f1e2ab'), clamp(0.45 + 0.9 * fbm(xyz, 0.28, 3, 5) - 0.35 * T)); c = mix(c, dye('#f3efc6'), 0.5 * smooth(0.7, 1, T))
    c = mix(c, dye('#d3ab62'), clamp(0.95 * slit + 0.22 * seam)); c = mix(c, dye('#e3d49a'), 0.40 * np.exp(-(depth / 0.55) ** 2))
    fl = np.exp(-(((off * W) / (0.060 + 0.03 * h[i, 3])) ** 2 + ((depth - 0.16 - 0.34 * h[i, 0]) / (0.10 + 0.07 * h[i, 1])) ** 2) ** 2) * (h[i, 3] > 0.38); c = mix(c, dye('#a27a48'), clamp(1.0 * fl)); z = z + 0.03 * fl  # shrunken, seedless ovaries
    c = mix(c, dye('#e6e49a'), smooth(0.85, 0.42, skin)); c = mix(c, dye('#b7c257'), smooth(0.44, 0.30, skin)); c = mix(c, dye('#86993a'), smooth(0.24, 0.10, skin))
    idx = np.arange(nq * nt).reshape(nq, nt); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); flesh = dict(v=np.stack([P[..., 0], P[..., 1], z], -1).reshape(-1, 3), f=F, c=c.reshape(-1, 3), tag='cut', gloss=0.22)
    # core: long fibers that run on from the stalk
    m = nq // 2 + 1; A, B = core[:m], core[::-1][:m]; k = np.linspace(0, 1, 90); G = A[:, None] * (1 - k)[None, :, None] + B[:, None] * k[None, :, None]; K = np.broadcast_to(k, G.shape[:2]); rim_k = np.minimum(K, 1 - K) * np.abs(A[:, None, 1] - B[:, None, 1]); lng = np.stack([G[..., 0] * 0.42, K * 15 + 0.35 * np.sin(G[..., 0] * 0.7), 0 * K], -1)
    f1, f2 = noise(lng, 1.0, 11), noise(lng * (2.2, 2.6, 1), 1.0, 12); dome = smooth(0, 0.7, rim_k); zc = 0.06 + 0.20 * dome + 0.10 * f1 + 0.05 * f2; cc = mix(dye('#f6eed4'), dye('#dcc899'), clamp(0.30 + 0.75 * f1 + 0.4 * f2)); cc = mix(cc, dye('#e3d49a'), 0.40 * np.exp(-(rim_k / 0.35) ** 2)); cc = mix(cc, dye('#cfa07c'), 0.42 * smooth(0.12, 0.50, noise(lng * (0.8, 1.7, 1), 1.0, 13)) * smooth(0.05, 0.35, rim_k)); cc = mix(cc, dye('#d6c98a'), 0.55 * smooth(-5.5, -8.6, G[..., 0]))
    ix = np.arange(m * 90).reshape(m, 90); Fc = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], -1).reshape(-1, 4); return [flesh, dict(v=np.stack([G[..., 0], G[..., 1], zc], -1).reshape(-1, 3), f=Fc, c=cc.reshape(-1, 3), tag='cut', gloss=0.12)]


# ------------------------------------------------------------ leaf


def resample(p, step):
    p = np.asarray(p, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); t = np.linspace(0, s[-1], max(int(s[-1] / step), 2) + 1); return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], -1)


def spline(p, n=60):
    p = np.asarray(p, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** 0.5)]); return CubicSpline(s, p)(np.linspace(0, s[-1], n))


def sheet(outline, height, color, step=0.075, tag='leaf', **mat):
    """Thin sheet filling a closed outline (k, 2). height and color take (x, y, margin distance)."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt, map_coordinates
    o = resample(np.concatenate([outline, outline[:1]]), step * 0.8)[:-1]; lo, hi = o.min(0) - 4 * step, o.max(0) + 4 * step; px = 4 / step; im = Image.new('1', tuple(int(q) for q in np.ceil((hi - lo) * px) + 1)); ImageDraw.Draw(im).polygon([tuple(q) for q in (o - lo) * px], fill=1); M = np.array(im); D = distance_transform_edt(M) / px
    look = lambda A, q: map_coordinates(A.astype(float), [(q[:, 1] - lo[1]) * px, (q[:, 0] - lo[0]) * px], order=1); gx, gy = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * 0.866)); gx[1::2] += step / 2; G = np.stack([gx.ravel(), gy.ravel()], -1); G = G[look(D, G) > 0.6 * step]
    Q = np.concatenate([o, G]); f = Delaunay(Q).simplices; f = f[look(M, Q[f].mean(1)) > 0.5]; a, b, c = Q[f[:, 0]], Q[f[:, 1]], Q[f[:, 2]]; flip = ((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]) < 0; f[flip] = f[flip][:, ::-1]; d = np.concatenate([np.zeros(len(o)), look(D, G)])
    return dict(v=np.stack([Q[:, 0], Q[:, 1], height(Q[:, 0], Q[:, 1], d)], -1), f=f, c=color(Q[:, 0], Q[:, 1], d), tag=tag, **mat)


def cords(Q, curves, k=8):
    """Nearest vein: distance over local half width, and plain distance. curves = [(points, width at base, width at tip)]."""
    S, W = [], []
    for p, a, b in curves: p = resample(p, 0.06); S.append(p); W.append(np.linspace(a, b, len(p)))
    W = np.concatenate(W); d, i = cKDTree(np.concatenate(S)).query(Q, k=k); return (d / W[i]).min(1), d[:, 0]


def leaf(L=31.0):
    mid = lambda s: np.stack([s * L, 0.9 * np.sin(np.asarray(s) * math.pi) - 0.5 * np.asarray(s) ** 2], -1)
    def lobe(s, ang, n, side):  # lateral vein from the midrib to a lobe tip, bending forward
        a = math.radians(ang) * side; t = np.linspace(0, 1, 40)[:, None]; return mid(s) + n * (t * (math.cos(a), math.sin(a)) + 0.17 * t ** 2 * (1, -0.25 * side))
    LOBES = {1: [(0.085, 82, 6.6), (0.205, 67, 11.2), (0.345, 57, 13.4), (0.485, 50, 13.0), (0.62, 43, 10.6)], -1: [(0.10, 80, 7.4), (0.225, 66, 11.9), (0.36, 57, 13.3), (0.50, 50, 12.0), (0.625, 45, 9.0)]}
    WID = [(0.52, 1.95, 1.62), (0.66, 2.12, 1.66), (0.80, 1.62, 1.16), (0.91, 0.80, 0.54)]; laterals, parts, fine = [], {}, []
    for side, rows in LOBES.items():
        V = [lobe(s, a, n, side) for s, a, n in rows]; laterals += V; seg = []; prev = [mid(0.0) + (0.1, 0.16 * side), mid(0.030) + (0, 0.9 * side)]
        for j, v in enumerate(V):
            g = np.gradient(v, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); nrm = np.stack([-g[:, 1], g[:, 0]], -1) * side; scale = rows[j][2] / 13.0; q = lambda t, w: v[int(round(t * 39))] + nrm[int(round(t * 39))] * w * scale ** 0.6
            low = [q(t, a * (1 + 0.10 * math.sin(j * 2.3 + side + t * 5))) for t, a, b in WID]; up = [q(t, -b * (1 + 0.10 * math.cos(j * 1.7 - side + t * 6))) for t, a, b in WID]; seg.append(spline(prev + low + [v[-1]])); s2 = rows[j + 1][0] if j + 1 < len(rows) else 0.775; w2 = lobe(*rows[j + 1], side) if j + 1 < len(rows) else None; a0, b0 = v[int(39 * (0.33, 0.31, 0.32, 0.33, 0.30)[j])], (w2[int(39 * 0.27)] if w2 is not None else mid(0.80) + (0, side * 1.4)); sn = a0 * 0.46 + b0 * 0.54; prev = [v[-1]] + up[::-1] + [sn]
            for t in np.linspace(0.16, 0.90, 9):  # branch veins inside the lobe
                for w in (-1, 1):
                    r = float(np.interp(t, [0, 0.3, 0.5, 0.66, 0.8, 0.95, 1], [1.5, 1.6, 1.9, 1.9, 1.4, 0.6, 0.1])) * scale ** 0.6 * 1.02; p0 = v[int(t * 39)]; e = g[int(t * 39)]; m = nrm[int(t * 39)] * w; fine.append((np.array([p0 + (e * 0.62 * k + e * 0.55 * k * k + m * k) * r for k in np.linspace(0, 1, 14)]), 0.060, 0.022))
        end = [mid(0.835) + (0, side * 1.95), mid(0.885) + (0, side * 1.92), mid(0.935) + (0, side * 1.18), mid(0.972) + (0, side * 0.52), mid(0.996) + (0, side * 0.15)]; seg.append(spline(prev + end + [mid(1.014)])); parts[side] = np.concatenate([p[:-1] for p in seg])
        for s, n in ((0.70, 5.2), (0.765, 4.6), (0.825, 3.7), (0.88, 2.6), (0.93, 1.5)): fine.append((lobe(s, 40, n * 0.86, side), 0.075, 0.025))
    out = np.concatenate([parts[1], (parts[-1])[::-1]]); out = resample(out, 0.12); out = out + 0.055 * np.stack([noise(np.stack([out[:, 0], out[:, 1], 0 * out[:, 0]], -1), 0.9, s) for s in (1, 2)], -1)
    rib = mid(np.linspace(-0.0, 0.995, 200)); lat = [(v, 0.15, 0.035) for v in laterals]; memo = {}
    def field(x, y):
        key = x.shape
        if key not in memo:
            Q = np.stack([x, y], -1); m, dm = cords(Q, [(rib, 0.30, 0.05)]); l, dl = cords(Q, lat); f, df = cords(Q, fine); memo[key] = (m, dm, l, dl, f, df)
        return memo[key]
    def height(x, y, d):
        m, dm, l, dl, f, df = field(x, y); q = np.stack([x, y, 0 * x], -1); big = 0.95 + 0.11 * np.minimum(dm, 9) - 0.0095 * np.minimum(dm, 14) ** 2 + 0.55 * fbm(q, 0.13, 2, 3); quilt = 0.20 * (1 - np.exp(-(dl / 0.9) ** 2)) * (1 - np.exp(-(dm / 0.9) ** 2)) + 0.075 * (1 - np.exp(-(df / 0.32) ** 2))
        cord = 0.26 * np.sqrt(clamp(1 - m ** 2)) + 0.13 * np.sqrt(clamp(1 - l ** 2)); return np.maximum(big + quilt + cord + 0.10 * noise(q, 0.8, 7) * np.exp(-d / 0.8) + 0.012 * noise(q, 3.2, 9), 0.06)
    def color(x, y, d):
        m, dm, l, dl, f, df = field(x, y); q = np.stack([x, y, 0 * x], -1); c = mix(dye('#5c953d'), dye('#437a33'), clamp(0.5 + 1.1 * fbm(q, 0.22, 4, 5))); c = mix(c, dye('#86b24e'), 0.50 * np.exp(-(dl / 0.45) ** 2) + 0.12 * np.exp(-(df / 0.14) ** 2)); c = mix(c, dye('#a9a94a'), 0.55 * np.exp(-d / 0.10))
        c = mix(c, dye('#a7c264'), 0.62 * smooth(1.25, 0.5, f)); c = mix(c, dye('#d9d98a'), smooth(1.15, 0.75, l)); return mix(c, dye('#e4df9c'), smooth(1.08, 0.85, m))
    petiole = tube([(0.6, 0.1, 1.25), (-1.4, -0.25, 1.05), (-3.4, -1.1, 0.75)], lambda t: 0.33 + 0.13 * t ** 2, 80, 24, lambda U, V, P: mix(dye('#d3d283'), dye('#a9b45a'), U), 'petiole', gloss=0.3)
    return [sheet(out, height, color, tag='leaf', gloss=0.50), petiole]


LEAF_AT = dict(R=rot(0, 0, 58), t=(-3.2, -9.0, 0.0))


def whole(): return [move(m, **LEAF_AT) for m in leaf()] + [move(m, R0, T0) for m in rind() + stalk()], FRAME
def section(): return [move(m, **LEAF_AT) for m in leaf()] + [move(m, R0, T0) for m in rind(True) + stalk(True) + cut_face()], FRAME
