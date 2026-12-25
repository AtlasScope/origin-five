"""Terminalia ferdinandiana Exell. Tip of a fruiting branch: broad leaves crowded at the end of the twig, one spike
with three ripe fruits. Fruits and spike are at the scale of the bar. The leaves, 11 to 33 cm long in life, are drawn
at about one quarter of that scale so that they fit behind the fruits.
Section: two fruits halved lengthwise, one with its fibrous stone left whole, one with the stone sawn through."""
from atelier import *

FRAME = (0.36, 0.70, 9.3, 1.10)
TWIG = [(1.62, 4.92, 1.05), (1.18, 4.16, 1.12), (0.62, 3.36, 1.18), (0.16, 2.78, 1.22), (-0.06, 2.42, 1.24)]
SPIKE = [(0.24, 2.96, 1.22), (0.57, 2.26, 1.42), (0.53, 1.36, 1.50), (0.32, 0.50, 1.46), (0.26, -0.34, 1.30), (0.35, -1.02, 1.08)]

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


def leaf(pts, width, prof, top, under, roll=(0, 0), fold=0.10, arch=0.10, veins=7, alpha=54, quilt=0.022, wave=0.0, n=(300, 220), seed=0, tag='leaf', **mat):
    """Broad leaf swept along a curved midrib with arching side veins sunk between raised panels.
    prof = [(t, half width 0..1)], roll in degrees at base and tip. top/under(net, P) color the two faces."""
    from scipy.interpolate import PchipInterpolator
    cs = spl(pts); w = PchipInterpolator(*np.array(prof).T); L = cs.length
    def fn(U, V):
        t = U[:, 0]; C, T, N, B = frame_at(cs, t); q = np.radians(roll[0] + (roll[1] - roll[0]) * smooth(0.05, 1, t))[:, None]; S = np.cos(q) * -B + np.sin(q) * N; M = np.cross(T, S); s = V * 2 - 1; k = np.abs(s)
        h = width / 2 * w(U) * (1 + 0.045 * noise(np.stack([U * L * 0.9, np.sign(s) * 3.0 + seed, 0 * U], -1)) + 0.012 * noise(np.stack([U * L * 3.2, np.sign(s) * 5.0 + seed, 0 * U], -1))); Y = k * h; gap = L * 0.84 / veins
        lead = Y / math.tan(math.radians(alpha)) + 0.34 * Y ** 2 / width; ph = (U * L - lead) / gap + 0.34 * (s > 0) + 0.07 * noise(np.stack([Y * 1.5, U * 3 + seed, np.sign(s)], -1)); d = np.abs(ph - np.round(ph)) * gap * math.sin(math.radians(alpha)); live = smooth(0.30, 0.70, ph) * smooth(veins + 0.9, veins + 0.3, ph) * smooth(1.0, 0.88, k)
        side = np.exp(-(d / (0.019 * (1.25 - 0.65 * k))) ** 2) * live; rib = np.exp(-(Y / (0.044 * (1.15 - 0.80 * U) + 0.005)) ** 2); f, g, i = worley(np.stack([U * L, s * h, 0 * U + seed], -1), 4.6, 2); net = smooth(0.05, 0.0, g - f) * smooth(1.0, 0.9, k)
        z = fold * width * (k ** 1.2) * w(U) - arch * width * k ** 2.4 * w(U) + quilt * (0.5 - 0.5 * np.cos(TAU * ph)) * live * smooth(0.0, 0.18, k) * smooth(1.0, 0.7, k) - 0.020 * np.exp(-(Y / 0.10) ** 2) + 0.012 * rib + 0.004 * side - 0.002 * net + wave * width * np.sin(U * L * 1.7 + seed + 1.2 * np.sign(s)) * k ** 2 + 0.035 * noise(np.stack([U * L, s * h, 0 * U + seed], -1), 0.9)
        p = C[:, None] + (s * h)[..., None] * S[:, None] + z[..., None] * M[:, None]; fn.q = dict(side=side, rib=rib, net=net, s=s, u=U, panel=(0.5 - 0.5 * np.cos(TAU * ph)) * live); return p[..., 0], p[..., 1], p[..., 2]
    def col(U, V, P):
        g = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); up = smooth(-0.02, 0.02, g[..., 2] / (np.linalg.norm(g, axis=-1) + 1e-12))[..., None]; return top(fn.q, P) * up + under(fn.q, P) * (1 - up)
    return surface(fn, n[0], n[1], col, tag=tag, **mat)


