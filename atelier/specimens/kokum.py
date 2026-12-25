"""Garcinia indica (Thouars) Choisy, kokum. One ripe fruit on its twig, one loose fruit seen from the
stalk end with its four-part calyx, a leaf, and two dried rinds (the part that is cooked with).
Section: the hanging fruit is cut lengthwise through its axis, the loose fruit across it."""
from atelier import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
FRAME = (-0.02, 0.67, 11.0, 1.0)
CA, CB = (-2.32, 0.62, 1.94), (1.62, 0.28, 1.67)      # centers of the hanging and the loose fruit
RA, RB = rot(0, 0, -78), rot(0, 0, -62) @ rot(0, 64, 0)   # +x is the tip of the fruit, -x the stalk


def profile(a, b, dimple, n=64):
    """Slightly flattened globe, dimpled where the stalk sits. Runs from the stalk (-x) to the tip (+x)."""
    th = np.linspace(0, math.pi, n); r = b * np.sin(th) ** 0.90; r[0] = r[-1] = 0; x = -a * np.cos(th)
    return np.stack([x + dimple * np.exp(-(r / (0.30 * b)) ** 2) * (th < 1.5) - 0.06 * np.exp(-(r / (0.18 * b)) ** 2) * (th > 1.6), r], 1)


PA, PB = profile(1.76, 1.93, 0.17), profile(1.60, 1.73, 0.20)


class Skin:
    """Arc-length lookup on a fruit profile, for parts that sit on the skin."""
    def __init__(s, p):
        d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s.len = d[-1]; s.fx, s.fr = PchipInterpolator(d, p[:, 0]), PchipInterpolator(d, p[:, 1])
    def at(s, d):
        e = 0.03; dx, dr = s.fx(d + e) - s.fx(d - e), s.fr(d + e) - s.fr(d - e); n = np.hypot(dx, dr) + 1e-9; return s.fx(d), np.maximum(s.fr(d), 0), -dr / n, dx / n


def skin(P, a, t):
    f, _, i = worley(P, 2.6, 4); return 0.055 * fbm(P, 0.55, 3, 1) + 0.020 * np.cos(a * 4 + 0.6) * np.sin(t * math.pi) ** 2 + 0.012 * smooth(0.13, 0.04, f)


def skin_color(U, V, P):
    n = fbm(P, 0.42, 4, 2); f, _, i = worley(P, 2.6, 4); c = mix('#96222f', '#5c1f3d', clamp(0.40 + 1.25 * n + 0.34 * (U - 0.4)))
    c = mix(c, '#b8472c', 0.62 * smooth(0.26, 0.03, U + 0.12 * n)); c = mix(c, '#a87389', 0.22 * smooth(-0.05, 0.55, fbm(P, 1.1, 4, 9)))
    g = fbm(P * (0.5, 3, 3), 1.4, 3, 12); c = mix(c, '#b99350', 0.38 * smooth(0.30, 0.55, g) * smooth(0.45, 0.10, U))   # dried latex stains near the stalk
    return mix(c, '#cf8d76', 0.70 * smooth(0.10, 0.045, f))


# ---------------------------------------------------------------- calyx, stalk, tip


