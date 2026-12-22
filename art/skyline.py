# The city behind the museum: modelled towers, rendered by Cycles from the roof camera's position onto two curved plates.
# Usage: blender -b --factory-startup -P skyline.py -- <far|mid|all> <width> <samples> <outdir>
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import lib, world as W
from finish import F, auto

EYE = Vector((-3, -33, 11.5))           # the roof stop in world/engine.ts
U, V0, V1 = 1.25, -0.30, 0.56            # half angle across, and height range on a cylinder of radius 1; same in engine.ts
G0 = -14                                # street level, well below the plaza


def glass(name, cell, lit, warm, tint="#0b1116", depth=0.0):
    """Curtain wall: dark reflective glass, some rooms lit, each with its own colour, brightness and half-drawn blind."""
    if name in lib._mats: return lib._mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*lin(tint), 1); b.inputs["Roughness"].default_value = 0.12; b.inputs["Metallic"].default_value = 0.2
    new = lambda t, **k: [n := N.new("ShaderNode" + t), [setattr(n, a, v) for a, v in k.items()]][0]
    uv = new("UVMap"); div = new("VectorMath", operation="DIVIDE"); L.new(uv.outputs[0], div.inputs[0]); div.inputs[1].default_value = (*cell, 1)
    fl, fr = new("VectorMath", operation="FLOOR"), new("VectorMath", operation="FRACTION"); L.new(div.outputs[0], fl.inputs[0]); L.new(div.outputs[0], fr.inputs[0])
    wn = new("TexWhiteNoise", noise_dimensions="3D"); L.new(fl.outputs[0], wn.inputs["Vector"])
    sep = new("SeparateColor"); L.new(wn.outputs["Color"], sep.inputs[0]); xyz = new("SeparateXYZ"); L.new(fr.outputs[0], xyz.inputs[0]); fxyz = new("SeparateXYZ"); L.new(fl.outputs[0], fxyz.inputs[0])
    def M(op, a, c, cl=False):
        n = new("Math", operation=op, use_clamp=cl)
        for i, v in enumerate((a, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    fn = new("TexWhiteNoise", noise_dimensions="1D"); L.new(fxyz.outputs[1], fn.inputs["W"])  # whole floors left on
    on = M("ADD", M("LESS_THAN", wn.outputs["Value"], lit), M("MULTIPLY", M("LESS_THAN", fn.outputs["Value"], 0.035), M("LESS_THAN", wn.outputs["Value"], 0.75)), True)
    pane = M("MULTIPLY", M("MULTIPLY", M("GREATER_THAN", xyz.outputs[0], 0.1), M("LESS_THAN", xyz.outputs[0], 0.9)), M("MULTIPLY", M("GREATER_THAN", xyz.outputs[1], 0.22), M("LESS_THAN", xyz.outputs[1], 0.94)))
    blind = M("SUBTRACT", 1.0, M("MULTIPLY", M("GREATER_THAN", xyz.outputs[1], M("SUBTRACT", 1.15, sep.outputs[1])), 0.75))
    glowk = M("ADD", 0.45, M("MULTIPLY", xyz.outputs[1], 0.8))  # ceilings are brighter than floors
    st = M("MULTIPLY", M("MULTIPLY", on, pane), M("MULTIPLY", M("MULTIPLY", blind, glowk), M("ADD", 0.12, M("MULTIPLY", M("POWER", sep.outputs[0], 3.0), 2.2))))
    mix = new("Mix", data_type="RGBA"); L.new(M("GREATER_THAN", sep.outputs[2], warm), mix.inputs[0]); mix.inputs[6].default_value = (*lin("#ffbf80"), 1); mix.inputs[7].default_value = (*lin("#cfe4f2"), 1)
    L.new(mix.outputs[2], b.inputs["Emission Color"]); L.new(st, b.inputs["Emission Strength"])
    lib._mats[name] = m
    return m


def shaft(name, plan, z0, z1, m, top=None, taper=1.0, shift=(0, 0)):
    """A tower body over any floor plan, with window UVs in metres: along the wall, and up."""
    n = len(plan); cx, cy = sum(p[0] for p in plan) / n, sum(p[1] for p in plan) / n
    up = [(cx + (x - cx) * taper + shift[0], cy + (y - cy) * taper + shift[1]) for x, y in plan]
    v = [(x, y, z0) for x, y in plan] + [(x, y, z1) for x, y in up]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
    o = obj(name, v, f, m); o.data.materials.append(top or F("black")); o.data.polygons[-1].material_index = 1
    uv = o.data.uv_layers.new(name="UVMap"); off = random.randint(0, 900) * 10.0; d = 0
    for i in range(n):
        a, b = Vector(plan[i]), Vector(plan[(i + 1) % n]); w = (b - a).length
        for l, q in zip(o.data.polygons[i].loop_indices, ((d, 0), (d + w, 0), (d + w, z1 - z0), (d, z1 - z0))): uv.data[l].uv = (q[0] + off, q[1])
        d += w + 50
    return o


rect = lambda x, y, w, d, a=0.0: [(x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a)) for p, q in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
circ = lambda x, y, r, n=28: [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n)) for i in range(n)]
line = lambda c, e: mat(f"neon_l{c[1:]}{e}", c, emit=e)


