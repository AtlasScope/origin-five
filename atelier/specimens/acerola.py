"""Malpighia emarginata DC. A fruiting twig, all parts at one scale: two drupes on their stalks from one leaf
axil and one from the next, then a flower with five clawed and fringed petals and a bud. Three loose stones below.
Section: the front fruit cut across, the right fruit cut lengthwise. The winged stones are left whole."""
from atelier import *

FRAME = (-0.05, 0.40, 10.3, 1.06)
LIGHT = np.array([-0.497, 0.525, 0.690])          # key light of the atelier
HALF = (LIGHT + (0, 0, 1)) / np.linalg.norm(LIGHT + (0, 0, 1))
rad = np.radians


# ---------------------------------------------------------------- small helpers

def normals(P, wrap_u=False, wrap_v=False):
    """Unit normals of a (nu, nv, 3) grid, following dP/du x dP/dv."""
    def d(ax, wrap): return np.roll(P, -1, ax) - np.roll(P, 1, ax) if wrap else np.gradient(P, axis=ax)
    n = np.cross(d(0, wrap_u), d(1, wrap_v)); l = np.linalg.norm(n, axis=-1, keepdims=True); n = n / np.maximum(l, 1e-12)
    for e, k in ((0, 1), (-1, -2)):                # a collapsed first or last row borrows its neighbor's mean
        if l[e].max() < 1e-9 or l[e].min() < 1e-4 * l[k].mean(): n[e] = n[k].mean(0) / np.linalg.norm(n[k].mean(0))
    return n


def over(c, top, t):
    """Lay color `top` over per-vertex color c with coverage t."""
    top = hexrgb(top) if isinstance(top, str) else np.asarray(top); t = np.asarray(t)[..., None]; return c * (1 - t) + top * t


def gauss(x, s): return np.exp(-(x / s) ** 2)
def grid(P, c, tag, close_v=False, **m): return surface(lambda A, B: (P[..., 0], P[..., 1], P[..., 2]), P.shape[0], P.shape[1], lambda A, B, _: c, close_v=close_v, tag=tag, **m)
def shine(n): return np.einsum('...k,k->...', n, HALF)


def path(base, az, length, el=(30, -20), sweep=0.0, n=400):
    """A midrib in space: starts at base heading az (degrees in the plane), rises at el[0] and ends falling at el[1]."""
    t = np.linspace(0, 1, n); a = rad(az + sweep * t); e = rad(lerp(el[0], el[1], t ** 0.85)); d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)
    return np.array(base, float) + np.concatenate([[np.zeros(3)], np.cumsum((d[1:] + d[:-1]) / 2, 0)]) * length / (n - 1), d


# ---------------------------------------------------------------- leaves

