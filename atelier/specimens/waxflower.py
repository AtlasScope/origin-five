"""Chamelaucium uncinatum Schauer. Flowering sprig, magnified.
Section: the right-hand flower halved through its axis (cup, ovary with ovules, style, stamens on the rim),
one needle leaf cut across, and a slice of that leaf drawn about six times larger to show three sides and oil glands."""
from atelier import *
from scipy.interpolate import PchipInterpolator
FRAME = (-0.17, -0.02, 5.55, 1.17)
HALF = np.array([-0.27, 0.285, 0.919])  # half vector between key light and eye, for painted highlights


# ---------------------------------------------------------------- helpers

def shine(m, amt=0.5, power=30, color='#ffffff', breakup=0.0, seed=0):
    """Paint a highlight into the pigment where the surface faces the key light."""
    v, f = m['v'], m['f']; n = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); N = np.stack([np.bincount(f.ravel(), np.repeat(n[:, k], 4), len(v)) for k in range(3)], -1)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; N = N * np.where(N[:, 2:] < 0, -1, 1); s = clamp(N @ HALF) ** power
    if breakup: s = s * smooth(-0.25, 0.35, fbm(v, breakup, 3, seed))
    return {**m, 'c': mix(m['c'], color, amt * s)}


def aim(d, up=(0, 0, 1), roll=0):
    """Rotation taking +X to d, with +Z as close to `up` as it can be."""
    x = np.array(d, float); x /= np.linalg.norm(x); z = np.array(up, float) - x * np.dot(up, x); z /= np.linalg.norm(z); return np.stack([x, np.cross(z, x), z], 1) @ rot(roll, 0, 0)


def polar(az, el=0): a, e = np.radians([az, el]); return np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])


# ---------------------------------------------------------------- flower. Axis = +X, mouth at x = 0.56, cut plane = local XY

OUT_X = PchipInterpolator([0, 0.10, 0.22, 0.40, 0.60, 0.80, 0.93, 1], [0, 0.03, 0.09, 0.20, 0.34, 0.47, 0.545, 0.565]); OUT_R = PchipInterpolator([0, 0.10, 0.22, 0.40, 0.60, 0.80, 0.93, 1], [0.045, 0.085, 0.145, 0.215, 0.275, 0.320, 0.345, 0.335])
IN_X = PchipInterpolator([0, 0.08, 0.22, 0.42, 0.62, 0.80, 1], [0.565, 0.555, 0.50, 0.40, 0.325, 0.295, 0.285]); IN_R = PchipInterpolator([0, 0.10, 0.22, 0.42, 0.62, 0.80, 1], [0.335, 0.300, 0.266, 0.246, 0.196, 0.102, 0.0])
CUP = [(0, '#fdf3ec'), (0.13, '#fae3dc'), (0.20, '#e09a9c'), (0.27, '#a93a4a'), (0.45, '#8a2334'), (0.78, '#74192a'), (0.93, '#8f2f3a'), (1, '#b9505a')]


def rim(a): return 1 + 0.030 * np.cos(a * 10 + math.pi) + 0.012 * np.sin(a * 3 + 1)


def cup(tag, cut=False):
    a = (lambda V: math.pi + V * math.pi) if cut else (lambda V: V * TAU); n = 90 if cut else 170
    def outer(U, V):
        t, b = U, a(V); r = OUT_R(t) * (1 + 0.020 * np.cos(b * 5) * smooth(0.2, 0.7, t)) * lerp(1, rim(b), smooth(0.8, 1, t)); return OUT_X(t), r * np.cos(b), r * np.sin(b)
    def outer_c(U, V, P): f, _, _ = worley(P, 15, 3); c = ramp(U, [(0, '#8c8b4b'), (0.2, '#a3ad5a'), (0.62, '#b6bf72'), (0.86, '#d9d8ae'), (1, '#f4e6dc')]); return mix(c, '#7f8f3f', 0.6 * smooth(0.34, 0.16, f) * smooth(1, 0.8, U)) * (1 + 0.1 * fbm(P, 6, 2))[..., None]
    def inner(U, V):
        b = a(V); r = IN_R(U) * lerp(rim(b), 1, smooth(0, 0.3, U)); x = IN_X(U) + 0.006 * np.cos(b * 10) * smooth(0.15, 0.4, U) * smooth(1, 0.6, U); return x, r * np.cos(b), r * np.sin(b)
    return [surface(outer, 60, n, outer_c, close_v=not cut, tag=tag + 'rim', gloss=0.35), shine(surface(inner, 70, n, lambda U, V, P: ramp(U, CUP) * (1 + 0.16 * fbm(P, 7, 3))[..., None], close_v=not cut, tag=tag + 'rim', gloss=0.6), 0.45, 60, '#ffd9d2')]