class Build:
    """Gathers ribs, slabs and lamps so thousands of small parts stay a few meshes."""
    def __init__(self): self.p = {}
    def bar(self, m, c, size, a=0.0):
        v, f = self.p.setdefault(m, ([], [])); b = len(v); w, d, h = (s / 2 for s in size)
        for z in (-h, h):
            for p, q in ((-w, -d), (w, -d), (w, d), (-w, d)): v.append((c[0] + p * math.cos(a) - q * math.sin(a), c[1] + p * math.sin(a) + q * math.cos(a), c[2] + z))
        f += [(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7)] + [(b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i) for i in range(4)]
    def ribs(self, m, x, y, w, d, a, z0, z1, step, t=0.16):
        for s, L, D in ((0, w, d), (1, d, w)):
            n = max(1, round(L / step))
            for k in range(n + 1):
                for g in (-1, 1):
                    p, q = (-L / 2 + L * k / n, g * D / 2) if s == 0 else (g * D / 2, -L / 2 + L * k / n)
                    self.bar(m, (x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a), (z0 + z1) / 2), (t, t * 1.6, z1 - z0) if s == 0 else (t * 1.6, t, z1 - z0), a)
    def slabs(self, m, x, y, w, d, a, z0, z1, step, t=0.14, out=0.16):
        z = z0
        while z < z1: self.bar(m, (x, y, z), (w + out, d + out, t), a); z += step
    def roof(self, rnd, x, y, w, d, a, z):
        """Parapet, plant rooms, ducts, tanks and masts."""
        c, s = math.cos(a), math.sin(a); at = lambda p, q, h: (x + p * c - q * s, y + p * s + q * c, z + h)
        k = F("fin")
        for g in (-1, 1): self.bar(k, at(0, g * d / 2, 0.3), (w, 0.2, 0.7), a); self.bar(k, at(g * w / 2, 0, 0.3), (0.2, d, 0.7), a)
        self.bar(F("wall"), at(rnd.uniform(-.2, .2) * w, rnd.uniform(-.1, .2) * d, 0.9), (w * 0.35, d * 0.35, 1.8), a)
        for _ in range(rnd.randint(3, 7)): self.bar(rnd.choice([k, F("steel"), F("wall")]), at(rnd.uniform(-.4, .4) * w, rnd.uniform(-.4, .4) * d, 0.35), (rnd.uniform(.5, 1.5), rnd.uniform(.5, 1.2), rnd.uniform(.5, 1.1)), a)
        if rnd.random() < 0.6: self.bar(k, at(rnd.uniform(-.3, .3) * w, 0, 1.8), (0.07, 0.07, 3.4), a)
    def done(self, tag): return [obj(f"{tag}{i}", v, f, m) for i, (m, (v, f)) in enumerate(self.p.items())]


