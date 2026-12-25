"""Genipa americana L. One full-grown fruit on its twig with a leaf, and a stain of the juice after it has met the air.
Section: the front half lifted away. The flesh is blue where air has reached it, at the rim and round the seeds.
Checked against field photographs of cut and hanging fruit (iNaturalist 391786109, 66254800, 193757057, 345976284)."""
from atelier import *
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree
DETAIL = float(os.environ.get('ATELIER_DETAIL', 1))   # below 1 for quick proofs
FRAME = (0.72, -0.42, 19.0, 1.142)
AZ, C0, ZC = 257, np.array([-2.35, -1.55]), 2.1        # local +x runs from the stalk to the calyx
R0 = rot(0, 0, AZ)
LIGHT = np.array([-0.9, 0.95, 1.25]); LIGHT /= np.linalg.norm(LIGHT); HALF = LIGHT + (0, 0, 1); HALF /= np.linalg.norm(HALF)
n_ = lambda k: max(8, int(k * DETAIL))


def spline(pts):
    p = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s /= s[-1]; return PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1])


FX, FR = spline([(-5.25, 0), (-5.21, 0.50), (-4.92, 1.35), (-4.22, 2.42), (-3.0, 3.52), (-1.4, 4.22), (0.4, 4.42), (2.0, 4.18), (3.4, 3.42), (4.45, 2.32), (4.98, 1.40), (5.15, 0.80), (5.18, 0)])
CX, CR = spline([(-3.55, 0), (-3.48, 0.55), (-3.12, 1.25), (-2.3, 2.02), (-1.1, 2.55), (0.4, 2.72), (1.7, 2.52), (2.7, 1.96), (3.3, 1.20), (3.52, 0.55), (3.58, 0)])


def mesh(P, C, **mat):
    nr, na = P.shape[:2]; i = np.arange(nr * na).reshape(nr, na); a, b = i[:-1], i[1:]; return dict(v=P.reshape(-1, 3), f=np.stack([a, b, np.roll(b, -1, 1), np.roll(a, -1, 1)], -1).reshape(-1, 4), c=np.array(C).reshape(-1, 3), **mat)


# ---------------------------------------------------------------- the fruit


def skin(P, r, a):
    """Scurfy, cracked, faintly wrinkled at both ends."""
    x = P[..., 0]; f1, f2, _ = worley(P, 1.5, 3); g1, g2, _ = worley(P, 3.6, 8); h, _, i = worley(P, 2.6, 5); end = smooth(2.4, 5.0, np.abs(x)); k = clamp(r / 1.2)
    return k * (0.085 * fbm(P, 0.42, 3, 2) + 0.022 * noise(P, 2.6, 4) + 0.017 * noise(P, 6.5, 6) + 0.012 * noise(P, 13.0, 9) - 0.022 * smooth(0.10, 0.0, f2 - f1) - 0.012 * smooth(0.10, 0.0, g2 - g1) + 0.030 * smooth(0.20, 0.08, h) * (i > 0.45) + 0.030 * end * np.cos(a * 11 + 2 * noise(P, 0.8, 7)))


def skin_color(P):
    m = fbm(P, 0.38, 4, 12); c = mix('#9c8152', '#69502f', clamp(0.46 + 1.5 * m)); c = mix(c, '#7f8a55', 0.62 * smooth(0.02, 0.40, fbm(P, 0.30, 3, 25))); c = mix(c, '#a9622c', 0.52 * smooth(0.10, 0.50, fbm(P, 0.55, 3, 33)))
    c = mix(c, '#cbbb93', 0.58 * smooth(0.04, 0.40, fbm(P, 3.4, 3, 15) + 0.5 * m)); c = mix(c, '#4d3a26', 0.55 * smooth(0.14, 0.42, fbm(P, 5.0, 2, 19))); f1, f2, _ = worley(P, 1.5, 3); g1, g2, _ = worley(P, 3.6, 8); c = mix(c, '#5c4127', 0.55 * smooth(0.075, 0.0, f2 - f1) + 0.30 * smooth(0.07, 0.0, g2 - g1)); h, _, i = worley(P, 2.6, 5); return mix(c, '#dccfae', 0.70 * smooth(0.19, 0.09, h) * (i > 0.45))


