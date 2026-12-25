"""Eriodictyon californicum (Hook. & Arn.) Torr. Flowering shoot, life size, with one flower drawn 2.6 times larger.
Leaves alternate and ascending; flowers stand along the outer side of coiled branches (scorpioid cymes), oldest at the base.
Section: two flowers and the large flower cut lengthwise (tube, three of the five stamens on its wall, ovary with two styles);
the front leaf folded over to show the white felt and vein net beneath."""
from atelier import *
from scipy.interpolate import PchipInterpolator
FRAME = (0.0, -0.10, 11.8, 1.2)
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


# ---------------------------------------------------------------- leaf

OUTLINE = PchipInterpolator([0, 0.035, 0.09, 0.17, 0.29, 0.43, 0.58, 0.73, 0.86, 0.95, 1], [0.05, 0.09, 0.17, 0.40, 0.79, 1, 0.95, 0.74, 0.43, 0.17, 0.0])


def leaf(L, W, R, t, tag, seed=0, teeth=24, bend=0.0, rise=0.25, droop=0.5, fold=None, nu=430, nv=112, tone=0.0, wet=34):
    """Lance-shaped leaf in two skins: glossy above, white felt with a raised net beneath. bend = turn of the midrib in degrees.
    fold = (distance from base, crease angle, radius, total turn) rolls the far part back over a cylinder."""
    def build(under):
        def fn(U, V):
            x = U; s = V * 2 - 1; a = np.abs(s); h0 = W / 2 * OUTLINE(x); X0 = x * L; flat = 1.0
            if fold: q0, ang, r, turn = fold; n0, n1 = math.cos(math.radians(ang)), math.sin(math.radians(ang)); T = math.radians(turn); Q = X0 * n0 + s * h0 * n1 - q0; flat = 1 - np.exp(-(np.maximum(np.maximum(-Q, Q - r * T), 0) / 0.42) ** 2)  # the blade lies flat where it is creased
            ph = x * teeth + 0.22 * np.sin(x * teeth * 0.83 + seed) + 0.45 * (s > 0); f = ph % 1.0; env = smooth(0.16, 0.27, x) * smooth(1.0, 0.95, x) * a ** 7 * (0.35 + 0.65 * flat)
            y = s * h0 * (1 - 0.13 * env * (1 - f) ** 1.3); X = X0 + env * f * 0.40 * L / teeth; ay = np.abs(y); y = y + 0.012 * L * noise(np.stack([x * 2.4, 0 * x + seed, 0 * x], -1)) * x
            q = (X - ay * 0.80 - 0.34 * ay * a ** 2) / (L / 15.0) + 0.45 * (s > 0) + 0.10 * np.sin(x * 9 + seed); d = np.abs(q - np.round(q)) * L / 15.0; vein = np.exp(-(d / (0.034 if under else 0.024)) ** 2) * smooth(0.0, 0.10, a) * smooth(1.0, 0.84, a) * smooth(0.05, 0.14, x)
            w = np.stack([X - ay * 0.6, y * 1.1, 0 * X + seed * 3.1], -1); w = w + 0.05 * noise(w, 3.0, 5)[..., None]; f1, f2, _ = worley(w, 3.5, seed % 7, 0.85); net = np.exp(-((f2 - f1) / 0.12) ** 2) * smooth(0.03, 0.12, a); mid = np.exp(-(y / (0.070 * (1.25 - x))) ** 2)
            z = flat * (0.13 * W * a ** 1.3 - 0.20 * W * smooth(0.74, 1.0, a) ** 2 + 0.030 * W * np.sin(x * 17 + seed) * a ** 3 * np.sign(s)); pillow = np.sin(np.clip(np.abs(q - np.round(q)) * 2, 0, 1) * math.pi / 2) * smooth(0.03, 0.22, a) * smooth(1.0, 0.82, a) * smooth(0.05, 0.2, x)
            if under: z = z - 0.045 * (1 - a ** 6) - 0.045 * vein - 0.020 * net - 0.080 * mid * (1 - 0.7 * x)
            else: z = z + 0.046 * pillow + 0.007 * (1 - net) * smooth(0.02, 0.15, a) - 0.012 * vein - 0.045 * mid
            if fold:
                Q = X * n0 + y * n1 - q0; c = -X * n1 + y * n0; th = np.clip(Q / r, 0, T); over = np.maximum(Q - r * T, 0)
                qq = np.where(Q < 0, Q, r * np.sin(th) + over * math.cos(T)) - z * np.sin(th); zz = np.where(Q < 0, 0, r * (1 - np.cos(th)) + over * math.sin(T)) + z * np.cos(th); X, y, z = (qq + q0) * n0 - c * n1, (qq + q0) * n1 + c * n0, zz
            b = np.clip(X / L, 0, 1); z = z + rise * L * 0.25 * np.sin(b * math.pi * 0.8) - droop * L * 0.22 * b ** 2
            if bend: k = math.radians(bend); p = k * X / L; X, y = np.sin(p) / k * L - y * np.sin(p), (1 - np.cos(p)) / k * L + y * np.cos(p)
            fn.d = dict(x=x, s=s, a=a, vein=vein, net=net, mid=mid, pillow=pillow); return X, y, z
        def col(U, V, P):
            d = fn.d; big = fbm(np.stack([U * L, d['s'] * W / 2, 0 * U + seed], -1), 0.75, 3, 2)
            if under:
                c = mix('#f3f0e6', '#dfdfcf', clamp(0.45 + 0.9 * fbm(P, 5.0, 3, 4))); c = mix(c, '#8b945a', clamp(0.60 * d['net'] + 0.85 * d['vein'])); c = mix(c, '#a5aa60', clamp(1.05 * d['mid'])); return mix(c, '#5b7d43', smooth(0.92, 0.99, d['a']))
            c = mix(mix('#153a1c', '#245428', clamp(0.5 + 0.9 * big + tone)), '#4d7030', clamp(0.28 * smooth(0.35, -0.6, big) + 0.35 * smooth(0.16, 0.02, U))); c = mix(c, '#0f2c13', clamp(0.30 * d['net'] * (1 - d['mid']) + 0.30 * (1 - d['pillow']) * smooth(0.1, 0.3, d['a']))); c = mix(c, '#7d9c55', clamp(0.55 * d['vein'])); c = mix(c, '#c3cb7c', clamp(1.1 * d['mid'])); return mix(c, '#8a5a3c', 0.45 * smooth(0.965, 1.0, d['a']) * smooth(0.2, 0.3, U))
        return surface(fn, nu, nv, col, tag=f'{tag}-{"felt" if under else "blade"}', gloss=0.15 if under else 0.55)
    up, dn = move(build(False), R, t), move(build(True), R, t); return [shine(shine(up, 0.26, 8, '#8fb39a', 0.5, seed + 2), 0.80, wet, '#f0f7ee', 1.1, seed), dn]


