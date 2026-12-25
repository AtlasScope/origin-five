"""Lemna minor L. Two joined colonies on still water, seen from a little above, one root under each frond; grains of Wolffia beside them.
Section: the skin lifted from the two front fronds to show the air chambers, the three veins and the node; three grains of Wolffia halved."""
from atelier import *
from scipy.spatial import cKDTree
FRAME = (0.025, -0.195, 1.02, 1.11)
C, S = math.cos(math.radians(34)), math.sin(math.radians(34))  # the water lies tilted 34 degrees from the plate
H, HB = 0.026, 0.010  # rise of the frond above its margin, and depth of the belly below it


def lay(x, y, z, rel=1.25):
    """Water coordinates (x right, y away from the reader, z up) to the plate. Outlines are a true oblique
    projection; depth is flattened toward the paper so the shadow stays attached. Order front to back is kept."""
    return x, y * C + z * S, 0.090 - 0.22 * y * S + rel * z


def sheen(P):
    """How squarely a surface grid throws the window light back at the reader. Painted as a wet highlight."""
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12; n *= np.sign(n[..., 2:]); return smooth(0.945, 0.998, n @ (np.array([-0.27, 0.36, 0.89]) / 0.997))


# name: colony center, heading in degrees, length, width, lift, seed, root length, drift, wave
FRONDS = {
    'b2': ((0.18, 0.15), 143, 0.285, 0.212, 0.006, 4, 0.47, -0.050, 0.030), 'b1': ((0.18, 0.15), 16, 0.330, 0.250, 0.021, 5, 0.62, 0.10, -0.030), 'b3': ((0.19, 0.135), -70, 0.155, 0.118, 0.000, 6, 0.27, -0.004, 0.010),
    'a3': ((-0.10, -0.045), 104, 0.290, 0.222, 0.005, 3, 0.52, -0.050, -0.026), 'a4': ((-0.112, -0.075), 262, 0.165, 0.125, -0.012, 9, 0.29, -0.012, 0.014),
    'a2': ((-0.10, -0.045), 205, 0.350, 0.266, 0.012, 2, 0.63, -0.21, -0.034), 'a1': ((-0.10, -0.045), -16, 0.375, 0.284, 0.027, 1, 0.66, 0.07, 0.040)}


def veins(x, y, L, W):
    """Distance to the nearest of the three veins that leave the node and run toward the tip."""
    t = clamp((x + 0.27 * L) / (0.66 * L)); side = 0.27 * W * np.sin(math.pi / 2 * t ** 0.66) * (1 - 0.30 * t ** 3); end = 0.04 * smooth(0.86, 1.0, t) + 9 * (x < -0.28 * L)
    return np.minimum(np.abs(y) + end * 0.5, np.abs(np.abs(y) - side) + end)


def chambers(x, y, rho, seed):
    """Distance in cm to the nearest wall between two air chambers (up to 0.3 mm wide, smaller toward the margin)."""
    rng = np.random.default_rng(seed); a = 0.0295; gx, gy = np.meshgrid(np.arange(-10, 11), np.arange(-8, 9)); pts = np.stack([(gx + 0.5 * (gy % 2)) * a, gy * a * 0.866], -1).reshape(-1, 2) + rng.uniform(-0.27, 0.27, (21 * 17, 2)) * a
    k = 1 + 0.14 * rho ** 4; q = np.stack([x * k, y * k], -1); d, i = cKDTree(pts).query(q, k=3); p = pts[i]; f = lambda j: (d[..., j] ** 2 - d[..., 0] ** 2) / (2 * np.linalg.norm(p[..., j, :] - p[..., 0, :], axis=-1)); return np.minimum(f(1), f(2))


