"""Daucus carota subsp. sativus (Hoffm.) Arcang., black (purple) carrot. One root with its leafy crown and two cross-cut slices.
Section: the root cut lengthwise through its axis: purple phloem, pale cambium line, violet to yellow-orange core, fine rays."""
from atelier import *
from scipy.interpolate import PchipInterpolator, CubicSpline
FRAME = (0.05, 0.0, 19.9, 1.16)

# ---------------------------------------------------------------- the root
# Axis along local X: crown at 0, tail at 18. The cut plane is local z = 0.
PROF = np.array([(-0.16, 0), (-0.13, 0.42), (-0.02, 0.92), (0.22, 1.40), (0.62, 1.76), (1.25, 1.97), (2.3, 2.02), (4.2, 1.88), (6.6, 1.62), (9.0, 1.31), (11.4, 0.98), (13.4, 0.69), (15.0, 0.44), (16.3, 0.25), (17.3, 0.13), (18.1, 0.06), (18.3, 0)])
_s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(PROF, axis=0).T))]); _s /= _s[-1]
FX, FR = PchipInterpolator(_s, PROF[:, 0]), PchipInterpolator(_s, PROF[:, 1])
ROLL = math.radians(11)
R0, T0 = rot(0, 0, 231) @ rot(0, 6.8, 0) @ rot(math.degrees(ROLL), 0, 0), np.array([3.15, 4.15, 2.30])   # tipped so shoulder and tail rest on the paper, rolled a little toward the light


def bow(x): return 0.30 * np.sin(x * 0.36 + 0.2) + 0.13 * np.sin(x * 0.95 + 1.0) * smooth(7, 15, x) - 0.020 * np.maximum(x - 12, 0) ** 2 + 0.05 * np.sin(x * 2.3) * smooth(13, 17, x)


def scars():
    rng = np.random.default_rng(23); n = 104; x = 0.9 + 15.6 * rng.random(n) ** 0.92; row = rng.integers(0, 4, n) * TAU / 4 + 0.5; a = np.where(rng.random(n) < 0.45, row + rng.normal(size=n) * 0.18, rng.random(n) * TAU)
    big = np.stack([x, a % TAU, 0.16 + 0.62 * rng.random(n) ** 1.7, 0.028 + 0.022 * rng.random(n), 0.55 + 0.45 * rng.random(n)], -1); n = 130
    return np.concatenate([big, np.stack([0.7 + 16 * rng.random(n) ** 0.95, rng.random(n) * TAU, 0.10 + 0.24 * rng.random(n), 0.019 + 0.010 * rng.random(n), 0.35 + 0.35 * rng.random(n)], -1)])


SCARS = scars()


def scar_field(x, a, r):
    """Groove and lip of the transverse scars left by lateral roots."""
    g, lip = np.zeros(np.broadcast(x, a).shape), np.zeros(np.broadcast(x, a).shape)
    for xi, ai, wid, th, k in SCARS:
        d = (a - ai + math.pi) % TAU - math.pi; arc = d * np.maximum(r, 0.3); dx = x - xi - 0.05 * np.sin(arc * 5 + xi * 7) - 0.10 * arc ** 2; e = np.exp(-(arc / (wid * 0.9)) ** 4); g = np.maximum(g, k * e * np.exp(-(dx / th) ** 2)); lip = np.maximum(lip, k * e * np.exp(-((dx - 2.3 * th) / (1.3 * th)) ** 2))
    return g, lip


def skin(x, a, r, sf=None):
    Q = np.stack([x * np.ones_like(a), r * np.cos(a), r * np.sin(a)], -1); g, lip = scar_field(x, a, r) if sf is None else sf; ring = noise(np.stack([x * 5.5, 1.1 * np.cos(a), 1.1 * np.sin(a)], -1), 1.0, 2)
    waist = noise(np.stack([x * 1.15, 0.5 * np.cos(a), 0.5 * np.sin(a)], -1), 1.0, 11); return np.minimum(r, 1) * (0.085 * fbm(Q, 0.42, 3, 5) + 0.055 * waist + 0.018 * ring + 0.030 * np.cos(a * 4 + 0.6 + 0.25 * x)) - 0.062 * g + 0.034 * lip