def sepal(sk, az, L, W, lift, under, seed, tag):
    """Thick, hooded little sepal lying in the stalk pit."""
    def shape(p, q):
        w = W / 2 * np.where(p > 0.50, np.sqrt(clamp(1 - ((p - 0.50) / 0.50) ** 2)) ** 0.85, 0.62 + 0.38 * np.sin(clamp(p / 0.50) * math.pi / 2)) * (1 + 0.05 * np.sin(p * 9 + seed)); x, r, nx, nr = sk.at(0.10 + p * L)
        th = 0.092 * np.sqrt(clamp(1 - np.abs(q) ** 3)) * np.sqrt(clamp(1 - p ** 7)) * (1 - 0.25 * p); off = 0.095 + under + lift * p ** 1.8 - 0.05 * q * q * (1 - 0.5 * p) + 0.02 * np.sin(q * 5 + seed) * p - 0.022 * np.exp(-(q / 0.16) ** 2) * smooth(0.95, 0.4, p); return w, x, r, nx, nr, th, off
    def fn(U, V):
        a = V * TAU; q = np.cos(a); w, x, r, nx, nr, th, off = shape(U, q); off = off + np.sin(a) * th; y = r + nr * off; fn.q = q; z = q * w; return x + nx * off, y * math.cos(az) - z * math.sin(az), y * math.sin(az) + z * math.cos(az)
    def col(U, V, P):
        c = mix('#adb25a', '#c9a252', clamp(0.20 + 0.6 * U ** 2 + 0.9 * fbm(P + seed, 2.6, 3))); return mix(c, '#94603c', 0.55 * smooth(0.82, 1.0, np.maximum(np.abs(fn.q) ** 4, U ** 1.5)))
    return surface(fn, 70, 72, col, close_v=True, tag=tag, gloss=0.3)


def calyx(p, turn=0.0, keep=(0, 1, 2, 3)):
    """Two pairs of sepals set crosswise; the outer pair (0, 1) overlaps the inner."""
    sk = Skin(p); G = [(0, 0.62, 0.60, 0.13, 0.05), (180, 0.58, 0.58, 0.11, 0.05), (90, 0.64, 0.64, 0.09, 0.0), (270, 0.62, 0.62, 0.09, 0.0)]; return [sepal(sk, math.radians(G[k][0] + turn), *G[k][1:], k * 2.1, f'sepal{k}') for k in keep]


def button(p):
    """Dried remains of the stigma: a little lobed disc on the tip."""
    x = p[-1][0]; lob = lambda D: 0.14 * np.cos(np.arctan2(D[..., 2], D[..., 1]) * 6) * smooth(0.95, 0.4, np.abs(D[..., 0])) - 0.25 * smooth(0.9, 1.0, D[..., 0])
    return [ellipsoid((x + 0.05, 0, 0), (0.12, 0.20, 0.20), None, lambda U, V, P: mix('#9a7048', '#62403a', smooth(0.04, 0.17, np.hypot(P[..., 1], P[..., 2]))), lob, 50, 'button')]


def stub(p):
    """What is left of the stalk on the loose fruit, with its pale scar."""
    x = p[0][0]; m = tube([(x + 0.10, 0, 0), (x - 0.06, 0.01, 0), (x - 0.20, 0.02, 0.01)], lambda t: 0.135 + 0.02 * t, 40, 30, lambda U, V, P: mix(mix('#8d8a4b', '#6f5a3c', U), '#d6bd86', smooth(0.92, 0.97, U)), 'stub', gloss=0.2); return [m]


# ---------------------------------------------------------------- twig and leaf

NODE = np.array([-2.62, 3.34, 1.62])


def twig():
    bark = lambda U, V, P: mix(mix('#7a6143', '#90834e', smooth(0.35, 0.9, U)), '#5d4a3a', clamp(0.25 + 1.1 * fbm(P * (1, 1, 1), 2.2, 4)) * 0.6)
    rad = lambda t: 0.165 - 0.02 * t + 0.050 * np.exp(-((t - 0.88) / 0.045) ** 2) + 0.040 * np.exp(-((t - 0.34) / 0.02) ** 2) + 0.010 * np.sin(t * 70) * np.sin(t * 23)
    out = [tube([(-4.62, 5.12, 0.24), (-4.05, 4.66, 0.34), (-3.35, 4.02, 0.92), NODE, NODE + (0.10, -0.32, 0.16)], rad, 260, 28, bark, 'twig', gloss=0.2)]
    out.append(tube([NODE + (-0.02, 0.02, 0), NODE + (-0.26, -0.04, 0.05), NODE + (-0.44, -0.16, 0.08)], lambda t: 0.105 + 0.015 * t, 40, 20, lambda U, V, P: mix('#9aa35a', '#d8cb93', smooth(0.90, 0.96, U)), 'scar', gloss=0.25))
    return out