# ---------------------------------------------------------------- flower, built at life size along +X, cut plane = local XY

_P = np.array([(0, 0.105), (0.05, 0.13), (0.20, 0.125), (0.42, 0.145), (0.66, 0.185), (0.90, 0.245), (1.12, 0.315), (1.28, 0.39), (1.375, 0.475), (1.395, 0.56), (1.36, 0.63)]); _S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(_P, axis=0).T))]); PX, PR = PchipInterpolator(_S, _P[:, 0]), PchipInterpolator(_S, _P[:, 1]); S1 = _S[-1]; S0 = 1.20


def corolla(tag, cut=False, seed=0, nu=70, nv=150, skin=0.0, inside=True, tint=0.0):
    """Trumpet of five rounded lobes cut from one flaring bell, so tube and limb stay continuous.
    Lobes are centered at 36, 108, 180, 252 and 324 degrees: the cut plane halves one lobe and passes through the sinus opposite."""
    def build(off, inner):
        def fn(U, V):
            a = math.pi + V * math.pi if cut else V * TAU; k = (a / TAU * 5) % 1.0 * 2 - 1; lb = (1 - np.abs(k) ** 2.7) ** 0.50; s = U ** 0.85 * (S0 + (S1 - S0) * lb); x, r = PX(s), PR(s); out = smooth(S0 * 0.93, S1, s)
            ruff = 0.050 * np.sin(k * 5.1 + seed + np.floor(a / TAU * 5) * 2.1) * out + 0.05 * out * noise(np.stack([np.cos(a) * 2, np.sin(a) * 2, s * 2 + seed], -1)); x = x - 0.075 * k ** 2 * out + ruff * (0.75 if skin else 1); r = r * (1 - 0.018 * np.cos(a * 5) * smooth(0.2, 0.7, s)) + off + 0.02 * out * np.cos(k * 3); fn.k, fn.s, fn.a, fn.out = k, s, a, out; return x, r * np.cos(a), r * np.sin(a)
        def col(U, V, P):
            k, s, out = fn.k, fn.s, fn.out; vein = np.exp(-(((k * 3.5) - np.round(k * 3.5)) / 0.13) ** 2) * smooth(0.25, 0.7, s) * (1 - 0.6 * out ** 2); n = fbm(P + seed, 2.6, 3); limb = clamp(out * 1.15 + 0.22 * n + tint)
            if inner: c = mix(mix('#f3efdf', '#f1ecf2', smooth(0.3, 0.9, s)), '#bfade0', limb * 0.78); return mix(c, '#9478c4', vein * (0.30 + 0.25 * out))
            c = mix(ramp(s / S1, [(0, '#d3d6aa'), (0.16, '#e6e1d8'), (0.45, '#e9dfec'), (0.75, '#d9caea')]), '#b39ddb', limb * 0.70); return mix(c, '#8f74bf', vein * 0.42)
        return surface(fn, nu, nv, col, close_v=not cut, tag=tag, gloss=0.2, sss=0.03)
    if not skin: return [build(0, False)] if not cut else [build(0, True)]
    o, i = build(skin / 2, False), build(-skin / 2, True); out = [o, i]
    if cut:  # the cut edge of the wall, one strip on each side
        for col_i in (0, nv - 1):
            A = o['v'].reshape(nu, nv, 3)[:, col_i]; B = i['v'].reshape(nu, nv, 3)[:, col_i]; T = np.linspace(0, 1, 5)[None, :, None]; Q = A[:, None] * (1 - T) + B[:, None] * T; Q = Q + [0, 0, 0.006]; idx = np.arange(nu * 5).reshape(nu, 5); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); out.append(dict(v=Q.reshape(-1, 3), f=F, c=np.broadcast_to(hexrgb('#f6f2e2'), (nu * 5, 3)).copy(), tag='edge'))
    return out


