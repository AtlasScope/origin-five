"""Lonicera caerulea L. Fruiting shoot, about 1.5 times life size, with one fallen berry.
Section: one berry of each pair and the fallen one are cut lengthwise. A haskap "berry" is the
fleshy cup of a flower pair: four fused bracteoles, closed around two free ovaries that lie side by
side (doi 10.1002/ajb2.16143). The cut faces keep a light pigment, because a very dark one raises
atelier's light reference and would print the leaves darker in the section than in the whole view."""
from atelier import *

FRAME = (-0.05, 0.90, 10.7, 1.12)
SHOOT = [(-4.20, 3.18, 1.00), (-3.10, 3.06, 1.08), (-1.62, 2.52, 1.16), (0.05, 1.92, 1.20), (1.55, 1.18, 1.16), (2.45, 0.52, 1.08), (2.95, -0.02, 1.00)]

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
    d = unit(d); y = unit(np.cross([0, 0, 1.0], d)); return np.stack([d, y, np.cross(d, y)], 1) @ rot(roll)


def stem(pts, radius, color, bump=None, nu=300, nv=44, slant=0.0, wood=None, tag='twig', **mat):
    """Axis with relief. radius(t) and bump(s, a, t) in cm, color(s, a, t, P). slant opens an oblique cut at the start, wood(u, a, P) colors it."""
    cs = spl(pts)
    def fn(U, V):
        C, T, N, B = frame_at(cs, U[:, 0]); a = V * TAU; r = radius(U) + (bump(U * cs.length, a, U) if bump else 0); sh = slant * np.cos(a) * np.exp(-U * cs.length / 0.16); q = C[:, None] + (r * np.cos(a))[..., None] * N[:, None] + (r * np.sin(a))[..., None] * B[:, None] + sh[..., None] * T[:, None]; return q[..., 0], q[..., 1], q[..., 2]
    out = [surface(fn, nu, nv, lambda U, V, P: color(U * cs.length, V * TAU, U, P), close_v=True, tag=tag, **mat)]
    if wood:
        C, T, N, B = [q[0] for q in frame_at(cs, np.array([0.0]))]; r0 = float(radius(np.zeros(1))[0])
        def cap(U, V): a = V * TAU; q = C + (r0 * U * np.cos(a))[..., None] * N + (r0 * U * np.sin(a))[..., None] * B + (slant * U * np.cos(a))[..., None] * T; return q[..., 0], q[..., 1], q[..., 2]
        out.append(surface(cap, 40, 60, lambda U, V, P: wood(U, V * TAU, P), close_v=True, tag=tag + '-cut', gloss=0.1))
    return out