def fruit(a0=0.0, a1=TAU, nv=720, flat=0.88, drop=0.0):
    def fn(U, V):
        a = a0 + V * (a1 - a0); x, r = FX(U), np.maximum(FR(U), 0); P = np.stack([x, r * np.cos(a), r * np.sin(a)], -1); r = r + skin(P, r, a) * smooth(0, 0.02, U) * smooth(0, 0.02, 1 - U); return x, r * np.cos(a), r * np.sin(a) * flat - drop
    return surface(fn, n_(520), n_(nv), lambda U, V, P: skin_color(P), close_v=a1 - a0 > 6, tag='fruit', gloss=0.16)


def lean(x, y, z):
    """The calyx tube curves up toward the reader, so its mouth shows. The outline on the paper hardly moves."""
    u = np.maximum(x - 4.95, 0); th = np.arctan(0.95 * u); return x - z * np.sin(th), y, z * np.cos(th) + 0.475 * u * u


def calyx(cut=False):
    """The tube of the calyx that stays on the tip of the berry: a shallow cup with a thick pale lip, torn here and there, and the old nectary on its floor."""
    prof = np.array([(4.80, 1.12), (5.02, 0.86), (5.30, 0.73), (5.64, 0.72), (5.94, 0.80), (6.05, 0.79), (6.07, 0.71), (6.00, 0.62), (5.86, 0.54), (5.76, 0.44), (5.73, 0.29), (5.78, 0.16), (5.80, 0.0)]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]); s /= s[-1]; X, Rr = PchipInterpolator(s, prof[:, 0]), PchipInterpolator(s, prof[:, 1]); a0, a1 = (math.pi, TAU) if cut else (0, TAU); top = s[6]
    def torn(a, x): D = np.stack([np.cos(a), np.sin(a), 0 * a], -1); return smooth(5.60, 6.00, x) * (0.10 * noise(D * 2.2, 1.0, 3) + 0.06 * noise(D * 5.2, 1.0, 5))
    def fn(U, V):
        a = a0 + V * (a1 - a0); x, r = X(U), np.maximum(Rr(U), 0); x = x + torn(a, x); r = r * (1 + 0.035 * noise(np.stack([x * 1.5, np.cos(a) * 3, np.sin(a) * 3], -1), 1.0, 8)) + 0.012 * np.cos(a * 14) * (U < top); return lean(x, r * np.cos(a), r * np.sin(a) * 0.95)
    def col(U, V, P): c = mix('#7d6442', '#4c3d2b', clamp(0.45 + noise(P, 2.4, 3))); c = mix(c, '#a08c66', 0.5 * smooth(0.12, 0.0, U)); c = mix(c, mix('#b8a070', '#9b8355', clamp(0.5 + noise(P, 3.0, 5))), smooth(top + 0.02, top + 0.16, U)); c = mix(c, '#dcc897', 0.90 * np.exp(-((U - top - 0.02) / 0.055) ** 2)); return mix(c, '#7d6b45', 0.70 * smooth(0.93, 0.97, U))
    out = [surface(fn, n_(170), n_(220), col, close_v=not cut, tag='calyx', gloss=0.2)]
    if cut:
        A = np.array([(X(t), Rr(t)) for t in np.linspace(s[1], top, 60)]); B = np.concatenate([[(5.08, 0.0)], [(X(t), Rr(t)) for t in np.linspace(1, top, 60)]]); arc = lambda q: np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); at = lambda q, u: [np.interp(u * arc(q)[-1], arc(q), q[:, k]) for k in (0, 1)]
        for sg in (-1, 1):          # the cut face of the cup: outer skin, solid tissue, floor and lip
            def wall(U, V, sg=sg): a = 0 * U + (0 if sg > 0 else math.pi); (xo, ro), (xi, ri) = at(A, U), at(B, U); x = lerp(xo, xi, V); return lean(x + torn(a, x), sg * lerp(ro, ri, V), 0 * U + 0.006)
            out.append(surface(wall, 60, 30, lambda U, V, P: ramp(V, [(0, '#5a4530'), (0.10, '#c9aa77'), (0.80, '#dcc492'), (1, '#b89c68')]) * (1 + 0.15 * noise(P, 7, 2))[..., None], tag='calyx', gloss=0.1))
    return out


BLUE = [(0, '#eedaa4'), (0.16, '#e4debb'), (0.33, '#adc6cb'), (0.50, '#6d97c3'), (0.66, '#3560ad'), (0.82, '#24438f'), (1, '#1a2a66')]


