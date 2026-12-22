# What sits inside each bay. Every object stands for a confirmed fact in content/profile.ts.
import math, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from mathutils import Euler, Matrix
from lib import *
from world import *
import zari as Z
from finish import *

LED = lambda: neon("ice", 5)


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
        b.add(box(f"bar{i}{x}", (2.2, 0.1, 0.05), (x, 1.0, BAY_H + 0.26), LED()), box(f"bar2{i}{x}", (2.2, 0.1, 0.05), (x, 3.4, BAY_H + 0.26), LED()))
    for k, (x, y, r) in enumerate(spots):
        b.add(ring(f"spot{i}{k}", r, 0.018, LED(), (x, y, 0.02), seg=48))


def ring(name, r, t, m, loc, rot=(0, 0, 0), seg=40):
    o = tube(name, [(r * math.cos(math.tau * i / seg), r * math.sin(math.tau * i / seg), 0) for i in range(seg)], t, m, closed=True)
    o.location, o.rotation_euler = loc, rot
    return o


def text(name, s, size, depth, m, loc, rx=math.pi / 2):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y, cu.resolution_u = s, size, depth, "CENTER", "CENTER", 3
    cu.materials.append(m)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, (rx, 0, 0)
    return to_mesh(o)


def volume(b, nm, x, y, z, w, d, h, m, band=True):
    """A bound book standing up: boards, spine and a paper block set back from them."""
    t = min(0.014, w * 0.16)
    b.add(box(f"vs{nm}", (w, t, h), (x, y - d / 2 + t / 2, z + h / 2), m), box(f"va{nm}", (t, d - t, h), (x - w / 2 + t / 2, y + t / 2, z + h / 2), m), box(f"vb{nm}", (t, d - t, h), (x + w / 2 - t / 2, y + t / 2, z + h / 2), m),
          box(f"vp{nm}", (w - 2 * t, d - 0.03, h - 0.02), (x, y + 0.004, z + h / 2 - 0.002), F("paper")))
    if band: b.add(*[box(f"vg{nm}{q}", (w - 0.004, 0.003, 0.008), (x, y - d / 2 - 0.0005, z + h * q), F("brass")) for q in (0.16, 0.2, 0.8, 0.84)])


def lying(b, nm, x, y, z, w, d, h, m, rot):
    """The same book lying down, one of a stack."""
    g = empty(f"ly{nm}", (x, y, z)); g.rotation_euler[2] = rot; b.add(g)
    for q, s, p, k in (("a", (w, d, 0.012), (0, 0, 0.006), m), ("b", (w, d, 0.012), (0, 0, h - 0.006), m), ("s", (w, 0.012, h), (0, -d / 2 + 0.006, h / 2), m), ("p", (w - 0.03, d - 0.03, h - 0.024), (0, 0.002, h / 2), F("paper")), ("g", (w * 0.5, 0.003, h * 0.3), (0, -d / 2 - 0.001, h / 2), F("brass"))):
        b.items.append(box(f"ly{nm}{q}", s, p, k, parent=g))
    return z + h


BOUND = lambda k: pbr(f"f_book{k}", ["brown_leather", "cotton_jersey", "leather_white"][k % 3], ["#6b2a1e", "#22435c", "#c9b98e", "#1f3b2d", "#8c1f2b", "#2b2a2e", "#b07a2a", "#d8d2c4"][k], 0.4, 0.6, bump=0.3, contrast=1.3, wear=0.4, wear_col="#d8c39a")


def laptop(b, x, y, z, rot=0.0):
    """Aluminium body, keys, trackpad, and a glass screen leaning back."""
    b.add(bevel(slab("lapbase", 1.06, 0.72, 0.05, 0, 0.032, F("alu"), (x, y, z), 0), 0.008, 2), box("lapwell", (0.92, 0.33, 0.003), (x, y + 0.1, z + 0.0325), F("black")))
    for r in range(5):
        for c in range(13): b.add(box(f"lk{r}_{c}", (0.058, 0.052, 0.008), (x - 0.42 + c * 0.07, y - 0.03 + r * 0.063, z + 0.037), F("darkkey")))
    b.add(box("lappad", (0.34, 0.2, 0.002), (x, y - 0.21, z + 0.033), F("steel")))
    g = empty("lid", (x, y + 0.35, z + 0.03)); g.rotation_euler[0] = -0.24; b.add(g)
    o = bevel(slab("lapscr", 1.06, 0.7, 0.05, -0.012, 0.012, F("alu"), (0, 0, 0.35), 0), 0.006, 2); o.rotation_euler[0] = math.pi / 2; o.parent = g; b.items.append(o)
    b.items.append(box("lapbez", (1.03, 0.004, 0.67), (0, -0.014, 0.35), F("black"), parent=g))
    b.add(box("laphinge", (0.7, 0.03, 0.03), (x, y + 0.35, z + 0.03), F("black")))


def desklamp(b, x, y, z, to, m="brass"):
    """An architect's lamp: weighted foot, two jointed arms, turned shade."""
    k, e = (x + 0.05, y + 0.06, z + 0.62), (x + (to[0] - x) * 0.55, y + (to[1] - y) * 0.55, z + 1.0)
    b.add(turn("dlb", [(0, 0), (0.15, 0), (0.155, 0.012), (0.15, 0.03), (0.03, 0.045), (0.02, 0.06), (0, 0.06)], F("black"), (x, y, z), 36))
    for q, (p0, p1) in enumerate((((x, y, z + 0.05), k), (k, e))):
        for s in (-0.014, 0.014): b.add(auto(tube(f"dla{q}{s}", [(p0[0] + s, p0[1], p0[2]), (p1[0] + s, p1[1], p1[2])], 0.007, F(m)), 80))
    for q, p in enumerate(((x, y, z + 0.06), k, e)): b.add(auto(blobcube(f"dlj{q}", (0.026,) * 3, F(m), 2, 6, p), 80))
    a = (Vector(to) - Vector(e)).to_track_quat("-Z", "Y").to_euler()
    sh = turn("dls", [(0.022, 0.06), (0.03, 0.05), (0.06, 0.02), (0.13, -0.1), (0.132, -0.112), (0.126, -0.11), (0.056, 0.012), (0, 0.02)], F(m), e, 36); sh.rotation_euler = a
    bl = auto(blobcube("dlbulb", (0.042,) * 3, neon_("lampwarm", "#ffd9a0", 9), 2, 7, e), 80); bl.location = Vector(e) + (Vector(to) - Vector(e)).normalized() * 0.055
    b.add(sh, bl); spot(b, e, to, 26, "#ffd9a6", 95, 0.8, 0.05, fixture=False)


def plant(b, x, y, z, s=1.0, seed=4):
    """A potted fig: glazed pot, soil, bent stems, folded leaves."""
    rnd = random.Random(seed)
    b.add(turn("pot", [(0, 0), (0.15 * s, 0), (0.17 * s, 0.015), (0.22 * s, 0.3 * s), (0.225 * s, 0.33 * s), (0.205 * s, 0.33 * s), (0.2 * s, 0.28 * s), (0, 0.28 * s)], F("ceramic"), (x, y, z), 40), turn("soil", [(0, 0.29 * s), (0.2 * s, 0.285 * s)], F("blackrubber"), (x, y, z), 20))
    for k in range(17):
        a, lean, h = k * 2.4 + rnd.uniform(-.2, .2), rnd.uniform(0.1, 0.42) * s, rnd.uniform(0.35, 0.95) * s
        c, q = math.cos(a), math.sin(a); p = [(x + c * lean * t * t, y + q * lean * t * t, z + 0.28 * s + h * t) for t in (0, .35, .7, 1)]
        b.add(auto(tube(f"stem{k}", p, 0.007 * s, F("leaf"), res=5), 80))
        L_, W_ = rnd.uniform(0.2, 0.32) * s, rnd.uniform(0.07, 0.1) * s; v, f, n = [], [], 7
        for i in range(n + 1):  # leaf: pointed, folded along its rib, drooping
            t = i / n; w = W_ * math.sin(math.pi * min(1, t ** 0.75)) ; o = Vector(p[-1]) + Vector((c, q, 0)) * L_ * t + Vector((0, 0, 0.12 * s * t - 0.3 * s * t * t))
            for u in (-1, 0, 1): v.append(tuple(o + Vector((-q, c, 0)) * w * u + Vector((0, 0, abs(u) * w * 0.45))))
        for i in range(n):
            for u in (0, 1): f.append((i * 3 + u, i * 3 + u + 1, i * 3 + u + 4, i * 3 + u + 3))
        lf = obj(f"leaf{k}", v, f, F("leaf"))
        for pp in lf.data.polygons: pp.use_smooth = True
        bk = obj(f"leafb{k}", [(a_, b_, c_ + 0.002) for a_, b_, c_ in v], [tuple(reversed(q_)) for q_ in f], F("leaf"))
        for pp in bk.data.polygons: pp.use_smooth = True
        b.add(lf, bk)


