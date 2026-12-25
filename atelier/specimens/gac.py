"""Momordica cochinchinensis (Lour.) Spreng., gac. One ripe fruit on the vine with a tendril and a leaf,
and one loose aril torn open over its seed.
Section: the fruit cut lengthwise. Spongy flesh around a core of seeds, each wrapped in an oily red aril."""
from atelier import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
FRAME = (0.0, 0.1, 21.4, 1.09)
SATIN, WET = 0.12, 0.60                           # gloss of skin and flesh, balanced so that leaf and vine print equally dark in both views
A, B = 6.9, 5.1                                   # half length and half width of the fruit, cm
C, RF = (-2.9, -1.75, 3.3), rot(0, 0, -98)        # +x is the blossom end, -x the stalk


def base(th):
    """Bare outline without spines: x, r and the outward normal, th = 0 at the stalk, pi at the tip."""
    def f(t): r = B * np.sin(t) ** 0.94 * (1 + 0.035 * np.cos(t)); x = -A * np.cos(t); return x + 0.42 * np.exp(-(r / 1.0) ** 2) * (t < 1.5) + 0.42 * np.exp(-(r / 0.8) ** 2) * (t > 1.6), r
    t = np.clip(th, 1e-4, math.pi - 1e-4); x, r = f(t); x1, r1 = f(np.clip(t + 0.004, 0, math.pi - 1e-5)); x0, r0 = f(np.clip(t - 0.004, 1e-5, math.pi)); dx, dr = x1 - x0, r1 - r0; n = np.hypot(dx, dr) + 1e-9; return x, r, -dr / n, dx / n


def spine_sites(gap=0.88, seed=3):
    """Random points on the skin pushed apart until they are evenly, but not regularly, spaced."""
    t = np.linspace(0, math.pi, 4000); x, r, _, _ = base(t); ds = np.hypot(np.gradient(x), np.gradient(r)); ar = np.concatenate([[0], np.cumsum((r * ds)[1:])]) * TAU; n = int(ar[-1] / (gap * gap * 0.866)); rng = np.random.default_rng(seed)
    q, a = np.interp(rng.random(n) * ar[-1], ar, t), rng.random(n) * TAU; put = lambda q, a: (lambda b: np.stack([b[0], b[1] * np.cos(a), b[1] * np.sin(a)], 1))(base(q)); P = put(q, a)
    for k in range(60):
        d, i = cKDTree(P).query(P, k=9); v = P[:, None] - P[i[:, 1:]]; P = P + (v / (d[:, 1:, None] + 1e-6) * np.maximum(1.12 * gap - d[:, 1:], 0)[..., None]).sum(1) * 0.22; q = np.interp(P[:, 0], x, t); P = put(q, np.arctan2(P[:, 2], P[:, 1]))
    return P, (0.40 + 0.16 * rng.random(n)) * smooth(0.02, 0.16, q / math.pi) ** 0.7 * smooth(1.0, 0.90, q / math.pi) ** 0.5, 0.31 + 0.06 * rng.random(n)


SITES = spine_sites(); TREE = cKDTree(SITES[0])


def hull(th, a):
    """Skin of the fruit: position, spine height 0..1 and a soft position for the color noise."""
    x, r, nx, nr = base(th); Q = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); d, i = TREE.query(Q, k=3); h = (SITES[1][i] * clamp(1 - d / SITES[2][i]) ** 1.30); j = h.argmax(-1); hh = h.max(-1); rel = hh / np.maximum(np.take_along_axis(SITES[1][i], j[..., None], -1)[..., 0], 0.05)
    o = hh + 0.05 * fbm(Q, 0.35, 3, 2) + 0.02 * fbm(Q, 1.8, 2, 4); rr = r + nr * o; return np.stack([x + nx * o, rr * np.cos(a), rr * np.sin(a)], -1), rel, Q


def skin_color(rel, Q):
    n = fbm(Q, 0.22, 4, 6); c = mix('#cf3610', '#e9621a', clamp(0.40 + 1.25 * n)); c = mix(c, '#b42a14', 0.45 * smooth(0.1, 0.6, fbm(Q, 0.3, 3, 11))); c = mix(c, '#f08a2e', 0.55 * smooth(0.12, 0.75, rel)); c = mix(c, '#93451f', 0.65 * smooth(0.86, 1.0, rel)); f, _, _ = worley(Q, 2.4, 3); c = mix(c, '#f0a046', 0.45 * smooth(0.12, 0.05, f) * (rel < 0.05))
    return mix(c, '#a9a03c', 0.60 * smooth(-5.7, -6.7, Q[..., 0]))


