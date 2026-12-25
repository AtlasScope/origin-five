"""Phalaris canariensis L. One ripening head on its stalk with the uppermost leaf, and a scatter of seeds still in the hull.
Section: the head halved along its axis, florets cut open in place; four loose seeds halved or freed from the hull."""
from atelier import *
from scipy.interpolate import PchipInterpolator as curve
FRAME = (0.0, -0.06, 4.7, 1.15)
LEAN, FOOT = rot(0, 0, -8), np.array([-0.42, -0.95, 0.44])  # the head leans to the right; FOOT is where the stalk enters it
FRONT, BACK = 0.75, 0.025  # depth of the head is flattened toward the paper, the far side more
WING = curve([0, 0.10, 0.25, 0.45, 0.60, 0.71, 0.81, 0.89, 0.95, 1], [0.13, 0.25, 0.52, 0.88, 1.0, 0.93, 0.69, 0.41, 0.18, 0.01])  # outer edge of the winged keel, base to tip
KEEL = curve([0, 0.08, 0.25, 0.46, 0.60, 0.74, 0.86, 0.94, 1], [0.11, 0.20, 0.43, 0.63, 0.65, 0.52, 0.29, 0.12, 0.0])  # the fold where the wing leaves the body, marked by a green line
SEED = curve([0, 0.05, 0.14, 0.28, 0.46, 0.64, 0.80, 0.92, 1], [0.10, 0.42, 0.72, 0.94, 1.0, 0.86, 0.55, 0.22, 0.02])
R_BASE = curve([0, 0.15, 0.35, 0.55, 0.75, 0.9, 1], [0.07, 0.31, 0.42, 0.39, 0.27, 0.12, 0.0])  # where spikelets are seated, distance from the axis
TILT_OUT = curve([0, 0.05, 0.15, 0.35, 0.55, 0.75, 0.9, 1], [64, 54, 43, 33, 27, 20, 12, 2])  # and how far they stand off it, degrees


def sheen(P, lo=0.93, hi=0.995):
    """How squarely a surface grid throws the window light back at the reader. Painted as a highlight."""
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12; n *= np.sign(n[..., 2:]); return smooth(lo, hi, n @ (np.array([-0.30, 0.34, 0.89]) / 0.999))


def place(ms, B, t): return [move(m, B, t) for m in ms]


# ---------------------------------------------------------------- the floret: hull, kernel, germ. Lies along +X from the origin


def hull(L, W, tag, k=0, tone=0.5):
    """A seed as traded: two hard shiny husks, the larger folded over the smaller, with two tiny sterile scales at the foot."""
    def fn(U, V):
        x = 1 - (1 - U) ** 1.15; r = SEED(x) * W / 2; a = V * TAU; q = np.cos(a); y, z = q * r, np.sin(a) * r * 0.66; lap = q + 0.42 - 0.16 * np.sin(math.pi * x); up = (np.sin(a) > 0) * smooth(0.05, 0.2, x) * smooth(1, 0.88, x)
        fn.x, fn.q, fn.lap = x, q, lap; return x * L, y, z + up * (0.0035 * smooth(-0.05, 0.05, lap) + 0.0016 * (np.exp(-((q - 0.05) / 0.05) ** 2) + np.exp(-((q - 0.52) / 0.05) ** 2)))
    def col(U, V, P):
        c = ramp(fn.x, [(0, '#8f6430'), (0.10, '#b98a45'), (0.45, '#c79a52'), (0.85, '#d6b06a'), (1, '#e6cf98')]); c = mix(c, '#d9ba7c', 0.6 * tone + 0.35 * smooth(0.05, -0.05, fn.lap)); c = mix(c, '#8e6231', 0.5 * np.exp(-(fn.lap / 0.05) ** 2) * smooth(0.04, 0.15, fn.x)); c = c * (1 + 0.16 * fbm(P + k, 5, 3))[..., None]; return mix(c, '#fff6dc', 0.60 * sheen(P))
    scales = [ellipsoid((0.030, s * W * 0.13, W * 0.17), (0.046, 0.013, 0.008), rot(0, -12, s * 10), '#e2cc92', n=16, tag=tag + f'scale{s}') for s in (-1, 1)]
    return [surface(fn, 90, 56, col, close_v=True, tag=tag, gloss=0.62)] + scales


