"""Synsepalum dulcificum (Schumach. & Thonn.) Daniell. A fruiting branch tip, all parts at one scale.
Three red berries and one young green one sit close to the twig under a terminal cluster of leaves; two loose seeds below.
Section: the two front berries cut lengthwise. The hard seed is left whole, its pale scar in view."""
from atelier import *

FRAME = (-0.28, -0.12, 11.7, 1.12)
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


def path(base, az, length, el=(30, -20), sweep=0.0, n=400):
    """A midrib in space: starts at base heading az (degrees in the plane), rises at el[0] and ends falling at el[1]."""
    t = np.linspace(0, 1, n); a = rad(az + sweep * t); e = rad(lerp(el[0], el[1], t ** 0.85)); d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)
    return np.array(base, float) + np.concatenate([[np.zeros(3)], np.cumsum((d[1:] + d[:-1]) / 2, 0)]) * length / (n - 1), d


# ---------------------------------------------------------------- leaves

def outline(u, m=0.69, tip=0.0):
    """Half width of an obovate, wedge-based leaf, 0..1. tip draws the round apex out into a blunt point."""
    lo = np.sin(clamp(u / m) * math.pi / 2) ** 1.32; hi = (1 - clamp((u - m) / (1 - m)) ** (2.25 - 0.55 * tip)) ** (1 / (1.75 - 0.55 * tip)); return np.where(u < m, lo, hi) * 0.985 + 0.012 * (1 - u)