def about():
    b = Bay(0)
    white = pbr("w_about", "clay_plaster", "#aeb9c0", 3.0, 0.7, bump=0.12, contrast=0.4, dirt=0.35)
    gallery(b, white, pbr("fl_about", "terrazzo_tiles", "#8d979d", 2.4, 0.12, 0.12, bump=0.012, contrast=1.7, coat=0.4), "#bfe4ff")
    # The museum's diamond window behind everything: the one bright thing in the room
    q = Batch("lat"); more = lattice(q, 0, 4.6, 1.2, 4.3, F)
    for o in q.build() + more: o.data.transform(Matrix.Translation((0, 5.0, 0))); b.add(o)
    k = light("AREA", (0, 4.5, 2.7), 260, "#d6ecff", 4.4, (0, 0, 1.4), "lattice", 3); k.parent = b.root
    # Desk: one bent white shell with a walnut top, laptop, books, lamp
    dy = 1.55
    pr = [(-1.62, 0), (-1.62, 0.86), (-1.5, 0.98), (1.5, 0.98), (1.62, 0.86), (1.62, 0), (1.5, 0), (1.5, 0.8), (1.42, 0.88), (-1.42, 0.88), (-1.5, 0.8), (-1.5, 0)]
    d = obj("desk", [(x, -0.6, z) for x, z in pr] + [(x, 0.6, z) for x, z in pr], [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)] + [(0, 11, 10, 9, 2, 1), (9, 8, 3, 2), (8, 7, 6, 5, 4, 3), (12, 13, 14, 21, 22, 23), (21, 14, 15, 20), (20, 15, 16, 17, 18, 19)], F("shell"), loc=(0, dy, 0)); b.add(bevel(recalc(d), 0.02, 3))
    b.add(bevel(slab("desktop", 3.06, 1.1, 0.06, 0, 0.035, F("walnut"), (0, dy, 0.98), 0), 0.01, 2))
    z = 1.015
    laptop(b, 0.1, dy - 0.1, z); b.pic("laptop", 0.98, 0.61, (0.1, dy + 0.25 - 0.017 + 0.35 * math.sin(0.24), z + 0.03 + 0.35 * math.cos(0.24)), -0.24)
    t = z
    for n, (c, w, h, r) in enumerate([(4, .62, .075, .08), (6, .6, .06, -.1), (1, .56, .08, .14), (7, .54, .05, -.04), (5, .46, .06, .2)]): t = lying(b, f"a{n}", -1.02, dy, t, w, w * 0.72, h, BOUND(c), r)
    t = z
    for n, (c, w, h, r) in enumerate([(3, .5, .07, -.15), (2, .5, .06, .1)]): t = lying(b, f"b{n}", 1.12, dy - 0.12, t, w, w * 0.72, h, BOUND(c), r)
    desklamp(b, 1.32, dy + 0.34, z, (0.75, dy - 0.2, z))
    b.add(turn("mug", [(0, 0), (0.06, 0), (0.068, 0.01), (0.068, 0.14), (0.064, 0.145), (0.06, 0.14), (0.058, 0.03), (0, 0.025)], F("ceramic"), (-0.62, dy - 0.3, z), 32), auto(ring("mugh", 0.042, 0.009, F("ceramic"), (-0.53, dy - 0.3, z + 0.075), (math.pi / 2, 0, 0), 20), 80))
    # Stool: leather seat, brass ring, steel column
    b.add(turn("seat", [(0, 0.6), (0.3, 0.6), (0.34, 0.62), (0.355, 0.66), (0.34, 0.71), (0.28, 0.735), (0, 0.72)], F("leather"), (0.1, 0.42, 0), 44), turn("seatr", [(0.3, 0.57), (0.335, 0.57), (0.335, 0.6), (0.3, 0.6)], F("brass"), (0.1, 0.42, 0), 44),
          turn("stoolleg", [(0, 0), (0.29, 0), (0.3, 0.015), (0.28, 0.035), (0.06, 0.06), (0.035, 0.09), (0.035, 0.57), (0, 0.57)], F("steel"), (0.1, 0.42, 0), 40), auto(ring("stoolr", 0.2, 0.012, F("steel"), (0.1, 0.42, 0.24)), 80))
    # Shelf of four subjects: Physics, Chemistry, Maths, Biology
    y, z = 4.0, 2.35
    b.add(bevel(slab("shelf", 6.9, 0.74, 0.12, 0, 0.07, F("walnut"), (0, y, z - 0.07), 0), 0.016, 3), box("shelfl", (6.5, 0.03, 0.02), (0, y - 0.32, z - 0.085), neon("warm", 6)))
    for x in (-3.2, 0, 3.2): b.add(auto(tube(f"shr{x}", [(x, y + 0.3, z), (x, y + 0.3, 5.0)], 0.012, F("brass")), 80))
    b.add(turn("atoms", [(0, 0), (0.24, 0), (0.25, 0.02), (0.24, 0.06), (0.05, 0.08), (0.02, 0.12), (0.016, 0.62), (0, 0.62)], F("blackstone"), (-2.5, y, z), 40))
    for k in range(3):
        rot = (0.42, k * math.pi / 3, 0.0); c = Vector((-2.5, y, z + 0.68)); b.add(auto(ring(f"atom{k}", 0.46, 0.014, F("brass"), c, rot, 64), 80))
        e = Vector((0.46 * math.cos(k * 2.1), 0.46 * math.sin(k * 2.1), 0)); e.rotate(Euler(rot)); b.add(auto(blobcube(f"elec{k}", (0.04,) * 3, F("steel"), 2, 8, c + e), 80))
    for k in range(7): a = k * 1.05; b.add(auto(blobcube(f"nuc{k}", (0.062,) * 3, F("redkey" if k % 2 else "steel"), 2, 7, (-2.5 + (0.062 * math.cos(a) if k else 0), y + (0.062 * math.sin(a) if k else 0), z + 0.68 + (0.045 if k % 2 else -0.045))), 80))
    fl = Z.smoothprof([(0.05, 0.004), (0.3, 0.01), (0.335, 0.06), (0.3, 0.17), (0.12, 0.56), (0.085, 0.68), (0.085, 0.9)], 4)
    b.add(turn("flask", [(0, 0)] + fl + [(0.11, 0.925), (0.112, 0.94), (0.1, 0.945)] + [(max(0, r - 0.012), zz) for r, zz in reversed(fl)] + [(0, 0.016)], glassy("f_glass", "#f2fbff"), (-0.85, y, z), 56),
          turn("liquid", [(0, 0.02), (0.285, 0.022), (0.318, 0.065), (0.284, 0.17), (0.222, 0.31), (0.215, 0.312), (0, 0.308)], glassy("f_liquid", "#e02238", 0.0, 1.33), (-0.85, y, z), 56), turn("cork", [(0, 0.86), (0.07, 0.86), (0.082, 0.98), (0.078, 0.99), (0, 0.99)], F("oak"), (-0.85, y, z), 28))
    b.add(box("pib", (0.8, 0.34, 0.06), (0.85, y, z + 0.03), F("blackstone"))); b.add(relief("pi", "π", 1.05, 0.07, F("brass"), (0.85, y - 0.03, z + 0.38), font=False))
    plant(b, 2.5, y, z, 1.05)
    # Bookcases either side
    for sx in (-1, 1):
        cx = sx * 4.05; b.add(*[box(f"bcs{sx}{e}", (0.06, 0.6, 2.1), (cx + e * 0.93, 4.55, 1.05), F("walnut"), 0.006) for e in (-1, 1)], box(f"bcb{sx}", (1.86, 0.03, 2.1), (cx, 4.84, 1.05), F("walnut")))
        for sh in range(4): b.add(box(f"bs{sx}{sh}", (1.8, 0.56, 0.05), (cx, 4.55, 0.1 + sh * 0.655), F("walnut"), 0.006))
        for sh in range(3):
            zz, x, k = 0.125 + sh * 0.655, cx - 0.87, 0; b.add(box(f"bl{sx}{sh}", (1.7, 0.02, 0.012), (cx, 4.3, zz + 0.595), neon("warm", 5)))
            while x < cx + 0.72:
                w, h = 0.055 + 0.05 * ((k * 5 + sh * 3) % 4) / 3, 0.36 + 0.16 * ((k * 3 + sh) % 4) / 3
                if (k * 7 + sh * 5 + (sx > 0)) % 11 == 9: x += 0.13  # a gap where one was taken out
                volume(b, f"{sx}{sh}{k}", x + w / 2, 4.55, zz, w, 0.38, h, BOUND((k * 3 + sh * 2 + (sx > 0)) % 8)); x += w + 0.006; k += 1
    b.hot("rishihood", (0.1, 1.5, 1.6)); b.hot("st-josephs", (-0.85, 3.9, 3.1)); b.hot("nios", (-4.05, 4.2, 1.7))
    spot(b, (0.3, 0.95, 4.75), (0.1, 1.5, 0.9), 330, "#fff3e2", 34); spot(b, (-2.4, 2.6, 4.75), (-2.5, y, 2.9), 150, angle=26); spot(b, (2.4, 2.6, 4.75), (2.4, y, 2.9), 170, angle=28)
    return b


TORSO = [(0.0, 0.29, 0.205), (0.13, 0.315, 0.222), (0.42, 0.262, 0.19), (0.72, 0.335, 0.238), (0.93, 0.362, 0.238), (1.08, 0.368, 0.206), (1.17, 0.33, 0.168), (1.235, 0.235, 0.14), (1.285, 0.145, 0.122), (1.34, 0.118, 0.116), (1.46, 0.112, 0.11)]  # height, half width, half depth


def torso(u, z, grow=0.0, T=TORSO):
    """A point on the tailor's form: u = 0 is the middle of the chest, u = +-pi/2 the sides."""
    k = next((i for i in range(len(T) - 1) if z <= T[i + 1][0]), len(T) - 2); t = min(1, max(0, (z - T[k][0]) / (T[k + 1][0] - T[k][0])))
    A, B, C, D = T[max(0, k - 1)], T[k], T[k + 1], T[min(len(T) - 1, k + 2)]
    c = lambda d: 0.5 * (2 * B[d] + (C[d] - A[d]) * t + (2 * A[d] - 5 * B[d] + 4 * C[d] - D[d]) * t * t + (3 * B[d] - A[d] - 3 * C[d] + D[d]) * t ** 3)
    q = 2 / 2.35; sn, cs = math.sin(u), math.cos(u)
    chest = 0.022 * math.exp(-((z - 0.78) / 0.2) ** 2) * max(0, cs)
    return Vector(((c(1) + grow) * math.copysign(abs(sn) ** q, sn), -(c(2) + grow + chest) * math.copysign(abs(cs) ** q, cs), z))