GLINT = unit(unit([-0.9, 0.95, 1.25]) + np.array([0, 0, 1.0]))


def glint(m, size=9.0, soft=8.0, color='#fbf8e4', amt=0.8, ragged=2.5, freq=2.2):
    """Leave the paper paler where the surface faces the light, as a colorist would."""
    m = dict(m); v, f = m['v'], m['f']; n = np.zeros_like(v); q = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    for k in range(4): np.add.at(n, f[:, k], q)
    n = unit(n); n = n * np.sign(((v - v.mean(0)) * n).sum(1).mean()); d = np.degrees(np.arccos(clamp(n @ GLINT, -1, 1))) + ragged * noise(v, freq); m['c'] = mix(m['c'], ink(color), amt * smooth(size + soft, size, d)); return m


# ---------------------------------------------------------------- fruit
# c center, h heading and e tilt of the beak toward the reader, s scale, at on the spike, cut: None, 'stone' whole or 'sawn'
FRUITS = [dict(c=(-1.17, -0.56, 1.02), h=-114, e=7, s=1.05, at=0.57, k=1, cut='stone'), dict(c=(1.82, -0.86, 0.98), h=-61, e=11, s=1.03, at=0.66, k=2, cut=None), dict(c=(0.19, -2.46, 0.92), h=-99, e=6, s=1.06, at=1.0, k=3, cut='sawn')]
BASE = -1.05  # where the stalk meets the fruit
BODY = [(-1.05, 0), (-1.035, 0.165), (-0.965, 0.365), (-0.79, 0.585), (-0.51, 0.735), (-0.13, 0.790), (0.26, 0.760), (0.56, 0.655), (0.76, 0.505), (0.885, 0.340), (0.955, 0.215), (1.035, 0.142), (1.145, 0.092), (1.245, 0.052), (1.297, 0.026), (1.31, 0)]
STONE = [(-0.74, 0), (-0.72, 0.105), (-0.63, 0.245), (-0.41, 0.400), (-0.08, 0.485), (0.22, 0.460), (0.48, 0.350), (0.67, 0.200), (0.79, 0.080), (0.83, 0)]


def lumps(k):
    r = np.random.default_rng(k + 5); p = r.random(3) * TAU
    return lambda P, a, t: (0.014 * np.cos(5 * a + p[0]) + 0.010 * np.cos(2 * a + p[1])) * smooth(0.02, 0.3, t) * smooth(0.9, 0.6, t) + 0.035 * fbm(P + k * 7, 0.9, 2) * smooth(0.95, 0.75, t) + 0.006 * noise(P + k * 5, 4)


def hook(k): return lambda x: (0.085 if k % 2 else -0.07) * smooth(0.78, 1.34, x) ** 1.3


def skin_color(k):
    o = np.random.default_rng(k + 31).random(3) * 40
    def c(U, V, P):
        q = P + o; t = clamp(0.50 + 0.62 * fbm(q, 0.75, 3) - 0.16 * smooth(0.2, 1.0, U) + 0.10 * noise(np.stack([P[..., 0] * 0.4, np.cos(V * TAU) * 2.5, np.sin(V * TAU) * 2.5], -1), 1.3, k)); c = pins(t, [(0, '#b6c478'), (0.35, '#cbd38c'), (0.70, '#dbdca0'), (1, '#e9e4b6')])
        c = mix(c, ink('#dcb58c'), 0.42 * smooth(0.10, 0.55, fbm(q, 0.6, 2, 8))); f, _, i = worley(q, 6.2, 3); c = mix(c, ink('#8a6c3a'), 0.80 * smooth(0.17, 0.09, f + 0.05 * noise(q, 14)) * (i > 0.66)); f, _, i = worley(q, 1.5, 6)
        c = mix(c, ink('#a08a56'), 0.50 * smooth(0.13, 0.05, f + 0.05 * noise(q, 7)) * (i > 0.70)); c = mix(c, ink('#93a95c'), 0.60 * smooth(0.10, 0.0, U)); c = mix(c, ink('#b0a860'), 0.55 * smooth(0.86, 0.95, U)); return mix(c, ink('#6e5836'), 0.85 * smooth(0.965, 0.985, U))
    return c