def fruit(cut=False):
    st = {}
    def fn(U, V): a = math.pi + V * math.pi if cut else V * TAU; P, st['r'], st['q'] = hull(U * math.pi, a); return P[..., 0], P[..., 1], P[..., 2]
    return surface(fn, 640, 430 if cut else 860, lambda U, V, P: skin_color(st['r'], st['q']), close_v=not cut, tag='fruit', gloss=SATIN)


# ---------------------------------------------------------------- the cut face

FLESH = [(0, '#b8330f'), (0.035, '#cf4614'), (0.08, '#e67a1d'), (0.30, '#ef9428'), (0.70, '#f3a938'), (0.88, '#f4bd52'), (0.965, '#f2d07a'), (1, '#e0852c')]
CAVX, CAVY = 4.85, 3.42                          # half length and half width of the seed cavity, cm


def cut_face():
    """Flesh, drawn from the center outward to the sliced spines. k runs from 0 at the skin to 1 at the seed cavity."""
    t = np.linspace(0, math.pi, 1500); x, r, _, _ = base(t); tree = cKDTree(np.concatenate([np.stack([x, r], 1), np.stack([x, -r], 1)])); st = {}
    def fn(U, V):
        s = V * 2; sd = np.where(s < 1, 0.0, math.pi); th = np.where(s < 1, s, 2 - s) * math.pi; rim = hull(th[0], sd[0])[0]; x, y = rim[None, :, 0] * U, rim[None, :, 1] * U; br = base(np.arccos(np.clip(-x / A, -1, 1)))[1]; d = tree.query(np.stack([x, y], -1))[0] * np.where(np.abs(y) > br, -1, 1); Q = np.stack([x, y, 0 * x], -1); an = np.arctan2(y * 1.35, x); S = np.stack([np.cos(an), np.sin(an), 0 * an], -1)
        e = np.sqrt((x / CAVX) ** 2 + (y / CAVY) ** 2) * (1 + 0.035 * noise(S, 1.6, 5) + 0.012 * noise(S, 6, 7)); gap = np.maximum(e - 1, 0) * 3.9; k = np.where(e < 1, 1 + (1 - e), d / np.maximum(d + gap, 1e-3)); por = fbm(Q * (1, 1, 0) + 5, 2.6, 4, 3, 0.6); pore = smooth(0.16, 0.42, por) * smooth(0.10, 0.25, k) * smooth(0.97, 0.86, k); fib = np.maximum(0, noise(np.stack([an * 13, k * 0.9, 0 * k], -1), 1.0, 14) - 0.22) * smooth(0.08, 0.3, k) * smooth(1.0, 0.8, k)
        web = np.maximum(0, noise(np.stack([x * 2.6 + 0.35 * np.sin(y * 2), y * 0.55, 0 * x + 9], -1), 1.0, 15)) + 0.6 * np.maximum(0, noise(np.stack([x * 6.0, y * 0.9, 0 * x], -1), 1.0, 16)); st.update(k=k, Q=Q, pore=pore, fib=fib, an=an, web=web); return x, y, -0.05 * smooth(0.0, 0.06, k) + 0.13 * fbm(Q, 0.9, 4, 8) - 0.030 * pore + 0.10 * fib - (0.32 - 0.10 * st['web']) * smooth(0.99, 1.12, k) ** 0.7
    def col(U, V, P):
        k, Q = st['k'], st['Q']; s = noise(np.stack([st['an'] * 16, k * 1.2, 0 * k], -1), 1.0, 4); c = ramp(np.clip(k + 0.05 * s, 0, 1), FLESH) * (1 + 0.10 * s + 0.12 * fbm(Q, 1.1, 3, 9))[..., None]; c = mix(c, '#cf701c', 0.38 * st['pore']); c = mix(c, '#fbdc92', clamp(1.3 * st['fib'])); c = mix(c, '#dfd793', 0.75 * np.exp(-(Q[..., 1] / (0.20 + 0.10 * smooth(-6.0, -4.9, Q[..., 0]))) ** 2) * (Q[..., 0] < 0)); return mix(c, mix(mix('#e2731f', '#f0a23c', clamp(0.35 + 1.3 * fbm(Q * (2.2, 0.8, 1), 1.2, 3, 21))), '#f9d27c', clamp(1.1 * st['web'])), smooth(0.99, 1.05, k))
    return surface(fn, 360, 1200, col, close_v=True, tag='flesh', gloss=WET)


