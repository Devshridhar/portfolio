# Zari, the guide: a small porcelain robot in a Chanderi vest (East Vest's product), riding a hover disc.
# Every moving part is its own object with its origin at the joint, so the site can pose it in code.
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

HERE = os.path.dirname(os.path.abspath(__file__))


def vest_texture():
    """Raspberry cloth with small gold butis (the woven motif Chanderi is known for)."""
    path = os.path.join(HERE, "vest.png")
    import numpy as np
    n = 512
    y, x = np.mgrid[0:n, 0:n] / n
    base = np.array([1.0, 0.83, 0.02])
    img = np.ones((n, n, 4))
    weave = 0.93 + 0.07 * np.sin(x * n * math.pi / 2) * np.sin(y * n * math.pi / 2)
    img[..., :3] = base * weave[..., None]
    gold = np.array([0.93, 0.66, 0.0])  # tone on tone, like a woven motif
    cells = 4
    for shift in (0, 1):
        cx = (x * cells + 0.5 * shift) % 1 - 0.5
        cy = (y * cells + 0.5 * shift) % 1 - 0.5
        r, a = np.hypot(cx, cy), np.arctan2(cy, cx)
        petal = r < 0.17 * np.abs(np.cos(a * 2.5)) ** 0.6
        core = (r > 0.03) & (r < 0.05)
        img[petal & ~core, :3] = gold
    im = bpy.data.images.new("vest", n, n)
    im.pixels = img[::-1].astype("float32").ravel()
    im.filepath_raw, im.file_format = path, "PNG"
    im.save()
    return im