def sepals(tag, cut=False, size=1.0, spread=0.0, seed=0, n=(26, 9), hug=0.13, stalk=0.52):
    """Calyx of five narrow sepals, free almost to the base, on a small rounded receptacle."""
    out = []; prof = [(-0.14, 0.0), (-0.13, 0.040), (-0.09, hug * 0.58), (-0.03, hug * 0.90), (0.03, hug + 0.004), (0.09, hug + 0.002), (0.10, hug * 0.8)]; hold = PchipInterpolator([-0.14, -0.09, -0.03, 0.03, 0.60], [0.03, hug * 0.58, hug * 0.90, hug + 0.004, hug + 0.022])
    for k in range(5):
        a0 = TAU * k / 5
        if cut and math.sin(a0) > 0.5: continue
        def fn(U, V, a0=a0, k=k):
            tp = np.sin(clamp(U * 3.0 + 0.62) * math.pi / 2) * (1 - U ** 1.6) ** 0.9; x = -0.09 + 0.62 * size * U; r = hold(np.minimum(x, 0.6)) + 0.008 + (0.075 + 0.030 * math.sin(k * 2.2 + seed) + spread) * U ** 2.4; w = 0.070 * size * tp + 0.002; a = a0 + (V * 2 - 1) * w / r; q = r + 0.020 * (1 - (V * 2 - 1) ** 2) * (0.06 + 0.94 * tp) * smooth(0, 0.12, U); return x, q * np.cos(a), q * np.sin(a)
        out.append(surface(fn, n[0], n[1], lambda U, V, P: mix(mix('#8fa354', '#7d6d62', smooth(0.40, 1.0, U) * 0.55), '#b9c67e', 0.6 * np.exp(-((V - 0.5) / 0.14) ** 2)), tag=tag))
    e = lathe(prof, 36, 40, lambda U, V, P: mix('#8d9a4e', '#97a95a', U), tag=tag)
    if cut: up = e['v'][:, 2] > 0; e['c'] = np.where(up[:, None], hexrgb('#dbe0b0'), e['c']); e = clamp_to_plane(e)
    return out + [e, tube([(-0.11 - stalk, 0.06 * stalk, -0.10 * stalk), (-0.11 - 0.5 * stalk, 0, -0.03 * stalk), (-0.09, 0, 0)], lambda t: 0.036 + 0.020 * smooth(0.5, 1, t), 24, 12, lambda U, V, P: mix('#7a5f3c', '#8d9a4e', smooth(0.1, 0.9, U)), tag)]