def halved(L, W, tag, grain='#6b3012'):
    """The same seed cut lengthwise: husk, thin colored bran, white starch, and the germ at the foot."""
    m = {}
    def fn(U, V):
        x = 1 - (1 - U) ** 1.15; r = SEED(x) * W / 2; s = V * 2 - 1; y = s * r; e = (1 - np.abs(s)) * r; xi = (x - 0.45) / 0.365; rk = np.hypot(xi, y / (0.395 * W * (1 - 0.13 * xi))); u, w = xi + 0.56, y / W + 0.15 - 0.10 * (xi + 0.56); g = np.hypot(u / 0.40, w / np.where(w > 0, 0.105, 0.22))
        m.update(x=x, s=s, e=e, rk=rk, g=g); return x * L, y, np.where(e < 0.010, 0.004, np.where(rk < 1, 0.004 - 0.003 * smooth(0.90, 0.84, rk) * smooth(0.8, 1.0, g) + 0.002 * smooth(1, 0.7, g), -0.010))
    def col(U, V, P):
        starch = mix('#fffdf4', '#efe6cd', clamp(0.35 + 0.8 * fbm(P, 38, 2)) * 0.6); c = np.where((m['rk'] < 0.845)[..., None], starch, hexrgb(grain)); c = np.where(((m['g'] < 1) & (m['rk'] < 0.90))[..., None], mix('#ecd68d', '#c79a44', smooth(0.70, 0.95, m['g'])), c); c = np.where((m['rk'] > 1)[..., None], hexrgb('#a98549'), c); return np.where((m['e'] < 0.010)[..., None], hexrgb('#c39448'), c)
    return [surface(fn, 150, 90, col, tag=tag + 'cut', gloss=0.2)] + under(L, W, tag)


def under(L, W, tag, inside=None):
    """Lower half of the hull. inside = color shows its hollow face."""
    def fn(U, V): x = 1 - (1 - U) ** 1.15; r = SEED(x) * W / 2; a = math.pi * (1 + V); return x * L, np.cos(a) * r, np.sin(a) * r * 0.66
    out = [surface(fn, 80, 30, lambda U, V, P: mix('#b98a45', '#d2ab66', V), tag=tag, gloss=0.5)]
    if inside:
        def bowl(U, V): x = 1 - (1 - U) ** 1.15; r = SEED(x) * W / 2; s = V * 2 - 1; bowl.s = s; return x * L, s * r, 0.004 - 0.60 * r * np.sqrt(clamp(1 - (s / 0.90) ** 2))
        out.append(surface(bowl, 90, 50, lambda U, V, P: mix(inside, '#b98a45', smooth(0.86, 0.92, np.abs(bowl.s))), tag=tag + 'cut', gloss=0.5))
    return out


def freed(L, W, tag, c0, c1):
    """The upper husk lifted off a whole kernel lying in the lower one."""
    def tint(U, V, P): d = np.hypot((P[..., 0] - 0.17 * L) / (0.085 * L), P[..., 1] / (0.17 * W)); c = mix(c0, c1, clamp(0.45 + 0.9 * fbm(P, 9, 3))); c = mix(c, '#d9b87a', 0.75 * smooth(1.05, 0.75, d)); return mix(c, '#fff3da', 0.55 * sheen(P))
    return under(L, W, tag, '#ead8a0') + [ellipsoid((0.455 * L, 0, 0.012), (0.365 * L, 0.385 * W, 0.30 * W), None, tint, lambda D: -0.05 * D[..., 0] * 1.4, 70, tag + 'kernel', gloss=0.65)]


# ---------------------------------------------------------------- the spikelet: two boat-shaped glumes, green along the keel, each with a pale wing