def ring(x, hi, lo, n):
    p = np.concatenate([np.stack([x, hi], -1), np.stack([x, -lo], -1)[::-1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); t = np.linspace(0, s[-1], n, endpoint=False); return np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], -1)


def outline(n):
    U = np.linspace(0, 1, 1400); x, r = FX(U), np.maximum(FR(U), 0); w = smooth(0, 0.02, U) * smooth(0, 0.02, 1 - U); f = lambda s: r + skin(np.stack([x, s * r, 0 * x], -1), r, 0 * x + (0 if s > 0 else math.pi)) * w; return ring(x, f(1), f(-1), n)


GEL = -0.21                                             # level of the pulp between the seeds, under the cut face


def flat_seeds():
    """Where the seeds lie: flat ovals about a centimeter long, overlapping like coins that have slid, on both sides of the pale core."""
    rng = np.random.default_rng(8); U = np.linspace(0, 1, 500); cx, cr = CX(U), np.maximum(CR(U), 0); o = np.argsort(cx); ri = lambda x: np.interp(x, cx[o], cr[o], left=0, right=0); L, Q = [], []
    for _ in range(9000):
        x, y = rng.uniform(-3.2, 3.25), rng.uniform(-2.5, 2.5); w = float(ri(x))
        if not 0.33 < abs(y) < w - 0.42: continue
        if all(((x - a) / 0.47) ** 2 + ((y - c) / 0.70) ** 2 > 1 for a, c in Q): Q.append((x, y))
    for x, y in sorted(Q):
        sg, k = np.sign(y), abs(y) / max(float(ri(x)), 0.5); az = sg * (12 + 34 * k) + rng.normal() * 8 + sg * k * x * 9; tip = 21 + rng.normal() * 2.5; z = GEL + 0.04 + 0.04 * rng.random()
        if rng.random() < 0.13: tip, z = 7 + rng.random() * 5, z + 0.17          # slipped flat, broad face up
        g = 0.90 + 0.18 * rng.random(); L.append((np.array([x, y, z]), rot(0, 0, az) @ rot(rng.normal() * 4, tip, 0), np.array([0.41 * g, 0.545 * g, 0.092]), rng.random()))
    return L


def flat_seed(c, R, rr, h, k):
    """One seed: two broad faces, a blunt rim, faint fibers, and a skin of blue where the pulp holds it."""
    keep = {}
    def fn(U, V):
        a = V * TAU; q = np.sin((1 - np.abs(2 * U - 1)) * math.pi / 2) ** 0.9; f = np.where(U < 0.5, 1, -1) * np.maximum(1 - q ** 4.8, 0) ** 0.31; rho = q * (1 + 0.045 * np.cos(2 * a + k) + 0.035 * np.cos(3 * a + 2.3 * k)); l = np.stack([rho * np.cos(a) * (1 + 0.10 * np.sin(a)), rho * np.sin(a), f], -1); Q = np.stack([l[..., 0] * 3, l[..., 1] * 1.2, f + k * 1.7], -1); l[..., 2] = f * (1 - 0.22 * np.exp(-(rho / 0.45) ** 2)) + 1.1 * (l[..., 0] ** 2 - 0.6 * l[..., 1] ** 2) * (h - 0.5) + 0.22 * noise(Q, 1.0, 2); keep.update(Q=Q, rho=q, l0=l[..., 0], l1=l[..., 1]); p = (l * rr) @ R.T + c; return p[..., 0], p[..., 1], p[..., 2]
    def col(U, V, P):
        n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; n = n * np.sign(n[..., 2:] + 1e-9); fib = noise(keep['Q'] * (2.2, 1, 1), 1.0, 5); q = mix('#f1e2b9', '#d0a86a', clamp(h * 0.85 + 0.40 * fib)); line = noise(np.stack([keep['l0'] * 11, keep['l1'] * 1.3, 0 * U + k], -1), 1.0, 9); q = mix(q, '#a9814c', 0.50 * smooth(0.22, 0.42, line) * smooth(0.86, 0.70, keep['rho'])); q = mix(q, '#8f6a3c', 0.75 * np.exp(-((keep['rho'] - 0.80) / 0.040) ** 2) * (U < 0.5)); q = mix(q, '#f9efd2', 0.60 * smooth(0.86, 0.94, keep['rho'])); q = mix(q, '#5b7db6', clamp(0.80 * smooth(GEL + 0.13, GEL - 0.02, P[..., 2] + 0.05 * noise(P, 3.0, 8)) + 0.45 * smooth(0.10, 0.45, fbm(P, 1.3, 3, 61)))); return mix(q, '#fffaf0', 0.60 * smooth(0.984, 0.994, (n @ R0.T) @ HALF + 0.004 * noise(P, 5, 3)))
    return surface(fn, max(16, n_(34)), max(24, n_(56)), col, close_v=True, tag=f'seed{k}', gloss=0.42)