def frond(name, knife=None):
    """One frond: domed upper skin and paler belly. knife = (c0, c1) lifts the skin where x + c0 + c1 * y > 0."""
    (cx, cy), head, L, W, lift, seed, *_ = FRONDS[name]; c, s = math.cos(math.radians(head)), math.sin(math.radians(head)); young = smooth(0.25, 0.15, L); mem = {}; peel = 0.0058
    half = lambda e: W / 2 * np.sqrt(clamp(1 - np.abs(e) ** 2.12)) * (1 + 0.075 * e - 0.05 * e * e) * (1 + 0.016 * np.sin(4 * e + seed) + 0.010 * np.sin(9 * e + seed * 2)); mid = lambda e: 0.022 * W * np.sin(2.2 * e + seed)
    def rho(x, y): e = clamp(2 * x / L, -1, 1); k = clamp((y - mid(e)) / np.maximum(half(e), 1e-7), -1, 1); return np.sqrt(np.minimum(e * e + k * k * (1 - e * e), 1))
    def plan(U, V): e = -np.cos(U * math.pi); return e * L / 2, (V * 2 - 1) * half(e) + mid(e)
    def gap(x, y): return (x + knife[0] + knife[1] * y) / math.hypot(1, knife[1])  # signed distance to the knife line
    def place(x, y, z):
        z = z + lift + 0.035 * (x + 0.1 * L) + 0.05 * math.sin(seed * 2.4) * y; X = x + 0.34 * L; return lay(cx + X * c - y * s, cy + X * s + y * c, z)
    def dome(x, y, r): return H * (0.62 + 0.38 * L / 0.37) * (0.60 * (1 - r * r) + 0.40 * (1 - r ** 5) ** 0.55) + 0.0009 * np.exp(-(y / (0.07 * W)) ** 2) * smooth(1, 0.5, r) + 0.0020 * fbm(np.stack([x, y, 0 * x + seed], -1), 9, 2)
    def snap(x, y, sign):
        """Pull grid points that lie just across the knife line back onto it, so the edge is clean."""
        g = gap(x, y); k = np.where((g * sign > 0) & (np.abs(g) < 0.0016), g, 0) / math.hypot(1, knife[1]); return x - k, y - k * knife[1], g
    def top(U, V):
        x, y = plan(U, V); g = -1 + 0 * x
        if knife: x, y, g = snap(x, y, 1)
        r = rho(x, y); nv = veins(x, y, L, W); v = np.exp(-(nv / 0.0024) ** 2) * smooth(1, 0.8, r); w = chambers(x, y, r, seed); z = dome(x, y, r); mem.update(x=x, r=r, v=v, w=w, g=g, z=z); return place(x, y, z - 0.0006 * v + 0.0003 * smooth(0.001, 0.008, w))
    def skin(U, V, P):
        m = mem; base = mix(mix('#4a851c', '#6aa12c', clamp(0.5 + 0.9 * fbm(P + seed, 8, 3))), '#93bf40', young * 0.8); base = mix(base, '#3a6d15', 0.40 * smooth(0.20 * L, -0.45 * L, m['x']) * (1 - young)); base = mix(base, '#a3ca58', 0.24 * smooth(0.002, 0.009, m['w']) * smooth(0.98, 0.8, m['r'])); base = mix(base, '#a9cf62', 0.5 * smooth(0.94, 1.0, m['r'])); base = mix(base, '#c6dc84', 0.34 * m['v']); return mix(base, '#f3f8dd', 0.62 * sheen(P) * smooth(1.0, 0.9, m['r']))
    def belly(U, V): x, y = plan(U, V); return place(x, y, -HB * (1 - rho(x, y) ** 3) ** 0.6)
    n = (560, 430) if knife else (190, 150); t = surface(top, *n, skin, tag=name, gloss=0.70, sss=0.006); out = [surface(belly, 70, 60, lambda U, V, P: mix('#a9c96a', '#c4d98d', V), tag=name, gloss=0.3)]
    if not knife: return out + [t]
    f = t['f']; rim = (mem['r'].reshape(-1)[f] > 0.955).all(1); out.append({**t, 'f': f[(mem['g'].reshape(-1)[f] < 0).any(1) | rim]})
    def bed(U, V):  # the bared tissue follows the dome one skin deeper; each chamber is a shallow well in it
        x, y, g = snap(*plan(U, V), -1); r = rho(x, y); nv = veins(x, y, L, W); w = chambers(x, y, r, seed); node = smooth(0.012, 0.017, np.hypot(x + 0.27 * L, y)); o = smooth(0.0013, 0.0032, w) * smooth(0.930, 0.905, r) * node * smooth(0.0030, 0.0050, nv) * smooth(0.0012, 0.0030, np.abs(g))
        mem.update(r=r, o=o, g=g, v=np.exp(-(nv / 0.0030) ** 2) * smooth(1, 0.8, r) + 1 - node); return place(x, y, dome(x, y, r) - peel * smooth(0.957, 0.935, r) - 0.0046 * o)
    def tissue(U, V, P): m = mem; q = np.where((m['o'] > 0.35)[..., None], mix('#c3dc92', '#f8f9ea', smooth(0.45, 1.0, m['o'])), mix('#62992a', '#e6edb6', clamp(m['v']))); return mix(q, '#4a861e', smooth(0.918, 0.934, m['r']))
    b = surface(bed, *n, tissue, tag=name + '-cut', gloss=0.25); out.append({**b, 'f': f[(mem['g'].reshape(-1)[f] > 0).any(1) & ~rim]})
    q = np.linspace(-W, W, 4001); lx = -knife[0] - knife[1] * q; ok = (np.abs(2 * lx / L) < 1) & (np.abs(q - mid(2 * lx / L)) < half(clamp(2 * lx / L, -1, 1))); q0, q1 = q[ok][[0, -1]]
    def edge(U, V): y = lerp(q0, q1, U); x = -knife[0] - knife[1] * y; r = rho(x, y); return place(x, y, dome(x, y, r) - peel * (1 - V) * smooth(0.957, 0.935, r))
    return out + [surface(edge, 320, 8, lambda U, V, P: mix('#d5e6a2', '#57912a', smooth(0.3, 0.8, V)), tag=name + '-cut', gloss=0.2)]