def skin_color(x, a, r, P, sf):
    g, lip = sf; m = fbm(P, 0.55, 4, 9); st = noise(np.stack([x * 0.7, 5 * np.cos(a), 5 * np.sin(a)], -1), 1.0, 4)
    c = mix('#3c2340', '#5c344f', clamp(0.30 + 1.05 * m + 0.38 * st)); c = mix(c, '#321e37', clamp(0.60 * smooth(0.10, 0.75, noise(P, 1.5, 6))))
    c = mix(c, '#6d5a3c', 0.75 * smooth(0.95, 0.0, x) * clamp(0.75 + 0.8 * m)); c = mix(c, '#7b5348', 0.55 * smooth(14.5, 18, x)); c = mix(c, '#c39c8d', 0.80 * lip); return mix(c, '#2a1825', 0.80 * g)


def ends(x): return smooth(-0.16, 0.5, x) * smooth(18.3, 17.2, x)


def root(cut=False, nu=620, nv=420):
    def fn(U, V):
        a = math.pi + V * math.pi if cut else V * TAU; x, r = FX(U), np.maximum(FR(U), 0); fn.x, fn.a, fn.r, fn.sf = x, a, r, scar_field(x, a, r); q = np.maximum(r + skin(x, a, r, fn.sf) * ends(x), 0); return x, q * np.cos(a) + bow(x), q * np.sin(a)
    return surface(fn, nu, nv // 2 if cut else nv, lambda U, V, P: skin_color(fn.x, fn.a, fn.r, P, fn.sf), close_v=not cut, tag='root', gloss=0.02)


# ---------------------------------------------------------------- leaves


def frond(L, W, pairs, seed):
    """Every segment of a carrot leaf as (x, y, cos, sin, length, half width). The leaf lies along +X.
    Stalked pinnae stand in opposite pairs; each is cut feather-fashion into narrow pointed lobes that lean toward its tip, the long ones with a side tooth."""
    rng = np.random.default_rng(seed); S = []; U = lambda a: np.array([math.cos(a), math.sin(a)]); J = lambda k: k * rng.normal()
    def seg(p, a, l, w): S.append((p[0], p[1], math.cos(a), math.sin(a), l, w)); return p + l * U(a)
    def lobe(p, a, l, side, tooth=0):
        seg(p, a, l, 0.050 + 0.042 * min(l, 1.0))
        for f, s, k in ((0.36, side, 0.46), (0.52, -side, 0.36))[:tooth]: seg(p + l * f * U(a), a + s * math.radians(40 + J(3)), l * k, 0.054)
    def pinna(p, a, l1, side, reach, pitch=0.42):
        bare = 0.10 + 0.13 * l1; n = max(1, int(round((l1 - bare) / pitch - 0.9))); step = (l1 - bare) / (n + 0.95); p = seg(p, a, bare, -0.034)
        for j in range(n):
            f = j / n; l2 = reach * (1 - f) ** 0.60 * (0.94 + 0.12 * rng.random()) + 0.15; q = seg(p, a, step, -0.030)
            for s2 in (-1, 1): lobe(p + step * (0.10 if s2 == -side else 0.42) * U(a), a + s2 * math.radians(47 - 8 * f + J(2.5)), l2, s2, (l2 > 0.52) + (l2 > 0.64))
            p = q; a -= side * math.radians(4.5 + J(1.5))
        lobe(p, a, step * 0.75 + 0.20, side)
    seg(np.array([-0.3, 0.0]), 0, L * 0.86, -0.045); x = 0.02 * L
    for i in range(pairs):
        u = i / pairs; gap = L * 0.80 / pairs * (1.18 - 0.46 * u); x += gap * (0.40 if i == 0 else 1.0)
        for s in (-1, 1): pinna(np.array([min(x + 0.12 * gap * (s > 0), L * 0.86), 0.0]), s * math.radians(62 - 20 * u + J(2.5)), W / 2 * (1 - 0.80 * u) ** 0.85 * (0.94 + 0.12 * rng.random()), s, 0.50 * gap)
    pinna(np.array([L * 0.80, 0.0]), 0.0, L * 0.20, 1, 0.34, 0.40); return np.array(S)


def lamina(S, h, tag, tint, seed=0, pad=0.25, **mat):
    """Cut a blade from a fine grid along the outline of all segments, so the lobes merge without inner lines."""
    ends_ = S[:, :2] + S[:, 2:4] * S[:, 4:5]; lo = np.minimum(S[:, :2], ends_).min(0) - pad; hi = np.maximum(S[:, :2], ends_).max(0) + pad; xs, ys = np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h); X, Y = np.meshgrid(xs, ys, indexing='ij'); D = np.full(X.shape, 9.0); M = np.zeros(X.shape); T = np.zeros(X.shape)
    for x0, y0, c, s, l, w in S:
        thin = w < 0; w = abs(w); r = l + 0.3; i0, i1 = np.searchsorted(xs, [min(x0, x0 + c * l) - 0.28, max(x0, x0 + c * l) + 0.28]); j0, j1 = np.searchsorted(ys, [min(y0, y0 + s * l) - 0.28, max(y0, y0 + s * l) + 0.28]); u, v = X[i0:i1, j0:j1] - x0, Y[i0:i1, j0:j1] - y0; t = (u * c + v * s) / l; e = -u * s + v * c; tc = clamp(t); prof = np.ones_like(t) if thin else np.where(tc < 0.40, 0.42 + 0.58 * np.sin(tc / 0.40 * math.pi / 2), clamp((1 - tc) / 0.60) ** 0.90) + 0.02
        d = np.hypot(e, (t - tc) * l) - w * prof; sub = D[i0:i1, j0:j1]; k = 0.022; m = np.clip(0.5 + 0.5 * (sub - d) / k, 0, 1); near = d < sub; M[i0:i1, j0:j1] = np.where(near, np.abs(e) / (w * prof + 0.02), M[i0:i1, j0:j1]); T[i0:i1, j0:j1] = np.where(near, tc * (not thin), T[i0:i1, j0:j1]); D[i0:i1, j0:j1] = sub * (1 - m) + d * m - k * m * (1 - m)
    gx, gy = np.gradient(D, h); g2 = np.maximum(gx ** 2 + gy ** 2, 0.25); st = np.where(D > 0, np.minimum(D, 1.6 * h) / g2, 0); X, Y = X - gx * st, Y - gy * st; ins = D < 0; q = ins[:-1, :-1] | ins[1:, :-1] | ins[1:, 1:] | ins[:-1, 1:]; idx = np.arange(D.size).reshape(D.shape); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[q]
    use, inv = np.unique(F, return_inverse=True); x, y, m, t = X.ravel()[use], Y.ravel()[use], np.minimum(M.ravel()[use], 1.2), T.ravel()[use]; P = np.stack([x, y, 0 * x], -1); z = 0.026 * (1 - m ** 2) - 0.016 * np.exp(-(m / 0.22) ** 2) + 0.16 * noise(P, 0.55, seed)
    return dict(v=np.stack([x, y, z], -1), f=inv.reshape(F.shape), c=tint(P, m, t), tag=tag, **mat)