def cup_face(tag):
    """The cut wall: a horseshoe of tissue between cup and outer skin, with the one-chambered ovary under the floor."""
    def fn(U, V):
        q = V * 2 - 1; k = 1 - np.abs(q); sg = np.where(q < 0, -1, 1); xi, yi = IN_X(k), IN_R(k) * sg; xo, yo = OUT_X(1 - k), OUT_R(1 - k) * sg; W = U; x, y = xi + (xo - xi) * W, yi + (yo - yi) * W; e = np.hypot((x - 0.158) / 0.090, y / 0.128); fn.e = e; return x, y, 0.004 - 0.035 * smooth(1.0, 0.86, e)
    def col(U, V, P):
        x, y, e = P[..., 0], P[..., 1], fn.e; c = mix('#eceabf', '#d3dc97', smooth(0.35, 0.95, U)); c = mix(c, '#8fa34a', smooth(0.955, 0.99, U)); c = mix(c, '#a8323f', smooth(0.10, 0.02, U) * smooth(0.06, 0.2, 1 - np.abs(V * 2 - 1)))
        strand = np.exp(-((np.abs(y) - np.interp(x, [0, 0.05, 0.16, 0.28, 0.40, 0.55], [0.01, 0.055, 0.158, 0.215, 0.275, 0.318])) / 0.0075) ** 2); c = mix(c, '#9fae5c', 0.65 * strand); c = mix(c, '#8aa04c', smooth(1.16, 1.06, e)); return mix(c, '#f7f2dc', smooth(1.0, 0.92, e))
    out = [surface(fn, 80, 280, col, tag=tag + 'cut')]
    pl = ellipsoid((0.098, 0, -0.004), (0.036, 0.040, 0.022), None, '#cdd58e', n=24, tag=tag + 'placenta'); out.append(pl)
    for k, (x, y) in enumerate([(0.116, -0.072), (0.166, -0.052), (0.186, 0.004), (0.160, 0.058), (0.112, 0.074)]): out.append(ellipsoid((x, y, 0.006), (0.031, 0.022, 0.020), rot(0, 0, math.degrees(math.atan2(y, x - 0.085))), lambda U, V, P: mix('#f3dfa2', '#e2b877', U), n=18, tag=f'{tag}ovule{k % 2}'))
    return out


def petal(tag, L=0.66, W=0.66, half=0, seed=0, pink=0.5, n=(64, 56), dish=1.0):
    """Round waxy petal on a short claw, along +X, upper face +Z. half = -1 or 1 keeps one side of the midline."""
    def fn(U, V):
        u = 1 - (1 - U) ** 1.7; s = V * 2 - 1
        if half: s = V * half
        g = np.where(u < 0.56, 0.27 + 0.73 * smooth(-0.08, 0.60, u) ** 0.9, np.sqrt(clamp(1 - (np.maximum(u - 0.56, 0) / 0.44) ** 2.15))); g = g * (1 + 0.045 * noise(np.stack([u * 5, s * 0 + np.sign(s) * 2, 0 * u + seed], -1))); e = np.abs(s) ** 6
        x = L * u * (1 + 0.028 * noise(np.stack([s * 3.2, 0 * u, 0 * u + seed * 1.3], -1)) * u); y = W / 2 * g * s; z = 0.19 * dish * W * np.abs(s) ** 2 * g * smooth(0, 0.5, u) + 0.22 * dish * L * (u - 0.30) ** 2 + 0.045 * dish * W * np.sin(s * 5 + seed * 2 + u * 2) * u * np.abs(s) - 0.10 * W * smooth(0.80, 1.0, u) * (0.5 + 0.5 * np.sin(seed * 5)) + 0.020 * noise(np.stack([x * 4, y * 4, 0 * x + seed], -1)) - 0.012 * np.exp(-(s / 0.07) ** 2) * smooth(1, 0.4, u) + 0.010 * e; fn.u, fn.s = u, s; return x, y, z
    def col(U, V, P):
        u, s = fn.u, fn.s; a = np.arctan2(P[..., 1], P[..., 0] + 0.10); q = a * 11; vein = np.exp(-((q - np.round(q)) / 0.13) ** 2) * smooth(0.12, 0.35, u) * smooth(0.97, 0.7, u); blush = clamp(pink * (0.15 + 1.05 * smooth(0.25, 1.0, np.maximum(u, 0.92 * np.abs(s) * smooth(0.1, 0.5, u)))) + 0.30 * fbm(P + seed, 2.4, 3)); c = mix('#fcf1ef', '#dd7ba5', blush); c = mix(c, '#cc6791', 0.34 * vein * (0.35 + pink)); return mix(c, '#eebfbd', smooth(0.26, 0.0, u) * 0.75)
    return shine(surface(fn, n[0], n[1], col, tag=tag, gloss=0.55, sss=0.03), 0.5, 26)