def leaf(base, az, length, width, el=(30, -20), sweep=0, roll=0, twist=0, fold=0.30, seed=0, tone=0.0, tag='leaf', nu=420, nv=161, pairs=8, young=0.0, root=None):
    t = np.linspace(0, 1, nu); u = 1 - (1 - t) ** 1.35; C, T = path(base, az, length, el, sweep); q = np.linspace(0, 1, len(C)); C = np.stack([np.interp(u, q, C[:, k]) for k in range(3)], -1); T = np.stack([np.interp(u, q, T[:, k]) for k in range(3)], -1)
    N = np.array([0, 0, 1.0]) - T * T[:, 2:3]; N /= np.linalg.norm(N, axis=1, keepdims=True); S = np.cross(N, T); r = rad(roll + twist * u)[:, None]; N, S = N * np.cos(r) + S * np.sin(r), S * np.cos(r) - N * np.sin(r)
    U = np.repeat(u[:, None], nv, 1); s = np.repeat(np.linspace(-1, 1, nv)[None], nu, 0); a = np.abs(s); sd = np.sign(s); L3 = lambda x, y, k: np.stack([x, y, 0 * x + k + seed * 3.7], -1)
    v1, v2 = math.sin(seed * 2.4), math.sin(seed * 5.1 + 1); w = outline(U, 0.675 + 0.035 * v1 - 0.10 * young, clamp(0.45 + 0.5 * v2 + young, 0, 1.4)) * width / 2; w = w * (1 + 0.060 * noise(L3(U * 4, sd, 1)) + 0.020 * noise(L3(U * 13, sd, 2))); y = s * w; x = U * length; yy = np.abs(y)
    # side veins leave the midrib at about 55 degrees and arch forward near the margin
    x0 = x - yy * 0.62 - 0.30 * yy ** 2 / width * 2 - 0.42 * smooth(0.70, 1.0, a) ** 2 * length / (pairs + 2); k = (x0 / length - 0.07) / 0.86 * (pairs + 0.5) + 0.42 * (s < 0) + 0.10 * noise(L3(U * 4, sd * 3, 3)); inr = smooth(0.0, 0.5, k) * smooth(pairs + 1.4, pairs + 0.6, k)
    d = np.abs(k - np.round(k)) * length * 0.86 / (pairs + 0.5) * 0.85; vein = gauss(d, 0.024) * inr * smooth(0.98, 0.72, a); quilt = (0.5 - 0.5 * np.cos(k * TAU)) * inr * smooth(0.02, 0.22, a) * smooth(1.0, 0.70, a)
    f1, f2, _ = worley(L3(x, y, 0.3), 5.2, seed); net = smooth(0.12, 0.02, f2 - f1) * smooth(0.02, 0.10, a); rib = gauss(yy, 0.026 + 0.034 * (1 - U))
    h = fold * yy * (1 - 0.42 * a) + 0.06 * width * np.sin(U * 9 + seed * 2.1 + sd * 0.9) * a ** 2.4 + 0.030 * quilt - 0.010 * vein - 0.045 * rib - 0.0035 * net + 0.05 * noise(L3(x * 0.55, y * 0.55, 5))
    P = C[:, None] + S[:, None] * y[..., None] + N[:, None] * h[..., None]; n = normals(P)
    g = 0.5 + 0.9 * fbm(L3(x * 0.6, y * 0.6, 7), 1.0, 3) + tone; top = mix(mix('#11381f', '#2a5828', clamp(g)), '#6d8c33', 0.75 * young * np.ones_like(g)); top = over(top, '#6f8d3d', 0.30 * smooth(0.90, 1.0, a) + 0.16 * smooth(0.35, 0.0, U)); top = over(top, '#7fa053', 0.16 * net + 0.52 * vein); top = over(top, '#b6c98a', 0.86 * rib)
    sp = np.einsum('ijk,k->ij', n, HALF); top = over(top, '#a9c4ad', 0.60 * smooth(0.945, 0.999, sp + 0.010 * noise(L3(x * 2.2, y * 2.2, 9))) * (1 - 0.6 * rib))
    under = over(over(mix('#86a166', '#9db47c', clamp(g)), '#b9c996', 0.35 * net + 0.75 * vein), '#cbd3a2', 0.9 * rib); c = np.where((n[..., 2] >= 0)[..., None], top, under)
    F = surface(lambda A, B: (P[..., 0], P[..., 1], P[..., 2]), nu, nv, lambda A, B, _: c, tag=tag, gloss=0.04); b = np.array(base, float); r = b - T[0] * 0.30 if root is None else np.array(root, float)
    return [F, tube([r, (r + b) / 2 + (0, 0, 0.02), b, C[nu // 14] - (0, 0, 0.07)], lambda q: 0.066 - 0.046 * q, 50, 14, lambda A, B, _: mix('#8c9a55', '#b6c98a', smooth(0.5, 0.9, A)), tag)]


# ---------------------------------------------------------------- the twig

def limb(pts, r0, r1, nodes=(), tag='twig', seed=0, cut=True, nu=420, nv=64):
    """Woody twig: fissured gray bark, pale lenticels, swollen nodes, and a slanting knife cut at the near end."""
    from scipy.interpolate import CubicSpline
    p = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); Ls = s[-1]; cs = CubicSpline(s / Ls, p); t = np.linspace(0, 1, nu); C = cs(t); T = cs(t, 1); T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.array([0, 0, 1.0]) - T * T[:, 2:3]; N /= np.linalg.norm(N, axis=1, keepdims=True); S = np.cross(N, T); U, V = np.meshgrid(t, np.linspace(0, 1, nv, endpoint=False), indexing='ij'); a = V * TAU; ca, sa = np.cos(a), np.sin(a)
    r = r0 + (r1 - r0) * U; Q = np.stack([U * Ls * 1.0, ca * 0.30 + seed, sa * 0.30], -1); fis = noise(Q * (1.6, 16, 16), 1.0, 3); r = r * (1 + 0.10 * fis + 0.10 * noise(Q * (3, 3, 3), 1.0, 5))
    for u0, a0 in nodes: r = r + 0.055 * gauss(U - u0, 0.10 / Ls) * (0.5 + 0.5 * np.cos(a - rad(a0))) + 0.022 * gauss(U - u0, 0.05 / Ls)
    tip = np.sqrt(clamp((1 - U) * 26)); f1, _, i = worley(Q * (1, 1, 1), 5.0, seed + 2); len_ = smooth(0.24, 0.10, f1) * (i > 0.55); r = (r + 0.010 * len_) * tip
    sl = -1.1 * r * sa * smooth(0.05, 0.0, U) if cut else 0; P = C[:, None] + S[:, None] * (r * ca)[..., None] + N[:, None] * (r * sa)[..., None] - T[:, None] * np.asarray(sl)[..., None] * np.ones_like(U)[..., None]
    col = over(over(mix('#8b7a5c', '#6d5b41', clamp(0.5 + 0.9 * fis)), '#7f8a4c', 0.75 * smooth(0.55, 1.0, U)), '#cdbd97', 0.7 * len_); out = [surface(lambda A, B: (P[..., 0], P[..., 1], P[..., 2]), nu, nv, lambda A, B, _: col, close_v=True, tag=tag, gloss=0.12)]
    if cut:
        ring = P[0]; mid = ring.mean(0)
        def fn(A, B): return tuple(mid[k] + (ring[(B * nv).round().astype(int) % nv, k] - mid[k]) * A for k in range(3))
        out.append(surface(fn, 24, nv, lambda A, B, _: ramp(A, [(0, '#b99a63'), (0.16, '#c9ad78'), (0.22, '#e8d6a8'), (0.80, '#dcc58f'), (0.86, '#8d9a55'), (0.92, '#75613f'), (1, '#6d5b41')]) * (1 + 0.06 * np.sin(A * 40))[..., None], close_v=True, tag=tag + 'cut'))
    return out


# ---------------------------------------------------------------- fruit

SKIN = 0.040                                       # skin thickness, cm


def shape(th, a, L, D, seed, rough=1.0):
    """Berry radius at polar angle th (0 at the stalk) and azimuth a, with its gentle irregularity."""
    r = D / 2 * np.sin(th) ** 0.92 * (1 + 0.045 * np.cos(th)); q = np.stack([-np.cos(th) * 1.2, np.sin(th) * np.cos(a), np.sin(th) * np.sin(a) + seed * 2.3], -1); return r * (1 + 0.050 * noise(q, 1.1, 2) * (0.4 + 0.6 * rough) + 0.016 * rough * noise(q, 3.1, 4))


def sepal(a, seed): return 0.5 * np.abs(np.cos(2.5 * a + seed)) ** 1.4 + 0.5 * (1 - np.abs(np.sin(2.5 * a + seed)))   # five lobes, 0..1


def berry(c, az, L=2.7, D=1.56, cut=False, tilt=0, seed=0, scar=-48, ripe=1.0, tag='berry', nu=230, nv=300):
    """Ripe berry with its calyx, stalk socket and withered style. Axis along +X before placing, stalk end at -X."""
    R = rot(0, tilt, az); c = np.array(c, float); put = lambda P: P @ R.T + c; m = nv // 2 if cut else nv; a0, a1 = (math.pi, TAU) if cut else (0, TAU)
    th = np.linspace(0, math.pi, nu); an = np.linspace(a0, a1, m, endpoint=cut); TH, AN = np.meshgrid(th, an, indexing='ij')
    def at(TH, AN, off=0.0, rough=1.0): r = shape(TH, AN, L, D, seed, rough) + off * np.sin(TH) ** 0.5; return np.stack([-np.cos(TH) * (L / 2 + off), r * np.cos(AN), r * np.sin(AN)], -1)
    loc = at(TH, AN); P = put(loc); n = normals(P, wrap_v=not cut); n = n * np.sign((n * (P - c)).sum(-1).mean()); mott = fbm(loc + seed * 3.1, 0.9, 3)
    k = mix('#b00a0f', '#8a0713', clamp(0.45 + 1.0 * mott)); k = over(k, '#c8310f', 0.55 * smooth(0.55, 0.12, TH) + 0.20 * smooth(0.2, 0.6, mott)); f1, _, i = worley(loc + seed, 5.5, 3); k = over(k, '#d9473a', 0.45 * smooth(0.13, 0.05, f1))
    if ripe < 1: g = mix('#4f7029', '#7d9440', clamp(0.5 + mott)); g = over(g, '#a8b765', 0.6 * smooth(0.13, 0.05, f1)); t = clamp(ripe * 1.30 - 0.30 + (ripe > 0) * (0.45 * mott + 0.10 * np.cos(TH))); k = over(over(g, '#c4570f', smooth(0.15, 0.55, t)), k, smooth(0.45, 1.0, t))
    ns = normals(put(at(TH, AN, 0.0, 0.0)), wrap_v=not cut); ns = ns * np.sign((ns * (P - c)).sum(-1).mean()); sp = np.einsum('ijk,k->ij', ns, HALF) + 0.0035 * noise(loc, 1.6, 6) + 0.0015 * noise(loc, 6, 7); k = over(k, '#d2352b' if ripe > 0.5 else '#9db35a', 0.55 * smooth(0.80, 0.97, sp)); k = over(k, '#fdf0e8', 0.96 * smooth(0.970, 0.988, sp)); back = smooth(0.42, 0.10, n[..., 2]) * smooth(0.35, 0.95, n[..., 0] * 0.66 - n[..., 1] * 0.75); k = over(k, '#d0555a' if ripe > 0.5 else '#a3b368', 0.30 * back)
    out = [surface(lambda A, B: (P[..., 0], P[..., 1], P[..., 2]), nu, m, lambda A, B, _: k, close_v=not cut, tag=tag, gloss=0.74)]
    # calyx: five short pointed lobes pressed to the base
    TC, AC = np.meshgrid(np.linspace(0, 1, 40), np.linspace(a0, a1, 160 if cut else 320, endpoint=cut), indexing='ij'); lob = sepal(AC, seed); reach = 0.32 + 0.38 * lob; tt = TC * reach + 0.002; off = 0.055 * (1 - TC) ** 0.6 + 0.012; Q = put(at(tt, AC, off)); rib = 0.5 + 0.5 * np.cos(5 * AC + seed * 2)
    kc = over(mix('#8b9146', '#6f7a37', TC), '#7a4d2a', 0.75 * smooth(0.62, 1.0, TC)); kc = over(kc, '#a9a95e', 0.35 * rib); out.append(surface(lambda A, B: (Q[..., 0], Q[..., 1], Q[..., 2]), 40, Q.shape[1], lambda A, B, _: kc, close_v=not cut, tag=tag + 'cal', gloss=0.15))
    l = 0.24 if ripe > 0.5 else 0.46; e = put(np.array([[L / 2 - 0.02, 0, 0], [L / 2 + l * 0.45, 0.012, 0.01], [L / 2 + l, 0.07, 0.0]])); out.append(tube(e, lambda q: 0.034 * (1 - 0.55 * q), 30, 12, '#5b3520', tag + 'sty'))
    for a in (0.0, math.pi) if cut else ():         # the knife shows the calyx as a thin green wedge against the skin
        lb = float(sepal(a, seed)); tc = np.linspace(0, 1, 40); te = tc * (0.32 + 0.38 * lb) + 0.002; o = 0.055 * (1 - tc) ** 0.6 + 0.012
        E = np.stack([put(at(te, 0 * te + a, o * q)) for q in np.linspace(0, 1, 6)], 1); out.append(surface(lambda A, B: (E[..., 0], E[..., 1], E[..., 2]), 40, 6, '#a7ad62', tag=tag + 'cal'))
    if cut: out += [halfface(put, L, D, seed, tag, nu)] + seed_mesh(lambda q: put(q - (0, 0, 0.10)), L * 0.70, D * 0.63, scar, seed, tag + 'seed')
    return out


def halfface(put, L, D, seed, tag, nu):
    """Cut face: thin skin, a narrow band of wet translucent pulp, and the bed the seed lies in."""
    def fn(U, V):
        th = U * math.pi; K = V * 2 - 1; r = shape(th, np.where(K < 0, math.pi, 0.0), L, D, seed); x, y = -np.cos(th) * L / 2, K * r; e = np.sqrt((2 * x / L) ** 2 + (2 * y / D) ** 2) + 1e-6; g = np.sqrt((4 * x / L ** 2) ** 2 + (4 * y / D ** 2) ** 2) / e; d = np.minimum((1 - np.abs(K)) * r, (1 - e) / g * 1.02 + 0.0) ; d = np.maximum(np.where(np.abs(K) > 0.995, 0, d), 0)
        q = np.stack([x, y, 0 * x + seed], -1); fn.d, fn.q, fn.e, fn.an = d, q, e, np.arctan2(y * L / D, x); z = -0.030 * smooth(SKIN, 0.14, d) + 0.006 * fbm(q, 3.0, 3) * smooth(0.03, 0.12, d) - 0.05 * smooth(0.18, 0.34, d); W = put(np.stack([x, y, z], -1)); return W[..., 0], W[..., 1], W[..., 2]
    def col(U, V, P):
        d, q = fn.d, fn.q; fib = noise(np.stack([np.cos(fn.an) * 9, np.sin(fn.an) * 9, fn.e * 1.6 + seed], -1), 1.0, 2) * 0.6 + noise(np.stack([np.cos(fn.an) * 22, np.sin(fn.an) * 22, fn.e * 2.4 + seed], -1), 1.0, 4) * 0.4
        k = ramp(d, [(0, '#9c0a10'), (SKIN * 1.05, '#a90f14'), (SKIN * 1.45, '#cf5a4c'), (SKIN * 1.45 + 0.030, '#ebb8a2'), (SKIN * 1.45 + 0.075, '#f3e1cd'), (0.20, '#f5ebda'), (0.27, '#ead8c4'), (0.34, '#c9a88f')]); k = over(k, '#dcc3b0', 0.45 * clamp(0.25 + 1.2 * fib) * smooth(0.06, 0.14, d)); return over(k, '#e6a898', 0.30 * clamp(fbm(q, 1.6, 3, 5) * 2.0) * smooth(0.05, 0.12, d))
    return surface(fn, nu, 220, col, tag=tag + 'cut', gloss=0.3)


def seed_mesh(put, L=1.78, D=0.88, scar=-48, seed=0, tag='seed', nu=220):
    """One seed: glossy dark testa and a broad, dull, pale scar running nearly its whole length. scar = azimuth of its midline (90 faces up).
    Testa and scar are separate meshes that share an exact edge."""
    th = np.linspace(0, math.pi, nu)[:, None]; x = -np.cos(th); edge = 0.60 * clamp(1 - np.abs(x / 0.93) ** 2.2) ** 0.80; edge = edge * (1 + 0.05 * noise(np.stack([x * 3.1, 0 * x + seed, 0 * x], -1)[..., :])) + 0.004; out = []
    def face(da, inn):
        TH = np.broadcast_to(th, da.shape); X = np.broadcast_to(x, da.shape); AN = rad(scar) + da; q = np.stack([X * L / 2, np.sin(TH) * np.cos(AN) * D / 2, np.sin(TH) * np.sin(AN) * D / 2 + seed], -1); ed = (np.abs((da + math.pi) % TAU - math.pi) - edge) * D / 2 * np.sin(TH)
        r = D / 2 * np.sin(TH) ** 1.04 * (1 - 0.05 * smooth(0, -0.03, ed) + 0.030 * gauss(ed, 0.028) + 0.020 * inn * smooth(0, -0.05, ed) * fbm(q * (1.4, 5, 5), 1.0, 3)) * (1 + 0.012 * noise(q, 1.6, 2)); loc = np.stack([X * L / 2 * (1 + 0.02 * np.abs(X) ** 6), r * np.cos(AN), r * np.sin(AN)], -1); return put(loc), q, ed
    P, q, ed = face(edge + (TAU - 2 * edge) * np.linspace(0, 1, 240)[None], 0); n = normals(P); n = n * np.sign((n * (P - put(np.zeros((1, 1, 3))))).sum(-1).mean()); sp = np.einsum('ijk,k->ij', n, HALF) + 0.006 * noise(q, 3, 2)
    k = mix('#2f130a', '#1f0c06', clamp(0.5 + 1.1 * fbm(q, 1.5, 3))); k = over(k, '#4c2110', 0.30 * clamp(fbm(q * (0.6, 4, 4), 1.2, 3, 6) * 2)); k = over(k, '#6e3a20', 0.50 * smooth(0.90, 0.975, sp)); k = over(k, '#fff4e4', 0.95 * smooth(0.976, 0.990, sp)); out.append(surface(lambda A, B: (P[..., 0], P[..., 1], P[..., 2]), nu, 240, lambda A, B, _: k, tag=tag, gloss=0.80))
    Q, q, ed = face(edge * np.linspace(-1, 1, 80)[None], 1); s = mix('#c79d68', '#a97b4a', clamp(0.45 + 1.3 * fbm(q * (1.2, 5, 5), 1.3, 4, 3))); s = over(s, '#7b4f2b', 0.45 * gauss(ed, 0.020)); out.append(surface(lambda A, B: (Q[..., 0], Q[..., 1], Q[..., 2]), nu, 80, lambda A, B, _: s, tag=tag + 'scar', gloss=0.08)); return out


# ---------------------------------------------------------------- the plate

TW = [(-3.30, -5.15, 0.46), (-2.55, -3.75, 0.24), (-1.60, -2.05, 0.22), (-0.85, -0.35, 0.26), (-0.50, 0.90, 0.34)]


def at(u):
    """Point on the twig axis, u = 0 at the cut end, 1 at the bud."""
    from scipy.interpolate import CubicSpline
    p = np.array(TW); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); return CubicSpline(s / s[-1], p)(u)


def plant():
    G = [  # position on the twig, azimuth, length, width, elevation start and end, sweep, roll, twist, seed, tone
        (0.58, -58, 4.9, 1.86, (2, -2), 12, 8, -6, 11.8, -0.08), (0.70, 206, 4.1, 1.75, (3, 0), -14, -9, 8, 12, -0.05), (0.84, -22, 5.1, 2.10, (4, -3), 16, 10, -4, 4, 0.0),
        (0.90, 158, 4.4, 1.80, (12, -6), 14, 170, 10, 5, 0.0), (0.93, 101, 4.7, 1.80, (6, -4), -10, -6, 4, 1, -0.06), (0.95, 24, 5.0, 2.05, (22, -16), 14, 15, -8, 2, -0.02),
        (0.98, 128, 5.0, 1.95, (24, -14), -16, -16, 8, 3, 0.06), (0.99, 60, 5.0, 2.00, (33, -10), 18, 12, -6, 8, 0.03), (1.0, 78, 2.2, 0.66, (58, 30), -10, 24, 0, 6, 0.2), (1.0, 132, 1.7, 0.50, (60, 34), 12, -26, 0, 7, 0.3)]
    out = limb(TW, 0.175, 0.115, [(u, 0 if k % 2 else 180) for k, (u, *_) in enumerate(G[:7])] + [(0.40, 180), (0.52, 0), (0.60, 170)])
    for k, (u, az, L, W, el, sw, ro, tw, sd, tn) in enumerate(G):
        a = rad(az); c = at(u); o = np.array([math.cos(a), math.sin(a), 0]); r = 0.30 if L > 3 else 0.12; out += leaf(c + r * o + (0, 0, 0.045 * k + r * math.tan(rad(max(el[0], 0) * 0.6))), az, L, W, el, sw, ro, tw, 0.30 if L > 3 else 0.55, sd, tn, f'leaf{k}', young=0.0 if L > 3 else 0.9, root=c + 0.06 * o)
    return out


FRUIT = [  # center x y z, azimuth, length, diameter, tilt, ripeness, cut in the section view, scar azimuth, position on the twig
    (1.10, -0.68, 1.22, -17, 3.0, 1.74, 0, 1.0, True, 143, 0.832), (-0.32, -3.12, 1.12, -57, 2.8, 1.64, 0, 1.0, True, 80, 0.605),
    (-2.72, -1.62, 1.08, 199, 2.6, 1.58, 4, 0.92, False, 0, 0.710), (-1.72, 0.52, 0.72, 176, 1.25, 0.74, -8, 0.0, False, 0, 0.930)]


def fruit(cut):
    out = []
    for k, (x, y, z, az, L, D, tilt, ripe, can, sc, u) in enumerate(FRUIT):
        out += berry((x, y, z), az, L, D, cut and can, tilt, k * 0.7 + 1, sc, ripe, f'berry{k}'); a = rad(az); b = np.array([x - math.cos(a) * L / 2, y - math.sin(a) * L / 2, z]); m = at(u); w = 0.6 + 0.4 * D / 1.7
        out.append(tube([m, m + (b - m) * (0.45, 0.45, 0.75), b], lambda q, w=w: (0.078 + 0.036 * smooth(0.55, 1, q) + 0.012 * smooth(0.45, 0.15, q)) * w, 50, 20, lambda U, V, P: mix('#80763f', '#858c49', smooth(0.1, 0.5, U)), f'stalk{k}'))
    return out


def loose():
    out = []
    for k, (x, y, az, sc) in enumerate([(3.05, -4.95, 12, 74), (4.05, -3.85, 118, 205)]):
        R = rot(0, 0, az); out += seed_mesh(lambda P, R=R, x=x, y=y: P @ R.T + (x, y, 0.47), 1.95, 0.97, sc, k * 2.0 + 3, f'loose{k}')
    return out


def whole(): return plant() + fruit(False) + loose(), FRAME
def section(): return plant() + fruit(True) + loose(), FRAME