def along(m, path, roll=0.0, twist=0.0, k=240):
    """Lay a flat blade (length along +X) onto a space curve given by plate points. roll tips it about its midrib, in degrees."""
    p = np.array(path, float); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); cs = CubicSpline(q, p); t = np.linspace(0, q[-1], k); C = cs(t); T = np.gradient(C, t, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross([0, 0, 1.0], T); N /= np.linalg.norm(N, axis=1, keepdims=True); B = np.cross(T, N); a = np.radians(roll + twist * t / q[-1])[:, None]; N, B = N * np.cos(a) + B * np.sin(a), B * np.cos(a) - N * np.sin(a)
    x = m['v'][:, 0]; I = lambda A: np.stack([np.interp(x, t, A[:, j]) for j in range(3)], -1); over = (x - np.clip(x, 0, q[-1]))[:, None]; m = dict(m); m['v'] = I(C) + over * I(T) + m['v'][:, 1:2] * I(N) + m['v'][:, 2:3] * I(B); return m


def leaf(k, stalk, blade_len, width, pairs, roll=0, twist=0, seed=0, green='#5f8f40'):
    """A stalk from the crown and the divided blade that continues it. stalk = plate points of the whole midrib, crown to tip."""
    p = np.array(stalk, float); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); L = q[-1]; cs = CubicSpline(q, p); start = L - blade_len; pts = cs(np.linspace(start, L, 14))
    def tint(P, m, t): c = mix(green, '#9cbb62', clamp(0.15 + 0.55 * t + 0.5 * fbm(P, 1.1, 3, seed))); return mix(c, '#c3d58c', 0.60 * np.exp(-(m / 0.20) ** 2)) * (1 - 0.10 * m[:, None])
    b = along(lamina(frond(blade_len, width, pairs, seed), 0.022, f'leaf{k}', tint, seed, gloss=0.2), pts, roll, twist)
    def green_stalk(U, V, P): u = U * L; return mix(mix('#6f3a55', '#8ba455', smooth(0.2, 2.4, u + 0.35 * noise(P, 2.0, k))), '#a9bf74', 0.35 * (np.cos(V * TAU * 5) > 0.5))
    r = lambda t: (0.150 * (1 - smooth(0.0, 0.62, t)) + 0.040) * (1 + 0.55 * np.exp(-t * L / 0.35)) * (1 - 0.72 * smooth(0.55, 1, t)); st = tube(cs(np.linspace(0, L, 26)), r, 260, 20, green_stalk, f'leaf{k}', gloss=0.3); return [st, b]