def stamen(a, tag, k=0, bend=0.075, L=0.165):
    """White strap-like filament on the rim, curving in over the cup, with a small round anther."""
    r0 = 0.306; c, s = math.cos(a), math.sin(a); L = L * (1 + 0.08 * math.sin(k * 2.7)); p = [(0.535, r0, 0), (0.545 + L * 0.5, r0 + 0.010, 0), (0.545 + L, r0 - bend * 0.55, 0), (0.545 + L * 1.06, r0 - bend, 0)]; p = [(x, r * c, r * s) for x, r, _ in p]; e = np.array(p[-1])
    f = tube(p, lambda t: 0.034 - 0.021 * smooth(0, 0.75, t), 40, 12, lambda U, V, P: mix('#fdf3ee', '#f5d3d2', 0.5 * smooth(0.3, 0, U)), tag + 'rim'); an = ellipsoid(e + np.array([0.008, -0.022 * c, -0.022 * s]), (0.040, 0.046, 0.046), aim((0.2, -c, -s), (0, 0, 1) if abs(s) < 0.95 else (0, 1, 0)), lambda U, V, P: mix('#c07a44', '#8a4c30', clamp(0.5 + 0.9 * noise(P, 20))), bump=lambda D: -0.20 * np.exp(-(D[..., 1] / 0.20) ** 2), n=22, tag=tag + 'a'); return [f, shine(an, 0.5, 20)]


def tooth(a, tag):
    """Staminode: a pointed white tooth between two stamens."""
    r0 = 0.310; c, s = math.cos(a), math.sin(a); p = [(0.535, r0 * c, r0 * s), (0.585, (r0 + 0.006) * c, (r0 + 0.006) * s), (0.640, (r0 - 0.012) * c, (r0 - 0.012) * s)]; return tube(p, lambda t: 0.030 * (1 - t) + 0.005, 16, 10, '#fbeae6', tag + 'rim')


def style(tag, lean=0.03, sss=0.0):
    p = [(0.282, 0, 0), (0.42, 0.004, 0.008), (0.60, lean * 0.6, 0.012), (0.76, lean, 0.016)]; e = np.array(p[-1]); out = [tube(p, lambda t: 0.033 - 0.010 * t, 60, 16, lambda U, V, P: mix('#f6d5d2', '#fdf6ef', U), tag + 'style', sss=sss), ellipsoid(e + (0.014, 0, 0), (0.028, 0.034, 0.034), None, '#e8a7a5', n=18, tag=tag + 'stigma')]
    for k in range(13): a = TAU * k / 13 + 0.2; d = np.array([0.35, math.cos(a), math.sin(a)]); q = e - (0.012, 0, 0); out.append(tube([q + d * 0.012, q + d * 0.062], lambda t: 0.0068 * (1 - 0.6 * t), 6, 6, '#fbe3dc', tag + 'hair', caps=False))
    return out