def spikelet(L, W, tag, k, ripe, cut=False, n=(54, 86)):
    """Seen flat: the body swells between two green keels that meet at the tip, a fine green nerve runs inside each, and a pale wing stands
    outside. cut=True opens the front to show the floret inside."""
    m = {}
    def fn(U, V):
        x = 1 - (1 - U) ** 1.35; v = V * 2 - 1; a = np.abs(v); b, w = KEEL(x) * W / 2, WING(x) * W / 2 * (1 + 0.025 * np.sin(x * 21 + k + v)); inside = a < 0.6; q = clamp(a / 0.6); p = clamp((a - 0.6) / 0.4); y = np.sign(v) * np.where(inside, q * b, b + p * (w - b)); f = smooth(-0.15, 0.35, x) * (1 - 0.55 * smooth(0.6, 1, x)); qs = q * np.sign(v)
        body = 0.030 * f * np.sqrt(clamp(1 - q ** 2.4)); body = np.where(cut, -body, body + 0.003 * smooth(0.06, 0.12, qs) * smooth(0.98, 0.8, x) * (1 - q)); z = np.where(inside, body, 0 if cut else 0.003 * np.exp(-p / 0.12) + 0.008 * p ** 1.6 * smooth(0.2, 0.6, x)); m.update(x=x, q=q, p=p, qs=qs, wing=~inside, d=np.abs(y) - b, b=b); return x * L, y, z - 0.020 * (x - 0.3) ** 2
    def col(U, V, P):
        x, q, p, d, b = m['x'], m['q'], m['p'], m['d'], m['b']; n = fbm(P + k * 1.7, 4, 3); straw = clamp(ripe + 0.5 * n); body = mix(mix('#dce0ab', '#ece2b6', clamp(0.5 + n)), '#dfc07c', 0.55 * straw)
        if cut: body = mix('#d3d796', '#e8dfac', clamp(0.5 + n))
        body = mix(body, '#a8894a', 0.40 * np.exp(-((m['qs'] - 0.09) / 0.030) ** 2)); wing = mix(mix('#e3e8bd', '#fbf7e4', smooth(0.05, 0.5, p)), '#dfc88c', 0.40 * smooth(0.84, 1, p) + 0.22 * straw); wing = mix(wing, '#a08d4c', 0.85 * smooth(0.90, 0.97, p)) if cut else wing; c = np.where(m['wing'][..., None], wing, body); long = smooth(0.03, 0.22, x) * smooth(1.0, 0.985, x)
        fine = np.exp(-((q - 0.50) / 0.055) ** 2) * (~m['wing']) * smooth(0.10, 0.32, x) * smooth(0.97, 0.86, x); half = np.minimum(0.0175, 0.42 * b + 0.002); bold = smooth(1.25, 0.75, np.abs(d + 0.45 * half) / half); c = mix(c, mix('#4c8020', '#86a04a', straw), 0.92 * fine); return mix(c, mix('#1f550a', '#4a7a1c', 0.8 * straw), bold * long)
    front = surface(fn, *n, col, tag=tag, gloss=0.22, sss=0.02)
    if not cut: return [front]
    s = 0.66 * L; sterile = [surface(lambda U, V, e=e: (0.10 * L + U * 0.30 * L, e * (0.030 + 0.075 * U ** 0.7) * W / 0.40 + (V - 0.5) * 0.036 * np.sin(math.pi * U ** 0.7), 0.012 + 0.006 * np.sin(math.pi * V)), 40, 10, '#f3e9c0', tag=f'{tag}ster{e}') for e in (-1, 1)]
    return [front] + sterile + place(halved(s, 0.48 * W, tag + 'fl'), np.eye(3), (0.15 * L, 0, 0.004))


# ---------------------------------------------------------------- the head


def basis(d, n):
    """Columns: along the spikelet, across it, out of its face."""
    d = d / np.linalg.norm(d); n = n - d * n.dot(d); n = n / np.linalg.norm(n); return np.stack([d, np.cross(n, d), n], 1)


def seat(s, phi, roll=0.0):
    """Foot and orientation of a spikelet at height s (0..1) and azimuth phi (0 faces the reader), in head coordinates (Y is the axis)."""
    e = np.array([math.sin(phi), 0, math.cos(phi)]); Y = np.array([0, 1.0, 0]); a = math.radians(float(TILT_OUT(s))); d = Y * math.cos(a) + e * math.sin(a); n = e * math.cos(a) - Y * math.sin(a)
    if e[2] > 0: n = n + np.array([0, 0, 0.9 * (1 - e[2])])
    B = basis(d, n); return B @ rot(math.degrees(roll), 0, 0), Y * (2.52 * s - 0.02) + e * float(R_BASE(s))


RING = [(t, -1) for t in (0.0, 0.12, 0.28, 0.45, 0.615, 0.77, 0.90)] + [(t, 1) for t in (0.02, 0.185, 0.355, 0.525, 0.69, 0.84, 1.0)]  # spikelets lying in the plane of the cut, from the foot up on either side

