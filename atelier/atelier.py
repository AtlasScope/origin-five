"""Origin Five specimen atelier.

Specimens are modeled as dense numpy surfaces with a color at every vertex, lit once
in Blender (Cycles, CPU) and exported as two small maps the browser prints as a
stipple engraving:

  <id>-<view>.wash.webp    RGBA  pigment color, alpha = coverage
  <id>-<view>.relief.webp  RGB   normal.x, normal.y, baked tone (key light, shadow, occlusion)
  <id>-<view>.line.webp    L     engraved contour

The plate is the XY plane, seen from +Z. The specimen lies on the paper (z = 0).
Units are centimeters of the real plant. Light comes from the upper left, the
convention in scientific illustration.
"""
import json, math, os, sys, tempfile, time
import numpy as np

try: import bpy
except ImportError: bpy = None

TAU = math.tau
OUT = os.environ.get('ATELIER_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))

# ---------------------------------------------------------------- numbers


def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0.0, b=1.0): return np.minimum(np.maximum(x, a), b)
def smooth(a, b, x):
    t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t)


def hexrgb(h):
    """sRGB hex to linear RGB."""
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def mix(c1, c2, t):
    """Mix two colors (each hex, RGB or per-vertex RGB) by a per-vertex amount."""
    c1 = hexrgb(c1) if isinstance(c1, str) else np.asarray(c1); c2 = hexrgb(c2) if isinstance(c2, str) else np.asarray(c2)
    t = np.asarray(t)[..., None]; return c1 * (1 - t) + c2 * t


def ramp(t, stops):
    """Color ramp: stops = [(0, '#hex'), (0.4, '#hex'), ...]."""
    t = np.asarray(t); xs = [s[0] for s in stops]; cs = np.array([hexrgb(s[1]) for s in stops])
    return np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], -1)


_perm = np.random.default_rng(7).permutation(256); _perm = np.concatenate([_perm] * 3)
_grad = np.random.default_rng(8).normal(size=(256, 3)); _grad /= np.linalg.norm(_grad, axis=1, keepdims=True)


def noise(P, freq=1.0, seed=0):
    """Gradient noise, about -1..1. P has shape (..., 3)."""
    p = np.asarray(P, float) * freq + seed * 17.13; i = np.floor(p).astype(int); f = p - i; u = f * f * f * (f * (f * 6 - 15) + 10); i &= 255; out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                g = _grad[_perm[_perm[_perm[i[..., 0] + dx] + i[..., 1] + dy] + i[..., 2] + dz]]
                d = g[..., 0] * (f[..., 0] - dx) + g[..., 1] * (f[..., 1] - dy) + g[..., 2] * (f[..., 2] - dz)
                w = (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2]); out = out + w * d
    return out * 1.6


def fbm(P, freq=1.0, octaves=4, seed=0, gain=0.5):
    a, s, n = 1.0, 0, 0
    for o in range(octaves): s = s + a * noise(P, freq * 2 ** o, seed + o * 3); n += a; a *= gain
    return s / n


def worley(P, freq=1.0, seed=0, jitter=1.0):
    """Cellular noise. Returns F1, F2, cell id in 0..1. Use for scales, vesicles, tubercles."""
    p = np.asarray(P, float) * freq + seed * 5.37; c = np.floor(p).astype(int); f1 = np.full(p.shape[:-1], 9.0); f2 = f1.copy(); idv = np.zeros(p.shape[:-1])
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                q = c + (dx, dy, dz); h = _perm[_perm[_perm[q[..., 0] & 255] + (q[..., 1] & 255)] + (q[..., 2] & 255)]
                o = np.stack([_perm[h], _perm[h + 1], _perm[h + 2]], -1) / 255.0; d = np.linalg.norm(q + 0.5 + (o - 0.5) * jitter - p, axis=-1)
                n1 = d < f1; f2 = np.where(n1, f1, np.minimum(f2, d)); idv = np.where(n1, _perm[h + 3] / 255.0, idv); f1 = np.where(n1, d, f1)
    return f1, f2, idv