def nehru(b, at, s):
    """East Vest's product on a linen tailor's form."""
    g = empty("vestform", at); g.scale = (s,) * 3; g.rotation_euler.z = 0.16; b.add(g)
    put = lambda *os: [setattr(o, "parent", g) or b.add(o) for o in os]
    N = 64; put(loft("formbody", [[tuple(torso(math.tau * i / N, 1.46 * k / 40)) for i in range(N)] for k in range(41)], F("linen")))
    put(turn("formcap", [(0, 1.455), (0.122, 1.455), (0.128, 1.475), (0.1, 1.5), (0.045, 1.525), (0.055, 1.56), (0.03, 1.59), (0, 1.595)], F("walnut"), seg=36))
    vest(put, TORSO)


def vest(put, T, wide=0.60, fine=1.0, thread=1.0):
    """The Nehru vest cut to the body T: stand collar, centre zip, slanted welt pockets, a woven panel down one front."""
    body = lambda u, z, d=0.0: torso(u, z, d, T)
    wool = pbr("f_loden", "denim_fabric", "#1d5a45", 0.26, 0.9, bump=1.0, contrast=1.15, dirt=0.35); trim = pbr("f_trim", "cotton_jersey", "#151d1a", 0.12, 0.7, bump=0.4, dirt=0.3)
    # The shell: a fine grid over the form with the armholes cut out and their edge pulled onto a clean curve
    hem = lambda u: 0.055 + 0.02 * (1 - math.cos(u)) + 0.028 * math.exp(-((abs(math.remainder(u, math.tau)) - math.pi / 2) / 0.22) ** 2)
    TOP, G = 1.292, 0.026
    fold = lambda u, z: G + 0.005 * math.sin(u * 5 + z * 9) * math.exp(-((z - 0.42) / 0.16) ** 2) + 0.012 * math.exp(-(z / 0.12) ** 2)
    hole = lambda s_: [(s_ * math.pi / 2 + wide * math.cos(a) * (1 - 0.22 * math.sin(a)), 0.985 + 0.196 * math.sin(a)) for a in (math.tau * i / 72 for i in range(72))]
    inside = lambda u, z, s_: ((u - s_ * math.pi / 2) / (wide * (1 - 0.22 * (z - 0.985) / 0.196))) ** 2 + ((z - 0.985) / 0.196) ** 2 < 1 if abs(z - 0.985) < 0.196 else False
    U, Z_ = int(132 * fine), int(64 * fine); v, f, uvz = [], [], []
    for j in range(Z_ + 1):
        for i in range(U + 1):
            u = -math.pi + math.tau * i / U; z = hem(u) + (TOP - hem(u)) * j / Z_; uvz.append((u, z)); v.append(body(u, z, fold(u, z)))
    cut = lambda q: any(inside(*uvz[q], s_) for s_ in (-1, 1))
    rims = [[body(u, z, G + 0.002) for u, z in hole(s_)] for s_ in (-1, 1)]
    for j in range(Z_):
        for i in range(U):
            q = j * (U + 1) + i; c = (q, q + 1, q + U + 2, q + U + 1)
            if sum(cut(x) for x in c) < 2: f.append(c)
    edge = {}
    for c in f:
        for a, e in zip(c, c[1:] + c[:1]): k = (min(a, e), max(a, e)); edge[k] = edge.get(k, 0) + 1
    for q in {x for k, n in edge.items() if n == 1 for x in k}:
        u, z = uvz[q]
        if 0.7 < z < 1.24 and 0.6 < abs(u) < 2.6: v[q] = min(rims[u > 0], key=lambda r: (r - v[q]).length)
    panel = [c for c in f if 0.05 < uvz[c[0]][0] < 1.5]; rest = [c for c in f if c not in set(panel)]
    for nm, fs, m in (("vestcloth", rest, wool), ("vestpanel", panel, F("jacquard"))):
        o = obj(nm, v, fs, m); md = o.modifiers.new("s", "SOLIDIFY"); md.thickness, md.offset = 0.014, 1; put(auto(o, 60))
    pt = lambda u, z, d=0.0: body(u, z, fold(u, z) + 0.013 + d)
    for s_, r in zip((-1, 1), rims): put(auto(tube(f"vestarm{s_}", [tuple(p * 1.0) for p in [body(u, z, G + 0.012) for u, z in hole(s_)]], 0.0125, trim, closed=True), 80))
    put(auto(tube("vesthem", [tuple(pt(-math.pi + math.tau * i / 120, hem(-math.pi + math.tau * i / 120), -0.006)) for i in range(120)], 0.011, trim, closed=True), 80))
    # Stand collar, open a finger's width at the front, corners rounded
    ang = [0.13 + (math.tau - 0.26) * i / 60 for i in range(61)]; cv = []
    for d, z0, z1 in ((0.024, 1.268, 1.4), (0.04, 1.262, 1.4)):
        for w in (0, 1):
            for a in ang:
                e = min(1, min(a - 0.13, math.tau - 0.13 - a) / 0.22); z = z0 if not w else z1 - 0.035 * (1 - e) ** 2
                cv.append(body(a, min(z, 1.3), d - (0.01 if w else 0)) * 1 + Vector((0, 0, z - min(z, 1.3))))
    n = len(ang); cf = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [(2 * n + i + 1, 2 * n + i, 3 * n + i, 3 * n + i + 1) for i in range(n - 1)] + [(n + i, n + i + 1, 3 * n + i + 1, 3 * n + i) for i in range(n - 1)] + [(i + 1, i, 2 * n + i, 2 * n + i + 1) for i in range(n - 1)] + [(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]
    put(auto(recalc(obj("vestcollar", cv, cf, wool)), 45))
    # Zip: tape, two rows of teeth, slider and pull; welts with a stitched edge; a brand tab at the hem
    zs = [hem(0) + (TOP - 0.01 - hem(0)) * i / 60 for i in range(61)]
    put(strap("ziptape", [tuple(pt(0, z, 0.0015)) for z in zs], 0.034, trim, 0.004))
    teeth = []
    for i in range(int(110 / thread)):
        z = hem(0) + 0.01 + (TOP - 0.03 - hem(0)) * i / (int(110 / thread) - 1); p = pt(0, z, 0.0075); teeth.append(((p.x + (0.0022 if i % 2 else -0.0022)), p.y, z))
    tv, tf = [], []
    for x, y, z in teeth:
        q = len(tv); tv += [(x + a * 0.007 * thread, y + c * 0.003, z + e * 0.0036 * thread) for a in (-1, 1) for c in (-1, 1) for e in (-1, 1)]; tf += [tuple(q + t for t in c) for c in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    put(obj("zipteeth", tv, tf, F("brass")))
    p = pt(0, 1.17, 0.012); put(box("zipslider", (0.03, 0.014, 0.036), tuple(p), F("brass"), 0.004), box("zippull", (0.014, 0.006, 0.075), (p.x, p.y - 0.01, p.z - 0.055), F("brass"), 0.0025))
    for s_ in (-1, 1):
        w = [(s_ * (0.44 + 0.42 * k / 10), 0.40 - 0.13 * k / 10) for k in range(11)]
        put(strap(f"welt{s_}", [tuple(pt(u, z, 0.002)) for u, z in w], 0.036, trim, 0.007, (0, 0, 1)))
        put(auto(tube(f"seam{s_}", [tuple(pt(s_ * (0.62 + 0.10 * math.sin(k / 24 * 3.0)), 0.12 + 0.68 * k / 24, -0.0005)) for k in range(25)], 0.0022, trim), 80))
    put(box("vesttab", (0.05, 0.004, 0.022), tuple(pt(0.75, 0.125, 0.004)), F("brass"), 0.0015, rot=0.75))


def work():
    b = Bay(1)
    dark = pbr("w_work", "clay_plaster", "#33261f", 2.6, 0.8, bump=0.3, contrast=0.7, dirt=0.4)
    gallery(b, dark, pbr("fl_work", "black_walnut_veneer_01", "#3a2417", 2.6, 0.24, 0.2, bump=0.05, contrast=2.6, coat=0.35), "#ff8a3c", (-5.2, 1.4, 0.2, 4.45, F("ebony")))
    # East Vest: the zip-front Nehru vest on a tailor's form
    fx, fy = -2.45, 1.45
    nehru(b, (fx, fy, 1.12), 1.0)
    b.add(turn("formpole", [(0, 0.3), (0.05, 0.3), (0.06, 0.34), (0.035, 0.4), (0.028, 0.98), (0.05, 1.02), (0.05, 1.06), (0.2, 1.1), (0.2, 1.125), (0, 1.125)], F("brass"), (fx, fy, 0), 32))
    for k in range(3):
        a = math.tau * k / 3 + 0.5; c, s = math.cos(a), math.sin(a)
        b.add(auto(tube(f"formleg{k}", [(fx + c * q, fy + s * q, z) for q, z in ((0.03, 0.34), (0.2, 0.36), (0.38, 0.22), (0.52, 0.06), (0.6, 0.03))], 0.032, F("walnut")), 80))
    # Bolts of cloth leaning in the corner, loose ends falling
    for k, (c, x, y, h) in enumerate([("satin", -4.75, 3.2, 1.9), ("velvet", -4.35, 3.55, 1.7), ("denim", -4.0, 3.15, 1.55), ("linen", -4.5, 2.75, 1.4), ("jacquard", -3.95, 2.7, 1.25)]):
        g = empty(f"bolt{k}", (x, y, 0.02)); g.rotation_euler = (-0.07 - 0.02 * k, 0.05 * (k - 2), 0); b.add(g); sp = [(0.055 + 0.0105 * i / 9 * 1.0, i * math.tau / 18) for i in range(18 * 7)]
        o = [(r * math.cos(a), r * math.sin(a)) for r, a in sp if r < 0.16]; n = len(o)
        e = obj(f"boltc{k}", [(p, q, 0.05) for p, q in o] + [(p, q, h) for p, q in o], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], F(c), parent=g)
        for p in e.data.polygons: p.use_smooth = True
        cap = lathe(f"boltt{k}", [(0.052, 0.05), (0.128, 0.05), (0.13, h - 0.003), (0.052, h - 0.003)], F(c), 40, parent=g); core = auto(lathe(f"boltk{k}", [(0.035, 0), (0.05, 0), (0.05, h + 0.09), (0.035, h + 0.09), (0.035, 0)], F("oak"), 24, parent=g)); b.items += [e, cap, core]
    # Cutting table: folded cloth, tape, chalk
    b.add(bevel(slab("ctab", 1.9, 0.9, 0.05, 0.86, 0.94, F("oak"), (-0.35, 1.05, 0), 0), 0.012, 3))
    for sx in (-1, 1):
        for sy in (-1, 1): b.add(box(f"ctl{sx}{sy}", (0.06, 0.06, 0.86), (-0.35 + sx * 0.84, 1.05 + sy * 0.36, 0.43), F("black"), 0.008))
    b.add(box("ctr", (1.62, 0.04, 0.04), (-0.35, 1.41, 0.2), F("black")))
    for k, c in enumerate(["velvet", "satin", "linen", "jacquard"]):
        for q in range(3): b.add(bevel(box(f"fold{k}{q}", (0.52 - 0.012 * ((k + q) % 3), 0.42 - 0.01 * (q % 2), 0.02), (-0.85 + 0.01 * ((k * 5 + q) % 3), 1.1, 0.953 + (k * 3 + q) * 0.0215), F(c)), 0.0095, 3))
    b.add(strap("tape", [(-0.35, 0.8, 0.945), (-0.15, 0.92, 0.947), (0.05, 0.85, 0.947), (0.28, 0.98, 0.947), (0.42, 0.86, 0.947)], 0.045, pbr("f_tape", None, "#e8c42a", 1, 0.5, dirt=0.3), 0.003, (0, 1, 0)))
    for s in (-1, 1):  # shears
        b.add(recalc(obj(f"shb{s}", [(0.05, 1.12 + s * 0.012, 0.95), (0.44, 1.12 + s * 0.09, 0.95), (0.05, 1.12 - s * 0.026, 0.95), (0.05, 1.12 + s * 0.012, 0.962), (0.44, 1.12 + s * 0.09, 0.956), (0.05, 1.12 - s * 0.026, 0.962)], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], F("steel"))), auto(ring(f"shh{s}", 0.055, 0.013, F("black"), (-0.06, 1.12 - s * 0.065, 0.96), seg=24), 80))
    b.add(turn("shp", [(0, 0), (0.016, 0), (0.016, 0.02), (0, 0.022)], F("brass"), (0.07, 1.12, 0.95), 16))
    # WorldQuant: a rising row of market candles in lacquer and brass (decorative, no data implied)
    cx, cy = 0.55, 3.45
    b.add(box("cpl", (3.2, 1.0, 0.5), (cx, cy, 0.27), F("blackstone")), box("cplk", (3.06, 0.86, 0.04), (cx, cy, 0.02), F("black")), box("cpli", (3.22, 1.02, 0.014), (cx, cy, 0.47), F("brass")))
    hs = [(0.25, 0.5, 1), (0.42, 0.62, 1), (0.36, 0.42, 0), (0.62, 0.7, 1), (0.95, 0.5, 0), (1.05, 0.85, 1), (1.45, 0.95, 1)]
    for k, (lo, h, up) in enumerate(hs):
        x = cx - 1.26 + k * 0.42
        b.add(box(f"cand{k}", (0.27, 0.27, h), (x, cy, 0.55 + lo + h / 2), F("candleup" if up else "candledown"), 0.022, seg=3), auto(tube(f"wick{k}", [(x, cy, 0.52), (x, cy, 0.55 + lo + h + 0.28)], 0.013, F("brass")), 80), turn(f"cf{k}", [(0, 0), (0.05, 0), (0.05, 0.012), (0.013, 0.03), (0, 0.03)], F("brass"), (x, cy, 0.52), 20))
    # The pitch stage: velvet curtains, a round dais, microphone, the hall's screen
    sx, sy = 3.0, 1.5
    b.add(drape("cur1", 1.55, 2.35, 0.03, 4.7, 4.85, F("velvet"), 6), drape("cur2", 4.35, 5.4, 0.03, 4.7, 4.85, F("velvet"), 7), drape("cur3", 2.35, 4.35, 0.03, 4.7, 4.93, F("velvet"), 13, 0.09), auto(tube("crail", [(1.45, 4.72, 4.62), (5.4, 4.72, 4.62)], 0.022, F("brass")), 80))
    b.add(turn("stage", [(0, 0), (1.27, 0), (1.27, 0.1), (1.32, 0.11), (1.32, 0.17), (1.3, 0.19), (0, 0.19)], F("ebony"), (sx, sy, 0), 72), turn("stagebr", [(1.322, 0.115), (1.335, 0.12), (1.335, 0.16), (1.322, 0.165)], F("brass"), (sx, sy, 0), 72), auto(ring("stageled", 1.285, 0.012, neon("warm", 6), (sx, sy, 0.05), seg=72), 80))
    n = len(b.items); microphone(b, sx, sy, 1.62)
    for o in b.items[n:]: o.location.z += 0.19
    b.pic("stage", 2.1, 1.2, (sx + 0.35, 4.52, 2.75))
    b.add(frame("stfr", 2.1, 1.2, [(0, 0.0), (0, 0.03), (0.02, 0.05), (0.05, 0.05), (0.06, 0.03), (0.06, -0.08)], F("black"), (sx + 0.35, 4.53, 2.75)), box("stbk", (2.1, 0.05, 1.2), (sx + 0.35, 4.57, 2.75), F("black")))
    for k in (-0.8, 0.8): b.add(auto(tube(f"stw{k}", [(sx + 0.35 + k, 4.57, 3.38), (sx + 0.35 + k, 4.57, 5.0)], 0.008, F("steel")), 80))
    b.hot("east-vest", (fx, fy - 0.3, 1.9)); b.hot("worldquant", (cx, cy, 2.2)); b.hot("startup-pitchfest", (sx, sy, 1.95)); b.hot("founders-on-the-loose", (sx + 0.35, 4.4, 2.5)); b.hot("freelance", (-0.35, 1.0, 1.15))
    spot(b, (-1.7, 0.95, 4.75), (fx, fy, 1.7), 420, "#ffe2bd", 24); spot(b, (sx - 0.6, 0.95, 4.75), (sx, sy, 0.6), 420, "#ffd9ac", 28); spot(b, (0.3, 2.6, 4.75), (cx + 0.3, cy, 1.4), 300, "#ffe9d2", 34); spot(b, (-0.3, 0.95, 4.75), (-0.35, 1.05, 0.95), 160, "#ffe2bd", 26); spot(b, (-3.9, 2.6, 4.75), (-4.3, 3.2, 1.0), 150, "#ffd2a0", 30)
    return b


