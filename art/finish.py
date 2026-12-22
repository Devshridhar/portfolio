# Surface finishing: scanned materials with worn edges and dirt in the corners, gallery fittings and spotlights.
import bpy, math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
_img = {}


def image(path, data=False):
    if path not in _img:
        im = bpy.data.images.load(path)
        if data: im.colorspace_settings.name = "Non-Color"
        px = np.empty(len(im.pixels), "f4"); im.pixels.foreach_get(px)
        _img[path] = (im, float((px.reshape(-1, 4)[:, :3] @ np.array([.3, .59, .11])).mean()))
    return _img[path]


# Small parts share a scan each: brushed metal, cast metal, moulded plastic, glazed plastic, rubber, paper, stone
SCAN = {k: t for t, ks in {
    "Metal009": "f_steel f_alu f_fin", "Metal032": "f_brass f_gold f_silver f_bronze", "Plastic010": "f_black f_darkkey f_whitekey f_redkey f_bluekey z_shell z_graphite z_yellow",
    "Plastic013A": "f_ceramic f_candleup f_candledown", "Rubber004": "f_rubber z_rubber", "Paper001": "f_paper f_tape", "Marble012": "f_marble", "PaintedMetal002": "f_dish",
    "leather_white": "f_leaf"}.items() for k in ks.split()}


