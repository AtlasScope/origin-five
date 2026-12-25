"""Momordica cochinchinensis (Lour.) Spreng., gac. One ripe fruit on the vine with a tendril and a leaf,
and one loose aril torn open over its seed.
Section: the fruit cut lengthwise. Spongy flesh around a core of seeds, each wrapped in an oily red aril."""
from atelier import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
FRAME = (0.0, 0.1, 21.4, 1.09)
A, B = 6.9, 5.1                                   # half length and half width of the fruit, cm
C, RF = (-2.9, -1.75, 3.3), rot(0, 0, -98)        # +x is the blossom end, -x the stalk


def base(th):
    """Bare outline without spines: x, r and the outward normal, th = 0 at the stalk, pi at the tip."""
    def f(t): r = B * np.sin(t) ** 0.94 * (1 + 0.035 * np.cos(t)); x = -A * np.cos(t); return x + 0.42 * np.exp(-(r / 1.0) ** 2) * (t < 1.5) + 0.42 * np.exp(-(r / 0.8) ** 2) * (t > 1.6), r
    t = np.clip(th, 1e-4, math.pi - 1e-4); x, r = f(t); x1, r1 = f(np.clip(t + 0.004, 0, math.pi - 1e-5)); x0, r0 = f(np.clip(t - 0.004, 1e-5, math.pi)); dx, dr = x1 - x0, r1 - r0; n = np.hypot(dx, dr) + 1e-9; return x, r, -dr / n, dx / n


def spine_sites(gap=0.84, seed=3):
    """Random points on the skin pushed apart until they are evenly, but not regularly, spaced."""
    t = np.linspace(0, math.pi, 4000); x, r, _, _ = base(t); ds = np.hypot(np.gradient(x), np.gradient(r)); ar = np.concatenate([[0], np.cumsum((r * ds)[1:])]) * TAU; n = int(ar[-1] / (gap * gap * 0.866)); rng = np.random.default_rng(seed)
    q, a = np.interp(rng.random(n) * ar[-1], ar, t), rng.random(n) * TAU; put = lambda q, a: (lambda b: np.stack([b[0], b[1] * np.cos(a), b[1] * np.sin(a)], 1))(base(q)); P = put(q, a)
    for k in range(60):
        d, i = cKDTree(P).query(P, k=9); v = P[:, None] - P[i[:, 1:]]; P = P + (v / (d[:, 1:, None] + 1e-6) * np.maximum(1.12 * gap - d[:, 1:], 0)[..., None]).sum(1) * 0.22; q = np.interp(P[:, 0], x, t); P = put(q, np.arctan2(P[:, 2], P[:, 1]))
    return P, (0.42 + 0.18 * rng.random(n)) * smooth(0.02, 0.16, q / math.pi) ** 0.7 * smooth(1.0, 0.90, q / math.pi) ** 0.5, 0.43 + 0.06 * rng.random(n)


SITES = spine_sites(); TREE = cKDTree(SITES[0])


def hull(th, a):
    """Skin of the fruit: position, spine height 0..1 and a soft position for the color noise."""
    x, r, nx, nr = base(th); Q = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); d, i = TREE.query(Q, k=3); h = (SITES[1][i] * clamp(1 - d / SITES[2][i]) ** 1.18); j = h.argmax(-1); hh = h.max(-1); rel = hh / np.maximum(np.take_along_axis(SITES[1][i], j[..., None], -1)[..., 0], 0.05)
    o = hh + 0.05 * fbm(Q, 0.35, 3, 2) + 0.02 * fbm(Q, 1.8, 2, 4); rr = r + nr * o; return np.stack([x + nx * o, rr * np.cos(a), rr * np.sin(a)], -1), rel, Q


def skin_color(rel, Q):
    n = fbm(Q, 0.22, 4, 6); c = mix('#cf3812', '#e8661a', clamp(0.42 + 1.25 * n)); c = mix(c, '#ae2413', 0.55 * smooth(0.1, 0.6, fbm(Q, 0.3, 3, 11))); c = mix(c, '#a82a10', 0.45 * smooth(0.28, 0.0, rel)); c = mix(c, '#f08d2c', 0.60 * smooth(0.30, 0.82, rel)); c = mix(c, '#8f4320', 0.60 * smooth(0.88, 1.0, rel))
    return mix(c, '#a9a03c', 0.60 * smooth(-5.7, -6.7, Q[..., 0]))