def pose(b): h, e = math.radians(b['h']), math.radians(b['e']); return axes([math.cos(h) * math.cos(e), math.sin(h) * math.cos(e), math.sin(e)]), np.array(b['c'])


def splines(p):
    from scipy.interpolate import PchipInterpolator
    p = np.array(p); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s /= s[-1]; return PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1])


def skin(b, a0=0.0, a1=TAU, nv=260):
    fx, fr = splines(BODY); bump, y0, paint = lumps(b['k']), hook(b['k']), skin_color(b['k'])
    def fn(U, V): x, q, t = fx(U), np.maximum(fr(U), 0), a0 + V * (a1 - a0); y, z = np.cos(t), np.sin(t); q = q + bump(np.stack([x, q * y, q * z], -1), t, U) * smooth(0, 0.03, U) * smooth(1, 0.97, U); return x, q * y + y0(x), q * z
    return surface(fn, 320, nv, lambda U, V, P: paint(U, (a0 + V * (a1 - a0)) / TAU, P), close_v=a1 - a0 > 6.2, tag=f"fruit{b['k'] % 2}", gloss=0.46)


def fibers(P, a):
    """Woody network of the stone: long strands that part and meet again."""
    w = a + 0.16 * noise(P, 2.4); q = np.stack([P[..., 0] * 0.62, np.cos(w) * 1.75, np.sin(w) * 1.75], -1); f, g, i = worley(q, 3.0, 4); return smooth(0.15, 0.02, g - f), noise(np.stack([P[..., 0] * 1.0, np.cos(w) * 7, np.sin(w) * 7], -1)) * 0.7 + noise(np.stack([P[..., 0] * 1.6, np.cos(w) * 15, np.sin(w) * 15], -1)) * 0.45, i


def stone_color(U, V, P):
    n, st, i = fibers(P, V * TAU); c = pins(clamp(0.50 + 0.45 * st + 0.25 * (i - 0.5) + 0.3 * fbm(P, 2, 2)), [(0, '#a47f4e'), (0.5, '#c4a06a'), (1, '#dec18d')]); c = mix(c, ink('#ecd9ae'), 0.70 * n); return mix(c, ink('#8a6438'), 0.45 * smooth(0.0, -0.55, st))


def stone_relief(P, a, t): n, st, i = fibers(P, a); return 0.020 * n + 0.012 * st - 0.008


