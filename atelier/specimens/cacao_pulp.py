"""Theobroma cacao L. One ripe pod on its woody stalk, with three loose beans in their pulp.
Section: the front of the husk lifted away, the seed mass left whole in its cavity.
Checked against field photographs of ripe and opened pods (iNaturalist 176210409, 290211902, 36321306, 306193429)."""
from atelier import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
FRAME = (0.75, 0.62, 19.8, 1.13)
DETAIL = float(os.environ.get('ATELIER_DETAIL', 1))   # below 1 for quick proofs
AZ = 236                                   # local +x is the tip of the pod, so the stalk points up and right
R0, TW, TS = rot(0, 0, AZ), (-1.15, 0.45, 1.15), (-1.15, 0.45, 2.25)
LIGHT = np.array([-0.9, 0.95, 1.25]); LIGHT /= np.linalg.norm(LIGHT); HALF = LIGHT + (0, 0, 1); HALF /= np.linalg.norm(HALF)


def spline(pts):
    p = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s /= s[-1]; return PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1])


FX, FR = spline([(-8.58, 0), (-8.62, 0.42), (-8.80, 0.86), (-8.82, 1.32), (-8.55, 2.02), (-7.7, 2.95), (-6.0, 3.82), (-3.4, 4.32), (-0.6, 4.40), (2.4, 4.05), (4.9, 3.25), (6.8, 2.26), (8.05, 1.34), (8.95, 0.70), (9.55, 0.37), (9.95, 0.20), (10.08, 0)])
CX, CR = spline([(-7.35, 0), (-7.28, 0.62), (-6.92, 1.42), (-6.1, 2.24), (-4.7, 2.82), (-2.6, 3.12), (0.1, 3.14), (2.6, 2.80), (4.7, 2.14), (6.2, 1.40), (7.1, 0.76), (7.5, 0.30), (7.58, 0)])
def bend(x): return 0.40 * (x / 9.5) ** 2 + 0.24 * np.sign(x) * np.abs(x / 9.5) ** 3.4


def mesh(P, C, **mat):
    """Grid of points (nr, na, 3), closed along na."""
    nr, na = P.shape[:2]; i = np.arange(nr * na).reshape(nr, na); a, b = i[:-1], i[1:]; return dict(v=P.reshape(-1, 3), f=np.stack([a, b, np.roll(b, -1, 1), np.roll(a, -1, 1)], -1).reshape(-1, 4), c=np.array(C).reshape(-1, 3), **mat)


# ---------------------------------------------------------------- husk


def furrows(a, x):
    """Distance to the five deep furrows and to the five shallow ones, in fifths of a turn."""
    q = (a / TAU * 5 + 0.25 + 0.030 * np.sin(x * 0.42 + 0.6)) % 1; return np.minimum(q, 1 - q), np.abs(q - 0.5)


def warts(P):
    """Rounded, puckered warts, wider than long, with a crease wherever two of them meet. Large ones, then small ones between. Third: the shape of the large ones without their size."""
    q = P * (1.06, 0.80, 0.80) + 0.34 * np.stack([noise(P, 0.75, 41), noise(P, 0.75, 43), noise(P, 0.75, 47)], -1) + 0.10 * np.stack([noise(P, 2.0, 51), noise(P, 2.0, 53), noise(P, 2.0, 57)], -1); f1, f2, i = worley(q, 1.0, 3); g1, g2, j = worley(q, 2.15, 13)
    dome = lambda t: 0.45 * t * t * (3 - 2 * t) + 0.55 * np.sin(t * math.pi / 2); big, small = dome(clamp((f2 - f1) / 0.66)), dome(clamp((g2 - g1) / 0.62)) * smooth(0.15, 0.85, j); return big * (0.30 + 0.70 * i), small, big


