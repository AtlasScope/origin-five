"""Zanthoxylum piperitum (L.) DC. Fruiting twig, magnified: one pinnate leaf, paired thorns, a small branched panicle of warty follicles
from green to rust red, single or twinned on their stalks, some split along the suture to show the single black seed.
Section: the front fruits opened in half (thin husk, pale lining, seed whole, seed halved, or husk empty)."""
from atelier import *
from scipy.interpolate import PchipInterpolator, CubicSpline
FRAME = (0.04, -0.06, 6.4, 1.15)
HALF = np.array([-0.27, 0.285, 0.919])  # half vector between key light and eye, for painted highlights
RIPE = [(0, '#6f9238'), (0.22, '#8fa03f'), (0.42, '#c0923a'), (0.58, '#bf5e2b'), (0.76, '#b23c1e'), (1, '#9c2c1c')]


# ---------------------------------------------------------------- helpers

def shine(m, amt=0.5, power=30, color='#ffffff', breakup=0.0, seed=0):
    """Paint a highlight into the pigment where the surface faces the key light."""
    v, f = m['v'], m['f']; n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); N = np.stack([np.bincount(f.ravel(), np.repeat(n[:, k], 4), len(v)) for k in range(3)], -1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; N = N * np.where(N[:, 2:] < 0, -1, 1); s = clamp(N @ HALF) ** power
    if breakup: s = s * smooth(-0.25, 0.35, fbm(v, breakup, 3, seed))
    return {**m, 'c': mix(m['c'], color, amt * s)}


def sheen(m, c, amt=0.27, power=18, color='#fff4e0'):
    """Soft highlight of a round body centered on c, taken from the sphere and not from its warts."""
    N = m['v'] - np.array(c, float); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; return {**m, 'c': mix(m['c'], color, amt * clamp(N @ HALF) ** power)}


def aim(d, up=(0, 0, 1), roll=0):
    """Rotation taking +X to d, with +Z as close to `up` as it can be."""
    x = np.array(d, float); x /= np.linalg.norm(x); z = np.array(up, float) - x * np.dot(up, x)
    if np.linalg.norm(z) < 1e-3: z = np.array([0, 1.0, 0]) - x * x[1]
    z /= np.linalg.norm(z); return np.stack([x, np.cross(z, x), z], 1) @ rot(roll, 0, 0)


def polar(az, el=0): a, e = np.radians([az, el]); return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])


# ---------------------------------------------------------------- fruit

_i = np.arange(108) + 0.5; _t = np.arccos(1 - 2 * _i / 108); _p = math.pi * (1 + 5 ** 0.5) * _i; GLANDS = np.stack([np.cos(_t), np.sin(_t) * np.cos(_p), np.sin(_t) * np.sin(_p)], -1) + np.random.default_rng(4).normal(size=(108, 3)) * 0.060; GLANDS /= np.linalg.norm(GLANDS, axis=1, keepdims=True)


def gland(D, spin=0.0):
    """Distance in radians from unit directions D to the nearest oil gland."""
    c, s = math.cos(spin), math.sin(spin); G = GLANDS @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T @ rot(0, 0, spin * 40).T; return np.arccos(clamp((D @ G.T).max(-1), -1, 1))


def skin(D, ripe, seed, P):
    d = gland(D, seed); t = clamp(ripe + 0.30 * fbm(D + seed, 1.3, 3) + 0.10 * (D @ np.array([0.2, -0.3, 0.6]))); c = ramp(t, RIPE); c = mix(c, '#f3e2a6', 0.22 * smooth(0.12, 0.21, d) * (1 - 0.75 * smooth(0.45, 0.75, t))); return mix(c, mix('#35591c', '#3f0a0a', smooth(0.40, 0.62, t)), 0.90 * smooth(0.118, 0.082, d)), d


def wart(d): return 0.030 * np.sqrt(clamp(1 - (d / 0.125) ** 2)) - 0.010 * np.exp(-((d - 0.150) / 0.030) ** 2)