def crown(front=True):
    """Leaves in plate coordinates. The crown sits at C, the axis points up and to the right."""
    C = T0 + R0 @ np.array([0.10, 0.16, 0]); ax = -(R0 @ np.array([1.0, 0, 0])); sd = np.array([-ax[1], ax[0], 0]); at = lambda f, s, z: C + ax * f + sd * s + np.array([0, 0, z]); out = []
    G = ['#6d9c49', '#649345', '#75a550']
    L = [  # plate points (forward, side, height), blade length, width, pairs, roll, twist, seed
        ([at(-0.10, 0.62, -0.35), at(0.9, 0.98, -0.45), at(1.9, 1.85, -0.80), at(3.0, 3.35, -1.15), at(3.8, 5.25, -1.45)], 5.0, 4.7, 4, -12, 8, 3),
        ([at(-0.10, -0.66, -0.35), at(0.9, -1.05, -0.45), at(1.8, -2.00, -0.80), at(2.3, -3.45, -1.20), at(2.1, -5.35, -1.50)], 4.9, 4.4, 4, 14, -8, 8),
        ([at(-0.05, 0.12, -0.55), at(1.2, 0.20, -0.45), at(2.7, 0.10, -0.55), at(4.6, -0.25, -0.85), at(7.0, -0.80, -1.15)], 5.7, 5.0, 5, 6, 10, 5),
    ]
    for k, (pts, bl, w, n, roll, tw, seed) in enumerate(L): out += leaf(k, pts, bl, w, n, roll, tw, seed, G[k])
    for j, (s0, s1, f1) in enumerate([(0.36, 0.74, 2.1), (-0.32, -0.44, 2.7), (0.02, 0.12, 1.5)]):   # trimmed stalks, centred on the cut plane
        pts = [(0.30, 0.16 - s0, -0.02), (-0.40, 0.16 - 0.62 * s0 - 0.38 * s1, 0.0), (0.10 - f1, 0.16 - s1, 0.0)]; st = tube(pts, lambda t: (0.17 - 0.045 * t + 0.09 * np.exp(-t * 8)) * (t < 0.995), 90, 44, lambda U, V, P: mix(mix(mix('#6f3a55', '#8fa85a', smooth(0.1, 0.75, U)), '#b9c983', 0.35 * (np.cos(V * TAU * 6) > 0.4)), '#e2e6b8', 0.9 * smooth(0.975, 0.99, U)), f'stub{j}', False, gloss=0.3); st = move(st, R0, T0); out.append(st if front else halve(st))
    return out


# ---------------------------------------------------------------- cut surfaces


