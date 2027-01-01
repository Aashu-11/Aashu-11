"""Models and renders the game's cast. Run: blender -b -P cast.py -- OUT_DIR all|test"""
import bpy, math, sys, os
from math import sin, cos, pi, tau
from mathutils import Vector
OUT, MODE = sys.argv[sys.argv.index("--") + 1:][:2]
def lin(h):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)) + (1,)
mats = {}
def mat(name, col, rough=.35, metal=0, glow=0, coat=.5):
    if name not in mats:
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for k, v in (("Base Color", lin(col)), ("Roughness", rough), ("Metallic", metal), ("Coat Weight", coat),
                     ("Emission Color", lin(col)), ("Emission Strength", glow)):
            b.inputs[k].default_value = v
        mats[name] = m
    return mats[name]
IVORY = lambda: mat("ivory", "#FFF4E8", .32)
PINK = lambda: mat("pink", "#FF4A80", .3)
GOLD = lambda: mat("gold", "#FFB545", .28, .25)
VIOLET = lambda: mat("violet", "#7038F0", .22, .35, 0, 1)
DARK = lambda: mat("dark", "#0B0A16", .08, .2, 0, 1)
INK = lambda: mat("ink", "#2A1650", .35, .2)
GLOWG = lambda: mat("glowg", "#FFB84A", .5, 0, 1.7)
GLOWP = lambda: mat("glowp", "#FF2F6E", .5, 0, 1.25)
GLOWC = lambda: mat("glowc", "#6FD8FF", .5, 0, 1.6)
root = None
def done(o, m):
    o.data.materials.clear(); o.data.materials.append(m)
    if o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = True
    o.parent = root
    return o
def ball(p, r, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=p, rotation=rot)
    o = bpy.context.object; o.scale = r if isinstance(r, tuple) else (r, r, r); return done(o, m)
def torus(p, R, r, m, rot=(0, 0, 0), sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(location=p, rotation=rot, major_radius=R, minor_radius=r, major_segments=64, minor_segments=16)
    o = bpy.context.object; o.scale = sc; return done(o, m)
def disc(p, r, d, m, rot):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=d, location=p, rotation=rot)
    o = bpy.context.object; b = o.modifiers.new("b", "BEVEL"); b.width = min(r, d) * .35; b.segments = 4; return done(o, m)
def tube(pts, r, m, taper=None, smooth=True):
    c = bpy.data.curves.new("c", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6; c.use_fill_caps = True
    s = c.splines.new("NURBS" if smooth else "POLY"); s.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1); s.points[i].radius = 1 if not taper else 1 + (taper - 1) * i / (len(pts) - 1)
    if smooth: s.use_endpoint_u = True; s.order_u = min(4, len(pts))
    o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o); return done(o, m)

def bit(t, flying=False):
    bob = .05 * abs(sin(t)); z = bob
    ball((0, 0, 1.22 + z), (.80, .78, .76), IVORY())
    ball((.34, 0, 1.33 + z), (.55, .63, .46), DARK())
    torus((.245, 0, 1.33 + z), .6, .05, GOLD(), (0, pi / 2, 0), (.78, 1.04, 1))
    for y in (-.23, .23):
        ball((.862, y, 1.36 + z), (.05, .085, .145), GLOWG(), (0, -.05, y * .5))
    for s in (-1, 1):
        disc((-.05, s * .79, 1.28 + z), .29, .2, PINK(), (pi / 2, 0, 0))
        disc((-.05, s * .895, 1.28 + z), .14, .04, GLOWG(), (pi / 2, 0, 0))
    tube([(-.08, 0, 1.9 + z), (-.12, 0, 2.1 + z), (-.2 - .04 * sin(t), 0, 2.28 + z)], .035, INK())
    ball((-.2 - .04 * sin(t), 0, 2.34 + z), .105, GLOWP())
    bpy.ops.mesh.primitive_cube_add(location=(-.82, 0, 1.2 + z)); o = bpy.context.object; o.scale = (.2, .42, .36)
    b = o.modifiers.new("b", "BEVEL"); b.width = .12; b.segments = 6; done(o, VIOLET())
    for y in (-.2, .2): ball((-.9, y, .82 + z), (.1, .1, .16 + .04 * sin(2 * t + y * 9)), GLOWP())
    torus((0, 0, .74 + z), .6, .115, GOLD(), (0, .05, 0), (1, 1, .9))
    for k, y in enumerate((-.3, -.12)):
        tube([(-.5 - .2 * i, y - .03 * i, .76 + z + .09 * i * sin(t - i * .9 + k) * .7 + .03 * i) for i in range(6)], .15 - .02 * k, GOLD(), .6)
    for s in (-1, 1):
        a = t + (0 if s < 0 else pi)
        if flying: fx, fz = (-.12 + .25 * (s < 0), .2)
        else: fx, fz = .4 * cos(a), .15 + max(0, .34 * -sin(a))
        tube([(0, s * .3, .62 + z), (fx * .5 + .1, s * .31, .42 + fz * .3), (fx - .04, s * .31, fz + .12)], .1, INK())
        ball((fx + .05, s * .31, fz), (.27, .18, .15), PINK(), (0, 0 if fz < .2 else .35, 0))
        hx = -.42 * cos(a)
        tube([(0, s * .7, 1.0 + z), (hx * .5 - .05, s * .86, .82 + z), (hx + .1, s * .84, .84 + z + .12 * abs(cos(a)))], .085, INK())
        ball((hx + .13, s * .84, .87 + z + .12 * abs(cos(a))), .155, IVORY())

