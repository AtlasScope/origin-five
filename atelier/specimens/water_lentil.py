"""Lemna minor L. Two joined colonies on still water, seen from above at a slant, one root under each frond; grains of Wolffia beside them.
The fronds are thin and flat: a swollen frond would be another species, Lemna gibba.
Section: the skin lifted from the two front fronds to show the air chambers, the three veins and the node; three grains of Wolffia halved."""
from atelier import *
from scipy.spatial import cKDTree
FRAME = (0.018, -0.186, 1.10, 1.05)
C, S = math.cos(math.radians(42)), math.sin(math.radians(42))  # the water lies tilted 42 degrees from the plate
EDGE, CROWN, BELLY = 0.0150, 0.0065, 0.010  # thickness of a frond at its margin, rise of its middle above that, and depth of its underside


def lay(x, y, z, rel=0.62):
    """Water coordinates (x right, y away from the reader, z up) to the plate. Outlines are a true oblique
    projection; depth is flattened toward the paper so the shadow stays attached. Order front to back is kept."""
    return x, y * C + z * S, 0.085 - 0.20 * y * S + rel * z


# name: colony center, heading in degrees, length, width, lift, seed, then its root: length, sideways start, drift, wave
FRONDS = {
    'b2': ((0.175, 0.225), 148, 0.300, 0.218, 0.000, 4, 0.46, -0.030, -0.030, 0.016), 'b1': ((0.175, 0.225), 14, 0.345, 0.255, 0.024, 5, 0.60, 0.030, 0.050, -0.016), 'b3': ((0.185, 0.205), -72, 0.170, 0.128, -0.022, 6, 0.37, 0.000, 0.012, 0.012),
    'a3': ((-0.115, -0.035), 98, 0.350, 0.240, -0.016, 3, 0.50, 0.010, -0.010, -0.014), 'a4': ((-0.125, -0.065), 262, 0.180, 0.135, -0.026, 9, 0.30, -0.030, -0.030, 0.010),
    'a2': ((-0.115, -0.035), 203, 0.365, 0.268, 0.018, 2, 0.60, -0.070, -0.140, -0.020), 'a1': ((-0.115, -0.035), -14, 0.395, 0.288, 0.044, 1, 0.64, 0.050, 0.070, 0.022)}
KNIFE = {'a1': lambda Y: -0.40 + 0.62 * clamp((Y + 0.30) / 0.80) ** 2.2, 'a2': lambda Y: -0.30 + 0.50 * clamp((0.30 - Y) / 0.80) ** 2.0}  # the skin comes off beyond this line: X for each Y, in shares of length and width


def veins(x, y, L, W):
    """Distance to the nearest of the three veins that leave the node and run toward the tip."""
    t = clamp((x + 0.27 * L) / (0.66 * L)); side = 0.27 * W * np.sin(math.pi / 2 * t ** 0.66) * (1 - 0.30 * t ** 3); end = 0.04 * smooth(0.86, 1.0, t) + 9 * (x < -0.28 * L)
    return np.minimum(np.abs(y) + end * 0.5, np.abs(np.abs(y) - side) + end)


def chambers(x, y, rho, seed, W):
    """Distance in cm to the nearest wall between two air chambers. This species has 13 to 15 across its widest part, all about one size;
    the flat form of Lemna gibba has only 7 or 8 (de Sloover 1966, cited by de Lange and Pieterse 1973)."""
    rng = np.random.default_rng(seed); a = W / 11.0; gx, gy = np.meshgrid(np.arange(-15, 16), np.arange(-12, 13)); pts = np.stack([(gx + 0.5 * (gy % 2)) * a, gy * a * 0.866], -1).reshape(-1, 2) + rng.uniform(-0.25, 0.25, (31 * 25, 2)) * a
    k = 1 + 0.06 * rho ** 4; q = np.stack([x * k, y * k], -1); d, i = cKDTree(pts).query(q, k=3); p = pts[i]; f = lambda j: (d[..., j] ** 2 - d[..., 0] ** 2) / (2 * np.linalg.norm(p[..., j, :] - p[..., 0, :], axis=-1)); return np.minimum(f(1), f(2))