def cut_fruit():
    O = outline(n_(1500)); U = np.linspace(0, 1, 900); K = ring(CX(U), np.maximum(CR(U), 0), np.maximum(CR(U), 0), 2400); u = np.linspace(0, 1, n_(470))[:, None, None] ** 0.88; XY = u * O[None]; sh = XY.shape[:2]; x, y = XY[..., 0], XY[..., 1]; P = np.stack([x, y, 0 * x], -1)
    d, ix = cKDTree(O).query(XY.reshape(-1, 2)); d = d.reshape(sh); arc = ix.reshape(sh) * np.hypot(*np.diff(O, axis=0).T).mean(); q = XY + 0.09 * np.stack([noise(P, 0.9, 3), noise(P, 0.9, 8)], -1); e = cKDTree(K).query(q.reshape(-1, 2))[0].reshape(sh); cx = CX(U); o = np.argsort(cx); e = e * np.where(np.abs(q[..., 1]) < np.interp(q[..., 0], cx[o], np.maximum(CR(U), 0)[o], left=-1, right=-1), 1, -1); out = np.maximum(-e, 0)
    # flesh: firm, cream, gritty, with veins. The blue creeps in from the cut rim and out from the seeds.
    grit = fbm(P, 3.0, 4, 5); cloud = fbm(P, 0.75, 4, 17); vein_c = arc * 1.55 + 0.9 * noise(P, 0.7, 23); vn = np.exp(-((vein_c - np.round(vein_c)) / 0.085) ** 2) * smooth(0.12, 0.5, d) * smooth(-0.45, 0.10, noise(np.stack([np.round(vein_c) * 3.1, d * 1.2, 0 * d], -1), 1.0, 4))
    front = out * (1.0 - 0.75 * cloud - 0.45 * vn); b_in = 1.30 * np.exp(-(np.maximum(front, 0) / 0.50) ** 1.25); b_out = 1.08 * np.exp(-(np.maximum(d * (1 - 0.8 * cloud) - 0.03, 0) / 0.21) ** 1.1); isle = 0.42 * smooth(0.16, 0.52, fbm(P, 0.62, 3, 41)); blue = clamp(np.maximum(b_in, b_out) + isle * (1 - np.maximum(b_in, b_out)) + 0.20 * vn * smooth(1.3, 0.1, out) + 0.10 * grit * smooth(0.05, 0.3, b_in + b_out))
    c = ramp(blue, BLUE); c = c * (1 + 0.09 * grit)[..., None]; c = mix(c, '#cdb67c', 0.34 * vn * (1 - blue)); g, _, i = worley(P, 5.5, 6); c = mix(c, '#fff8e2', 0.55 * smooth(0.24, 0.10, g) * (i > 0.4) * (1 - blue)); c = mix(c, skin_color(P * (1, 1, 1)), smooth(0.115, 0.075, d)); z = 0.028 * grit - 0.035 * vn - 0.05 * smooth(0.12, 0.0, d) - 0.05 * smooth(-0.10, 0, e)
    # the pulp round the seeds: a pale skin close to each one, blue in the seams between them, a pale core along the middle
    S = flat_seeds(); t = np.linspace(0, TAU, 72, endpoint=False); D = np.stack([np.cos(t), np.sin(t), 0 * t], -1); m = e > -0.1; w = np.stack([x[m], y[m]], -1) + 0.04 * np.stack([noise(P[m], 2.2, 51), noise(P[m], 2.2, 53)], -1); dist = cKDTree(np.concatenate([((D * rr) @ R.T + cc)[:, :2] for cc, R, rr, _ in S])).query(w)[0]
    for cc, R, rr, _ in S: dist[np.linalg.norm((w - cc[:2]) @ np.linalg.inv(R[:2, :2] * rr[:2]).T, axis=1) < 1] = 0
    near = np.full(sh, 9.0); near[m] = dist; core = np.exp(-(y / (0.17 + 0.05 * noise(P, 1.1, 3))) ** 2) * smooth(3.55, 2.9, np.abs(x)); strand = noise(P * (0.35, 2.6, 1), 2.0, 9); gel = GEL + 0.04 * fbm(P, 1.6, 3, 7) + 0.07 * np.exp(-(near / 0.06) ** 2) * (near > 0) + 0.06 * core + 0.03 * core * strand + 0.12 * smooth(0.22, 0.0, e); z = np.where(e > 0, gel * smooth(0, 0.05, e), z)
    seam = smooth(0.03, 0.20, near + 0.04 * fbm(P, 2.4, 3, 31)); gb = clamp(0.60 + 0.42 * seam + 0.22 * fbm(P, 1.4, 3, 13) - 0.40 * core * (0.8 + 0.6 * strand)); gc = ramp(gb, BLUE); gc = mix(gc, '#dfe6e8', 0.45 * smooth(0.10, 0.60, strand) * core); c = np.where((e > 0)[..., None], gc, c)
    # stalk traces entering the base
    lat = y / (0.30 + 0.33 * (x + 5.3).clip(0, 9)); tr = smooth(-3.0, -4.2, x) * np.exp(-lat ** 2) * smooth(-0.05, 0.55, noise(np.stack([x * 0.4, lat * 3.6, 0 * x], -1), 1.0, 9) + 0.2) * (d > 0.12); c = mix(c, c * np.array([0.80, 0.74, 0.62]), 0.55 * tr * (e < 0) * (1 - 0.6 * blue)); return [mesh(np.stack([x, y, z], -1), c, tag='cut', gloss=0.42, sss=0.05)] + [flat_seed(*q, k) for k, q in enumerate(S)]


