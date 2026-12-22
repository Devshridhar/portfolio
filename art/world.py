# The museum: a white android-age building sunk into a neon megatower. Five open floors around an atrium,
# one per page of the site, with the city rising behind it.
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

S0, H, INSET, LEVELS = 19.0, 6.4, 1.8, 5
SIDES = ["N", "E", "S", "W", "N"]  # which wall holds the room, floor 1 to 5
ANG = {"N": 0.0, "E": -math.pi / 2, "S": math.pi, "W": math.pi / 2}
BAY_W, BAY_H, BAY_D, BAY_PLATE = 10.6, 4.7, 5.0, 14.0
ROOMS = ["#dfe9ee", "#b3142c", "#f5d400", "#141d24", "#1c86d1"]  # each floor has its own colour
ACCENT = ["blue", "red", "yellow", "ice", "blue"]

HULL, HULL2, PANEL, TRIM = "#2b3b48", "#1d2a34", "#dfe7ea", "#0e161c"
NEON = {"blue": "#2ea8ff", "red": "#ff2b4a", "yellow": "#ffe11a", "ice": "#bfeaff", "warm": "#ffb765", "pink": "#ff3d8b"}


def neon(n, e=8):
    return mat("neon_" + n, NEON[n], emit=e)


def half(i):
    return S0 - INSET * i


def place(o, side, y, z=0.0):
    """Local space has the wall facing -Y; move it out to its side of the atrium."""
    a = ANG[side]
    o.rotation_euler[2] = a
    o.location = (-math.sin(a) * y, math.cos(a) * y, z)
    return o


def quad(name, pts, m):
    return obj(name, pts, [(0, 1, 2, 3)], m)