def fruit(cut=False):
    st = {}
    def fn(U, V): a = math.pi + V * math.pi if cut else V * TAU; P, st['r'], st['q'] = hull(U * math.pi, a); return P[..., 0], P[..., 1], P[..., 2]
    return surface(fn, 640, 430 if cut else 860, lambda U, V, P: skin_color(st['r'], st['q']), close_v=not cut, tag='fruit', gloss=0.40)


# ---------------------------------------------------------------- the cut face

FLESH = [(0, '#b8330f'), (0.035, '#cf4614'), (0.08, '#e67a1d'), (0.30, '#ef9428'), (0.70, '#f3a938'), (0.88, '#f4bd52'), (0.965, '#f2d07a'), (1, '#e0852c')]
CAVX, CAVY = 4.85, 3.42                          # half length and half width of the seed cavity, cm


def cut_face():
    """Flesh, drawn from the center outward to the sliced spines. k runs from 0 at the skin to 1 at the seed cavity."""
    t = np.linspace(0, math.pi, 1500); x, r, _, _ = base(t); tree = cKDTree(np.concatenate([np.stack([x, r], 1), np.stack([x, -r], 1)])); st = {}
    def fn(U, V):
        s = V * 2; sd = np.where(s < 1, 0.0, math.pi); th = np.where(s < 1, s, 2 - s) * math.pi; rim = hull(th[0], sd[0])[0]; x, y = rim[None, :, 0] * U, rim[None, :, 1] * U; br = base(np.arccos(np.clip(-x / A, -1, 1)))[1]; d = tree.query(np.stack([x, y], -1))[0] * np.where(np.abs(y) > br, -1, 1); Q = np.stack([x, y, 0 * x], -1); an = np.arctan2(y * 1.35, x); S = np.stack([np.cos(an), np.sin(an), 0 * an], -1)
        e = np.sqrt((x / CAVX) ** 2 + (y / CAVY) ** 2) * (1 + 0.035 * noise(S, 1.6, 5) + 0.012 * noise(S, 6, 7)); gap = np.maximum(e - 1, 0) * 3.9; k = np.where(e < 1, 1 + (1 - e), d / np.maximum(d + gap, 1e-3)); por = fbm(Q * (1, 1, 0) + 5, 2.6, 4, 3, 0.6); pore = smooth(0.16, 0.42, por) * smooth(0.10, 0.25, k) * smooth(0.97, 0.86, k); fib = np.maximum(0, noise(np.stack([an * 13, k * 0.9, 0 * k], -1), 1.0, 14) - 0.22) * smooth(0.08, 0.3, k) * smooth(1.0, 0.8, k)
        st.update(k=k, Q=Q, pore=pore, fib=fib, an=an); return x, y, -0.05 * smooth(0.0, 0.06, k) + 0.13 * fbm(Q, 0.9, 4, 8) - 0.045 * pore + 0.10 * fib - 0.60 * smooth(1.0, 1.10, k)
    def col(U, V, P):
        k, Q = st['k'], st['Q']; s = noise(np.stack([st['an'] * 16, k * 1.2, 0 * k], -1), 1.0, 4); c = ramp(np.clip(k + 0.05 * s, 0, 1), FLESH) * (1 + 0.10 * s + 0.12 * fbm(Q, 1.1, 3, 9))[..., None]; c = mix(c, '#cf701c', 0.55 * st['pore']); c = mix(c, '#fbdc92', clamp(1.3 * st['fib'])); return mix(c, '#d2491c', smooth(1.0, 1.05, k))
    return surface(fn, 380, 1240, col, close_v=True, tag='flesh', gloss=0.35)