# ---------------------------------------------------------------- twig, stalk, leaf


def limb(path, radius, tag, colors, seed=0, cut=None, nu=260, nv=90, rough=1.0, lent=True):
    """Bark-covered limb along a path. cut = (t, normal) slices the far end and closes it with end grain."""
    p = np.array(path, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s /= s[-1]; cs = CubicSpline(s, p); L = np.linalg.norm(np.diff(cs(np.linspace(0, 1, 80)), axis=0), axis=1).sum(); keep = {}
    def frame(t): T = cs(t, 1); T = T / np.linalg.norm(T, axis=-1, keepdims=True); A = np.cross(T, [0, 0, 1.0]); A /= np.linalg.norm(A, axis=-1, keepdims=True); return cs(t), T, A, np.cross(A, T)
    if cut: ct, n = cut; n = np.array(n, float); n /= np.linalg.norm(n); c1, T1, A1, B1 = (q[0] for q in frame(np.array([ct])))
    def fn(U, V):
        a = V * TAU; C, T, A, B = frame(U); r = radius(U); Q = np.stack([U * L * 1.4, np.cos(a) * r * 3.2, np.sin(a) * r * 3.2 + seed * 2.3], -1); bark = 0.09 * noise(Q * (0.45, 1.5, 1.5), 1.0, 3) + 0.06 * noise(Q, 2.4, 5) + 0.03 * noise(Q, 5.0, 7); g, _, i = worley(Q, 1.35, 4); r = r * (1 + rough * (bark + 0.09 * smooth(0.24, 0.10, g) * (i > 0.5))); keep['Q'], keep['g'], keep['i'] = Q, g, i
        P = C + r[..., None] * (np.cos(a)[..., None] * A + np.sin(a)[..., None] * B)
        if cut: d = np.maximum((P - c1) @ n, 0) / (T1 @ n); P = P - T1 * d[..., None]
        return P[..., 0], P[..., 1], P[..., 2]
    def col(U, V, P):
        Q = keep['Q']; c = mix(colors[0], colors[1], clamp(0.45 + 1.2 * noise(Q * (0.35, 1.6, 1.6), 1.0, 2))); c = mix(c, colors[2], 0.5 * smooth(0.1, 0.5, fbm(Q, 1.8, 3, 9))); return mix(c, '#d8cba6', 0.6 * smooth(0.24, 0.10, keep['g']) * (keep['i'] > 0.5) * lent)
    out = [surface(fn, n_(nu), n_(nv), col, close_v=True, tag=tag, gloss=0.18)]
    if cut:
        rr = float(radius(np.array([ct]))[0])
        def face(U, V): a = V * TAU; o = c1 + rr * 1.02 * (np.cos(a)[..., None] * A1 + np.sin(a)[..., None] * B1); o = o - T1 * ((((o - c1) @ n) / (T1 @ n))[..., None]); q = c1 + (o - c1) * U[..., None] + n * 0.015; return q[..., 0], q[..., 1], q[..., 2]
        out.append(surface(face, 40, 110, lambda U, V, P: ramp(U, [(0, '#a98a5a'), (0.13, '#b99a66'), (0.18, '#e9d6a8'), (0.60, '#dfc793'), (0.82, '#e6d09c'), (0.88, '#9c7c4e'), (1, '#6b5a42')]) * (1 + 0.09 * np.cos(V * TAU * 30) * smooth(0.2, 0.5, U))[..., None], close_v=True, tag=tag + ' end', gloss=0.1))
    return out


BARK = ('#8d7f66', '#5e5140', '#a9a08a')
BASE = np.array([*(C0 - 5.18 * R0[:2, 0]), ZC - 0.78])


def branch():
    stalk = limb([BASE + np.array([0.02, -0.55, 0]), BASE + np.array([0.12, 0.55, 0.05]), BASE + np.array([0.42, 1.55, 0.0]), (0.02, 6.35, 1.05)], lambda t: 0.44 + 0.13 * np.exp(-((t - 0.16) / 0.12) ** 2) - 0.05 * np.sin(t * 3) + 0.05 * np.sin(t * 9) ** 2, 'stalk', BARK, 1)
    twig = limb([(1.05, 6.05, 0.95), (0.35, 6.30, 1.0), (-0.75, 6.62, 1.0), (-2.2, 7.25, 0.95), (-3.7, 8.25, 0.9), (-4.6, 9.0, 0.9)], lambda t: 0.30 + 0.24 * smooth(0.0, 0.30, t) + 0.07 * np.exp(-((t - 0.30) / 0.03) ** 2) + 0.06 * np.exp(-((t - 0.52) / 0.022) ** 2) + 0.05 * np.exp(-((t - 0.72) / 0.02) ** 2), 'twig', BARK, 5, cut=(0.86, (-0.62, 0.30, 0.72)))
    bud = move(lathe([(0, 0), (0.02, 0.22), (0.25, 0.27), (0.62, 0.17), (0.98, 0.04), (1.02, 0)], 80, 80, lambda U, V, P: mix('#8a8a4e', '#5d6b35', clamp(U + 0.5 * noise(P, 3, 2))), lambda P, a, t: 0.02 * np.cos(a * 2) - 0.03 * np.exp(-(np.abs(np.sin(a)) / 0.12) ** 2), tag='stipule', gloss=0.3), rot(0, 0, -14), (1.0, 6.06, 0.95)); return stalk + twig + [bud]


def leaf():
    """Obovate, glossy, with about fifteen pairs of sunken side veins that arch up near the margin."""
    L, W, N = 11.8, 5.8, 15.5; t = np.linspace(0, 1, 400); th = np.radians(-45 - 28 * t); D = np.stack([np.cos(th), np.sin(th)], -1); path = np.concatenate([[[0, 0]], np.cumsum((D[1:] + D[:-1]) / 2 * (L / 399), 0)]) + (1.05, 5.55); half = PchipInterpolator([0, 0.05, 0.13, 0.24, 0.38, 0.52, 0.64, 0.72, 0.80, 0.87, 0.925, 0.962, 0.985, 1.0], np.array([0.05, 0.09, 0.20, 0.40, 0.68, 0.90, 0.99, 1.0, 0.94, 0.78, 0.55, 0.28, 0.09, 0.0])); keep = {}
    def fn(U, V):
        u, s = U ** 0.97, V * 2 - 1; q = np.abs(s); cx, cy = np.interp(u, t, path[:, 0]), np.interp(u, t, path[:, 1]); a = np.interp(u, t, th); h = W / 2 * half(u) * (1 + 0.010 * np.sin(u * 34 + 2 * (s > 0)) + 0.014 * np.sin(u * 13 + 1.3 * (s > 0))); y = s * h; X, Y = cx - np.sin(a) * y, cy + np.cos(a) * y; P2 = np.stack([X, Y, 0 * X], -1)
        ph = (u - 0.125 * q ** 1.2 - 0.055 * q ** 5) * N + 0.35 * (s > 0) + 0.10 * noise(P2, 0.6, 3); fr = ph - np.round(ph); v = np.exp(-(fr / 0.060) ** 2) * smooth(0.99, 0.84, q) * smooth(0.015, 0.05, u); bulge = np.abs(np.cos(math.pi * fr)) ** 0.8; bulge = np.where(np.abs(fr) < 0.5, np.sin(np.abs(fr) * math.pi) ** 0.75, 1); mid = np.exp(-(y / 0.075) ** 2); keep.update(v=v, mid=mid, u=u, s=s, fr=fr, q=q, y=y)
        z = 0.42 + 1.05 * np.sin(clamp(u * 0.92 + 0.10) * math.pi) + 0.30 * q ** 1.3 * h / 3 + 0.19 * q ** 3 * np.sin(u * 15 + 2.2 * (s > 0)) * half(u) + 0.115 * bulge * (1 - q ** 5) * smooth(0, 0.10, q) * smooth(0.02, 0.16, u) - 0.050 * v - 0.17 * np.exp(-(y / 0.20) ** 2) + 0.17 * mid + 0.022 * noise(P2, 3.0, 5) + 0.07 * fbm(P2, 0.6, 2, 9); return X, Y, z
    def col(U, V, P):
        P2 = P * (1, 1, 0); c = mix('#3f7a3c', '#24542f', clamp(0.45 + 1.2 * fbm(P2, 0.55, 4, 7))); c = mix(c, '#7f9a3f', 0.40 * smooth(0.12, 0.5, fbm(P2, 0.42, 3, 21))); c = mix(c, '#6fa062', 0.38 * smooth(0.55, 0.95, np.abs(keep['fr']) * 2) * (1 - keep['q'] ** 4)); f1, f2, _ = worley(P2, 2.7, 3); c = mix(c, '#79a45d', 0.36 * smooth(0.075, 0.0, f2 - f1)); c = mix(c, '#c3d08a', clamp(0.74 * keep['v'])); c = mix(c, '#dcdc9c', clamp(1.1 * keep['mid'])); c = mix(c, '#a9b45c', 0.55 * smooth(0.965, 1.0, keep['q'])); n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; n = n * np.sign(n[..., 2:]); sheen = smooth(0.955, 0.992, n @ HALF + 0.012 * noise(P2, 1.6, 31)) * (1 - keep['v']) * (1 - keep['mid']); c = c * (1 + 0.10 * noise(P2, 5.0, 3))[..., None]; return mix(c, '#d3e4c6', 0.42 * sheen)
    pet = tube([(0.35, 6.18, 1.0), (0.72, 5.86, 0.95), (1.12, 5.50, 0.78)], lambda t: 0.17 - 0.05 * t, 70, 18, lambda U, V, P: mix('#9aa65a', '#7d8a48', U), 'petiole', gloss=0.3); return [surface(fn, n_(620), n_(300), col, tag='leaf', gloss=0.52), pet]


# ---------------------------------------------------------------- the juice


BARE = '#d8d8d8'                                        # this gray prints exactly as the paper does


def stain():
    """Juice that has soaked into the paper. Clear when it leaves the fruit, blue-black within hours. It dries from the edge inward, so
    the rim is darkest; where it was thickest the middle is dark too. It is as flat as the paper and has no contour."""
    x0, x1, y0, y1 = 3.2, 9.6, -9.1, -5.4
    def fn(U, V): return lerp(x0, x1, U), lerp(y1, y0, V), 0 * U + 0.004
    def col(U, V, P):
        q = P * (1, 1, 0) - (1.0, -0.1, 0); w = q + 0.16 * np.stack([fbm(q, 0.9, 3, 3), fbm(q, 0.9, 3, 9), 0 * U], -1) + 0.030 * np.stack([fbm(q, 5.0, 3, 13), fbm(q, 5.0, 3, 19), 0 * U], -1); inside = np.full(U.shape, -9.0)
        for bx, by, r in [(4.75, -6.95, 0.95), (5.80, -6.70, 0.84), (4.05, -7.30, 0.62), (6.62, -6.98, 0.56), (5.25, -7.60, 0.58)]: inside = np.logaddexp(inside * 9, (r - np.hypot(w[..., 0] - bx, w[..., 1] - by)) * 9) / 9
        for bx, by, r in [(2.72, -7.22, 0.20), (3.10, -7.86, 0.10), (7.66, -6.22, 0.15), (7.38, -7.94, 0.12), (3.12, -6.50, 0.07), (7.95, -6.52, 0.06), (6.62, -8.10, 0.08), (2.98, -7.55, 0.045), (7.30, -6.02, 0.05)]: inside = np.maximum(inside, r - np.hypot(w[..., 0] - bx, w[..., 1] - by))
        grain = fbm(q, 7.0, 3, 5); pool = fbm(q, 0.8, 3, 21); depth = 0.40 + 0.52 * smooth(0.05, 0.95, inside + 0.35 * pool) + 0.34 * np.exp(-((inside - 0.055) / 0.045) ** 2) + 0.13 * grain + 0.10 * pool; back = smooth(0.12, 0.45, noise(q, 0.75, 33)) * smooth(0.10, 0.35, inside); depth = depth - 0.22 * back
        c = ramp(clamp(depth), [(0, '#c9d3e2'), (0.22, '#a3b9da'), (0.45, '#6c8fca'), (0.65, '#3f62ac'), (0.85, '#2a428a'), (1, '#1f2f68')]); return mix(BARE, c, smooth(-0.012, 0.030, inside + 0.012 * grain))
    M = surface(fn, n_(560), n_(330), col, tag='juice', gloss=0.05); far = np.abs(M['c'] - hexrgb(BARE)).max(1) < 1e-3; f = M['f'][~far[M['f']].all(1)]; i, j = np.unique(f, return_inverse=True); return [dict(M, v=M['v'][i], f=j.reshape(f.shape), c=M['c'][i])]


def soak():
    """The press draws a contour round every object. A stain has none, so clear it from the line plate over the juice, and only there."""
    import atelier
    from PIL import Image
    from scipy.ndimage import binary_dilation, gaussian_filter
    press = atelier.maps
    if getattr(press, 'soaks', False): return
    def maps(P, out, tilt, ids, ink):
        press(P, out, tilt, ids, ink); mine = [v for k, v in ids.items() if k.startswith('juice')]
        if not mine: return
        ix = next(v for k, v in P.items() if k.lower().replace(' ', '') in ('indexob', 'objectindex')); on = np.isin(np.round(next(iter(ix.values()))), mine); keep = 1 - gaussian_filter(binary_dilation(on, iterations=5).astype(float), 1); L = np.asarray(Image.open(out + '.line.webp').convert('L'), float); Image.fromarray((L * keep + 0.5).astype(np.uint8)).save(out + '.line.webp', quality=82, method=6)
    maps.soaks = True; atelier.maps = maps


soak()


def snug(parts, guide, res=0.008):
    """Draw whatever overhangs the outline of the section back onto it, so the two views register."""
    from scipy.ndimage import binary_closing, binary_fill_holes, distance_transform_edt
    V = np.concatenate([m['v'][:, :2] for m in guide]); lo = V.min(0) - 0.6; ij = ((V - lo) / res).astype(int); M = np.zeros(ij.max(0) + int(0.6 / res), bool); M[ij[:, 0], ij[:, 1]] = True; M = binary_fill_holes(binary_closing(M, iterations=6)); near = distance_transform_edt(~M, return_distances=False, return_indices=True); out = []
    for m in parts: m = dict(m); v = m['v'].copy(); ij = np.clip(((v[:, :2] - lo) / res).astype(int), 0, np.array(M.shape) - 1); off = ~M[ij[:, 0], ij[:, 1]]; v[off, :2] = lo + (near[:, ij[off, 0], ij[off, 1]].T + 0.5) * res; m['v'] = v; out.append(m)
    return out


def edge(): return [dict(v=np.append(O, 0 * O[:, :1], 1)) for O in [outline(6000)]]
def back(): return snug([fruit(math.pi, TAU, 220, 0.88, 0.03)], edge()) + calyx(True)          # what stays on the paper behind the cut face
def whole(): return branch() + leaf() + stain() + [move(m, R0, (*C0, ZC - 0.4)) for m in snug([fruit()], edge()) + calyx()], FRAME          # set a little lower than the section to keep its shadow short
def section(): return branch() + leaf() + stain() + [move(m, R0, (*C0, ZC)) for m in cut_fruit() + back()], FRAME