class Batch:
    """Collects many boxes into one mesh per material, open at the back where they meet the wall."""
    def __init__(self, name):
        self.name, self.parts = name, {}

    def box(self, m, x0, x1, y0, y1, z0, z1):
        v, f = self.parts.setdefault(m, ([], []))
        b = len(v)
        v += [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
        f += [(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 6, b + 7), (b, b + 4, b + 5, b + 1), (b, b + 3, b + 7, b + 4), (b + 1, b + 5, b + 6, b + 2)]

    def face(self, m, x0, x1, y, z0, z1):
        v, f = self.parts.setdefault(m, ([], []))
        b = len(v)
        v += [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        f.append((b, b + 1, b + 2, b + 3))

    def build(self):
        return [obj(f"{self.name}_{m.name}", v, f, m) for m, (v, f) in self.parts.items()]


def portal(w, h, c=0.75):
    """Room opening: a wide rectangle with cut corners."""
    x = w / 2
    return [(-x, 0), (-x, h - c), (-x + c, h), (x - c, h), (x, h - c), (x, 0)]


def facade(b, x0, x1, rnd):
    """Fill a stretch of wall with tower clutter: lit flats, vents, pipes, panels, balconies."""
    hull, hull2, panel, trim = mat("hull", HULL, 0.7), mat("hull2", HULL2, 0.7), mat("panel", PANEL, 0.5), mat("trim", TRIM, 0.6)
    n = max(1, round((x1 - x0) / 2.5)); w = (x1 - x0) / n
    lit = [mat("win_warm", "#ffc98a", emit=2.2), mat("win_cool", "#9fdcff", emit=1.8), mat("win_dim", "#35566b", emit=0.35), hull2, hull2]
    for k in range(n):
        a, z = x0 + k * w, 0.75
        for row in range(2):
            h = 2.45
            kind = rnd.choice("wwwwvpba" if row else "wwwvpbbd")
            p = 0.09
            b.box(hull, a + p, a + w - p, -0.16, 0, z + p, z + h - p)
            if kind in "wb":
                m = rnd.choice(lit)
                b.box(trim, a + 0.28, a + w - 0.28, -0.24, -0.16, z + 0.42, z + h - 0.38)
                b.face(m, a + 0.4, a + w - 0.4, -0.245, z + 0.54, z + h - 0.5)
                b.box(trim, a + w / 2 - 0.03, a + w / 2 + 0.03, -0.28, -0.24, z + 0.5, z + h - 0.46)
                if m not in (hull2,) and rnd.random() < 0.5:
                    for s in range(rnd.randint(2, 5)):
                        zz = z + h - 0.56 - s * 0.13
                        b.box(hull2, a + 0.4, a + w - 0.4, -0.27, -0.25, zz - 0.05, zz)
                if kind == "b":
                    b.box(panel, a + 0.1, a + w - 0.1, -0.95, -0.16, z + 0.2, z + 0.34)
                    for r in range(3):
                        b.box(trim, a + 0.1, a + w - 0.1, -0.95, -0.91, z + 0.62 + r * 0.2, z + 0.66 + r * 0.2)
                    for xx in (a + 0.1, a + w - 0.14):
                        b.box(trim, xx, xx + 0.04, -0.95, -0.91, z + 0.34, z + 1.08)
            elif kind == "v":
                for s in range(9):
                    b.box(trim, a + 0.35, a + w - 0.35, -0.28, -0.16, z + 0.45 + s * 0.18, z + 0.54 + s * 0.18)
            elif kind == "p":
                for s in range(4):
                    xx = a + 0.45 + s * 0.4
                    b.box(panel if s % 2 else trim, xx, xx + 0.2, -0.42, -0.16, z - 0.1, z + h + 0.1)
                b.box(trim, a + 0.35, a + 2.0, -0.46, -0.16, z + 1.1, z + 1.24)
            elif kind == "a":
                for s in range(2):
                    zz = z + 0.4 + s * 0.95
                    b.box(panel, a + 0.5, a + w - 0.6, -0.72, -0.16, zz, zz + 0.72)
                    b.box(trim, a + 0.62, a + w - 1.1, -0.74, -0.72, zz + 0.1, zz + 0.62)
            elif kind == "d":
                b.box(panel, a + 0.6, a + w - 0.6, -0.26, -0.16, z - 0.4, z + 1.9)
                b.box(neon("ice", 5), a + 0.7, a + w - 0.7, -0.4, -0.3, z + 2.0, z + 2.06)
            z += h
        if rnd.random() < 0.4:
            b.box(hull2, a - 0.05, a + 0.13, -0.34, 0, 0.0, H - 0.75)


def level(i):
    s, z = half(i), -H * (i + 1)
    hull, hull2, panel, trim = mat("hull", HULL, 0.7), mat("hull2", HULL2, 0.7), mat("panel", PANEL, 0.5), mat("trim", TRIM, 0.6)
    acc = neon(ACCENT[i], 9)
    made = []
    for side in "NESW":
        bay, parts = SIDES[i] == side, []
        b = Batch(f"L{i}{side}")
        rnd = random.Random(i * 17 + ord(side))
        spans = [(-s, -BAY_PLATE / 2), (BAY_PLATE / 2, s)] if bay else [(-s, s)]
        for x0, x1 in spans:
            b.face(hull2, x0, x1, 0, 0, H)
            facade(b, x0 + (0.9 if x0 == -s else 0.25), x1 - (0.9 if x1 == s else 0.25), rnd)
        # Corner pillars
        for sx in (-1, 1):
            xs = sorted((sx * s, sx * (s - 0.8)))
            b.box(panel, xs[0], xs[1], -0.8, 0, 0, H)
            xx = sx * (s - 0.8)
            b.box(neon("ice", 5), min(xx, xx - sx * 0.05), max(xx, xx - sx * 0.05), -0.5, -0.4, 0.5, H - 0.9)
        # Slab edge under the floor above
        b.box(panel, -s, s, -0.42, 0, H - 0.72, H - 0.12)
        b.box(trim, -s, s, -0.44, -0.1, H - 0.12, H)
        t = s - INSET
        if bay:
            o = plate(f"L{i}{side}_bay", [(-BAY_PLATE / 2, 0), *portal(BAY_W, BAY_H), (BAY_PLATE / 2, 0), (BAY_PLATE / 2, H - 0.72), (-BAY_PLATE / 2, H - 0.72)], [], 0.6, panel)
            parts.append((bevel(o, 0.05, 2), s - 0.6))
            parts.append((room(f"L{i}{side}_room", mat(f"room{i}", ROOMS[i], 0.7)), s - 0.05))
            q = [(x, -0.02, zz) for x, zz in portal(BAY_W + 0.16, BAY_H + 0.08, 0.78)]
            parts.append((tube(f"L{i}{side}_outline", q, 0.05, acc), s - 0.62))
            # Panel seams and side lights on the white surround
            for sx in (-1, 1):
                xs = sorted((sx * (BAY_W / 2 + 0.45), sx * (BAY_W / 2 + 0.56)))
                b.box(acc, xs[0], xs[1], -0.64, -0.55, 0.8, H - 1.6)
                xs = sorted((sx * (BAY_W / 2 + 0.95), sx * (BAY_W / 2 + 1.35)))
                b.box(trim, xs[0], xs[1], -0.63, -0.55, 0.8, H - 1.6)
            b.box(trim, -3.4, 3.4, -0.68, -0.55, H - 1.42, H - 0.92)
        # Floor plate with a white lip and a light line
        b2 = quad(f"L{i}{side}_floor", [(-s, 0, 0), (-t, -INSET, 0), (t, -INSET, 0), (s, 0, 0)], hull)
        parts.append((b2, s))
        parts.append((box(f"L{i}{side}_lip", (2 * t, 0.12, 0.16), (0, 0, 0), panel), t - 0.02))
        for o, y in parts:
            made.append(place(o, side, y, z))
        for o in b.build():
            made.append(place(o, side, s, z))
        made.append(place(box(f"L{i}{side}_line", (2 * t - 0.1, 0.05, 0.07), (0, 0, 0), acc if bay else neon("ice", 5)), side, t - 0.1, z - 0.06))
        if bay:
            continue  # nothing in front of the room itself
        made.append(place(box(f"L{i}{side}_rail", (2 * t - 0.2, 0.05, 0.05), (0, 0, 0), mat("steel", "#aebbc2", 0.25, 1.0)), side, t + 0.06, z + 1.02))
        made.append(place(quad(f"glass_{i}{side}", [(-t + .1, 0, .1), (t - .1, 0, .1), (t - .1, 0, 1.0), (-t + .1, 0, 1.0)], mat("glass", "#bfe6ff", 0.05, alpha=0.12)), side, t + 0.06, z))
    return made


def room(name, m):
    w, h, d = BAY_W / 2 + 0.15, BAY_H + 0.35, BAY_D
    v = [(-w, 0, 0.004), (w, 0, 0.004), (w, d, 0.004), (-w, d, 0.004), (-w, 0, h), (w, 0, h), (w, d, h), (-w, d, h)]
    return obj(name, v, [(0, 1, 2, 3), (4, 7, 6, 5), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], m)


def rounded(w, d, r, n=8):
    out = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a0 + 90 * k / n)), cy + r * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
    return out


