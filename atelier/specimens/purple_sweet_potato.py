"""Ipomoea batatas (L.) Lam., purple-fleshed sweet potato. One spindle root still on its vine with a heart-shaped leaf, and two cut slices.
Section: the root cut lengthwise; its thin ends dip under the knife and stay whole."""
from atelier import *
from scipy.interpolate import PchipInterpolator, CubicSpline
FRAME = (0.40, -0.67, 19.0, 1.17)

# ---------------------------------------------------------------- the root
# Axis along local X: the thin stalk leaves the vine at -1.3, the neck is at 0, the tail at 16.4. The cut plane is local z = 0.
PROF = np.array([(-1.3, 0.150), (-0.6, 0.155), (0, 0.175), (0.6, 0.21), (1.2, 0.33), (1.9, 0.72), (2.8, 1.42), (3.9, 2.08), (5.4, 2.58), (7.2, 2.74), (8.9, 2.60), (10.5, 2.14), (11.9, 1.50), (13.0, 0.92), (14.0, 0.48), (15.0, 0.24), (16.0, 0.11), (16.5, 0.0)])
_s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(PROF, axis=0).T))]); _s /= _s[-1]
FX, FR = PchipInterpolator(_s, PROF[:, 0]), PchipInterpolator(_s, PROF[:, 1])
ROLL = math.radians(11)
R0, T0 = rot(0, 0, 208) @ rot(0, 1.5, 0) @ rot(math.degrees(ROLL), 0, 0), np.array([7.25, 3.15, 1.75])   # bedded low so its shadow stays short


def bow(x): return 0.62 * np.sin((x - 0.5) * math.pi / 15.5) - 0.10 * np.sin(x * 0.75) - 0.045 * np.maximum(x - 12.5, 0) ** 2
def dip(x):
    """How far the axis sinks below the knife. It meets the skin slowly at both ends, so the cut face closes in a rounded tip."""
    return -0.45 * smooth(3.2, 1.5, x) - 0.33 * (np.clip(1.5 - x, 0, 1.5) / 1.5) ** 1.4 + 0.16 * np.minimum(x, 0) - 0.48 * smooth(12.0, 14.0, x) - 0.80 * (np.clip(x - 13.6, 0, 3) / 2.9) ** 1.3


def eyes():
    rng = np.random.default_rng(31); E = []
    for row in range(6):
        x = 2.4 + 1.4 * rng.random()
        while x < 13.6: E.append((x, (row * TAU / 6 + 0.35 + 0.22 * rng.normal()) % TAU, 0.26 + 0.20 * rng.random(), 0.095 + 0.040 * rng.random(), 0.65 + 0.35 * rng.random())); x += 1.5 + 1.5 * rng.random()
    return np.array(E)


EYES = eyes()
FLECK = np.stack([(lambda r: 1.8 + 12.4 * r)(np.random.default_rng(3).random(170)), np.random.default_rng(4).random(170) * TAU, 0.05 + 0.13 * np.random.default_rng(5).random(170)], -1)


def marks(x, a, r):
    """Dent and brow of each eye, plus short pale lenticels."""
    g, lip, fl = (np.zeros(np.broadcast(x, a).shape) for _ in range(3))
    for xi, ai, w, h, k in EYES:
        arc = ((a - ai + math.pi) % TAU - math.pi) * np.maximum(r, 0.3); dx = x - xi - 0.55 * arc ** 2; e = np.exp(-(arc / w) ** 4); g = np.maximum(g, k * e * np.exp(-(dx / h) ** 2)); lip = np.maximum(lip, k * np.exp(-(arc / (w * 1.15)) ** 4) * np.exp(-((dx + 2.0 * h) / (0.75 * h)) ** 2))
    for xi, ai, w in FLECK:
        arc = ((a - ai + math.pi) % TAU - math.pi) * np.maximum(r, 0.3); fl = np.maximum(fl, np.exp(-(arc / w) ** 4 - ((x - xi) / 0.026) ** 2))
    return g, lip, fl