def husk(x, r, a):
    """Outer surface of the pod, as (x, radius): ribs that roll over into the stalk, warts on the ribs, fine skin."""
    P = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); k = clamp(r / 4.2) ** 0.7; d1, d2 = furrows(a, x); w1, w2 = d1 + 0.012 * noise(P, 1.3, 31), d2 + 0.012 * noise(P, 1.3, 37)
    crest = smooth(0.02, 0.15, w1) * smooth(0.01, 0.12, w2); rib = 0.34 * np.sin(clamp(np.minimum(w1, w2) / 0.25) * math.pi / 2) ** 0.8 - 0.20 - 0.40 * np.exp(-(w1 / 0.055) ** 2) - 0.10 * np.exp(-(w2 / 0.035) ** 2)
    big, small, _ = warts(P); wart = (0.30 * big + 0.080 * small - 0.14) * crest; lump = 0.15 * fbm(P, 0.55, 3, 5) * (0.35 + crest); fine = 0.014 * noise(P, 4.6, 9) + 0.007 * noise(P, 11.0, 2)
    roll = smooth(0.50, 1.05, r) * smooth(-7.0, -8.4, x) * (0.42 * np.exp(-(w1 / 0.075) ** 2) + 0.24 * np.exp(-(w2 / 0.055) ** 2) - 0.14); return x + roll, r + k * (rib + wart + lump) + fine * clamp(r / 0.8)


def skin_color(P, a):
    x = P[..., 0]; d1, d2 = furrows(a, x); crest = smooth(0.02, 0.15, d1) * (0.40 + 0.60 * smooth(0.01, 0.11, d2)); n = fbm(P, 0.42, 4, 11); big, small, dome = warts(P); sun = smooth(-0.25, 0.85, -np.cos(a))
    base = mix('#e9a62a', '#dd7f1e', clamp(0.32 + 1.3 * fbm(P, 0.75, 3, 2) + 0.25 * crest)); base = mix(base, '#d2b534', 0.62 * smooth(0.05, 0.40, fbm(P, 0.33, 2, 21)) * (1 - 0.6 * crest)); base = mix(base, '#c9a92e', 0.45 * np.exp(-(d1 / 0.05) ** 2))
    blush = clamp(crest * (0.12 + 0.46 * big + 0.34 * dome + 0.12 * small + 1.6 * n) + 0.30 * smooth(1.0, -8.5, x) * (0.3 + 0.7 * crest) - 0.34 * smooth(4.0, 9.6, x)); c = mix(base, mix('#b02a18', '#cf4a16', sun), 0.92 * blush); c = mix(c, mix('#7e1b1c', '#b02c10', sun), 0.60 * smooth(0.55, 1.0, blush) * smooth(-0.15, 0.35, fbm(P, 1.5, 3, 7)))
    fold = crest * smooth(0.34, 0.02, dome + 0.10 * noise(P, 2.1, 27)); c = mix(c, c * np.array([0.72, 0.52, 0.40]), 0.55 * fold); f, _, i = worley(P * (0.55, 1.5, 1.5), 1.05, 8); cork = smooth(0.15, 0.05, f + 0.10 * noise(P, 3.2, 4)) * (i > 0.70); near = np.exp(-(np.minimum(d1, d2) / 0.022) ** 2) * smooth(0.25, 0.55, noise(P * (0.5, 2, 2), 1.2, 6)); c = mix(c, '#7a401c', clamp(0.75 * cork)); c = mix(c, '#5d3920', 0.60 * near)
    g, _, _ = worley(P, 5.5, 5); c = mix(c, '#f5cd72', 0.22 * smooth(0.20, 0.08, g)); return c * (1 + 0.10 * fbm(P, 2.6, 3))[..., None]


def pod(a0=0.0, a1=TAU, nv=780, flat=0.86, drop=0.0):
    """Whole pod, or the arc a0..a1 of it. flat lowers the relief a little so the far side is not lost in shade."""
    keep = {}
    def fn(U, V):
        a = a0 + V * (a1 - a0); x, r = FX(U), np.maximum(FR(U), 0); w = smooth(0, 0.03, U) * smooth(0, 0.02, 1 - U); hx, hr = husk(x, r, a); keep.update(a=a, P=np.stack([x, r * np.cos(a), r * np.sin(a)], -1)); x, r = lerp(x, hx, w), lerp(r, hr, w); return x, r * np.cos(a) + bend(x), r * np.sin(a) * flat - drop
    return surface(fn, int(580 * DETAIL), int(nv * DETAIL), lambda U, V, P: skin_color(keep['P'], keep['a']), close_v=a1 - a0 > 6, tag='pod', gloss=0.42)