def tower(b, rnd, kind, x, y, h, w, neon=None):
    a = rnd.uniform(-0.25, 0.25) + math.atan2(EYE.x - x, y - EYE.y) * 0.6; d = w * rnd.uniform(0.75, 1.05); z1 = G0 + h; c, s = math.cos(a), math.sin(a)
    at = lambda p, q, z: (x + p * c - q * s, y + p * s + q * c, z)
    n = f"t{len(bpy.data.objects)}"; dense = glass("g_dense", (0.55, 0.95), 0.2, 0.55); sparse = glass("g_sparse", (0.8, 1.1), 0.13, 0.35); band = glass("g_band", (1.7, 0.95), 0.24, 0.75)
    lamp = line(neon, 7) if neon else None
    if kind == "slab":
        shaft(n, rect(x, y, w, d, a), G0, z1, dense); b.ribs(F("fin"), x, y, w, d, a, G0, z1, 1.1); b.slabs(F("fin"), x, y, w, d, a, G0, z1, 3.8, 0.3)
        b.bar(F("fin"), at(0, 0, z1 + 0.6), (w + 0.3, d + 0.3, 1.2), a); b.roof(rnd, x, y, w * 0.8, d * 0.8, a, z1 + 1.2)
        if lamp:
            for g in (-1, 1): b.bar(lamp, at(g * w * 0.5, -d * 0.52, (G0 + z1) / 2 + h * 0.1), (0.14, 0.14, h * 0.8), a)
            b.bar(lamp, at(0, -d * 0.52, z1 + 0.9), (w, 0.14, 0.14), a)
    elif kind == "grid":
        shaft(n, rect(x, y, w, d, a), G0, z1, band); b.slabs(F("wall"), x, y, w, d, a, G0, z1, 0.95, 0.24, 0.3); b.ribs(F("wall"), x, y, w, d, a, G0, z1, w / 3, 0.35); b.roof(rnd, x, y, w, d, a, z1)
    elif kind == "deco":
        z, ww, dd = G0, w, d
        for t, k in enumerate((0.56, 0.22, 0.14, 0.08)):
            hh = h * k; shaft(f"{n}_{t}", rect(x, y, ww, dd, a), z, z + hh, sparse); b.ribs(F("wall"), x, y, ww, dd, a, z, z + hh + 0.5, 0.95, 0.26); b.bar(F("wall"), at(0, 0, z + hh + 0.15), (ww + 0.4, dd + 0.4, 0.5), a)
            for g in (-1, 1): b.bar(mat("neon_up", "#ffd9a6", emit=4), at(g * ww * 0.3, -dd * 0.52, z + hh + 0.5), (ww * 0.16, 0.12, 0.1), a)
            z += hh; ww *= 0.74; dd *= 0.74
        shaft(n + "_p", rect(x, y, ww, dd, a), z, z + 4, F("steel"), taper=0.05); b.bar(F("fin"), at(0, 0, z + 6.5), (0.12, 0.12, 6), a); b.bar(mat("neon_red", "#ff2b2b", emit=20), at(0, 0, z + 9.6), (0.22, 0.22, 0.22), a)
    elif kind == "round":
        for p, q, k, r in ((0, 1.6, 1.0, 0.36), (-0.72, 0, 0.74, 0.27), (0.72, 0, 0.74, 0.27)):
            X, Y, Z = at(p * w * 0.8, q * d * 0.2, G0 + h * k); shaft(f"{n}_{p}", circ(X, Y, w * r), G0, Z, dense)
            for j in range(22):
                t = math.tau * j / 22; b.bar(F("fin"), (X + w * r * math.cos(t), Y + w * r * math.sin(t), (G0 + Z) / 2), (0.14, 0.3, Z - G0), t)
            for zz in range(int(G0), int(Z), 4): lathe(f"{n}r{p}{zz}", [(w * r + 0.05, zz), (w * r + 0.16, zz), (w * r + 0.16, zz + 0.3), (w * r + 0.05, zz + 0.3)], F("fin"), 28, (X, Y, 0), smooth=False)
            lathe(f"{n}c{p}", [(0, Z + 1.6), (w * r * 0.9, Z + 1.6), (w * r + 0.2, Z + 0.6), (w * r + 0.2, Z)], F("fin"), 28, (X, Y, 0), smooth=False)
            if lamp:
                lathe(f"{n}n{p}", [(w * r + 0.24, Z + 0.3), (w * r + 0.24, Z + 0.46)], lamp, 28, (X, Y, 0), smooth=False)
                b.bar(lamp, (X + c * 0 + (w * r + 0.2) * s, Y - (w * r + 0.2) * c, (G0 + Z) / 2 + 4), (0.18, 0.18, (Z - G0) * 0.8), a)
    elif kind == "blade":
        pl = [at(-w / 2, -d / 2, 0)[:2], at(w / 2, -d / 2, 0)[:2], at(w * 0.42, d / 2, 0)[:2], at(-w * 0.1, d / 2, 0)[:2]]
        o = shaft(n, pl, G0, z1, dense, taper=0.42, shift=(w * 0.16 * c, w * 0.16 * s))
        me = o.data; me.vertices[4].co.z -= h * 0.12; me.vertices[7].co.z -= h * 0.07
        for i in (0, 1):
            p0, p1 = me.vertices[i].co, me.vertices[4 + i].co; tube(f"{n}e{i}", [tuple(p0), tuple(p1)], 0.16, lamp if lamp and i == 0 else F("steel"))
        tube(f"{n}t", [tuple(me.vertices[4].co), tuple(me.vertices[5].co)], 0.1, lamp or F("steel"))
    elif kind == "twin":
        for g in (-1, 1):
            X, Y, _ = at(g * w * 0.29, 0, 0); shaft(f"{n}{g}", rect(X, Y, w * 0.5, d * 0.7, a), G0, z1, dense); b.ribs(F("fin"), X, Y, w * 0.5, d * 0.7, a, G0, z1 + 1, 0.8, 0.2)
            shaft(f"{n}{g}s", rect(X, Y, w * 0.5, d * 0.7, a), z1, z1 + w * 0.5, F("steel"), taper=0.12); b.bar(mat("neon_red", "#ff2b2b", emit=20), (X, Y, z1 + w * 0.5 + 0.3), (0.24, 0.24, 0.24))
            for k in (-1, 1):
                qx, qy, _ = at(g * w * 0.29 + k * w * 0.2, -d * 0.37, 0); b.bar(mat("neon_cold", "#dff0ff", emit=6), (qx, qy, z1 - 2.5), (0.12, 0.12, 5), a)
        shaft(n + "m", rect(x, y, w * 0.3, d * 0.55, a), G0, z1 - h * 0.12, sparse)
    elif kind == "low":
        z1 = G0 + h; shaft(n, rect(x, y, w, d, a), G0, z1, rnd.choice([sparse, band])); b.slabs(F("wall"), x, y, w, d, a, G0, z1, 1.9, 0.24, 0.2); b.ribs(F("wall"), x, y, w, d, a, G0, z1, 2.2, 0.3); b.roof(rnd, x, y, w, d, a, z1)