def frond(name, knife=None):
    """One frond: a thin flat blade with a rounded edge. knife lifts the skin beyond a line and bares the tissue one skin deeper."""
    (cx, cy), head, L, W, lift, seed, *_ = FRONDS[name]; c, s = math.cos(math.radians(head)), math.sin(math.radians(head)); young = smooth(0.25, 0.15, L); mem = {}
    half = lambda e: W / 2 * np.sqrt(clamp(1 - np.abs(e) ** 2.12)) * (1 + 0.075 * e - 0.05 * e * e) * (1 + 0.016 * np.sin(4 * e + seed) + 0.010 * np.sin(9 * e + seed * 2)); mid = lambda e: 0.022 * W * np.sin(2.2 * e + seed)
    def rho(x, y): e = clamp(2 * x / L, -1, 1); k = clamp((y - mid(e)) / np.maximum(half(e), 1e-7), -1, 1); return np.sqrt(np.minimum(e * e + k * k * (1 - e * e), 1))
    def plan(U, V): e = -np.cos(U * math.pi); return e * L / 2, np.sin((V - 0.5) * math.pi) * half(e) + mid(e)
    def line(y): return L * knife(y / W) + 0.0022 * np.sin(y * 95 + seed) + 0.0012 * np.sin(y * 230)
    def gap(x, y): return (x - line(y)) / np.hypot(1, (line(y + 1e-3) - line(y - 1e-3)) / 2e-3)  # signed distance to the knife line
    def place(x, y, z):
        z = z + lift + 0.030 * (x + 0.1 * L) + 0.04 * math.sin(seed * 2.4) * y + 0.10 * math.cos(seed * 1.7) * (y * y - 0.3 * x * x) / W; X = x + 0.34 * L; return lay(cx + X * c - y * s, cy + X * s + y * c, z)
    def top(x, y, r):  # nearly level, a low swell, a slight midrib, and a rounded edge
        turn = clamp((r - 0.945) / 0.055); return EDGE * (0.5 + 0.5 * np.sqrt(1 - turn ** 2)) + CROWN * (1 - r ** 2.4) + 0.0011 * np.exp(-(y / (0.05 * W)) ** 2) * smooth(0.95, 0.5, r) + 0.0011 * fbm(np.stack([x, y, 0 * x + seed], -1), 7, 2)
    curl = lambda g, r: 0.0036 * np.exp(-np.abs(g) / 0.012) * smooth(0.95, 0.88, r)  # the freed edge of the skin stands up a little
    def upper(U, V):
        x, y = plan(U, V); r = rho(x, y); nv = veins(x, y, L, W); w = chambers(x, y, r, seed, W); v = np.exp(-(nv / 0.0022) ** 2) * smooth(1, 0.8, r); g = gap(x, y) if knife else 0 * x - 1
        mem.update(x=x, y=y, r=r, v=v, w=w, g=g); return place(x, y, top(x, y, r) - 0.0005 * v + 0.0002 * smooth(0.001, 0.006, w) + (curl(g, r) if knife else 0))
    def skin(U, V, P):
        m = mem; r = m['r']; n = fbm(P + seed, 7, 3); base = mix(mix('#4f8f1e', '#79b134', clamp(0.5 + 0.9 * n + 0.22 * math.sin(seed * 2.1))), '#9cc746', young * 0.8); base = mix(base, '#3f7917', 0.42 * smooth(0.10 * L, -0.45 * L, m['x']) * (1 - young)); base = mix(base, '#a6cf5c', 0.17 * smooth(0.0015, 0.0065, m['w']) * smooth(0.98, 0.8, r)); base = mix(base, '#b9d873', 0.75 * smooth(0.930, 0.975, r)); base = mix(base, '#cfe292', 0.42 * m['v'])
        a = math.radians(128) - math.radians(head); e, k = 2 * m['x'] / L, 2 * m['y'] / W; q = np.hypot(e, k) + 1e-9; side = (e * math.cos(a) + k * math.sin(a)) / q; wet = np.exp(-((r - 0.76 + 0.05 * n) / 0.085) ** 2) * smooth(0.62, 0.97, side + 0.10 * n) * (0.62 + 0.38 * smooth(0.0008, 0.0045, m['w'])) * (1 - 0.5 * m['v']); return mix(base, '#f4f8e0', 0.66 * wet)
    def under(U, V): x, y = plan(U, V); r = rho(x, y); return place(x, y, EDGE * 0.5 - (EDGE * 0.5 + BELLY * (1 - r ** 3)) * np.sqrt(clamp(1 - clamp((r - 0.93) / 0.07) ** 2)))
    n = (640, 470) if knife else (300, 230); t = surface(upper, *n, skin, tag=name, gloss=0.55, sss=0.004); out = [surface(under, 160, 130, lambda U, V, P: mix('#9cc255', '#bcd785', V), tag=name, gloss=0.3)]
    if not knife: return out + [t]
    f = t['f']; G, R = mem['g'].reshape(-1)[f], mem['r'].reshape(-1)[f]; rim = (R > 0.948).all(1); out.append({**t, 'f': f[(G < 0).any(1) | rim]})
    def bed(U, V):  # the bared tissue: each chamber is a well between thin green walls
        x, y = plan(U, V); r = rho(x, y); nv = veins(x, y, L, W); w = chambers(x, y, r, seed, W); node = smooth(0.0125, 0.0175, np.hypot(x + 0.27 * L, y)); o = smooth(0.0008, 0.0023, w) * smooth(0.925, 0.900, r) * node * smooth(0.0030, 0.0050, nv)
        mem.update(r=r, o=o, v=np.exp(-(nv / 0.0030) ** 2) * smooth(1, 0.8, r) + 1 - node); return place(x, y, top(x, y, r) - 0.0035 * smooth(0.955, 0.935, r) - 0.0066 * o)
    def tissue(U, V, P): m = mem; q = np.where((m['o'] > 0.35)[..., None], mix('#c3dc92', '#f8f9ea', smooth(0.45, 1.0, m['o'])), mix('#62992a', '#e6edb6', clamp(m['v']))); return mix(q, '#4a861e', smooth(0.918, 0.934, m['r']))
    b = surface(bed, *n, tissue, tag=name + '-cut', gloss=0.25); out.append({**b, 'f': f[(G > -0.004).any(1) & ~rim]})
    q = np.linspace(-W / 2, W / 2, 4001); ok = rho(line(q), q) < 0.95; q0, q1 = q[ok][[0, -1]]
    def lip(U, V): y = lerp(q0, q1, U); x = line(y); r = rho(x, y); return place(x, y, top(x, y, r) + curl(0 * x, r) - V * 0.0042 * smooth(0.95, 0.90, r))
    return out + [surface(lip, 420, 6, '#eef4cb', tag=name + '-lip', gloss=0.2)]


