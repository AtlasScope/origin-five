"""Clitoria ternatea L. One flower, front view, with a leaf and a young pod.
Section: the banner cut away on the right to show wings, keel, stamens and ovary."""
from atelier import *
FRAME = (0.0, 1.74, 10.0, 1.26)
BLUE = [(0, '#5a62d6'), (0.45, '#3a40bd'), (0.8, '#2a2b9c'), (1, '#23207f')]
A = 2.0  # half angle of the banner fan, radians


def banner(cut=False):
    def outline(a):
        k = np.abs(a / A); return 5.05 * (0.46 + 0.54 * np.cos(np.minimum(k * 1.5, 1.5)) ** 0.62) * (1 - 0.50 * smooth(0.74, 1.02, k)) * (1 + 0.022 * np.sin(a * 5 + 0.6) + 0.016 * np.sin(a * 12 + 2)) - 0.36 * np.exp(-(a / 0.11) ** 2)
    def vein(a, r):
        w = a + 0.05 * np.sin(r * 2.2 + a * 3); q = w / A * 11; n1 = np.exp(-((q - np.round(q)) / 0.075) ** 2); q2 = w / A * 22 + 0.5; n2 = np.exp(-((q2 - np.round(q2)) / 0.10) ** 2) * smooth(0.35, 0.6, r); q3 = w / A * 44 + 0.25; n3 = np.exp(-((q3 - np.round(q3)) / 0.15) ** 2) * smooth(0.62, 0.85, r); return np.maximum(n1, np.maximum(n2 * 0.8, n3 * 0.55))
    def fn(U, V):
        a = (V * 2 - 1) * A
        if cut: a = np.minimum(a, 0.10)
        r = U ** 0.8; R = outline(a) * r; x, y = np.sin(a) * R * 0.84, -np.cos(a) * R * 1.08 + 1.62
        ruff = r ** 5 * (0.30 * np.sin(a * 6.5 + 0.9) + 0.20 * np.sin(a * 12 + 2.2) + 0.11 * np.sin(a * 23))
        z = 0.42 + 0.95 * smooth(0, 0.6, r) - 0.62 * smooth(0.62, 1, r) + ruff - 0.20 * np.exp(-(a / 0.16) ** 2) * smooth(0.1, 0.5, r) + 0.05 * fbm(np.stack([x, y, 0 * x], -1), 0.8, 3); fn.v = vein(a, r); fn.a, fn.r = a, r; return x, y, z + 0.022 * fn.v
    def col(U, V, P):
        a, r = fn.a, fn.r; base = ramp(r, BLUE); st = noise(np.stack([a * 9, r * 1.6, 0 * r], -1), 1.0, 3) * 0.17 + noise(np.stack([a * 26, r * 2.2, 0 * r], -1), 1.0, 5) * 0.10
        d = np.sqrt((np.sin(a) * r / 0.235) ** 2 + ((np.cos(a) * r - 0.26) / 0.40) ** 2) + st; th = 1 - smooth(0.62, 1.12, d); pale = mix('#fbf6d8', '#e9dc86', clamp(1.15 - d * 1.35)); c = base * (1 - th[..., None]) + pale * th[..., None]
        dark = fn.v * (0.42 * (1 - th) + 0.20 * th); vc = hexrgb('#171560') * (1 - th[..., None]) + hexrgb('#7f7bc4') * th[..., None]; c = c * (1 - dark[..., None]) + vc * dark[..., None]; return c * (1 + 0.14 * fbm(P, 1.1, 3))[..., None]
    return surface(fn, 230, 520, col, tag='banner', gloss=0.18, sss=0.08)


def petal(side, L=2.15, W=1.28, spread=21, lift=1.02):
    def c(U, V, P): return mix(ramp(U, [(0, '#f3efe0'), (0.22, '#b9b6ea'), (0.42, '#3c42c0'), (1, '#262595')]), '#16145c', 0.0 * U)
    b = blade(L, W, (120, 70), (0.64, 1.7), 1.6, 0.30 * 1, -0.55, 0.05, 2, 7, 28, c, '#191765', True, seed=side + 3, thickness_tag=f'wing{side}', gloss=0.18)
    return move(b, rot(0, 0, -90 + side * spread) @ rot(0, -17, 0) @ rot(side * 30, 0, 0), (side * 0.13, 1.38, lift + (side > 0) * 0.07))  # tips lean toward the reader, clear of the banner


def keel(cut=False):
    p = [(0, 1.45, 0.95), (0.02, 0.85, 1.38), (0.04, 0.38, 1.62), (0.05, 0.12, 1.98)]
    return tube(p, lambda t: 0.21 * np.sin(clamp(t * 0.92 + 0.08) * math.pi) ** 0.6 + 0.02, 90, 26, lambda U, V, P: mix('#f6f3e2', '#cfd8a8', smooth(0.5, 1, U)), 'keel', gloss=0.3)