def slab(name, w, d, r, z0, z1, m, at, bev=0.12):
    p = rounded(w, d, r); n = len(p)
    v = [(x, y, z0) for x, y in p] + [(x, y, z1) for x, y in p]
    o = obj(name, v, [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, loc=at)
    return bevel(o, bev, 3) if bev else o


def rim():
    """Street level: a wet plaza, the museum's white crown, and its glowing lobby."""
    hull, hull2, panel, trim = mat("hull", HULL, 0.7), mat("hull2", HULL2, 0.7), mat("panel", PANEL, 0.5), mat("trim", TRIM, 0.6)
    ice, blue, glow = neon("ice", 5), neon("blue", 9), mat("win_lobby", "#cdefff", emit=2.4)
    out, R = [], 40
    for side in "NESW":
        out.append(place(quad(f"plaza{side}", [(-R, R - S0, 0), (-S0, 0, 0), (S0, 0, 0), (R, R - S0, 0)], hull2), side, S0))
        out.append(place(box(f"curb{side}", (2 * S0 + 0.5, 0.5, 0.35), (0, 0, 0), panel), side, S0 + 0.2, 0.17))
        out.append(place(box(f"curbl{side}", (2 * S0, 0.06, 0.1), (0, 0, 0), blue), side, S0 - 0.07, 0.16))
        b = Batch(f"pave{side}")
        for k in range(-7, 8):
            b.box(ice if k % 7 == 0 else trim, k * 2.6 - 0.04, k * 2.6 + 0.04, 1.2, 9, 0.0, 0.012)
        for o in b.build(): out.append(place(o, side, S0))
    # Crown: three offset rounded slabs over a glass lobby, one long light line each
    c = (0, S0 + 9.5, 0)
    out.append(slab("lobby", 25, 9, 2.6, 0.0, 3.6, glow, c, 0))
    b = Batch("mull")
    for k in range(-9, 10):
        b.box(panel, k * 1.25 - 0.06, k * 1.25 + 0.06, -0.3, 0.1, 0, 3.6)
    for o in b.build():
        o.location = (0, S0 + 5.0, 0); out.append(o)
    for k, (w, d, dx, dy, z0, z1) in enumerate([(32, 14, 0, 0, 3.6, 6.4), (25, 12, 2.2, 0.8, 6.9, 9.4), (17, 10, -1.6, 1.4, 9.9, 12.2)]):
        at = (dx, c[1] + dy, 0)
        out.append(slab(f"crown{k}", w, d, 3.2 - k * 0.4, z0, z1, panel, at, 0.3))
        out.append(slab(f"crowngap{k}", w - 2, d - 2, 2.4, z1 - 0.1, z1 + 0.6, trim, at, 0))
        out.append(slab(f"crownline{k}", w + 0.06, d + 0.06, 3.22 - k * 0.4, z0 + 0.42, z0 + 0.52, blue if k == 0 else ice, at, 0))
    out.append(slab("mastb", 1.6, 1.6, 0.5, 12.2, 20, panel, (-1.6, c[1] + 1.4, 0), 0.15))
    out.append(box("mast", (0.1, 0.1, 7), (-1.6, c[1] + 1.4, 23.5), trim))
    # Side pavilions with stairs down
    for sx in (-1, 1):
        at = (sx * (S0 + 7.5), 4, 0)
        out += [slab(f"pav{sx}", 7, 12, 2, 0, 3.0, glow, at, 0), slab(f"pavt{sx}", 8.4, 13.6, 2.6, 3.0, 4.4, panel, at, 0.25), slab(f"pavl{sx}", 8.46, 13.66, 2.62, 3.25, 3.33, neon("red", 9), at, 0)]
    return out


def hides_sign(x, y, cx=-3.0, cy=-33.0):
    """True if a tower here would stand between the roof camera and a billboard."""
    for _, sx, sy, _, w, *_ in SIGNS:
        dx, dy = sx - cx, sy - cy; n = math.hypot(dx, dy)
        along, off = ((x - cx) * dx + (y - cy) * dy) / n, abs((x - cx) * dy - (y - cy) * dx) / n
        if along < n + 6 and off < (w / 2) * along / n + 7: return True
    return False


def city():
    """Dark towers. Windows are drawn in the browser; here they are plain mass plus sign lights."""
    rnd, out = random.Random(11), []
    b = Batch("city")
    dark = mat("tower", "#131f29", 0.6)
    spots = []
    for ringr, n in ((50, 17), (72, 22), (104, 28), (145, 34)):
        for k in range(n):
            a = math.pi * (-0.12 + 1.24 * (k + rnd.uniform(-0.3, 0.3)) / (n - 1))
            r = ringr + rnd.uniform(-5, 9)
            spots.append((r * math.cos(a), r * math.sin(a) + 4, r))
    for x, y, r in spots:
        if abs(x) < 15 and y < 60 or hides_sign(x, y): continue
        w, d = rnd.uniform(6, 13), rnd.uniform(6, 12)
        h = rnd.uniform(16, 40) * (0.75 + r / 90) * (1.7 if rnd.random() < 0.16 else 1)
        z = -4
        for t in range(rnd.randint(1, 3)):
            hh = h * (0.62 if t == 0 else 0.26)
            b.box(dark, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + hh)
            v, f = b.parts[dark]; q = len(v) - 8
            f.append((q + 4, q + 7, q + 6, q + 5))
            z += hh; w *= rnd.uniform(0.6, 0.85); d *= rnd.uniform(0.6, 0.85)
        if rnd.random() < 0.5:
            b.box(dark, x - 0.15, x + 0.15, y - 0.15, y + 0.15, z, z + rnd.uniform(4, 12))
    return b.build()


# Billboards on the towers and signs in the atrium. The site draws real facts on them.
# name, x, y, z, width, height, facing (degrees, 0 = towards the south)
SIGNS = [("ad0", -36, 41, 21, 11, 17, 22), ("ad1", 23, 46, 27.5, 15, 8.5, -14), ("ad2", 41, 30, 17, 8, 14, -48), ("ad3", -43, 27, 15, 8, 12, 52), ("ad4", -30, 70, 33, 17, 8.5, 12)]


def name_sign():
    """The name, standing on the museum's roof in lit letters. The site hangs a ring of light behind it."""
    y, out = S0 + 2.2, []
    c = bpy.data.curves.new("name", "FONT")
    c.body, c.size, c.align_x, c.extrude, c.resolution_u = "Devshri Dhar", 6.6, "CENTER", 0.28, 3
    c.font = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Rajdhani-Bold.ttf"))
    t = bpy.data.objects.new("name", c); bpy.context.collection.objects.link(t)
    t.rotation_euler[0] = math.pi / 2; t.location = (-1.2, y, 13.2)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    m0 = t.matrix_world.copy(); w = t.dimensions.x; bpy.data.objects.remove(t)
    face, edge = mat("win_name", "#f2faff", emit=2.2), mat("trim", TRIM, 0.6)
    for lit in (True, False):  # split so the letters' faces glow and their sides stay dark
        part = [p for p in me.polygons if (p.normal.z > 0.9) == lit]
        ids = sorted({v for p in part for v in p.vertices}); at = {v: k for k, v in enumerate(ids)}
        o = obj("name_face" if lit else "name_side", [tuple(m0 @ me.vertices[v].co) for v in ids], [tuple(at[v] for v in p.vertices) for p in part], face if lit else edge)
        out.append(o)
    out.append(box("name_board", (w + 2.4, 0.2, 6.2), (-1.2, y + 0.75, 15.1), edge))
    for z in (13.0, 15.4):
        out.append(box(f"name_bar{z}", (w + 0.6, 0.14, 0.14), (-1.2, y + 0.5, z), edge))
    for k in range(7):
        out.append(box(f"name_post{k}", (0.16, 0.16, 11), (-1.2 + (k - 3) * w / 6.4, y + 0.6, 11), edge))
    print("NAME", w)
    return out


def signs():
    out = name_sign()
    for n, x, y, z, w, h, deg in SIGNS:
        g = empty(n + "_g", (x, y, z)); g.rotation_euler[2] = math.radians(deg)
        q = quad("pic_" + n, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], mat("ad", "#7fc8ff", emit=2.5)); q.parent = g
        uv = q.data.uv_layers.new(name="UVMap")
        for l, c in zip(q.data.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[l.index].uv = c
        f = box(n + "_fr", (w + 0.7, 0.5, h + 0.7), (0, 0.3, 0), mat("trim", TRIM, 0.6), parent=g)
        out += [q, f]
    # Vertical neon blades fixed to the atrium walls
    for k, (i, side, x, c) in enumerate([(0, "W", 7, "red"), (1, "N", -9, "blue"), (1, "S", 6, "yellow"), (2, "E", -6, "red"), (2, "N", 8, "blue"), (3, "N", -8, "yellow"), (3, "E", 5, "blue"), (4, "W", -4, "red"), (0, "S", -9, "blue")]):
        s, z = half(i), -H * (i + 1)
        q = quad(f"pic_blade{k}", [(-0.55, -1.32, 0), (0.55, -1.32, 0), (0.55, -1.32, 3.9), (-0.55, -1.32, 3.9)], mat("blade_" + c, NEON[c], emit=3))
        uv = q.data.uv_layers.new(name="UVMap")
        for l, cc in zip(q.data.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[l.index].uv = cc
        out.append(place(q, side, s, z + 1.2))
        out.append(place(box(f"bladeb{k}", (1.24, 0.3, 4.05), (0, 0, 0), mat("trim", TRIM, 0.6)), side, s - 1.16, z + 3.15))
        for o in out[-2:]:
            a = ANG[side]; o.location.x += math.cos(a) * x; o.location.y += math.sin(a) * x
    return out


SKY = ((-0.1, "#16323f"), (0.0, "#2f6d80"), (0.05, "#2a5f74"), (0.16, "#143a4c"), (0.4, "#0a2230"))


def sky(strength=1.0):
    w = bpy.data.worlds.new("night"); bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc, sep, ramp, mr = (nt.nodes.new("ShaderNode" + n) for n in ("TexCoord", "SeparateXYZ", "ValToRGB", "MapRange"))
    mr.inputs[1].default_value, mr.inputs[2].default_value = -0.5, 1.0
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs[0])
    nt.links.new(mr.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*lin("#0a1a22"), 1)
    e[1].position, e[1].color = 1.0, (*lin("#07161f"), 1)
    for z, c in SKY:
        k = e.new((z + 0.5) / 1.5); k.color = (*lin(c), 1)
    bg.inputs[1].default_value = strength


def lights():
    light("AREA", (0, -6, 26), 5200, "#7cc4ff", 26, (0, 2, -8), "skyfill")
    light("AREA", (0, 0, -H * LEVELS + 0.6), 700, "#39b8ff", 12, (0, 0, 0), "floorglow")
    for i in range(LEVELS):
        s, z, a = half(i), -H * (i + 1), ANG[SIDES[i]]
        d = (-math.sin(a), math.cos(a))
        light("AREA", (d[0] * (s + 1.9), d[1] * (s + 1.9), z + 4.75), 520, ["#eaf6ff", "#ffe6e0", "#fff3d6", "#e6f5ff", "#e6f5ff"][i], 7, (d[0] * (s + 2.3), d[1] * (s + 2.3), z), f"bay{i}", 3)
    for i, side, c in ((0, "W", "red"), (1, "N", "blue"), (1, "S", "yellow"), (2, "E", "red"), (3, "N", "yellow"), (4, "W", "red"), (3, "E", "blue")):
        s, z, a = half(i), -H * (i + 1), ANG[side]
        light("POINT", (-math.sin(a) * (s - 2.6), math.cos(a) * (s - 2.6), z + 3.2), 260, NEON[c], 0.8, None, "neon")
    light("AREA", (0, S0 + 4, 9), 1800, "#bfe6ff", 16, (0, S0 + 9, 4), "crown")
    light("AREA", (-1.6, S0 + 1, 21), 5200, "#38a8ff", 15, (0, S0 - 2, 0), "ring")


def scene():
    levels = [level(i) for i in range(LEVELS)]
    r, c, sg = rim(), city(), signs()
    sky(0.8); lights()
    return levels, r, c, sg


if __name__ == "__main__":
    out, w, h, smp = sys.argv[sys.argv.index("--") + 1], 1600, 900, 64
    reset()
    import zari as Z, props as P
    scene(); P.all_props()
    t = half(4) - INSET
    box("floor", (2 * t + 1, 2 * t + 1, 0.1), (0, 0, -H * LEVELS - 0.05), mat("wet", "#0a141b", 0.08))
    CAM, T = Vector((-3.5, -33, 12.5)), Vector((1.0, 8, 0.5))
    root = Z.build(); root.scale = (2.0,) * 3
    fwd = (T - CAM).normalized(); right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd)
    root.location = CAM + fwd * 8.6 + right * 3.6 - up * 2.9
    root.rotation_euler[2] = math.atan2(-fwd.x, fwd.y) - 0.28
    ob = bpy.data.objects
    ob["armR"].rotation_euler = (0, -2.0, 0); ob["foreR"].rotation_euler = (0, -0.75, 0); ob["head"].rotation_euler = (0.08, 0.08, 0.05)
    light("AREA", CAM + right * -3 + up * 4 + fwd * 3, 420, "#e8f4ff", 3, root.location + up * 1.4, "key")
    light("AREA", root.location + fwd * 4 + right * 3 + up * 3, 700, "#2ea8ff", 2.5, root.location + up * 1.4, "back")
    light("AREA", root.location + fwd * 2 - right * 4 + up * 1, 260, "#ff2b4a", 2, root.location + up * 1.2, "side")
    camera(CAM, T, 60)
    gpu(bpy.context.scene, smp)
    vs = bpy.context.scene.view_settings; vs.view_transform = "AgX"
    try: vs.look = "AgX - Medium High Contrast"
    except TypeError: pass
    render(out, w, h)