def skin(x, a, r, mk=None):
    m = np.minimum(r, 1); Q = np.stack([x * np.ones_like(a), r * np.cos(a), r * np.sin(a)], -1); g, lip, fl = marks(x, a, r) if mk is None else mk; ph = 0.7 * noise(np.stack([x * 0.30, 0 * x, 0 * x], -1), 1.0, 4)
    waist = noise(np.stack([x * 0.62, 0.55 * np.cos(a), 0.55 * np.sin(a)], -1), 1.0, 13)
    return m * (0.24 * fbm(Q, 0.26, 3, 5) + 0.15 * waist + 0.085 * np.cos(5 * a + 0.9 + 0.16 * x + ph) + 0.040 * np.cos(9 * a - 0.12 * x) + 0.045 * noise(np.stack([x * 1.25, 0.8 * np.cos(a), 0.8 * np.sin(a)], -1), 1.0, 11) + 0.016 * noise(np.stack([x * 1.6, 9 * np.cos(a), 9 * np.sin(a)], -1), 1.0, 2)) - 0.150 * g + 0.075 * lip + 0.014 * fl


def skin_color(x, a, r, P, mk):
    g, lip, fl = mk; m = fbm(P, 0.42, 4, 9); st = noise(np.stack([x * 0.45, 4 * np.cos(a), 4 * np.sin(a)], -1), 1.0, 4)
    c = mix('#552141', '#7f3450', clamp(0.45 + 1.15 * m + 0.40 * st)); c = mix(c, '#43203f', clamp(0.80 * smooth(0.10, 0.80, noise(P, 0.9, 6)))); c = mix(c, '#a26a66', 0.50 * smooth(0.36, 0.76, fbm(P, 1.1, 4, 21)))
    c = mix(c, '#83604a', 0.85 * np.maximum(smooth(2.1, 0.2, x), smooth(13.2, 15.6, x))); c = mix(c, '#c89a8c', 0.72 * lip); c = mix(c, '#cfa495', 0.62 * fl); return mix(c, '#2e1526', 0.82 * g)


def ends(x): return smooth(0.6, 2.2, x) * smooth(16.0, 14.2, x)


def cut_edges():
    """For each side of the axis: the angle at which the knife leaves the skin, and the half width of the cut face. The width is that of the skin there or,
    since the face is rolled to the light, of the lifted half's outline if that stands wider on the plate. So whole and section share one outline."""
    x = np.linspace(PROF[0, 0], PROF[-1, 0], 2400); u = np.linspace(0, 1, 6000); r = np.maximum(FR(np.interp(x, FX(u), u)), 0); d = dip(x); out = [x]
    for sg in (-1, 1):
        a = lambda b: np.where(sg < 0, math.pi - b, b); R = lambda b: np.maximum(r + skin(x, a(b), r) * ends(x), 0); b = 0 * x
        for _ in range(3): b = np.arcsin(np.clip(-d / np.maximum(R(b), 1e-6), -1, 1))
        w = R(b) * np.cos(b)
        for e in np.linspace(0.05, 0.60, 12): z = d + R(b + e) * np.sin(b + e); w = np.maximum(w, np.where(z > 0, R(b + e) * np.cos(b + e) - sg * z * math.tan(ROLL), 0))
        out += [b, w]
    return out


def root(cut=False, nu=560, nv=440):
    """The skin. When cut, only the arc below the knife is kept; where the axis dips the whole circle survives."""
    xe, b0, _, b1, _ = cut_edges() if cut else [None] * 5
    def fn(U, V):
        x, r = FX(U), np.maximum(FR(U), 0); d = dip(x); a = lerp(math.pi - np.interp(x, xe, b0), TAU + np.interp(x, xe, b1), V) if cut else V * TAU; fn.mk = marks(x, a, r); fn.x, fn.a, fn.r = x, a, r; q = np.maximum(r + skin(x, a, r, fn.mk) * ends(x), 0); z = d + q * np.sin(a); return x, q * np.cos(a) + bow(x), (np.minimum(z, 0) if cut else z)
    m = surface(fn, nu, nv, lambda U, V, P: skin_color(fn.x, fn.a, fn.r, P, fn.mk), close_v=not cut, tag='root', gloss=0.16); return m


# ---------------------------------------------------------------- flesh