def polar(deg, r): t = math.radians(deg); return EYE.x + r * math.sin(t), EYE.y + r * math.cos(t)


def mid():
    rnd, b = random.Random(4), Build(); random.seed(4)
    # Landmarks placed by eye: angle from the camera's axis, distance, height, width
    for kind, deg, r, h, w, n in [
        ("blade", -57, 112, 66, 15, "#3f9dff"), ("slab", -48.5, 118, 44, 13, None), ("deco", -40, 128, 50, 14, None), ("slab", -31, 112, 42, 15, None), ("round", -23.5, 134, 62, 16, "#3f9dff"),
        ("grid", -14.5, 116, 34, 14, None), ("twin", 12, 128, 52, 17, None), ("slab", 20.5, 116, 44, 13, "#5fe0c8"), ("deco", 29, 130, 58, 15, None), ("grid", 37, 114, 38, 14, None),
        ("blade", 45.5, 126, 60, 14, None), ("slab", 54, 114, 46, 14, "#3f9dff"), ("grid", 62, 118, 40, 14, None), ("round", -66, 128, 46, 14, None), ("twin", 69, 128, 48, 15, None)]:
        x, y = polar(deg, r); tower(b, rnd, kind, x, y, h, w, n)
    for k in range(46):  # low blocks at their feet
        x, y = polar(-70 + 140 * (k + rnd.uniform(.1, .9)) / 46, rnd.uniform(100, 110)); tower(b, rnd, "low", x, y, rnd.uniform(14, 25), rnd.uniform(7, 12))
    return b.done("mid")