def leaf(pts, width, prof, top, under, roll=(0, 0), fold=0.10, arch=0.10, veins=7, alpha=54, quilt=0.022, wave=0.0, n=(250, 130), seed=0, tag='leaf', **mat):
    """Broad leaf swept along a curved midrib with arching side veins sunk between raised panels.
    prof = [(t, half width 0..1)], roll in degrees at base and tip. top/under(net, s, u, P) color the two faces."""
    from scipy.interpolate import PchipInterpolator
    cs = spl(pts); w = PchipInterpolator(*np.array(prof).T); L = cs.length
    def fn(U, V):
        t = U[:, 0]; C, T, N, B = frame_at(cs, t); q = np.radians(roll[0] + (roll[1] - roll[0]) * smooth(0.05, 1, t))[:, None]; S = np.cos(q) * -B + np.sin(q) * N; M = np.cross(T, S); s = V * 2 - 1; k = np.abs(s)
        h = width / 2 * w(U) * (1 + 0.035 * noise(np.stack([U * L * 1.1, np.sign(s) * 3.0 + seed, 0 * U], -1)) + 0.012 * noise(np.stack([U * L * 4, np.sign(s) * 5.0 + seed, 0 * U], -1))); Y = k * h; gap = L * 0.86 / veins
        lead = Y / math.tan(math.radians(alpha)) + 0.30 * Y ** 2 / width * 2; ph = (U * L - lead) / gap + 0.32 * (s > 0) + 0.06 * noise(np.stack([Y * 2, U * 3 + seed, np.sign(s)], -1)); d = np.abs(ph - np.round(ph)) * gap * math.sin(math.radians(alpha)); live = smooth(0.35, 0.75, ph) * smooth(veins + 0.75, veins + 0.25, ph) * smooth(1.0, 0.86, k)
        side = np.exp(-(d / (0.020 * (1.25 - 0.6 * k))) ** 2) * live; rib = np.exp(-(Y / (0.030 * (1.15 - 0.75 * U) + 0.004)) ** 2); f, g, i = worley(np.stack([U * L, s * h, 0 * U + seed], -1), 5.4, 2); net = smooth(0.07, 0.0, g - f) * smooth(1.0, 0.9, k)
        z = fold * width * (k ** 1.2) * w(U) - arch * width * k ** 2.4 * w(U) + quilt * (0.5 - 0.5 * np.cos(TAU * ph)) * live * smooth(0.0, 0.18, k) * smooth(1.0, 0.7, k) - 0.016 * np.exp(-(Y / 0.05) ** 2) - 0.003 * net + wave * width * np.sin(U * L * 1.9 + seed) * s * k + 0.020 * noise(np.stack([U * L, s * h, 0 * U + seed], -1), 1.5)
        p = C[:, None] + (s * h)[..., None] * S[:, None] + z[..., None] * M[:, None]; fn.q = dict(side=side, rib=rib, net=net, s=s, u=U, panel=(0.5 - 0.5 * np.cos(TAU * ph)) * live); return p[..., 0], p[..., 1], p[..., 2]
    def col(U, V, P):
        g = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); up = smooth(-0.02, 0.02, g[..., 2] / (np.linalg.norm(g, axis=-1) + 1e-12))[..., None]; return top(fn.q, P) * up + under(fn.q, P) * (1 - up)
    return surface(fn, n[0], n[1], col, tag=tag, **mat)


GLINT = unit(unit([-0.9, 0.95, 1.25]) + np.array([0, 0, 1.0]))


def glint(m, size=9.0, soft=8.0, color='#dfe5f2', amt=0.8, ragged=3.0, freq=4.0):
    """Leave the paper paler where the surface faces the light, as a colorist would."""
    m = dict(m); v, f = m['v'], m['f']; n = np.zeros_like(v); q = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    for k in range(4): np.add.at(n, f[:, k], q)
    n = unit(n); n = n * np.sign(((v - v.mean(0)) * n).sum(1).mean()); d = np.degrees(np.arccos(clamp(n @ GLINT, -1, 1))) + ragged * noise(v, freq); m['c'] = mix(m['c'], ink(color), amt * smooth(size + soft, size, d)); return m


# ---------------------------------------------------------------- berries
# c center, h heading and e tilt of the tip toward the reader in degrees, a half length, r radius, taper toward the tip,
# bow sideways bend in cm, at where the peduncle leaves the shoot, k seed, cut = opened in the section
BERRIES = [dict(c=(-2.24, 0.30, 1.04), h=-101, e=15, a=1.34, r=0.68, taper=0.03, bow=0.05, at=0.352, k=1, cut=True), dict(c=(-0.68, 0.02, 1.10), h=-83, e=26, a=1.24, r=0.70, taper=-0.05, bow=-0.04, at=0.376, k=2, cut=False),
           dict(c=(0.96, -1.16, 1.12), h=-98, e=23, a=1.40, r=0.66, taper=0.07, bow=0.08, at=0.735, k=3, cut=False), dict(c=(2.58, -1.36, 1.24), h=-76, e=14, a=1.28, r=0.69, taper=0.00, bow=-0.05, at=0.755, k=4, cut=True), dict(c=(-1.72, -3.42, 0.72), h=197, e=9, a=1.36, r=0.68, taper=0.05, bow=0.06, at=None, k=5, cut=True)]