def flower(R, t, tag, cut=False, rise=14, pink=0.5, seed=0, roll=0.0, squash=1.0, curl=1.0, size=1.0, dish=1.0):
    out = cup(tag, cut); rng = np.random.default_rng(int(seed * 10) + 1)
    if cut: out = [{**m, 'v': m['v'] * [1, 1, squash]} for m in out] + cup_face(tag)
    for k in range(5):
        a = TAU * k / 5 + roll; side = math.sin(a); half = 0
        if cut and side > 0.02: continue
        if cut and abs(side) <= 0.02: half = -1 if math.cos(a) > 0 else 1
        b = math.radians(rise + rng.uniform(-5, 5)); er = np.array([0, math.cos(a), math.sin(a)]); ex = np.array([1.0, 0, 0]); X = math.cos(b) * er + math.sin(b) * ex; Z = -math.sin(b) * er + math.cos(b) * ex; Y = np.cross(Z, X); M = np.stack([X, Y, Z], 1)
        out.append(move(petal(f'{tag}p{k}', 0.665 * rng.uniform(0.96, 1.05), 0.69 * rng.uniform(0.95, 1.05), half, seed + k * 1.9, pink, dish=dish), M, er * 0.315 + ex * 0.548))
        a2 = a + TAU / 10
        if cut and math.sin(a2) > 0.1: continue
        er = np.array([0, math.cos(a2), math.sin(a2)]); b = math.radians(rise + 4); X = math.cos(b) * er + math.sin(b) * ex; Z = -math.sin(b) * er + math.cos(b) * ex; out.append(move(petal(f'{tag}s', 0.17, 0.27, 0, seed + k, 0.1, (20, 22)), np.stack([X, np.cross(Z, X), Z], 1), er * 0.315 + ex * 0.530))  # calyx lobe
    for k in range(10):
        a = TAU * (k + 0.5) / 10 + roll
        if cut and math.sin(a) > 0.02: continue
        m = stamen(a, tag, k + seed, 0.085 * curl, 0.165 if curl == 1 else 0.20); m[1]['tag'] = f'{tag}an{k % 2}'; out += m
    for k in range(10):
        a = TAU * k / 10 + roll
        if cut and math.sin(a) > 0.02: continue
        out.append(tooth(a, tag))
    return [move(m, R, t, size) for m in out + style(tag, 0.05 * math.sin(seed * 3), 0 if cut else 0.12)]  # thin living tissue: light passes through a style seen end on


def bud(R, t, r, tag, seed=0, open_=0.5):
    """Round bud on its green cup, petals still wrapped over each other."""
    def globe(D):
        a = np.arctan2(D[..., 2], D[..., 1]); q = (a / TAU * 5 + D[..., 0] * 0.55 + seed) % 1.0; return 0.045 * q - 0.05 * np.exp(-((q - 0.02) / 0.05) ** 2)
    def col(U, V, P): D = P - np.array([r * 1.25, 0, 0]); a = np.arctan2(D[..., 2], D[..., 1]); q = (a / TAU * 5 + D[..., 0] / r * 0.55 + seed) % 1.0; c = mix(mix('#f7dcdc', '#d9759c', clamp(open_ + 0.35 * fbm(P + seed, 3, 2))), '#dfe0b0', smooth(0.75, 0.95, U)); return mix(c, '#a8506f', 0.55 * np.exp(-((q - 0.01) / 0.045) ** 2) + 0.4 * np.exp(-((q - 0.99) / 0.03) ** 2))
    g = lathe([(0, 0.04), (0.10 * r / 0.2, 0.55 * r), (0.55 * r, 0.80 * r), (1.0 * r, 0.96 * r), (1.12 * r, 0.93 * r)], 40, 44, lambda U, V, P: mix(ramp(U, [(0, '#8d8f4c'), (0.5, '#a9b35f'), (1, '#c8cc8c')]), '#7f8f3f', 0.5 * smooth(0.34, 0.16, worley(P + seed, 15, 3)[0])), tag=tag + 'g', gloss=0.35)
    return [move(shine(m, 0.55, 22), R, t) for m in [g, ellipsoid((r * 1.25, 0, 0), (r * 0.98, r * 0.98, r * 0.98), None, col, bump=globe, n=70, tag=tag, gloss=0.5)]]


# ---------------------------------------------------------------- needle leaf: three flat sides, gland dots, hooked tip