def keycap(b, name, m, g):
    """A sculpted key: rounded skirt, sloped sides, dished top."""
    rg = [[(x, y + dy, z) for x, y in rounded(w, d, r, 6)] for w, d, r, dy, z in ((1.38, 1.38, 0.1, 0, 0), (1.38, 1.38, 0.1, 0, 0.05), (1.3, 1.31, 0.13, 0.0, 0.3), (1.14, 1.14, 0.2, 0.02, 0.6), (1.09, 1.09, 0.2, 0.03, 0.665), (1.03, 1.03, 0.2, 0.03, 0.69), (0.94, 0.94, 0.2, 0.03, 0.684))]
    for w, dip in ((0.7, 0.024), (0.45, 0.038), (0.2, 0.045)): rg.append([(x, y + 0.03, 0.69 - dip) for x, y in rounded(w, w, 0.09 + w * 0.12, 6)])
    o = loft("key_" + name, rg, m, g, deg=50); b.items.append(o)


def skills():
    b = Bay(2)
    green = pbr("w_skills", "concrete_wall_007", "#3c4c4b", 3.6, 0.75, bump=0.45, contrast=1.3, dirt=0.4)
    gallery(b, green, pbr("fl_skills", "brushed_concrete_03", "#3a4444", 3.4, 0.2, 0.25, bump=0.04, contrast=1.4, coat=0.3), "#2fe0c0")
    # Workbench: thick oak on steel, a drawer unit, a rail of tools behind
    b.add(bevel(slab("bench", 6.2, 1.5, 0.05, 0.98, 1.08, F("oak"), (0, 3.3, 0), 0), 0.014, 3), box("benchb", (5.9, 0.05, 0.16), (0, 2.75, 0.89), F("black"), 0.008))
    for sx in (-1, 1):
        for sy in (2.72, 3.88): b.add(box(f"bl{sx}{sy}", (0.1, 0.1, 0.98), (sx * 2.9, sy, 0.49), F("black"), 0.012), turn(f"bf{sx}{sy}", [(0, 0), (0.08, 0), (0.08, 0.02), (0.03, 0.04), (0, 0.04)], F("steel"), (sx * 2.9, sy, 0), 24))
        b.add(box(f"bx{sx}", (0.06, 1.1, 0.06), (sx * 2.9, 3.3, 0.25), F("black")))
    b.add(box("drw", (1.1, 1.1, 0.78), (2.1, 3.35, 0.5), F("fin"), 0.02))
    for k in range(3): b.add(box(f"drf{k}", (1.04, 0.03, 0.235), (2.1, 2.79, 0.24 + k * 0.255), F("steel"), 0.008), auto(tube(f"drh{k}", [(1.85, 2.77, 0.3 + k * 0.255), (1.85, 2.73, 0.3 + k * 0.255), (2.35, 2.73, 0.3 + k * 0.255), (2.35, 2.77, 0.3 + k * 0.255)], 0.012, F("brass")), 80))
    mx, my, mz = 0, 3.62, 2.2  # monitor
    b.add(bevel(slab("mon", 3.12, 1.78, 0.05, -0.04, 0.03, F("black"), (0, 0, 0), 0), 0.012, 3)); b.items[-1].rotation_euler[0] = math.pi / 2; b.items[-1].location = (mx, my, mz)
    b.add(box("neckm", (0.16, 0.06, 0.95), (mx, my + 0.12, 1.55), F("alu"), 0.02), bevel(slab("footm", 1.0, 0.55, 0.08, 1.08, 1.1, F("alu"), (mx, my + 0.05, 0), 0), 0.006, 2), box("monlg", (2.7, 0.03, 0.02), (mx, my + 0.09, mz + 0.8), neon("mint" if "mint" in NEON else "ice", 5)))
    b.pic("monitor", 3.0, 1.62, (mx, my - 0.034, mz + 0.03))
    ky, kz = 2.92, 1.085  # keyboard with real caps
    b.add(bevel(slab("kbd", 1.86, 0.68, 0.05, 0, 0.05, F("alu"), (mx, ky, kz), 0), 0.012, 3))
    for r in range(5):
        x = mx - 0.86
        for w in ([1] * 13 + [1.6], [1.4] + [1] * 12 + [1.2], [1.7] + [1] * 11 + [1.9], [2.1] + [1] * 10 + [2.5], [1.2, 1.2, 1.2, 6.2, 1.2, 1.2, 1.2, 1.2])[r]:
            u = 1.72 / 14.6; ww = w * u - 0.014; y = ky + 0.25 - r * 0.122
            c = "redkey" if (r == 0 and x < mx - 0.85) or (r == 2 and w == 1.9) else "darkkey" if w != 1 else "whitekey"
            rg = [[(px, py, z) for px, py in rounded(ww - e, 0.108 - e, 0.014, 2)] for e, z in ((0, 0), (0.004, 0.02), (0.022, 0.044))]
            b.add(loft(f"k{r}_{x:.2f}", rg, F(c), loc=(x + w * u / 2, y, kz + 0.05))); x += w * u
    b.add(auto(tube("kcab", [(mx + 0.7, ky + 0.33, kz + 0.02), (mx + 0.85, ky + 0.55, kz + 0.012), (mx + 0.6, ky + 0.8, kz + 0.012), (mx + 0.2, ky + 0.85, kz + 0.012)], 0.011, F("blackrubber")), 80))
    # Four big keys, one per skill, each on a lit plate
    for name, t, c, x in [("python", "Py", "bluekey", -3.0), ("web-dev", "</>", "redkey", -1.05), ("web-design", "", "whitekey", 1.05), ("ui-ux", "", "darkkey", 3.0)]:
        y = 0.95 if abs(x) > 2 else 0.55
        b.add(bevel(slab("plt_" + name, 1.74, 1.74, 0.16, 0, 0.09, F("fin"), (x, y, 0), 0), 0.015, 3), bevel(slab("plg_" + name, 1.52, 1.52, 0.14, 0.09, 0.105, neon_("keyglow", "#6ff0d8", 3.2), (x, y, 0), 0), 0.004, 1))
        g = empty("cap_" + name, (x, y, 0.12)); g.rotation_euler = (0.16, 0, 0); g.location.z += 0.1; b.add(g); keycap(b, name, F(c), g)
        ink = F("darkkey") if c == "whitekey" else F("whitekey"); up = 0.652
        if t: o = relief("t_" + name, t, 0.5 if len(t) > 2 else 0.66, 0.022, ink, (0, 0.05, up), (0, 0, 0)); o.parent = g; b.items.append(o)
        elif name == "web-design":
            pts = [(-0.3 + 0.6 * i / 18, 0.03 - 0.2 * math.cos(math.pi * i / 18), up + 0.012) for i in range(19)]; acc = F("redkey")
            for o in (auto(tube("bez", pts, 0.022, ink, g), 80), tube("bh1", [(-0.3, -0.17, up + 0.012), (0.02, -0.17, up + 0.012)], 0.008, ink, g), tube("bh2", [(0.3, 0.23, up + 0.012), (-0.02, 0.23, up + 0.012)], 0.008, ink, g), box("h1", (0.11, 0.11, 0.05), (-0.3, -0.17, up + 0.012), acc, 0.01, g), box("h2", (0.11, 0.11, 0.05), (0.3, 0.23, up + 0.012), acc, 0.01, g), auto(blobcube("h3", (0.035,) * 3, ink, 2, 6, (0.02, -0.17, up + 0.015), g), 80), auto(blobcube("h4", (0.035,) * 3, ink, 2, 6, (-0.02, 0.23, up + 0.015), g), 80)): b.items.append(o)
        else:
            cur = [(-0.17, 0.33), (-0.17, -0.24), (-0.04, -0.12), (0.05, -0.31), (0.14, -0.27), (0.05, -0.08), (0.23, -0.07)]
            o = obj("cur", [(x_, y_, up - 0.02) for x_, y_ in cur] + [(x_, y_, up + 0.05) for x_, y_ in cur], [tuple(range(6, -1, -1)), tuple(range(7, 14))] + [(i, (i + 1) % 7, 7 + (i + 1) % 7, 7 + i) for i in range(7)], ink, parent=g); recalc(o); b.items.append(bevel(o, 0.01, 2))
        b.hot(name, (x, y, 1.1))
    # Hand tools: tablet and stylus, pencils, notebook, headphones on the rail
    b.add(bevel(slab("tablet", 0.95, 0.68, 0.05, 0, 0.022, F("black"), (-2.05, 3.1, 1.082), 0), 0.006, 2), box("tabscr", (0.83, 0.55, 0.002), (-2.05, 3.1, 1.106), F("fin")), auto(tube("stylus", [(-2.3, 2.95, 1.118), (-1.85, 3.12, 1.118)], 0.012, F("whitekey")), 80)); 
    b.add(turn("cup", [(0, 0), (0.12, 0), (0.13, 0.012), (0.135, 0.29), (0.125, 0.295), (0.118, 0.28), (0.112, 0.02), (0, 0.02)], F("ceramic"), (1.95, 3.3, 1.08), 36))
    for k in range(6):
        a = k * 1.05; o = turn(f"pen{k}", [(0, 0), (0.004, 0.0), (0.016, 0.05), (0.018, 0.055), (0.018, 0.5), (0.015, 0.51), (0.015, 0.54), (0, 0.545)], F(["redkey", "bluekey", "oak", "darkkey", "oak", "brass"][k]), (1.95 + 0.06 * math.cos(a), 3.3 + 0.06 * math.sin(a), 1.11), 7, 20); o.rotation_euler = (-0.2 * math.sin(a), 0.2 * math.cos(a), 0); b.add(o)
    lying(b, "note", 2.55, 3.05, 1.082, 0.55, 0.72, 0.05, BOUND(5), 0.18)
    b.add(box("rail", (4.6, 0.04, 0.1), (0, 4.95, 3.62), F("steel"), 0.008), auto(ring("hp", 0.24, 0.022, F("black"), (-2.0, 4.82, 3.3), (math.pi / 2, 0, 0), 40), 80))
    for s in (-1, 1): o = turn(f"hpc{s}", [(0, -0.05), (0.1, -0.05), (0.125, -0.02), (0.125, 0.03), (0.09, 0.05), (0, 0.05)], F("leather"), (-2.0 + s * 0.24, 4.82, 3.22), 32); o.rotation_euler = (0, math.pi / 2, 0); b.add(o)
    for k, h in enumerate((0.7, 0.55, 0.62, 0.45)):  # rulers and set squares on hooks
        b.add(box(f"rul{k}", (0.09, 0.012, h), (1.5 + k * 0.28, 4.9, 3.55 - h / 2), F(["steel", "brass", "oak", "steel"][k]), 0.003))
    desklamp(b, -2.75, 3.7, 1.08, (-2.0, 3.0, 1.08), "steel"); plant(b, 2.75, 3.75, 1.08, 0.75, 9)
    spot(b, (0, 0.95, 4.75), (0, 0.6, 0.5), 300, "#eafff9", 50); spot(b, (-3.2, 0.95, 4.75), (-3.0, 0.95, 0.5), 230, "#fff1dc", 26); spot(b, (3.2, 0.95, 4.75), (3.0, 0.95, 0.5), 260, "#fff1dc", 26); spot(b, (0.4, 2.6, 4.75), (0, 3.0, 1.1), 230, "#fff1dc", 44)
    return b