def flesh_paint(x, y, d, rho, k, sawn):
    """Color of the cut face. d = 1 at the surface of the stone, rho = 1 at the skin."""
    P = np.stack([x, y, 0 * x + k * 3.3], -1); ang = np.arctan2(y, x * 0.8); st = noise(np.stack([np.cos(ang) * 9, np.sin(ang) * 9, d * 0.5 + k], -1)) * 0.6 + noise(np.stack([np.cos(ang) * 21, np.sin(ang) * 21, d * 0.7 + k], -1)) * 0.4; m = fbm(P, 1.5, 3)
    c = pins(clamp(0.72 * smooth(0.62, 0.95, rho) + 0.28 * smooth(0.93, 0.99, rho) + 0.12 * m + 0.10 * st), [(0, '#f2ebc4'), (0.45, '#ecebbb'), (0.72, '#dfe3a6'), (1, '#b3c273')]); c = mix(c, ink('#fbf8e2'), 0.45 * smooth(0.1, 0.6, st) * smooth(1.0, 0.85, rho)); c = mix(c, ink('#cdb98a'), 0.60 * smooth(1.55, 1.0, d + 0.35 * np.maximum(st, 0)) * smooth(-0.25, 0.35, st)); c = mix(c, ink('#cdbf8c'), 0.55 * np.exp(-((y - 0.02 * np.sin(x * 9)) / 0.030) ** 2) * smooth(-0.66, -0.80, x)); c = mix(c, ink('#869c50'), 0.8 * smooth(0.970, 0.988, rho))
    c = mix(c, ink('#a8895a'), 0.55 * np.exp(-((d - 1.02) / 0.035) ** 2))
    if sawn:
        q = np.stack([x * 1.3, y * 5.5, 0 * x + k], -1); g = noise(q, 1.6); f, h, i = worley(np.stack([x * 1.5, y * 3.2, 0 * x + k], -1), 3.0, 2); w = pins(clamp(0.5 + 0.55 * g + 0.25 * m), [(0, '#a27c4c'), (0.5, '#c59f69'), (1, '#dfc290')]); kd0 = kernel(x, y); bend = y / np.maximum(0.25, 1.0 - 0.55 * (x / 0.8) ** 2) + 0.03 * noise(np.stack([x * 1.5, y * 2, 0 * x + k], -1)); v = noise(np.stack([x * 0.9, bend * 17, 0 * x + k], -1)); v2 = noise(np.stack([x * 1.6, bend * 34, 0 * x + k + 5], -1)); w = mix(w, ink('#8a6236'), 0.62 * smooth(0.12, 0.55, v)); w = mix(w, ink('#efd9aa'), 0.60 * smooth(0.18, 0.60, -v)); w = mix(w, ink('#805a32'), 0.40 * smooth(0.20, 0.6, v2))
        pit = worley(np.stack([x * 2.1, bend * 6.2, 0 * x + k], -1), 1.35, 7); w = mix(w, ink('#6a4726'), 0.85 * smooth(0.19, 0.11, pit[0]) * (pit[2] > 0.35) * smooth(0.95, 0.85, d) * smooth(1.25, 1.55, kd0)); w = mix(w, ink('#8f6a3e'), 0.7 * np.exp(-((d - 0.965) / 0.03) ** 2)); c = c * (d >= 1)[..., None] + w * (d < 1)[..., None]
        kd = kernel(x, y); c = mix(c, ink('#7d5530'), 0.9 * smooth(1.24, 1.12, kd)); c = mix(c, ink('#b0713f'), smooth(1.08, 1.00, kd)); c = mix(c, ink('#f7eed4'), smooth(0.93, 0.85, kd)); c = mix(c, ink('#d9c592'), 0.75 * smooth(0.82, 0.72, kd) * np.exp(-((y - 0.018 * np.sin((x + 0.03) * 4)) / 0.011) ** 2))
    return c


def kernel(x, y): x = x + 0.03; y = y - 0.018 * np.sin(x * 4); return np.sqrt(np.abs(x / 0.40) ** 2.2 + (y / (0.122 * (1 - 0.42 * x))) ** 2)