def tri(a, p=3.4):
    """Radius of a rounded triangle, flat side up."""
    return sum(np.maximum(np.cos(a - math.pi / 2 - TAU * k / 3), 0) ** p for k in range(3)) ** (-1 / p)


def needle(base, az, L, tag, z0=0.3, lift=0.12, bow=0.12, hook=1, seed=0, cut=None, r=0.047, twist=30, el=0):
    """Needle leaf. cut = fraction kept, for the leaf that is sliced across."""
    n = 170; s = np.linspace(0, 1, n); c, sn = math.cos(math.radians(az)), math.sin(math.radians(az)); hk = smooth(0.955, 1.0, s); head = np.radians(az) + bow * hook * (s - 0.3) * 2 + hook * 2.0 * hk; x = np.cumsum(np.cos(head)) * L / n; y = np.cumsum(np.sin(head)) * L / n; z = z0 + lift * np.sin(s * math.pi * 0.85) + math.tan(math.radians(el)) * s * L * (1 - 0.45 * s); C = np.stack([base[0] + x, base[1] + y, z], -1)
    if cut: k = int(n * cut); C = C[:k]; s = s[:k]
    m = len(s); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross([0, 0, 1.0], T); S /= np.linalg.norm(S, axis=1, keepdims=True); N = np.cross(T, S); tw = math.radians(twist); w = r * (0.45 + 0.55 * smooth(0, 0.07, s)) * (1 - 0.62 * smooth(0.80, 0.985, s)) * np.sqrt(clamp((1.0 - s) / 0.012 + (0 if not cut else 9)))
    def fn(U, V):
        i = np.clip((U * (m - 1)).round().astype(int), 0, m - 1); a = V * TAU; q = np.stack([s[i] * L * 13, a * 2.1, 0 * a + seed], -1); f, _, _ = worley(q, 1.0, seed, 0.9); fn.f = f; rr = w[i] * tri(a) * (1 + 0.05 * smooth(0.42, 0.18, f)); b = a + tw; P = C[i] + rr[..., None] * (np.cos(b)[..., None] * S[i] + np.sin(b)[..., None] * N[i]); return P[..., 0], P[..., 1], P[..., 2]
    def col(U, V, P):
        q = V * TAU; ridge = smooth(1.30, 1.62, tri(q)); c = mix('#3d6b34', '#5b8640', clamp(0.45 + 0.9 * fbm(P + seed, 1.6, 3))); c = mix(c, '#a3b75f', 0.75 * ridge); c = mix(c, '#24481f', 0.62 * smooth(0.40, 0.20, fn.f) * (1 - ridge)); c = mix(c, '#9a6a3a', smooth(0.95, 0.99, U * (cut or 1))); return mix(c, '#a59a55', 0.7 * smooth(0.05, 0.0, U))
    g = shine(surface(fn, m, 48, col, close_v=True, tag=tag, gloss=0.45), 0.45, 22, '#f0f6e0'); out = [g]
    if cut: ring = g['v'].reshape(m, 48, 3)[-1]; ctr = ring.mean(0); out.append(surface(lambda U, V: tuple(np.moveaxis(ctr + U[..., None] * (ring[(V * 48).round().astype(int) % 48] - ctr), -1, 0)), 10, 49, lambda U, V, P: ramp(U, [(0, '#dfe3a8'), (0.75, '#b9c97c'), (1, '#4f7a3a')]), tag=tag + 'end'))
    return out


