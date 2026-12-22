# What sits inside each bay. Every object stands for a confirmed fact in content/profile.ts.
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from world import *
import zari as Z

M = lambda n: {
    "wood": mat("wood", "#33434f", 0.6), "ink": mat("ink", "#121a20", 0.5), "cream": mat("cream", "#eef3f5", 0.6),
    "rasp": mat("rasp", "#e0203a", 0.55), "mari": mat("mari", "#ffd60a", 0.55), "teal": mat("teal", "#1c86d1", 0.55),
    "leaf": mat("leaf", "#2fae62", 0.6), "post": mat("post", "#e5231f", 0.45), "white": mat("whitep", "#f4f7f8", 0.5),
    "inlay": mat("panel", PANEL, 0.5), "rope": mat("rope", "#e2c08a", 0.8), "sky": mat("skyp", "#8fd4ff", 0.5),
    "gold": mat("gold", "#f0b13c", 0.3, 1.0), "silver": mat("silver", "#cfd6d8", 0.28, 1.0), "bronze": mat("bronze", "#b8703c", 0.34, 1.0),
    "led": neon("ice", 5), "warm": neon("ice", 5),
}[n]


class Bay:
    """Collects objects in bay space: x across, y into the wall (0 = wall face), z up from the ledge."""
    def __init__(self, i):
        self.i, self.items = i, []
        a = ANG[SIDES[i]]
        y = half(i)
        self.root = empty(f"P{i}", (-math.sin(a) * y, math.cos(a) * y, -H * (i + 1)))
        self.root.rotation_euler[2] = a

    def add(self, *objs):
        for o in objs:
            if o.parent is None:
                o.parent = self.root
            self.items.append(o)
        return objs[0]

    def pic(self, name, w, h, loc, rx=0.0, rz=0.0):
        o = obj(f"pic_{name}", [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], mat("picture", "#ffffff"), loc=loc)
        uv = o.data.uv_layers.new(name="UVMap")
        for l, c in zip(o.data.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[l.index].uv = c
        o.rotation_euler = (rx, 0, rz)
        self.add(o)

    def hot(self, name, loc):
        self.add(empty(f"hot_{name}", loc))


def fittings(b, i, spots):
    """Shared museum hardware: ceiling light bars and a lit floor ring under each piece."""
    for x in (-3.2, 0, 3.2):
        b.add(box(f"bar{i}{x}", (2.2, 0.1, 0.05), (x, 1.0, BAY_H + 0.26), M("led")), box(f"bar2{i}{x}", (2.2, 0.1, 0.05), (x, 3.4, BAY_H + 0.26), M("led")))
    for k, (x, y, r) in enumerate(spots):
        b.add(ring(f"spot{i}{k}", r, 0.018, M("led"), (x, y, 0.02), seg=48))


def ring(name, r, t, m, loc, rot=(0, 0, 0), seg=40):
    o = tube(name, [(r * math.cos(math.tau * i / seg), r * math.sin(math.tau * i / seg), 0) for i in range(seg)], t, m, closed=True)
    o.location, o.rotation_euler = loc, rot
    return o


def books(b, x, y, z, cols, w=0.55, d=0.4):
    for k, c in enumerate(cols):
        h = 0.09 + 0.02 * (k % 3)
        o = box(f"bk{x:.1f}{z:.1f}{k}", (w - 0.03 * k, d, h), (x + 0.02 * (k % 2), y, z + h / 2), M(c), 0.012, rot=0.12 * ((k * 7) % 5 - 2))
        b.add(o)
        z += h
    return z


def text(name, s, size, depth, m, loc, rx=math.pi / 2):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y, cu.resolution_u = s, size, depth, "CENTER", "CENTER", 3
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, (rx, 0, 0)
    return to_mesh(o)


def about():
    b = Bay(0)
    # Desk with laptop, books and lamp
    b.add(box("desk", (2.9, 1.15, 0.12), (0, 1.5, 1.02), M("wood"), 0.03))
    for sx in (-1.3, 1.3):
        b.add(box(f"dl{sx}", (0.12, 1.0, 0.98), (sx, 1.5, 0.49), M("ink"), 0.02))
    b.add(box("lap", (0.95, 0.62, 0.04), (0.1, 1.3, 1.1), M("white"), 0.015))
    s = b.add(box("lapscr", (0.95, 0.04, 0.62), (0.1, 1.66, 1.42), M("white"), 0.015)); s.rotation_euler[0] = -0.22
    b.pic("laptop", 0.86, 0.53, (0.1, 1.625, 1.42), -0.22)
    top = books(b, -1.0, 1.5, 1.08, ["rasp", "mari", "teal", "cream", "ink"])
    books(b, 1.05, 1.55, 1.08, ["teal", "mari", "rasp"], 0.5, 0.36)
    b.add(lathe("stool", [(0, 0.55), (0.34, 0.55), (0.36, 0.62), (0, 0.66)], M("mari"), 24, (0.1, 0.35, 0)),
          lathe("stoolleg", [(0.26, 0), (0.26, 0.05), (0.05, 0.08), (0.05, 0.56)], M("ink"), 24, (0.1, 0.35, 0)))
    # Shelf: Physics, Chemistry, Maths, Biology
    b.add(box("shelf", (6.6, 0.7, 0.12), (0, 4.2, 2.35), M("inlay"), 0.03))
    y, z = 4.15, 2.41
    for k in range(3):
        b.add(ring(f"atom{k}", 0.42, 0.024, M("teal"), (-2.5, y, z + 0.62), (0.42, k * math.pi / 3, 0.0)))
    b.add(blobcube("nucleus", (0.11,) * 3, M("rasp"), 2, 8, (-2.5, y, z + 0.62)), lathe("atomstand", [(0.2, 0), (0.2, 0.05), (0.03, 0.09), (0.03, 0.55)], M("ink"), 20, (-2.5, y, z)))
    b.add(lathe("flask", Z.smoothprof([(0, 0), (0.33, 0.01), (0.34, 0.08), (0.1, 0.55), (0.09, 0.82), (0.13, 0.86)], 3), M("sky"), 28, (-0.85, y, z)),
          lathe("liquid", [(0.342, 0.06), (0.345, 0.1), (0.225, 0.36), (0, 0.36)], M("rasp"), 28, (-0.85, y, z)))
    b.add(text("pi", "π", 1.15, 0.09, M("mari"), (0.85, y - 0.05, z + 0.42)))
    b.add(lathe("pot", [(0, 0), (0.17, 0), (0.25, 0.34), (0.21, 0.34), (0.2, 0.28), (0, 0.28)], M("post"), 24, (2.5, y, z)))
    for k in range(9):
        t, tilt = math.tau * k / 9, 0.55 + 0.35 * (k % 3) / 2
        lf = blobcube(f"leaf{k}", (0.085, 0.022, 0.27), M("leaf"), 2.0, 6, (2.5 + 0.16 * math.cos(t), y + 0.12 * math.sin(t), z + 0.55 + 0.08 * (k % 3)))
        lf.rotation_euler = (0, tilt * math.cos(t), t * 0.3); b.add(lf)
    # Bookshelves either side
    cols = ["rasp", "mari", "teal", "cream", "ink", "sky", "post"]
    for sx in (-1, 1):
        for sh in range(3):
            zz = 0.25 + sh * 0.62
            b.add(box(f"bs{sx}{sh}", (1.5, 0.55, 0.07), (sx * 3.6, 3.9, zz), M("wood"), 0.015))
            x = sx * 3.6 - 0.68
            k = 0
            while x < sx * 3.6 + 0.62:
                w = 0.09 + 0.05 * ((k * 5 + sh * 3) % 4) / 3
                h = 0.36 + 0.14 * ((k * 3 + sh) % 4) / 3
                b.add(box(f"v{sx}{sh}{k}", (w, 0.36, h), (x + w / 2, 3.85, zz + 0.035 + h / 2), M(cols[(k * 3 + sh + (sx > 0)) % 7]), 0.01))
                x += w + 0.012; k += 1
    b.hot("rishihood", (0.1, 1.5, 1.6)); b.hot("st-josephs", (-0.85, 4.1, 3.4)); b.hot("nios", (-3.6, 3.7, 1.9))
    fittings(b, 0, [(0.1, 1.2, 2.1)])
    return b


def work():
    b = Bay(1)
    # East Vest: the vest on a dress form
    m = empty("form", (-2.35, 1.5, 1.32)); m.scale = (2.1,) * 3; b.add(m)
    prof = Z.smoothprof([(0.0, -0.10), (0.16, -0.09), (0.235, -0.03), (0.262, 0.06), (0.255, 0.16), (0.225, 0.27), (0.17, 0.36), (0.07, 0.40), (0.06, 0.47), (0, 0.48)], 5)
    n0 = set(bpy.data.objects)
    lathe("formbody", prof, M("cream"), 32, parent=m)
    Z.vest(m, prof, mat("vestform", "#ffd60a", 0.55), M("ink"))
    b.items += [o for o in bpy.data.objects if o not in n0]
    b.add(lathe("formbase", [(0, 0), (0.62, 0), (0.62, 0.08), (0.06, 0.16), (0.05, 1.12), (0, 1.12)], M("ink"), 32, (-2.35, 1.5, 0)))
    for k, c in enumerate(["mari", "teal", "rasp", "cream"]):
        r = b.add(lathe(f"roll{k}", [(0, 0), (0.15, 0), (0.15, 1.5 - 0.12 * k), (0, 1.5 - 0.12 * k)], M(c), 20, (-3.85 + 0.33 * (k % 2), 3.3 + 0.34 * (k // 2), 0.02)))
        r.rotation_euler[0] = -0.06
    # WorldQuant: a rising row of market candles (decorative, no data implied)
    b.add(box("plinth", (3.0, 0.9, 0.4), (0.1, 3.55, 0.2), M("ink"), 0.04))
    hs = [(0.25, 0.5, 1), (0.42, 0.62, 1), (0.36, 0.42, 0), (0.62, 0.7, 1), (0.95, 0.5, 0), (1.05, 0.85, 1), (1.45, 0.95, 1)]
    for k, (lo, h, up) in enumerate(hs):
        x = -1.15 + k * 0.42
        b.add(box(f"cand{k}", (0.26, 0.26, h), (x, 3.55, 0.45 + lo + h / 2), M("teal" if up else "rasp"), 0.025),
              box(f"wick{k}", (0.04, 0.04, h + 0.5), (x, 3.55, 0.45 + lo + h / 2), M("cream")))
    # The pitch stage
    b.add(lathe("stage", [(0, 0), (1.25, 0), (1.25, 0.16), (0, 0.16)], M("inlay"), 40, (2.75, 1.45, 0), smooth=False),
          ring("stageled", 1.25, 0.03, M("warm"), (2.75, 1.45, 0.16)),
          lathe("micbase", [(0, 0), (0.3, 0), (0.28, 0.05), (0.03, 0.08), (0.025, 1.6), (0, 1.6)], M("ink"), 24, (2.75, 1.45, 0.16)))
    h = b.add(lathe("michead", Z.capsule(0.095, 0.3), M("silver"), 20, (2.75, 1.42, 1.72))); h.rotation_euler[0] = 0.6
    b.pic("stage", 2.0, 1.15, (3.0, 4.6, 2.75))
    b.add(box("stagefr", (2.14, 0.08, 1.29), (3.0, 4.66, 2.75), M("ink"), 0.02))
    b.hot("east-vest", (-2.35, 1.5, 2.0)); b.hot("worldquant", (0.1, 3.4, 2.2)); b.hot("startup-pitchfest", (2.75, 1.45, 1.9)); b.hot("founders-on-the-loose", (3.0, 4.5, 2.5)); b.hot("freelance", (-3.7, 3.3, 1.5))
    fittings(b, 1, [(-2.35, 1.5, 0.85), (0.1, 3.4, 1.75)])
    return b


def skills():
    b = Bay(2)
    b.add(box("bench", (5.6, 1.5, 0.16), (0, 3.1, 1.0), M("white"), 0.04), box("benchleg", (5.0, 0.9, 0.92), (0, 3.3, 0.46), M("ink"), 0.03))
    b.add(box("mon", (3.1, 0.12, 1.75), (0, 3.6, 2.2), M("white"), 0.05), box("neckm", (0.3, 0.12, 0.4), (0, 3.7, 1.25), M("white"), 0.02), box("footm", (1.0, 0.5, 0.05), (0, 3.6, 1.1), M("white"), 0.02))
    b.pic("monitor", 2.9, 1.55, (0, 3.53, 2.2))
    b.add(box("kbd", (1.6, 0.55, 0.06), (0, 2.75, 1.11), M("cream"), 0.02))
    for r in range(4):
        for c in range(12):
            b.add(box(f"k{r}_{c}", (0.105, 0.1, 0.05), (-0.69 + c * 0.125, 2.56 + r * 0.125, 1.16), M("rasp" if (r, c) in ((3, 0), (0, 11)) else "white")))
    # Four oversized keycaps, one per skill
    caps = [("python", "Py", "teal", -3.0), ("web-dev", "</>", "rasp", -1.05), ("web-design", "", "cream", 1.05), ("ui-ux", "", "ink", 3.0)]
    for name, t, c, x in caps:
        y = 0.75 if abs(x) > 2 else 0.35
        g = empty("cap_" + name, (x, y, 0)); b.add(g)
        v = [(-.68, -.68, 0), (.68, -.68, 0), (.68, .68, 0), (-.68, .68, 0), (-.52, -.5, .62), (.52, -.5, .62), (.52, .56, .74), (-.52, .56, .74)]
        o = bevel(obj("key_" + name, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], M(c), parent=g), 0.1, 4)
        b.items.append(o)
        ink = M("ink") if c == "cream" else M("cream")
        if t:
            tx = text("t_" + name, t, 0.56 if len(t) > 2 else 0.68, 0.03, ink, (0, 0.03, 0.69), 0.11)
            tx.parent = g; b.items.append(tx)
        elif name == "web-design":  # a bezier handle
            pts = [(-0.34 + 0.68 * i / 14, 0.03 - 0.24 * math.cos(math.pi * i / 14), 0.70) for i in range(15)]
            for o in (tube("bez", pts, 0.03, ink, g), box("h1", (0.13, 0.13, 0.06), (-0.34, -0.21, 0.70), ink, 0.01, g), box("h2", (0.13, 0.13, 0.06), (0.34, 0.27, 0.73), ink, 0.01, g)):
                b.items.append(o)
        else:  # a cursor
            cur = [(-0.2, 0.32), (-0.2, -0.3), (-0.05, -0.16), (0.05, -0.36), (0.15, -0.31), (0.05, -0.11), (0.25, -0.1)]
            o = obj("cur", [(x_, y_, 0.68) for x_, y_ in cur] + [(x_, y_, 0.75) for x_, y_ in cur], [tuple(range(6, -1, -1)), tuple(range(7, 14))] + [(i, (i + 1) % 7, 7 + (i + 1) % 7, 7 + i) for i in range(7)], ink, parent=g)
            recalc(o); b.items.append(o)
        b.hot(name, (x, y, 1.0))
    # Tools on the bench
    b.add(lathe("cup", [(0, 0), (0.14, 0), (0.16, 0.34), (0.13, 0.34), (0.12, 0.03), (0, 0.03)], M("mari"), 24, (2.2, 3.1, 1.08)))
    for k in range(4):
        p = b.add(lathe(f"pen{k}", [(0, 0), (0.024, 0.03), (0.024, 0.5), (0, 0.5)], M(["rasp", "teal", "cream", "post"][k]), 10, (2.2 + 0.05 * (k - 1.5), 3.1, 1.12))); p.rotation_euler = (0.1 * (k - 1), 0.12 * (k - 1.5), 0)
    b.add(box("tablet", (0.85, 0.6, 0.04), (-2.1, 2.9, 1.1), M("white"), 0.02, rot=0.2))
    fittings(b, 2, [(-3, .75, 1.02), (-1.05, .35, 1.02), (1.05, .35, 1.02), (3, .75, 1.02)])
    return b


def medal(b, name, m, loc, r=0.62):
    x, y, z = loc
    d = b.add(lathe(f"medal_{name}", [(0, -0.05), (r * 0.8, -0.05), (r * 0.84, -0.075), (r, -0.075), (r * 1.03, 0), (r, 0.075), (r * 0.84, 0.075), (r * 0.8, 0.05), (0, 0.05)], m, 48, (x, y, z)))
    d.rotation_euler[0] = math.pi / 2
    n, v = 5, []
    for i in range(10):
        q = (r * 0.52 if i % 2 == 0 else r * 0.22); t = math.pi / 2 + math.pi * i / 5
        v.append((q * math.cos(t), q * math.sin(t)))
    b.add(recalc(obj(f"star_{name}", [(x + p, y - 0.1, z + q) for p, q in v] + [(x + p, y - 0.02, z + q) for p, q in v], [tuple(range(10)), tuple(range(19, 9, -1))] + [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)], m)))


def awards():
    b = Bay(3)
    for k, (nm, mt, x, h) in enumerate([("worldquant-silver", "silver", -1.55, 0.95), ("worldquant-gold", "gold", 0, 1.35), ("worldquant-bronze", "bronze", 1.55, 0.65)]):
        b.add(box(f"pod{k}", (1.45, 1.3, h), (x, 1.9, h / 2), M("inlay"), 0.04), box(f"podl{k}", (1.3, 0.03, 0.05), (x, 1.235, h - 0.12), M("warm")))
        medal(b, nm, M(mt), (x, 1.9, h + 0.72))
        b.add(box(f"clip{k}", (0.5, 0.3, 0.14), (x, 1.9, h + 0.06), M("ink"), 0.02))
        b.hot(nm, (x, 1.8, h + 0.75))
    # Real certificates on the back wall
    for nm, x, z, w, h in [("codesprint", -2.75, 3.1, 1.75, 1.25), ("vastram", 0, 3.35, 1.75, 1.25), ("build-with-ai", 2.75, 3.1, 1.75, 1.25)]:
        b.add(box(f"fr_{nm}", (w + 0.18, 0.09, h + 0.18), (x, 4.68, z), M("gold"), 0.03))
        b.pic(nm, w, h, (x, 4.625, z)); b.hot(nm, (x, 4.5, z))
    # Chess king (junior chess final), coil of rope (tug of war)
    king = Z.smoothprof([(0, 0), (0.42, 0), (0.42, 0.1), (0.3, 0.2), (0.3, 0.28), (0.17, 0.5), (0.14, 1.0), (0.24, 1.12), (0.16, 1.18), (0.25, 1.5), (0.1, 1.58), (0, 1.6)], 3)
    b.add(lathe("king", king, M("cream"), 32, (-3.35, 1.2, 0)), box("kc1", (0.08, 0.08, 0.3), (-3.35, 1.2, 1.74), M("gold")), box("kc2", (0.24, 0.08, 0.08), (-3.35, 1.2, 1.77), M("gold")))
    b.hot("chess", (-3.35, 1.2, 1.5))
    for k in range(5):
        b.add(ring(f"rope{k}", 0.62 - 0.03 * (k % 2), 0.085, M("rope"), (3.35, 1.3, 0.09 + 0.15 * k)))
    b.add(tube("ropeend", [(3.95, 1.3, 0.75), (4.0, 0.9, 0.5), (3.7, 0.4, 0.1), (3.2, -0.1, 0.09), (2.7, -0.2, 0.09)], 0.085, M("rope")), lathe("knot", [(0, 0), (0.15, 0.05), (0.15, 0.25), (0, 0.3)], M("rasp"), 16, (2.7, -0.2, 0)))
    medal(b, "tug-of-war", M("gold"), (3.35, 1.3, 1.15), 0.34)
    b.hot("tug-of-war", (3.35, 1.3, 1.2))
    # Presenter's microphone, with its medal on a ribbon
    b.add(lathe("micstand", [(0, 0), (0.34, 0), (0.34, 0.07), (0.05, 0.12), (0.04, 1.55), (0.08, 1.58), (0.11, 1.95), (0, 1.95)], M("ink"), 24, (-2.5, 0.3, 0)),
          lathe("michead", [(0, 0), (0.13, 0.02), (0.2, 0.14), (0.2, 0.26), (0.13, 0.38), (0, 0.42)], M("silver"), 24, (-2.5, 0.3, 1.93)),
          box("micrib", (0.12, 0.03, 0.5), (-2.5, 0.2, 1.42), M("rasp")))
    medal(b, "presenter", M("gold"), (-2.5, 0.16, 0.92), 0.32)
    b.hot("presenter", (-2.5, 0.2, 2.1))
    fittings(b, 3, [(-3.35, 1.2, .62)])
    return b


def contact():
    b = Bay(4)
    # A North Indian pillar post box
    b.add(lathe("pbox", [(0, 0), (0.62, 0), (0.62, 0.22), (0.52, 0.26), (0.52, 2.0), (0.62, 2.06), (0.62, 2.2)], M("post"), 40, (-1.9, 0.9, 0)),
          lathe("pcap", Z.smoothprof([(0.64, 2.2), (0.6, 2.34), (0.3, 2.5), (0.0, 2.54)], 4), M("post"), 40, (-1.9, 0.9, 0)),
          lathe("pbase", [(0.63, 0.0), (0.63, 0.2)], M("ink"), 40, (-1.9, 0.9, 0)),
          box("slot", (0.62, 0.12, 0.12), (-1.9, 0.42, 1.7), M("ink"), 0.02), box("plate", (0.5, 0.06, 0.4), (-1.9, 0.39, 1.2), M("cream"), 0.02))
    e = b.add(box("env", (0.5, 0.04, 0.34), (-1.86, 0.3, 1.82), M("cream"), 0.01)); e.rotation_euler = (0.5, 0.08, 0)
    # Signal dish on a mast
    b.add(lathe("mast", [(0, 0), (0.4, 0), (0.36, 0.1), (0.07, 0.16), (0.055, 2.1), (0, 2.1)], M("ink"), 24, (2.1, 1.9, 0)))
    g = empty("dish", (2.1, 1.85, 2.2)); g.rotation_euler = (math.pi / 2 + 0.7, 0, 0.45); b.add(g)
    pr = [(1.0 * t, 0.42 * t * t) for t in [i / 10 for i in range(11)]]
    d = lathe("dishb", pr + [(0.98, 0.45)] + [(1.0 * t * 0.98, 0.42 * t * t + 0.05) for t in [i / 10 for i in range(9, -1, -1)]], M("white"), 40, parent=g)
    b.items += [d, tube("feed", [(0, 0, 0.03), (0, 0, 0.62)], 0.025, M("gold"), g), blobcube("feedh", (0.08,) * 3, M("warm"), 2, 8, (0, 0, 0.64), g)]
    # Bench with letters
    b.add(box("cbench", (3.6, 0.9, 0.5), (0.2, 4.0, 0.25), M("mari"), 0.05))
    for k in range(5):
        b.add(box(f"let{k}", (0.6, 0.42, 0.035), (0.4 + 0.03 * k, 3.95, 0.52 + 0.04 * k), M(["cream", "rasp", "cream", "mari", "cream"][k]), 0.008, rot=0.25 * (k % 3 - 1)))
    b.hot("email", (-1.9, 0.6, 1.7)); b.hot("links", (2.1, 1.7, 2.3))
    fittings(b, 4, [(-1.9, .9, .9), (2.1, 1.9, .65)])
    return b


def all_props():
    return [about(), work(), skills(), awards(), contact()]