def stalk(cut=False):
    """Fruit stalk, short and thick, in the frame of the fruit so that the knife can pass through it."""
    q = (NODE - CA) @ RA; pts = [(PA[0][0] + 0.02, 0, 0), (PA[0][0] - 0.16, 0.0, 0), (q[0] + 0.34, q[1] * 0.6, q[2] * 0.6), tuple(q)]; m = tube(pts, lambda t: 0.165 - 0.015 * np.sin(t * math.pi) + 0.02 * t, 120, 30, lambda U, V, P: mix('#a3a358', '#807644', clamp(0.5 + fbm(P, 2.4, 3))), 'stalk', gloss=0.25)
    if cut:
        v = m['v'].copy(); face = 0.012 + 0.9 * clamp(PA[0][0] - 0.30 - v[:, 0]); top = v[:, 2] > face; off = np.abs(v[:, 1]) / 0.165; v[top, 2] = face[top]; m['v'] = v; m['c'] = np.where(top[:, None], ramp(off, [(0, '#efe2b0'), (0.45, '#e6d89c'), (0.55, '#c9c07a'), (0.85, '#b9b56a'), (1, '#8f9350')]), m['c'])
    return [m]


def leaf(L=6.75, W=2.72):
    """Leathery, glossy, smooth-edged; the side veins are fine and arch forward before the margin."""
    NV = 11.0; peak = 0.53 ** 1.0 * 0.47 ** 0.86
    def fn(U, V):
        x, s = U, V * 2 - 1; k = np.abs(s); o = clamp(x) ** 1.0 * clamp(1 - x) ** 0.86 / peak; o = np.minimum(o, 1.02) * (1 - 0.20 * smooth(0.86, 0.985, x)) + 0.028 * (1 - x) ** 8
        w = W / 2 * o * (1 + 0.012 * np.sin(x * 19 + 2 * np.sign(s)) + 0.03 * np.sign(s) * np.sin(x * math.pi)); y = s * w; phi = 0.62 * (x - 0.10) - 0.20; X = L * (x - 0.07 * (x - 0.1) ** 2); Y = 0.62 * L * 0.5 * (x - 0.10) ** 2 - 0.20 * L * x; phi = np.arctan(0.62 * (x - 0.10) - 0.20)
        q = (x - (0.42 * k + 0.50 * k ** 3) * w / L) * NV + 0.5 * (s > 0) + 0.06 * np.sin(x * 14 + s); ph = np.abs(q - np.round(q)); fade = smooth(0.03, 0.10, k) * smooth(0.99, 0.78, k); fn.vein = np.exp(-(ph / 0.040) ** 2) * fade; q3 = q * 4; fn.fine = np.exp(-((q3 - np.round(q3)) / 0.13) ** 2) * fade; fn.mid = np.exp(-(y / (0.070 * (1 - 0.60 * x))) ** 2); fn.k = k
        z = 0.14 + 1.30 * clamp(1 - x * 1.7) ** 1.7 + 0.34 * k ** 1.2 * o * (1 - 0.25 * (s > 0)) + 0.06 * np.sin(x * 9 + 1.3 * s) * k ** 2 + 0.020 * np.sin(ph * math.pi) * fade - 0.050 * fn.mid - 0.010 * fn.vein + 0.22 * smooth(0.80, 1, x) + 0.04 * noise(np.stack([X, y, 0 * X], -1), 0.7, 5)
        return X - np.sin(phi) * y, Y + np.cos(phi) * y, z
    def col(U, V, P):
        n = fbm(P, 0.8, 4, 6); c = mix('#3c7236', '#629546', clamp(0.40 + 1.2 * n)); c = mix(c, '#93a94e', 0.55 * smooth(0.93, 1.0, fn.k)); c = mix(c, '#8db062', clamp(0.62 * fn.vein + 0.12 * fn.fine)); return mix(c, '#cfd58f', 0.92 * fn.mid)
    m = surface(fn, 520, 300, col, tag='leaf', gloss=0.62); m = move(m, rot(0, 0, 9), (-1.62, 3.66, 0.0)); b = m['v'].reshape(520, 300, 3)[2].mean(0)
    return [m, tube([NODE + (0.02, 0.0, 0.0), NODE + (0.42, 0.22, 0.03), b + (0.14, 0.0, -0.01)], lambda t: 0.115 - 0.040 * t, 80, 18, lambda U, V, P: mix('#8c9650', '#b4bb6c', U), 'petiole', gloss=0.3)]