def outline(n=int(1500 * DETAIL)):
    U = np.linspace(0, 1, 1400); x, r = FX(U), np.maximum(FR(U), 0); w = smooth(0, 0.03, U) * smooth(0, 0.02, 1 - U); hi, lo = husk(x, r, 0 * x), husk(x, r, 0 * x + math.pi); return ring(lerp(x, (hi[0] + lo[0]) / 2, w), lerp(r, hi[1], w), lerp(r, lo[1], w), n)


def ring(x, hi, lo, n):
    p = np.concatenate([np.stack([x, bend(x) + hi], -1), np.stack([x, bend(x) - lo], -1)[::-1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); t = np.linspace(0, s[-1], n, endpoint=False); return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], -1)


# ---------------------------------------------------------------- stalk


def stalk_r(t): return 0.45 + 0.30 * np.exp(-((t - 0.12) / 0.15) ** 2) + 0.17 * smooth(0.66, 0.98, t)


SX, SY = PchipInterpolator(np.linspace(0, 1, 5), [-8.2, -9.2, -10.2, -11.3, -12.3]), PchipInterpolator(np.linspace(0, 1, 5), [0.16, 0.18, 0.33, 0.64, 1.06])


def wood(q, u, lat):
    """Lengthwise cut wood: pith, pale wood with darker grain, bark. q = 0 at the axis, 1 at the bark."""
    grain = noise(np.stack([u * 3.0, lat * 15, 0 * u], -1), 1.0, 3) + 0.6 * noise(np.stack([u * 5.0, lat * 34, 0 * u], -1), 1.0, 8); return ramp(q, [(0, '#c79f66'), (0.10, '#cda970'), (0.17, '#ecd6a4'), (0.74, '#dfc089'), (0.86, '#b08a55'), (0.95, '#7a5c39'), (1, '#6d5233')]) * (1 + 0.20 * grain)[..., None]


def stalk(cut=False):
    """Short woody peduncle with a swollen joint, cut slantwise at the far end. cut=True slices it lengthwise with the pod."""
    X, Y = SX, SY; c1 = np.array([X(0.90), Y(0.90), 0.0]); n = np.array([-0.80, 0.18, 0.62]); n /= np.linalg.norm(n); keep = {}; tag = 'cut' if cut else 'stalk'; O = outline(); edge = O[(O[:, 0] < -8) & (np.abs(O[:, 1]) < 1.5)]; edge = edge[np.argsort(edge[:, 1])]
    def fn(U, V):
        a = V * TAU; x, y = X(U), Y(U); dx, dy = X(U, 1), Y(U, 1); l = np.hypot(dx, dy); nx, ny = -dy / l, dx / l; r = stalk_r(U); lat, z = np.cos(a), np.sin(a)
        Q = np.stack([U * 7, lat * r * 3, z * r * 3], -1); r = r * (1 + 0.13 * noise(Q * (0.35, 1.5, 1.5), 1.0, 3) + 0.07 * noise(Q, 2.2, 5)) + 0.07 * np.exp(-((U - 0.30) / 0.018) ** 2) - 0.04 * np.exp(-((U - 0.335) / 0.014) ** 2); keep['u'], keep['lat'], keep['r'] = U, lat * r, r
        p = np.stack([x + nx * lat * r, y + ny * lat * r, z * r], -1); ax = np.stack([dx / l, dy / l, 0 * l], -1)
        if cut: p[..., 2] = np.minimum(p[..., 2], -0.12 * smooth(0.01, 0.10, p[..., 0] - np.interp(p[..., 1], edge[:, 1], edge[:, 0])))          # slips under the flesh of the husk where the two meet
        d = np.maximum(((p - c1) @ n), 0) / (ax @ n); p = p - ax * d[..., None]
        return p[..., 0], p[..., 1], p[..., 2]
    def col(U, V, P):
        a = V * TAU; Q = np.stack([U * 7, keep['lat'] * 3.0, np.sin(a) * keep['r'] * 3], -1); c = mix('#8f6b43', '#5a4530', clamp(0.45 + 1.2 * noise(Q * (0.3, 2.4, 2.4), 1.0, 2))); c = mix(c, '#a08a4c', 0.55 * smooth(0.35, 0.0, U)); g, _, i = worley(Q, 3.0, 4); c = mix(c, '#cfae7c', 0.6 * smooth(0.26, 0.10, g) * (i > 0.45))
        return np.where((np.sin(a) > 0)[..., None], wood(np.abs(keep['lat']) / keep['r'], U, keep['lat']), c) if cut else c
    e = np.array([X(0.9, 1), Y(0.9, 1), 0.0]); e /= np.linalg.norm(e); rr = float(stalk_r(0.9)); lat = np.array([-e[1], e[0], 0])
    def face(U, V):                         # end grain; only the lower half of it is left in the section
        a = math.pi + V * math.pi if cut else V * TAU; o = c1 + rr * (np.cos(a)[..., None] * lat + np.sin(a)[..., None] * np.array([0, 0, 1.0])); o = o - e * ((((o - c1) @ n) / (e @ n))[..., None]); q = c1 + (o - c1) * (U * 1.01)[..., None] + n * 0.012; return q[..., 0], q[..., 1], q[..., 2]
    def fcol(U, V, P): grain = 1 + 0.10 * np.cos(V * TAU * 34) * smooth(0.2, 0.5, U) + 0.05 * np.sin(U * 40); return ramp(U, [(0, '#b98f5c'), (0.14, '#c49a64'), (0.18, '#e6cb98'), (0.55, '#dcbb84'), (0.80, '#e4c892'), (0.86, '#a9824f'), (1, '#6d5233')]) * (grain * (0.86 if cut else 1))[..., None]
    return [surface(fn, 240, 110, col, close_v=True, tag=tag, gloss=0.2), surface(face, 40, 120, fcol, close_v=not cut, tag=tag if cut else 'stalk end', gloss=0.1)]