def rot(ax=0, ay=0, az=0):
    """Rotation matrix from degrees, applied x then y then z."""
    a, b, c = np.radians([ax, ay, az]); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X


# ---------------------------------------------------------------- meshes
# A mesh is a dict {v: (n,3), f: (m,4) or (m,3), c: (n,3) linear rgb, tag: str, gloss, sss}


def surface(fn, nu=200, nv=200, color='#888888', close_u=False, close_v=False, tag='body', **mat):
    """Parametric surface. fn(u, v) returns (x, y, z) arrays for u, v grids in 0..1.
    color is a hex, or fn(u, v, P) returning linear RGB."""
    u = np.linspace(0, 1, nu, endpoint=not close_u); v = np.linspace(0, 1, nv, endpoint=not close_v); U, V = np.meshgrid(u, v, indexing='ij')
    P = np.stack(np.broadcast_arrays(*fn(U, V)), -1).astype(float); C = np.broadcast_to(hexrgb(color), P.shape) if isinstance(color, str) else np.broadcast_to(color(U, V, P), P.shape)
    idx = np.arange(nu * nv).reshape(nu, nv); a = idx if close_u else idx[:-1]; b = np.roll(idx, -1, 0) if close_u else idx[1:]
    def cols(q): return (q if close_v else q[:, :-1]), (np.roll(q, -1, 1) if close_v else q[:, 1:])
    a0, a1 = cols(a); b0, b1 = cols(b); F = np.stack([a0, b0, b1, a1], -1).reshape(-1, 4)
    return dict(v=P.reshape(-1, 3), f=F, c=np.array(C).reshape(-1, 3), tag=tag, **mat)


def lathe(profile, nu=260, nv=260, color='#888888', bump=None, squash=(1, 1), bend=None, tag='body', **mat):
    """Solid of revolution about X. profile = [(x, r), ...] smoothed by a spline.
    bump(P, ang, t) returns a radial offset in cm. bend(t) returns (dy, dz) for a curved axis."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(profile, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s /= s[-1]; fx, fr = PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1])
    def fn(U, V):
        x, r, a = fx(U), np.maximum(fr(U), 0), V * TAU; y, z = np.cos(a) * squash[0], np.sin(a) * squash[1]
        if bump is not None: r = r + bump(np.stack([x, r * y, r * z], -1), a, U) * smooth(0, 0.02, U) * smooth(0, 0.02, 1 - U)
        dy, dz = bend(U) if bend else (0, 0); return x, r * y + dy, r * z + dz
    return surface(fn, nu, nv, color, close_v=True, tag=tag, **mat)


def half_lathe(profile, face_color, face_height=None, nu=260, nv=160, color='#888888', bump=None, tag='body', face_tag='cut', nr=220, **mat):
    """The lower half of a lathe after a cut through its axis, plus the flat cut face at z = 0.
    face_color(x, y, rho, t) and face_height(x, y, rho, t): rho = 0 at the axis, 1 at the skin (signed by side); t = 0..1 along the axis."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(profile, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); s /= s[-1]; fx, fr = PchipInterpolator(s, p[:, 0]), PchipInterpolator(s, p[:, 1])
    def fn(U, V):
        x, r, a = fx(U), np.maximum(fr(U), 0), math.pi + V * math.pi; y, z = np.cos(a), np.sin(a)
        if bump is not None: r = r + bump(np.stack([x, r * y, r * z], -1), a, U) * smooth(0, 0.02, U) * smooth(0, 0.02, 1 - U)
        return x, r * y, r * z
    def face(U, V):
        k = V * 2 - 1; x, r = fx(U), np.maximum(fr(U), 0)
        if bump is not None: r = r + bump(np.stack([x, r * np.sign(k), 0 * x], -1), np.where(k < 0, math.pi, 0), U) * smooth(0, 0.02, U) * smooth(0, 0.02, 1 - U)
        y = k * r; return x, y, (face_height(x, y, k, U) if face_height else 0 * x)
    return [surface(fn, nu, nv, color, tag=tag, **mat), surface(face, nu, nr, lambda U, V, P: face_color(P[..., 0], P[..., 1], V * 2 - 1, U), tag=face_tag, **{**mat, **mat.get('face', {})})]