def coin(b, name, m, loc, r, word=None, tilt=0.0):
    """A struck medal: raised rim, beaded border, laurel, and a star or a word in relief."""
    g = empty("coin_" + name, loc); g.rotation_euler = (tilt, 0, 0); b.add(g)
    at = lambda o: (setattr(o, "parent", g), b.items.append(o))
    d = turn(f"medal_{name}", [(0, -0.045), (0.86, -0.045), (0.885, -0.085), (0.93, -0.1), (0.985, -0.085), (1, -0.03), (1, 0.05), (0.97, 0.08), (0, 0.08)], m, seg=72); d.scale = (r, r, r); d.rotation_euler[0] = -math.pi / 2; at(d)
    for k in range(48):
        a = math.tau * k / 48
        at(auto(blobcube(f"bead{name}{k}", (r * 0.022,) * 3, m, 2, 3, (r * 0.82 * math.cos(a), -r * 0.05, r * 0.82 * math.sin(a))), 80))
    for sx in (-1, 1):
        for k in range(9):  # laurel leaves climbing either side
            a = -math.pi / 2 + sx * (0.35 + k * 0.27)
            for off in (-0.06, 0.06):
                lf = blobcube(f"lau{name}{sx}{k}{off}", (r * 0.036, r * 0.03, r * 0.1), m, 2, 4, (r * (0.63 + off) * math.cos(a), -r * 0.05, r * (0.63 + off) * math.sin(a)))
                lf.rotation_euler = (0, -a - sx * 0.5 + (0.4 if off > 0 else -0.25) * sx, 0); at(auto(lf, 80))
    n = [(0.4 if i % 2 == 0 else 0.165, math.pi / 2 + math.pi * i / 5) for i in range(10)]; up = 0.1 if word else 0
    v = [(0, -r * 0.17, r * up)] + [(r * q * math.cos(t), -r * 0.05, r * (q * math.sin(t) + up)) for q, t in n]
    at(recalc(obj(f"star_{name}", v, [(0, 1 + i, 1 + (i + 1) % 10) for i in range(10)], m)))
    if word: at(relief(f"word_{name}", word, r * 0.23, r * 0.03, m, (0, -r * 0.05, -r * 0.4)))
    return g