def ring_color(rho, a, x, y, seed=0):
    """Transverse section: periderm, purple phloem with rays, pale cambium, violet to orange xylem."""
    P = np.stack([x, y, 0 * x + seed], -1); wob = 0.030 * noise(np.stack([2.2 * np.cos(a), 2.2 * np.sin(a), 0 * a + seed], -1), 1.0, 3) + 0.012 * np.sin(a * 7 + seed); q = (rho + wob) * 0.90 + 0.10 * rho ** 3; nray = 30; ph = a / TAU * nray + 0.8 * noise(np.stack([np.cos(a) * 3, np.sin(a) * 3, rho * 1.5], -1), 1.0, 5); ray = np.exp(-((ph - np.round(ph)) / 0.20) ** 2); amp = 0.45 + 0.55 * _perm_rand(np.round(ph) % nray)
    core = ramp(clamp(q / 0.46), [(0, '#f0b95a'), (0.35, '#e29b45'), (0.62, '#b9664f'), (0.85, '#8d4a78'), (1, '#83437a')]); core = mix(core, '#6d2f63', clamp(ray * amp * smooth(0.10, 0.34, q) * 0.75)); core = mix(core, '#f6d08a', 0.35 * clamp(np.exp(-(((ph + 0.5) - np.round(ph + 0.5)) / 0.12) ** 2) * smooth(0.12, 0.25, q) * smooth(0.46, 0.36, q)))
    bark = ramp(clamp((q - 0.46) / 0.54), [(0, '#7a3f77'), (0.22, '#572655'), (0.72, '#471d46'), (0.93, '#5c2b57'), (1, '#3b1f38')]); bark = mix(bark, '#c08fbe', clamp(ray * amp * 0.80 * smooth(0.97, 0.78, q)))
    c = mix(core, bark, smooth(0.445, 0.475, q)); c = mix(c, '#edd0d6', 0.95 * np.exp(-((q - 0.462) / 0.017) ** 2)); return c * (1 + 0.10 * fbm(P, 2.4, 3))[..., None], ray * amp, q


def _perm_rand(i): return np.random.default_rng(41).random(4096)[np.asarray(i).astype(int) % 4096]


def slice_(center, radius, thick, R, k):
    """A cross-cut disc: flat face, bevel-free edge of skin, and slightly raised core."""
    rim = lambda a: radius * (1 + 0.016 * np.cos(a * 2 + k) + 0.010 * np.sin(a * 5 + 2 * k) + 0.012 * noise(np.stack([np.cos(a) * 2, np.sin(a) * 2, 0 * a + k], -1), 1.0, 7)); store = {}
    def hf(x, y, rho, a): c, ray, q = ring_color(rho, a, x, y, k); store['c'] = c; return thick + 0.030 * smooth(0.49, 0.42, q) - 0.045 * np.exp(-((q - 0.462) / 0.022) ** 2) + 0.052 * ray * rho * smooth(0.06, 0.3, q) * smooth(1.0, 0.86, q) - 0.05 * smooth(0.94, 1.0, rho) ** 2
    top = section_disc(rim, hf, lambda x, y, rho, a: store['c'], 150, 620, tag=f'slice{k}', gloss=0.2)
    def side(U, V): a = V * TAU; r = rim(a) * (1 + 0.012 * np.sin(U * math.pi)) + 0.010 * noise(np.stack([4 * np.cos(a), 4 * np.sin(a), U * 3], -1), 1.0, k); z = thick * (1 - U) - 0.05 * (1 - U); return r * np.cos(a), r * np.sin(a), z
    edge = surface(side, 26, 520, lambda U, V, P: mix('#4b2744', '#74405f', clamp(0.4 + fbm(P, 1.6, 3, k))), close_v=True, tag=f'rim{k}', gloss=0.35); return [move(m, R, center) for m in (top, edge)]


def lean(toward, deg): return rot(0, 0, toward) @ rot(0, -deg, 0) @ rot(0, 0, -toward)


def slices(): return slice_((6.05, -7.35, 0.38), 1.74, 0.56, lean(-45, 12.5), 2) + slice_((3.75, -5.55, 0.48), 1.88, 0.60, lean(-38, 14.5), 1)