def tube(path, radius=0.1, nu=160, nv=20, color='#5b7a3a', tag='stem', caps=True, **mat):
    """Tube along points (k, 3). radius is a number or fn(t)."""
    from scipy.interpolate import CubicSpline
    p = np.array(path, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s /= s[-1]; cs = CubicSpline(s, p) if len(p) > 2 else (lambda t: p[0] + (p[1] - p[0]) * np.asarray(t)[..., None])
    t = np.linspace(0, 1, nu); C = cs(t); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; n = np.cross(T[0], [0.3, 0.2, 1.0]); n /= np.linalg.norm(n); N = []
    for k in range(nu): n = n - T[k] * n.dot(T[k]); n /= np.linalg.norm(n) + 1e-9; N.append(n)
    N = np.array(N); B = np.cross(T, N); r = radius(t) if callable(radius) else np.full(nu, float(radius))
    if caps: r = r * np.sqrt(clamp(np.minimum(t, 1 - t) * nu / 3 + 0.0))
    def fn(U, V):
        k = np.clip((U * (nu - 1)).round().astype(int), 0, nu - 1); a = V * TAU; q = C[k] + r[k][..., None] * (np.cos(a)[..., None] * N[k] + np.sin(a)[..., None] * B[k]); return q[..., 0], q[..., 1], q[..., 2]
    return surface(fn, nu, nv, color, close_v=True, tag=tag, **mat)


def ellipsoid(center=(0, 0, 0), radii=(1, 1, 1), R=None, color='#888888', bump=None, n=60, tag='seed', **mat):
    """Ellipsoid. bump(D) returns a relative radial offset from unit directions D."""
    R = np.eye(3) if R is None else R
    def fn(U, V):
        th, ph = U * math.pi, V * TAU; D = np.stack([np.cos(th), np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph)], -1); k = 1 + (bump(D) if bump is not None else 0) * np.sin(th) ** 0.5
        q = (D * np.asarray(k)[..., None] if np.ndim(k) else D * k) * np.array(radii); q = q @ R.T + np.array(center); return q[..., 0], q[..., 1], q[..., 2]
    return surface(fn, n, n, color, close_v=True, tag=tag, **mat)


def blade(length=5, width=2, n=(150, 90), shape=(0.45, 1.0), tip=1.0, cup=0.15, droop=0.4, wave=0.05, waves=3, veins=8, vein_angle=50, color='#4d7a35', vein_color=None, midrib=True, teeth=0, tooth_depth=0.05, seed=0, thickness_tag='leaf', **mat):
    """A leaf or petal lying along +X from the origin. shape = (position of widest point 0..1, fullness)."""
    m, full = shape
    def fn(U, V):
        x = U ** 0.95; k = np.where(x < m, x / m, (1 - x) / (1 - m)); w = np.sin(clamp(k) * math.pi / 2) ** (0.75 / full); w = w * np.where(x > m, clamp((1 - x) / (1 - m)) ** (0.18 * tip), 1); s = V * 2 - 1
        half = width / 2 * w
        if teeth: half = half * (1 - tooth_depth * (np.abs(((x * teeth) % 1) - 0.0)) * smooth(0.04, 0.12, x))
        y = s * half; X = x * length; az = math.tan(math.radians(vein_angle)); q = (x - np.abs(s) * half / length * (1 / az)) * veins; ridge = np.exp(-((q - np.round(q)) / 0.09) ** 2) * smooth(0, 0.15, np.abs(s)) * smooth(1.0, 0.8, np.abs(s))
        z = cup * width * np.abs(s) ** 1.6 * w - droop * length * 0.25 * x ** 2 + wave * width * np.sin(x * waves * TAU + seed) * np.abs(s) ** 2 * np.sign(s + 1e-9) + wave * 0.6 * width * noise(np.stack([X, y, 0 * X + seed], -1), 1.1 / max(width, 0.2)); z = z - 0.012 * width * ridge - 0.03 * width * np.exp(-(s / 0.05) ** 2) * midrib
        fn.ridge, fn.s, fn.x = ridge, s, x; return X, y, z
    def col(U, V, P):
        base = hexrgb(color) if isinstance(color, str) else color(U, V, P); vc = vein_color or None; base = np.broadcast_to(base, P.shape).copy(); base *= (1 + 0.16 * fbm(P + seed, 1.5, 3))[..., None]
        if vc: t = clamp(fn.ridge * 0.55 + np.exp(-(fn.s / 0.045) ** 2) * 0.9 * midrib); base = base * (1 - t[..., None]) + hexrgb(vc) * t[..., None]
        return base
    return surface(fn, n[0], n[1], col, tag=thickness_tag, **mat)