def root(name):
    """One unbranched root from the node under the frond, wandering down through the water to a blunt cap."""
    (cx, cy), head, L, _, lift, seed, n, drift, wave = FRONDS[name]; a = math.radians(head); x0, y0, z0 = lay(cx + 0.07 * L * math.cos(a), cy + 0.07 * L * math.sin(a), lift - 0.018); t = np.linspace(0, 1, 16); rest = 0.009 + 0.004 * (seed % 5)
    p = np.stack([x0 + drift * t ** 1.5 + wave * np.sin(t * 6.4 + seed) * t ** 0.6, y0 - n * t, lerp(z0, rest, smooth(0, 0.75, t))], -1); d = p[-1] - p[-2]; d /= np.linalg.norm(d); e = p[-1]
    return [tube(p, lambda u: 0.0066 * (1 - 0.18 * u), 220, 14, lambda U, V, P: mix('#fbfaec', '#d6e3aa', clamp(0.8 * (1 - U) ** 2 + 0.35 * fbm(P, 16, 2))), 'root-' + name, gloss=0.4, sss=0.006), tube([e - d * 0.040, e - d * 0.014, e + d * 0.008], lambda u: 0.0066 + 0.0013 * np.sin(clamp(u * 1.1) * math.pi), 40, 16, '#e3e4a8', 'cap-' + name, gloss=0.4)]