# ---------------------------------------------------------------- dried rind


def leather(mid, seed, tag, thick=0.075, power=0.7):
    """Close a sheet mid(p, q) -> (point, relief, ridge) into a shell with a real rim, and color it like dried rind."""
    def fn(U, V):
        a = V * TAU; side = np.where(U < 0.5, 1.0, -1.0); rho = clamp(1 - np.abs(2 * U - 1), 0, 1) ** power; p, q = rho * np.cos(a), rho * np.sin(a); e = 3e-3; M, h, rid = mid(p, q); du = (mid(p + e, q)[0] - M) / e; dv = (mid(p, q + e)[0] - M) / e; N = np.cross(du, dv); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
        P = M + N * (h + side * thick * np.sqrt(clamp(1 - rho ** 16)))[..., None]; fn.side, fn.rid, fn.rho = side, rid, rho; return P[..., 0], P[..., 1], P[..., 2]
    def col(U, V, P):
        n = fbm(P + seed, 1.4, 4); inner = mix('#a23a40', '#d07a5c', clamp(0.35 + 1.5 * n)); outer = mix('#5a2c42', '#7e4150', clamp(0.5 + 1.2 * n)); c = np.where((fn.side > 0)[..., None], inner, outer); c = mix(c, '#44243a', 0.45 * smooth(0.70, 0.15, fn.rid)); c = mix(c, '#b98380', 0.30 * smooth(0.86, 1.0, fn.rid)); return mix(c, '#6a323c', 0.7 * smooth(0.93, 1.0, fn.rho))
    return surface(fn, 300, 380, col, close_v=True, tag=tag, gloss=0.45)


def cup(p, q, size=1.12, seed=1.0):
    """Half a rind dried into a shallow dish with its rim rolling in."""
    rho = np.hypot(p, q); a = np.arctan2(q, p); S = np.stack([np.cos(a), np.sin(a), 0 * a + seed], -1); edge = 1 + 0.11 * noise(S, 1.6, 1) + 0.025 * noise(S, 5.0, 2); ph = rho * edge * np.radians(84 + 26 * np.abs(np.sin(a + 0.3)) ** 1.5)
    D = np.stack([size * 1.22 * np.sin(ph) * np.cos(a), size * 0.98 * np.sin(ph) * np.sin(a), size * 0.62 * (1 - np.cos(ph)) + 0.12 * np.sin(2 * a + seed) * rho ** 2], -1); wr = fbm(D * (0.8, 1.1, 1) + seed, 1.4, 4, 3); rid = 1 - clamp(np.abs(wr) * 2.6); fold = np.sin(a * 7 + 3 * noise(S, 1.2, 4) + seed) * smooth(0.45, 1, rho); return D, 0.09 * rid + 0.040 * fold + 0.10 * noise(D + seed, 0.9, 6), rid


def scroll(p, q, L=2.75, W=3.1, roll=0.64, seed=5.0):
    """A strip of rind rolled up along its length as it dried, open along the top."""
    S = np.stack([p, q, 0 * p + seed], -1); r = np.hypot(p, q); f = (np.abs(p) ** 3.2 + np.abs(q) ** 3.2) ** (1 / 3.2) / (r + 1e-6); f = np.where(r < 1e-4, 1, f); p, q = p / f * L / 2 * (1 + 0.08 * noise(S, 1.5, 1)), q / f * W / 2 * (1 + 0.12 * noise(S * (1, 0.2, 1), 1.8, 2) + 0.03 * noise(S, 5, 3)); rc = roll * (1 + 0.16 * np.sin(p * 1.5 + 0.6) + 0.10 * (q > 0)); a = q / rc
    D = np.stack([p + 0.10 * np.sin(a * 1.2), rc * np.sin(a) * 1.12 + 0.12 * np.sin(p * 1.6), rc * (1 - np.cos(a)) * 0.92 + 0.10 * np.sin(p * 1.4 + 2)], -1); wr = fbm(np.stack([p * 0.55 + 0.35 * q, q * 1.8, 0 * p + seed], -1), 1.7, 4, 3); rid = 1 - clamp(np.abs(wr) * 2.6); return D, 0.10 * rid + 0.05 * fbm(D + seed, 1.2, 3, 6), rid