def cut_fruit(b):
    from scipy.interpolate import PchipInterpolator
    R, c = pose(b); k = b['k']; sawn = b['cut'] == 'sawn'; fx, fr = splines(BODY); bump, y0 = lumps(k), hook(k); st = np.array(STONE); rs = PchipInterpolator(np.linspace(0, 1, 200), PchipInterpolator(st[:, 0], st[:, 1])(np.linspace(st[0, 0], st[-1, 0], 200)))
    xs = np.linspace(st[0, 0], st[-1, 0], 400); xc = 0.02; ang = np.arctan2(rs((xs - xs[0]) / (xs[-1] - xs[0])), xs - xc); rad = np.hypot(rs((xs - xs[0]) / (xs[-1] - xs[0])), xs - xc); o = np.argsort(ang); ang, rad = ang[o], rad[o]
    def soft(x, y): return np.hypot(x - xc, y) / np.interp(np.abs(np.arctan2(y, x - xc)), ang, rad)  # polar, 1 on the outline of the stone
    def fn(U, V):
        e = V * 2 - 1; x, q = fx(U), np.maximum(fr(U), 0); q = q + bump(np.stack([x, q * np.sign(e), 0 * x], -1), np.where(e < 0, math.pi, 0), U) * smooth(0, 0.03, U) * smooth(1, 0.97, U); y = e * q; rho = np.sqrt((x / 1.05) ** 2 + (y / 0.79) ** 2) * (x < 0) + np.abs(e) * (x >= 0); rho = np.maximum(rho, np.abs(e)); d = soft(x, y); P = np.stack([x, y, 0 * x + k], -1); fn.q = x, y, d, rho
        z = (0.005 * noise(P, 9) + 0.010 * fbm(P, 1.6, 2)) * smooth(1, 0.94, rho) - 0.030 * smooth(0.95, 1.0, np.abs(e)) - 0.035 * smooth(1.35, 1.0, d) * (not sawn)
        if sawn: kd = kernel(x, y); z = z + 0.020 * (d < 1) + 0.012 * noise(np.stack([x * 1.3, y * 6, 0 * x], -1), 2) * (d < 1) - 0.045 * smooth(1.24, 1.10, kd) + 0.070 * smooth(1.08, 0.86, kd)
        return x, y + y0(x), z
    out = [skin(b, math.pi, TAU, 130), surface(fn, 340, 260, lambda U, V, P: flesh_paint(*fn.q, k, sawn), tag=f'fruit{k % 2}', gloss=0.42 if sawn else 0.55)]
    if not sawn: out.append(lathe(STONE, 280, 260, stone_color, stone_relief, squash=(1, 0.92), tag='stone', gloss=0.18))
    return [move(m, R, c, b['s']) for m in out]


def whole_fruit(b): R, c = pose(b); return glint(move(skin(b), R, c, b['s']), 4, 17, '#fbf8df', 0.80, 3.5, 1.6)


# ---------------------------------------------------------------- spike, twig, leaves


def spike():
    """The wiry fruiting axis with its stalks, one of them left bare by a fallen fruit, and one young fruit."""
    cs = spl(SPIKE); tan = lambda s, a, t, P: mix(pins(clamp(0.5 + 0.7 * noise(P, 2.0) + 0.2 * np.cos(a - 1)), [(0, '#8f6a48'), (0.5, '#b08a5c'), (1, '#c6b07a')]), ink('#7a5238'), 0.5 * smooth(0.25, 0.6, noise(P, 6)))
    warts = [0.14, 0.25, 0.36, 0.47, 0.56, 0.62, 0.72, 0.83, 0.92]; out = stem(SPIKE, lambda t: 0.070 - 0.016 * t + sum(0.026 * np.exp(-((t - w) / 0.009) ** 2) for w in warts) + 0.05 * smooth(0.05, 0, t), tan, lambda s, a, t: 0.006 * noise(np.stack([np.cos(a) * 3, np.sin(a) * 3, s * 2], -1), 1.5), 340, 26, tag='spike', gloss=0.2)
    for b in FRUITS:
        R, c = pose(b); d = R[:, 0]; base = c + d * BASE * b['s']; at = np.array(cs(b['at'])); pts = [at, at * 0.55 + base * 0.45 + np.array([0, 0.09, 0.05]), base - d * 0.10, base + d * 0.012] if b['at'] < 1 else [at, (at + base) / 2 + np.array([0.02, 0, 0.01]), base + d * 0.012]
        out += stem(pts, lambda t: 0.048 + 0.048 * smooth(0.60, 0.97, t) + 0.034 * smooth(0.16, 0, t), lambda s, a, t, P: mix(pins(clamp(t + 0.25 * noise(P, 3)), [(0, '#b1905f'), (0.5, '#bdab6c'), (1, '#a9ae66')]), ink('#8e6b44'), 0.4 * smooth(0.2, 0.6, noise(P, 7))), None, 90, 20, tag='stalk')
    for t, h, L in ((0.80, 168, 0.36),):
        p = np.array(cs(t)); g = math.radians(h); e = p + np.array([math.cos(g), math.sin(g), 0.1]) * L; out += stem([p, (p + e) / 2 + np.array([0, 0.04, 0.02]), e], lambda t: 0.036 + 0.018 * smooth(0.9, 1, t), tan, None, 50, 14, tag='stalk')
    p = np.array(cs(0.44)); e = p + np.array([-0.46, 0.05, 0.10]); out += stem([p, (p + e) / 2 + np.array([0, 0.05, 0.02]), e], lambda t: 0.036 + 0.02 * smooth(0.8, 1, t), tan, None, 50, 14, tag='stalk')
    young = lathe([(x * 0.33, r * 0.27) for x, r in BODY], 120, 120, lambda U, V, P: mix(pins(clamp(0.4 + 0.5 * fbm(P, 3, 2)), [(0, '#8fa85a'), (1, '#b7c67c')]), ink('#7b8f4a'), 0.5 * smooth(0.5, 1, np.cos(V * TAU * 5))), lambda P, a, t: 0.014 * np.cos(5 * a) * smooth(0, 0.3, t) * smooth(1, 0.7, t), tag='young', gloss=0.4); d = unit([-0.80, -0.62, 0.05]); out.append(move(young, axes(d), e + d * 0.36)); return out