def seed_(c, R, r=0.175, tag='seed'):
    m = ellipsoid(c, (r * 1.12, r * 0.96, r * 0.98), R, lambda U, V, P: mix('#0c0c10', '#17161c', clamp(0.4 + fbm(P, 5, 2))), n=54, tag=tag, gloss=0.85); q = (m['v'] - np.array(c)) / r; m = shine(shine(m, 0.10, 7, '#6c7386'), 1.0, 60, '#ffffff'); k = np.exp(-((q @ np.array([0.55, -0.6, 0.35]) - 0.74) / 0.10) ** 2); m['c'] = mix(m['c'], '#6d7688', 0.50 * k); return m


def follicle(c, d, r=0.26, ripe=0.5, seed=0.0, gape=0.0, tag='f', roll=0, n=(118, 156), floor=0.62):
    """One round follicle, stalk at -X, tiny style beak near the apex. gape opens the two valves along the front suture."""
    R = aim(d, roll=roll); c = np.array(c, float)
    def shell(rad, inner):
        def fn(U, V):
            th, ph = U * math.pi, math.pi / 2 + V * TAU; D = np.stack([np.cos(th) * -1, np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)], -1); g = gland(D, seed); su = np.minimum(V, 1 - V) * TAU * np.sin(th); fn.D, fn.su = D, su
            k = 1 + (0 if inner else wart(g) * smooth(0.02, 0.10, su) + 0.10 * np.exp(-((th - math.pi) / 0.16) ** 2) - 0.026 * np.exp(-(su / 0.05) ** 2) * smooth(0.5, 1.2, th) * (gape == 0)); q = D * k[..., None] * rad if np.ndim(k) else D * rad; x, y, z = q[..., 0], q[..., 1] * 0.97, q[..., 2]
            z = np.where(z < 0, z * floor, z) if inner else z; side = np.where(V < 0.5, -1, 1); w = gape * r * clamp((z + r) / (2 * r)) ** 1.25 * np.sin(th) ** 1.15 * (1 - 0.22 * np.cos(th)) * 1.02; y = y + side * w; z = z - 0.35 * w * smooth(0, r, z); return x, y, z
        def col(U, V, P):
            if inner: return mix('#f1e6c6', '#d6b98a', clamp(0.35 + 0.9 * fbm(fn.D + seed, 3.0, 3))) * 1.0
            s, _ = skin(fn.D, ripe, seed, P); return mix(s, '#6a3a22', 0.40 * np.exp(-(fn.su / 0.045) ** 2) * smooth(0.6, 1.3, U * math.pi))
        return surface(fn, n[0], n[1], col, close_v=False, tag=tag if not inner else tag + 'in', gloss=0.4 if not inner else 0.2)
    o = shell(r, False); out = [o]
    if gape:
        i = shell(r - 0.034, True); out.append(i); a, b = o['v'].reshape(*n, 3), i['v'].reshape(*n, 3)
        for col_i in (0, n[1] - 1): T = np.linspace(0, 1, 5)[None, :, None]; Q = a[:, None, col_i] * (1 - T) + b[:, None, col_i] * T; idx = np.arange(n[0] * 5).reshape(n[0], 5); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); out.append(dict(v=Q.reshape(-1, 3), f=F, c=np.broadcast_to(hexrgb('#e9d5a4'), (n[0] * 5, 3)).copy(), tag=tag + 'in'))
    out = [move(m, R, c) for m in out]; out[0] = sheen(out[0], c)
    return out + ([seed_(c + R @ np.array([0.02, 0, 0.055]), R, r * 0.70, tag + 'seed')] if gape else [])