def cells():
    """Seeds lie in two loose rows. Each aril swells until it meets its neighbors, like a cell in a foam."""
    ac, bc = CAVX - 0.12, CAVY - 0.06; rng = np.random.default_rng(6); P = np.array([(-3.9, 0.5), (-2.9, -1.6), (-1.9, 1.7), (-0.8, -1.7), (0.1, 1.7), (1.2, -1.7), (2.0, 1.6), (3.0, -1.3), (3.8, 0.7), (-4.0, -0.7)]); G = rng.uniform(-1, 1, (9000, 2)) * (ac, bc); G = G[(G[:, 0] / ac) ** 2 + (G[:, 1] / bc) ** 2 < 1]
    for _ in range(12): k = cKDTree(P * (1, 0.86)).query(G * (1, 0.86))[1]; P = P * 0.4 + 0.6 * np.array([G[k == i].mean(0) for i in range(len(P))])
    P = P + rng.normal(size=P.shape) * 0.10; a = np.linspace(0, TAU, 220, endpoint=False); E = np.stack([np.cos(a), np.sin(a)], 1); out = []
    for i, p in enumerate(P):
        T = []
        for j, q in enumerate(P):
            if i != j: d = q - p; e = E @ d; T.append(np.where(e > 1e-3, d @ d / (2 * np.maximum(e, 1e-3)), 99))
        qa, qb, qc = (E[:, 0] / ac) ** 2 + (E[:, 1] / bc) ** 2, 2 * (E[:, 0] * p[0] / ac ** 2 + E[:, 1] * p[1] / bc ** 2), (p[0] / ac) ** 2 + (p[1] / bc) ** 2 - 1; T.append((-qb + np.sqrt(np.maximum(qb * qb - 4 * qa * qc, 0))) / (2 * qa)); R = (np.array(T) ** -4.4).sum(0) ** (-1 / 4.4); S = np.stack([np.cos(a), np.sin(a), 0 * a + 7 * i], -1); out.append((p, a, R * 1.15 * (1 + 0.15 * noise(S, 1.0, 4) + 0.03 * noise(S, 3.4, 5))))
    return out


def aril_color(P, seed, extra=0):
    n = fbm(P + seed, 0.9, 4); c = mix('#ad1010', '#d42c14', clamp(0.36 + 1.3 * n)); c = mix(c, '#7f0c16', 0.50 * smooth(0.05, 0.5, fbm(P + seed, 0.7, 3, 7))); return mix(c, '#ea6a34', 0.35 * smooth(0.25, 0.6, fbm(P * (1, 2.4, 1) + seed, 1.8, 3, 3)))


def aril(i, p, a, R):
    def fn(U, V):
        r = np.interp(V * TAU, a, R, period=TAU) * U * 0.985; x, y = p[0] + r * np.cos(V * TAU), p[1] + r * np.sin(V * TAU); q = np.stack([x, y, 0 * x + i], -1); w = clamp(1 - U ** 2.2) ** 0.60; z = -0.52 + 1.10 * w * (1 + 0.16 * math.sin(i * 2.3)) + (0.45 * noise(q, 0.62, 2) + 0.17 * fbm(q * (1, 1.6, 1), 1.35, 3, 5)) * w; return x, y, z
    return surface(fn, 90, 200, lambda U, V, P: mix(aril_color(P, i * 1.7), '#7a0f14', 0.45 * smooth(0.80, 1.0, U)), close_v=True, tag=f'aril{i}', gloss=0.90)