ORDER = '422223223122113223123224123123142123223123124223123102123223123123223123102123323123123223123123123343422023223123123123123122123223124123123323122222'  # depth of each spikelet, 0 to 4, solved so that no scale cuts through its neighbor
NUDGE = {31: (0.028, 0.009), 65: (0.024, -0.005), 99: (0.009, 0), 100: (-0.005, -0.094), 134: (-0.038, 0.009), 147: (-0.014, -0.009)}  # front scales moved so that both views share one outline


def head(cut):
    out = []; rng = np.random.default_rng(13); N = 150; s = np.linspace(0, 1, 400); area = np.cumsum(R_BASE(s) + 0.80 * np.sin(np.radians(TILT_OUT(s))) + 0.03); area /= area[-1]
    def flat(v): return v * np.stack([np.ones(len(v)), np.ones(len(v)), np.where(v[:, 2] > 0, FRONT, BACK)], 1)
    def add(ms, B, P, lift=0.0, by=(0, 0)): out.extend([{**m, 'v': flat(m['v'] @ B.T + P) @ LEAN.T + FOOT + [*by, lift]} for m in ms])
    for k in range(N):
        t = float(np.interp((k + 0.5) / N, area, s)) + rng.normal() * 0.005; phi = (k * 2.39996 + rng.normal() * 0.07 + math.pi) % TAU - math.pi; size, ripe, roll = rng.uniform(0.92, 1.06) * (0.62 + 0.38 * smooth(0, 0.16, t)), clamp(0.05 + 0.40 * t + rng.normal() * 0.14), rng.normal() * 0.12; near = abs(phi) < math.pi / 2; layer = 0.024 * (int(ORDER[k]) - 2)
        if abs(abs(phi) - math.pi / 2) < 0.30 or t > 0.97 or k == 23 or (cut and near): continue
        B, P = seat(clamp(t), phi, roll); P[0] -= 0.055 * math.sin(phi) ** 7  # the ring alone draws the outline, the same in both views
        add(spikelet(0.80 * size, 0.41 * size, f'spk{k}', k, ripe, n=(54, 86) if near or cut else (24, 30)), B, P, layer if near else -0.018 + 0.15 * layer, NUDGE.get(k, (0, 0)))
    for j, (t, side) in enumerate(RING):
        a = math.radians(float(TILT_OUT(t)) + 3 * (t > 0.8)) * (t < 1); P = np.array([side * float(R_BASE(t)), 2.52 * t - 0.02 - 0.03 * (t == 1), 0]); B = basis(np.array([side * math.sin(a), math.cos(a), 0]), np.array([0, 0, 1.0])); z = 0.66 + 0.34 * smooth(0, 0.2, t) - 0.10 * smooth(0.88, 1, t); add(spikelet(0.81 * z, 0.41 * z, f'ring{j}', 50 + j, 0.05 + 0.4 * t, cut), B, P, 0.018 + 0.016 * (1 - t))  # each tip lies over the foot of the next one up
        if cut and t < 0.99: add([tube([(0, max(P[1] - 0.24, 0.04), 0), (P[0] * 0.55, max(P[1] - 0.15, 0.05), 0.01), tuple(P + B[:, 0] * 0.10)], lambda u: 0.028 - 0.008 * u, 50, 14, '#b4ca74', 'branch', gloss=0.2)], np.eye(3), np.zeros(3), -0.020)
    for j, (t, side) in enumerate(((0.045, -1), (0.09, 1))):  # one whole scale behind each side of the foot, where the cut ones stand apart
        a = math.radians(float(TILT_OUT(t))); add(spikelet(0.68, 0.40, f'skirt{j}', 90 + j, 0.1), basis(np.array([side * math.sin(a), math.cos(a), 0]), np.array([0, 0, 1.0])), np.array([side * float(R_BASE(t)), 2.52 * t - 0.02, 0]), 0.004)
    add([ellipsoid((-0.02, 0.13, -0.05), (0.27, 0.17, 0.05), None, '#a9bf66', tag='receptacle', gloss=0.2)], np.eye(3), np.zeros(3))  # the short base that every branch leaves from
    if cut:
        for j, (t, side) in enumerate([(0.16, 1), (0.10, -1), (0.33, 1), (0.27, -1), (0.50, 1), (0.44, -1), (0.66, 1), (0.60, -1), (0.80, 1), (0.75, -1)]):
            a = math.radians(15 - 6 * t); add(spikelet(0.60, 0.31, f'inner{j}', 80 + j, 0.1, True), basis(np.array([side * math.sin(a), math.cos(a), 0]), np.array([0, 0, 1.0])), np.array([side * (0.15 - 0.05 * t + 0.045 * (t > 0.78)), 2.52 * t - 0.05, 0]), 0.004 + 0.010 * (1 - t))
        def axis(U, V): k = V * 2 - 1; r = 0.050 - 0.030 * U; axis.k = k; return k * r + 0.010 * np.sin(U * 26), 0.02 + U * 2.52, 0.016 + 0.018 * (1 - k * k)
        add([surface(axis, 260, 18, lambda U, V, P: mix('#f0f2d0', '#7d9f43', smooth(0.45, 0.95, np.abs(axis.k))), tag='axis')], np.eye(3), np.zeros(3))
    return out