def profile(a, r, taper=0.0):
    """Oblong and blunt, ending in a rolled rim around the small pit that held the flower pair."""
    th = np.linspace(0, math.pi / 2, 14); base = [(-a + 0.70 * r * (1 - math.cos(q)) * 1.25, r * 0.985 * math.sin(q) ** 0.88) for q in th[:-1]]
    p = base + [(-a * 0.06, r), (a * 0.30, r * 0.985), (a - 0.62, r * 0.925), (a - 0.36, r * 0.795), (a - 0.17, r * 0.620), (a - 0.055, r * 0.485), (a - 0.008, r * 0.400), (a, r * 0.345), (a - 0.010, r * 0.295), (a - 0.045, r * 0.255), (a - 0.105, r * 0.205), (a - 0.135, r * 0.10), (a - 0.14, 0)]; return [(x, q * (1 - taper * x / a)) for x, q in p]


def lumps(k):
    """Boxy in cross section, faintly creased, seeds showing as slight swellings."""
    r = np.random.default_rng(k); p = r.random(4) * TAU
    def f(P, a, t):
        mid = smooth(0.02, 0.25, t) * smooth(0.86, 0.6, t); return mid * (0.030 * np.cos(4 * a + p[0]) + 0.024 * np.cos(2 * a + p[1]) + 0.012 * np.cos(7 * a + p[2] + 1.2 * P[..., 0])) + 0.050 * fbm(P + k * 9, 0.8, 2) * smooth(0, 0.22, t) + 0.012 * fbm(P + k * 5, 3.2, 2) - 0.022 * np.exp(-(np.sin((a - p[3]) / 2) / 0.05) ** 2) * mid + 0.012 * np.cos(9 * a + p[0]) * smooth(0.70, 0.80, t) * smooth(0.90, 0.84, t)
    return f


def bloom(k, RIM):
    """Blue-black skin under pale wax. The wax lies thick in the hollows and is rubbed off where berries touched. RIM = arc position of the rim crest."""
    o = np.random.default_rng(k + 50).random(3) * 40; bump = lumps(k)
    def c(U, V, P):
        a = V * TAU; q = P + o; w = 0.62 + 0.55 * fbm(q, 0.9, 3) + 0.16 * noise(np.stack([P[..., 0] * 0.6, np.cos(a) * 3.0, np.sin(a) * 3.0], -1), 1.5, k) - 2.4 * (bump(P, a, U) - 0.01) + 0.13 * noise(q, 10) + 0.10 * noise(q, 23, 5); r1 = smooth(0.02, 0.42, fbm(q, 1.0, 4, 6)); r2 = smooth(0.24, 0.55, noise(np.stack([P[..., 0] * 0.9, np.cos(a) * 5.0, np.sin(a) * 5.0], -1), 1.7, k + 4)); w = clamp(w - 0.50 * r1 - 0.14 * r2)
        c = pins(w, [(0, '#393d72'), (0.30, '#484f87'), (0.65, '#6b76a6'), (1, '#a4b1cd')]); c = mix(c, ink('#604a86'), 0.55 * smooth(-0.05, 0.45, fbm(q, 0.8, 3, 9))); f, _, i = worley(q, 8, 3); c = mix(c, ink('#474b82'), 0.55 * smooth(0.20, 0.10, f) * (i > 0.74))
        c = mix(c, ink('#a99ab8'), 0.75 * np.exp(-((U - RIM) / 0.012) ** 2)); c = mix(c, ink('#6a4c74'), 0.85 * smooth(RIM + 0.004, RIM + 0.026, U)); c = mix(c, ink('#a77f78'), 0.7 * smooth(0.970, 0.990, U)); return mix(c, ink('#8a5f86'), 0.6 * smooth(0.05, 0.0, U))
    return c


def bow(b): return lambda x: b['bow'] * (1 - (x / b['a']) ** 2)
def place(b): h, e = math.radians(b['h']), math.radians(b['e']); return axes([math.cos(h) * math.cos(e), math.sin(h) * math.cos(e), math.sin(e)]), np.array(b['c'])