def flesh(q, streak, fleck, P):
    """Colour from depth. q = 0 at the heart, 1 at the skin; the cambium ring sits at 0.86."""
    c = ramp(clamp(q / 0.86), [(0, '#6f2d92'), (0.45, '#642588'), (0.85, '#561d78'), (1, '#481765')]); c = mix(c, '#43135c', 0.65 * clamp(-streak * 1.5)); c = mix(c, '#b182cc', 0.88 * smooth(0.14, 0.62, streak)); c = mix(c, '#e2cbe8', 0.60 * fleck)
    cort = ramp(clamp((q - 0.86) / 0.14), [(0, '#6c2f88'), (0.6, '#6f3080'), (0.86, '#652a60'), (1, '#4a1d38')]); c = mix(c, cort, smooth(0.85, 0.875, q)); c = mix(c, '#491560', 0.60 * np.exp(-((q - 0.842) / 0.016) ** 2)); c = mix(c, '#d3b2da', 0.55 * np.exp(-((q - 0.868) / 0.010) ** 2)); return c * (1 + 0.12 * fbm(P, 1.4, 3))[..., None]


def cut_root():
    """Lengthwise face. k runs from skin to skin, x along the axis."""
    xe, _, w0, _, w1 = cut_edges()
    def fn(U, V):
        k = V * 2 - 1; x = FX(U); w = np.where(k < 0, np.interp(x, xe, w0), np.interp(x, xe, w1)); y = k * w; rho = np.abs(k); P = np.stack([x, y, 0 * x], -1)
        depth = 0.40 / np.maximum(w, 0.45); q = np.where(rho < 1 - depth, rho / np.maximum(1 - depth, 1e-3) * 0.86, 0.86 + (rho - 1 + depth) / depth * 0.14)
        kk = k + 0.05 * noise(np.stack([x * 0.35, k * 1.5, 0 * x], -1), 1.0, 7); s1 = noise(np.stack([x * 0.26, kk * 7.5, 0 * x], -1), 1.0, 6); s2 = noise(np.stack([x * 0.55, kk * 17, 0 * x], -1), 1.0, 8); streak = (0.75 * s1 + 0.55 * s2) * smooth(0.86, 0.72, q)
        f1, _, i = worley(np.stack([x * 1.1, y * 3.4, 0 * x], -1), 1.0, 3); fleck = 0.8 * smooth(0.26, 0.06, f1) * (i > 0.60) * smooth(0.84, 0.70, q)
        fn.q, fn.streak, fn.fleck = q, streak, fleck; z = 0.050 * streak + 0.022 * fleck - 0.026 * np.exp(-((q - 0.855) / 0.016) ** 2) + 0.012 * smooth(0.87, 0.93, q) - 0.06 * smooth(0.965, 1, rho) ** 2; return x, y + bow(x), z * smooth(0, 0.5, w)
    return surface(fn, 620, 400, lambda U, V, P: flesh(fn.q, fn.streak, fn.fleck, P), tag='cut', gloss=0.21)


def slice_(center, radius, thick, R, k):
    """A cross-cut disc: skin edge, cambium ring with beads of latex, and cloudy flesh crossed by short broken rays and scattered vessels."""
    rim = lambda a: radius * (1 + 0.030 * np.cos(a * 2 + 1.3 * k) + 0.022 * np.cos(a * 5 + 2 * k) + 0.022 * noise(np.stack([np.cos(a) * 1.6, np.sin(a) * 1.6, 0 * a + k], -1), 1.0, 7)); st = {}
    rng = np.random.default_rng(40 + k); beads = [(TAU * rng.random(), 0.872 + 0.012 * rng.normal(), 0.030 + 0.030 * rng.random()) for _ in range(26)]
    def hf(x, y, rho, a):
        ca, sa = np.cos(a), np.sin(a); P = np.stack([x, y, 0 * x + 3 * k], -1); depth = 0.36 / radius; q = np.where(rho < 1 - depth, rho / (1 - depth) * 0.86, 0.86 + (rho - 1 + depth) / depth * 0.14); q = q + 0.012 * noise(np.stack([ca * 3, sa * 3, 0 * a + k], -1), 1.0, 2) * smooth(0.6, 0.85, q)
        cloud = fbm(P, 0.85, 4, 5); tw = a + 0.16 * noise(P, 1.1, 9); ray = noise(np.stack([15 * np.cos(tw), 15 * np.sin(tw), 5.5 * rho + k], -1), 1.0, 6) * smooth(0.10, 0.45, rho); streak = (1.15 * cloud + 0.46 * ray + 0.10 * np.cos(q * 26 + 1.5 * cloud) + 0.16 * smooth(0.60, 0.10, rho)) * smooth(0.86, 0.74, q)
        f1, _, i = worley(P + 0.10 * noise(P, 3.0, 11)[..., None], 3.4, 4 + k); vessel = 0.7 * smooth(0.24, 0.02, f1) * (i > 0.40) * smooth(0.83, 0.74, q); bead = np.zeros(x.shape)
        for ab, qb, rb in beads: d = np.hypot(((a - ab + math.pi) % TAU - math.pi) * rho * radius, (q - qb) / 0.86 * (radius - 0.36)); bead = np.maximum(bead, clamp(1 - (d / rb) ** 2) ** 0.5)
        st['c'] = mix(flesh(q, streak, vessel, P), '#ead6e6', 0.80 * smooth(0.05, 0.55, bead)); return thick + 0.014 * streak - 0.022 * np.exp(-((q - 0.852) / 0.016) ** 2) + 0.045 * bead - 0.06 * smooth(0.965, 1.0, rho) ** 2
    top = section_disc(rim, hf, lambda x, y, rho, a: st['c'], 260, 760, tag=f'slice{k}', gloss=0.3)
    def side(U, V): a = V * TAU; r = rim(a) * (1 + 0.014 * np.sin(U * math.pi)); return r * np.cos(a), r * np.sin(a), (thick - 0.06) * (1 - U)
    edge = surface(side, 26, 640, lambda U, V, P: mix('#6b2a49', '#984459', clamp(0.5 + fbm(P, 1.2, 3, k))), close_v=True, tag=f'rim{k}', gloss=0.3); return [move(m, R, center) for m in (top, edge)]