def hung(b, nm, x, z, w=1.75, h=1.25):
    """A framed certificate: walnut moulding, white mount, its own brass picture light."""
    y = 4.86
    b.add(frame(f"fr_{nm}", w + 0.36, h + 0.36, [(0, 0.03), (0, 0.075), (0.02, 0.1), (0.05, 0.085), (0.075, 0.12), (0.12, 0.125), (0.14, 0.1), (0.14, -0.02)], F("walnut"), (x, y, z)),
          frame(f"fi_{nm}", w + 0.33, h + 0.33, [(0, 0.05), (0, 0.085), (0.02, 0.085)], F("brass"), (x, y, z)),
          frame(f"mt_{nm}", w - 0.02, h - 0.02, [(0, 0.0), (0.015, 0.03), (0.2, 0.03)], F("mount"), (x, y, z)))
    b.pic(nm, w, h, (x, y - 0.005, z)); b.hot(nm, (x, y - 0.2, z))
    t = z + h / 2 + 0.34
    b.add(auto(tube(f"pl_{nm}", [(x, y, t + 0.02), (x, y - 0.1, t + 0.12), (x, y - 0.3, t + 0.16), (x, y - 0.42, t + 0.1)], 0.018, F("brass"))),
          turn(f"pa_{nm}", [(0, -0.42), (0.05, -0.42), (0.05, 0.42), (0, 0.42)], F("brass"), (x, y - 0.42, t + 0.06), 20))
    b.items[-1].rotation_euler[1] = math.pi / 2
    b.add(box(f"pg_{nm}", (0.74, 0.03, 0.012), (x, y - 0.42, t + 0.01), neon("warm", 5)))
    o = light("AREA", (x, y - 0.42, t), 26, "#ffe2b6", 0.8, (x, y, z), "piclight", 0.06); o.parent = b.root


def plinth(b, name, w, d, h, x, y, m, cap=None):
    b.add(box(f"pln_{name}", (w, d, h - 0.1), (x, y, (h - 0.1) / 2 + 0.05), m), box(f"plt_{name}", (w - 0.1, d - 0.1, 0.05), (x, y, 0.025), F("black")),
          box(f"plc_{name}", (w + 0.06, d + 0.06, 0.05), (x, y, h - 0.025), cap or m), box(f"pli_{name}", (w + 0.07, d + 0.07, 0.012), (x, y, h - 0.062), F("brass")), box(f"pll_{name}", (0.34, 0.012, 0.13), (x, y - d / 2 - 0.006, h - 0.3), F("brass")))


def awards():
    b = Bay(3)
    navy = pbr("w_awards", "clay_plaster", "#26323d", 2.6, 0.82, bump=0.3, contrast=0.7, dirt=0.3)
    gallery(b, navy, pbr("fl_awards", "terrazzo_tiles", "#3b4146", 2.4, 0.13, 0.12, bump=0.015, contrast=1.8, coat=0.3), "#9fdcff", (-4.4, 4.4, 1.75, 4.45, F("walnut")))
    # WorldQuant levels: three struck medals on stone
    for k, (nm, mt, x, h) in enumerate([("worldquant-silver", "silver", -1.62, 0.92), ("worldquant-gold", "gold", 0, 1.3), ("worldquant-bronze", "bronze", 1.62, 0.66)]):
        plinth(b, nm, 1.36, 1.2, h, x, 2.1, F("blackstone"))
        b.add(turn(f"disp{k}", [(0, 0), (0.3, 0), (0.3, 0.05), (0.13, 0.09), (0.09, 0.16), (0, 0.16)], F("black"), (x, 2.1, h)))
        coin(b, nm, F(mt), (x, 2.05, h + 0.76), 0.66, nm.split("-")[1].upper(), 0.06)
        b.hot(nm, (x, 1.8, h + 0.78)); spot(b, (x * 1.15, 0.95, 4.75), (x, 2.1, h + 0.55), 330, angle=24)
    hung(b, "codesprint", -2.95, 3.1); hung(b, "vastram", 0, 3.45); hung(b, "build-with-ai", 2.95, 3.1)
    # Chess: a Staunton king on a stone board, a pawn knocked over beside it
    cx, cy = -3.55, 1.35
    plinth(b, "chess", 1.5, 1.5, 0.5, cx, cy, F("blackstone"))
    b.add(box("cbd", (1.36, 1.36, 0.07), (cx, cy, 0.535), F("walnut")))
    for i in range(4):
        for j in range(4): b.add(box(f"sq{i}{j}", (0.3, 0.3, 0.03), (cx + (i - 1.5) * 0.3, cy + (j - 1.5) * 0.3, 0.575), F("marble") if (i + j) % 2 else F("ebony")))
    king = [(0, 0), (0.4, 0), (0.42, 0.03), (0.42, 0.11), (0.385, 0.15), (0.385, 0.18), (0.33, 0.22), (0.29, 0.27), (0.3, 0.3), (0.27, 0.34), (0.2, 0.5), (0.16, 0.72), (0.14, 0.95), (0.145, 1.0), (0.245, 1.03), (0.25, 1.07), (0.18, 1.1), (0.16, 1.12), (0.205, 1.14), (0.205, 1.17), (0.145, 1.2), (0.16, 1.26), (0.225, 1.5), (0.23, 1.55), (0.19, 1.6), (0.09, 1.65), (0.06, 1.67), (0.075, 1.71), (0.055, 1.75), (0, 1.76)]
    k0 = (cx + 0.05, cy, 0.59); b.add(turn("king", king, F("boxwood"), k0, 56))
    for q in ((0.09, 0.07, 0.3), (0.26, 0.07, 0.09)): b.add(bevel(box(f"kc{q[0]}", q, (k0[0], cy, 0.59 + 1.88 + (0.03 if q[0] > 0.1 else 0)), F("boxwood")), 0.015))
    pawn = [(0, 0), (0.23, 0), (0.24, 0.07), (0.2, 0.11), (0.15, 0.17), (0.09, 0.36), (0.075, 0.44), (0.15, 0.46), (0.15, 0.49), (0.08, 0.52), (0.13, 0.56), (0.155, 0.64), (0.13, 0.73), (0.07, 0.78), (0, 0.79)]
    p = b.add(turn("pawn", pawn, F("ebony"), (cx + 0.24, cy - 0.5, 0.83), 40)); p.rotation_euler = (0, -math.pi / 2 + 0.13, 0.35)
    b.hot("chess", (cx + 0.05, cy - 0.2, 1.9)); spot(b, (-3.4, 0.95, 4.75), (cx, cy, 1.4), 300, angle=26)
    # Tug of war: a coil of laid rope, the school medal resting against it
    rx, ry = 3.55, 1.45
    plinth(b, "rope", 1.8, 1.7, 0.4, rx, ry, F("walnut"))
    T = 4.6
    def coil(t):
        a = math.tau * T * t; rr = 0.62 - 0.03 * math.sin(a * 0.37)
        return (rr * math.cos(a), rr * math.sin(a), 0.1 + 0.172 * T * t * 0.98)
    b.add(*rope("rope", coil, 420, 0.1, F("hemp"), loc=(rx, ry + 0.1, 0.4)))
    tail = [(0.55, -0.35, 0.86), (0.78, -0.55, 0.7), (0.86, -0.72, 0.3), (0.72, -0.86, 0.1), (0.3, -0.95, 0.09), (-0.2, -0.98, 0.09), (-0.62, -0.9, 0.09)]
    def tailp(t):
        x = t * (len(tail) - 1); i = min(int(x), len(tail) - 2); k = x - i; P = [Vector(tail[max(0, min(len(tail) - 1, i + d))]) for d in (-1, 0, 1, 2)]
        return tuple(0.5 * ((2 * P[1]) + (P[2] - P[0]) * k + (2 * P[0] - 5 * P[1] + 4 * P[2] - P[3]) * k * k + (3 * P[1] - P[0] - 3 * P[2] + P[3]) * k ** 3))
    b.add(*rope("tail", tailp, 90, 0.1, F("hemp"), loc=(rx, ry + 0.1, 0.4)))
    w = b.add(turn("whip", [(0, 0), (0.115, 0), (0.12, 0.02), (0.12, 0.2), (0.115, 0.22), (0, 0.22)], F("ribbon"), (rx - 0.72, ry - 0.78, 0.49), 20)); w.rotation_euler = (0, math.pi / 2, -0.12)
    school_medal(b, (rx - 0.12, ry - 0.72, 0.92), 0.5, 0.2)
    b.hot("tug-of-war", (rx - 0.1, ry - 0.9, 1.0)); spot(b, (3.3, 0.95, 4.75), (rx, ry - 0.2, 0.8), 340, angle=26)
    # Presenter: a stage microphone wearing its medal
    mx, my = -2.35, 0.62
    microphone(b, mx, my, 1.62)
    coin(b, "presenter", F("gold"), (mx, my - 0.14, 0.98), 0.3)
    for s in (-1, 1): b.add(strap(f"mr{s}", [(mx + s * 0.075, my - 0.04, 1.62), (mx + s * 0.09, my - 0.1, 1.5), (mx + s * 0.02, my - 0.14, 1.27)], 0.085, F("ribbon")))
    b.hot("presenter", (mx, my - 0.2, 1.75)); spot(b, (-1.6, 0.95, 4.75), (mx, my, 1.3), 170, angle=20)
    return b