def slice_(center, size, turn=0):
    """Cross-section of a needle leaf lying flat: skin, green palisade, oil glands in a ring, one strand of veins."""
    G = [(-0.62, 0.30, 0.150), (-0.21, 0.335, 0.125), (0.20, 0.33, 0.130), (0.61, 0.29, 0.152), (-0.44, -0.08, 0.135), (0.43, -0.09, 0.140), (-0.215, -0.43, 0.125), (0.235, -0.44, 0.120), (0.0, -0.80, 0.145)]; R0 = 0.52
    def parts(x, y): return [np.hypot(x - gx, y - gy) / gr for gx, gy, gr in G]
    def fn(U, V):
        a = V * TAU; r = U * R0 * tri(a) * (1 + 0.012 * np.sin(a * 9) + 0.014 * noise(np.stack([np.cos(a) * 2, np.sin(a) * 2, 0 * a], -1))); x, y = r * np.cos(a), r * np.sin(a); d = np.min(parts(x, y), axis=0); v = np.hypot(x / 0.13, (y - 0.02) / 0.10); fn.d, fn.v = d, v; cell = worley(np.stack([x, y, 0 * x], -1), 11, 4)[0]; fn.cell = cell
        return x, y, 0.10 - 0.085 * smooth(1.0, 0.72, d) + 0.018 * smooth(1.15, 0.95, d) * smooth(0.8, 0.95, d) + 0.012 * smooth(1.0, 0.7, v) - 0.010 * smooth(0.25, 0.5, cell) - 0.05 * smooth(0.965, 1.0, U)
    def col(U, V, P):
        x, y, d, v = P[..., 0], P[..., 1], fn.d, fn.v; radial = np.sin(V * TAU * 34) * 0.5 + 0.5; c = mix('#dfe4ae', '#c3d186', smooth(0.25, 0.5, fn.cell)); pal = smooth(0.60, 0.72, U) * smooth(0.965, 0.945, U); c = mix(c, mix('#6f9a48', '#93b562', radial), 0.92 * pal); c = mix(c, '#3d6a30', smooth(0.955, 0.985, U)); c = mix(c, '#8d7a3a', 0.85 * smooth(1.22, 1.04, d)); c = mix(c, mix('#f2d879', '#fbeeb4', smooth(0.8, 0.1, d)), smooth(1.0, 0.93, d)); c = mix(c, '#b98a55', 0.85 * smooth(1.12, 0.95, v)); return mix(c, '#efe0b8', smooth(0.72, 0.5, v))
    def wall(U, V): a = V * TAU; r = R0 * tri(a) * (1 + 0.012 * np.sin(a * 9) + 0.014 * noise(np.stack([np.cos(a) * 2, np.sin(a) * 2, 0 * a], -1))); return r * np.cos(a), r * np.sin(a), 0.05 - U * 0.16
    R = rot(0, 0, turn); return [move(surface(fn, 200, 420, col, close_v=True, tag='slice', gloss=0.35), R, (*center, 0.12), size), move(surface(wall, 10, 260, '#4f7d3a', close_v=True, tag='slicewall'), R, (*center, 0.12), size)]


# ---------------------------------------------------------------- sprig

BARK = lambda U, V, P: mix(mix('#7c4632', '#a7714f', clamp(0.45 + 0.9 * fbm(P * [2.0, 1, 1], 4.0, 3))), '#c9b79c', 0.55 * smooth(0.1, 0.5, fbm(P, 2.2, 3, 9)))


def twig(p, r0, r1, tag, n=140): return shine(tube(p, lambda t: lerp(r0, r1, t) * (1 + 0.05 * np.sin(t * 47)), n, 20, BARK, tag, gloss=0.3), 0.3, 20)


def cut_end(p, r, tag='stem', n=160):
    """Woody stem whose lower end is an oblique cut."""
    p = np.array(p, float); m = tube(p, r, n, 36, BARK, tag, caps=False, gloss=0.3); T = p[1] - p[0]; T /= np.linalg.norm(T); q = -T + [0.2, 0, 1.0]; q /= np.linalg.norm(q); v = m['v'].reshape(n, 36, 3); h = (v - p[0]) @ q; v = v + np.where(h > 0, -h / T.dot(q), 0)[..., None] * T; m['v'] = v.reshape(-1, 3); ring = v[0]; c = ring.mean(0)
    face = surface(lambda U, V: tuple(np.moveaxis(c + U[..., None] * (np.concatenate([ring, ring[:1]])[(V * 36).round().astype(int)] - c), -1, 0)), 14, 37, lambda U, V, P: ramp(U, [(0, '#b48a5c'), (0.18, '#a9804f'), (0.24, '#ecdcb0'), (0.76, '#e3cf9c'), (0.86, '#93683f'), (1, '#6e3a2a')]), tag='wood'); return [shine(m, 0.3, 20), face]