def section_disc(radius_fn, height_fn, color_fn, nr=260, na=420, z=0.0, axis_scale=(1, 1), tag='cut', **mat):
    """Cut face in the XY plane. radius_fn(angle) is the outline in cm. height_fn and color_fn take (x, y, rho, ang), rho = 0..1."""
    def fn(U, V):
        a = V * TAU; r = radius_fn(a) * U; x, y = r * np.cos(a) * axis_scale[0], r * np.sin(a) * axis_scale[1]; return x, y, z + height_fn(x, y, U, a)
    return surface(fn, nr, na, lambda U, V, P: color_fn(P[..., 0], P[..., 1], U, V * TAU), close_v=True, tag=tag, **mat)


def move(m, R=None, t=(0, 0, 0), s=1.0):
    m = dict(m); v = m['v'] * s; m['v'] = (v @ R.T if R is not None else v) + np.array(t); return m


def cut_below(m, z=0.0, keep='below'):
    """Drop every face above (or below) a plane z. Use for the half that stays after the knife."""
    m = dict(m); h = m['v'][m['f']][..., 2]; ok = (h <= z + 1e-6).all(1) if keep == 'below' else (h >= z - 1e-6).all(1); m['f'] = m['f'][ok]; return m


def clamp_to_plane(m, z=0.0):
    """Flatten everything above z onto the plane, giving a clean cut edge."""
    m = dict(m); v = m['v'].copy(); v[:, 2] = np.minimum(v[:, 2], z); m['v'] = v; return m


# ---------------------------------------------------------------- rendering