def leaf(base, az, length, width, el=(30, -20), sweep=0, roll=0, twist=0, fold=0.26, seed=0, tone=0.0, notch=0.02, m=0.54, young=0.0, root=None, tag='leaf', nu=380, nv=141, pairs=6):
    """Elliptic to obovate leaf, blunt or slightly notched at the tip (emarginate)."""
    t = np.linspace(0, 1, nu); u = 1 - (1 - t) ** 1.35; C, T = path(base, az, length, el, sweep); q = np.linspace(0, 1, len(C)); C = np.stack([np.interp(u, q, C[:, k]) for k in range(3)], -1); T = np.stack([np.interp(u, q, T[:, k]) for k in range(3)], -1)
    N = np.array([0, 0, 1.0]) - T * T[:, 2:3]; N /= np.linalg.norm(N, axis=1, keepdims=True); S = np.cross(N, T); r = rad(roll + twist * u)[:, None]; N, S = N * np.cos(r) + S * np.sin(r), S * np.cos(r) - N * np.sin(r)
    U = np.repeat(u[:, None], nv, 1); s = np.repeat(np.linspace(-1, 1, nv)[None], nu, 0); a = np.abs(s); sd = np.sign(s); L3 = lambda x, y, k: np.stack([x, y, 0 * x + k + seed * 3.7], -1)
    w = np.where(U < m, np.sin(clamp(U / m) * math.pi / 2) ** 1.02, (1 - clamp((U - m) / (1 - m)) ** 2.15) ** (1 / 1.72)) * 0.985 + 0.014 * (1 - U); w = w * width / 2 * (1 + 0.055 * noise(L3(U * 4, sd, 1)) + 0.020 * noise(L3(U * 14, sd, 2))); y = s * w; x = U * length; yy = np.abs(y)
    x0 = x - yy * 0.70 - 0.42 * yy ** 2 / width * 2 - 0.50 * smooth(0.66, 1.0, a) ** 2 * length / (pairs + 2); k = (x0 / length - 0.06) / 0.84 * (pairs + 0.5) + 0.45 * (s < 0) + 0.12 * noise(L3(U * 4, sd * 3, 3)); inr = smooth(0.0, 0.5, k) * smooth(pairs + 1.3, pairs + 0.5, k)
    d = np.abs(k - np.round(k)) * length * 0.84 / (pairs + 0.5) * 0.82; vein = gauss(d, 0.020) * inr * smooth(0.98, 0.70, a); quilt = (0.5 - 0.5 * np.cos(k * TAU)) * inr * smooth(0.02, 0.22, a) * smooth(1.0, 0.70, a)
    f1, f2, _ = worley(L3(x, y, 0.3), 6.5, seed); net = smooth(0.12, 0.02, f2 - f1) * smooth(0.02, 0.10, a); rib = gauss(yy, 0.020 + 0.026 * (1 - U))
    h = fold * yy * (1 - 0.42 * a) + 0.070 * width * np.sin(U * 8 + seed * 2.1 + sd * 0.9) * a ** 2.4 * smooth(0.0, 0.72, w / width * 2) + 0.024 * quilt - 0.008 * vein - 0.034 * rib - 0.003 * net + 0.045 * noise(L3(x * 0.7, y * 0.7, 5))
    P = C[:, None] + S[:, None] * y[..., None] + N[:, None] * h[..., None] - T[:, None] * (notch * length * gauss(s, 0.20) * smooth(0.80, 1.0, U))[..., None]; n = normals(P)
    g = 0.5 + 0.9 * fbm(L3(x * 0.7, y * 0.7, 7), 1.0, 3) + tone; top = mix(mix('#1b4a22', '#3a6c26', clamp(g)), '#7f8a35', 0.8 * young * np.ones_like(g)); top = over(top, '#8a4a30', 0.55 * young * smooth(0.55, 1.0, a)); top = over(top, '#739040', 0.26 * smooth(0.90, 1.0, a) + 0.14 * smooth(0.35, 0.0, U)); top = over(top, '#86a657', 0.15 * net + 0.45 * vein); top = over(top, '#bccd8e', 0.84 * rib)
    top = over(top, '#b2cbb0', 0.60 * smooth(0.945, 0.999, shine(n) + 0.010 * noise(L3(x * 2.4, y * 2.4, 9))) * (1 - 0.6 * rib)); under = over(over(mix('#87a35f', '#9fb676', clamp(g)), '#bccb94', 0.35 * net + 0.75 * vein), '#cdd5a2', 0.9 * rib); c = np.where((n[..., 2] >= 0)[..., None], top, under)
    b = np.array(base, float); r = b - T[0] * 0.24 if root is None else np.array(root, float); return [grid(P, c, tag, gloss=0.04), tube([r, (r + b) / 2 + (0, 0, 0.02), b, C[nu // 15] - (0, 0, 0.06)], lambda q: 0.050 - 0.034 * q, 50, 14, lambda A, B, _: mix('#98a45a', '#bccd8e', smooth(0.5, 0.9, A)), tag)]


# ---------------------------------------------------------------- the twig

def limb(pts, r0, r1, nodes=(), tag='twig', seed=0, cut=True, nu=420, nv=64):
    """Slender twig: gray-brown bark, pale lenticels, swollen nodes, and a slanting knife cut at the near end."""
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); Ls = s[-1]; cs = CubicSpline(s / Ls, p); t = np.linspace(0, 1, nu); C = cs(t); T = cs(t, 1); T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.array([0, 0, 1.0]) - T * T[:, 2:3]; N /= np.linalg.norm(N, axis=1, keepdims=True); S = np.cross(N, T); U, V = np.meshgrid(t, np.linspace(0, 1, nv, endpoint=False), indexing='ij'); a = V * TAU; ca, sa = np.cos(a), np.sin(a)
    r = r0 + (r1 - r0) * U; Q = np.stack([U * Ls, ca * 0.30 + seed, sa * 0.30], -1); fis = noise(Q * (1.8, 16, 16), 1.0, 3); r = r * (1 + 0.08 * fis + 0.08 * noise(Q * 3, 1.0, 5))
    for u0 in nodes: r = r + 0.045 * gauss(U - u0, 0.09 / Ls)
    f1, _, i = worley(Q * (1, 1.3, 1.3), 6.5, seed + 2); spot = smooth(0.26, 0.12, f1) * (i > 0.42) * smooth(1.0, 0.7, U); r = (r + 0.010 * spot) * np.sqrt(clamp((1 - U) * 26)); sl = -1.1 * r * sa * smooth(0.04, 0.0, U) if cut else 0 * r
    P = C[:, None] + S[:, None] * (r * ca)[..., None] + N[:, None] * (r * sa)[..., None] - T[:, None] * sl[..., None]; col = over(over(mix('#8d7458', '#6b523b', clamp(0.5 + 0.9 * fis)), '#7f8b46', 0.80 * smooth(0.60, 1.0, U)), '#d6c8a6', 0.75 * spot); out = [grid(P, col, tag, True, gloss=0.12)]
    if cut:
        mid = P[0].mean(0); A = np.linspace(0, 1, 24)[:, None, None]; Q = mid + (P[0][None] - mid) * A; out.append(grid(Q, np.broadcast_to(ramp(A[..., 0], [(0, '#a98a58'), (0.14, '#c9ad78'), (0.20, '#ead9ad'), (0.80, '#dfca97'), (0.86, '#8d9a55'), (0.92, '#75613f'), (1, '#6d5b41')]), Q.shape), tag + 'cut', True))
    return out


# ---------------------------------------------------------------- stones

def stone_r(th, ph, seed):
    """Radius of one stone around its own long axis. A wedge, like a segment of an orange: ph = 0 is its outer back, 180 degrees the keel
    that faces the core. Two smooth flat sides, two large fluted wings at the outer corners, one low fluted crest down a pitted back."""
    th, ph = np.broadcast_arrays(np.asarray(th, float), np.asarray(ph, float)); p = (ph + math.pi) % TAU - math.pi; ap = np.abs(p); sd = np.where(p < 0, -1.0, 1.0); x = -np.cos(th) / 2; t = x + 0.5; L3 = lambda x, y, k: np.stack([x, y, 0 * x + k + seed * 1.7], -1)
    e = clamp(4 * t * (1 - t)) ** 0.40 * (1.08 - 0.32 * t ** 1.4) * (1 + 0.05 * noise(L3(x * 2.2, sd, 9)))        # blunt at the stalk end, narrower at the other
    aw = rad(72) + 0.10 * noise(L3(x * 3.2, sd, 1)); flute = 1 + 0.17 * noise(L3(x * 6.0, sd, 2)) + 0.09 * noise(L3(x * 13, sd, 3)); f1, f2, _ = worley(L3(x * 1.15, p * 0.25, 4), 4.3, int(seed * 3) % 50); net = smooth(0.30, 0.03, f2 - f1)
    m = np.maximum(ap, aw); side = 0.166 / np.maximum(0.722 * np.sin(m) - 0.691 * np.cos(m), 0.2); side = side / (1 + (side / 0.36) ** 10) ** 0.1; side = side * np.where(ap > aw, 1 + (flute - 1) * smooth(0.34, 0.0, ap - aw), flute)
    floor = 0.160 + 0.075 * net * smooth(0.0, 0.25, e); crest = 0.110 * gauss(p + 0.12 * noise(L3(x * 3.0, 0 * x, 6)), 0.13) * (1 + 1.6 * (flute - 1)); fin = gauss(np.minimum(ap - aw, 0), 0.17); back = np.maximum(floor + crest, floor * (1 - fin) + side * fin)
    r = np.where(ap > aw, side + 0.004 * noise(L3(x * 3, ap * 6, 7)), back); stone_r.back = ap <= aw; stone_r.high = np.where(ap <= aw, smooth(0.160, 0.285, back), 0.50 + 0.50 * np.maximum(smooth(0.22, 0.0, ap - aw), 0.7 * smooth(2.80, 3.05, ap))); return r * e


def stone(put, L=1.0, size=1.0, seed=0, juice=0.0, tag='stone', nu=200, nv=360):
    """Local axes: X the long axis, stalk end at -X, +Y the back of the stone, Z sideways."""
    th = np.linspace(0, math.pi, nu); ph = np.linspace(0, TAU, nv, endpoint=False); TH, PH = np.meshgrid(th, ph, indexing='ij'); r = stone_r(TH, PH, seed) * size; hi, back = stone_r.high, stone_r.back; x = -np.cos(TH) * L / 2; ring = np.stack([0 * x, np.cos(PH), np.sin(PH)], -1); q = np.stack([x, 0 * x, 0 * x], -1) + ring * r[..., None]; P = put(q + ring * (0.0035 * fbm(q + seed, 5.0, 3))[..., None])
    c = ramp(hi, [(0, '#c88c33'), (0.30, '#dcae52'), (0.55, '#eed288'), (0.80, '#f7e8b4'), (1, '#fdf5d6')]); c = over(c, '#f3e3ae', 0.45 * smooth(0.1, 0.7, noise(np.stack([x * 2.2, r * 14, 0 * x + seed], -1))) * ~back); c = c * (1 + 0.10 * fbm(q + seed, 2.4, 3))[..., None]; return grid(P, over(c, '#e3a13a', juice * (1 - hi)), tag, True, gloss=0.10)


def sawn(put, size=1.0, seed=0, tag='stone', nr=110, na=480):
    """The stone sawn across at its middle, level with the flesh: a pale horny wall drawn out into wings and crest, and one seed filling the
    chamber, two seed leaves in a thin brown coat. Local axes as in `stone`; the cut face looks toward +X."""
    ph = np.linspace(0, TAU, na, endpoint=False); Q, PH = np.meshgrid(np.linspace(0, 1, nr), ph, indexing='ij'); R = np.mean([stone_r(np.full(na, th), ph, seed) for th in np.linspace(1.42, 1.72, 9)], 0); R = np.fft.irfft(np.fft.rfft(R) * np.exp(-(np.arange(na // 2 + 1) * 0.062) ** 2 / 2), na)[None] * size * 1.03; r = Q * R; y, z = r * np.cos(PH), r * np.sin(PH)
    hole = size * 0.122 * (1 + 0.13 * np.cos(3 * PH) * -1 + 0.05 * np.sin(PH + seed) + 0.03 * np.sin(5 * PH + seed * 2)); d = r - hole; q = np.stack([y, z, 0 * y + seed], -1); lay = noise(np.stack([d * 34, np.cos(PH) * 1.6, np.sin(PH) * 1.6 + seed], -1), 1.0, 2)
    c = ramp(clamp((R - r) / 0.10), [(0, '#e0b750'), (0.35, '#f0d892'), (1, '#f7e9bb')]); c = over(c, '#dfb863', 0.40 * smooth(0.15, 0.6, lay) * smooth(0.02, 0.05, d)); fold = z - 0.030 * size * np.sin(y / size * 13 + seed) - 0.012 * size; ker = over(mix('#fdf8e6', '#f5e8c4', smooth(-0.6, 0.6, fbm(q, 5.0, 3))), '#c9a56a', 0.85 * gauss(fold, 0.0075) * smooth(-0.012, -0.035, d))
    c = np.where((d < 0)[..., None], ker, c); c = over(c, '#8f5a2a', 0.95 * gauss(d + 0.004, 0.0125)); h = 0.050 * smooth(0.0, 0.024, R - r) - 0.024 + 0.010 * np.sqrt(clamp(-d / 0.10)) * (d < 0); return grid(put(np.stack([h, y, z], -1)), c, tag, True, gloss=0.15)


# ---------------------------------------------------------------- fruit

SKIN = 0.062                                       # skin thickness, cm


class Fruit:
    """Oblate drupe with three shallow lobes. Axis along +X before placing: stalk at -X, style scar at +X. a0 = azimuth of the first lobe."""
    def __init__(s, c, R, D=2.5, a0=90, ripe=1.0, seed=0, tag='fruit'): s.c, s.R, s.D, s.a0, s.ripe, s.seed, s.tag = np.array(c, float), R, D, rad(a0), ripe, seed, tag
    def put(s, P): return np.asarray(P, float) @ s.R.T + s.c

    def form(s, th, a, rough=1.0):
        """Axial position and radius of the skin."""
        D = s.D; H = 0.425 * D; f = (a - s.a0 - math.pi / 3) % (TAU / 3); f = np.minimum(f, TAU / 3 - f); sn, cs = np.sin(th), np.cos(th); fur = gauss(f, 0.27)
        q = np.stack([cs * 1.1, sn * np.cos(a), sn * np.sin(a) + s.seed * 2.3], -1); r = D / 2 * sn ** 0.86 * (1 + 0.022 * np.cos(3 * (a - s.a0)) - fur * (0.058 + 0.060 * cs ** 2)) * (1 + 0.030 * noise(q, 1.2, 2) + 0.012 * rough * noise(q, 3.4, 4))
        x = -H * cs * (1 - 0.105 * fur * smooth(0.0, 0.45, sn) * smooth(1.0, 0.75, sn)) + H * 0.24 * gauss(sn, 0.34) * (cs > 0) - H * (0.02 * gauss(sn, 0.30) + 0.06 * gauss(sn, 0.09)) * (cs < 0); return x, r

    def skin(s, th0, th1, a0, a1, nu=220, nv=320):
        wrap = a1 - a0 > 6.2; th = np.linspace(th0, th1, nu); an = np.linspace(a0, a1, nv, endpoint=not wrap); TH, A = np.meshgrid(th, an, indexing='ij'); g = lambda rough: (lambda x, r: np.stack([x, r * np.cos(A), r * np.sin(A)], -1))(*s.form(TH, A, rough)); loc = g(1.0); P = s.put(loc); out = np.sign((normals(P, wrap_v=wrap) * (P - s.c)).sum(-1).mean()); n = normals(P, wrap_v=wrap) * out; ns = normals(s.put(g(0.0)), wrap_v=wrap) * out
        f = (A - s.a0 - math.pi / 3) % (TAU / 3); fur = gauss(np.minimum(f, TAU / 3 - f), 0.17) * smooth(0.10, 0.45, np.sin(TH)); mott = fbm(loc + s.seed * 3.1, 0.9, 3); k = mix('#bd1010', '#950712', clamp(0.45 + 1.0 * mott)); k = over(k, '#cf4312', 0.50 * smooth(0.75, 0.10, TH) + 0.20 * smooth(0.2, 0.6, mott)); f1, _, i = worley(loc + s.seed, 6.0, 3); k = over(k, '#e0604a', 0.40 * smooth(0.12, 0.05, f1))
        if s.ripe < 1: t = clamp(s.ripe + 0.75 * mott + 0.30 * np.cos(TH - 0.6) * -1 + 0.15 * np.cos(A * 1.0 + s.seed)); k = over(over(mix('#8b9a35', '#a9a63a', clamp(0.5 + mott)), '#dd7d1a', smooth(0.10, 0.50, t)), k, smooth(0.42, 0.95, t))
        k = over(k, '#6e0410' if s.ripe == 1 else '#8f2a0c', 0.42 * fur); sp = shine(ns) + 0.004 * noise(loc, 1.6, 6) + 0.0015 * noise(loc, 6, 7); k = over(k, '#dc4030', 0.50 * smooth(0.82, 0.97, sp)); k = over(k, '#fdeade', 0.92 * smooth(0.972, 0.994, sp) * smooth(0.45, 0.15, fur) * smooth(0.22, 0.40, math.pi - TH)); back = smooth(0.42, 0.10, n[..., 2]) * smooth(0.35, 0.95, n[..., 0] * 0.66 - n[..., 1] * 0.75); k = over(k, '#d8604f', 0.30 * back)
        k = over(over(k, '#b06a3c', 0.55 * smooth(0.13, 0.08, math.pi - TH)), '#1c0b06', 0.95 * smooth(0.075, 0.05, math.pi - TH)); return grid(P, k, s.tag, wrap, gloss=0.70)

    def calyx(s, a0=0.0, a1=TAU):
        """Five persistent sepals with paired oil glands, pressed into the stalk cavity."""
        wrap = a1 - a0 > 6.2; TC, A = np.meshgrid(np.linspace(0, 1, 36), np.linspace(a0, a1, 260 if wrap else 131, endpoint=not wrap), indexing='ij'); lob = np.abs(np.cos(2.5 * A)); tt = TC * (0.16 + 0.17 * lob ** 1.3) + 0.002; x, r = s.form(tt, A); gl = gauss(TC - 0.42, 0.20) * gauss(np.abs(((A * 5 / TAU) % 1) - 0.5) - 0.30, 0.12); off = 0.045 * (1 - TC) ** 0.6 + 0.012 + 0.045 * gl
        P = s.put(np.stack([x - off, (r + 0.3 * off) * np.cos(A), (r + 0.3 * off) * np.sin(A)], -1)); return grid(P, over(over(mix('#a9b456', '#929243', TC), '#a5702f', 0.5 * smooth(0.75, 1, TC)), '#cdd47c', 0.7 * gl), s.tag + 'cal', wrap, gloss=0.2)

    def stones(s, keep=lambda a: True):
        """(placer, seed) for each stone; the three stand around the core, backs outward."""
        out = []; rs = 0.365 * s.D / 2
        for k in range(3):
            a = s.a0 + k * TAU / 3
            if keep(a): out.append((k, a, rs, s.seed + k * 1.9))
        return out

    def stone_size(s): return 0.92 * s.D / 2, 0.94 * s.D / 2

    def bed(s, loc, st):
        """Distance in cm from flesh points to the nearest stone outline (negative inside)."""
        L, z = s.stone_size(); d = np.full(loc.shape[:-1], 9.0)
        for k, a, rs, sd in st:
            y = loc[..., 1] * math.cos(a) + loc[..., 2] * math.sin(a) - rs; w = -loc[..., 1] * math.sin(a) + loc[..., 2] * math.cos(a); ax = loc[..., 0]; th = np.arccos(clamp(-2 * ax / L, -1, 1)); d = np.minimum(d, np.hypot(y, w) - stone_r(th, np.arctan2(w, y), sd) * z + 0.6 * np.maximum(np.abs(ax) - L / 2, 0))
        return d

    def flesh(s, loc, up, d, an, rho, st, lit, core=0.0):
        """Color and height of the cut face: thin red skin, wet flesh that pales from red-orange to yellow around the stones, fine strands."""
        b = s.bed(loc, st); q = loc + np.array([0, 0, s.seed]); rib = lambda f, k: noise(np.stack([np.cos(an) * f, np.sin(an) * f, rho * f * 0.14 + s.seed], -1), 1.0, k); fib = 0.55 * rib(9, 2) + 0.45 * rib(21, 4); f1, f2, i = worley(q + 0.10 * fbm(q, 3.0, 2)[..., None], 5.2, 5); cell = smooth(0.22, 0.02, f2 - f1)
        c = ramp(d, [(0, '#a00a10'), (SKIN * 0.85, '#b4110f'), (SKIN * 1.20, '#cf3614'), (0.125, '#dc5c17'), (0.24, '#e5821d'), (0.44, '#ea9c2b'), (0.9, '#edab36')]); c = over(c, '#d9741a', 0.32 * smooth(0.35, 0.95, i) * smooth(0.09, 0.20, d)); c = over(c, '#f6cf80', (0.10 * cell + 0.46 * smooth(0.20, 0.70, fib)) * smooth(0.09, 0.22, d))
        c = over(c, '#e9c23f', 0.60 * smooth(0.24, 0.02, b + 0.05 * noise(q, 3.0, 8))); c = over(c, '#cdb63c', 0.55 * smooth(0.075, 0.0, b)); c = over(c, '#a4691c', 0.55 * smooth(0.016, 0.0, b)); c = over(c, '#f8e3b0', np.clip(core, 0, 1) * smooth(0.0, 0.03, b))
        rng = np.random.default_rng(int(s.seed * 10)); g = 0 * d
        for w in (-66, -38, 12, 128): t = (an - rad(lit + w + rng.uniform(-6, 6)) + math.pi) % TAU - math.pi; g = np.maximum(g, gauss(t * (s.D / 2 - d), rng.uniform(0.09, 0.20)) * gauss(d - rng.uniform(0.17, 0.30) - 0.02 * noise(q, 4.0, 13), 0.018))
        c = over(c, '#fff3da', 0.85 * smooth(0.40, 0.90, g + 0.30 * noise(q, 7.0, 3)) * smooth(0.04, 0.10, b))
        z = -0.020 * smooth(SKIN, 0.15, d) - 0.003 * cell * smooth(0.07, 0.16, d) + 0.016 * fbm(q, 2.6, 3) * smooth(0.05, 0.14, d) + 0.012 * smooth(0.10, 0.0, b); return grid(s.put(loc + up * z[..., None]), c, s.tag + 'cut', True, gloss=0.3)

    def styles(s):
        x, _ = s.form(np.array(math.pi - 0.04), np.array(0.0)); return [tube(s.put([[float(x) - 0.02, 0.022 * math.cos(a), 0.022 * math.sin(a)], [float(x) + 0.05, 0.045 * math.cos(a), 0.045 * math.sin(a)], [float(x) + 0.09, 0.075 * math.cos(a), 0.075 * math.sin(a)]]), 0.013, 20, 8, '#5a341c', s.tag + 'sty') for a in (s.a0, s.a0 + TAU / 3, s.a0 - TAU / 3)]

    def whole(s): return [s.skin(0, math.pi, 0, TAU), s.calyx()] + s.styles()

    def across(s, nr=200, na=460):
        """Cut through the middle at right angles to the axis, stones and all; the stalk half stays."""
        st = s.stones(); an = np.linspace(0, TAU, na, endpoint=False); RH, A = np.meshgrid(np.linspace(0, 1, nr), an, indexing='ij'); _, r = s.form(0 * A + math.pi / 2, A); loc = np.stack([0 * A, RH * r * np.cos(A), RH * r * np.sin(A)], -1); return [s.skin(0, math.pi / 2, 0, TAU, 130), s.flesh(loc, np.array([1.0, 0, 0]), (1 - RH) * r, A, RH, st, 45)] + [sawn(s.seat(a, rs), s.stone_size()[1], sd, f'{s.tag}st{k}') for k, a, rs, sd in st]

    def along(s, nr=200, na=460):
        """Cut lengthwise through the axis; the lower half stays. Two stones are left whole, bedded in the cut face; the third lies under it."""
        st = [(k, a - math.copysign(0.36, math.cos(a)), rs, sd) for k, a, rs, sd in s.stones(lambda a: math.sin(a) > 0.1)]; t = np.linspace(0, TAU, na, endpoint=False); RH, V = np.meshgrid(np.linspace(0, 1, nr), t, indexing='ij'); left = V > math.pi; th = np.where(left, TAU - V, V); x, r = s.form(th, np.where(left, math.pi, 0.0)); y = np.where(left, -r, r); loc = np.stack([RH * x, RH * y, 0 * x], -1); d = (1 - RH) * np.hypot(x, r) * 0.96
        wob = 0.03 * np.sin(loc[..., 0] * 4.5 + 1); core = 0.95 * gauss(loc[..., 1] - wob, 0.030 - 0.012 * loc[..., 0] / s.D) * smooth(0.40 * s.D, 0.30 * s.D, loc[..., 0]); return [s.skin(0, math.pi, math.pi, TAU, 220, 170), s.calyx(math.pi, TAU), s.flesh(loc, np.array([0, 0, 1.0]), d, np.arctan2(y, x), RH, st, -145, core)] + s.seeds(st)

    def seat(s, a, rs, sink=0.0):
        """Placer for a stone standing at azimuth a, its back outward."""
        return lambda P: s.put(np.stack([P[..., 0], (rs + P[..., 1]) * math.cos(a) - P[..., 2] * math.sin(a), (rs + P[..., 1]) * math.sin(a) + P[..., 2] * math.cos(a) - sink], -1))

    def seeds(s, st):
        L, z = s.stone_size(); return [stone(s.seat(a, rs, 0.10), L, z, sd, 0.35, f'{s.tag}st{k}') for k, a, rs, sd in st]


# ---------------------------------------------------------------- flower

def petal(put, k, flag=False):
    """Slender claw and a round, spoon-shaped limb with a crimped, fringed edge."""
    big = 1.08 if flag else 1.0; xc = 0.745; q, ps = np.meshgrid(np.linspace(0, 1, 70) ** 0.85, np.linspace(-math.pi, math.pi, 420, endpoint=False), indexing='ij'); ap = np.abs(ps); R = 0.365 * big * (1 + 0.04 * np.cos(2 * ps + 0.4 * k) + 0.03 * np.sin(3 * ps + k * 1.3) - 0.40 * smooth(1.6, 3.0, ap))
    t = ps * 31 / TAU + 0.35 * np.sin(ps * 3 + k) + k * 0.37; fr = (1 - np.abs(2 * (t % 1) - 1)) ** 1.2 * (0.62 + 0.38 * np.sin(ps * 9 + k * 2.3)) * smooth(2.5, 1.9, ap); rr = R * q * (1 + 0.17 * fr * smooth(0.80, 1.0, q)); x = xc + rr * np.cos(ps); y = rr * np.sin(ps) * 1.03
    z = 0.13 * q ** 2 + q ** 2.6 * (0.075 * np.sin(5 * ps + k * 1.7) + 0.045 * np.sin(11 * ps + k * 2.9)) + 0.030 * noise(np.stack([x * 4.5, y * 4.5, 0 * x + k], -1)) * q + (0.10 if flag else 0.0) * smooth(0.4, 1.0, x); be = np.arctan2(y, x - 0.40); vn = be * 9 + 0.15 * np.sin(x * 9 + k); vein = gauss(vn - np.round(vn), 0.14) * smooth(1.0, 0.70, q) * smooth(0.05, 0.2, np.hypot(x - 0.40, y))
    P = put(np.stack([x, y, z - 0.010 * vein], -1)); loc = np.stack([x, y, 0 * x + k], -1); far = smooth(0.42, 0.64, x); c = mix('#f8e6e4', '#df82aa', far); c = over(c, '#cc5f92', 0.40 * clamp(0.25 + 1.4 * fbm(loc, 2.4, 3)) * far); c = over(c, '#b34a7e', 0.50 * vein * far); c = over(c, '#f7d3e0', 0.70 * smooth(0.74, 1.0, q)); limb_ = grid(P, c, f'petal{k}', True, gloss=0.05)
    u, w = np.meshgrid(np.linspace(0, 1, 30), np.linspace(-1, 1, 13), indexing='ij'); xx = 0.06 + u * 0.52; wd = 0.056 + 0.075 * smooth(0.50, 1.0, u); claw = grid(put(np.stack([xx, w * wd, 0.05 + 0.05 * u - 0.03 * w ** 2], -1)), np.broadcast_to(mix('#f7efd6', '#f4cfda', u), u.shape + (3,)), f'petal{k}'); return [limb_, claw]


def flower(c, R, size=1.0, tag='fl'):
    """Local +Z looks out of the flower. Five petals, green sepals with paired glands between the claws, ten stamens, three styles.
    The center is kept shallow and shares one tag, so the contour pass draws petals rather than every anther."""
    c = np.array(c, float); put = lambda P: (np.asarray(P, float) * size) @ R.T + c; core = tag + 'core'; out = [ellipsoid(put([0, 0, -0.10]), np.array([0.36, 0.36, 0.07]) * size, R, '#a9bd6a', n=40, tag=core), ellipsoid(put([0, 0, 0.0]), np.array([0.15, 0.15, 0.07]) * size, R, '#c3cf80', n=30, tag=core)]
    for k in range(5):
        a = 90 + 72 * k + (0, 3, -4, 4, -2)[k]; Q = rot(0, 0, a) @ rot(0, (2, 9, 4, 10, 5)[k], 0) @ rot((0, 7, -6, 8, -7)[k], 0, 0); lift = np.array([0, 0, (0.08, 0.0, 0.04, 0.0, 0.04)[k]]); out += petal(lambda P, Q=Q, lift=lift: put(np.asarray(P) @ Q.T + lift * smooth(0.2, 0.6, np.asarray(P)[..., :1])), k, k == 0); B = rot(0, 0, 126 + 72 * k)
        for sgn in (-1, 1): out.append(ellipsoid(put(B @ np.array([0.262, sgn * 0.066, -0.01])), np.array([0.118, 0.060, 0.032]) * size, R @ B @ rot(0, 0, sgn * 6), lambda U, V, P: mix('#a5ba52', '#dbe092', smooth(0.2, 0.9, U)), n=30, tag=core, gloss=0.3))
    for k in range(10):
        a = rad(k * 36 + 9); r = 0.180 if k % 2 else 0.105; e = np.array([r * math.cos(a), r * math.sin(a), 0.115 - 0.02 * (k % 2)]); out.append(tube(put([[0.05 * math.cos(a), 0.05 * math.sin(a), 0.06], e * (0.75, 0.75, 0.9), e]), 0.016 * size, 20, 8, '#f8eedf', core)); out.append(ellipsoid(put(e + (0, 0, 0.012)), np.array([0.070, 0.050, 0.024]) * size, R @ rot(0, 0, math.degrees(a) + 90), lambda U, V, P: mix('#eeb22a', '#fadc77', 0.5 + 0.5 * np.cos(V * TAU)), n=26, tag=core))
    return out + [tube(put([[0.012 * math.cos(a), 0.012 * math.sin(a), 0.06], [0.026 * math.cos(a), 0.026 * math.sin(a), 0.12], [0.045 * math.cos(a), 0.045 * math.sin(a), 0.17]]), 0.022 * size, 24, 10, '#9fbd5c', core) for a in (rad(90), rad(210), rad(330))]


def bud(c, R, size=1.0, tag='bud'):
    c = np.array(c, float); put = lambda P: (np.asarray(P, float) * size) @ R.T + c; out = [ellipsoid(put([0.12, 0, 0]), np.array([0.21, 0.19, 0.17]) * size, R, lambda U, V, P: over(mix('#e291b2', '#cc6a96', 0.5 + 0.5 * np.cos(V * TAU * 5)), '#f7d3e0', 0.6 * smooth(0.6, 1, U)), bump=lambda D: 0.04 * np.cos(np.arctan2(D[..., 2], D[..., 1]) * 5 + D[..., 0] * 3), n=56, tag=tag)]
    for k in range(5): a = k * TAU / 5 + 0.3; out.append(ellipsoid(put([-0.04, 0.115 * math.cos(a), 0.10 * math.sin(a)]), np.array([0.13, 0.075, 0.07]) * size, R, '#b5c45e', n=24, tag=tag))
    return out


# ---------------------------------------------------------------- the plate

TW = [(-4.05, 0.92, 0.50), (-2.75, 1.10, 0.30), (-1.0, 1.45, 0.30), (0.75, 1.98, 0.34), (2.0, 2.68, 0.38), (2.80, 3.45, 0.44)]
NODE = dict(a=0.171, b=0.411, c=0.658, d=0.851, tip=0.985)
F1 = Fruit((-0.62, -1.52, 1.16), rot(0, -90, 0), 2.50, 100, 1.0, 1.0, 'fruitA')                        # seen from its tip
F2 = Fruit((1.74, -0.98, 1.20), rot(0, 0, -80), 2.30, -90, 1.0, 2.0, 'fruitB')                         # side view, a furrow toward us
F3 = Fruit((-2.88, -1.02, 1.12), rot(0, 0, -124) @ rot(0, -36, 0), 2.05, 78, 0.66, 3.0, 'fruitC')      # still ripening


def at(u):
    from scipy.interpolate import CubicSpline
    p = np.array(TW); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); return CubicSpline(s / s[-1], p)(u)


def plant():
    G = [  # node, azimuth, length, width, elevation start and end, sweep, roll, twist, seed, tone, notch, young
        ('a', 122, 3.0, 1.50, (26, -14), -20, -12, 6, 1, 0.02, 0.030, 0), ('a', -134, 2.3, 1.15, (6, -2), 14, -8, 0, 2, -0.05, 0.020, 0), ('b', 112, 3.6, 1.74, (34, -14), -24, 12, -4, 3, 0.06, 0.035, 0),
        ('b', -46, 3.6, 1.75, (2, -2), 6, 8, 0, 4, -0.06, 0.020, 0), ('c', 76, 2.9, 1.42, (12, -8), 16, 172, 8, 5, 0.0, 0.030, 0), ('c', -18, 3.2, 1.62, (3, -2), -8, 10, 0, 6, 0.16, 0.020, 0),
        ('d', 118, 2.5, 1.20, (32, -12), -14, 14, 0, 9, 0.06, 0.030, 0.10), ('d', -2, 2.2, 1.05, (14, -10), 12, 12, 0, 10, 0.08, 0.025, 0.12), ('tip', 26, 1.5, 0.72, (30, -6), -12, 14, 0, 7, 0.22, 0.020, 0.45), ('tip', 78, 1.4, 0.64, (42, 6), 10, -12, 0, 8, 0.30, 0.010, 0.60)]
    out = limb(TW, 0.115, 0.058, (NODE['a'], NODE['b'], NODE['c'], NODE['d']))
    for k, (n, az, L, W, el, sw, ro, tw, sd, tn, no, yo) in enumerate(G): a = rad(az); c = at(NODE[n]); o = np.array([math.cos(a), math.sin(a), 0]); out += leaf(c + 0.27 * o + (0, 0, 0.02 + 0.27 * math.tan(rad(max(el[0], 0) * 0.6))), az, L, W, el, sw, ro, tw, 0.26, sd, tn, no, 0.52 + 0.05 * math.sin(sd * 2), yo, c + 0.05 * o - (0, 0, 0.02), f'leaf{k}')
    return out


def stalks():
    """Short common stalks in the leaf axils, then a jointed pedicel to each fruit."""
    out = []; B, C = at(NODE['b']), at(NODE['c']); jb, jc = B + (0.06, -0.42, 0.34), C + (0.12, -0.36, 0.30)
    for n, (p, j) in enumerate(((B, jb), (C, jc))): d = (j - p) * (1, 1, 0); out.append(tube([p - (0, 0, 0.03), p + d * 0.42 + (0, 0, 0.03), p + d * 0.75 + (0, 0, 0.17), j], lambda q: 0.062 + 0.030 * smooth(0.55, 0.15, q), 50, 16, lambda U, V, P: mix('#7f7a46', '#97984f', smooth(0.2, 0.6, U)), f'peduncle{n}'))
    for k, (F, j, bow) in enumerate(((F1, jb, (0.05, 0.05, -0.15)), (F2, jc, (0.10, 0.16, 0.12)), (F3, jb, (-0.16, 0.34, 0.12)))):
        x, _ = F.form(np.array(0.001), np.array(0.0)); e = F.put([float(x) + 0.02, 0, 0]); m = (j + e) / 2 + bow; out.append(tube([j, m, e + (e - F.c) * 0.12, e], lambda q: 0.058 + 0.022 * smooth(0.85, 1, q) + 0.020 * gauss(q - 0.10, 0.03), 120, 16, lambda U, V, P: mix('#a4aa56', '#b98a50', smooth(0.2, 1.0, U)), f'pedicel{k}'))
    return out


def blossom():
    b = at(NODE['d']); c = np.array([3.08, 0.94, 1.05]); R = rot(-12, 10, 0); d = np.array([1.66, 1.27, 0.84]); back = lambda k: c - R @ np.array([0, 0, k]); return flower(c, R, 0.90) + [tube([b - (0, 0, 0.03), b + (0.07, -0.13, 0), (b[0] + 0.30, b[1] - 0.52, 0.62), back(0.55), back(0.12)], 0.042, 90, 14, '#a3a656', 'pedf'), tube([b - (0, 0, 0.03), b + (-0.02, -0.14, 0), (b[0] + 0.02, b[1] - 0.62, 0.62), d + (0.01, 0.10, 0)], 0.036, 60, 12, '#a3a656', 'pedb')] + bud(d, rot(0, -10, -82), 0.92)


def loose():
    """Three stones at rest: two on a flat side, showing the pitted back, and one on its back, showing the keel between two smooth sides."""
    out = []
    for k, (x, y, z, Q) in enumerate([(-3.05, -3.22, 0.33, rot(0, 0, -34) @ rot(108, 0, 0)), (-1.72, -3.80, 0.34, rot(0, 0, 70) @ rot(-98, 0, 0)), (-0.36, -3.96, 0.33, rot(0, 0, 14) @ rot(66, 0, 0))]): out += [stone(lambda P, Q=Q, x=x, y=y, z=z: P @ Q.T + (x, y, z), 1.14, 1.10, k * 2.0 + 5, 0.0, f'loose{k}')]
    return out


def whole(): return plant() + stalks() + blossom() + F1.whole() + F2.whole() + F3.whole() + loose(), FRAME
def section(): return plant() + stalks() + blossom() + F1.across() + F2.along() + F3.whole() + loose(), FRAME