# ---------------------------------------------------------------- pulp


def pulp_color(n, core, crease, P, fiber=0.0, tint=0.0):
    """Cool white, translucent, wet. n: normals in paper space. core: 1 where the seed shows through. crease: 1 in the folds between seeds.
    The print adds white above the paper tone, so the pulp is kept a shade under it and the glints are painted in with hard edges."""
    fiber = np.broadcast_to(np.asarray(fiber, float), n.shape[:-1]); lit = n @ LIGHT; side = -(n[..., 0] * LIGHT[0] + n[..., 1] * LIGHT[1]) / math.hypot(*LIGHT[:2])
    c = mix('#f6f2f1', '#e3d9de', clamp(0.40 + 1.1 * fbm(P, 1.1, 3, 6) + tint)); c = mix(c, '#9b6a80', 0.60 * core); c = mix(c, '#9d8fb4', 0.46 * smooth(0.84, 0.16, lit)); c = mix(c, '#fdfaf6', 0.50 * smooth(0.10, 0.45, fiber) * (1 - 0.45 * core)); c = mix(c, '#b79daf', 0.30 * smooth(-0.12, -0.5, fiber) * (0.4 + 0.6 * core))
    glow = smooth(0.34, 0.66, side) * smooth(0.98, 0.80, side); c = mix(c, '#fff6ea', 0.50 * glow * (1 - crease)); c = mix(c, '#7c5460', 0.80 * crease)
    h = (n + 0.13 * fiber[..., None] * (0.6, 1.0, 0)) @ HALF + 0.012 * noise(P, 2.2, 8); return mix(c, '#ffffff', clamp(smooth(0.972, 0.976, h) + 0.28 * smooth(0.89, 0.955, h) * (1 - crease) + 0.85 * smooth(0.945, 0.953, h) * smooth(0.10, 0.22, noise(P * (1.3, 1.3, 1), 1.9, 28))))