def render(meshes, out, frame, size=1000, samples=24, view_tilt=0.0, shadow=True, ink=1.0, quiet=True, table=None):
    """Render meshes. frame = (center_x, center_y, width_cm, aspect h/w). Writes maps and a preview.
    table = degrees: the object stands on a table seen from that far above, instead of lying on the paper.
    A mesh may carry 'dye', one number per vertex: how far the reader's color replaces the painted one."""
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.transparent_max_bounces = 4
    try: cy.denoiser = 'OPENIMAGEDENOISE'
    except TypeError: pass
    W = size; H = int(size * frame[3]); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'
    ids = {}
    for k, m in enumerate(meshes):
        me = bpy.data.meshes.new(f'm{k}'); v, f = m['v'].astype(np.float32), m['f']; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); n = f.shape[1]; me.loops.add(len(f) * n); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, len(f) * n, n, dtype=np.int32)); me.update(calc_edges=True); me.validate(clean_customdata=False)
        ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.concatenate([np.clip(m['c'], 0, 1), np.ones((len(v), 1))], 1).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), dtype=bool))
        o = bpy.data.objects.new(f'o{k}', me); sc.collection.objects.link(o); o.pass_index = ids.setdefault(m['tag'], len(ids) + 1); dyed = 'dye' in m
        if dyed: da = me.attributes.new('dye', 'FLOAT', 'POINT'); da.data.foreach_set('value', np.broadcast_to(np.asarray(m['dye'], np.float32), len(v)).copy())
        mt = bpy.data.materials.new(f'mat{k}'); mt.use_nodes = True; nt = mt.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'col'; nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 1 - m.get('gloss', 0.25); b.inputs['Transmission Weight'].default_value = m.get('clear', 0.0); b.inputs['Specular IOR Level'].default_value = 0.35
        if m.get('sss'): b.inputs['Subsurface Weight'].default_value = 0.6; b.inputs['Subsurface Radius'].default_value = (m['sss'],) * 3; b.inputs['Subsurface Scale'].default_value = 1.0
        if any('dye' in q for q in meshes):
            av = nt.nodes.new('ShaderNodeOutputAOV'); av.aov_name = 'dye'
            if dyed: rd = nt.nodes.new('ShaderNodeAttribute'); rd.attribute_name = 'dye'; nt.links.new(rd.outputs['Fac'], av.inputs['Value'])
        me.materials.append(mt)
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0), rotation=(math.radians(table - 90) if table is not None else 0, 0, 0)); g = bpy.context.object; g.is_shadow_catcher = True; g.pass_index = 0
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = frame[2] * max(1, frame[3]); cam.clip_end = 1000; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; a = math.radians(view_tilt); co.location = (frame[0], frame[1] - 200 * math.sin(a), 200 * math.cos(a)); co.rotation_euler = (a, 0, 0)
    ext = frame[2]
    for loc, e, sz in (((-0.9, 0.95, 1.25), 1.0, 0.55), ((1.2, -0.3, 1.2), 0.16, 1.4)):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e * 34 * ext * ext; l.size = sz * ext; lo = bpy.data.objects.new('l', l); sc.collection.objects.link(lo); lo.location = np.array(loc) * ext * 1.5 + np.array([frame[0], frame[1], 0]); d = np.array([frame[0], frame[1], 0]) - np.array(lo.location); from mathutils import Vector; lo.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 0.42
    vl = sc.view_layers[0]; vl.use_pass_normal = True; vl.use_pass_diffuse_color = True; vl.use_pass_object_index = True; vl.use_pass_z = True; vl.use_pass_ambient_occlusion = True
    if any('dye' in q for q in meshes): q = vl.aovs.add(); q.name = 'dye'; q.type = 'VALUE'
    tmp = tempfile.mktemp(suffix='.exr'); im = sc.render.image_settings
    try: im.media_type = 'MULTI_LAYER_IMAGE'
    except (AttributeError, TypeError): pass
    im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; sc.render.filepath = tmp
    if quiet: fd = os.dup(1); nul = os.open(os.devnull, os.O_WRONLY); os.dup2(nul, 1)
    bpy.ops.render.render(write_still=True)
    if quiet: os.dup2(fd, 1); os.close(nul)
    P = read_exr(tmp); os.unlink(tmp); maps(P, out, a, ids, ink); print(f'{os.path.basename(out)}: {W}x{H} {samples}spp in {time.time() - t0:.1f}s', flush=True)


def read_exr(path):
    import OpenEXR
    out = {}
    with OpenEXR.File(path, separate_channels=True) as f:
        for i, part in enumerate(f.parts):
            for k, c in part.channels.items():
                q = k.split('.'); name = q[-2] if len(q) > 1 else str(part.header.get('name', 'Combined')).split('.')[-1]; out.setdefault(name, {})[q[-1]] = np.array(c.pixels, dtype=np.float32)
    return out