def cut_aril(i, p, a, R, turn, hl=1.14, hw=0.44):
    """An aril and its seed sliced by the knife."""
    c, s = math.cos(turn), math.sin(turn)
    def shape(x, y):
        u, v = (x * c + y * s) / hl, (-x * s + y * c) / hw; an = np.arctan2(v, u); return (np.abs(u) ** 2.7 + np.abs(v) ** 2.7) ** (1 / 2.7) / (1 + 0.035 * np.cos(an * 7 + i)), u, v
    def fn(U, V): r = np.interp(V * TAU, a, R, period=TAU) * U * 0.985; x, y = r * np.cos(V * TAU), r * np.sin(V * TAU); k, u, v = shape(x, y); fn.k, fn.v, fn.u = k, v, u; q = np.stack([x, y, 0 * x + i], -1); z = 0.08 + 0.06 * fbm(q, 1.2, 3) - 0.60 * smooth(0.90, 1.0, U) - 0.06 * smooth(1.10, 1.0, k) + 0.08 * smooth(1.0, 0.93, k) - 0.05 * smooth(0.76, 0.70, k) - 0.02 * np.exp(-(v / 0.05) ** 2) * (k < 0.7); return p[0] + x, p[1] + y, z
    def col(U, V, P):
        k = fn.k; m = mix('#d2361c', '#b01a14', clamp(0.45 + 1.2 * fbm(P + i, 1.6, 3))); m = mix(m, '#8c1014', smooth(0.86, 0.98, U)); m = mix(m, '#ee7a44', 0.5 * smooth(1.25, 1.05, k)); s = np.where((k > 0.73)[..., None], mix('#4c2b18', '#80532f', smooth(0.86, 0.75, k)), mix('#ecebc6', '#d3d79c', clamp(0.2 + 0.8 * np.exp(-(fn.v / 0.09) ** 2) + 0.4 * fbm(P, 2, 2)))); return np.where((k < 1.0)[..., None], s, m)
    return surface(fn, 170, 300, col, close_v=True, tag=f'aril{i}', gloss=0.6)


# ---------------------------------------------------------------- loose aril and seed


def notched_seed(tag='seed', color=('#58402f', '#967250')):
    """Flat woody seed with a coarsely toothed rim and a sculptured face: the 'wooden turtle' of Chinese pharmacy."""
    def fn(U, V):
        a = V * TAU; top = np.where(U < 0.5, 1.0, -1.0); q = clamp(1 - np.abs(2 * U - 1), 0, 1); tooth = 0.5 + 0.5 * np.cos(a * 12 + 0.8 * np.sin(a * 2)); R = 1 + 0.115 * (tooth - 0.5) - 0.05 * np.cos(2 * a); x, y = 1.32 * R * q * np.cos(a), 1.16 * R * q * np.sin(a); P = np.stack([x, y, 0 * x], -1); f, g, _ = worley(P, 1.9, 5); net = smooth(0.0, 0.16, g - f)
        ring = np.exp(-((q - 0.80) / 0.07) ** 2) * (0.7 + 0.5 * tooth); z = 0.30 * np.sqrt(clamp(1 - q ** 3.2)) * (1 - 0.25 * smooth(0.6, 0.95, q)) + 0.055 * ring + 0.045 * net * smooth(0.75, 0.6, q); fn.s = clamp(0.25 + 0.5 * net * smooth(0.75, 0.6, q) + 0.7 * ring); return x, y, top * z
    return surface(fn, 170, 260, lambda U, V, P: mix(*color, clamp(fn.s + 0.6 * fbm(P, 2.2, 3))), close_v=True, tag=tag, gloss=0.35)


def loose_aril(at, turn, size=1.16):
    """A soft oily sac, torn at one end so that the toothed seed shows."""
    def fn(U, V):
        a = V * TAU; S = np.stack([np.cos(a), np.sin(a), 0 * a + 3], -1); lip = np.radians(90 + 30 * noise(S, 1.3, 2) + 9 * noise(S, 4.5, 3)); inn = smooth(0.86, 0.94, U); th = np.where(U < 0.88, U / 0.88 * lip, lip - (U - 0.88) / 0.12 * 0.35); D = np.stack([-np.cos(th), np.sin(th) * np.cos(a), np.sin(th) * np.sin(a)], -1); k = 1 + 0.13 * fbm(D * 1.0, 1.3, 3, 4) + 0.05 * fbm(D * (1, 1, 1), 3.4, 3, 6) + 0.07 * np.exp(-((U - 0.86) / 0.05) ** 2); fn.inn = inn; w = k * (1 - 0.13 * inn); return 1.78 * D[..., 0] * w, 1.55 * D[..., 1] * w, 0.92 * D[..., 2] * w
    sac = surface(fn, 230, 260, lambda U, V, P: mix(aril_color(P * 1.2, 5.0), '#ee8a5c', 0.6 * fn.inn), close_v=True, tag='sac', gloss=0.85); s = move(notched_seed(), rot(-10, -8, 14), (0.42, 0.02, 0.05)); return [move(m, rot(0, 0, turn), at, size) for m in (sac, s)] + [move(notched_seed('seed2'), rot(0, 0, 150) @ rot(6, 5, 0), (7.55, -9.35, 0.42), 1.04)]