def branch():
    rad = lambda t: 0.195 - 0.035 * t + 0.030 * np.exp(-((t - 0.90) / 0.06) ** 2) - 0.055 * smooth(0.93, 1.0, t) + sum(0.022 * np.exp(-((t - w) / 0.012) ** 2) for w in (0.18, 0.34, 0.52, 0.66, 0.76, 0.84))
    f = lambda s, a: fbm(np.stack([np.cos(a) * 1.7, np.sin(a) * 1.7, s * 0.8], -1), 1.6, 4, 3)
    def color(s, a, t, P): q = f(s, a); c = pins(clamp(0.5 + 0.8 * q), [(0, '#7d6150'), (0.5, '#a08672'), (1, '#c9b8a0')]); L, _, i = worley(np.stack([np.cos(a) * 1.0, np.sin(a) * 1.0, s * 2.4], -1), 1.6, 6); c = mix(c, ink('#e0d3ba'), 0.8 * smooth(0.24, 0.14, L) * (i > 0.45)); c = mix(c, ink('#6a4b3a'), 0.6 * sum(np.exp(-((t - w) / 0.007) ** 2) for w in (0.18, 0.34, 0.52, 0.66, 0.76, 0.84))); return mix(c, ink('#a98a5a'), 0.6 * smooth(0.80, 0.97, t))
    wood = lambda u, a, P: pins(clamp(u + 0.04 * np.sin(a * 7)), [(0, '#a5784c'), (0.18, '#caa36e'), (0.26, '#ecdcb6'), (0.80, '#dfca9b'), (0.87, '#94724e'), (1, '#6f5341')])
    tip = np.array(TWIG[-1]); d = unit(tip - np.array(TWIG[-2])); scales = lambda U, V, P: mix(pins(clamp(0.75 * U + 0.4 * smooth(-0.2, 0.2, np.cos(V * TAU * 2 + U * 8))), [(0, '#a88d5e'), (0.5, '#b7a469'), (1, '#8f9a58')]), ink('#7c5a3c'), 0.45 * smooth(0.12, 0.0, U))
    bud = move(lathe([(-0.06, 0), (-0.05, 0.085), (0.03, 0.118), (0.13, 0.112), (0.24, 0.078), (0.33, 0.034), (0.37, 0)], 80, 60, scales, lambda P, a, t: 0.006 * np.tanh(2.5 * np.cos(a * 2 + t * 7)), tag='bud', gloss=0.3), axes(d), tip)
    return stem(TWIG, rad, color, lambda s, a, t: 0.020 * f(s, a), 420, 60, 0.24, wood, tag='twig', gloss=0.15) + [bud]