def glitch(t):
    z = .04 * sin(2 * t)
    ball((-.15, 0, .82 + z), (.95, .76, .62), VIOLET())
    torus((-.15, 0, .82 + z), .79, .035, GLOWP(), (pi / 2, 0, 0), (1.2, .785, 1))
    for x, y, zz, r in ((-.45, -.5, 1.05, .13), (.15, -.56, 1.02, .1), (-.15, -.68, .78, .09), (-.75, -.45, .78, .08), (-.45, .5, 1.05, .13), (.15, .56, 1.02, .1)):
        n = Vector((x / .9, y / .58, (zz - .8) / .38)).normalized()
        d = 1 / math.sqrt((n.x / .95) ** 2 + (n.y / .76) ** 2 + (n.z / .62) ** 2)
        q = n * d; ball((q.x - .15, q.y, q.z + .82 + z), (r, r, r * .45), GLOWP(), Vector((0, 0, 1)).rotation_difference(n).to_euler())
    ball((.88, 0, .68 + z), (.44, .5, .42), INK())
    for s in (-1, 1):
        ball((1.17, s * .22, .78 + z), (.12, .16, .17), GLOWP())
        ball((1.17, s * .2, .96 + z), (.17, .22, .085), INK(), (s * .5, .25, 0))
        ball((1.285, s * .2, .77 + z), (.03, .05, .06), DARK())
        tube([(1.1, s * .24, .45 + z), (1.42, s * .3, .36 + z), (1.5, s * .09 + s * .05 * sin(2 * t), .4 + z)], .07, GOLD(), .3)
        w = .05 * sin(t + s)
        tube([(.95, s * .2, 1.02 + z), (1.05, s * .28, 1.28 + z), (1.22 + w, s * .25, 1.24 + z), (1.3 + w, s * .36, 1.55 + z)], .035, INK(), smooth=False)
        ball((1.3 + w, s * .36, 1.57 + z), .075, GLOWP())
        for i, x in enumerate((-.7, -.1, .5)):
            a = t + (i % 2) * pi + (s > 0) * pi; fx = x + .17 * cos(a); fz = .07 + max(0, .17 * -sin(a))
            tube([(x, s * .5, .6 + z), (x + .02, s * .95, .72 + fz * .6), (fx, s * 1.0, fz)], .075, INK(), .65)
            ball((fx, s * 1.0, fz), .085, GOLD())