# ---------------------------------------------------------------- vine, tendril, leaf

NODE = np.array([-0.85, 9.35, 0.75])


def vine():
    rib = lambda c1, c2, k: lambda U, V, P: mix(c1, c2, 0.5 + 0.5 * np.cos(V * TAU * k)) * (1 + 0.14 * fbm(P, 0.8, 3))[..., None]
    top = np.array(C) + RF @ np.array([-A + 0.40, 0, 0]); out = [tube([(8.9, 10.75, 0.35), (5.4, 10.35, 0.45), (2.2, 10.05, 0.6), tuple(NODE), (-2.35, 9.35, 0.7), (-3.15, 9.9, 0.62)], lambda t: 0.27 + 0.10 * np.exp(-((t - 0.80) / 0.02) ** 2) + 0.02 * np.sin(t * 9), 300, 30, rib('#6f9143', '#9bb35e', 5), 'vine', gloss=0.3)]
    out.append(tube([NODE + (0.0, -0.05, 0.1), NODE + (-0.35, -1.2, 0.9), top + (0.10, 1.5, 0.15), top + (0.02, 0.45, 0.0), top + (0, -0.15, 0)], lambda t: 0.20 + 0.05 * t + 0.10 * smooth(0.90, 1.0, t), 180, 26, rib('#7d9a49', '#a9b765', 5), 'peduncle', gloss=0.3))
    t = np.linspace(0, 1, 64); an = math.radians(78) + t ** 0.92 * 3.35 * TAU; rr = 1.06 * (1 - t) ** 0.72 + 0.20 + 0.05 * np.sin(t * 17); cx, cy = -5.75 - 2.35 * t + 0.25 * np.sin(t * 5), 8.95 - 1.75 * t; sp = np.stack([cx + rr * np.cos(an), cy + 0.86 * rr * np.sin(an), 0.42 + 0.20 * np.sin(an + 0.9) - 0.12 * t], 1)
    lead = [tuple(NODE + (-0.05, 0.05, 0.05)), (-1.9, 10.55, 0.80), (-3.3, 10.72, 0.74), (-4.6, 10.25, 0.66)]; out.append(tube(lead + [tuple(q) for q in sp], lambda t: 0.115 - 0.060 * t, 760, 16, lambda U, V, P: mix('#8ba552', '#c0b765', U), 'tendril', gloss=0.3)); return out


OUT = [(0, 8.7), (1.2, 8.15), (4, 7.0), (9, 5.9), (15, 5.05), (21, 4.35), (26, 4.02), (31, 4.35), (37, 5.2), (43, 6.1), (48, 6.75), (50.5, 7.15), (52, 7.35), (53.5, 7.0), (57, 6.2), (63, 5.35), (72, 4.65), (86, 4.05), (104, 3.55), (126, 3.05), (146, 2.55), (160, 1.75), (170, 0.85), (175, 0.35)]