def build(parent=None, face=True):
    white = mat("porcelain", "#f4f6f1", 0.28, coat=0.6)
    dark = mat("joint", "#141c22", 0.45)
    glass = mat("visor", "#05090c", 0.08, coat=1.0)
    gold = mat("zari_trim", "#10171c", 0.3, 0.6)
    glow = mat("glow", "#7fd6ff", 0.4, emit=6)
    sole = mat("sole", "#ffe11a", 0.5)
    cloth = mat("chanderi", "#ffd60a", 0.55)
    if not any(n.type == "TEX_IMAGE" for n in cloth.node_tree.nodes):
        t = cloth.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = vest_texture()
        b = next(n for n in cloth.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        cloth.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])

    root = empty("zari", parent=parent)
    body = empty("body", (0, 0, 0.574), root)

    # Torso: a pear shape. The vest is a shell over the same profile.
    prof = [(0.0, -0.10), (0.16, -0.09), (0.235, -0.03), (0.262, 0.06), (0.255, 0.16), (0.225, 0.27), (0.17, 0.36), (0.10, 0.40), (0.0, 0.41)]
    fine = smoothprof(prof, 5)
    lathe("torso", fine, white, 40, parent=body)
    lathe("hip", [(0, -0.14), (0.13, -0.135), (0.17, -0.09), (0.15, -0.05), (0, -0.05)], dark, 32, parent=body)
    vest(body, fine, cloth, gold)
    lathe("neck", [(0.075, 0.37), (0.065, 0.46)], dark, 24, parent=body)

    # Head
    head = empty("head", (0, 0, 0.45), body)
    a, b, c, p = 0.40, 0.33, 0.31, 3.4
    zc = 0.29
    blobcube("skull", (a, b, c), white, p, 16, (0, 0, zc), head)
    va, vb, vc, vp, vy = 0.315, 0.10, 0.205, 4.0, -0.262
    blobcube("visor_m", (va, vb, vc), glass, vp, 14, (0, vy, zc - 0.005), head)
    # The face is drawn on this patch at runtime.
    N, v, f = 16, [], []
    for i in range(N + 1):
        for j in range(N + 1):
            x, z = (i / N - 0.5) * 2 * va * 0.86, (j / N - 0.5) * 2 * vc * 0.86
            y = -vb * max(0, 1 - abs(x / va) ** vp - abs(z / vc) ** vp) ** (1 / vp) - 0.004
            v.append((x, y, z))
    for i in range(N):
        for j in range(N):
            q = i * (N + 1) + j
            f.append((q, q + N + 1, q + N + 2, q + 1))
    fo = obj("face", v, f, mat("face", "#7fd6ff", 0.4, alpha=0.999), True, head, (0, vy, zc - 0.005))
    uv = fo.data.uv_layers.new(name="UVMap")
    for poly in fo.data.polygons:
        for li in poly.loop_indices:
            k = fo.data.loops[li].vertex_index
            uv.data[li].uv = ((k // (N + 1)) / N, (k % (N + 1)) / N)
    if face:  # stand-in eyes and mouth for still renders
        fo.hide_render = True
        for s in (-1, 1):
            blobcube(f"eye{s}", (0.034, 0.008, 0.062), glow, 2.4, 8, (s * 0.115, vy - 0.108, zc + 0.03), head)
        pts = [(0.075 * math.cos(t), vy - 0.107, zc - 0.055 + 0.045 * math.sin(t)) for t in [math.pi + math.pi * i / 12 for i in range(13)]]
        tube("smile", pts, 0.011, glow, head)
    for s in (-1, 1):
        e = lathe(f"ear{s}", [(0, 0), (0.105, 0), (0.115, 0.02), (0.105, 0.05), (0.07, 0.06), (0, 0.06)], dark, 32, (s * 0.385, 0, zc), head)
        e.rotation_euler[1] = s * math.pi / 2
        g = lathe(f"earglow{s}", ringprof(0.078, 0.010, 0.062), glow, 32, (s * 0.385, 0, zc), head)
        g.rotation_euler[1] = s * math.pi / 2
    tube("stem", [(0, 0, zc + 0.29), (0, 0, zc + 0.34)], 0.014, dark, head)
    lathe("lamp", smoothprof([(0, 0), (0.034, 0.012), (0.045, 0.045), (0.028, 0.095), (0, 0.145)], 5), glow, 20, (0, 0, zc + 0.335), head)

    # Arms and legs
    for s, side in ((-1, "L"), (1, "R")):  # L is screen-left
        arm = empty(f"arm{side}", (s * 0.235, 0, 0.29), body)
        blobcube(f"shoulder{side}", (0.075, 0.075, 0.075), dark, 2, 8, parent=arm)
        lathe(f"upper{side}", capsule(0.048, 0.19), white, 20, (0, 0, -0.19), arm)
        fore = empty(f"fore{side}", (0, 0, -0.21), arm)
        blobcube(f"elbow{side}", (0.05, 0.05, 0.05), dark, 2, 8, parent=fore)
        lathe(f"lower{side}", [(0.0, -0.17), (0.066, -0.168), (0.07, -0.15), (0.045, -0.02), (0, 0)], white, 20, parent=fore)
        lathe(f"cuff{side}", ringprof(0.068, 0.009, -0.155), gold, 24, parent=fore)
        hand = empty(f"hand{side}", (0, 0, -0.18), fore)
        blobcube(f"palm{side}", (0.058, 0.048, 0.062), dark, 2.6, 8, (0, 0, -0.045), hand)
        th = blobcube(f"thumb{side}", (0.022, 0.022, 0.04), dark, 2.2, 6, (-s * 0.052, -0.02, -0.03), hand)
        th.rotation_euler[1] = s * 0.5
        for k in range(3):
            blobcube(f"finger{side}{k}", (0.02, 0.022, 0.038), dark, 2.2, 6, ((k - 1) * 0.037, 0, -0.112), hand)
        arm.rotation_euler[1] = -s * 0.28
        leg = empty(f"leg{side}", (s * 0.105, 0, -0.10), body)
        lathe(f"thigh{side}", capsule(0.056, 0.17), dark, 20, (0, 0, -0.17), leg)
        shin = empty(f"shin{side}", (0, 0, -0.18), leg)
        lathe(f"calf{side}", [(0.0, -0.21), (0.092, -0.21), (0.096, -0.19), (0.07, -0.05), (0.05, 0.0), (0, 0.01)], white, 24, parent=shin)
        blobcube(f"foot{side}", (0.098, 0.145, 0.065), white, 2.8, 10, (0, -0.045, -0.235), shin)
        blobcube(f"sole{side}", (0.104, 0.152, 0.03), sole, 3, 10, (0, -0.045, -0.282), shin)

    # Hover disc: brass rim, stepped underside like the well itself.
    disc = empty("disc", (0, 0, 0), root)
    lathe("deck", [(0, -0.02), (0.44, -0.02), (0.47, -0.04), (0.47, -0.075), (0, -0.075)], dark, 8, parent=disc, smooth=False)
    lathe("rim", [(0.47, -0.035), (0.50, -0.035), (0.50, -0.08), (0.47, -0.08), (0.47, -0.035)], gold, 8, parent=disc, smooth=False)
    for i, r in enumerate((0.38, 0.27, 0.16)):
        z = -0.075 - i * 0.055
        lathe(f"tier{i}", [(0, z - 0.055), (r, z - 0.055), (r, z), (0, z)], white, 8, parent=disc, smooth=False)
    lathe("jet", [(0, -0.26), (0.11, -0.245), (0.11, -0.238), (0, -0.238)], glow, 8, parent=disc, smooth=False)
    return root


def smoothprof(prof, k):
    out = []
    P = [prof[0], *prof, prof[-1]]
    for i in range(1, len(P) - 2):
        for j in range(k):
            t = j / k
            q = []
            for d in range(2):
                a, b, c, e = (P[i + o][d] for o in (-1, 0, 1, 2))
                q.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (-a + 3 * b - 3 * c + e) * t ** 3))
            out.append((max(0, q[0]), q[1]))
    return [*out, prof[-1]]