def null(t):
    z = .1 * sin(t); body = mat("jelly", "#4A5CFF", .15, .05, .3, 1)
    o = ball((0, 0, 1.45 + z), .82, body)
    for v in o.data.vertices:
        if v.co.z < 0:
            a = math.atan2(v.co.y, v.co.x); q = -v.co.z
            v.co.z = -.55 * min(1, q * 1.5) + .09 * sin(a * 6 + t) * min(1, q * 2); k = (1.03 + .06 * sin(a * 6 + t)) / max(.35, math.hypot(v.co.x, v.co.y)) if q < .93 else 1
            if q < .93: v.co.x *= k; v.co.y *= k
    for y in (-.28, .28):
        q = .8 * math.sqrt(max(0, 1 - (y / .82) ** 2 - .01))
        ball((q - .05, y, 1.52 + z), (.1, .215, .285), DARK(), (0, 0, y * 1.1))
        torus((q + .035, y, 1.52 + z), .165, .042, GLOWC(), (pi / 2, 0, pi / 2 + y * 1.1), (.8, 1.2, 1))
    ball((.80, 0, 1.17 + z), (.05, .1, .06 + .02 * sin(t)), DARK())
    for i in range(6):
        a = i / 6 * tau + .3; x, y = .5 * cos(a), .5 * sin(a)
        tube([(x - .07 * j, y, 1.05 + z - .17 * j) if j < 2 else (x - .07 * j + .1 * sin(t - j * .8 + i), y + .06 * cos(t - j * .8 + i), 1.05 + z - .17 * j) for j in range(6)], .085, mat("tent", "#8A5BFF", .25, .1, .3, 1), .25)
    for k in range(4):
        a0 = k * tau / 4 + t / 4; tube([(.55 * cos(a0 + u * .22), .55 * sin(a0 + u * .22), 2.42 + z) for u in range(6)], .04, GLOWC())

def core(t):
    g = mat("gem", "#FFB52E", .1, .15, .75, 1)
    for s in (1, -1):
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=.62, radius2=.3 if s > 0 else 0, depth=.38 if s > 0 else .85, location=(0, 0, 1.25 + (.19 if s > 0 else -.425)), rotation=(0 if s > 0 else pi, 0, t / 6 * (1 if s > 0 else -1)))
        o = bpy.context.object; b = o.modifiers.new("b", "BEVEL"); b.width = .03; b.segments = 2; done(o, g)
        for p in o.data.polygons: p.use_smooth = False
    torus((0, 0, 1.2), .98, .035, GLOWP(), (.38, .3, 0)); a = t
    from mathutils import Euler
    q = Euler((.38, .3, 0)).to_matrix() @ Vector((.98 * cos(a), .98 * sin(a), 0)); ball((q.x, q.y, 1.2 + q.z), .1, GLOWG())

def clear():
    global root
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in (bpy.data.meshes, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for d in list(c):
            if not d.users: c.remove(d)
    bpy.ops.object.empty_add(); root = bpy.context.object
def stage(scale=3.3, zc=1.25, w=320, h=320, xc=0):
    sc = bpy.context.scene
    def area(p, e, size, col, to=(0, 0, 1.2)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = lin(col)[:3]
        o = bpy.data.objects.new("l", l); o.location = p; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    area((2.5, -6, 5.5), 420, 4, "#FFE9D2"); area((-5, 3.5, 3.5), 620, 3, "#FF4D8C"); area((5, 4, 3.5), 560, 3, "#8A5BFF"); area((-4, -5, 1), 70, 5, "#6FA8FF")
    c = bpy.data.cameras.new("c"); c.type = "ORTHO"; c.ortho_scale = scale; o = bpy.data.objects.new("c", c); o.location = (xc, -12, zc + 1.6)
    o.rotation_euler = (Vector((xc, 0, zc)) - o.location).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); sc.camera = o
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
def setup():
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try: p.compute_device_type = kind; p.get_devices(); break
        except Exception: pass
    for d in p.devices: d.use = d.type != "CPU"
    sc.cycles.device = "GPU"; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.render.use_persistent_data = False
    sc.render.film_transparent = True; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    w = sc.world or bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = lin("#3A2A66"); bg.inputs[1].default_value = .55
def shot(name):
    bpy.context.scene.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
CAST = {"bit": (bit, 12, -.72), "glitch": (glitch, 8, -.5), "null": (null, 12, -.95), "core": (core, 12, 0)}
clear(); setup()
for name, (fn, n, turn) in CAST.items():
    for i in ([2] if MODE == "test" else range(n)):
        clear(); fn(i / n * tau); root.rotation_euler.z = turn; stage(); shot(f"{name}_{i:02d}")
if MODE != "test":
    clear(); bit(0, True); root.rotation_euler.z = -.72; stage(); shot("fly_00")