def cut_edges():
    """Half width of the cut face on each side of the axis. It is the skin where the knife meets it, or, since the face is rolled to the light,
    the outline of the half that was lifted off if that stands wider on the plate. So whole and section share one outline."""
    x = np.linspace(PROF[0, 0], PROF[-1, 0], 2400); u = np.linspace(0, 1, 6000); r = np.maximum(FR(np.interp(x, FX(u), u)), 0); d = 0 * x; out = [x]
    for sg in (-1, 1):
        a = lambda b: np.where(sg < 0, math.pi - b, b); R = lambda b: np.maximum(r + skin(x, a(b), r) * ends(x), 0); b = 0 * x
        for _ in range(3): b = np.arcsin(np.clip(-d / np.maximum(R(b), 1e-6), -1, 1))
        w = R(b) * np.cos(b)
        for e in np.linspace(0.05, 0.60, 12): z = d + R(b + e) * np.sin(b + e); w = np.maximum(w, np.where(z > 0, R(b + e) * np.cos(b + e) - sg * z * math.tan(ROLL), 0))
        out.append(w)
    return out


def cut_root():
    """Lengthwise face. k runs from skin to skin, x along the axis."""
    xe, w0, w1 = cut_edges()
    rng = np.random.default_rng(5); n = 118; rx = np.sort(0.8 + 15.4 * rng.random(n)); rs = np.where(rng.random(n) < 0.5, -1, 1); rl = 0.22 + 0.78 * rng.random(n) ** 1.6; rt = 0.18 + 0.25 * rng.random(n); rw = 0.018 + 0.014 * rng.random(n)
    def fn(U, V):
        k = V * 2 - 1; x = FX(U); rr = np.where(k < 0, np.interp(x, xe, w0), np.interp(x, xe, w1)); y = k * rr; rho = np.abs(k); P = np.stack([x, y, 0 * x], -1)
        half = 0.42 + 0.10 * smooth(1.8, 0, x) - 0.06 * smooth(9, 17, x) + 0.022 * noise(np.stack([x * 0.9, np.sign(k) * 3, 0 * x], -1), 1.0, 2); q = rho / half * 0.46; q = np.where(q > 0.46, 0.46 + (rho - half) / (1 - half) * 0.54, q)
        ray = np.zeros(x.shape)
        for i in range(n): ray = np.maximum(ray, rl[i] * np.exp(-((x - rx[i] + (rho * rr - 0.25 * rr) * rt[i] - 0.03 * np.sin(y * 9 + i)) / rw[i]) ** 2) * (np.sign(k) == rs[i]) * smooth(0.16, 0.42, q) * smooth(1.0, 0.86, q))
        fib = noise(np.stack([x * 0.42, y * 9, 0 * x], -1), 1.0, 6); fib2 = noise(np.stack([x * 0.7, y * 17, 0 * x], -1), 1.0, 8); fn.q, fn.ray, fn.fib, fn.fib2, fn.x, fn.rho = q, ray, fib, fib2, x, rho; inner = smooth(0.47, 0.40, q) * smooth(17.6, 13, x)
        z = 0.035 * smooth(0.49, 0.42, q) - 0.055 * np.exp(-((q - 0.46) / 0.020) ** 2) * smooth(17.6, 15, x) + 0.026 * ray + (0.012 + 0.030 * inner) * fib + (0.006 + 0.012 * inner) * fib2 - 0.05 * smooth(0.95, 1, rho) ** 2; return x, y + bow(x), z
    def col(U, V, P):
        q, ray, fib, fib2, x = fn.q, fn.ray, fn.fib, fn.fib2, fn.x; core = ramp(clamp(q / 0.46 + 0.30 * fib * smooth(0.04, 0.25, q)), [(0, '#f2bd5e'), (0.36, '#e59f48'), (0.60, '#c0704f'), (0.84, '#8f4b79'), (1, '#7d3d74')]); core = mix(core, '#8d4a78', 0.65 * smooth(11, 17, x)); core = mix(core, '#74335f', 0.62 * smooth(0.28, 0.70, fib2) * smooth(0.05, 0.26, q)); core = mix(core, '#f8dd9c', 0.55 * np.exp(-(q / 0.022) ** 2) * smooth(15, 9, x))
        bark = ramp(clamp((q - 0.46) / 0.54), [(0, '#73366e'), (0.20, '#51234f'), (0.70, '#421a42'), (0.92, '#592956'), (1, '#371c35')]); bark = mix(bark, '#74406f', 0.38 * smooth(0.1, 0.7, fib)); c = mix(core, bark, smooth(0.445, 0.475, q)); c = mix(c, '#c793c0', clamp(ray * 0.78)); c = mix(c, '#efd3d6', 0.92 * np.exp(-((q - 0.46) / 0.016) ** 2) * smooth(17.4, 14, x))
        c = mix(c, '#dcd08d', 0.80 * smooth(0.95, 0.10, x + 0.9 * fn.rho ** 2)); c = mix(c, '#8a4a72', 0.50 * smooth(0.45, 0.85, fn.rho) * smooth(0.7, 0.0, x)); return c * (1 + 0.10 * fbm(P, 1.6, 3))[..., None]
    return surface(fn, 860, 320, col, tag='cut', gloss=0.2)