# ---------------------------------------------------------------- stalk, leaf, loose seeds


def stalk():
    """Stalk, the sheath that wraps it, the papery ligule standing at the sheath's mouth, and the blade bending away behind."""
    c = np.array([FOOT + LEAN @ np.array([0, 0.03, 0]), FOOT + LEAN @ np.array([0, -0.20, -0.04]), (-0.53, -1.62, 0.32), (-0.60, -2.10, 0.20), (-0.70, -2.50, 0.13)]); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); path = curve(q, c); mouth = q[2]
    def sleeve(d, a, r):  # a point on a sleeve around the stalk: distance down it, angle, radius
        t = path(np.minimum(d + 0.01, q[-1])) - path(d - 0.01); l = np.hypot(t[..., 0], t[..., 1]); o = path(d); return o[..., 0] - t[..., 1] / l * r * np.cos(a), o[..., 1] + t[..., 0] / l * r * np.cos(a), o[..., 2] + r * np.sin(a)
    def sheath(U, V): a = V * TAU; d = lerp(mouth + 0.055 * np.sin(a), q[-1] - 0.01, U); return sleeve(d, a, 0.094 - 0.018 * U + 0.010 * np.exp(-U / 0.03) + 0.0022 * np.cos(a * 16))
    def ligule(U, V): a = V * TAU; return sleeve(mouth + 0.05 - U * (0.26 + 0.034 * np.sin(3 * a + 0.6) + 0.014 * np.sin(8 * a)), a, 0.070 + 0.022 * U ** 2 + 0.004 * np.sin(5 * a + 1))
    ribs = lambda U, V, P: mix(mix('#98b04f', '#cbbf78', clamp(0.35 + 0.6 * fbm(P, 1.2, 2) + 0.4 * U)), '#6c8a35', 0.4 * smooth(0.2, 0.9, np.cos(V * TAU * 9)))
    out = [tube([*c[:-1], (-0.685, -2.44, 0.135)], 0.052, 220, 30, ribs, 'stalk', gloss=0.35), surface(sheath, 150, 72, lambda U, V, P: mix(mix('#6f9238', '#8dab4a', clamp(0.4 + U + fbm(P, 2, 2))), mix('#c4d28c', '#eceac4', np.exp(-U / 0.02)), clamp(0.55 * smooth(0.4, 1.0, np.cos(V * TAU * 16)) + np.exp(-U / 0.025))), close_v=True, tag='sheath', gloss=0.3), surface(ligule, 40, 90, lambda U, V, P: mix('#e6e6bd', '#fbf6e2', smooth(0.1, 0.6, U)), close_v=True, tag='ligule', gloss=0.2)]
    foot = section_disc(lambda a: 0.078, lambda x, y, r, a: 0.004 * np.cos(r * 9), lambda x, y, r, a: ramp(r, [(0, '#e9ecc4'), (0.42, '#dfe6b2'), (0.55, '#8fae4e'), (0.62, '#e6ebc0'), (0.80, '#cddb98'), (1, '#6f9238')]), 30, 70, tag='foot'); out.append(move(foot, rot(0, 0, -14) @ rot(58, 0, 0), path(q[-1] - 0.012) + [0, 0, 0.070]))
    p = curve([0, 0.05, 0.14, 0.36, 0.62, 0.85, 1], np.array([(-0.545, -1.70, 0.235), (-0.575, -1.56, 0.235), (-0.73, -1.30, 0.24), (-1.28, -0.52, 0.30), (-1.70, 0.46, 0.38), (-1.92, 1.18, 0.32), (-2.02, 1.62, 0.22)]))
    def leaf(U, V):
        s = V * 2 - 1; c = p(U); t = p(np.clip(U + 0.01, 0, 1)) - p(np.clip(U - 0.01, 0, 1)); nx, ny = t[..., 1], -t[..., 0]; l = np.hypot(nx, ny) + 1e-9; w = 0.215 * (0.40 + 0.60 * smooth(-0.02, 0.20, U)) * (1 - U ** 2.6) ** 0.9 + 0.004; turn = np.radians(10 + 58 * smooth(0.40, 0.95, U)); y = s * w * (1 + 0.03 * np.sin(U * 17 + s)); leaf.s, leaf.u = s, U
        rib = np.cos(s * 46) * 0.0055 * smooth(1, 0.8, U) - 0.014 * np.exp(-(s / 0.07) ** 2); return c[..., 0] + nx / l * y * np.cos(turn), c[..., 1] + ny / l * y * np.cos(turn), c[..., 2] - y * np.sin(turn) * 0.8 + 0.42 * np.abs(s) ** 1.4 * w * (1 - 0.5 * U) * smooth(0, 0.12, U) + rib + 0.02 * np.sin(U * 13) * smooth(0, 0.1, U)
    def green(U, V, P): c = mix('#3f7022', '#648f31', clamp(0.45 + 0.8 * fbm(P, 1.6, 3) + 0.25 * leaf.u)); c = mix(c, '#93b058', 0.55 * smooth(0.35, 1.0, np.cos(leaf.s * 46))); c = mix(c, '#cfdc98', 0.85 * np.exp(-(leaf.s / 0.05) ** 2)); c = mix(c, '#2f5d18', 0.35 * smooth(0.90, 1.0, np.abs(leaf.s))); c = mix(c, '#d5dfa6', 0.6 * smooth(0.06, 0.02, leaf.u)); return mix(c, '#b99d55', 0.75 * smooth(0.90, 1.0, leaf.u))
    return out + [surface(leaf, 360, 64, green, tag='leaf', gloss=0.35)]