def outline(b):
    """Profile splines in the arc parameter t, plus t at the rim crest."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(profile(b['a'], b['r'], b['taper'])); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s /= s[-1]; return PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1]), s[p[:, 0].argmax()]


def skin(b, a0=0.0, a1=TAU, nv=260):
    """The outside, between two angles around the axis (pi..2 pi is the half that lies on the paper)."""
    fx, fr, rim = outline(b); bump, y0 = lumps(b['k']), bow(b)
    def fn(U, V):
        x, q, t = fx(U), np.maximum(fr(U), 0), a0 + V * (a1 - a0); y, z = np.cos(t), np.sin(t) * 0.95; q = q + bump(np.stack([x, q * y, q * z], -1), t, U) * smooth(0, 0.03, U) * smooth(0.97, 0.90, U); return x, q * y + y0(x), q * z
    paint = bloom(b['k'], rim); return surface(fn, 300, nv, lambda U, V, P: paint(U, (a0 + V * (a1 - a0)) / TAU, P), close_v=a1 - a0 > 6.2, tag=f"berry{b['k'] % 2}", gloss=0.18)


def whole_berry(b): R, c = place(b); return glint(move(skin(b), R, c), 4, 22, '#cdd6e7', 0.52, 7.0, 2.2)


def scars(b):
    """The withered calyces of the two flowers, side by side in the pit at the tip."""
    R, c = place(b); a, r = b['a'], b['r']; brown = lambda U, V, P: mix(pins(clamp(0.5 + 0.8 * noise(P, 9)), [(0, '#8f6a62'), (1, '#c9a295')]), ink('#6b4a50'), 0.6 * smooth(0.25, 0.0, U))
    return [move(ellipsoid((a - 0.105, q * r * 0.085, 0.012 * q), (0.055, r * 0.080, r * 0.070), rot(0, 0, 14 * q), brown, lambda D: 0.16 * noise(D * 1.0 + b['k'], 3.0), 30, 'scar', gloss=0.15), R, c) for q in (-1, 1)]


def cut_berry(b):
    """Lower half with its cut face: skin, juicy cup, the two ovaries side by side, seeds along the inner side of each."""
    from scipy.interpolate import PchipInterpolator
    a, r, k = b['a'], b['r'], b['k']; R, c = place(b); bump, yb = lumps(k), bow(b); fx, fr, top = outline(b); rng = np.random.default_rng(k + 70); ts = np.linspace(top, 1, 60); hole = PchipInterpolator(fx(ts)[::-1] + np.arange(60) * 1e-9, fr(ts)[::-1])
    x0, sx, y0, sy = -0.06 * a, 0.80 * a, 0.362 * r, 0.335 * r
    def wave(x): return 0.030 * np.sin(x * 1.9 + k)  # the septum wanders a little
    def egg(x, y):
        u = (x - x0) / sx; q = np.stack([x, y, 0 * x + k * 5.3], -1); return np.sqrt(np.abs(u) ** 2.6 + ((np.abs(y - wave(x)) - y0 * (1 - 0.30 * np.abs(u) ** 2)) / (sy * (1 - 0.16 * u))) ** 2) + 0.075 * noise(q, 2.6) + 0.030 * noise(q, 8)
    def face_xy(U, V):
        t = U * top; e = V * 2 - 1; x, q = fx(t), np.maximum(fr(t), 0); q = q + bump(np.stack([x, q * np.sign(e), 0 * x], -1), np.where(e < 0, math.pi, 0), t) * smooth(0, 0.03, t) * smooth(0.97, 0.90, t); y = e * q; k_ = np.abs(e)
        P = np.stack([x, y, 0 * x + k * 3.1], -1); d = egg(x, y); st = noise(np.stack([x * 1.3, y * 8, 0 * x + k], -1)) * 0.6 + noise(np.stack([x * 3, y * 17, 0 * x + k], -1)) * 0.4; f, g, i = worley(np.stack([x * 0.75, y, 0 * x + k], -1), 9.5, 4); inside = smooth(1.05, 0.90, d); void = np.where(x > a - 0.139, hole(np.minimum(x, a)), 0); bowl = np.sqrt(np.maximum(void ** 2 - y ** 2, 0))
        z = (0.007 * (0.45 - f) + 0.004 * st + 0.012 * fbm(P, 2.0, 2)) * smooth(1.0, 0.92, k_) + (0.013 * (0.42 - f) - 0.020) * inside + 0.007 * np.exp(-((d - 1.0) / 0.06) ** 2) - 0.030 * smooth(0.93, 1.0, k_) - bowl; face_xy.q = P, d, st, f, g, k_, bowl, inside, np.abs(y - wave(x)) / r; return x, y + yb(x), z
    def face_c(U, V, W):
        P, d, st, f, g, e, bowl, inside, mid = face_xy.q; m = fbm(P, 1.5, 3)
        cup = pins(clamp(0.45 + 0.6 * m + 0.45 * st), [(0, '#963260'), (0.5, '#9f3868'), (1, '#af4d78')]); ov = pins(clamp(0.46 + 0.55 * m + 0.35 * st + 0.35 * smooth(0.42, 0.10, f) - 0.25 * smooth(0.10, 0.0, g - f)), [(0, '#a42c47'), (0.45, '#b0324d'), (0.8, '#c0485d'), (1, '#d07072')]); c = cup * (1 - inside[..., None]) + ov * inside[..., None]
        c = mix(c, ink('#dc9aa0'), 0.42 * smooth(0.19, 0.05, mid) * smooth(1.0, 0.75, d) * clamp(0.6 + st)); c = mix(c, ink('#d596a4'), clamp(0.40 + 0.55 * noise(P, 3.5)) * 0.62 * np.exp(-((d - 1.0) / 0.045) ** 2)); c = mix(c, ink('#7a447e'), 0.80 * smooth(0.875, 0.955, e)); c = mix(c, ink('#5b629c'), smooth(0.955, 0.975, e)); return mix(c, ink('#6d5474'), smooth(0.0, 0.02, bowl))
    out = [skin(b, math.pi, TAU, 130), surface(face_xy, 300, 280, face_c, tag=f'berry{k % 2}', gloss=0.95)]; done = []
    for tries in range(900):  # flat lens-shaped seeds, most of them near the central strand, half sunk in the juice
        side = rng.choice([-1, 1]); x = x0 + sx * rng.uniform(-0.74, 0.72); y = side * (0.095 + 0.42 * rng.beta(1.5, 1.9)) * r + wave(x)
        if len(done) >= 12 or egg(np.array(x), np.array(y)) > 0.82 or any(math.hypot((x - p) * 0.72, y - q) < 0.215 for p, q in done): continue
        q = rng.random(); done.append((x, y)); out.append(ellipsoid((x, y + yb(x), -0.026 + 0.012 * q), (0.083 + 0.012 * q, 0.055 + 0.007 * q, 0.030), rot(16 * rng.normal(), 16 * rng.normal(), rng.normal() * 34), lambda U, V, P, q=q: mix(mix(ink('#94683c'), ink('#c59a5e'), clamp(q + 0.8 * noise(P, 9))), ink('#7a4a34'), 0.55 * smooth(0.55, 1.0, np.abs(np.cos(U * math.pi)))), n=30, tag='seed', gloss=0.6))
    return [move(m, R, c) for m in out]


def stalks():
    cs = spl(SHOOT); out = []; dry = lambda n, P: mix(pins(clamp(n['u'] + 0.2 * noise(P, 5)), [(0, '#9aa864'), (0.6, '#aea264'), (1, '#a07a50')]), ink('#cfcf98'), 0.5 * n['rib'])
    for b in BERRIES:
        R, c = place(b); base = c - R[:, 0] * (b['a'] + 0.006); d = R[:, 0]; a, r, y0 = b['a'], b['r'], float(bow(b)(-b['a'] * 0.96)); at = np.array(cs(b['at'])) + np.array([0, -0.05, 0.02]) if b['at'] else base - d * 0.62 + np.array([0.05, 0.16, 0.0]); mid = (at + base) / 2 + np.array([0.05 * (1 if b['k'] % 2 else -1), 0.03, 0.05]); at[2] = max(at[2], 0.09)
        out += stem([at, mid, base], lambda t: 0.054 + 0.034 * smooth(0.70, 1, t) + 0.028 * smooth(0.14, 0, t), lambda s, a, t, P: mix(pins(clamp(t + 0.3 * noise(P, 4)), [(0, '#a8875a'), (0.5, '#a9a766'), (1, '#9a9a6a')]), ink('#b0685e'), 0.35 * smooth(0.0, 0.5, noise(P, 3))), None, 60, 18, tag='stalk')
        for q, k in ((-1, 1.0), (1, 0.82)):  # awl-shaped, arching over the shoulder of the berry
            p = np.array([(-a - 0.030, 0.03, 0.02), (-a - 0.060, 0.17 * k, 0.05), (-a - 0.030, 0.34 * k, 0.05), (-a + 0.075, 0.52 * k, 0.03), (-a + 0.23, 0.635 * k, 0.02)]) * [1, q * r / 0.68, 1] + [0, y0, 0]; out.append(leaf(p @ R.T + c, 0.105, [(0, 0.55), (0.2, 1), (0.6, 0.72), (0.9, 0.25), (1, 0.03)], dry, dry, quilt=0, n=(60, 14), tag='bract'))
    return out


# ---------------------------------------------------------------- shoot and leaves
NODES = [0.085, 0.358, 0.712, 0.985]


def shoot():
    rad = lambda t: 0.150 - 0.070 * smooth(0.05, 1.0, t) - 0.030 * smooth(0.985, 1.0, t) + sum(0.036 * np.exp(-((t - k) / 0.011) ** 2) for k in NODES[:3]) + 0.018 * smooth(0.10, 0.0, t)
    def relief(s, a, t): return (0.016 * smooth(0.0, 0.35, fbm(np.stack([np.cos(a) * 2.4, np.sin(a) * 2.4, s * 0.35], -1), 1.5, 3)) + 0.004 * noise(np.stack([np.cos(a) * 5, np.sin(a) * 5, s], -1), 1.5)) * smooth(0.55, 0.05, t)
    def color(s, a, t, P):
        f = fbm(np.stack([np.cos(a) * 2.4, np.sin(a) * 2.4, s * 0.35], -1), 1.5, 3); old = mix(pins(clamp(0.5 + f), [(0, '#8b6448'), (0.5, '#a67e5a'), (1, '#cdb08a')]), ink('#dcc7a4'), 0.5 * smooth(0.25, 0.45, f)); new = pins(clamp(0.5 + 0.7 * noise(P, 2.2) + 0.25 * np.cos(a - 0.8)), [(0, '#a8694e'), (0.5, '#b08d5c'), (1, '#aeb070')]); k = smooth(0.10, 0.42, t)[..., None]; c = old * (1 - k) + new * k
        return mix(c, ink('#7c5a44'), 0.55 * sum(np.exp(-((t - q) / 0.004) ** 2) for q in NODES[:3]))
    wood = lambda u, a, P: pins(clamp(u + 0.04 * np.sin(a * 7)), [(0, '#b08a5e'), (0.16, '#cda873'), (0.24, '#efe0bc'), (0.80, '#e2cfa2'), (0.88, '#9a7a54'), (1, '#7a5a42')])
    return stem(SHOOT, rad, color, relief, 520, 48, 0.17, wood, tag='shoot', gloss=0.2) + buds()


def buds():
    """Opposite scaly buds, plump on the older wood, just starting in the axils of this year's leaves, and one at the tip."""
    cs = spl(SHOOT); C, T, N, B = [q[0] for q in frame_at(cs, np.array([1.0]))]
    out = [move(lathe([(-0.05, 0), (-0.04, 0.050), (0.03, 0.074), (0.12, 0.066), (0.21, 0.036), (0.26, 0)], 50, 36, lambda U, V, P: pins(clamp(0.9 * U + 0.3 * np.cos(V * TAU * 2)), [(0, '#a9ae6a'), (0.5, '#bb8f60'), (1, '#9c6048')]), tag='bud', gloss=0.3), axes(T), C)]
    for t, k in ((NODES[0], 1.0), (NODES[1], 0.55), (NODES[2], 0.50)):
        C, T, N, B = [q[0] for q in frame_at(cs, np.array([t]))]
        for s in (-1, 1): d = unit(T * 1.0 + B * s * 0.62 + N * 0.25); out.append(move(lathe([(0, 0.07), (0.05, 0.115), (0.14, 0.135), (0.25, 0.115), (0.34, 0.070), (0.40, 0.030), (0.42, 0)], 60, 40, lambda U, V, P: pins(clamp(0.8 * U + 0.35 * smooth(-0.2, 0.2, np.cos(V * TAU * 2 + U * 9))), [(0, '#a9b06c'), (0.45, '#b99a64'), (1, '#96704c')]), lambda P, a, t: 0.007 * np.sign(np.cos(a * 2 + t * 9)), tag='bud', gloss=0.3), axes(d), C + B * s * 0.09 + T * 0.03 + N * 0.03, k))
    return out