def rinds():
    out = []
    for m, tilt, turn, x, y in ((leather(cup, 1.0, 'rindA'), (-27, -22, 0), 20, -1.75, -2.72), (leather(scroll, 5.0, 'rindB', 0.07, 1.0), (44, 10, 0), -18, 1.82, -2.74)):
        m = move(m, rot(0, 0, turn) @ rot(*tilt)); m['v'][:, 2] -= m['v'][:, 2].min() - 0.01; out.append(move(m, None, (x, y, 0)))
    return out


# ---------------------------------------------------------------- cut faces

JUICE = [(0, '#c9485c'), (0.09, '#e79a93'), (0.30, '#f3d6c6'), (1, '#f8eadb')]
KERNEL = [(0, '#ead7a8'), (0.5, '#f4e9c9'), (0.76, '#ecd9aa'), (0.80, '#d8b67a'), (0.83, '#8a5030'), (0.93, '#6b3b27'), (1, '#8d5a3a')]


def smin(*a, k=0.05): return -k * np.log(sum(np.exp(-np.clip(q, -1, 3) / k) for q in a))
def dome(a, b, w=0.30): return (smooth(-0.01, w, a) * smooth(-0.01, w, b)) ** 0.6


def rind_color(d, th, P):
    """Skin to pulp: thin purple skin, thick crimson flesh, a pale membrane. d is depth below the skin in cm."""
    n = fbm(P, 2.2, 4, 3); c = ramp(d / th, [(0, '#4a1a30'), (0.12, '#5d1a33'), (0.20, '#96182c'), (0.55, '#b3202f'), (0.86, '#c63a40'), (1, '#eba79c')]); f, _, i = worley(P, 5.5, 7); return mix(c * (1 + 0.22 * n)[..., None], '#e8b35c', 0.60 * smooth(0.17, 0.08, f) * smooth(0.25, 0.4, d / th) * smooth(0.95, 0.8, d / th))