def stamen(k, a0, x0, x1, tag, size=1.0, n=(40, 10)):
    """Filament joined to the tube wall up to x0, then free. a0 = position around the tube."""
    def wall(x): return float(np.interp(x, _P[:9, 0], _P[:9, 1]))
    c, s = math.cos(a0), math.sin(a0); p = [(0.42, (wall(0.42) - 0.012) * c, (wall(0.42) - 0.012) * s), (x0, (wall(x0) - 0.025) * c, (wall(x0) - 0.025) * s), ((x0 + x1) / 2, wall((x0 + x1) / 2) * 0.72 * c, wall((x0 + x1) / 2) * 0.72 * s), (x1, wall(x1) * 0.60 * c, wall(x1) * 0.60 * s)]
    e = np.array(p[-1]); d = np.array([0.8, 0.55 * c, 0.25]); R = aim(d); g = lambda D: -0.16 * np.exp(-(D[..., 1] / 0.22) ** 2) * (D[..., 2] > -0.2)
    return [tube(p, 0.021 * size, n[0], n[1], '#fbf6ea', tag), ellipsoid(e + R[:, 0] * 0.03, (0.072 * size, 0.040 * size, 0.034 * size), R, lambda U, V, P: mix('#d2a55c', '#a87468', clamp(0.35 + 0.8 * noise(P, 14))), bump=g, n=26, tag=tag + 'a')]


def pistil(tag, cut=False, big=False):
    out = []
    if big:  # ovary opened: two chambers, each with a row of ovules
        prof = [(0.0, 0.0), (0.012, 0.055), (0.07, 0.098), (0.15, 0.100), (0.235, 0.066), (0.29, 0.03), (0.30, 0.0)]
        def face(x, y, k, t): a = np.abs(k); c = ramp(a, [(0, '#c5cf92'), (0.10, '#c5cf92'), (0.15, '#f7f3d8'), (0.78, '#f5f1d2'), (0.84, '#9fb166'), (1, '#6f8a42')]); return mix(c, '#b4c178', 0.8 * (1 - smooth(0.02, 0.10, t)) + 0.8 * smooth(0.82, 0.92, t))
        out += half_lathe(prof, face, lambda x, y, k, t: 0 * x, nu=90, nv=50, nr=90, color='#8ba452', tag='ovary', face_tag='ovary')
        for sg in (-1, 1):
            for x, y, r in ((0.056, 0.046, 0.021), (0.099, 0.053, 0.024), (0.147, 0.051, 0.024), (0.192, 0.042, 0.020), (0.228, 0.031, 0.014)): out.append(ellipsoid((x, sg * y, 0.002), (r * 0.95, r * 1.10, r * 0.55), None, lambda U, V, P: mix('#f3dfa0', '#d9b46c', smooth(0.2, 0.95, U)), n=16, tag='ovary'))
    else: out.append(ellipsoid((0.12, 0, 0), (0.15, 0.088, 0.088), None, lambda U, V, P: mix('#7f9a48', '#b7c27c', smooth(0.05, 0.24, P[..., 0])), n=30, tag='ovary'))
    for sg, L in ((-1, 0.98), (1, 0.90)): out += [tube([(0.26, sg * 0.018, 0.01), (0.5, sg * 0.020, 0.02), (L, sg * 0.060, 0.03)], 0.017, 50, 9, '#e3e0b4', 'style'), ellipsoid((L + 0.01, sg * 0.062, 0.03), (0.024, 0.028, 0.026), None, '#b9ad6a', n=14, tag='stigma')]
    return out