def half_fruit(c, d, r=0.26, ripe=0.5, seed=0.0, tag='f', state='seed'):
    """The back half of a follicle: ring of husk with its oil glands cut through, pale papery lining, seed or none."""
    c = np.array(c, float); t = 0.058; az = math.atan2(d[1], d[0])
    def edge(a): return r * (1 + 0.012 * np.sin(a * 5 + seed) + 0.10 * np.exp(-((np.angle(np.exp(1j * (a - az)))) / 0.13) ** 2))
    def ring(U, V):
        a = V * TAU; R0 = edge(a); q = lerp(R0 - t, R0, U); k = a * 16 + seed; f = np.abs(k / TAU * 2 - np.round(k / TAU * 2)) ; e = np.hypot(f / 0.32, (U - 0.62) / 0.30); fn.e = e; return q * np.cos(a), q * np.sin(a), 0.016 * np.sin(clamp(U) * math.pi) - 0.020 * smooth(1.0, 0.6, e)
    fn = ring
    def ring_c(U, V, P):
        a = V * TAU; D = np.stack([np.cos(a), np.sin(a), 0 * a], -1); t_ = clamp(ripe + 0.30 * fbm(D + seed, 1.3, 3)); s = ramp(t_, RIPE); c_ = mix('#f3e7c4', mix('#dfcf92', '#e2a981', smooth(0.4, 0.7, t_)), smooth(0.12, 0.36, U)); c_ = mix(c_, s, smooth(0.80, 0.93, U)); return mix(c_, mix('#b98b3e', '#c9a14a', t_), 0.85 * smooth(1.0, 0.75, ring.e))
    def bowl(U, V):
        a = V * TAU; R0 = edge(a) - t; th = U * math.pi / 2; w = 1 + 0.02 * np.sin(a * 7 + th * 5 + seed) * np.cos(th); return R0 * np.cos(th) * w * np.cos(a), R0 * np.cos(th) * w * np.sin(a), -(0.40 if state == 'empty' else 0.20) * r * np.sin(th) + 0.006 * noise(np.stack([np.cos(a) * th * 4, np.sin(a) * th * 4, 0 * a + seed], -1))
    def bowl_c(U, V, P): f, g, _ = worley(P + seed, 13, 2); return mix(mix('#f4ead0', '#e3cd9d', clamp(0.35 + 0.9 * fbm(P + seed, 7, 3))), '#c8a878', 0.35 * np.exp(-((g - f) / 0.09) ** 2) + 0.35 * smooth(0.25, 0.0, U))
    def back(U, V): a = V * TAU; R0 = edge(a); th = U * math.pi / 2; return R0 * np.cos(th) * np.cos(a), R0 * np.cos(th) * np.sin(a), -0.95 * r * np.sin(th)
    out = [surface(ring, 14, 240, ring_c, close_v=True, tag=tag), surface(bowl, 46, 110, bowl_c, close_v=True, tag=tag + 'in', gloss=0.3), surface(back, 24, 60, lambda U, V, P: ramp(0 * U + ripe, RIPE), close_v=True, tag=tag)]
    u = np.array([math.cos(az), math.sin(az)]); s = r * 0.66
    if state in ('seed', 'half'): out.append(tube([(-u[0] * (r - t) * 0.95, -u[1] * (r - t) * 0.95, -0.03), (-u[0] * s * 0.95, -u[1] * s * 0.95, 0.03), (-u[0] * s * 0.90, -u[1] * s * 0.90, 0.02)], 0.020, 20, 8, '#c9b48a', tag + 'in'))
    if state == 'seed': out.append(seed_((0.02 * u[0], 0.02 * u[1], 0.0), rot(0, 0, math.degrees(az)), s, tag + 'seed'))
    if state == 'half':  # seed cut too: black coat, oily white endosperm, flat embryo
        def disc_c(x, y, k, a): c_ = mix('#f6efdb', '#ebdcb4', smooth(0.2, 0.75, k)); e = np.hypot((x * math.cos(az) + y * math.sin(az)) / (s * 0.60), (-x * math.sin(az) + y * math.cos(az)) / (s * 0.22)); c_ = mix(c_, '#dcd59a', smooth(1.08, 0.9, e)); c_ = mix(c_, '#a08a55', 0.7 * np.exp(-((e - 1.02) / 0.07) ** 2)); c_ = mix(c_, '#7c5a3c', smooth(0.80, 0.86, k)); return mix(c_, '#32323a', smooth(0.86, 0.90, k))
        out.append(section_disc(lambda a: s * (1 + 0.05 * np.cos(2 * (a - az))), lambda x, y, k, a: 0.012 * smooth(1, 0.9, k), disc_c, 60, 160, 0.02, tag=tag + 'seed', gloss=0.4))
    return [move(m, None, c) for m in out]


