# Small modelling helpers shared by the Blender scripts. Run through Blender, not plain Python.
import bpy, bmesh, math, os
from mathutils import Vector


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


_mats = {}


def mat(name, color="#ffffff", rough=0.6, metal=0.0, emit=0.0, coat=0.0, alpha=1.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = lin(color)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    _mats[name] = m
    return m


def obj(name, verts, faces, m=None, smooth=False, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if m:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o.location = loc
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def recalc(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return o


def bevel(o, w=0.03, seg=2):
    md = o.modifiers.new("b", "BEVEL")
    md.width, md.segments, md.limit_method = w, seg, "ANGLE"
    return o


def box(name, size, loc, m, b=0.0, parent=None, rot=0.0, seg=2):
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = obj(name, v, f, m, parent=parent, loc=loc)
    o.rotation_euler[2] = rot
    return bevel(o, b, seg) if b else o


def lathe(name, prof, m, seg=40, loc=(0, 0, 0), parent=None, smooth=True, a0=0.0, a1=math.tau):
    """prof: (radius, z) pairs from bottom to top."""
    full = abs(a1 - a0 - math.tau) < 1e-6
    n = seg if full else seg + 1
    v = [(r * math.cos(a0 + (a1 - a0) * i / seg), r * math.sin(a0 + (a1 - a0) * i / seg), z) for r, z in prof for i in range(n)]
    f = []
    for j in range(len(prof) - 1):
        for i in range(seg):
            k = (i + 1) % n if full else i + 1
            f.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    return recalc(obj(name, v, f, m, smooth, parent, loc))


def blobcube(name, dims, m, p=4.0, n=14, loc=(0, 0, 0), parent=None):
    """A soft cube: |x/a|^p + |y/b|^p + |z/c|^p = 1."""
    a, b, c = dims
    v, f = [], []
    for ax in range(3):
        for s in (-1, 1):
            base = len(v)
            for i in range(n + 1):
                for j in range(n + 1):
                    u, w = math.tan((i / n - 0.5) * math.pi / 2), math.tan((j / n - 0.5) * math.pi / 2)
                    d = [0, 0, 0]
                    d[ax], d[(ax + 1) % 3], d[(ax + 2) % 3] = s, u, w
                    d = [d[0] * a, d[1] * b, d[2] * c]
                    t = (abs(d[0] / a) ** p + abs(d[1] / b) ** p + abs(d[2] / c) ** p) ** (-1 / p)
                    v.append([x * t for x in d])
            for i in range(n):
                for j in range(n):
                    q = base + i * (n + 1) + j
                    f.append((q, q + 1, q + n + 2, q + n + 1))
    return recalc(obj(name, v, f, m, True, parent, loc))


def tube(name, pts, r, m, parent=None, loc=(0, 0, 0), closed=False, res=6):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, max(1, res // 2), True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, q in enumerate(pts):
        sp.points[i].co = (*q, 1)
    sp.use_cyclic_u = closed
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    if m:
        cu.materials.append(m)
    return to_mesh(o)


def to_mesh(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    n = bpy.data.objects.new(o.name + "_m", me)
    bpy.context.scene.collection.objects.link(n)
    n.matrix_world = o.matrix_world
    n.location, n.rotation_euler, n.scale, n.parent = o.location, o.rotation_euler, o.scale, o.parent
    name = o.name
    bpy.data.objects.remove(o)
    n.name = name
    return n


def plate(name, outer, holes, depth, m, loc=(0, 0, 0), parent=None):
    """A flat shape in XZ with holes, extruded along +Y by depth."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode, cu.extrude = "2D", "BOTH", depth / 2
    for loop in [outer, *holes]:
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for i, (x, z) in enumerate(loop):
            sp.points[i].co = (x, z, 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o = to_mesh(o)
    for v in o.data.vertices:
        x, y, z = v.co
        v.co = (x, z + depth / 2, y)
    o.data.materials.clear()
    o.data.materials.append(m)
    o.location = loc
    if parent:
        o.parent = parent
    return recalc(o)


def arch(w, h, cusps=5, n=10):
    """Outline of a cusped (Mughal) arch, base at z=0, centred on x=0."""
    spring = h * 0.52
    pts = [(-w / 2, 0), (-w / 2, spring)]
    base = lambda t: (-w / 2 + w * t, spring + (h - spring) * (1 - abs(2 * t - 1) ** 1.9))
    for k in range(cusps):
        a, b = Vector(base(k / cusps)), Vector(base((k + 1) / cusps))
        d = b - a
        nrm = Vector((-d.y, d.x)).normalized()
        for i in range(0 if k == 0 else 1, n + 1):
            t = i / n
            pts.append(tuple(a + d * t + nrm * math.sin(math.pi * t) * d.length * 0.2))
    pts.append((w / 2, 0))
    out = []
    for q in pts:
        if not out or (Vector(q) - Vector(out[-1])).length > 1e-4:
            out.append(q)
    return out


def gpu(scene, samples=64):
    scene.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    try:
        pr.compute_device_type = "METAL"
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        scene.cycles.device = "CPU" if os.environ.get("CPU") else "GPU"  # CPU=1 previews while a bake has the GPU
    except Exception as e:
        print("GPU off:", e)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6


def camera(loc, target, fov=40):
    cd = bpy.data.cameras.new("cam")
    cd.angle = math.radians(fov)
    c = bpy.data.objects.new("cam", cd)
    bpy.context.scene.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = c
    return c


def light(kind, loc, energy, color="#ffffff", size=1.0, target=None, name="light", size_y=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = energy, lin(color)
    if kind == "AREA":
        ld.size = size
        if size_y:
            ld.shape, ld.size_y = "RECTANGLE", size_y
    elif kind == "SUN":
        ld.angle = size
    else:
        ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if target is not None:
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def render(path, w=1280, h=720):
    r = bpy.context.scene.render
    r.resolution_x, r.resolution_y, r.filepath = w, h, path
    r.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