def root(name):
    """One unbranched root from the node under the frond, wandering down through the water to a blunt cap."""
    (cx, cy), head, L, _, lift, seed, n, start, drift, wave = FRONDS[name]; a = math.radians(head); x0, y0, z0 = lay(cx + start, cy + 0.07 * L * math.sin(a), -0.020); t = np.linspace(0, 1, 16); rest = 0.009 + 0.004 * (seed % 5)
    p = np.stack([x0 + drift * t ** 1.5 + wave * np.sin(t * 6.0 + 0.4) * t ** 0.6, y0 - n * t, lerp(z0, rest, smooth(0, 0.75, t))], -1); d = p[-1] - p[-2]; d /= np.linalg.norm(d); e = p[-1]
    return [tube(p, lambda u: 0.0076 * (1 - 0.16 * u), 220, 14, lambda U, V, P: mix('#fbfaec', '#d6e3aa', clamp(0.8 * (1 - U) ** 2 + 0.35 * fbm(P, 16, 2))), 'root-' + name, gloss=0.4, sss=0.006), tube([e - d * 0.040, e - d * 0.014, e + d * 0.008], lambda u: 0.0074 + 0.0013 * np.sin(clamp(u * 1.1) * math.pi), 40, 16, '#e3e4a8', 'cap-' + name, gloss=0.4)]


def sheen(P):
    """How squarely a surface grid throws the window light back at the reader. Painted as a wet highlight."""
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12; n *= np.sign(n[..., 2:]); return smooth(0.945, 0.998, n @ (np.array([-0.27, 0.36, 0.89]) / 0.997))


def grains(cut=()):
    """Wolffia: rootless, veinless grains 0.5 to 0.7 mm long, some still joined to a daughter. A halved grain is solid, with the next bud in its pouch."""
    out = []
    for k, (x, y, a, r, bud) in enumerate([(0.400, -0.235, 24, 0.031, 1), (0.478, -0.150, -30, 0.026, 0), (0.340, -0.335, 74, 0.027, 0), (0.440, -0.365, 10, 0.032, 1), (0.375, -0.480, -15, 0.025, 0), (-0.400, -0.415, 30, 0.030, 1), (-0.432, -0.530, -20, 0.025, 0)]):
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
    """Ripples. Each is an upright fin of no thickness: from above it is invisible, but its shadow prints as a soft stippled ring behind the roots."""
    out = []
    for j, (cx, cy, R, p, q) in enumerate([(-0.115, -0.05, 0.40, 188, 352), (-0.115, -0.05, 0.50, 200, 330), (-0.115, -0.05, 0.61, 214, 316), (0.19, 0.22, 0.35, 296, 372), (0.19, 0.22, 0.45, 300, 356)]):
        def fin(U, V, cx=cx, cy=cy, R=R, p=p, q=q, j=j): t = np.radians(lerp(p, q, U)); r = R * (1 + 0.010 * np.sin(t * 7 + j * 2.1)); x, y, _ = lay(cx + r * np.cos(t), cy + r * np.sin(t), 0); return x, y, V * (0.0125 - 0.0012 * j) * np.sin(math.pi * U) ** 0.8
        out.append(surface(fin, 300, 3, '#dfe8e0', tag='water'))
    return out


def shared(): return water() + [m for n in FRONDS for m in root(n)]
def whole(): return shared() + grains() + [m for n in FRONDS for m in frond(n)], FRAME
def section(): return shared() + grains((0, 3, 5)) + [m for n in FRONDS for m in frond(n, KNIFE.get(n))], FRAME