def long_cut():
    """Fruit A, cut through the axis. One seed is sliced, the other still sits whole in its pulp."""
    P0 = np.array(PA); U = np.linspace(0, 1, 900); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P0, axis=0).T))]); s /= s[-1]; ox, orr = PchipInterpolator(s, P0[:, 0])(U), PchipInterpolator(s, P0[:, 1])(U); E = []
    for sg in (1, -1): r = orr + skin(np.stack([ox, sg * orr, 0 * ox], -1), np.full(len(U), 0 if sg > 0 else math.pi), U) * smooth(0, 0.02, U) * smooth(0, 0.02, 1 - U); E.append(np.stack([ox, sg * r], 1))
    tree = cKDTree(np.concatenate(E))
    def geo(x, y):
        d = tree.query(np.stack([x, y], -1))[0]; P = np.stack([x, y, 0 * x], -1); th = 0.36 + 0.05 * fbm(P, 1.1, 2, 8) + 0.14 * smooth(1.15, 1.75, np.abs(x)); g = d - th; core = 0.07 + 0.12 * smooth(0.85, 1.35, np.abs(x)) + 0.02 * np.sin(x * 5); return d, th, g, core, P
    def height(x, y, k, t):
        d, th, g, core, P = geo(x, y); s = np.abs(y) - core; return -0.12 * smooth(-0.02, 0.05, g) + 0.19 * dome(g, s) + 0.014 * fbm(P, 5, 3) * (g < 0) + 0.030 * fbm(P * (1.0, 2.0, 1), 2.6, 3, 5) * dome(g, s)
    def color(x, y, k, t):
        d, th, g, core, P = geo(x, y); c = rind_color(d, th, P); pul = smin(g, np.abs(y) - core); j = ramp(clamp(pul / 0.55), JUICE); j = j * (1 + 0.10 * fbm(P * (1, 2.4, 1), 3.2, 3, 5))[..., None]; c = np.where((g > 0)[..., None], j, c); ax = smooth(0.03, -0.02, np.abs(y) - core) * smooth(-0.03, 0.03, g); c = mix(c, '#efd9b4', 0.9 * ax); return mix(c, '#ecd3a2', 0.85 * np.exp(-(y / (0.05 + 0.07 * smooth(-1.4, -1.65, x))) ** 2) * (g <= 0) * smooth(0.0, 0.05, d))
    out = half_lathe(PA, color, height, 300, 200, skin_color, skin, 'fruitA', 'cutA', nr=460, gloss=0.26, face=dict(gloss=0.6)); mid = lambda x: 0.82 - 0.17 * x ** 2
    def seed(U, V): a = V * TAU; x = 1.0 * np.cos(a); y = 0.34 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.9 * np.where(np.sin(a) > 0, 1.0, 0.86); return x * U, mid(x * U) + y * U, 0.10 - 0.05 * smooth(0.86, 1.0, U)
    out.append(surface(seed, 130, 300, lambda U, V, P: ramp(U, KERNEL) * (1 + 0.10 * fbm(P, 3.2, 3))[..., None], close_v=True, tag='seedcut', gloss=0.35))
    def slit(x, y): return np.sqrt((x / 0.80) ** 2 + ((y + mid(x) - 0.02) / 0.215) ** 2) + 0.10 * fbm(np.stack([x, y, 0 * x], -1) * (1, 2.0, 1), 2.6, 3, 4)
    def seg(U, V):  # the whole segment on the other side: glassy pulp, split so that the brown seed shows
        th, ph = U * math.pi, V * TAU; x = 1.17 * np.cos(th); r = np.sin(th) ** 0.72; e = np.cos(ph); y = -mid(x) + r * np.where(e < 0, 0.50, 0.60) * e; z = 0.0 + 0.48 * r * np.sin(ph); n = fbm(np.stack([x, y, z], -1) * (1, 2, 1), 2.6, 3, 2); return x, y, z + 0.045 * n - 0.085 * smooth(1.06, 0.94, slit(x, y))
    def segc(U, V, P):
        x, y = P[..., 0], P[..., 1]; k = slit(x, y); c = mix('#f8e6d6', '#eeb2a7', clamp(0.18 + 1.0 * fbm(P * (1, 2.4, 1), 2.2, 3) + 0.5 * smooth(1.5, 2.3, k))); g = noise(P * (0.7, 7, 1), 1.6, 9); s = mix('#a86a3c', '#74412a', clamp(0.45 + 1.3 * g)); s = mix(s, '#dcab74', 0.6 * smooth(0.25, 0.55, g)); return np.where((k < 1.0)[..., None], s, mix(c, '#fff3e4', 0.7 * smooth(1.25, 1.02, k)))
    out.append(surface(seg, 190, 190, segc, close_v=True, tag='segment', gloss=0.80)); return out


def outline(m, c, bins=120):
    """Outline of a mesh where the plane z = c[2] passes through it, as radius(angle)."""
    v = m['v']; q = v[np.abs(v[:, 2] - c[2]) < 0.03][:, :2] - c[:2]; k = ((np.arctan2(q[:, 1], q[:, 0]) + math.pi) / TAU * bins).astype(int) % bins; r = np.hypot(q[:, 0], q[:, 1]); ra = np.array([r[k == i].max() for i in range(bins)]); an = (np.arange(bins) + 0.5) / bins * TAU - math.pi; return lambda t: np.interp((t + math.pi) % TAU - math.pi, an, ra, period=TAU)