# ---------------------------------------------------------------- leaf

OUTLINE = PchipInterpolator([0, 0.04, 0.12, 0.26, 0.42, 0.58, 0.74, 0.87, 0.95, 1], [0.12, 0.34, 0.70, 0.96, 1, 0.88, 0.66, 0.42, 0.26, 0.15])


def leaflet(L, W, R, t, tag, seed=0, notches=7, nu=190, nv=84, tone=0.0):
    """Ovate leaflet: rounded teeth with an oil gland in every notch, notched tip, pale flush along the midrib."""
    def fn(U, V):
        x = U; s = V * 2 - 1; a = np.abs(s); ph = x * notches + 0.30 * (s > 0) + 0.12 * np.sin(x * 9 + seed); f = ph % 1.0; di = np.minimum(f, 1 - f); nt = np.exp(-(di / 0.13) ** 2) * smooth(0.10, 0.18, x) * smooth(1.0, 0.93, x); h0 = W / 2 * OUTLINE(x); y = s * h0 * (1 + 0.045 * smooth(0.0, 0.5, f) * smooth(1, 0.5, f) * a ** 4 - 0.155 * nt * a ** 6); X = L * (x - 0.040 * (1 - a ** 1.3) * smooth(0.93, 1.0, x)); ay = np.abs(y); y = y + 0.05 * L * math.sin(seed * 2.1) * x ** 2
        q = (X - ay * 0.62 - 0.55 * ay * a) / (L / notches) - 0.02 + 0.30 * (s > 0); d = np.abs(q - np.round(q)) * L / notches; vein = np.exp(-(d / 0.016) ** 2) * smooth(0, 0.08, a) * smooth(0.98, 0.80, a) * smooth(0.02, 0.10, x) * smooth(1.0, 0.9, x); mid = np.exp(-(s * h0 / (0.026 * (1.3 - x))) ** 2)
        fn.d = dict(a=a, vein=vein, mid=mid, x=x, gl=np.exp(-((a - 0.865) / 0.055) ** 2 - (di / 0.085) ** 2) * smooth(0.10, 0.18, x) * smooth(1.0, 0.93, x)); pillow = np.sin(np.clip(np.abs(q - np.round(q)) * 2, 0, 1) * math.pi / 2)
        z = 0.30 * h0 * a ** 1.2 - 0.17 * h0 * a ** 4 + 0.007 * pillow * smooth(0.03, 0.3, a) * smooth(1, 0.8, a) - 0.006 * vein - 0.018 * mid - 0.10 * L * x ** 2 + 0.05 * L * np.sin(x * math.pi) + 0.020 * np.sin(x * 11 + seed) * a ** 3 * np.sign(s); return X, y, z
    def col(U, V, P):
        d = fn.d; big = fbm(np.stack([U * 3 + seed, d['a'] * 1.4 * np.sign(V - 0.5), 0 * U], -1), 1.0, 3); c = mix('#275c2e', '#3f7737', clamp(0.45 + 0.9 * big + tone)); fl = np.exp(-(d['a'] / 0.40) ** 2) * smooth(0.02, 0.16, U) * smooth(0.86, 0.45, U) * (0.75 + 0.5 * big); c = mix(c, '#93ad4c', clamp(0.55 * fl)); c = mix(c, '#22502a', 0.30 * smooth(0.55, 0.95, d['a'])); c = mix(c, '#9dbb62', clamp(0.42 * d['vein'])); c = mix(c, '#cbd58a', clamp(1.05 * d['mid'])); return mix(c, '#e8dc7a', clamp(1.1 * d['gl']))
    return shine(move(surface(fn, nu, nv, col, tag=tag, gloss=0.4), R, t), 0.42, 30, '#eef6e4', 2.4, seed)