def rows():
    """Three rows of seeds seen from the front, lying crosswise and interlocked, as they do round the placenta."""
    cx, cr = CX(np.linspace(0, 1, 400)), np.maximum(CR(np.linspace(0, 1, 400)), 0); o = np.argsort(cx); ri = lambda x: np.interp(x, cx[o], cr[o]); rng = np.random.default_rng(12); L = []
    for c, (phi, n, x0, x1) in enumerate([(-63, 10, -5.95, 5.95), (3, 11, -6.62, 6.86), (64, 10, -6.05, 5.75)]):
        w = 0.80 + 0.20 * np.sin(np.linspace(0.06, 0.94, n) * math.pi); e = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)]); xs = x0 + (x1 - x0) * e / e[-1]; pitch = np.gradient(xs)
        for k in range(n):
            x = xs[k] + rng.normal() * 0.05; rho = max(float(ri(x)) - 0.06, 0.42); s = clamp(rho / 3.05, 0.30, 1); f = math.radians(phi * (0.62 + 0.38 * s) + rng.normal() * 3.0); r1 = pitch[k] * (0.64 + 0.05 * rng.random()); r2 = (1.52 if c == 1 else 1.36) * s ** 0.8 * (0.95 + 0.10 * rng.random()); r3 = 0.98 * s ** 0.7; rc = max(rho - r3 * 0.84, 0.0); om = rng.normal() * 7 + (10 * (-1) ** k if c == 1 else 0)
            tilt = math.degrees(math.atan2(0.70 * math.sin(f), math.cos(f))); L.append((np.array([x, bend(x) + rc * math.sin(f), 0.70 * rc * math.cos(f) - 0.22]), rot(-tilt, 0, 0) @ rot(0, 0, om), np.array([r1, r2, r3]), rng.random()))
    return L


def pulp_surface(x, y, S):
    """Upper surface of the seed mass: nearest ellipsoid on top, the runner up, and which one won."""
    z1 = np.full(x.shape, -9.0); z2 = z1.copy(); win = np.zeros(x.shape, int)
    for k, (c, R, rr, _) in enumerate(S):
        M = R @ np.diag(1 / rr ** 2) @ R.T; dx, dy = x - c[0], y - c[1]; b = M[0, 2] * dx + M[1, 2] * dy; q = M[0, 0] * dx * dx + 2 * M[0, 1] * dx * dy + M[1, 1] * dy * dy - 1; D = b * b - M[2, 2] * q; zz = c[2] + (-b + np.sign(D) * np.sqrt(np.abs(D))) / M[2, 2]
        up = zz > z1; z2 = np.where(up, z1, np.maximum(z2, zz)); z1 = np.where(up, zz, z1); win = np.where(up, k, win)
    return z1, z2, win


def part(M, keep, **mat):
    f = M['f'][keep]; i, j = np.unique(f, return_inverse=True); return dict(v=M['v'][i], f=j.reshape(f.shape), c=M['c'][i], **mat)