def pedicel(p, tag='pedicel'): return tube(p, lambda t: 0.034 + 0.016 * smooth(0.75, 1, t) + 0.016 * np.exp(-((t - 0.45) / 0.035) ** 2), 70, 14, lambda U, V, P: mix('#93603c', '#9da356', smooth(0.05, 0.55, U)), tag, gloss=0.35)


def specimen(cut):
    out = cut_end([(-1.12, -3.02, 0.17), (-0.86, -1.95, 0.20), (-0.50, -0.70, 0.24), (-0.28, 0.20, 0.28)], lambda t: 0.090 - 0.026 * t + 0.004 * np.sin(t * 40)); out.append(twig([(-0.285, 0.18, 0.28), (-0.08, 0.95, 0.30), (0.10, 1.65, 0.32), (0.18, 2.20, 0.34)], 0.062, 0.036, 'stem'))
    # two open flowers facing the reader, one in profile that is halved in the section view
    out += flower(aim(polar(152, 73), (0, 1, 0)), (-1.05, 0.98, 0.52), 'A', False, 10, 0.42, 1.0, 0.35, size=0.93) + flower(aim(polar(48, 70), (0, 1, 0)), (0.96, 1.56, 0.50), 'B', False, 11, 0.62, 2.2, 0.95, size=0.90) + flower(aim(polar(24, 12)), (0.66, -0.98, 0.54), 'C', cut, 32, 0.55, 4.4, 0.0, 0.62, 0.55, 1.10, 0.35)
    out += [pedicel([(-0.42, -0.45, 0.26), (-0.08, -0.92, 0.36), (0.34, -1.10, 0.46), (0.67, -0.975, 0.545)]), pedicel([(-0.26, 0.25, 0.28), (-0.62, 0.55, 0.32), (-0.95, 0.80, 0.40), (-1.05, 0.98, 0.53)]), pedicel([(-0.07, 0.98, 0.30), (0.36, 1.12, 0.32), (0.80, 1.30, 0.38), (0.96, 1.56, 0.51)])]
    for k, (path, el, r, q, sd) in enumerate([([(0.17, 2.18, 0.34), (0.16, 2.36, 0.34), (0.10, 2.56, 0.36)], 24, 0.205, 0.55, 0.3), ([(-0.10, 0.90, 0.30), (-0.38, 1.60, 0.24), (-0.62, 2.32, 0.28)], 18, 0.180, 0.30, 1.4), ([(-0.02, 1.15, 0.30), (0.7, 0.86, 0.26), (1.62, 0.70, 0.30)], 20, 0.215, 0.75, 2.1), ([(0.17, 2.15, 0.34), (0.42, 2.38, 0.32), (0.66, 2.70, 0.32)], 14, 0.15, 0.15, 2.9)]):
        a, b = np.array(path[-2]), np.array(path[-1]); az = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); out += [pedicel(path)] + bud(aim(polar(az, el)), b - polar(az, el) * 0.01, r, f'bud{k}', sd, q)
    # needles stand in opposite pairs and reach toward the tip
    for k, (x, y, az, L, z, hook, tw, bw) in enumerate([(-0.98, -2.42, 128, 2.55, 0.18, -1, 28, 0.16), (-0.76, -1.58, 143, 2.50, 0.21, -1, 35, 0.12), (-0.72, -1.50, -4, 2.60, 0.18, 1, 40, 0.20), (-0.50, -0.72, 153, 2.50, 0.23, -1, 25, 0.20), (-0.46, -0.62, 35, 2.55, 0.22, 1, 30, 0.08), (-0.28, 0.16, 166, 2.50, 0.22, -1, 32, 0.12), (-0.27, 0.20, 11, 2.70, 0.20, 1, 30, 0.16), (0.10, 1.62, 122, 1.45, 0.26, -1, 30, 0.14), (0.12, 1.68, 74, 1.25, 0.24, 1, 30, 0.12)]):
        out += needle((x, y), az, L, f'needle{k}', z, seed=k, hook=hook, twist=tw, bow=bw)
    out += needle((-0.96, -2.36), -4, 2.95, 'front', 0.28, 0.14, 0.13, 1, 21, 0.42 if cut else None, 0.050, 34)
    if cut: out += slice_((1.38, -2.22), 0.62, -10)
    return out, FRAME


def whole(): return specimen(False)
def section(): return specimen(True)