ROUND = [(0, 0.06), (0.012, 0.20), (0.05, 0.50), (0.13, 0.78), (0.27, 0.95), (0.42, 1.0), (0.58, 0.98), (0.73, 0.88), (0.86, 0.69), (0.94, 0.475), (0.98, 0.285), (0.995, 0.145), (1, 0.0)]
OVATE = [(0, 0.08), (0.012, 0.28), (0.05, 0.64), (0.13, 0.90), (0.25, 1.0), (0.40, 0.99), (0.56, 0.90), (0.72, 0.755), (0.85, 0.555), (0.94, 0.375), (0.98, 0.225), (0.995, 0.115), (1, 0.0)]
OBOVATE = [(0, 0.05), (0.012, 0.13), (0.05, 0.32), (0.14, 0.58), (0.30, 0.83), (0.46, 0.97), (0.60, 1.0), (0.74, 0.94), (0.86, 0.77), (0.94, 0.54), (0.98, 0.325), (0.995, 0.165), (1, 0.0)]
YOUNG = [(0, 0.06), (0.02, 0.18), (0.10, 0.52), (0.25, 0.86), (0.42, 1.0), (0.60, 0.92), (0.78, 0.62), (0.90, 0.32), (0.97, 0.13), (1, 0.0)]


def green(k):
    o = k * 6.7
    def top(n, P):
        c = pins(clamp(0.50 + 0.60 * fbm(P + o, 0.6, 3) + 0.16 * n['panel'] - 0.14 * np.abs(n['s']) + 0.08 * (n['s'] < 0)), [(0, '#83a166'), (0.5, '#a0b87c'), (1, '#c1ce98')]); c = mix(c, ink('#7f9c62'), 0.16 * n['net']); c = mix(c, ink('#dadba8'), clamp(0.75 * n['side'] + 1.0 * n['rib'])); f, _, i = worley(P + o, 1.5, 8); c = mix(c, ink('#7a5358'), 0.70 * smooth(0.10, 0.05, f + 0.03 * noise(P, 9)) * (i > 0.62)); f, _, i = worley(P + o, 0.75, 5); c = mix(c, ink('#c0a865'), 0.45 * smooth(0.22, 0.08, f + 0.06 * noise(P, 5)) * (i > 0.6))
        return mix(c, ink('#b9a765'), 0.60 * smooth(0.955, 1.0, np.abs(n['s']) + 0.03 * noise(P, 4)))
    def under(n, P):
        c = pins(clamp(0.55 + 0.5 * fbm(P + o, 0.8, 3)), [(0, '#bac79c'), (0.5, '#c9d2ac'), (1, '#d9dec2')]); c = mix(c, ink('#a9b98a'), 0.4 * n['net']); return mix(c, ink('#e3dfb6'), clamp(0.9 * n['side'] + n['rib']))
    return top, under


