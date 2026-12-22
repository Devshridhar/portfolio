# Bakes Cycles light into light maps and exports the meshes. Usage: blender -b -P bake.py -- <part> <size> <samples> <outdir>
# part: rim, L0..L4 (walls), P0..P4 (what's in the bays), or "check:<n>:<png>" for a preview render of bay n.
import bpy, os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import world as W, props as P

LIVE = {"gold", "silver", "bronze", "steel", "glass"}   # real reflections in the browser
GLOW = ("neon_", "win_")                                # drawn unlit
SCALE = 3.0                                             # light map value 1.0 = this much light


def corner_colors(o):
    me = o.data
    a = me.color_attributes.get("Color") or me.color_attributes.new("Color", "BYTE_COLOR", "CORNER")
    cols = [tuple(next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value) for m in me.materials]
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


def calm(c, mask):
    """Take the path tracing grain out of a light map: a small blur that stops at edges and island borders."""
    log = np.log(np.maximum(c, 1e-4)); out, tot = np.zeros_like(c), np.zeros(mask.shape + (1,), "f4")
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            q, k = np.roll(log, (dy, dx), (0, 1)), np.roll(mask, (dy, dx), (0, 1))
            w = np.exp(-(dx * dx + dy * dy) / 8 - ((q - log) ** 2).mean(-1) / 0.06) * k
            out += np.exp(q) * w[..., None]; tot += w[..., None]
    return np.where(mask[..., None], out / np.maximum(tot, 1e-6), c)


def bake(objs, name, size, samples, out):
    for o in objs:
        solid(o)
    unwrap(objs)
    for o in objs:
        corner_colors(o)
    o = join(objs, name)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=False, margin_method="FRACTION", margin=2.5 / size)
    bpy.ops.object.mode_set(mode="OBJECT")
    im = bpy.data.images.new(name, size, size, float_buffer=True)
    m = bpy.data.materials.new("bakewhite"); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    # Keep the real colour while baking so light bounces between surfaces with the right tint.
    vc = m.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Color"
    m.node_tree.links.new(vc.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    b.inputs["Specular IOR Level"].default_value = 0
    t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; m.node_tree.nodes.active = t
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.material_index = 0
    sc = bpy.context.scene
    gpu(sc, samples)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    sc.render.bake.margin = 6
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, use_clear=True)
    px = np.empty(size * size * 4, "f4"); im.pixels.foreach_get(px)
    px = px.reshape(size, size, 4)
    lit = px[..., :3][px[..., 3] > 0]
    px[..., :3] = calm(px[..., :3], px[..., 3] > 0)
    print("STATS", name, "faces", len(o.data.polygons), "mean", lit.mean(0), "p99", np.percentile(lit, 99), "used", (px[..., 3] > 0).mean())
    v = np.clip(px[..., :3] / SCALE, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    o8 = bpy.data.images.new(name + "8", size, size)
    px[..., :3], px[..., 3] = v, 1
    o8.pixels.foreach_set(px.ravel()); o8.filepath_raw = os.path.join(out, name + ".png"); o8.file_format = "PNG"; o8.save()
    o.data.materials.clear()
    plain = bpy.data.materials.new("baked"); o.data.materials.append(plain)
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
    levels, rim, city, signs = W.scene()
    bays = P.all_props()
    t = W.half(4) - W.INSET
    box("wetfloor", (2 * t + 1, 2 * t + 1, 0.1), (0, 0, -W.H * 5 - 0.05), mat("wet", "#0a141b", 0.3))
    bpy.context.view_layer.update()

    if part.startswith("check"):
        _, n, path = part.split(":")
        n = int(n); a = W.ANG[W.SIDES[n]]; s = W.half(n); z = -W.H * (n + 1)
        d = Vector((-math.sin(a), math.cos(a), 0)); r = Vector((math.cos(a), math.sin(a), 0))
        camera(d * (s - 8.5) + r * -1.2 + Vector((0, 0, z + 3.0)), d * (s + 1.5) + Vector((0, 0, z + 1.9)), 52)
        gpu(bpy.context.scene, 40)
        render(path, 1100, 640)
        sys.exit()

    if part == "city":
        for o in city: solid(o); o.name = "city"; o.data.materials.clear(); o.data.materials.append(bpy.data.materials.new("city"))
        export(city, os.path.join(out, "city.glb")); sys.exit()
    i = int(part[1]) if part[0] in "LP" else None
    src = rim if part == "rim" else signs if part == "signs" else levels[i] if part[0] == "L" else bays[i].items
    matte, live, glow, rest = by_kind(src)
    done = [bake(matte, part, int(size), int(samples), out)]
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