def leaf(at, turn, size=0.88):
    ang = np.radians([o[0] for o in OUT]); rad = np.array([o[1] for o in OUT]); Rf = PchipInterpolator(np.concatenate([-ang[:0:-1], ang]), np.concatenate([rad[:0:-1] * 0.97, rad])); lim = ang[-1]
    def edge(a): s = np.abs(a); q = s * 21 / 1.0; return Rf(a) * (1 + 0.030 * np.maximum(0, np.sin(q * 1.9 + 0.6 * np.sin(a * 5))) ** 3 * smooth(0.05, 0.12, s) * smooth(2.9, 2.5, s) + 0.012 * np.sin(a * 23))
    mains, sides = [], []                         # veins as point clouds with a half width
    for d, L, w in ((0, 8.5, 0.085), (52, 7.1, 0.075), (-52, 6.9, 0.075), (104, 3.4, 0.05), (-104, 3.3, 0.05)):
        t = np.linspace(0, 1, 400); th = np.radians(d) * (1 + 0.10 * (1 - t) ** 2 * (d != 0)); mains.append(np.stack([L * t * np.cos(th), L * t * np.sin(th), w * (1 - 0.75 * t)], 1)); n = 7 if abs(d) < 90 else 3
        for j in range(n):
            for sg in (1, -1):
                t0 = (j + 0.75 + 0.35 * (sg > 0)) / (n + 0.9); s = np.linspace(0, 1, 160) * 3.4 * (1 - 0.5 * t0); g = np.radians(d + sg * (50 - 4 * j)); bend = -sg * 0.13 * s ** 1.5; o = np.array([L * t0 * math.cos(math.radians(d)), L * t0 * math.sin(math.radians(d))]); q = o + np.stack([s * np.cos(g + bend * 0.5), s * np.sin(g + bend * 0.5)], 1); an, r = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1]); bis = {0: 26, 52: 78, 104: 180}[abs(d)]; lo = {0: 0, 52: 26, 104: 78}[abs(d)]
                ok = (r < 0.93 * Rf(np.clip(an, -lim, lim))) & (np.abs(np.degrees(an)) < bis) & (np.abs(np.degrees(an)) >= lo - (d == 0)); k = np.argmin(ok) if not ok.all() else len(ok)
                if k > 8: sides.append(np.concatenate([q[:k], (0.042 * (1 - 0.6 * s[:k] / s[-1]))[:, None]], 1))
    M, S = np.concatenate(mains), np.concatenate(sides); tm, ts = cKDTree(M[:, :2]), cKDTree(S[:, :2])
    def fn(U, V):
        a = (V * 2 - 1) * lim; r = edge(a) * U ** 0.72; x, y = r * np.cos(a), r * np.sin(a); q = np.stack([x, y], -1); dm, im = tm.query(q); ds, i_s = ts.query(q); fn.m, fn.s = np.exp(-(dm / M[im, 2]) ** 2), np.exp(-(ds / S[i_s, 2]) ** 2) * smooth(0.03, 0.10, dm); fn.u, fn.d = U, ds; Q = np.stack([x, y, 0 * x], -1)
        z = 0.95 - 0.011 * r ** 2 + 0.42 * smooth(0, 1.5, dm) + 0.16 * noise(Q, 0.42, 5) + 0.17 * np.sin(a * 8.5 + 0.5) * U ** 4 + 0.05 * smooth(0, 0.35, ds) - 0.05 * fn.m - 0.02 * fn.s; return x, y, np.maximum(z, 0.06)
    def col(U, V, P):
        n = fbm(P, 0.45, 4, 6); c = mix('#47803a', '#71a04c', clamp(0.40 + 1.2 * n)); c = mix(c, '#a5b054', 0.35 * smooth(0.90, 1.0, fn.u) + 0.25 * smooth(0.25, 0.6, fbm(P, 0.35, 3, 13))); c = mix(c, '#9dbd6c', clamp(0.75 * fn.s)); return mix(c, '#cbd68f', clamp(0.95 * fn.m))
    m = move(surface(fn, 300, 760, col, tag='leaf', gloss=0.4), rot(0, 0, turn), at, size); a = np.array(at) + (0, 0, 0.95 * size)
    return [m, tube([NODE + (0.05, -0.05, 0.05), NODE + (1.5, -0.35, 0.55), a + (-1.5, 0.75, 0.25), a + (-0.02, 0.10, 0.03), a + rot(0, 0, turn) @ np.array([0.35, 0, 0.0])], lambda t: 0.155 - 0.05 * t, 160, 20, '#93ab5a', 'petiole', gloss=0.3)]


def fixed(): return vine() + leaf((3.75, 7.20, 0.0), -84) + loose_aril((5.75, -5.55, 1.05), -24)
def place(ms): return [move(m, RF, C) for m in ms]
def whole(): return fixed() + place([fruit()]), FRAME


def section():
    cs = cells(); cutting = {4: math.radians(82), 5: math.radians(104)}; ar = [cut_aril(i, *c, cutting[i]) if i in cutting else aril(i, *c) for i, c in enumerate(cs)]; return fixed() + place([fruit(True), cut_face()] + ar), FRAME