def cut_pod():
    O = outline(); U = np.linspace(0, 1, 900); K = ring(CX(U), np.maximum(CR(U), 0), np.maximum(CR(U), 0), 2600); u = np.linspace(0, 1, int(430 * DETAIL))[:, None, None] ** 0.86; XY = u * O[None]; sh = XY.shape[:2]; x, y = XY[..., 0], XY[..., 1]; P2 = np.stack([x, y, 0 * x], -1); warp = np.stack([noise(P2, 0.9, 3), noise(P2, 0.9, 8)], -1) * 0.07
    d, ix = cKDTree(np.concatenate([O, (O + np.roll(O, -1, 0)) / 2])).query(XY.reshape(-1, 2)); d = d.reshape(sh); arc = (ix % len(O)).reshape(sh) * np.hypot(*np.diff(O, axis=0).T).mean(); q = XY + warp; e = cKDTree(K).query(q.reshape(-1, 2))[0].reshape(sh); cx = CX(U); o = np.argsort(cx); e = e * np.where(np.abs(q[..., 1] - bend(q[..., 0])) < np.interp(q[..., 0], cx[o], np.maximum(CR(U), 0)[o], left=-1, right=-1), 1, -1); t = d / (d + np.maximum(-e, 0) + 1e-6)
    S = rows(); xw, yw = x + 0.13 * noise(P2, 0.8, 41) + 0.05 * noise(P2, 2.0, 43), y + 0.15 * noise(P2, 0.8, 47) + 0.05 * noise(P2, 2.0, 49); z1, z2, win = pulp_surface(xw, yw, S); gap = z1 - z2; low = lambda q: np.where(q > 0, 0.72 * q, q); Pn = np.stack([x, y, 0.5 * z1], -1); zs = low(z1) + 0.05 * np.log1p(np.exp(-clamp(gap / 0.05, 0, 40))) + 0.034 * fbm(Pn, 1.3, 3, 12) + 0.012 * noise(Pn * (1.0, 2.4, 1), 2.4, 3)
    wall = -1.15 * (1 - np.exp(-np.maximum(e, 0) / 0.26)); body = (zs > wall) & (e > 0.0); z = np.where(body, zs, wall); fib = np.stack([arc * 0.8, d * 3.2, 0 * d], -1); u_st = np.clip((-8.2 - x) / 4.1, 0, 1); lat_st = y - SY(u_st); entry = smooth(1.0, 0.86, np.abs(lat_st) / stalk_r(u_st)) * smooth(-7.7, -8.3, x); z = z + (0.030 * fbm(fib, 1.0, 3, 2) - 0.07 * np.exp(-((t - 0.60) / 0.035) ** 2) - 0.10 * smooth(-0.14, 0.0, e)) * (e <= 0) * (1 - entry)
    N = np.zeros(sh + (3,)); core, tint, fiber = np.zeros(sh), np.zeros(sh), np.zeros(sh)
    for k, (c, R, rr, h) in enumerate(S):
        m = win == k; q = np.stack([xw[m], yw[m], z1[m]], -1) - c; n = q @ (R @ np.diag(1 / rr ** 2) @ R.T); N[m] = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9); l = (q @ R) / rr; core[m] = np.exp(-(((l[:, 0] - 0.06) / 0.42) ** 2 + ((l[:, 1] - 0.05) / 0.52) ** 2) ** 1.5) * (0.55 + 0.6 * h); tint[m] = 0.5 * h - 0.25; fiber[m] = noise(np.stack([l[:, 0] * 7.5 + 1.2 * noise(np.stack([l[:, 1] * 2, l[:, 0] * 2, 0 * l[:, 0] + k], -1), 1.0, 5), l[:, 1] * 1.5, 0 * l[:, 0] + k * 3.7], -1), 1.0, 2)
    N = N + 0.10 * np.stack([noise(Pn, 1.7, 21), noise(Pn, 1.7, 23), 0 * x], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
    crease = np.exp(-gap / 0.075) * (0.55 + 0.45 * smooth(-0.2, 0.3, noise(Pn, 1.4, 5))); pulp = pulp_color(N @ R0.T, clamp(core * (0.80 + 0.7 * noise(Pn, 0.9, 9))), crease, Pn, fiber, tint); z = np.where(body, z + 0.016 * fiber, z)
    grain = fbm(P2, 3.2, 3, 5); flesh = mix('#f2deaa', '#e3c584', clamp(0.40 + 1.0 * fbm(np.stack([arc * 0.55, d * 6.5, 0 * d], -1), 1.0, 3, 1) + 0.6 * grain)); flesh = mix(flesh, '#fcf4e2', smooth(0.60, 0.90, t)); broken = smooth(-0.45, 0.05, noise(np.stack([arc * 0.9, 0 * d, 0 * d + 4], -1), 1.0, 3)); flesh = mix(flesh, '#b58648', 0.72 * np.exp(-((t - 0.60) / 0.026) ** 2) * broken)
    f, _, i = worley(np.stack([arc * 0.55, d * 1.5, 0 * d], -1), 3.0, 6); flesh = mix(flesh, '#c79a55', 0.75 * smooth(0.26, 0.08, f) * (i > 0.35) * smooth(0.18, 0.35, d) * smooth(0.90, 0.80, t)); ray = smooth(0.25, 0.6, noise(np.stack([arc * 5.5, d * 0.9, 0 * d], -1), 1.0, 7)); flesh = mix(flesh, '#cfa866', 0.32 * ray * smooth(0.60, 0.2, t)); flesh = mix(flesh, '#d2bb62', 0.55 * smooth(0.34, 0.12, d))
    rim = mix('#d9691c', '#b5321a', clamp(0.45 + 1.4 * noise(np.stack([arc * 0.55, 0 * d, 0 * d + 7], -1), 1.0, 3))); flesh = mix(flesh, '#e3bd55', 0.55 * smooth(0.17, 0.11, d) * (1 - entry)); flesh = mix(flesh, rim, smooth(0.100, 0.082, d) * (1 - entry)); flesh = mix(flesh, '#c08c50', 0.70 * smooth(-0.11, -0.01, e))
    sp = 0.40 + 0.30 * (x + 9.0).clip(0, 9); lat = lat_st / sp; vas = smooth(-6.9, -7.8, x) * np.exp(-lat ** 2 * 0.7) * smooth(0.0, 0.45, noise(np.stack([x * 0.5, lat * 5, 0 * x], -1), 1.0, 9) + 0.22); flesh = mix(flesh, '#b98d4c', 0.60 * vas * smooth(0.10, 0.2, d + entry)); flesh = mix(flesh, wood(np.abs(lat_st) / stalk_r(u_st), u_st, lat_st), 0.92 * entry * smooth(-8.0, -8.7, x))
    c = np.where((e > 0)[..., None], np.where(body[..., None], pulp, mix('#ead2a8', '#b48a5e', smooth(0.05, 0.6, e))), flesh); M = mesh(np.stack([x, y, z], -1), c); who = np.where(body, win + 1, 0).ravel()[M['f'][:, 0]]; return [part(M, who == k, tag='cut' if k == 0 else f'pulp{k}', gloss=0.45 if k else 0.30, sss=0.10) for k in np.unique(who)]


# ---------------------------------------------------------------- loose beans


def bean(center, az, size=1.0, seed=0, roll=0):
    """One seed in its pulp, with the torn nib where it hung from the placenta."""
    R = rot(roll, 0, az); rr = np.array([1.40, 0.95, 0.80]) * size; keep = {}
    def fn(U, V):
        th, ph = U * math.pi, V * TAU; D = np.stack([np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)], -1); nib = np.exp(-(th / 0.26) ** 2); k = 1 + 0.17 * fbm(D + seed * 3.1, 1.25, 3, seed) + 0.05 * noise(D + seed, 3.2, 3) + 0.24 * nib * (1 + 0.5 * noise(D * 4, 1.0, seed)); q = D * k[..., None] * rr; q[..., 1] += 0.14 * nib * size + 0.12 * size * np.cos(D[..., 0] * 1.6); keep['D'] = D; q = q @ R.T + np.array(center); return q[..., 0], q[..., 1], q[..., 2]
    def col(U, V, P):
        n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; n = n * np.sign((n * (P - np.array(center))).sum(-1, keepdims=True)); D = keep['D']; core = np.exp(-(((D[..., 0] + 0.10) / 0.60) ** 2 + (D[..., 1] / 0.56) ** 2) ** 1.8) * clamp(0.75 + 0.8 * noise(P, 1.0, seed + 2)); fold = smooth(0.07, 0.0, np.abs(noise(P * (1, 1, 0.6), 0.95, seed + 5))) * smooth(0.15, 0.5, noise(P, 0.9, seed + 9)) * 0.45
        fib = noise(np.stack([D[..., 1] * 6 + 1.2 * noise(P, 1.2, 5), D[..., 0] * 1.6, D[..., 2] * 3 + seed], -1), 1.0, 2); return mix(pulp_color(n, core, fold, P, fib), '#d6b67c', 0.80 * np.exp(-(U * math.pi / 0.20) ** 2))
    return surface(fn, int(190 * DETAIL), int(190 * DETAIL), col, close_v=True, tag=f'bean{seed}', gloss=0.75, sss=0.12)