def flower(R, t, s=1.0, tag='flower', cut=False, seed=0, big=False, tint=0.0):  # t = base of the calyx
    q = dict(nu=150, nv=230, skin=0.035) if big else dict(nu=64, nv=130); m = corolla(tag, cut, seed, tint=tint, **q) + sepals('calyx' + tag, cut, 1.0, 0, seed, (50, 15) if big else (22, 8), stalk=0.42 if big else 0.10)
    if cut:
        for k, (a, x0, x1) in enumerate([(TAU * 0.6, 0.66, 1.05), (TAU * 0.8, 0.52, 0.86), (TAU - 0.05, 0.60, 0.97)]): m += stamen(k, a, x0, x1, f'stamen{k % 2}', 1.0 if big else 1.35)  # three of five stay with this half
        m = [{**x, 'v': x['v'] * [1, 1, 0.42]} for x in m] + [move(x, None, (0, 0, 0.012)) for x in pistil('pistil', True, big)]  # a cut flower laid flat: press the trough so light reaches it
    else:
        m.append(surface(lambda U, V: (0.80 - 0.22 * (1 - U), 0.196 * U * np.cos(V * TAU), 0.196 * U * np.sin(V * TAU)), 12, 40, lambda U, V, P: mix('#d9cf9c', '#efe6ee', U), close_v=True, tag=tag))  # pale throat
        for k in range(5): a = TAU * k / 5; m.append(ellipsoid((0.98, 0.13 * math.cos(a), 0.13 * math.sin(a)), (0.075, 0.045, 0.045), None, '#b8854e', n=14, tag=tag + 'a'))
    return [move(shine(x, 0.35, 14, '#ffffff') if x['tag'] == tag else x, R, t, s) for x in m]


def bud(R, t, L, tag, seed=0):
    """Closed corolla: a purple club above its calyx. The smallest are all calyx."""
    g = smooth(0.25, 1.1, L); r = 0.066 + 0.062 * g; body = lathe([(0, 0.0), (0.02, r * 0.75), (L * 0.35, r * 0.85), (L * 0.72, r * 1.15), (L * 0.90, r * 1.08), (L * 0.98, r * 0.55), (L, 0)], 40, 28, lambda U, V, P: mix(mix('#cdbcd8', mix('#8f74bd', '#8d8a55', 0.75 * (1 - g)), smooth(0.35, 0.85, U)), '#efe6f2', 0.35 * np.exp(-((V * 5 % 1 - 0.5) / 0.12) ** 2) * smooth(0.5, 0.8, U)), tag=tag, gloss=0.2)
    k = min(1.0, 0.45 + 0.55 * g); return [move(m, R, t) for m in [body] + sepals('calyx' + tag, False, 0.95 * k, -0.03, seed, (14, 6), r * 0.8, 0.03)]


# ---------------------------------------------------------------- inflorescence

def cyme(p0, az, turn, length, z0, name, flowers, buds, cut, seed=0, lift=0.25, late=()):
    """Scorpioid cyme. The axis winds tighter toward its tip; flowers stand on its outer side in two ranks, open ones first.
    flowers = [(place 0..1, lean toward the tip in degrees, height angle, size, roll, cut in section)]; buds = (first place, count, longest)."""
    n = 300; s = np.linspace(0, 1, n); th = np.radians(az) + turn * (2.1 * s + 3.7 * s ** 3.0); ds = length / n; x = p0[0] + np.cumsum(np.cos(th)) * ds; y = p0[1] + np.cumsum(np.sin(th)) * ds; z = z0 + lift * np.sin(s * math.pi * 0.75); P = np.stack([x, y, z], -1); T = np.stack([np.cos(th), np.sin(th), 0 * th], -1); O = np.stack([np.sin(th), -np.cos(th), 0 * th], -1) * np.sign(turn)
    out = [tube(P[::12], lambda q: 0.092 - 0.056 * q, 170, 14, lambda U, V, Q: mix('#87603f', '#8a9450', smooth(0.0, 0.55, U)) * (1 + 0.2 * noise(Q, 9))[..., None], 'axis' + name)]; rng = np.random.default_rng(seed)
    for k, (q, lean, el, size, roll, c) in enumerate(flowers):
        i = int(q * (n - 1)); l, e = math.radians(lean), math.radians(el); d = (O[i] * math.cos(l) + T[i] * math.sin(l)) * math.cos(e) + np.array([0, 0, math.sin(e)]); b = P[i] + d * 0.20; out += flower(aim(d, roll=0 if c and cut else roll), b, size, f'{name}open{k}', bool(c and cut), seed + k * 1.7, tint=0.12 * math.sin(k * 2.3 + seed)); out.append(tube([P[i], P[i] + d * 0.10, b], 0.045, 14, 9, '#8d9a4e', 'axis' + name))
    for k, (q, lean, L) in enumerate(late): i = int(q * (n - 1)); l = math.radians(lean); d = O[i] * math.cos(l) + T[i] * math.sin(l) + np.array([0, 0, -0.06]); out += bud(aim(d), P[i] + O[i] * 0.05 - (0, 0, 0.10), L, f'{name}late{k}', seed + 20 + k)
    q0, m, big = buds
    for k in range(m):
        w = k / max(m - 1, 1); q = lerp(q0, 0.985, w ** 0.85); i = int(q * (n - 1)); L = lerp(big, 0.20, w ** 0.62) * rng.uniform(0.93, 1.07); d = O[i] + T[i] * rng.uniform(0.15, 0.55) + np.array([0, 0, 0.62 if k % 2 else -0.02]); out += bud(aim(d), P[i] + O[i] * 0.05, L, f'{name}b{k}', seed + k)
    return out