OVAL = [(0, 0.05), (0.02, 0.17), (0.06, 0.45), (0.13, 0.73), (0.25, 0.95), (0.38, 1.0), (0.54, 0.94), (0.69, 0.78), (0.82, 0.55), (0.91, 0.335), (0.965, 0.175), (0.99, 0.080), (1, 0.0)]


def green(k):
    o = k * 6.7
    def top(n, P):
        c = pins(clamp(0.50 + 0.55 * fbm(P + o, 0.9, 3) + 0.16 * n['panel'] - 0.16 * np.abs(n['s']) + 0.10 * (n['s'] < 0)), [(0, '#6d8c62'), (0.5, '#86a274'), (1, '#a6b98c')]); c = mix(c, ink('#5f7f58'), 0.20 * n['net']); c = mix(c, ink('#bccb9e'), clamp(0.85 * n['side'] + 0.95 * n['rib'])); f, _, i = worley(P + o, 1.9, 8); c = mix(c, ink('#b59a64'), 0.75 * smooth(0.13, 0.07, f + 0.03 * noise(P, 9)) * (i > 0.80)); return mix(c, ink('#a8a868'), 0.55 * smooth(0.95, 1.0, np.abs(n['s']) + 0.02 * noise(P, 6)))
    def under(n, P):
        c = pins(clamp(0.55 + 0.5 * fbm(P + o, 1.0, 3)), [(0, '#a5b795'), (0.5, '#b7c5a6'), (1, '#cbd5bb')]); c = mix(c, ink('#93a883'), 0.55 * n['net']); return mix(c, ink('#d8dec0'), clamp(0.9 * n['side'] + n['rib']))
    return top, under