def cross_cut():
    """Fruit B, cut across: seven wedges of pulp around a small core, each with one flat seed."""
    m = move(lathe(PB, 300, 340, skin_color, skin, tag='fruitB', gloss=0.26), RB, CB); z0 = CB[2]; R = outline(m, np.array(CB))
    rng = np.random.default_rng(4); N = 7; A = np.arange(N) * TAU / N + 0.25 + rng.uniform(-0.08, 0.08, N); S = np.sort((A + np.roll(A, -1) + np.where(np.arange(N) == N - 1, TAU, 0)) / 2 % TAU)
    def geo(x, y, rho, an):
        r = np.hypot(x, y); P = np.stack([x, y, 0 * x], -1); d = R(an) * (1 - rho); th = 0.34 + 0.05 * fbm(P, 1.4, 2, 5); g = d - th; da = np.min(np.abs((an[..., None] + 0.05 * np.sin(r[..., None] * 4) - S + math.pi) % TAU - math.pi), -1); half = math.pi / N; sep = r * 2 * half / math.pi * np.sin(np.minimum(da / half, 1.0) * math.pi / 2); return r, P, d, th, g, sep
    def height(x, y, rho, an): r, P, d, th, g, sep = geo(x, y, rho, an); h = dome(g, sep) * smooth(0.08, 0.40, r); return -0.12 * smooth(-0.02, 0.05, g) + 0.20 * h + 0.014 * fbm(P, 5, 3) * (g < 0) + (0.03 * noise(np.stack([an * 8, r * 1.3, 0 * r], -1), 1.0, 3) + 0.03 * fbm(P, 2.4, 3, 8)) * h
    def color(x, y, rho, an):
        r, P, d, th, g, sep = geo(x, y, rho, an); c = rind_color(d, th, P); pul = smin(g, sep * 1.1, r - 0.12); w = np.stack([an * 9, r * 1.5, 0 * r], -1); j = ramp(clamp(pul / 0.40), JUICE) * (1 + 0.12 * noise(w, 1.0, 3) + 0.05 * fbm(P, 3, 2))[..., None]; c = np.where((g > 0)[..., None], j, c); return mix(c, '#f1e0bb', 0.85 * smooth(0.20, 0.10, r))
    out = [cut_below(m, z0), move(section_disc(R, height, color, 320, 640, tag='cutB', gloss=0.6), None, CB)]
    for i, a in enumerate(A):
        hl, hw, rc, skew = 0.40 + 0.05 * rng.random(), 0.185 + 0.03 * rng.random(), 0.88 + 0.04 * rng.random(), rng.uniform(-9, 9)
        def seed(U, V, hl=hl, hw=hw, i=i): t = V * TAU; x = hl * np.cos(t) * (1 + 0.05 * np.sin(2 * t + i)); y = hw * np.sin(t) * (1 + 0.16 * np.cos(t)); return x * U, y * U + 0.06 * (x * U / hl) ** 2 * (1 if i % 2 else -1), 0.135 - 0.05 * smooth(0.80, 1.0, U)
        out.append(move(surface(seed, 60, 160, lambda U, V, P: ramp(U ** 1.0, [(t * 0.92 if t < 0.9 else t, c) for t, c in KERNEL]) * (1 + 0.10 * fbm(P, 3.2, 3))[..., None], close_v=True, tag=f'seed{i}', gloss=0.35), rot(0, 0, math.degrees(a) + skew), (CB[0] + rc * math.cos(a), CB[1] + rc * math.sin(a), z0)))
    return out


def fixed(): return twig() + leaf() + rinds()
def place(ms, R, t): return [move(m, R, t) for m in ms]


def whole():
    A = [lathe(PA, 320, 360, skin_color, skin, tag='fruitA', gloss=0.26)] + calyx(PA, 42) + button(PA) + stalk(); B = [lathe(PB, 300, 340, skin_color, skin, tag='fruitB', gloss=0.26)] + calyx(PB, 24) + stub(PB) + button(PB)
    return fixed() + place(A, RA, CA) + place(B, RB, CB), FRAME


def section():
    A = long_cut() + calyx(PA, 42, (1, 3)) + [cut_below(b, 0) for b in button(PA)] + stalk(True)
    return fixed() + place(A, RA, CA) + cross_cut(), FRAME