def tuft(f, ring, n, big, name, seed=0):
    """A cyme that comes toward the reader, seen end on: open flowers around it, buds smaller toward the middle."""
    out = []; f = np.array(f, float); rng = np.random.default_rng(seed)
    for k, (az, el, size, roll) in enumerate(ring): d = polar(az, el); out += flower(aim(d, roll=roll), f + d * 0.26, size, f'{name}open{k}', False, seed + k * 1.7, tint=0.1 * (-1) ** k) + [tube([f - (0, 0, 0.35), f, f + d * 0.22], 0.05, 16, 9, '#8d9a4e', 'axis' + name)]
    for k in range(n): w = k / max(n - 1, 1); d = polar(200 + 137.5 * k, lerp(34, 84, w ** 0.7) + rng.uniform(-5, 5)); out += bud(aim(d, (0, 1, 0) if d[2] > 0.95 else (0, 0, 1)), f + d * lerp(0.14, 0.20, w), lerp(big, 0.26, w ** 0.75) * rng.uniform(0.93, 1.07), f'{name}b{k}', seed + k)
    return out


def cluster(cut):
    out = cyme((0.02, 3.42), 116, 1, 3.45, 0.90, 'L', [(0.22, 6, 8, 1.0, 20, 0), (0.37, -2, 27, 1.02, 40, 0), (0.52, 2, 5, 1.08, 0, 1)], (0.63, 10, 1.0), cut, 3, late=[(0.445, 6, 1.0)])
    out += cyme((0.10, 3.60), 50, -1, 2.85, 0.94, 'R', [(0.13, -5, 17, 0.95, 10, 0), (0.33, -2, 7, 1.08, 0, 1), (0.50, 0, 26, 1.0, 25, 0)], (0.62, 9, 1.08), cut, 8, late=[(0.42, -4, 1.02)])
    return out + tuft((0.07, 3.56, 1.06), [(226, 24, 1.0, 15), (318, 30, 1.02, 40)], 9, 0.82, 'C', 5)


# ---------------------------------------------------------------- shoot

STEM = PchipInterpolator([-6.75, -5.0, -2.6, -0.2, 2.0, 3.75], np.array([(-0.78, 0.20), (-0.52, 0.42), (-0.20, 0.66), (-0.06, 0.78), (-0.02, 0.82), (0.08, 0.95)]))
NODES = [-4.15, -2.85, -1.85, -0.55, 0.15, 0.95, 1.95, 2.65]


