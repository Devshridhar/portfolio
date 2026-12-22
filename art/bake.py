# Bakes Cycles light into light maps and exports the meshes. Usage: blender -b -P bake.py -- <part> <size> <samples> <outdir>
# part: rim, signs, L0..L4 (walls), P0..P4 (what stands in the rooms). Preview with look.py first.
import bpy, os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import bmesh, finish as F
from mathutils import Matrix
import world as W, props as P

LIVE = {"gold", "silver", "bronze", "steel", "glass"}   # real reflections in the browser
GLOW = ("neon_", "win_")                                # drawn unlit
RANGE, CURVE = 8.0, 3.2                                 # finished bakes: brightest light kept, and the curve that spends the 8 bits on the shadows


def corner_colors(o):
    me = o.data
    a = me.color_attributes.get("Color") or me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    cols = []
    for m in me.materials:
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); c = tuple(b.inputs["Base Color"].default_value)
        k = min(1, b.inputs["Emission Strength"].default_value / 8) if m.name.startswith("neon_") else 1  # dim lamps stay dim
        cols.append((c[0] * k, c[1] * k, c[2] * k, 1))
    buf = np.empty((len(me.loops), 4), "f4")
    for p in me.polygons:
        buf[p.loop_start:p.loop_start + p.loop_total] = cols[p.material_index]
    a.data.foreach_set("color", buf.ravel())


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def solid(o):
    """Apply modifiers and give the object its own mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    o.modifiers.clear()
    o.data = me


def unwrap(objs):
    for o in objs:
        for l in list(o.data.uv_layers):
            o.data.uv_layers.remove(l)
        o.data.uv_layers.new(name="bake")
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        if o.name.endswith("_st"):
            bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
        else:
            bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0)
        bpy.ops.object.mode_set(mode="OBJECT")


def eyes(i):
    """Places the camera can be when it looks into bay i: the page views, then points it flies past between floors."""
    m = Matrix.Rotation(W.ANG[W.SIDES[i]], 4, "Z"); m.translation = Vector((-math.sin(W.ANG[W.SIDES[i]]) * W.half(i), math.cos(W.ANG[W.SIDES[i]]) * W.half(i), -W.H * (i + 1)))
    return m, [m @ Vector(p) for p in ((0, -13.4, 3.3), (3, -12, 3.4), (-3, -12, 3.4), (0, -10, 3.3), (12, -15, 6), (-12, -15, 6), (0, -16, 10), (0, -16, -3))]


def bake_final(objs, name, size, samples, out, cams, keep=lambda o: 1.0):
    """Bakes the finished surface itself: grain, wear, light and the reflections seen from the first camera."""
    for o in objs: solid(o)
    F.stamp(objs); unwrap(objs)
    for o in objs:  # denser pixels where it matters
        k = keep(o)
        if k != 1.0:
            uv = o.data.uv_layers[0].data; a = np.empty(len(uv) * 2, "f4"); uv.foreach_get("uv", a); uv.foreach_set("uv", a * k)
            o.data.attributes.new("dens", "FLOAT", "FACE").data.foreach_set("value", np.full(len(o.data.polygons), k, "f4"))
    o = join(objs, name); me = o.data
    C, N, n = np.empty(len(me.polygons) * 3, "f4"), np.empty(len(me.polygons) * 3, "f4"), len(me.polygons)
    me.polygons.foreach_get("center", C); me.polygons.foreach_get("normal", N); C, N = C.reshape(-1, 3), N.reshape(-1, 3)
    seen = np.zeros(n, bool)
    for e in cams: seen |= ((np.array(e) - C) * N).sum(1) > -1e-4
    uv = me.uv_layers[0].data; a = np.empty(len(uv) * 2, "f4")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    uv = me.uv_layers[0].data; uv.foreach_get("uv", a); a = a.reshape(-1, 2)
    starts, tot = np.empty(n, "i4"), np.empty(n, "i4"); me.polygons.foreach_get("loop_start", starts); me.polygons.foreach_get("loop_total", tot)
    face = np.repeat(np.arange(n), tot)
    if "dens" in me.attributes:
        d = np.empty(n, "f4"); me.attributes["dens"].data.foreach_get("value", d); d[d == 0] = 1; a *= d[face][:, None]
    a[~seen[face]] = 0; uv.foreach_set("uv", a.ravel())
    me.polygons.foreach_set("select", seen); bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.context.tool_settings.use_uv_select_sync = False
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=2.0 / size); bpy.ops.object.mode_set(mode="OBJECT")
    im = bpy.data.images.new(name, size, size, float_buffer=True)
    for m in me.materials:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t
        for q in m.node_tree.nodes: q.select = q == t
    sc = bpy.context.scene; gpu(sc, samples)
    c = camera(cams[0], cams[0] + Vector((0, 1, 0)), 50); sc.camera = c
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bk = sc.render.bake; bk.margin = 4; bk.view_from = "ACTIVE_CAMERA"
    bpy.ops.object.bake(type="COMBINED", use_clear=True)
    px = np.empty(size * size * 4, "f4"); im.pixels.foreach_get(px); px = px.reshape(size, size, 4)
    lit = px[..., :3][px[..., 3] > 0]
    if not lit.any(): sys.exit("BLACK " + name)  # the GPU ran out of memory part way
    print("STATS", name, "faces", n, "seen", int(seen.sum()), "mean", lit.mean(0), "p50", np.percentile(lit, 50), "p99", np.percentile(lit, 99), "used", (px[..., 3] > 0).mean())
    np.save(os.path.join(out, name + ".npy"), px.astype("f2"))
    v = np.clip(px[..., :3] / RANGE, 0, 1) ** (1 / CURVE)  # undone in matteFrag, world/shaders.ts
    o8 = bpy.data.images.new(name + "8", size, size); px[..., :3], px[..., 3] = v, 1
    o8.pixels.foreach_set(px.ravel()); o8.filepath_raw = os.path.join(out, name + ".png"); o8.file_format = "PNG"; o8.save()
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[k] for k in np.nonzero(~seen)[0]], context="FACES"); bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(bpy.data.materials.new("baked"))
    for p in me.polygons: p.material_index = 0
    for q in [q.name for q in me.attributes if q.name in ("opos", "ornd", "dens")]: me.attributes.remove(me.attributes[q])
    ca = me.color_attributes.get("Color") or me.color_attributes.new("Color", "BYTE_COLOR", "CORNER"); ca.data.foreach_set("color", np.ones(len(me.loops) * 4, "f4"))
    return o


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_vertex_color="ACTIVE",
                              export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE", export_animations=False)


def by_kind(objs):
    matte, live, glow, rest = [], {}, {}, []
    for o in objs:
        if o.type != "MESH" or o.name.startswith("pic_"):
            rest.append(o); continue
        n = o.data.materials[0].name
        (live.setdefault(n, []) if n in LIVE else glow.setdefault(n.split("_")[0], []) if n.startswith(GLOW) else matte).append(o)
    return matte, live, glow, rest


if __name__ == "__main__":
    part, size, samples, out = (sys.argv[sys.argv.index("--") + 1:] + [""] * 4)[:4]
    reset()
    if part[0] in "LP":  # a room is lit on its own; the rest of the building would only slow it down
        i = int(part[1]); levels = {i: W.level(i)}
        W.sky(0.8); W.lights(); bays = {i: [P.about, P.work, P.skills, P.awards, P.contact][i]()}
    else:  # the wet stone mirrors the real skyline
        import skyline as K
        rim, signs, i = W.rim(), W.signs(), None
        for q, k in (("ad0", "#ffe11a"), ("ad1", "#0d6fd0"), ("ad2", "#2f5a4c"), ("ad4", "#3a2c12")): m = bpy.data.objects["pic_" + q]; m.data.materials.clear(); m.data.materials.append(mat("shine_" + q, k, emit=1.6))
        W.lights(); K.night(); K.mid() if part == "rim" else None
    t = W.half(4) - W.INSET
    box("wetfloor", (2 * t + 1, 2 * t + 1, 0.1), (0, 0, -W.H * 5 - 0.05), mat("wet", "#0a141b", 0.3))
    bpy.context.view_layer.update()
    src = rim if part == "rim" else signs if part == "signs" else levels[i] if part[0] == "L" else bays[i].items
    matte, live, glow, rest = by_kind(src)
    if part[0] in "LP":
        P.dress_pics(bays[i]); F.stamp([o for o in bpy.data.objects if o.type == "MESH"])
        done = [bake_final(matte, part, int(size), int(samples), out, eyes(i)[1] + ([e for k in (i - 1, i + 1) if part[0] == "L" and 0 <= k < 5 for e in eyes(k)[1][:4]] + [Vector((0, -30, 12))] if part[0] == "L" else []), (lambda o: 1.7 if W.SIDES[i] + "_" in o.name else 0.8) if part[0] == "L" else lambda o: 0.45 if o.name.startswith(("g_", "skirt", "track", "can", "arm", "cove", "slat")) else 1.0)]
    elif part == "rim":
        F.stamp([o for o in bpy.data.objects if o.type == "MESH"]); e = Vector((-3, -33, 11.5))
        size_ = lambda o: 0.5 if o.name.startswith(("plaza", "pave")) else 0.35 if o.name.endswith("_g") else 1.5 if o.name.startswith(("lobby", "crown")) else 1.0
        done = [bake_final(matte, part, int(size), int(samples), out, [e, e + Vector((0, -5, 9)), e + Vector((3, 14, 2)), Vector((0, -12, 1)), Vector((0, 0, 3))], size_)]
    else:
        F.stamp([o for o in bpy.data.objects if o.type == "MESH"]); e = Vector((-3, -33, 11.5))
        done = [bake_final(matte, part, int(size), int(samples), out, [e, e + Vector((0, -5, 9)), e + Vector((3, 14, 2))] + [Vector((0, 0, -W.H * k)) for k in range(5)], lambda o: 1.6 if o.name.startswith("name") else 1.0)]
    for kinds, tag in ((live, "live"), (glow, "glow")):
        for n, os_ in kinds.items():
            for o in os_: solid(o)
            for o in os_:
                corner_colors(o)
                while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
            done.append(join(os_, f"{part}_{tag}_{n}"))
    for o in rest:
        if o.name.startswith(("pic_", "hot_")):
            done.append(o)
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    export(done, os.path.join(out, part + ".glb"))