def cut_bean(center, az, size=1.0):
    """One seed split lengthwise: pulp, thin seed coat, folded violet cotyledons, pale radicle."""
    A, B, H = 1.42 * size, 1.0 * size, 0.62 * size; t = np.linspace(0, TAU, 900, endpoint=False); wob = 1 + 0.030 * np.sin(3 * t + 1) + 0.022 * np.sin(5 * t + 2) + 0.012 * np.sin(9 * t); O = np.stack([A * np.cos(t) * wob * (1 + 0.10 * np.exp(-(np.minimum(t, TAU - t) / 0.35) ** 2)), B * np.sin(t) * wob * (1 - 0.10 * np.cos(t))], -1)
    u = np.linspace(0, 1, 220)[:, None, None] ** 0.8; XY = u * O[None]; sh = XY.shape[:2]; d = cKDTree(O).query(XY.reshape(-1, 2))[0].reshape(sh); x, y = XY[..., 0], XY[..., 1]; P = np.stack([x, y, 0 * x], -1); w = 0.24 * size * (1 + 0.45 * fbm(P, 1.6, 2, 5)) + 0.10 * smooth(0.7, 1.3, x); e = d - w
    wx, wy = x + 0.24 * noise(P, 1.6, 3), y + 0.24 * noise(P, 1.6, 9); mid = np.exp(-((wy + 0.05 * np.sin(wx * 4)) / 0.030) ** 2) * smooth(1.05, 0.7, x); fold = np.abs(np.sin(wx * 4.6 + 1.7 * np.abs(wy) * 3.0 + 1.6 * noise(P, 2.0, 4))); vein = clamp(mid + 0.95 * np.exp(-(fold / 0.17) ** 2) * smooth(0.02, 0.10, np.abs(wy)) * smooth(0.01, 0.10, e)); rad = smooth(1.0, 0.75, np.hypot((x - 0.78 * size) / (0.32 * size), (y - 0.02) / (0.13 * size)))
    z = H + 0.06 * np.sin(clamp(d / w) * math.pi) * (e < 0) - 0.05 * smooth(0, 0.04, e) - 0.045 * vein * (e > 0) + 0.04 * rad - 0.45 * smooth(0.18, 0.0, d) ** 2
    vio = mix('#8a5593', '#643272', clamp(0.45 + 1.1 * fbm(P, 1.5, 3, 7))); vio = mix(vio, '#dcb9d6', 0.85 * vein); vio = mix(vio, '#f6e8cb', rad); white = mix(mix('#fbf4ea', '#dccad0', clamp(0.35 + 0.9 * fbm(P, 2.2, 2, 3))), '#ffffff', 0.85 * np.exp(-((d - 0.42 * w) / (0.16 * w)) ** 2)); c = mix(white, vio, smooth(0.035, 0.055, e)); c = mix(c, '#7d4a3a', np.exp(-((e - 0.022) / 0.024) ** 2) * 0.9)
    s = np.linspace(0, 1, 40); W = np.stack([np.concatenate([O * (1.0 + 0.05 * math.sin(q * math.pi)) * (1 - 0.35 * q ** 3), np.full((len(O), 1), (H - 0.45) * (1 - q))], -1) for q in s]); mat = dict(tag='cut bean', gloss=0.6); return [move(m, rot(0, 0, az), center) for m in (mesh(np.stack([x, y, z], -1), c, **mat), mesh(W, np.broadcast_to(hexrgb('#f0e4d8'), W.shape), **mat))]