# x, y, z, turn, half length, half width, half thickness; the last column marks the two that the knife passes through
ARILS = [(-3.10, 1.38, -0.12, 126, 1.42, 0.94, 0.74, 0), (-1.72, 1.80, -0.34, 107, 1.50, 0.90, 0.76, 0), (-0.12, 1.92, -0.06, 86, 1.52, 0.96, 0.80, 0), (1.52, 1.80, 0.0, 77, 1.50, 0.90, 0.76, 1), (3.02, 1.30, -0.10, 50, 1.44, 0.98, 0.76, 0),
         (-3.05, -1.42, -0.30, 58, 1.40, 0.92, 0.74, 0), (-1.42, -1.82, 0.0, 79, 1.50, 0.90, 0.77, 1), (0.20, -1.90, -0.30, 95, 1.52, 0.94, 0.78, 0), (1.80, -1.80, -0.06, 104, 1.50, 0.98, 0.78, 0), (3.32, -1.12, -0.32, 131, 1.36, 0.92, 0.72, 0), (-4.02, 0.02, -0.42, 170, 1.02, 0.86, 0.66, 0), (4.02, 0.10, -0.46, 12, 1.00, 0.84, 0.64, 0)]


def aril_color(P, seed):
    n = fbm(P + seed, 0.9, 4); c = mix('#a50d13', '#cf2512', clamp(0.36 + 1.3 * n)); c = mix(c, '#7c0a14', 0.50 * smooth(0.05, 0.5, fbm(P + seed, 0.7, 3, 7))); return mix(c, '#ea6428', 0.30 * smooth(0.25, 0.6, fbm(P * (1, 2.4, 1) + seed, 1.8, 3, 3)))


def aril(i, x, y, z, turn, a, b, c, *_):
    """A soft oily sac around one seed: plump, a little creased lengthwise, squeezed by its neighbors."""
    def bump(D): q = D + 7.3 * i; return 0.17 * noise(q, 1.05, 2) + 0.05 * fbm(q * (1, 2.2, 2.2), 1.5, 3, 5) - 0.055 * np.exp(-((D[..., 1] - 0.22 * np.sin(2.2 * D[..., 0] + i)) / 0.10) ** 2) * (D[..., 2] > 0)
    return ellipsoid((x, y, z), (a, b, c), rot(0, 0, turn) @ rot(9 * math.sin(i * 2.3), 7 * math.cos(i * 1.7), 0), lambda U, V, P: aril_color(P, i * 1.7), bump, 110, f'aril{i}', gloss=0.55)


def cut_aril(i, x, y, z, turn, a, b, *_):
    """An aril and its seed sliced by the knife: red flesh, a dark woody coat, a pale kernel in two halves."""
    def fn(U, V):
        t = V * TAU; S = np.stack([np.cos(t), np.sin(t), 0 * t + 5 * i], -1); r = (np.abs(np.cos(t) / a) ** 2.3 + np.abs(np.sin(t) / b) ** 2.3) ** (-1 / 2.3) * (1 + 0.10 * noise(S, 1.1, 4)) * U; u, v = r * np.cos(t), r * np.sin(t); w = v - 0.05 * np.sin(2.1 * u + i); p = np.arctan2(w / 0.34, u / 0.98); wob = 1 + 0.045 * np.cos(5 * p + i) + 0.030 * np.cos(9 * p + 2.1 * i); k = (np.abs(u / 0.98) ** 2.3 + np.abs(w / 0.36) ** 2.3) ** (1 / 2.3) / wob; e = (np.abs(u / 0.83) ** 2.2 + np.abs(w / 0.205) ** 2.2) ** (1 / 2.2) / wob; fn.k, fn.e, fn.w, fn.u = k, e, w, u; q = np.stack([u, v, 0 * u + i], -1)
        h = 0.10 + 0.05 * fbm(q, 1.2, 3) - 0.62 * smooth(0.84, 1.0, U) ** 1.5 + 0.05 * smooth(1.04, 0.98, k) - 0.05 * smooth(1.05, 0.97, e) - 0.025 * np.exp(-(w / 0.022) ** 2) * (e < 0.85); T = math.radians(turn); return x + u * math.cos(T) - v * math.sin(T), y + u * math.sin(T) + v * math.cos(T), z + h
    def col(U, V, P):
        k, e = fn.k, fn.e; m = mix('#cf2a16', '#a81018', clamp(0.42 + 1.3 * fbm(P + i, 1.5, 3))); m = mix(m, '#f0713e', 0.45 * smooth(1.35, 1.03, k)); m = mix(m, '#8a0f1a', 0.7 * smooth(0.84, 0.97, U)); coat = mix('#3d200f', '#64371a', clamp(0.45 + 1.4 * fbm(P, 3.5, 2, 4))); ker = mix('#f2ecc9', '#d5d8a0', clamp(0.75 * np.exp(-(fn.w / 0.03) ** 2) + 0.8 * smooth(0.80, 1.0, e) + 0.25 * fbm(P, 2, 2)))
        return np.where((e < 1.0)[..., None], ker, np.where((k < 1.0)[..., None], coat, m))
    return surface(fn, 190, 340, col, close_v=True, tag=f'aril{i}', gloss=0.06)