def far():
    rnd, b = random.Random(9), Build(); random.seed(9)
    for ring, (r0, r1, n) in enumerate(((160, 185, 34), (200, 240, 46), (270, 330, 60))):
        for k in range(n):
            x, y = polar(-74 + 148 * (k + rnd.uniform(0, 1)) / n, rnd.uniform(r0, r1)); big = rnd.random()
            tower(b, rnd, rnd.choice(["slab", "grid", "deco", "slab"]), x, y, (rnd.uniform(24, 46) if big < .75 else rnd.uniform(56, 84)) * (1 + ring * 0.12), rnd.uniform(10, 17), rnd.choice(["#3f9dff", "#5fe0c8", None, None, None, None, None, None]))
    # The city's carpet of lamps running to the horizon
    for k in range(5200):
        t, r = rnd.uniform(-76, 76), 170 + 900 * rnd.random() ** 1.6; x, y = polar(t, r); q = 0.12 + r * 0.0006
        b.bar(mat(*rnd.choice([("neon_s1", "#ffb066", 0.6, 0, 9), ("neon_s1", "#ffb066", 0.6, 0, 9), ("neon_s2", "#dceeff", 0.6, 0, 7), ("neon_s3", "#ff4a3a", 0.6, 0, 6)])), (x, y, G0 + rnd.uniform(0.5, 9) * (1 if r < 500 else .4)), (q, q, q))
    return b.done("far")


def night():
    w = bpy.data.worlds.new("n"); bpy.context.scene.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*lin("#2a333b"), 1); bg.inputs[1].default_value = 0.42
    light("SUN", (0, 0, 50), 0.42, "#a9c4dc", 0.3, (60, 46, 0), "moon")
    for deg, r, e, c in ((-52, 112, 9000, "#4aa0ff"), (-20, 113, 9000, "#ffb070"), (18, 113, 8000, "#6fd8d0"), (40, 112, 9000, "#ffb070"), (62, 113, 6000, "#ff5a5a")):  # street glow rising between the blocks
        x, y = polar(deg, r); light("AREA", (x, y, G0 + 3), e, c, 26, (x, y + 4, 60), "street", 10)


def shoot(path, wpx, smp):
    sc = bpy.context.scene; cd = bpy.data.cameras.new("pano"); c = bpy.data.objects.new("pano", cd); sc.collection.objects.link(c); sc.camera = c
    c.location = EYE; c.rotation_euler = (math.pi / 2, 0, 0); cd.type = "PANO"; cd.clip_end = 3000
    o = cd if hasattr(cd, "panorama_type") else cd.cycles
    o.panorama_type = "CENTRAL_CYLINDRICAL"
    for k, v in (("range_u_min", -U), ("range_u_max", U), ("range_v_min", V0), ("range_v_max", V1), ("radius", 1.0)): setattr(o, "central_cylindrical_" + k, v)
    gpu(sc, smp); sc.cycles.use_auto_tile, sc.cycles.tile_size = True, 1024; sc.render.film_transparent = True; sc.view_settings.view_transform = "Standard"
    vl = bpy.context.view_layer; vl.use_pass_z = True
    sc.render.resolution_x, sc.render.resolution_y = wpx, round(wpx * (V1 - V0) / (2 * U)); sc.render.filepath = path
    st = sc.render.image_settings
    if hasattr(st, "media_type"): st.media_type = "MULTI_LAYER_IMAGE"
    st.file_format = "OPEN_EXR_MULTILAYER"; st.color_depth = "16"; bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    which, wpx, smp, out = sys.argv[sys.argv.index("--") + 1:][:4]
    reset(); night(); (far if which == "far" else mid)()
    F("black"); import finish; finish.stamp([o for o in bpy.data.objects if o.type == "MESH"])
    shoot(os.path.join(out, which + ".exr"), int(wpx), int(smp))