def petiole(c, blade, n, tag, r=0.050):
    """The short leaf stalk: half sunk at the leaf base, then diving into the midrib."""
    mid = blade['v'].reshape(n[0], n[1], 3)[:, n[1] // 2]; a = mid[0]; k = [int(n[0] * q) for q in (0.05, 0.13, 0.24)]; pts = np.array([c, (c + a) / 2 + [0, 0, 0.02], a - [0, 0, 0.2 * r], mid[k[0]] - [0, 0, 0.5 * r], mid[k[1]] - [0, 0, 0.8 * r], mid[k[2]] - [0, 0, 1.15 * r]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; ta = s[2] / s[-1]
    return tube(pts, lambda t: r * (1 + 0.5 * np.exp(-(t / (0.3 * ta)) ** 2)) * (1 - 0.6 * smooth(ta * 0.9, 1, t)), 120, 16, lambda U, V, P: mix(ink('#b0b277'), ink('#bccb9e'), smooth(ta * 0.9, ta + 0.15, U)), tag, gloss=0.3)


def leaves():
    """(node, heading, length, width, bend, z at base, middle and tip, roll at base and tip)"""
    cs = spl(SHOOT); out = []; n = (250, 131)
    rows = [(0.358, 101, 3.45, 1.66, -30, 1.20, 1.42, 1.00, 6, -12), (0.366, 199, 3.35, 1.56, 34, 0.95, 0.62, 0.24, -8, 6), (0.712, 64, 3.70, 1.74, -30, 1.20, 1.36, 0.76, -8, 10), (0.722, -46, 3.30, 1.56, -20, 0.88, 0.17, 0.09, -10, -6), (0.965, 47, 1.95, 0.88, -34, 1.02, 1.18, 0.84, -10, 10), (0.965, -10, 1.75, 0.78, -34, 1.00, 1.08, 0.70, 10, -8), (0.092, 106, 1.75, 0.84, -36, 1.12, 1.28, 0.98, 8, -14)]
    for k, (t, h, L, w, bend, z0, z1, z2, r0, r1) in enumerate(rows):
        c = np.array(cs(t)); u = np.linspace(0, 1, 9); g = np.radians(h + bend * (u - 0.35)); d = np.stack([np.cos(g), np.sin(g)], 1); start = c[:2] + d[0] * (0.25 if L > 2.5 else 0.12); xy = np.concatenate([[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * L / 8, axis=0)]) + start; z = np.where(u <= 0.5, z0 + (z1 - z0) * np.sin(clamp(u * 2) * math.pi / 2), z1 + (z2 - z1) * (1 - np.cos(clamp(u * 2 - 1) * math.pi / 2)))
        top, under = green(k); m = leaf(np.column_stack([xy, z]), w, OVAL, top, under, (r0, r1), 0.16, 0.13, 7 if L > 2.5 else 6, 50, 0.026, 0.016, n, seed=k * 3.7, tag=f'leaf{k}', gloss=0.22); out += [m, petiole(c, m, n, f'leaf{k}', 0.050 if L > 2.5 else 0.040)]
    tip = np.array(cs(1.0)); T = unit(cs(1.0, 1)); h0 = math.degrees(math.atan2(T[1], T[0])); fresh = lambda q, P: mix(mix(pins(clamp(0.5 + 0.6 * fbm(P, 1.6, 3) + 0.2 * q['panel']), [(0, '#92ab68'), (0.5, '#a9bd7e'), (1, '#c3cf9a')]), ink('#b07c5c'), 0.45 * smooth(0.6, 1.0, np.abs(q['s']))), ink('#cbd3a4'), clamp(0.7 * q['side'] + q['rib']))
    for k, (dh, L, w, bend, roll) in enumerate([(24, 0.80, 0.27, 30, 24), (4, 0.62, 0.22, -20, -22)]):  # the next pair, just unfolding
        u = np.linspace(0, 1, 7); g = np.radians(h0 + dh + bend * (u - 0.2)); d = np.stack([np.cos(g), np.sin(g)], 1); xy = np.concatenate([[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * L / 6, axis=0)]) + tip[:2]; out.append(leaf(np.column_stack([xy, tip[2] + 0.10 * np.sin(u * 2.2)]), w, OVAL, fresh, fresh, (roll * 0.4, roll), 0.32, 0.06, 5, 48, 0.008, 0.02, (120, 60), seed=k * 5.1 + 40, tag=f'young{k}', gloss=0.3))
    return out


def whole(): return [m for b in BERRIES for m in [whole_berry(b)] + scars(b)] + stalks() + leaves() + shoot(), FRAME


def section():
    out = []
    for b in BERRIES: out += cut_berry(b) if b['cut'] else [whole_berry(b)] + scars(b)
    return out + stalks() + leaves() + shoot(), FRAME