def lean(toward, deg): return rot(0, 0, toward) @ rot(0, -deg, 0) @ rot(0, 0, -toward)
def slices(): return slice_((2.75, -8.30, 0.42), 2.30, 0.62, lean(-45, 10.5), 2) + slice_((-1.35, -7.25, 0.60), 2.55, 0.66, lean(-15, 13), 1)


# ---------------------------------------------------------------- vine and leaf


def along(m, path, roll=0.0, twist=0.0, k=240):
    """Lay a flat blade (length along +X) onto a space curve given by plate points. roll tips it about its midrib, in degrees."""
    p = np.array(path, float); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); cs = CubicSpline(q, p); t = np.linspace(0, q[-1], k); C = cs(t); T = np.gradient(C, t, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross([0, 0, 1.0], T); N /= np.linalg.norm(N, axis=1, keepdims=True); B = np.cross(T, N); a = np.radians(roll + twist * t / q[-1])[:, None]; N, B = N * np.cos(a) + B * np.sin(a), B * np.cos(a) - N * np.sin(a)
    x = m['v'][:, 0]; I = lambda A: np.stack([np.interp(x, t, A[:, j]) for j in range(3)], -1); over = (x - np.clip(x, 0, q[-1]))[:, None]; m = dict(m); m['v'] = I(C) + over * I(T) + m['v'][:, 1:2] * I(N) + m['v'][:, 2:3] * I(B); return m


HEART = PchipInterpolator(np.array([0, 0.025, 0.06, 0.12, 0.21, 0.33, 0.47, 0.60, 0.72, 0.82, 0.90, 0.955, 1.0]), np.array([1.0, 0.905, 0.815, 0.725, 0.655, 0.600, 0.560, 0.535, 0.500, 0.440, 0.345, 0.205, 0.045]))


def heart_leaf(L):
    """Cordate blade in polar coordinates about the stalk. Veins: midrib, four palmate pairs, side veins off the midrib."""
    rad = lambda th: L * HEART(np.abs(th) / math.pi) * (1 + 0.016 * np.sin(5 * th + 0.8) + 0.012 * np.sin(11 * th + 2)); veins = []; tt = np.linspace(0, 1, 40)
    veins.append((np.stack([tt * L * 0.985, 0.05 * np.sin(tt * 3), 0 * tt], -1), 0.085, 1.0))
    for s in (-1, 1):
        for a0, a1, w in ((47, 31, 0.066), (80, 64, 0.060), (114, 104, 0.054), (146, 152, 0.044)): th = s * np.radians(a0 + (a1 - a0) * tt); R = rad(s * math.radians(a1)) * 0.95; veins.append((np.stack([tt * R * np.cos(th), tt * R * np.sin(th), 0 * tt], -1), w, 0.9))
        for j, (u, l) in enumerate(((0.27, 0.36), (0.42, 0.33), (0.56, 0.27), (0.69, 0.20), (0.80, 0.13), (0.89, 0.075))): a = s * np.radians(50 - 16 * tt); veins.append((np.stack([L * u + np.cumsum(np.cos(a)) / 40 * L * l + 0.02 * (s > 0), np.cumsum(np.sin(a)) / 40 * L * l, 0 * tt], -1), 0.040, 0.75))
        for a0, u0, side, l in ((44, 0.36, 1, 0.24), (40, 0.60, 1, 0.17), (76, 0.40, 1, 0.20), (71, 0.66, 1, 0.13), (111, 0.45, 1, 0.16), (42, 0.52, -1, 0.15), (74, 0.52, -1, 0.15)):
            R = rad(s * math.radians(a0)) * u0; b = np.array([R * math.cos(math.radians(a0)), s * R * math.sin(math.radians(a0))]); a = s * np.radians(a0 + side * (44 - 14 * tt) - 8); veins.append((np.stack([b[0] + np.cumsum(np.cos(a)) / 40 * L * l, b[1] + np.cumsum(np.sin(a)) / 40 * L * l, 0 * tt], -1), 0.030, 0.6))
    def fn(U, V):
        th = (V * 2 - 1) * math.pi; r = rad(th) * U; x, y = r * np.cos(th), r * np.sin(th); best = np.zeros(x.shape); near = np.full(x.shape, 9.0)
        for pts, w, k in veins:
            d = np.full(x.shape, 9.0)
            for (x0, y0, _), (x1, y1, _) in zip(pts[:-1:3], list(pts[3::3]) + [pts[-1]]): ux, uy = x1 - x0, y1 - y0; t = clamp(((x - x0) * ux + (y - y0) * uy) / (ux * ux + uy * uy + 1e-9)); d = np.minimum(d, np.hypot(x - x0 - t * ux, y - y0 - t * uy))
            tw = w * (1 - 0.55 * clamp(np.hypot(x - pts[0][0], y - pts[0][1]) / (np.linalg.norm(pts[-1] - pts[0]) + 1e-6))); best = np.maximum(best, k * np.exp(-(d / tw) ** 2)); near = np.minimum(near, d / k ** 0.5)
        fn.best, fn.near, fn.U, fn.rr = best, near, U, r; puff = 1 - np.exp(-(near / 0.30) ** 1.3); z = 0.14 * puff * smooth(1.0, 0.86, U) - 0.05 * best + 0.11 * np.abs(y) ** 1.15 / L * 1.5 + 0.10 * U ** 4 * np.sin(6 * th + 1) + 0.12 * noise(np.stack([x, y, 0 * x], -1), 0.45, 3); return x, y, z
    def col(U, V, P):
        c = mix('#527f3c', '#7fa653', clamp(0.35 + 0.9 * fbm(P, 0.8, 4, 2) + 0.25 * (1 - np.exp(-fn.near / 0.35)))); c = mix(c, '#7a4a62', 0.55 * smooth(0.975, 1.0, U)); vc = mix('#9a5577', '#c3d492', smooth(0.3, 2.6, fn.rr)); t = clamp(fn.best * 0.95)[..., None]; return c * (1 - t) + vc * t
    return surface(fn, 210, 620, col, tag='leaf', gloss=0.28)


NODE = T0 + R0 @ np.array([-1.3, bow(-1.3), dip(-1.3)])
VINE = [(0.35, 8.75, 0.42), (2.0, 8.72, 0.50), (4.5, 8.22, 0.55), (6.9, 6.95, 0.62), (8.15, 5.45, 0.76), tuple(NODE), (8.50, 2.45, 0.50), (8.12, 1.45, 0.24)]


def vine():
    """The stem runs from the leaf down to its cut end. The storage root hangs by a thin stalk from the swollen node, among a few feeder roots."""
    p = np.array(VINE); q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); tn = q[5] / q[-1]
    def bark(U, V, P): n = fbm(P, 1.4, 3, 4); c = mix(mix(mix('#7d9150', '#8d5a68', clamp(0.35 + 1.1 * n + 0.25 * np.cos(V * TAU + 1))), '#8f6a4c', smooth(0.50, 0.74, U + 0.05 * n)), '#c9cf94', 0.30 * (np.cos(V * TAU * 5) > 0.55) * smooth(0.80, 0.60, U)); return mix(mix(c, '#6d4c38', 0.45 * smooth(0.0, 0.5, noise(P * np.array([1.0, 1.0, 3.0]), 3.0, 8)) * smooth(0.6, 0.8, U)), '#d9c79c', smooth(0.990, 0.996, U))
    knot = lambda t: 0.10 * np.exp(-((t - 0.105) / 0.011) ** 2) + 0.07 * np.exp(-((t - 0.43) / 0.011) ** 2) + 0.085 * np.exp(-((t - tn) / 0.016) ** 2); out = [tube(VINE, lambda t: (0.205 - 0.015 * t + knot(t)) * (t < 0.9985) * (t > 0.001), 460, 30, bark, 'vine', False, gloss=0.3)]
    st = np.array([(1.75, 8.72, 0.60), (1.15, 8.10, 0.90), (0.25, 7.10, 1.05), (-0.85, 6.30, 0.98), (-1.75, 5.92, 0.84)]); out.append(tube(st, lambda t: 0.125 - 0.02 * t + 0.07 * np.exp(-t * 14), 160, 22, lambda U, V, P: mix(mix('#7d9150', '#9a5a72', clamp(0.5 + fbm(P, 1.3, 3))), '#c0c98a', 0.30 * (np.cos(V * TAU * 4) > 0.5)), 'petiole', gloss=0.3))
    out.append(along(heart_leaf(6.4), [(-1.75, 5.92, 0.80), (-3.6, 5.30, 0.90), (-5.6, 4.25, 0.72), (-7.30, 2.85, 0.30)], 9, -14))
    out.append(tube([(1.80, 8.84, 0.68), (2.02, 9.14, 0.82), (2.42, 9.34, 0.78)], lambda t: 0.10 * np.sin(math.pi * (0.25 + 0.75 * t)) + 0.01, 40, 16, '#93a55c', 'bud', gloss=0.3)); return out