def school_medal(b, loc, r, tilt):
    """The user's own medal: its photographed face on a turned gold disc, ribbon over the rope behind it."""
    g = empty("school", loc); g.rotation_euler = (-tilt, 0, 0); b.add(g)
    d = turn("medal_school", [(0, -0.02), (0.985, -0.02), (1.0, -0.005), (1.0, 0.07), (0, 0.07)], F("gold"), seg=72); d.scale = (r,) * 3; d.rotation_euler[0] = -math.pi / 2; d.parent = g; b.items.append(d)
    o = obj("pic_school-medal", [(0, 0, 0)] + [(r * math.cos(math.tau * k / 64), 0, r * math.sin(math.tau * k / 64)) for k in range(64)], [(0, 1 + k, 1 + (k + 1) % 64) for k in range(64)], mat("picture", "#ffffff"), loc=(0, -0.022 * 1.0, 0), parent=g)
    uv = o.data.uv_layers.new(name="UVMap")
    for l in o.data.loops:
        v = o.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (0.5 + v.x / r / 2, 0.5 + v.z / r / 2)
    b.items.append(o)
    x, y, z = loc
    for s in (-1, 1): b.add(strap(f"sr{s}", [(x + s * 0.02, y + 0.09, z + r * 0.96), (x + s * 0.1, y + 0.16, z + r + 0.13), (x + s * 0.17, y + 0.34, z + r + 0.03), (x + s * 0.2, y + 0.55, z + 0.3), (x + s * 0.22, y + 0.62, z - 0.1)], 0.13, F("ribbon")))
    b.add(ring("sring", 0.05, 0.012, F("brass"), (x, y + 0.08, z + r + 0.03), (math.pi / 2, 0, 0), 20))


def microphone(b, x, y, h):
    b.add(turn("mst", [(0, 0), (0.36, 0), (0.37, 0.02), (0.35, 0.055), (0.1, 0.085), (0.05, 0.1), (0.028, 0.12), (0.028, h - 0.3), (0.04, h - 0.29), (0.04, h - 0.2), (0.022, h - 0.19), (0.022, h), (0, h)], F("black"), (x, y, 0), 36),
          turn("mbody", [(0, 0), (0.045, 0), (0.05, 0.03), (0.055, 0.2), (0.085, 0.42), (0.1, 0.46), (0, 0.46)], F("black"), (x, y, h - 0.04), 32),
          turn("mband", [(0.1, 0), (0.118, 0.01), (0.118, 0.05), (0.1, 0.06)], F("steel"), (x, y, h + 0.41), 32))
    c = (x, y, h + 0.56)
    b.add(auto(blobcube("mfoam", (0.118, 0.118, 0.13), F("blackrubber"), 2, 8, c), 80))
    v, f, nu, nv = [], [], 26, 14  # woven grille
    for j in range(1, nv):
        t = math.pi * j / nv
        b.add(auto(ring(f"mgh{j}", 0.13 * math.sin(t), 0.0045, F("steel"), (x, y, c[2] + 0.142 * math.cos(t)), seg=28), 80))
    for i in range(nu):
        a = math.pi * i / nu
        b.add(auto(tube(f"mgv{i}", [(0.13 * math.sin(q) * math.cos(a), 0.13 * math.sin(q) * math.sin(a), 0.142 * math.cos(q)) for q in [math.tau * k / 28 for k in range(28)]], 0.0045, F("steel"), loc=c, closed=True), 80))
    b.add(auto(tube("mcable", [(x + 0.03, y + 0.05, h - 0.03), (x + 0.12, y + 0.08, h - 0.3), (x + 0.07, y + 0.05, h * 0.5), (x + 0.1, y + 0.07, 0.25), (x + 0.25, y + 0.1, 0.02), (x + 0.6, y + 0.3, 0.02), (x + 0.75, y + 0.7, 0.02), (x + 0.4, y + 1.0, 0.02)], 0.016, F("blackrubber")), 80))