def cord():
    """The loose stringy tissue along the middle, to which the seeds are attached."""
    fib = lambda U, V, P: mix(mix('#ec9430', '#fad27a', clamp(0.5 + 1.3 * noise(np.stack([U * 4, V * 10, 0 * U], -1), 1.0, 3))), '#d8622a', 0.35 * smooth(0.1, 0.5, fbm(P, 1.3, 2, 6)))
    return [tube([(-3.7, 0.12, -0.62), (-2.2, -0.12, -0.36), (-0.8, 0.12, -0.38), (0.7, -0.08, -0.34), (2.2, 0.14, -0.40), (3.7, -0.10, -0.64)], lambda t: 0.27 + 0.07 * np.sin(t * 21) + 0.05 * np.sin(t * 47 + 1), 260, 40, fib, 'cord', gloss=0.4)]


def glint(m, amount=0.85, at=0.982, seed=0):
    """The small window of reflected light that makes an oily surface look wet, painted the way a colorist leaves it blank."""
    v, f = m['v'], m['f']; n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); N = np.stack([sum(np.bincount(f[:, j], n[:, k], len(v)) for j in range(4)) for k in range(3)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; N = np.where(N[:, 2:] < 0, -N, N); H = np.array([-0.30, 0.32, 0.90]); s = N @ (H / np.linalg.norm(H)) + 0.012 * noise(v + seed, 3.0, 2); return {**m, 'c': mix(m['c'], '#ffdccd', amount * smooth(at - 0.007, at + 0.007, s))}


# ---------------------------------------------------------------- loose aril and seed


RIM = [(0, 1.55), (9, 1.45), (19, 1.24), (29, 1.35), (41, 1.31), (51, 1.17), (61, 1.25), (72, 1.17), (79, 1.05), (90, 1.12), (103, 1.02), (117, 1.17), (131, 1.10), (142, 1.27), (152, 1.19), (164, 1.29), (172, 1.40), (181, 1.47), (190, 1.31), (199, 1.17), (213, 1.31), (227, 1.14), (240, 1.20), (252, 1.04), (264, 1.12), (278, 1.02), (291, 1.15), (304, 1.12), (316, 1.29), (329, 1.22), (340, 1.36), (347, 1.29), (354, 1.47)]


def notched_seed(tag='seed'):
    """Flat woody seed, a little head and tail and an uneven, bluntly toothed rim: the 'wooden turtle' of Chinese pharmacy. 2.8 x 2 cm."""
    ang, rad = np.array(RIM).T; rim = PchipInterpolator(np.concatenate([ang - 360, ang, ang + 360]), 0.92 * np.tile(rad, 3)); smooth_rim = PchipInterpolator([-60, 0, 60, 120, 180, 240, 300, 360, 420], 0.92 * np.array([1.19, 1.44, 1.19, 1.14, 1.38, 1.16, 1.13, 1.44, 1.19]))
    def fn(U, V):
        a = V * TAU; top = np.where(U < 0.5, 1.0, -1.0); q = clamp(1 - np.abs(2 * U - 1), 0, 1); d = V * 360; w = smooth(0.35, 0.95, q); R = rim(d) * w + smooth_rim(d) * (1 - w); x, y = R * q * np.cos(a), R * q * np.sin(a); P = np.stack([x, y, 0 * x], -1); warp = P + 0.22 * np.stack([noise(P, 1.6, 3), noise(P, 1.6, 4), 0 * x], -1); f, g, _ = worley(warp, 2.1, 9); net = 1 - (1 - smooth(0.02, 0.24, g - f)) * clamp(0.55 + 1.7 * noise(P, 1.9, 12))
        tooth = clamp((rim(d) - smooth_rim(d)) * 5 + 0.5) * smooth(0.55, 0.85, q); z = 0.27 * np.sqrt(clamp(1 - q ** 3.2)) * (1 - 0.24 * np.exp(-((q - 0.74) / 0.09) ** 2)) + 0.05 * tooth * smooth(1.0, 0.9, q) + 0.095 * (1 - net) * smooth(0.74, 0.55, q) + 0.030 * fbm(P, 3.0, 3, 4) * smooth(1.0, 0.8, q); fn.s = clamp(0.10 + 0.70 * (1 - net) * smooth(0.74, 0.55, q) + 0.45 * tooth); return x, y, top * z
    def col(U, V, P): n = fbm(P, 2.4, 4, 8); c = mix('#4a2c19', '#8f6038', clamp(fn.s + 0.8 * n)); return mix(c, '#c79a62', 0.60 * smooth(0.55, 1.0, fn.s + 0.7 * fbm(P, 5.0, 2, 3)))
    return surface(fn, 190, 480, col, close_v=True, tag=tag, gloss=0.04)


def loose_aril(at, turn, size=1.12):
    """One aril slit open and pushed back like a jacket, so that the toothed seed shows."""
    el = math.radians(40); A, B1, B2 = np.array([math.cos(el), 0, math.sin(el)]), np.array([-math.sin(el), 0, math.cos(el)]), np.array([0, 1.0, 0])
    def fn(U, V):
        a = V * TAU; S = np.stack([np.cos(a), np.sin(a), 0 * a + 3], -1); lip = np.radians(112 + 9 * noise(S, 1.4, 2) + 4 * noise(S, 4.5, 3)); inn = smooth(0.87, 0.95, U); th = np.where(U < 0.89, U / 0.89 * lip, lip - (U - 0.89) / 0.11 * 0.42); D = -np.cos(th)[..., None] * A + (np.sin(th) * np.cos(a))[..., None] * B1 + (np.sin(th) * np.sin(a))[..., None] * B2
        w = (1 + 0.15 * noise(D, 1.2, 4) + 0.05 * fbm(D * (1, 2, 2), 2.0, 3, 6) + 0.05 * np.exp(-((U - 0.86) / 0.045) ** 2)) * (1 - 0.17 * inn); fn.inn = inn; return 1.66 * D[..., 0] * w - 0.18, 1.52 * D[..., 1] * w, 0.95 * D[..., 2] * w
    sac = surface(fn, 230, 260, lambda U, V, P: mix(aril_color(P * 1.2, 5.0), '#ec7f55', 0.75 * fn.inn), close_v=True, tag='sac', gloss=0.55); s = move(notched_seed(), rot(-6, -9, -12), (0.46, 0.0, 0.10)); return [glint(move(sac, rot(0, 0, turn), at, size)), move(s, rot(0, 0, turn), at, size), move(notched_seed('seed2'), rot(0, 0, 128) @ rot(6, 5, 0), (7.75, -8.35, 0.40), 1.06)]


# ---------------------------------------------------------------- vine, tendril, leaf

NODE = np.array([-0.85, 9.35, 0.75])


def vine(cut=False):
    rib = lambda c1, c2, k: lambda U, V, P: mix(c1, c2, 0.5 + 0.5 * np.cos(V * TAU * k)) * (1 + 0.14 * fbm(P, 0.8, 3))[..., None]
    top = np.array(C) + RF @ np.array([-A + 0.40, 0, 0]); out = [tube([(8.9, 10.75, 0.35), (5.4, 10.35, 0.45), (2.2, 10.05, 0.6), tuple(NODE), (-2.35, 9.35, 0.7), (-3.15, 9.9, 0.62)], lambda t: 0.27 + 0.10 * np.exp(-((t - 0.80) / 0.02) ** 2) + 0.02 * np.sin(t * 9), 300, 30, rib('#6f9143', '#9bb35e', 5), 'vine', gloss=0.3)]
    out.append(tube([NODE + (0.0, -0.05, 0.1), NODE + (-0.35, -1.2, 0.9), top + (0.10, 1.5, 0.15), top + (0.02, 0.45, 0.0), top + (0, -0.15, 0)], lambda t: 0.20 + 0.05 * t + 0.10 * smooth(0.90, 1.0, t), 260, 40, rib('#7d9a49', '#a9b765', 5), 'peduncle', gloss=0.3))
    if cut:                                       # the knife takes the end of the stalk with it
        m = out[-1]; v = m['v'].copy(); lim = C[2] + 0.02 + 1.2 * smooth(0.35, 1.15, v[:, 1] - top[1]) ** 1.5; f = smooth(0.0, 0.03, v[:, 2] - lim); v[:, 2] = np.minimum(v[:, 2], lim); out[-1] = {**m, 'v': v, 'c': mix(m['c'], '#dfe0a4', f)}
    t = np.linspace(0, 1, 64); an = math.radians(78) + t ** 0.92 * 3.35 * TAU; rr = 1.06 * (1 - t) ** 0.72 + 0.20 + 0.05 * np.sin(t * 17); cx, cy = -5.75 - 2.35 * t + 0.25 * np.sin(t * 5), 8.95 - 1.75 * t; sp = np.stack([cx + rr * np.cos(an), cy + 0.86 * rr * np.sin(an), 0.42 + 0.20 * np.sin(an + 0.9) - 0.12 * t], 1)
    lead = [tuple(NODE + (-0.05, 0.05, 0.05)), (-1.9, 10.55, 0.80), (-3.3, 10.72, 0.74), (-4.6, 10.25, 0.66)]; out.append(tube(lead + [tuple(q) for q in sp], lambda t: 0.115 - 0.060 * t, 760, 16, lambda U, V, P: mix('#8ba552', '#c0b765', U), 'tendril', gloss=0.3)); return out


OUT = [(0, 9.0), (0.8, 8.45), (2.3, 7.8), (5, 7.1), (9.3, 6.3), (13.3, 5.5), (17, 4.7), (20.5, 3.9), (23.4, 3.3), (26, 3.05), (28.6, 3.25), (31.6, 3.8), (35.6, 4.6), (39.6, 5.4), (43.6, 6.1), (47.6, 6.75), (50.4, 7.2), (52, 7.65), (53.6, 7.1), (57, 6.35), (63, 5.5), (71, 4.75), (84, 4.1), (104, 3.55), (126, 3.05), (146, 2.55), (160, 1.75), (170, 0.85), (175, 0.35)]


def leaf(at, turn, size=0.88):
    ang = np.radians([o[0] for o in OUT]); rad = np.array([o[1] for o in OUT]); Rf = PchipInterpolator(np.concatenate([-ang[:0:-1], ang]), np.concatenate([rad[:0:-1] * 0.97, rad])); lim = ang[-1]
    def edge(a): s = np.abs(a); q = s * 21 / 1.0; return Rf(a) * (1 + 0.030 * np.maximum(0, np.sin(q * 1.9 + 0.6 * np.sin(a * 5))) ** 3 * smooth(0.05, 0.12, s) * smooth(2.9, 2.5, s) + 0.012 * np.sin(a * 23))
    mains, sides = [], []                         # veins as point clouds with a half width
    for d, L, w in ((0, 8.8, 0.085), (52, 7.4, 0.075), (-52, 7.2, 0.075), (104, 3.4, 0.05), (-104, 3.3, 0.05)):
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
    return [m, tube([NODE + (0.05, -0.05, 0.05), NODE + (1.5, -0.42, -0.05), a + (-1.6, 0.72, -0.40), a + (-0.50, 0.24, -0.34), a + (-0.03, 0.05, -0.16), a + rot(0, 0, turn) @ np.array([0.14, 0, -0.20])], lambda t: 0.155 - 0.05 * t, 200, 20, '#93ab5a', 'petiole', gloss=0.3)]


def fixed(cut=False): return vine(cut) + leaf((4.35, 7.55, 0.0), -71, 0.78) + loose_aril((7.35, -4.35, 1.05), -24)
def place(ms): return [move(m, RF, C) for m in ms]
def whole(): return fixed() + place([fruit()]), FRAME


def section():
    whole_ones, cut_ones = [aril(i, *a) for i, a in enumerate(ARILS) if not a[7]], [cut_aril(i, *a) for i, a in enumerate(ARILS) if a[7]]
    return fixed(True) + place([fruit(True), cut_face()] + cord() + cut_ones) + [glint(m, seed=3 * i) for i, m in enumerate(place(whole_ones))], FRAME