def beans(): return [bean((6.15, -3.25, 0.78), 26, 1.13, 1), bean((8.15, -5.95, 0.76), 108, 1.10, 2)] + cut_bean((5.05, -7.55, 0.0), -14, 1.20)


def snug(parts, guide, res=0.008):
    """Draw whatever overhangs the outline of the section back onto it, so the two views register."""
    from scipy.ndimage import binary_closing, binary_fill_holes, distance_transform_edt
    V = np.concatenate([m['v'][:, :2] for m in guide]); lo = V.min(0) - 0.6; ij = ((V - lo) / res).astype(int); M = np.zeros(ij.max(0) + int(0.6 / res), bool); M[ij[:, 0], ij[:, 1]] = True; M = binary_fill_holes(binary_closing(M, iterations=6)); near = distance_transform_edt(~M, return_distances=False, return_indices=True); out = []
    for m in parts: m = dict(m); v = m['v'].copy(); ij = np.clip(((v[:, :2] - lo) / res).astype(int), 0, np.array(M.shape) - 1); off = ~M[ij[:, 0], ij[:, 1]]; v[off, :2] = lo + (near[:, ij[off, 0], ij[off, 1]].T + 0.5) * res; m['v'] = v; out.append(m)
    return out


def edge(): return [dict(v=np.append(O, 0 * O[:, :1], 1)) for O in [outline(6000)]]
def back(): return snug([pod(math.pi, TAU, 220, 0.86, 0.02)], edge()) + stalk(True)          # what stays on the paper behind the cut face
def whole(): return [move(m, R0, TW) for m in snug([pod()], edge()) + stalk()] + beans(), FRAME
def section(): return [move(m, R0, TS) for m in cut_pod() + back()] + beans(), FRAME