def spline(p, n=240):
    p = np.array(p, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s /= s[-1]; C = CubicSpline(s, p)(np.linspace(0, 1, n)); T = np.gradient(C, axis=0); return C, T / np.linalg.norm(T, axis=1, keepdims=True)


def leaf(path, pairs, size, tag, q0=0.17, q1=0.93, seed=0):
    C, T = spline(path); n = len(C); out = [tube(path, lambda t: 0.050 - 0.024 * t, 200, 16, lambda U, V, P: mix(mix('#8a4a33', '#8fa04e', smooth(0.02, 0.28, U)), '#c5cc85', 0.35 * np.exp(-((V - 0.25) / 0.08) ** 2)), tag + 'rachis', gloss=0.3)]; rng = np.random.default_rng(seed)
    for k in range(pairs):
        w = k / (pairs - 1); q = lerp(q0, q1, w); i = int(q * (n - 1)); L = size * (0.66 + 0.40 * math.sin(math.pi * (0.16 + 0.66 * w)))
        for sg in (-1, 1):
            j = min(i + (3 if sg > 0 else 0), n - 1); a = math.degrees(math.atan2(T[j, 1], T[j, 0])) + sg * lerp(76, 48, w) + rng.uniform(-4, 4); l = L * rng.uniform(0.95, 1.05); out.append(leaflet(l, l * rng.uniform(0.41, 0.46), rot(0, 0, a) @ rot(0, rng.uniform(-3, 7), 0) @ rot(sg * rng.uniform(-3, 13), 0, 0), C[j] + (0, 0, 0.015), f'{tag}{k}{sg}', seed + k * 2.3 + sg, 6 + (l > 1.05), tone=rng.uniform(-0.15, 0.2)))
        if k % 2 == 0: b = C[i]; t_ = T[i]; out.append(tube([b, b + np.array([-t_[1], t_[0], 0.5]) * 0.05, b + np.array([-t_[1], t_[0], 0.7]) * 0.10 + t_ * 0.02], lambda t: 0.020 * (1 - t) + 0.002, 12, 8, '#8a4a33', tag + 'rachis'))
    a = math.degrees(math.atan2(T[-1, 1], T[-1, 0])); return out + [leaflet(size * 1.12, size * 0.52, rot(0, 0, a) @ rot(0, 4, 0), C[-1], tag + 'end', seed + 9, 7)]


# ---------------------------------------------------------------- twig

def bark(U, V, P): f, _, i = worley(P * [1, 1, 1] + [0, 0, 0], 4.2, 5, 0.9); c = mix('#432a22', '#693f30', clamp(0.45 + 1.0 * fbm(P * [3, 1, 3], 3.0, 3))); return mix(c, '#dcc79e', 0.95 * smooth(0.23, 0.13, f))


def twig(p, r):
    p = np.array(p, float); n = 320; m = tube(p, r, n, 40, bark, 'twig', caps=False, gloss=0.3); T = p[1] - p[0]; T /= np.linalg.norm(T); q = -T + [0.25, 0, 1.0]; q /= np.linalg.norm(q); v = m['v'].reshape(n, 40, 3); h = (v - p[0]) @ q; v = v + np.where(h > 0, -h / T.dot(q), 0)[..., None] * T; m['v'] = v.reshape(-1, 3); ring = v[0]; c = ring.mean(0)
    face = surface(lambda U, V: tuple(np.moveaxis(c + U[..., None] * (np.concatenate([ring, ring[:1]])[(V * 40).round().astype(int)] - c), -1, 0)), 14, 41, lambda U, V, P: ramp(U, [(0, '#b89a6a'), (0.16, '#a98455'), (0.22, '#efe0b4'), (0.76, '#e6d3a0'), (0.86, '#8f7a45'), (1, '#5d3d2e')]), tag='wood'); return [shine(m, 0.22, 18), face]


def thorn(b, d, L, tag, w=0.095, bend=(0, 0, 0)):
    """Broad-based flattened thorn."""
    b, d, e = np.array(b, float), np.array(d, float), np.array(bend, float); d /= np.linalg.norm(d); p = [b - d * 0.05, b + d * L * 0.35 + e * 0.12, b + d * L * 0.7 + e * 0.5, b + d * L + e]; return shine(tube(p, lambda t: w * (1 - t) ** 1.05 + 0.004 + 0.05 * np.exp(-(t / 0.06) ** 2), 70, 22, lambda U, V, P: ramp(U, [(0, '#6d4636'), (0.25, '#8a4a34'), (0.7, '#7a3527'), (1, '#4a2a24')]), tag, gloss=0.5), 0.5, 22, '#ffe8d2')


# ---------------------------------------------------------------- cluster

AXIS = [(-1.62, -1.12, 0.30), (-1.00, -1.43, 0.42), (-0.30, -1.50, 0.46), (0.40, -1.57, 0.50), (1.12, -1.55, 0.54)]
# side branches: x where each leaves the axis, its tip, then one list per pedicel of (x, y, height, ripeness, gape in the whole view, state in the section view); two entries on one pedicel are twin follicles of one flower
PANICLE = [(-0.80, (-0.57, -1.26, 0.50), [[(-0.48, -0.80, 0.62, 0.80, 0.62, 'seed')]]),
           (-0.74, (-0.47, -1.72, 0.50), [[(-0.36, -2.13, 0.56, 0.20, 0, 0)]]),
           (-0.12, (0.09, -1.35, 0.56), [[(0.19, -0.97, 0.98, 0.55, 0, 'empty')], [(0.09, -0.41, 0.44, 0.40, 0, 0)]]),
           (-0.06, (0.20, -1.86, 0.54), [[(0.30, -2.31, 0.92, 0.16, 0, 'seed')]]),
           (0.54, (0.78, -1.28, 0.60), [[(0.85, -0.84, 1.00, 0.98, 0.80, 'half')], [(0.63, -0.21, 0.42, 0.92, 0, 0), (1.14, -0.25, 0.58, 0.74, 0, 0)]]),
           (0.58, (0.84, -1.86, 0.58), [[(0.97, -2.18, 1.00, 0.27, 0, 'empty')], [(0.55, -2.88, 0.80, 0.04, 0, 0), (1.05, -2.82, 0.88, 0.12, 0, 0)]]),
           (1.12, (1.12, -1.55, 0.54), [[(1.51, -1.19, 0.98, 0.84, 0, 'seed')], [(1.80, -0.67, 0.50, 1.0, 0, 0)], [(2.10, -1.50, 0.80, 0.80, 0.7, 0)], [(1.72, -2.06, 0.66, 0.62, 0, 0)], [(1.61, -2.66, 0.84, 0.22, 0, 0)]])]


def cluster(cut):
    out, k = [], 0; C, _ = spline(AXIS); st = lambda t_: mix(mix('#94854a', '#a5a552', smooth(0.0, 0.8, t_)), '#a4553a', 0.0)
    for x0, tip, pedicels in PANICLE:
        tip = np.array(tip); a = C[min(int(np.argmax(C[:, 0] >= x0 - 1e-9)) or len(C) - 1, len(C) - 1)]
        if np.linalg.norm(tip - a) > 0.02: out.append(tube([tuple(a), tuple(lerp(a, tip, 0.5) + (0.03, 0, 0)), tuple(tip)], lambda t: 0.041 - 0.006 * t, 24, 12, lambda U, V, Q: st(0.3 + 0 * U), 'stalk'))
        out.append(ellipsoid(tuple(tip), (0.044, 0.044, 0.040), None, '#98904c', n=16, tag='stalk'))
        for fr in pedicels:
            cs = [np.array(f[:3]) for f in fr]; m = sum(cs) / len(cs); u = (tip - m) / np.linalg.norm(tip - m); foot = m + u * 0.20; ripe = fr[0][3]
            for f, c in zip(fr, cs):
                _, _, _, rp, gape, state = f; r = 0.262 * (1 + 0.05 * math.sin(k * 2.3)); d = c - (foot if len(fr) > 1 else tip); d = d / np.linalg.norm(d); d[2] = 0.25 * d[2] + 0.10; d /= np.linalg.norm(d); b = c - d * r * 0.95; seed = k * 1.37
                if cut and state: out += half_fruit(c, d, r, rp, seed, f'f{k}', state)
                else: out += follicle(c, d, r, rp, seed, gape, f'f{k}', 28 * math.sin(k * 1.9) * (gape == 0))
                p0 = foot if len(fr) > 1 else tip; q = lerp(p0, b, 0.5) + ((0.04 * math.sin(k * 3), 0.04 * math.cos(k * 3), -0.02) if len(fr) == 1 else (0, 0, 0)); k += 1
                out.append(tube([tuple(p0), tuple(q), tuple(b)], lambda t: 0.031 + 0.022 * smooth(0.78, 1, t), 40, 12, lambda U, V, Q, rp=rp: mix(mix('#94854a', '#a5a552', smooth(0.0, 0.8, U)), '#a4553a', smooth(0.45, 1.0, rp) * 0.6), 'stalk'))
            if len(fr) > 1: out += [tube([tuple(tip), tuple(lerp(tip, foot, 0.5) + (0.03, 0, -0.02)), tuple(foot)], lambda t: 0.032 + 0.012 * smooth(0.85, 1, t), 40, 12, lambda U, V, Q, rp=ripe: mix('#9a9450', '#a4553a', smooth(0.45, 1.0, rp) * 0.6), 'stalk'), ellipsoid(tuple(foot), (0.050, 0.050, 0.046), None, '#9a9450', n=16, tag='stalk')]
    out.append(tube(AXIS, lambda t: 0.056 - 0.014 * t, 160, 16, lambda U, V, Q: mix('#8a4a33', '#94854a', smooth(0.05, 0.7, U)), 'stalk', gloss=0.3)); return out


def specimen(cut):
    out = twig([(-2.32, -3.10, 0.20), (-1.98, -2.05, 0.22), (-1.70, -1.02, 0.24), (-1.86, 0.25, 0.23), (-2.12, 1.45, 0.20), (-2.10, 2.55, 0.18)], lambda t: 0.125 - 0.050 * t + 0.030 * np.exp(-((t - 0.375) / 0.022) ** 2) + 0.022 * np.exp(-((t - 0.80) / 0.02) ** 2))
    out += leaf([(-1.68, -0.98, 0.30), (-1.30, 0.06, 0.44), (-0.54, 1.08, 0.56), (0.42, 1.82, 0.52), (1.28, 2.16, 0.40)], 7, 1.23, 'leaf', seed=3)
    out += [thorn((-1.66, -1.16, 0.30), (0.95, 0.10, 0.25), 0.62, 'thorn1', bend=(0.02, 0.09, 0.03)), thorn((-1.78, -1.00, 0.30), (-0.95, 0.25, 0.25), 0.62, 'thorn2', bend=(0.0, 0.10, 0.03)), thorn((-2.05, 1.42, 0.24), (0.92, 0.32, 0.22), 0.50, 'thorn3', 0.080, (0, 0.07, 0.02)), thorn((-2.18, 1.40, 0.24), (-0.95, 0.22, 0.22), 0.48, 'thorn4', 0.080, (0, 0.07, 0.02))]
    for q, (dx, dy, r) in enumerate([(0.0, 0.05, 0.075), (0.055, 0.0, 0.055), (-0.055, -0.01, 0.055), (0.01, 0.13, 0.050)]): out.append(ellipsoid((-2.10 + dx, 2.52 + dy, 0.20 + 0.03 * (q == 0)), (r * 1.35, r, r), rot(0, 0, 92 + dx * -500), lambda U, V, P: mix('#7a4a35', '#a8893f', smooth(0.4, 1, U)), bump=lambda D: 0.10 * np.cos(np.arctan2(D[..., 2], D[..., 1]) * 4), n=26, tag=f'bud{q}'))  # terminal bud
    out += cluster(cut)
    # fallen on the paper: an empty husk and a shed seed
    out += follicle((-0.95, -2.70, 0.28), (0.8, 0.45, 0.1), 0.265, 0.86, 7.7, 1.05, 'husk', -20, floor=0.45)[:4] + [seed_((-0.28, -2.98, 0.17), rot(0, 0, 35), 0.180, 'shed')]
    return out, FRAME


def whole(): return specimen(False)
def section(): return specimen(True)