def capsule(r, h, n=5):
    lo = [(r * math.sin(i / n * math.pi / 2), r - r * math.cos(i / n * math.pi / 2)) for i in range(n + 1)]
    return [*lo, *[(x, h - z) for x, z in reversed(lo)]]


def ringprof(r, t, z, n=8):
    return [(r + t * math.cos(math.tau * i / n), z + t * math.sin(math.tau * i / n)) for i in range(n + 1)]


def vest(body, prof, cloth, gold):
    zs = [i / 28 for i in range(29)]
    z0, z1 = -0.065, 0.345
    def rad(z):
        for (r0, a), (r1, b) in zip(prof, prof[1:]):
            if a <= z <= b and b > a:
                return r0 + (r1 - r0) * (z - a) / (b - a)
        return 0.1
    def gap(t):  # half-angle of the front opening: narrow at the hem, a V at the neck
        return 0.10 + (0.0 if t < 0.42 else 1.0 * ((t - 0.42) / 0.58) ** 1.3)
    M, v, uvs = 48, [], []
    for t in zs:
        z = z0 + (z1 - z0) * t
        r = rad(z) + 0.020 + 0.012 * (1 - t) ** 3
        g = gap(t)
        for i in range(M + 1):
            a = -math.pi / 2 + g + (math.tau - 2 * g) * i / M
            v.append((r * math.cos(a), r * math.sin(a), z))
            uvs.append((a / math.tau * 5, t * 1.6))
    f = [(j * (M + 1) + i, j * (M + 1) + i + 1, (j + 1) * (M + 1) + i + 1, (j + 1) * (M + 1) + i) for j in range(28) for i in range(M)]
    o = obj("vest", v, f, cloth, True, body)
    uv = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:
        uv.data[l.index].uv = uvs[l.vertex_index]
    md = o.modifiers.new("s", "SOLIDIFY")
    md.thickness, md.offset = 0.012, 1
    out = lambda p: (p[0] * 1.035, p[1] * 1.035, p[2])
    left = [out(v[j * (M + 1)]) for j in range(29)]
    right = [out(v[j * (M + 1) + M]) for j in range(29)]
    top = [out(q) for q in v[28 * (M + 1):]]
    hem = [out(q) for q in v[:M + 1]]
    tube("trim_neck", [*left, *top[1:-1], *reversed(right)], 0.0115, gold, body)
    tube("trim_hem", hem, 0.0115, gold, body)
    for k, t in enumerate((4, 8, 12)):
        q = v[t * (M + 1)]
        blobcube(f"button{k}", (0.017, 0.012, 0.017), gold, 2.2, 6, (q[0] + 0.035, q[1] - 0.012, q[2]), body)


def export(path):
    """One mesh per joint and material, so the browser draws few objects."""
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.modifiers:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            o.modifiers.clear(); o.data = me
    groups = {}
    for o in bpy.data.objects:
        if o.type == "MESH":
            groups.setdefault((o.parent.name, o.data.materials[0].name), []).append(o)
    for (p, m), objs in groups.items():
        par = bpy.data.objects[p]
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.data.transform(o.matrix_basis); o.matrix_basis.identity(); o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1: bpy.ops.object.join()
        objs[0].name = f"{p}_{m}"
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_animations=False)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]
    reset()
    _z = build(face=not out.endswith(".glb"))
    if out.endswith(".glb"):
        # The collectible: a hexagonal data core, one hidden on every floor.
        core = empty("core")
        lathe("core_a", [(0, -0.09), (0.30, -0.09), (0.36, -0.05), (0.36, 0.05), (0.30, 0.09), (0, 0.09)], mat("vis2", "#10171c", 0.25, 0.7), 6, parent=core, smooth=False)
        lathe("core_b", [(0, -0.12), (0.17, -0.12), (0.17, 0.12), (0, 0.12)], mat("coreglow", "#ffe11a", emit=6), 6, parent=core, smooth=False)
        lathe("core_c", ringprof(0.36, 0.022, 0.0), mat("coreglow"), 6, parent=core, smooth=False)
        export(out); sys.exit()
    objs = bpy.data.objects
    objs["armR"].rotation_euler = (0, -2.0, 0)
    objs["foreR"].rotation_euler = (0, -0.75, 0)
    objs["head"].rotation_euler = (0.05, 0.09, 0.12)
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (*lin("#4f8f8a"), 1); bg.inputs[1].default_value = 0.5
    light("AREA", (-3, -4, 4), 260, "#ffd9a8", 2.5, (0, 0, 0.8))
    light("AREA", (3.5, 2, 3), 320, "#7fe8d0", 2, (0, 0, 0.8))
    light("AREA", (2, -4, 1), 60, "#ffffff", 3, (0, 0, 0.8))
    camera((1.1, -4.6, 1.35), (0, 0, 0.72), 27)
    gpu(bpy.context.scene, 64)
    render(out, 900, 1000)