def hairs():
    """Feeder roots along the storage root and at the node: they bend with the soil and thin to a thread on the paper."""
    out = []; back = R0 @ np.array([1.0, 0, 0]); sd = R0 @ np.array([0, 1.0, 0]); rng = np.random.default_rng(8)
    def thread(p, h, L, bend, r0, tag, k=8):
        """A wire from p along heading h (radians in the plate), turned through `bend` by its end, with a slight waver."""
        pts = [np.array(p, float)]
        for j in range(k): f = (j + 0.5) / k; a = h + bend * f ** 1.3 + 0.13 * rng.normal(); q = pts[-1] + L / k * np.array([math.cos(a), math.sin(a), 0]); q[2] = lerp(p[2], 0.04, float(smooth(0, 0.6, (j + 1) / k))); pts.append(q)
        out.append(tube(pts, lambda t: r0 * (1 - t) ** 1.3 + 0.009, 170, 12, '#94694f', tag))
    for k, (x, side, L, lean_, bend, r0) in enumerate([(9.6, -1, 1.5, 55, 0.8, 0.030), (12.8, -1, 1.9, 58, -0.7, 0.034), (14.0, 1, 1.9, 48, 0.8, 0.032), (15.0, -1, 1.2, 72, 0.9, 0.026)]):
        r = float(np.interp(x, PROF[:, 0], PROF[:, 1])); p0 = R0 @ np.array([x, side * r * 0.94 + float(bow(x)), float(dip(x)) - 0.20 * r]) + T0; t = math.radians(lean_); d = back * math.cos(t) + sd * side * math.sin(t); thread(p0, math.atan2(d[1], d[0]), L, bend, r0, f'hair{k}')
    for k, (dx, dy, h, L, bend, r0) in enumerate([(0.10, 0.10, 0.15, 0.62, -1.0, 0.028), (0.08, -0.16, -0.70, 0.95, -0.7, 0.034), (-0.12, -0.42, -2.45, 1.3, 0.8, 0.032), (-0.30, -1.95, -2.75, 0.8, 0.7, 0.026)]): thread(NODE + np.array([dx, dy, -0.10 - 0.12 * k]), h, L, bend, r0, f'node{k}')
    return out


def whole(): return vine() + [move(root(), R0, T0)] + hairs() + slices(), FRAME
def section(): return vine() + [move(root(True), R0, T0), move(cut_root(), R0, T0)] + hairs() + slices(), FRAME