def halve(m, pith='#e9ecbd', rind='#86a052'):
    """Slice a leaf stalk along the root's own cut plane: green rind, pale pith, a few vascular strands."""
    m = dict(m); v = (m['v'] - T0) @ R0; z = np.maximum(v[:, 2], 0); hit = smooth(0.0, 0.02, z)[:, None]; bundle = np.exp(-((z - 0.075) / 0.014) ** 2) + 0.7 * np.exp(-((z - 0.125) / 0.010) ** 2); st = noise(np.stack([v[:, 0] * 0.9, v[:, 1] * 20, 0 * z], -1), 1.0, 4)
    face = mix(mix(rind, pith, smooth(0.015, 0.075, z)), '#9fb268', clamp(0.75 * bundle + 0.3 * smooth(0.2, 0.7, st))); face = mix(face, '#c9a4a8', 0.45 * smooth(0.6, -0.1, -v[:, 0])); m['c'] = np.array(m['c']) * (1 - hit) + face * hit; v[:, 2] = np.where(v[:, 2] > 0, 0.018 * st - 0.02 * bundle, v[:, 2]); m['v'] = v @ R0.T + T0; return m


def hairs():
    """Fine lateral roots that survived the washing: they leave the flank, bend with the soil and thin to a thread on the paper."""
    out = []; back = R0 @ np.array([1.0, 0, 0]); sd = R0 @ np.array([0, 1.0, 0]); rng = np.random.default_rng(8)
    def thread(p, h, L, bend, r0, tag, k=8):
        """A wire from p along heading h (radians in the plate), turned through `bend` by its end, with a slight waver."""
        pts = [np.array(p, float)]
        for j in range(k): f = (j + 0.5) / k; a = h + bend * f ** 1.3 + 0.13 * rng.normal(); q = pts[-1] + L / k * np.array([math.cos(a), math.sin(a), 0]); q[2] = lerp(p[2], 0.04, float(smooth(0, 0.6, (j + 1) / k))); pts.append(q)
        out.append(tube(pts, lambda t: r0 * (1 - t) ** 1.3 + 0.009, 170, 12, '#9c6e63', tag)); return pts
    for k, (x, side, L, lean_, bend, r0) in enumerate([(5.4, 1, 0.9, 62, -0.7, 0.026), (8.1, -1, 1.5, 58, 0.8, 0.032), (10.7, 1, 1.6, 46, 0.9, 0.032), (12.2, -1, 2.2, 52, -0.5, 0.036), (13.6, 1, 2.4, 30, -0.8, 0.036), (14.9, -1, 1.5, 50, 0.7, 0.028), (16.0, 1, 1.2, 22, 0.6, 0.026)]):
        r = float(np.interp(x, PROF[:, 0], PROF[:, 1])); p0 = R0 @ np.array([x, side * r * 0.93 + float(bow(x)), -0.30 * r]) + T0; t = math.radians(lean_); d = back * math.cos(t) + sd * side * math.sin(t); h = math.atan2(d[1], d[0]); pts = thread(p0, h, L, bend, r0, f'hair{k}')
        if L > 2: thread(pts[5], h + 0.4 * bend - 0.65 * np.sign(bend), 0.26 * L, 0.4 * bend, 0.012, f'hair{k}', 4)
    return out


def whole(): return crown() + [move(root(), R0, T0)] + hairs() + slices(), FRAME
def section(): return crown(False) + [move(root(True), R0, T0), move(cut_root(), R0, T0)] + hairs() + slices(), FRAME