def pbr(name, tex=None, tint="#ffffff", size=1.0, rough=0.5, rvar=0.35, metal=0.0, coat=0.0, bump=0.15, contrast=1.0, dirt=0.45, wear=0.0, wear_col="#d8c8a0", edge=0.012, own=0.0, stretch=(1, 1, 1), sheen=0.0):
    """A finished surface. `tex` is a scan in tex/pbr, tinted to `tint` (`own` keeps that much of its own colour)."""
    if name in lib._mats: return lib._mats[name]
    if not tex: tex, size = SCAN[name], {"f_marble": 1.4, "f_dish": 1.6}.get(name, 0.5)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    new = lambda t, **k: [n := N.new("ShaderNode" + t), [setattr(n, a, v) for a, v in k.items()]][0]
    def math_(op, a, c=None, clamp=False):
        n = new("Math", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    def mixc(f, a, c, mode="MIX"):
        n = new("Mix", data_type="RGBA", blend_type=mode)
        for i, v in ((0, f), (6, a), (7, c)):
            if hasattr(v, "links"): L.new(v, n.inputs[i])
            elif i == 0: n.inputs[0].default_value = v
            else: n.inputs[i].default_value = (*lin(v), 1) if isinstance(v, str) else v
        return n.outputs[2]
    tc, info, mp = new("Attribute", attribute_name="opos"), new("Attribute", attribute_name="ornd"), new("Mapping")
    L.new(tc.outputs["Vector"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = tuple(s / size for s in stretch)
    off = new("CombineXYZ")
    for i, k in enumerate((7.3, 13.1, 5.7)): L.new(math_("MULTIPLY", info.outputs["Fac"], k), off.inputs[i])
    L.new(off.outputs[0], mp.inputs["Location"])
    bev = new("Bevel", samples=6); bev.inputs["Radius"].default_value = edge
    col, height, rgh = mixc(0.0, tint, tint), None, rough
    if tex:
        def scan(tag, data):
            im, mean = image(os.path.join(TEX, "pbr", f"{tex}_{tag}.jpg"), data)
            n = new("TexImage", image=im, projection="BOX", projection_blend=0.2); L.new(mp.outputs[0], n.inputs[0])
            return n.outputs[0], mean
        d, mean = scan("diff", False)
        bw = new("RGBToBW"); L.new(d, bw.inputs[0])
        k = math_("POWER", math_("DIVIDE", bw.outputs[0], max(mean, 1e-3)), contrast)
        g = new("CombineColor")
        for i in range(3): L.new(k, g.inputs[i])
        col = mixc(1.0, tint, g.outputs[0], "MULTIPLY")
        if own: col = mixc(own, col, d)
        r, rm = scan("rough", True); rb = new("RGBToBW"); L.new(r, rb.inputs[0])
        rgh = math_("ADD", math_("MULTIPLY", math_("SUBTRACT", rb.outputs[0], rm), rvar / 0.35), rough, True)
        height = bw.outputs[0]
        if os.path.exists(os.path.join(TEX, "pbr", tex + "_disp.jpg")): height = scan("disp", True)[0]
    if rough < 0.6 and tex not in ("crepe_satin", "brocade"):  # hard surfaces have been handled: fine scratches and fingerprints break up the shine
        hp = new("Mapping"); L.new(tc.outputs["Vector"], hp.inputs["Vector"]); L.new(off.outputs[0], hp.inputs["Location"]); hp.inputs["Scale"].default_value = (1.7,) * 3
        for f, k in (("Scratches003", 0.3), ("Fingerprints006", 0.5)):
            n = new("TexImage", image=image(os.path.join(TEX, "pbr", f + "_mask.jpg"), True)[0], projection="BOX", projection_blend=0.2); L.new(hp.outputs[0], n.inputs[0])
            w = new("RGBToBW"); L.new(n.outputs[0], w.inputs[0]); rgh = math_("ADD", rgh, math_("MULTIPLY", w.outputs[0], k), True)
    if dirt:
        ao = new("AmbientOcclusion", samples=8); ao.inputs["Distance"].default_value = 0.22
        f = math_("POWER", ao.outputs["AO"], 1.4)
        col = mixc(math_("MULTIPLY", math_("SUBTRACT", 1.0, f), dirt), col, "#0b0a09")
    if wear:  # where the rounded edge leans away from the flat face, the finish has rubbed off
        geo, dot = new("NewGeometry"), new("VectorMath", operation="DOT_PRODUCT")
        L.new(bev.outputs[0], dot.inputs[0]); L.new(geo.outputs["True Normal"], dot.inputs[1])
        e = math_("MULTIPLY", math_("SUBTRACT", 1.0, dot.outputs["Value"]), 9.0, True)
        wn = new("TexNoise"); wn.inputs["Scale"].default_value = 14; wn.inputs["Detail"].default_value = 5; L.new(tc.outputs["Vector"], wn.inputs["Vector"])
        e = math_("MULTIPLY", math_("MULTIPLY", e, math_("MULTIPLY", math_("SUBTRACT", wn.outputs[0], 0.42), 6.0, True)), wear, True)
        col = mixc(e, col, wear_col)
    bp = new("Bump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
    L.new(height, bp.inputs["Height"]); L.new(bev.outputs[0], bp.inputs["Normal"])
    L.new(col, b.inputs["Base Color"]); L.new(bp.outputs[0], b.inputs["Normal"])
    if isinstance(rgh, (int, float)): b.inputs["Roughness"].default_value = rgh
    else: L.new(rgh, b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Sheen Weight"].default_value = sheen
    lib._mats[name] = m
    return m


def stamp(objs):
    """Remember each point's place in its own object, so grain and wear stay put when objects are joined for baking."""
    for k, o in enumerate(objs):
        if o.type != "MESH" or not len(o.data.vertices): continue
        me = o.data; n = len(me.vertices); co = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", co)
        for a in ("opos", "ornd"):
            if a in me.attributes: me.attributes.remove(me.attributes[a])
        me.attributes.new("opos", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", co)
        me.attributes.new("ornd", "FLOAT", "POINT").data.foreach_set("value", np.full(n, (k * 0.61803) % 1, "f4"))


def glassy(name, tint="#eaf6ff", rough=0.0, ior=1.45):
    if name in lib._mats: return lib._mats[name]
    m = mat(name, tint, rough); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = ior
    return m


F = lambda n: {
    "walnut": lambda: pbr("f_walnut", "black_walnut_veneer_01", "#6d4224", 1.6, 0.38, bump=0.12, contrast=2.6, coat=0.25, wear=0.35, wear_col="#a8754a"),
    "oak": lambda: pbr("f_oak", "ash_veneer", "#c39a6b", 1.6, 0.45, bump=0.12, contrast=2.0, coat=0.15),
    "ebony": lambda: pbr("f_ebony", "american_walnut_veneer", "#241a15", 0.9, 0.25, bump=0.06, contrast=1.8, coat=0.6, wear=0.2, wear_col="#5a4030"),
    "boxwood": lambda: pbr("f_boxwood", "ash_veneer", "#dcb27a", 0.8, 0.28, bump=0.06, contrast=1.7, coat=0.6),
    "marble": lambda: pbr("f_marble", None, "#e9e6e0", 1, 0.16, 0.1, bump=0.0, coat=0.3),
    "blackstone": lambda: pbr("f_blackstone", "brushed_concrete_03", "#1c2126", 1.2, 0.3, bump=0.06, contrast=1.3, coat=0.2, wear=0.4, wear_col="#5b646b"),
    "concrete": lambda: pbr("f_concrete", "concrete_wall_007", "#8b9094", 3.2, 0.72, bump=0.35, contrast=1.3, wear=0.3, wear_col="#b5b8ba"),
    "brass": lambda: pbr("f_brass", None, "#cf9c45", 1, 0.3, 0.06, metal=1, bump=0.0, wear=0.5, wear_col="#f4d58a", edge=0.008),
    "steel": lambda: pbr("f_steel", None, "#b9c0c4", 1, 0.28, 0.25, metal=1, bump=0.02, edge=0.006),
    "black": lambda: pbr("f_black", None, "#15181b", 1, 0.42, 0.3, bump=0.05, wear=0.5, wear_col="#7c8287", edge=0.008),
    "blackrubber": lambda: pbr("f_rubber", None, "#101214", 1, 0.8, 0.2, bump=0.2),
    "mount": lambda: pbr("f_mount", "clay_plaster", "#f3f0e8", 0.5, 0.9, bump=0.1, contrast=0.6, dirt=0.25),
    "velvet": lambda: pbr("f_velvet", "cotton_jersey", "#8e1023", 0.25, 0.85, bump=0.5, sheen=1.0),
    "ribbon": lambda: pbr("f_ribbon", "crepe_satin", "#c0162f", 0.2, 0.4, bump=0.4, contrast=2.5, sheen=0.4),
    "hemp": lambda: pbr("f_hemp", "brushed_concrete_03", "#e3bd84", 0.18, 0.92, bump=0.9, contrast=1.7, dirt=0.35),
    "gold": lambda: pbr("f_gold", None, "#e2a63c", 1, 0.3, 0.1, metal=1, bump=0.03, dirt=0.75, edge=0.006),
    "silver": lambda: pbr("f_silver", None, "#c9ced2", 1, 0.3, 0.1, metal=1, bump=0.03, dirt=0.75, edge=0.006),
    "bronze": lambda: pbr("f_bronze", None, "#a8622f", 1, 0.34, 0.1, metal=1, bump=0.03, dirt=0.75, edge=0.006),
    "leather": lambda: pbr("f_leather", "brown_leather", "#7a4a2c", 0.7, 0.48, bump=0.35, contrast=1.6, wear=0.5, wear_col="#b98a5e", sheen=0.1),
    "paper": lambda: pbr("f_paper", None, "#e9e1cf", 1, 0.9, bump=0.1, dirt=0.4),
    "ceramic": lambda: pbr("f_ceramic", None, "#e8e4da", 1, 0.22, 0.1, bump=0.02, coat=0.7),
    "clay": lambda: pbr("f_clay", "clay_plaster", "#b5623c", 0.8, 0.8, bump=0.3, dirt=0.6),
    "alu": lambda: pbr("f_alu", None, "#c4c8cb", 1, 0.36, 0.08, metal=1, bump=0.01, edge=0.005),
    "whitekey": lambda: pbr("f_whitekey", None, "#e6e8e8", 1, 0.42, 0.12, bump=0.03, dirt=0.5),
    "darkkey": lambda: pbr("f_darkkey", None, "#1d2226", 1, 0.45, 0.15, bump=0.04, wear=0.25, wear_col="#566068"),
    "redkey": lambda: pbr("f_redkey", None, "#c3182f", 1, 0.4, 0.12, bump=0.03),
    "bluekey": lambda: pbr("f_bluekey", None, "#1570ae", 1, 0.4, 0.12, bump=0.03),
    "jacquard": lambda: pbr("f_jacquard", "brocade", "#ffffff", 0.66, 0.55, bump=0.8, own=1.0, dirt=0.35, stretch=(1, 1, 1.5)),
    "linen": lambda: pbr("f_linen", "cotton_jersey", "#d9cfba", 0.22, 0.92, bump=0.5, contrast=1.3, dirt=0.4),
    "denim": lambda: pbr("f_denim", "denim_fabric", "#2f4a6b", 0.3, 0.9, bump=0.6, contrast=1.5),
    "satin": lambda: pbr("f_satin", "crepe_satin", "#1d6d72", 0.3, 0.42, bump=0.4, contrast=2, sheen=0.4),
    "postred": lambda: pbr("f_postred", "blue_metal_plate", "#b3161a", 1.4, 0.34, bump=0.12, contrast=0.7, coat=0.5, dirt=0.7, wear=0.8, wear_col="#5b5350", edge=0.02),
    "tile": lambda: pbr("f_tile", "rectangular_facade_tiles", "#39424a", 2.6, 0.42, bump=0.5, contrast=1.7, dirt=0.6),
    "candleup": lambda: pbr("f_candleup", None, "#2aa79b", 1, 0.2, 0.08, bump=0.0, coat=0.9),
    "candledown": lambda: pbr("f_candledown", None, "#c01c30", 1, 0.2, 0.08, bump=0.0, coat=0.9),
    # The building
    "shell": lambda: pbr("f_shell", "brushed_concrete_03", "#d9dee1", 5.0, 0.3, 0.12, bump=0.02, contrast=0.35, coat=0.5, dirt=0.35, edge=0.03),
    "wall": lambda: pbr("f_wall", "concrete_wall_007", "#4b545b", 4.5, 0.7, bump=0.4, contrast=1.2, dirt=0.6),
    "fin": lambda: pbr("f_fin", None, "#20272d", 1, 0.36, 0.2, metal=0.6, bump=0.04, wear=0.4, wear_col="#77828a", edge=0.012),
    "floor": lambda: pbr("f_floor", "terrazzo_tiles", "#30363b", 3.0, 0.16, 0.2, bump=0.02, contrast=1.7, coat=0.3),
    "warmwall": lambda: pbr("f_warmwall", "clay_plaster", "#b08a62", 3.0, 0.85, bump=0.1, contrast=0.6, dirt=0.5),
    "curtain": lambda: pbr("f_curtain", "cotton_jersey", "#cdbfa8", 0.6, 0.9, bump=0.3, dirt=0.6),
    "leaf": lambda: pbr("f_leaf", None, "#2f5a33", 1, 0.5, 0.3, bump=0.2, dirt=0.5),
    "wet": lambda: wet(pbr("f_wet", "asphalt_02", "#3a4046", 5.0, 0.5, 0.2, bump=0.25, contrast=1.1, dirt=0.3)),
}[n]()


def wet(m):
    """Rain on stone: broad puddles that mirror the lights, damp ground between them."""
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    geo, nz, mr = (nt.nodes.new("ShaderNode" + t) for t in ("NewGeometry", "TexNoise", "MapRange"))
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 0.16, 5
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"]); nt.links.new(nz.outputs[0], mr.inputs[0])
    for i, v in ((1, 0.42), (2, 0.56), (3, 0.34), (4, 0.03)): mr.inputs[i].default_value = v
    nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    bp = next(n for n in nt.nodes if n.type == "BUMP"); mm = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(nz.outputs[0], mm.inputs[0])
    for i, v in ((1, 0.42), (2, 0.56), (3, 0.25), (4, 0.0)): mm.inputs[i].default_value = v
    nt.links.new(mm.outputs[0], bp.inputs["Strength"])
    return m


def auto(o, deg=38):
    """Smooth shading that keeps real corners sharp."""
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(deg))
    return o


def turn(name, prof, m, loc=(0, 0, 0), seg=48, deg=38):
    return auto(lathe(name, prof, m, seg, loc), deg)


def frame(name, w, h, prof, m, loc):
    """Mitred picture frame around a w x h opening. prof: (outwards, towards the viewer) pairs."""
    v, f, n = [], [], len(prof)
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        v += [(sx * (w / 2 + o), -d, sz * (h / 2 + o)) for o, d in prof]
    for c in range(4):
        for k in range(n - 1):
            a, b = c * n + k, ((c + 1) % 4) * n + k
            f.append((a, b, b + 1, a + 1))
    return auto(recalc(obj(name, v, f, m, loc=loc)), 30)


def rope(name, path, n, r, m, twist=0.42, loc=(0, 0, 0)):
    """Three laid strands around a path(t), t 0..1."""
    pts = [Vector(path(i / n)) for i in range(n + 1)]
    cum, out = 0.0, [[], [], []]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        if i: cum += (p - pts[i - 1]).length
        s = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized(); u = s.cross(d)
        for k in range(3):
            a = math.tau * (cum / (r * 2 / twist * 2.2) + k / 3)
            out[k].append(tuple(p + (s * math.cos(a) + u * math.sin(a)) * r * 0.54))
    obs = [tube(f"{name}{k}", q, r * 0.56, m, res=8, loc=loc) for k, q in enumerate(out)]
    for o in obs:
        for p in o.data.polygons: p.use_smooth = True
    return obs


def strap(name, pts, w, m, thick=0.012, across=(1, 0, 0)):
    """A ribbon of width w along pts."""
    a = Vector(across) * w / 2; v, f = [], []
    for i, p in enumerate(pts):
        p = Vector(p); d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized(); nrm = d.cross(Vector(across)).normalized() * thick
        v += [p - a, p + a, p + a + nrm, p - a + nrm]
    for i in range(len(pts) - 1):
        q = i * 4
        f += [(q + j, q + (j + 1) % 4, q + 4 + (j + 1) % 4, q + 4 + j) for j in range(4)]
    f += [(0, 3, 2, 1), tuple(len(v) - 4 + j for j in range(4))]
    return auto(recalc(obj(name, v, f, m)), 40)


def relief(name, s, size, depth, m, loc, rot=(math.pi / 2, 0, 0), font=True):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y, cu.resolution_u, cu.bevel_depth = s, size, depth, "CENTER", "CENTER", 3, size * 0.012
    if font: cu.font = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Rajdhani-Bold.ttf"), check_existing=True)
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    return to_mesh(o)


def spot(b, frm, to, watts, color="#fff1dc", angle=38, blend=0.7, soft=0.12, fixture=True):
    """A museum spotlight: the light, and the lamp it comes from, hanging off a ceiling track."""
    o = light("SPOT", frm, watts * 3.2, color, soft, to, "spot"); o.data.spot_size, o.data.spot_blend = math.radians(angle), blend
    o.parent = b.root
    if fixture:
        q = (Vector(to) - Vector(frm)).to_track_quat("-Z", "Y").to_euler()
        i = len(b.items)
        can = turn(f"can{i}", [(0, 0.05), (0.085, 0.05), (0.1, 0.0), (0.1, 0.02), (0.1, 0.34), (0.06, 0.38), (0, 0.38)], F("black"), frm, 24); can.rotation_euler = q
        lens = lathe(f"lens{i}", [(0, 0.045), (0.08, 0.045)], neon_("warmlamp", "#ffe3b8", 7), 20, frm, smooth=False); lens.rotation_euler = q
        arm = box(f"arm{i}", (0.03, 0.03, 0.34), (frm[0], frm[1], frm[2] + 0.3), F("black"))
        b.add(can, lens, arm)
    return o


def neon_(n, c, e):
    return mat("neon_" + n, c, emit=e)


def gallery(b, wall, floor, accent, slats=None, W=10.9, D=5.0, H=5.05):
    """The room itself: polished floor, plaster walls with a shadow gap, dark ceiling with light tracks, a hidden colour wash."""
    w = W / 2
    q = lambda n, pts, m: b.add(obj(n, pts, [(0, 1, 2, 3)], m))
    q("g_floor", [(-w, -0.02, 0.004), (w, -0.02, 0.004), (w, D, 0.004), (-w, D, 0.004)], floor)
    q("g_back", [(-w, D, 0), (w, D, 0), (w, D, H), (-w, D, H)], wall)
    q("g_left", [(-w, 0, 0), (-w, D, 0), (-w, D, H), (-w, 0, H)], wall)
    q("g_right", [(w, D, 0), (w, 0, 0), (w, 0, H), (w, D, H)], wall)
    q("g_ceil", [(-w, 0, H), (-w, D, H), (w, D, H), (w, 0, H)], F("black"))
    b.add(box("skirt", (W, 0.05, 0.16), (0, D - 0.03, 0.08), F("black")), box("skirtl", (0.05, D, 0.16), (-w + 0.03, D / 2, 0.08), F("black")), box("skirtr", (0.05, D, 0.16), (w - 0.03, D / 2, 0.08), F("black")))
    # Cove: a lip along the top of the back wall hides a coloured strip that washes down it
    b.add(box("cove", (W, 0.09, 0.4), (0, D - 0.42, H - 0.28), F("black")), box("covel", (W - 0.3, 0.05, 0.05), (0, D - 0.2, H - 0.32), neon_("cove_" + accent[1:], accent, 6)))
    o = light("AREA", (0, D - 0.2, H - 0.36), 420, accent, W - 0.6, (0, D - 0.05, 0), "cove", 0.12); o.parent = b.root
    for y in (0.95, 2.6): b.add(box(f"track{y}", (W - 1.2, 0.07, 0.05), (0, y, H - 0.06), F("black")))
    # Soft light from the visitor's side, so the fronts read and shadows fall backwards
    k = light("AREA", (-2.5, -3.2, 5.6), 620, "#ffe9cf", 3.0, (0.3, 2, 1.2), "front", 1.6); k.parent = b.root
    if slats:
        x0, x1, z0, z1, m = slats; n = round((x1 - x0) / 0.2)
        b.add(box("slatback", (x1 - x0, 0.03, z1 - z0), ((x0 + x1) / 2, D - 0.03, (z0 + z1) / 2), F("black")))
        for k in range(n): b.add(box(f"slat{k}", (0.115, 0.09, z1 - z0), (x0 + (k + 0.5) * (x1 - x0) / n, D - 0.09, (z0 + z1) / 2), m))


def drape(name, x0, x1, z0, z1, y, m, folds=9, deep=0.13):
    """A hanging curtain: folds that tighten towards the top and never repeat exactly."""
    nx, nz, v, f = folds * 10, 10, [], []
    for j in range(nz + 1):
        t = j / nz
        for i in range(nx + 1):
            u = i / nx; a = math.tau * folds * (u + 0.012 * math.sin(u * 17 + 3 * t)); d = deep * (0.55 + 0.45 * (1 - t)) * (1 + 0.35 * math.sin(u * 23))
            v.append((x0 + (x1 - x0) * u + 0.02 * math.sin(a * 0.5 + 4 * t), y - d * (0.5 + 0.5 * math.sin(a + 0.5 * math.sin(3 * t))), z0 + (z1 - z0) * t))
    for j in range(nz):
        for i in range(nx): q = j * (nx + 1) + i; f.append((q, q + 1, q + nx + 2, q + nx + 1))
    o = obj(name, v, f, m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def loft(name, rings, m, parent=None, loc=(0, 0, 0), deg=40):
    """Skins a stack of equal-length outlines and closes both ends."""
    n = len(rings[0]); v = [p for r in rings for p in r]
    f = [tuple(reversed(range(n)))] + [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rings) - 1) for i in range(n)] + [tuple(range((len(rings) - 1) * n, len(rings) * n))]
    return auto(obj(name, v, f, m, parent=parent, loc=loc), deg)