def stamens():
    out = []
    for k in range(10):
        a = (k - 4.5) / 4.5; e = np.array([0.80 * a + 0.05, -0.52 - 0.22 * (1 - a * a) + 0.05 * (k % 2), 2.02 + 0.28 * (1 - a * a)]); pts = [(0.05 * a, 1.42, 1.05), (0.16 * a, 0.7, 1.5), (0.40 * a + 0.03, 0.02, 1.86), tuple(e)]
        out.append(tube(pts, 0.034, 60, 10, '#f7f3e2', f'filament{k}')); out.append(ellipsoid(e + (0, -0.05, 0.02), (0.065, 0.12, 0.06), rot(0, 0, a * 28), '#dcb95a', n=22, tag=f'anther{k}'))
    ov = tube([(0.02, 1.38, 1.12), (0.05, 0.8, 1.62), (0.02, 0.1, 2.02), (0.0, -0.42, 2.26)], lambda t: 0.085 * (1 - 0.55 * t) + 0.012, 80, 18, lambda U, V, P: mix('#a9bd72', '#e7ecc6', U), 'style'); return out + [ov, ellipsoid((0.0, -0.50, 2.28), (0.06, 0.10, 0.05), None, '#eef0d2', n=20, tag='stigma')]


def calyx():
    out = [tube([(0, 1.30, 0.62), (-0.04, 1.95, 0.55), (-0.10, 2.65, 0.50)], lambda t: 0.40 - 0.17 * t, 80, 30, lambda U, V, P: mix('#7f9d4c', '#5f8238', U) * (1 + 0.10 * np.cos(V * TAU * 10))[..., None], 'calyx')]
    for k, a in enumerate((-62, -30, 6, 38, 66)): out.append(move(blade(1.18, 0.42, (60, 26), (0.34, 1.0), 1.4, 0.25, 0.3, 0.02, 1, 5, 25, '#7c9b48', '#a9c176'), rot(0, 0, -90 + a) @ rot(0, -12, 0), (0.30 * math.sin(math.radians(a)), 1.52, 0.34)))
    for s in (-1, 1): out.append(move(blade(0.78, 0.66, (50, 36), (0.5, 1.5), 1.8, 0.2, 0.3, 0.03, 1, 6, 40, '#86a552', '#b4c983'), rot(0, 0, 90 + s * 58), (-0.10, 2.62, 0.55)))
    return out


def leaf():
    out = [tube([(-4.55, 2.55, 0.26), (-3.1, 3.30, 0.30), (-1.6, 3.28, 0.36), (-0.12, 2.78, 0.44), (1.9, 3.12, 0.36), (3.4, 4.25, 0.32), (4.35, 6.0, 0.30)], 0.078, 220, 14, '#6d8440', 'vine'),
           tube([(-1.75, 3.28, 0.36), (-1.95, 4.15, 0.42), (-1.74, 5.15, 0.44), (-1.24, 6.02, 0.40)], 0.052, 120, 12, '#6d8440', 'rachis')]
    G = [('#4f7f3b', '#8fb06a'), ('#477637', '#86a862')]
    for k, (x, y, a, L) in enumerate([(-1.93, 4.25, 168, 2.45), (-1.90, 4.35, 16, 2.55), (-1.74, 5.22, 152, 2.30), (-1.68, 5.28, 24, 2.40), (-1.22, 6.05, 64, 1.90)]):
        c, vc = G[k % 2]; out.append(move(blade(L, L * 0.60, (150, 90), (0.48, 1.35), 1.5, 0.07, 0.35, 0.035, 2, 9, 48, c, vc, True, seed=k * 2.3, thickness_tag=f'leaf{k}'), rot(0, 0, a) @ rot(6 * (-1) ** k, 0, 0), (x, y, 0.26 + 0.26 * (k // 2))))  # each pair lies above the one below it
    return out


def pod():
    def fn(U, V):
        x = U * 5.6; w = 0.43 * np.sin(clamp(U / 0.10) * math.pi / 2) * np.sin(clamp((1 - U) / 0.16) * math.pi / 2) ** 0.8 + 0.018; a = V * TAU; q = (x - 0.5) / 0.62; sd = np.exp(-((q - np.round(q)) / 0.30) ** 2) * smooth(0.06, 0.14, U) * smooth(0.97, 0.88, U); y = np.cos(a) * w; z = np.sin(a) * (0.10 + 0.085 * sd) * (w / 0.45); c = 0.10 * np.sin(U * 2.6) * 5; fn.sd = sd; return x, y - c, z + 0.16
    return move(surface(fn, 300, 44, lambda U, V, P: mix(mix('#a9b266', '#c9b877', smooth(0.3, 1, U) * 0.8), '#7d8a45', 0.45 * fn.sd) * (1 + 0.12 * fbm(P, 2.2, 3))[..., None], close_v=True, tag='pod', gloss=0.3), rot(0, 0, -86), (3.62, 4.30, 0.10))


def whole(): return leaf() + [pod()] + calyx() + [banner(), keel(), petal(-1), petal(1)], FRAME
def section(): return leaf() + [pod()] + calyx() + [banner(True), petal(-1)] + stamens(), FRAME