def contact():
    """A street corner at night: rain on the ground, a lamp, a post box, a bench, and a dish that listens."""
    b = Bay(4)
    gallery(b, F("tile"), F("wet"), "#ff5a3c")
    # A lit shop window behind, so the ground has something to mirror
    b.add(box("swin", (3.5, 0.04, 2.3), (0.7, 4.9, 2.05), F("black")), box("swg", (3.3, 0.02, 2.1), (0.7, 4.87, 2.05), neon_("shop", "#ffb25e", 1.5)), box("swsill", (3.7, 0.3, 0.1), (0.7, 4.8, 0.85), F("concrete"), 0.02))
    for k in range(5): b.add(box(f"swm{k}", (0.05, 0.08, 2.2), (0.7 - 1.65 + k * 0.825, 4.84, 2.05), F("black"), 0.008))
    b.add(box("swh", (3.4, 0.08, 0.05), (0.7, 4.84, 2.6), F("black"), 0.008)); n = 14; aw = obj("awning", [(-1.95 + 0.7 + k * 3.9 / n, 4.95, 3.75) for k in range(n + 1)] + [(-1.95 + 0.7 + k * 3.9 / n, 4.0, 3.3) for k in range(n + 1)], [(k, n + 1 + k, n + 2 + k, k + 1) for k in range(0, n)], F("velvet")); b.add(aw)
    for k in range(0, n, 2): b.add(obj(f"aws{k}", [(-1.25 + k * 3.9 / n, 4.95, 3.754), (-1.25 + (k + 1) * 3.9 / n, 4.95, 3.754), (-1.25 + (k + 1) * 3.9 / n, 4.0, 3.304), (-1.25 + k * 3.9 / n, 4.0, 3.304)], [(0, 3, 2, 1)], F("linen")))
    b.add(drape("awv", -1.25, 2.65, 3.08, 3.31, 4.02, F("velvet"), 14, 0.03))
    k = light("AREA", (0.7, 4.7, 2.1), 190, "#ffb667", 3.2, (0.7, 0, 0.6), "shop", 2); k.parent = b.root
    # Cast-iron pillar box, painted red and worn at the edges
    px, py = -1.95, 1.05
    b.add(turn("pbase", [(0, 0), (0.66, 0), (0.67, 0.03), (0.67, 0.2), (0.63, 0.24), (0.6, 0.3), (0, 0.3)], F("black"), (px, py, 0), 72),
          turn("pbox", [(0.56, 0.3), (0.56, 0.34), (0.54, 0.37), (0.54, 1.5), (0.555, 1.52), (0.555, 1.56), (0.54, 1.58), (0.54, 2.05), (0.57, 2.08), (0.57, 2.12), (0.54, 2.14)], F("postred"), (px, py, 0), 72),
          turn("pcap", [(0.54, 2.12), (0.66, 2.17), (0.69, 2.2), (0.69, 2.26), (0.66, 2.29), (0.6, 2.31)] + Z.smoothprof([(0.58, 2.33), (0.5, 2.44), (0.28, 2.54), (0.08, 2.57)], 4) + [(0.07, 2.6), (0.04, 2.63), (0, 2.635)], F("postred"), (px, py, 0), 72))
    for k in range(36): a = math.tau * k / 36; b.add(auto(blobcube(f"dent{k}", (0.03, 0.03, 0.03), F("postred"), 2, 4, (px + 0.685 * math.cos(a), py + 0.685 * math.sin(a), 2.17)), 80))
    arc = lambda r, a: (px + r * math.sin(a), py - r * math.cos(a))
    def shellpiece(nm, r, a0, a1, z0, z1, d, m, n=12):  # a plate that follows the round body
        rows = [[arc(rr, a0 + (a1 - a0) * i / n) for i in range(n + 1)] for rr in (r, r + d)]; v = [(x, y, z) for row in rows for z in (z0, z1) for x, y in row]; w = n + 1
        f = [(2 * w + i, 2 * w + i + 1, 3 * w + i + 1, 3 * w + i) for i in range(n)] + [(w + i, 3 * w + i, 3 * w + i + 1, w + i + 1) for i in range(n)] + [(i, i + 1, 2 * w + i + 1, 2 * w + i) for i in range(n)] + [(0, 2 * w, 3 * w, w), (n, w + n, 3 * w + n, 2 * w + n)]
        b.add(bevel(auto(recalc(obj(nm, v, f, m)), 50), 0.006, 2))
    shellpiece("pdoor", 0.54, -0.72, 0.72, 0.46, 1.44, 0.014, F("postred")); shellpiece("pslot", 0.541, -0.5, 0.5, 1.74, 1.84, 0.004, F("blackrubber")); shellpiece("phood", 0.54, -0.6, 0.6, 1.84, 1.89, 0.09, F("postred")); shellpiece("plip", 0.54, -0.56, 0.56, 1.69, 1.73, 0.05, F("postred"))
    shellpiece("pplate", 0.553, -0.3, 0.3, 0.98, 1.3, 0.006, F("ceramic")); b.add(relief("pword", "LETTERS", 0.1, 0.004, F("darkkey"), (px, py - 0.562, 1.2)), relief("pword2", "ALL DAY", 0.06, 0.003, F("postred"), (px, py - 0.561, 1.08)))
    b.add(turn("plock", [(0, 0), (0.03, 0), (0.03, 0.015), (0, 0.018)], F("brass"), (*arc(0.55, 0.55), 0.98), 20)); b.items[-1].rotation_euler = (math.pi / 2, 0, 0.55)
    for s in (0.6, 1.25): x, y = arc(0.56, -0.74); b.add(auto(tube(f"phg{s}", [(x, y, s), (x, y, s + 0.13)], 0.018, F("postred")), 80))
    def envelope(nm, w, h, loc, rot, m, seal="redkey"):
        g = empty("env" + nm, loc); g.rotation_euler = rot; b.add(g)
        b.items += [box(f"en{nm}", (w, h, 0.012), (0, 0, 0.006), m, 0.004, g), obj(f"ef{nm}", [(-w / 2, h / 2, 0.014), (w / 2, h / 2, 0.014), (0, -h * 0.06, 0.018)], [(0, 2, 1)], m, parent=g), auto(lathe(f"es{nm}", [(0, 0.0), (0.03, 0.0), (0.034, 0.006), (0.026, 0.011), (0, 0.009)], F(seal), 18, (0, -h * 0.04, 0.016), g))]
        for s in (-1, 1): b.items.append(tube(f"el{nm}{s}", [(s * w / 2, h / 2, 0.0145), (0, -h * 0.06, 0.0185)], 0.0022, F("linen"), g, res=4))
    envelope("post", 0.5, 0.34, (px + 0.02, py - 0.6, 1.8), (math.pi / 2 - 1.15, 0.05, 0.06), F("paper"))
    # Dish: spun aluminium with ribs, a yoke, bolts and a feed on three struts
    dx, dy = 2.35, 2.0
    b.add(turn("mast", [(0, 0), (0.42, 0), (0.43, 0.02), (0.41, 0.06), (0.14, 0.09), (0.09, 0.14), (0.075, 0.2), (0.07, 1.86), (0.1, 1.88), (0.1, 2.02), (0.06, 2.05), (0, 2.05)], F("steel"), (dx, dy, 0), 40))
    for k in range(6): a = math.tau * k / 6; b.add(turn(f"mb{k}", [(0, 0), (0.03, 0), (0.03, 0.03), (0, 0.032)], F("brass"), (dx + 0.32 * math.cos(a), dy + 0.32 * math.sin(a), 0.055), 6, 20))
    g = empty("dish", (dx, dy - 0.05, 2.3)); g.rotation_euler = (math.pi / 2 + 0.55, 0, 0.42); b.add(g); add = lambda *o: [(setattr(q, "parent", g), b.items.append(q)) for q in o]
    T = [i / 16 for i in range(17)]; bowl = [(1.06 * t, 0.42 * t * t) for t in T]
    add(turn("dishb", bowl + [(1.09, 0.425), (1.1, 0.445), (1.08, 0.46)] + [(1.06 * t, 0.42 * t * t - 0.022 + 0.05 * t) for t in reversed(T)], pbr("f_dish", None, "#d5dade", 1, 0.38, 0.15, metal=0.35, bump=0.02, coat=0.2, dirt=0.7, wear=0.3, wear_col="#8b9298"), seg=72))
    add(*[auto(tube(f"rib{k}", [(1.05 * t * math.cos(math.tau * k / 12), 1.05 * t * math.sin(math.tau * k / 12), 0.42 * t * t + 0.006) for t in T[2:]], 0.006, F("steel"), res=4), 80) for k in range(12)], *[auto(ring(f"hoop{q}", 1.06 * q, 0.006, F("steel"), (0, 0, 0.42 * q * q + 0.006), seg=60), 80) for q in (0.4, 0.72)])
    add(*[auto(tube(f"strut{k}", [(0.86 * math.cos(math.tau * k / 3 + 0.5), 0.86 * math.sin(math.tau * k / 3 + 0.5), 0.29), (0.04 * math.cos(math.tau * k / 3 + 0.5), 0.04 * math.sin(math.tau * k / 3 + 0.5), 0.86)], 0.012, F("steel")), 80) for k in range(3)], turn("feed", [(0, 0.78), (0.05, 0.78), (0.09, 0.84), (0.09, 0.95), (0.06, 0.98), (0, 0.98)], F("brass"), seg=32), turn("feedl", [(0, 0.775), (0.04, 0.775), (0.042, 0.782)], neon_("feed", "#ff5a3c", 8), seg=24))
    add(box("yoke", (0.34, 0.16, 0.2), (0, 0, -0.1), F("black"), 0.02))
    # Bench: walnut slats on iron ends, letters left on it
    bx, by = 0.55, 3.55
    for k in range(5): b.add(box(f"sl{k}", (2.9, 0.13, 0.05), (bx, by - 0.3 + k * 0.155, 0.62), F("walnut"), 0.012, seg=3))
    for k in range(3): o = box(f"sb{k}", (2.9, 0.04, 0.13), (bx, by + 0.42 + k * 0.03, 0.82 + k * 0.17), F("walnut"), 0.012, seg=3); o.rotation_euler[0] = -0.17; b.add(o)
    for s in (-1, 1):
        x = bx + s * 1.28; b.add(auto(tube(f"be{s}", [(x, by - 0.36, 0.0), (x, by - 0.34, 0.3), (x, by - 0.38, 0.58), (x, by + 0.36, 0.58), (x, by + 0.46, 0.9), (x, by + 0.52, 1.26)], 0.03, F("black")), 80), auto(tube(f"bd{s}", [(x, by + 0.36, 0.58), (x, by + 0.3, 0.3), (x, by + 0.42, 0.0)], 0.03, F("black")), 80), auto(tube(f"ba{s}", [(x, by - 0.36, 0.58), (x, by - 0.36, 0.86), (x, by - 0.1, 0.92), (x, by + 0.42, 0.9)], 0.024, F("black")), 80))
    for k, (x, y, r, m) in enumerate([(0.15, 0.0, 0.3, "paper"), (0.2, 0.04, -0.2, "linen"), (0.12, -0.02, 0.08, "paper"), (1.05, 0.05, -0.35, "paper")]): envelope(f"b{k}", 0.52, 0.36, (bx + x - 0.4, by + y, 0.645 + 0.019 * (k % 3)), (0, 0, r), F(m), ["redkey", "bluekey", "redkey", "brass"][k])
    # Street lamp
    lx, ly = -4.1, 2.6
    b.add(turn("lpost", [(0, 0), (0.24, 0), (0.25, 0.04), (0.22, 0.1), (0.17, 0.14), (0.15, 0.4), (0.1, 0.48), (0.075, 0.55), (0.055, 3.3), (0.09, 3.33), (0.09, 3.38), (0.05, 3.42), (0.045, 3.6), (0, 3.6)], F("black"), (lx, ly, 0), 36), auto(tube("larm", [(lx, ly, 3.5), (lx + 0.02, ly - 0.05, 3.95), (lx + 0.25, ly - 0.25, 4.18), (lx + 0.6, ly - 0.5, 4.15), (lx + 0.75, ly - 0.6, 3.95)], 0.03, F("black")), 80),
          turn("lshade", [(0.04, 0.12), (0.07, 0.1), (0.1, 0.04), (0.3, -0.08), (0.31, -0.1), (0.29, -0.1), (0.09, 0.02), (0, 0.04)], F("black"), (lx + 0.75, ly - 0.6, 3.87), 40), auto(blobcube("lbulb", (0.11,) * 3, neon_("street", "#ffd49a", 10), 2, 9, (lx + 0.75, ly - 0.6, 3.79)), 80))
    spot(b, (lx + 0.75, ly - 0.6, 3.66), (lx + 1.0, ly - 0.9, 0), 420, "#ffc989", 105, 0.9, 0.1, fixture=False)
    b.hot("email", (px, py - 0.35, 1.75)); b.hot("links", (dx - 0.1, dy - 0.5, 2.3))
    spot(b, (-1.2, 0.95, 4.75), (px, py, 1.3), 330, "#ffe9d2", 28); spot(b, (2.6, 0.95, 4.75), (dx, dy, 2.0), 300, "#d9ecff", 32)
    return b


def dress_pics(b):
    """Put the real pictures on their planes, for previews and so they colour the baked light."""
    pub = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "public", "exhibits")
    for o in b.items:
        if not o.name.startswith("pic_"): continue
        n = o.name[4:].split(".")[0]
        f = next((p for p in (os.path.join(TEX, "medal_face.png") if n == "school-medal" else "", *(os.path.join(pub, q) for q in sorted(os.listdir(pub)) if q.startswith(n + "-"))) if p and os.path.exists(p)), None)
        if not f: continue
        m = bpy.data.materials.new("pic_" + n); m.use_nodes = True; t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f, check_existing=True)
        q = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); m.node_tree.links.new(t.outputs[0], q.inputs["Base Color"]); q.inputs["Roughness"].default_value = 0.3 if n == "school-medal" else 0.6
        q.inputs["Metallic"].default_value = 0.6 if n == "school-medal" else 0
        o.data.materials.clear(); o.data.materials.append(m)