def grains(cut=()):
    """Wolffia: rootless, veinless grains 0.5 to 0.7 mm long, some still joined to a daughter. A halved grain is solid, with the next bud in its pouch."""
    out = []
    for k, (x, y, a, r, bud) in enumerate([(0.380, -0.215, 24, 0.031, 1), (0.445, -0.125, -30, 0.026, 0), (0.335, -0.325, 74, 0.027, 0), (0.420, -0.350, 10, 0.032, 1), (0.375, -0.470, -15, 0.025, 0), (-0.375, -0.345, 30, 0.030, 1), (-0.405, -0.460, -20, 0.025, 0)]):
        d, R = (math.cos(math.radians(a)), math.sin(math.radians(a))), rot(0, 0, a); tint = lambda U, V, P, k=k, y=y, r=r: mix(mix(mix('#7fae2c', '#a5c94a', clamp(0.5 + fbm(P + k, 32, 2))), '#d9e5a6', 0.55 * smooth(0.0, -0.95, (P[..., 1] - y) / r)), '#f3f8dd', 0.5 * sheen(P)); A, B = r * 1.16, r * 0.94
        g = ellipsoid((x, y, r), (A, B, r * 0.95), R, tint, None if k in cut else lambda D: 0.03 * noise(D * 3 + k, 1), 44, f'grain{k}', gloss=0.6, sss=0.006)
        if k in cut:
            pouch = lambda X, Y: smooth(1.12, 0.80, np.hypot((X - 0.42 * A) / (0.44 * A), Y / (0.52 * B)))
            def flesh(X, Y, u, t, k=k): f1, f2, _ = worley(np.stack([X, Y, 0 * X], -1), 170, k); q = mix(mix('#cfe39b', '#edf4cd', smooth(0.05, 0.3, f2 - f1)), '#86b43c', smooth(0.80, 0.93, u)); return mix(q, '#8fb44e', 0.8 * pouch(X, Y))
            g = clamp_to_plane(g, r); out += [move(section_disc(lambda t: 1 / np.hypot(np.cos(t) / A, np.sin(t) / B), lambda X, Y, u, t: 0.0004 - 0.35 * r * pouch(X, Y), flesh, 70, 150, tag=f'grain{k}-cut', gloss=0.3), R, (x, y, r)), ellipsoid((x + d[0] * A * 0.42, y + d[1] * A * 0.42, r * 0.86), (A * 0.30, B * 0.36, r * 0.26), R, '#a9cb4d', n=26, tag=f'grain{k}-bud', gloss=0.5)]
        out.append(g)
        if bud: out.append(ellipsoid((x + d[0] * r * 1.24, y + d[1] * r * 1.24, r * 0.72), (r * 0.70, r * 0.62, r * 0.6), R, tint, None, 30, f'grain{k}b', gloss=0.6, sss=0.006))
    return out


def water():
    """Ripples. Each is an upright fin of no thickness: from above it is invisible, but its shadow prints as a fine dotted line."""
    out = []
    for j, arcs in enumerate(([(176, 262), (276, 352)], [(152, 228), (238, 318), (326, 368)], [(196, 250), (262, 338)], [(226, 312)])):
        for k, (p, q) in enumerate(arcs):
            a = lambda U, p=p, q=q: np.radians(lerp(p, q, U)); r = lambda t, j=j: 1 + 0.012 * np.sin(t * 7 + j * 2.1)
            def fin(U, V, j=j): t = a(U); x, y, _ = lay(0.02 + (0.420 + 0.040 * j) * r(t) * np.cos(t), 0.02 + (0.320 + 0.072 * j) * r(t) * np.sin(t), 0); return x, y, V * 0.016 * np.sin(math.pi * U) ** 0.5
            out.append(surface(fin, 240, 3, '#dfe8e0', tag='water'))
    return out


def shared(): return [m for n in FRONDS for m in root(n)] + water()
def whole(): return shared() + grains() + [m for n in FRONDS for m in frond(n)], FRAME
def section(): return shared() + grains((0, 3, 5)) + [m for n in FRONDS for m in frond(n, {'a1': (0.148, -1.0), 'a2': (0.052, 0.30)}.get(n))], FRAME