def stem():
    y = np.linspace(-6.75, 3.75, 15); p = np.array([(STEM(k)[0], k, STEM(k)[1]) for k in y])
    def col(U, V, P): c = mix('#6e3a2a', '#8f5236', clamp(0.5 + 0.9 * fbm(P * [1, 0.35, 1], 3.0, 3))); return mix(c, '#87804a', smooth(0.62, 1.0, U) * 0.65)
    def r(t): h = lerp(-6.75, 3.75, t); return 0.185 - 0.09 * t + 0.022 * sum(np.exp(-((h - k) / 0.13) ** 2) for k in NODES)
    m = tube(p, r, 340, 40, col, 'stem', caps=False, gloss=0.5); T = p[1] - p[0]; T /= np.linalg.norm(T); n = -T + [0.25, 0, 1.0]; n /= np.linalg.norm(n); v = m['v'].reshape(340, 40, 3); h = (v - p[0]) @ n; v = v + np.where(h > 0, -h / T.dot(n), 0)[..., None] * T; m['v'] = v.reshape(-1, 3); ring = v[0]
    q = ring.mean(0); face = surface(lambda U, V: tuple(np.moveaxis(q + U[..., None] * (np.concatenate([ring, ring[:1]])[(V * 40).round().astype(int)] - q), -1, 0)), 14, 41, lambda U, V, P: ramp(U, [(0, '#b89a6a'), (0.16, '#a98455'), (0.2, '#ecdcb0'), (0.78, '#e3cf9c'), (0.86, '#93683f'), (1, '#6e3a2a')]), tag='wood')
    return [shine(m, 0.5, 22, '#f3e6d8', 4), face]


def foliage(cut):
    out = []
    def put(y, az, L, W, tag, off, dz=0.0, tilt=3, roll=0, petiole=0.30, **k):
        """Leaf on a short petiole that leaves the stem at height y; az = direction at the base."""
        x0, z0 = STEM(y); sd = 1 if math.cos(math.radians(az)) > 0 else -1; a = np.array([x0 + sd * off, y, z0 + dz]); d = polar(az, 6); b = a + d * petiole; mid = a + (d * 0.45 + [0, 0.10, 0]) * petiole
        out.append(tube([a - d * 0.10, mid, b, b + d * 0.35], lambda t: 0.078 - 0.030 * t, 40, 12, lambda U, V, P: mix('#7d4a30', '#93a257', smooth(0.05, 0.5, U)), 'stem', gloss=0.4))
        out.append(ellipsoid(a + np.array([sd * 0.045, 0.13, 0.05]), (0.10, 0.052, 0.052), aim((sd * 0.35, 1, 0.1)), '#8d8a4c', n=20, tag='bud' + tag))
        out.extend(leaf(L, W, rot(0, 0, az) @ rot(0, -tilt, 0) @ rot(roll, 0, 0), b, tag, **k))
    put(-4.15, 168, 4.8, 1.06, 'leaf0', 0.08, -0.04, -3, 13, bend=22, rise=0.22, droop=0.24, seed=1, teeth=20, nu=360, nv=88, tone=0.1, wet=24)
    put(-2.85, 54, 6.3, 1.26, 'leaf1', 0.08, -0.02, -1, -14, bend=-36, rise=0.30, droop=0.44, seed=2.7, teeth=25, nu=420, nv=92, tone=-0.1)
    put(-1.85, 128, 6.0, 1.22, 'leaf2', 0.08, -0.03, -3, 5, bend=40, rise=0.30, droop=0.46, seed=4.4, teeth=24, nu=410, nv=92, tone=0.1, wet=15)
    put(0.15, 54, 5.8, 1.18, 'leaf3', 0.07, -0.02, -1, -15, bend=-42, rise=0.30, droop=0.48, seed=6.1, teeth=24, nu=410, nv=92, tone=-0.05)
    put(0.95, 130, 5.3, 1.08, 'leaf4', 0.07, -0.04, -4, 4, bend=46, rise=0.26, droop=0.46, seed=7.8, teeth=22, nu=380, nv=88, tone=0.1, wet=20)
    put(-0.55, -118, 6.9, 1.42, 'front', 0.05, 0.16, -1, 0, bend=-10, rise=0.24, droop=0.50, seed=5, teeth=26, fold=(3.05, 20, 0.15, 178) if cut else None, nu=540, nv=130)
    return out


def specimen(cut): return [*stem(), *foliage(cut), *cluster(cut), *flower(aim(polar(24, 19)), (1.42, -5.55, 0.58), 2.6, 'large', cut, 2.0, True)], FRAME
def whole(): return specimen(False)
def section(): return specimen(True)