def petiole(c, blade, n, tag, r=0.066):
    """Leaf stalk from the twig into the blade: it lies half sunk at the leaf base and dives into the midrib."""
    mid = blade['v'].reshape(n[0], n[1], 3)[:, n[1] // 2]; a = mid[0]; k = [int(n[0] * q) for q in (0.05, 0.13, 0.24)]; side = np.cross(unit(a - c), [0, 0, 1.0]); sag = 0.045 * np.linalg.norm(a - c) * (1 if a[0] < c[0] else -1)
    pts = np.array([c, c * 0.66 + a * 0.34 + side * sag, c * 0.28 + a * 0.72 + side * sag * 0.9, a - [0, 0, 0.2 * r], mid[k[0]] - [0, 0, 0.45 * r], mid[k[1]] - [0, 0, 0.75 * r], mid[k[2]] - [0, 0, 1.1 * r]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; ta = s[3] / s[-1]
    return tube(pts, lambda t: r * (1 + 0.55 * np.exp(-(t / (0.10 * ta)) ** 2)) * (1 - 0.55 * smooth(ta * 0.9, 1, t)), 150, 18, lambda U, V, P: mix(mix(ink('#c3b878'), ink('#b19a62'), clamp(0.45 + 0.8 * noise(P, 3))), ink('#dadba8'), smooth(ta * 0.92, ta + 0.10, U)), tag, gloss=0.3)


def leaves():
    """(on the twig, heading, petiole, length, width, bend, z at base, middle and tip, roll at base and tip, outline)"""
    cs = spl(TWIG); out = []; n = (300, 220)
    rows = [(0.86, 160, 0.98, 3.05, 2.30, 18, 1.22, 1.20, 0.60, 8, -10, ROUND), (0.96, 210, 0.92, 2.90, 2.36, 18, 1.02, 0.76, 0.28, -8, 12, OVATE), (0.70, 13, 1.00, 2.95, 2.24, -14, 1.28, 1.22, 0.56, -10, 8, OBOVATE), (0.93, -33, 1.10, 2.90, 2.16, -16, 1.08, 0.96, 0.50, 8, -8, ROUND), (0.97, 264, 0.86, 2.90, 2.40, -8, 0.92, 0.46, 0.09, 4, -4, OVATE), (0.72, 114, 0.56, 1.92, 1.50, -20, 0.74, 0.62, 0.30, 6, -8, ROUND)]
    for k, (t, h, pet, L, w, bend, z0, z1, z2, r0, r1, outline) in enumerate(rows):
        c = np.array(cs(t)); u = np.linspace(0, 1, 9); g = np.radians(h + bend * (u - 0.35)); d = np.stack([np.cos(g), np.sin(g)], 1); g0 = math.radians(h - bend * 0.55); start = c[:2] + np.array([math.cos(g0), math.sin(g0)]) * pet; xy = np.concatenate([[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * L / 8, axis=0)]) + start; z = np.where(u <= 0.5, z0 + (z1 - z0) * np.sin(clamp(u * 2) * math.pi / 2), z1 + (z2 - z1) * (1 - np.cos(clamp(u * 2 - 1) * math.pi / 2)))
        top, under = green(k); show = (lambda n_, P, top=top, under=under: mix(top(n_, P), under(n_, P), 0.65)) if k == 4 else top  # the leaf behind the fruit hangs turned over, its paler side up
        m = leaf(np.column_stack([xy, z]), w, outline, show, under, (r0, r1), 0.10, 0.10, 7 if L > 2.5 else 6, 57, 0.015, 0.026, n, seed=k * 3.7 + 1, tag=f'leaf{k}', gloss=0.26); out += [m, petiole(c, m, n, f'leaf{k}')]
    tip = np.array(cs(1.0)); fresh = lambda q, P: mix(mix(pins(clamp(0.5 + 0.6 * fbm(P, 1.6, 3) + 0.2 * q['panel']), [(0, '#97b267'), (0.5, '#adc47c'), (1, '#c8d398')]), ink('#b98e62'), 0.40 * smooth(0.70, 1.0, np.abs(q['s']))), ink('#e0dcab'), clamp(0.8 * q['side'] + q['rib']))
    for k, (h, L, w, bend, z1, z2, roll) in enumerate([(232, 1.02, 0.46, 26, 1.50, 1.28, 30), (283, 0.86, 0.40, -30, 1.42, 1.22, -30)]):  # just unfolding
        u = np.linspace(0, 1, 7); g = np.radians(h + bend * (u - 0.3)); d = np.stack([np.cos(g), np.sin(g)], 1); xy = np.concatenate([[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * L / 6, axis=0)]) + tip[:2]; z = tip[2] + (z1 - tip[2]) * np.sin(u * math.pi / 2) + (z2 - z1) * u ** 2
        out.append(leaf(np.column_stack([xy, z]), w, YOUNG, fresh, fresh, (roll * 0.4, roll), 0.34, 0.06, 6, 50, 0.010, 0.02, (150, 80), seed=k * 5.1 + 40, tag=f'young{k}', gloss=0.35))
    return out


def whole(): return [whole_fruit(b) for b in FRUITS] + spike() + leaves() + branch(), FRAME


def section():
    out = []
    for b in FRUITS: out += cut_fruit(b) if b['cut'] else [whole_fruit(b)]
    return out + spike() + leaves() + branch(), FRAME