def maps(P, out, tilt, ids, ink):
    from PIL import Image
    from scipy.ndimage import gaussian_filter, sobel
    key = {k.lower().replace(' ', ''): v for k, v in P.items()}
    def get(*names):
        for n in names:
            for k in key:
                if n in k: return key[k]
        raise KeyError(names, {k: list(v) for k, v in key.items()})
    comb, nor, dif, ix, z = get('combined'), get('normal'), get('diffcol', 'diffusecolor'), get('indexob', 'objectindex'), get('depth')
    A = np.clip(comb['A'], 0, 1); idx = np.round(list(ix.values())[0]); body = (idx > 0.5).astype(np.float32); alb = np.stack([dif[c] for c in 'RGB'], -1); N = np.stack([nor[c] for c in 'XYZ'], -1); ca, sa = math.cos(tilt), math.sin(tilt); ny = N[..., 1] * ca + N[..., 2] * sa; nx = N[..., 0]
    beauty = np.stack([comb[c] for c in 'RGB'], -1); lum = lambda x: x @ np.array([0.2126, 0.7152, 0.0722]); cov = gaussian_filter(body, 0.6)
    tone = lum(beauty) / np.maximum(lum(alb), 0.02); tone = np.where(body > 0, tone, 0); ref = np.percentile(tone[body > 0], 92) if body.any() else 1; tone = np.clip(tone / ref, 0, 1.15) / 1.15
    shade = np.where(body > 0, 0, A)  # cast shadow on the paper
    srgb = lambda c: np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - 0.055)
    # contour: object id, depth and normal discontinuities, thinner toward the light
    def edge(x, s): x = gaussian_filter(x, s); return np.hypot(sobel(x, 0), sobel(x, 1)) / 8
    dep = np.where(body > 0, list(z.values())[0], np.nan); far = np.nanmax(dep) if body.any() else 1; dep = np.nan_to_num(dep, nan=far + 1); rng = max(far - np.nanmin(np.where(body > 0, dep, np.nan)), 1e-3)
    e = edge(body, 0.7) * 5 + np.clip(edge(idx * 1.0, 0.5) * 3, 0, 1) + np.clip(edge(dep / rng, 0.6) * 26 - 0.6, 0, 1.4) + np.clip((edge(nx, 0.8) + edge(ny, 0.8)) * 5 - 0.75, 0, 0.8); gx, gy = sobel(gaussian_filter(cov, 1.4), 1), -sobel(gaussian_filter(cov, 1.4), 0); lit = np.clip((-gx * 0.7 + gy * 0.7) * -1 + 0.5, 0.35, 1); line = np.clip(e * lit * ink, 0, 1)
    A2 = np.maximum(cov, 0); wash = np.concatenate([srgb(np.clip(alb, 0, 1)) * body[..., None], np.zeros_like(body)[..., None]], -1)
    # bleed color outward so filtering at the edge never picks up black
    col, wgt = wash[..., :3].copy(), body.copy()
    for s in (1.5, 4, 12): g = gaussian_filter(wgt, s)[..., None] + 1e-6; b = np.stack([gaussian_filter(col[..., k] * wgt, s) for k in range(3)], -1) / g; col = np.where(wgt[..., None] > 0.5, col, b); wgt = np.where(gaussian_filter(wgt, s) > 0.02, 1, wgt)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True); u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(np.dstack([u8(col), u8(A2)])).save(out + '.wash.webp', quality=88, method=6, exact=True)
    Image.fromarray(np.dstack([u8(nx * 0.5 + 0.5), u8(ny * 0.5 + 0.5), u8(np.where(body > 0, tone, 1 - shade))])).save(out + '.relief.webp', quality=90, method=6)
    Image.fromarray(u8(line)).save(out + '.line.webp', quality=82, method=6)
    if 'dye' in key: Image.fromarray(u8(gaussian_filter(list(key['dye'].values())[0] * body, 0.5))).save(out + '.tint.webp', quality=86, method=6)
    prev = srgb(np.clip(alb, 0, 1)) * np.clip(tone * 1.2, 0, 1.1)[..., None]; pap = np.array([0.93, 0.915, 0.87]); prev = prev * A2[..., None] + pap * (1 - A2[..., None]) * (1 - shade[..., None] * 0.55); prev = prev * (1 - line[..., None] * 0.7); Image.fromarray(u8(prev)).save(out + '.preview.png')
    json.dump({'tags': ids, 'w': A.shape[1], 'h': A.shape[0]}, open(out + '.json', 'w'))