def seeds(cut):
    """Fifteen loose seeds, none overlapping. In the section one is halved, one shows a brown kernel, two a yellow kernel whole and halved."""
    n = 15; rng = np.random.default_rng(8); i = np.arange(n); turn = i * 2.39996 + 0.6; far = np.sqrt((i + 0.6) / n); c = np.stack([0.95 + 1.10 * far * np.cos(turn), -1.80 + 0.58 * far * np.sin(turn)], 1); a = rng.uniform(0, 360, n); L = rng.uniform(0.50, 0.56, n); d = np.stack([np.cos(np.radians(a)), np.sin(np.radians(a))], 1)
    for _ in range(160):  # nudge apart until every pair clears
        p = c[:, None] + d[:, None] * (np.array([-0.44, -0.15, 0.15, 0.44])[None, :] * L[:, None])[..., None]; g = p[:, None, :, None] - p[None, :, None, :]; r = np.linalg.norm(g, axis=-1).reshape(n, n, 16); k = r.argmin(-1); r = np.take_along_axis(r, k[..., None], -1)[..., 0] + 9 * np.eye(n); u = np.take_along_axis(g.reshape(n, n, 16, 2), k[..., None, None], 2)[:, :, 0] / r[..., None]; c = c + 0.4 * (u * np.maximum(0.225 - r, 0)[..., None]).sum(1)
        c[:, 0] = np.clip(c[:, 0], -0.12, 1.88); c[:, 1] = np.clip(c[:, 1], -2.32, -1.28 + 0.16 * np.clip(c[:, 0], 0, 1.6))
    kinds = {2: 'half', 5: 'brown', 9: 'yellow', 0: 'halfyellow'} if cut else {}; out = []
    for j in range(n):
        W = 0.198 + 0.012 * math.sin(j * 2.3); t = f'seed{j}'; ms = {None: lambda: hull(L[j], W, t, j, (j * 0.37) % 1), 'half': lambda: halved(L[j], W, t), 'halfyellow': lambda: halved(L[j], W, t, '#c9962f'), 'brown': lambda: freed(L[j], W, t, '#7b3f1f', '#a25a2c'), 'yellow': lambda: freed(L[j], W, t, '#cf9f35', '#e3bd57')}[kinds.get(j)]()
        R = rot(0, 0, a[j]); out += [move(m, R, np.array([*c[j], W * 0.34]) - R @ np.array([L[j] / 2, 0, 0])) for m in ms]
    return out


def whole(): return stalk() + head(False) + seeds(False), FRAME
def section(): return stalk() + head(True) + seeds(True), FRAME
