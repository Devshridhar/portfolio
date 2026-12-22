# The museum: a white android-age building sunk into a neon megatower. Five open floors around an atrium,
# one per page of the site, with the city rising behind it.
import bpy, math, os, random, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
from mathutils import Matrix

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

    def quad(self, m, pts):
        v, f = self.parts.setdefault(m, ([], [])); b = len(v); v += pts; f.append((b, b + 1, b + 2, b + 3))

    def build(self):
        return [obj(f"{self.name}_{m.name}", v, f, m) for m, (v, f) in self.parts.items()]


def portal(w, h, r=0.95, n=7):
    """Room opening: a wide rectangle with soft upper corners."""
    x, a = w / 2, [math.pi / 2 * k / n for k in range(n + 1)]
    return [(-x, 0)] + [(-x + r - r * math.cos(t), h - r + r * math.sin(t)) for t in a] + [(x - r + r * math.sin(t), h - r + r * math.cos(t)) for t in a] + [(x, 0)]


def window(b, x, w, z0, z1, rnd, F):
    """A deep window with a lived-in room behind it, lit from its own ceiling."""
    d, e = 1.5, 0.06
    warm = rnd.random() < 0.6
    b.box(F("fin"), x - w / 2 - 0.09, x - w / 2, -0.12, 0.3, z0 - 0.09, z1 + 0.09); b.box(F("fin"), x + w / 2, x + w / 2 + 0.09, -0.12, 0.3, z0 - 0.09, z1 + 0.09)
    b.box(F("fin"), x - w / 2, x + w / 2, -0.12, 0.3, z1, z1 + 0.09); b.box(F("shell"), x - w / 2 - 0.16, x + w / 2 + 0.16, -0.28, 0.3, z0 - 0.17, z0)
    b.box(F("fin"), x - 0.02, x + 0.02, -0.02, 0.05, z0, z1); b.box(F("fin"), x - w / 2, x + w / 2, -0.02, 0.05, z0 + (z1 - z0) * 0.68, z0 + (z1 - z0) * 0.68 + 0.04)
    m = F("warmwall") if warm else F("wall"); l, r = x - w / 2, x + w / 2
    b.quad(m, [(l, d, z0), (r, d, z0), (r, d, z1), (l, d, z1)]); b.quad(m, [(l, 0.3, z0), (l, d, z0), (l, d, z1), (l, 0.3, z1)]); b.quad(m, [(r, d, z0), (r, 0.3, z0), (r, 0.3, z1), (r, d, z1)])
    b.quad(F("walnut"), [(l, 0.3, z0), (r, 0.3, z0), (r, d, z0), (l, d, z0)]); b.quad(F("shell"), [(l, d, z1), (r, d, z1), (r, 0.3, z1), (l, 0.3, z1)])
    b.quad(mat("neon_ceil" + ("w" if warm else "c"), "#ffc27a" if warm else "#a9d8ff", emit=9), [(x - w * 0.22, 1.05, z1 - 0.02), (x + w * 0.22, 1.05, z1 - 0.02), (x + w * 0.22, 0.75, z1 - 0.02), (x - w * 0.22, 0.75, z1 - 0.02)])
    for k in range(rnd.randint(1, 3)):  # shelves with things on them
        zz = z0 + 0.5 + k * 0.5; b.box(F("walnut"), l + 0.1, r - 0.1, d - 0.3, d, zz, zz + 0.04)
        xx = l + 0.16
        while xx < r - 0.3:
            ww, hh = rnd.uniform(0.05, 0.2), rnd.uniform(0.12, 0.32); b.box(F(rnd.choice(["black", "mount", "velvet", "oak", "steel"])), xx, xx + ww, d - 0.24, d - 0.06, zz + 0.04, zz + 0.04 + hh); xx += ww + rnd.uniform(0.02, 0.2)
    if rnd.random() < 0.55:  # a curtain drawn part way
        s, n = rnd.choice((-1, 1)), 7
        for k in range(n):
            xx = (l if s < 0 else r) - s * (k + 0.5) * 0.075; b.box(F("curtain"), xx - 0.03, xx + 0.03, 0.34 + 0.03 * (k % 2), 0.4 + 0.03 * (k % 2), z0 + 0.02, z1 - 0.03)


def lattice(b, x, w, z0, z1, F):
    """A frosted panel behind a diamond grid, the museum's own window."""
    b.box(F("shell"), x - w / 2 - 0.2, x + w / 2 + 0.2, -0.3, 0, z0 - 0.2, z1 + 0.2)
    b.face(mat("win_lattice", "#d6ecff", emit=1.7), x - w / 2, x + w / 2, -0.302, z0, z1)
    out, q, step = [], (z1 - z0) / w, 0.62
    k = -(z1 - z0)
    while k < w:
        for s in (1, -1):
            a = max(0.0, k); c = min(w, k + (z1 - z0))
            p0, p1 = (a, a - k), (c, c - k)
            if s < 0: p0, p1 = (w - p0[0], p0[1]), (w - p1[0], p1[1])
            if c - a > 0.05: out.append(tube(f"lat{x:.1f}{k:.1f}{s}", [(x - w / 2 + p0[0], -0.33, z0 + p0[1]), (x - w / 2 + p1[0], -0.33, z0 + p1[1])], 0.022, F("fin"), res=4))
        k += step
    return out


def facade(b, x0, x1, rnd, F):
    """Calm walls: cast concrete, a run of fins, now and then a window. Returns extra objects."""
    n = max(1, round((x1 - x0) / 2.6)); w = (x1 - x0) / n; out = []
    kinds = ["w", "p", "f", "p", "w", "f", "p"]; at = rnd.randrange(7)
    for k in range(n):
        a, kind = x0 + k * w, kinds[(at + k) % 7]
        z0, z1 = 0.55, H - 1.0
        b.box(F("fin"), a - 0.02, a + 0.02, -0.05, 0, 0, H - 0.7)
        if kind == "w":
            c, hw, lo, hi = a + w / 2, w * 0.33, z0 + 0.15, z1 - 0.2
            for q in ((a, c - hw, 0, H), (c + hw, a + w, 0, H), (c - hw, c + hw, 0, lo), (c - hw, c + hw, hi, H)): b.face(F("wall"), q[0], q[1], 0.001, q[2], q[3])
            window(b, c, 2 * hw, lo, hi, rnd, F); continue
        b.face(F("wall"), a, a + w, 0.001, 0, H)
        if kind == "f":
            m = round((w - 0.5) / 0.24)
            for q in range(m): b.box(F("fin"), a + 0.25 + q * 0.24, a + 0.31 + q * 0.24, -0.34, 0, z0, z1)
        else:
            for zz in (2.1, 3.9): b.box(F("fin"), a + 0.02, a + w - 0.02, -0.012, 0, zz, zz + 0.025)
            for zz in (1.2, 3.0, 4.7):  # tie holes left by the formwork
                for xx in (0.4, w - 0.4): b.box(F("black"), a + xx - 0.03, a + xx + 0.03, -0.006, 0, zz - 0.03, zz + 0.03)
    return out


def level(i):
    from finish import F
    s, z, t = half(i), -H * (i + 1), half(i) - INSET
    acc, made = neon(ACCENT[i], 7), []
    for side in "NESW":
        bay, parts = SIDES[i] == side, []
        b, rnd = Batch(f"L{i}{side}"), random.Random(i * 17 + ord(side))
        spans = [(-s, -BAY_PLATE / 2), (BAY_PLATE / 2, s)] if bay else [(-s, s)]
        for x0, x1 in spans:
            for e0, e1 in ((x0, x0 + (0.95 if x0 == -s else 0.2)), (x1 - (0.95 if x1 == s else 0.2), x1)): b.face(F("wall"), e0, e1, 0.001, 0, H)
            facade(b, x0 + (0.95 if x0 == -s else 0.2), x1 - (0.95 if x1 == s else 0.2), rnd, F)
        for sx in (-1, 1): parts.append((box(f"L{i}{side}_col{sx}", (0.95, 0.95, H), (sx * (s - 0.45), 0, H / 2), F("shell"), 0.3, seg=5), s - 0.42))
        # The slab above: a soft white edge, a dark gap, and a strip that washes the wall
        parts += [(box(f"L{i}{side}_beam", (2 * s, 0.75, 0.5), (0, 0, H - 0.38), F("shell"), 0.16, seg=4), s - 0.36), (box(f"L{i}{side}_gap", (2 * s, 0.5, 0.14), (0, 0, H - 0.07), F("black")), s - 0.24)]
        if bay:
            o = plate(f"L{i}{side}_bay", [(-BAY_PLATE / 2, 0), *portal(BAY_W, BAY_H), (BAY_PLATE / 2, 0), (BAY_PLATE / 2, H - 0.62), (-BAY_PLATE / 2, H - 0.62)], [], 1.0, F("shell"))
            parts.append((bevel(o, 0.2, 5), s - 1.0))
            q = [(x, 0, zz) for x, zz in portal(BAY_W - 0.05, BAY_H - 0.03, 0.93)]
            parts.append((tube(f"L{i}{side}_outline", q, 0.022, acc), s - 0.42))
            b.box(F("black"), -2.9, 2.9, -1.05, -0.9, H - 1.44, H - 0.9)
            for sx in (-1, 1):  # joints in the shell
                xs = sorted((sx * (BAY_W / 2 + 0.62), sx * (BAY_W / 2 + 0.635))); b.box(F("black"), xs[0], xs[1], -1.004, -0.9, 0, H - 0.7)
        parts.append((quad(f"L{i}{side}_floor", [(-s, 0, 0), (-t, -INSET, 0), (t, -INSET, 0), (s, 0, 0)], F("floor")), s))
        parts.append((box(f"L{i}{side}_lip", (2 * t, 0.2, 0.3), (0, 0, -0.1), F("shell"), 0.08, seg=4), t + 0.02))
        for o, y in parts:
            o.data.transform(Matrix.Translation(o.location)); made.append(place(o, side, y, z))
        for o in b.build(): made.append(place(o, side, s, z))
        if bay:
            made.append(place(box(f"L{i}{side}_line", (2 * t - 0.4, 0.02, 0.03), (0, 0, 0), acc), side, t - 0.085, z - 0.1)); continue
        made.append(place(box(f"L{i}{side}_wash", (2 * s - 3, 0.05, 0.03), (0, 0, 0), mat("neon_wash", "#bcdcf2", emit=5)), side, s - 0.62, z + H - 0.65))
        made.append(place(box(f"L{i}{side}_rail", (2 * t - 0.2, 0.05, 0.05), (0, 0, 0), F("steel")), side, t + 0.06, z + 1.02))
        made.append(place(quad(f"glass_{i}{side}", [(-t + .1, 0, .1), (t - .1, 0, .1), (t - .1, 0, 1.0), (-t + .1, 0, 1.0)], mat("glass", "#bfe6ff", 0.05, alpha=0.12)), side, t + 0.06, z))
    return made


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


def lobby(name, w, d, h, at, rnd):
    """A glazed hall with something in it: slatted wall, desk, benches, downlights, planters."""
    from finish import F
    x, y, _ = at; b = Batch(name)
    b.quad(F("floor"), [(x - w / 2, y - d / 2, 0.02), (x + w / 2, y - d / 2, 0.02), (x + w / 2, y + d / 2, 0.02), (x - w / 2, y + d / 2, 0.02)])
    b.quad(F("shell"), [(x - w / 2, y + d / 2, h), (x + w / 2, y + d / 2, h), (x + w / 2, y - d / 2, h), (x - w / 2, y - d / 2, h)])
    bk = y + d * 0.12
    b.quad(F("warmwall"), [(x - w / 2, bk, 0), (x + w / 2, bk, 0), (x + w / 2, bk, h), (x - w / 2, bk, h)])
    n = round(w / 0.34)
    for k in range(n):
        if abs(k - n / 2) < n * 0.17: continue
        b.box(F("walnut"), x - w / 2 + k * w / n, x - w / 2 + k * w / n + 0.16, bk - 0.14, bk, 0, h)
    b.box(F("shell"), x - w * 0.13, x + w * 0.13, bk - 2.0, bk - 1.3, 0, 1.05); b.box(F("walnut"), x - w * 0.135, x + w * 0.135, bk - 2.06, bk - 1.26, 1.05, 1.12)
    for k in range(max(4, round(w / 2.2))):
        xx = x - w / 2 + (k + 0.5) * w / max(4, round(w / 2.2))
        for yy in (y - d * 0.33, y - d * 0.12): b.quad(mat("neon_down", "#ffdcae", emit=14), [(xx - 0.13, yy + 0.13, h - 0.01), (xx + 0.13, yy + 0.13, h - 0.01), (xx + 0.13, yy - 0.13, h - 0.01), (xx - 0.13, yy - 0.13, h - 0.01)])
    for g in (-0.36, 0.36): b.box(F("walnut"), x + g * w - 1.0, x + g * w + 1.0, y - d * 0.2, y - d * 0.2 + 0.5, 0.36, 0.46); b.box(F("black"), x + g * w - 0.8, x + g * w + 0.8, y - d * 0.18, y - d * 0.18 + 0.4, 0, 0.36)
    f, m = y - d / 2 + 0.25, round(w / 1.6)
    for k in range(m + 1): b.box(F("fin"), x - w / 2 + 0.3 + k * (w - 0.6) / m - 0.035, x - w / 2 + 0.3 + k * (w - 0.6) / m + 0.035, f, f + 0.16, 0, h)
    b.box(F("fin"), x - w / 2, x + w / 2, f, f + 0.12, 0, 0.14); b.box(F("fin"), x - w / 2, x + w / 2, f, f + 0.1, 2.35, 2.42)
    light("AREA", (x, y - d * 0.25, h - 0.15), 34 * w, "#ffd3a0", w * 0.8, (x, y - d * 0.2, 0), name, d * 0.4)
    return b.build()


def planter(name, x, y, w, rnd):
    from finish import F
    out = [box(name, (w, 1.0, 0.62), (x, y, 0.31), F("shell"), 0.12, seg=4)]
    v, f = [], []
    for k in range(int(w * 110)):  # ornamental grass
        a, l, bx, by = rnd.uniform(0, math.tau), rnd.uniform(0.45, 1.15), x + rnd.uniform(-.46, .46) * w, y + rnd.uniform(-.36, .36); lean = rnd.uniform(0.1, 0.5) * l; q = len(v)
        c, s = math.cos(a), math.sin(a); t = 0.022
        v += [(bx - s * t, by + c * t, 0.58), (bx + s * t, by - c * t, 0.58), (bx + c * lean * .4 + s * t, by + s * lean * .4 - c * t, 0.58 + l * .65), (bx + c * lean * .4 - s * t, by + s * lean * .4 + c * t, 0.58 + l * .65), (bx + c * lean, by + s * lean, 0.58 + l)]
        f += [(q, q + 1, q + 2, q + 3), (q + 3, q + 2, q + 4)]
    out.append(obj(name + "_g", v, f, F("leaf")))
    return out


def rim():
    """Street level: rain on stone, the museum's white shells, and halls with people-sized things in them."""
    from finish import F
    out, R, rnd = [], 40, random.Random(5)
    ice, warm = mat("neon_ice", NEON["ice"], emit=5), mat("neon_step", "#ffd3a0", emit=6)
    for side in "NESW":
        out.append(place(quad(f"plaza{side}", [(-R, R - S0, 0), (-S0, 0, 0), (S0, 0, 0), (R, R - S0, 0)], F("wet")), side, S0))
        c = box(f"curb{side}", (2 * S0 + 1.1, 0.9, 0.5), (0, 0, 0.22), F("shell"), 0.16, seg=4); c.data.transform(Matrix.Translation(c.location)); out.append(place(c, side, S0 + 0.2))
        out.append(place(box(f"curbl{side}", (2 * S0 - 0.6, 0.03, 0.04), (0, 0, 0), ice), side, S0 - 0.27, 0.12))
        b = Batch(f"pave{side}")
        for k in range(-14, 15): b.box(F("fin"), k * 2.7 - 0.012, k * 2.7 + 0.012, 0.7, 20, 0.0, 0.004)
        for k in range(1, 7): b.box(F("fin"), -S0 - k * 2.7, S0 + k * 2.7, k * 2.7, k * 2.7 + 0.024, 0.0, 0.004)
        for o in b.build(): out.append(place(o, side, S0))
    c = (0, S0 + 9.5, 0)
    out += lobby("lobby", 25, 9, 3.6, c, rnd)
    for k, (w, d, dx, dy, z0, z1) in enumerate([(32, 14, 0, 0, 3.6, 6.4), (25, 12, 2.2, 0.8, 6.9, 9.4), (17, 10, -1.6, 1.4, 9.9, 12.2)]):
        at = (dx, c[1] + dy, 0)
        out.append(bevel(slab(f"crown{k}", w, d, 3.2 - k * 0.4, z0, z1, F("shell"), at, 0), 0.55, 5))
        out.append(slab(f"crowngap{k}", w - 2, d - 2, 2.4, z1 - 0.1, z1 + 0.6, F("black"), at, 0))
        b = Batch(f"crownd{k}"); f = at[1] - d / 2; n = round((w - 7) / 3.1)
        for q in range(n + 1): xx = dx - (w - 7) / 2 + q * (w - 7) / n; b.box(F("black"), xx - 0.012, xx + 0.012, f - 0.004, f + 0.1, z0 + 0.5, z1 - 0.5)
        b.box(F("black"), dx - w / 2 + 3.4, dx + w / 2 - 3.4, f - 0.02, f + 0.1, z0 + 0.62, z0 + 0.94)
        b.box(warm if k == 1 else ice, dx - w / 2 + 3.6, dx + w / 2 - 3.6, f - 0.03, f, z0 + 0.72, z0 + 0.76)
        out += b.build()
    # Roof plant behind the parapet, and the mast
    b = Batch("plant")
    for k in range(9): xx, ww = rnd.uniform(-8, 6), rnd.uniform(.7, 1.8); b.box(F(rnd.choice(["steel", "fin", "wall"])), xx, xx + ww, c[1] + rnd.uniform(-2, 3), c[1] + 4, 12.2, 12.2 + rnd.uniform(.6, 1.7))
    out += b.build() + [box("mast", (0.14, 0.14, 12), (-1.6, c[1] + 1.4, 18), F("fin"))]
    for sx in (-1, 1):
        at = (sx * (S0 + 7.5), 4, 0)
        out += lobby(f"pav{sx}", 7, 11, 3.0, at, rnd)
        out += [bevel(slab(f"pavt{sx}", 8.8, 13.6, 2.6, 3.0, 4.5, F("shell"), at, 0), 0.45, 5)]
    # Things at a person's size: planters, benches, bollard lights
    for k, (x, y, w) in enumerate([(-15.5, S0 + 2.4, 4.5), (15.5, S0 + 2.4, 4.5), (-S0 - 2.2, -6, 1.6), (S0 + 2.2, -6, 1.6), (-S0 - 2.6, 13.5, 1.8), (S0 + 2.6, 13.5, 1.8)]): out += planter(f"plt{k}", x, y, w, rnd)
    for k in range(-3, 4):
        for sx in (-1, 1):
            x, y = sx * (S0 + 1.5), k * 5.2; out += [box(f"bol{k}{sx}", (0.18, 0.18, 0.9), (x, y, 0.45), F("fin"), 0.03), box(f"boll{k}{sx}", (0.2, 0.2, 0.05), (x, y, 0.8), warm)]
            light("POINT", (x + sx * 0.4, y, 0.7), 14, "#ffcf98", 0.1, None, "bollard")
    return out


# Billboards on the towers and signs in the atrium. The site draws real facts on them.
# name, x, y, z, width, height, facing (degrees, 0 = towards the south)
SIGNS = [("ad0", -36, 41, 21, 11, 17, 22), ("ad1", 23, 46, 27.5, 15, 8.5, -14), ("ad2", 41, 30, 17, 8, 14, -48), ("ad4", -24, 62, 33, 17, 8.5, 12)]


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
    import finish as X
    F, dark = X.F, X.F("fin")
    face = mat("win_name", "#f2faff", emit=2.2)
    for lit in (True, False):  # split so the letters' faces glow and their sides stay metal
        part = [p for p in me.polygons if (p.normal.z > 0.9) == lit]
        ids = sorted({v for p in part for v in p.vertices}); at = {v: k for k, v in enumerate(ids)}
        o = obj("name_face" if lit else "name_side", [tuple(m0 @ me.vertices[v].co) for v in ids], [tuple(at[v] for v in p.vertices) for p in part], face if lit else F("alu"))
        out.append(o)
    # The steel the letters stand on: two rails, posts and cross braces
    x0, x1, yb, zs = -1.2 - w / 2 - 0.3, -1.2 + w / 2 + 0.3, y + 0.95, (12.9, 15.6)
    for z in zs: out.append(bevel(box(f"name_bar{z}", (x1 - x0, 0.2, 0.2), (-1.2, yb, z), dark), 0.03, 2))
    n = 9
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n; out.append(bevel(box(f"name_post{k}", (0.13, 0.13, 10.2), (x, yb + 0.02, 10.6), dark), 0.02, 2))
        if k < n: xe = x0 + (x1 - x0) * (k + 1) / n; out.append(tube(f"name_brace{k}", [(x, yb, zs[k % 2]), (xe, yb, zs[1 - k % 2])], 0.045, dark))
    for k in range(12): x = x0 + 0.8 + (x1 - x0 - 1.6) * k / 11; out.append(box(f"name_bkt{k}", (0.1, 0.75, 0.1), (x, y + 0.55, 14.6), dark))
    print("NAME", w)
    return out


def mast(name, x, y, z0, z1, r, par, m):
    """A square steel mast with zig-zag bracing."""
    out = [tube(f"{name}l{i}{j}", [(x + i * r, y + j * r, z0), (x + i * r, y + j * r, z1)], 0.09, m, par) for i in (-1, 1) for j in (-1, 1)]
    k, n = 0, max(1, int((z1 - z0) / (2.2 * r)))
    for k in range(n):
        a, b, s = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n, 1 if k % 2 else -1
        out += [tube(f"{name}z{k}", [(x - s * r, y - r, a), (x + s * r, y - r, b)], 0.05, m, par), tube(f"{name}r{k}", [(x - r, y - r, b), (x + r, y - r, b)], 0.04, m, par)]
    return out


def signs():
    import finish as X
    F, dark = X.F, X.F("fin")
    out = name_sign()
    for n, x, y, z, w, h, deg in SIGNS:
        g = empty(n + "_g", (x, y, z)); g.rotation_euler[2] = math.radians(deg)
        q = quad("pic_" + n, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], mat("ad", "#7fc8ff", emit=2.5)); q.parent = g
        uv = q.data.uv_layers.new(name="UVMap")
        for l, c in zip(q.data.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[l.index].uv = c
        f = X.frame(n + "_fr", w, h, [(0, 0.02), (0, 0.16), (0.09, 0.24), (0.34, 0.24), (0.42, 0.16), (0.42, -0.75)], dark, (0, 0, 0)); back = box(n + "_bk", (w + 0.8, 0.5, h + 0.8), (0, 0.36, 0), F("black"))
        parts = [f, back]
        # Inspection walk with a rail, lamps over the top edge, and the masts it stands on
        parts += [bevel(box(n + "_walk", (w + 1.2, 1.1, 0.12), (0, -0.55, -h / 2 - 0.62), dark), 0.03, 2)] + [tube(f"{n}_rail{k}", [(-w / 2 - 0.5, -1.05, -h / 2 - k), (w / 2 + 0.5, -1.05, -h / 2 - k)], 0.045, F("steel")) for k in (-0.35, 0.1)]
        parts += [tube(f"{n}_rp{k}", [(-w / 2 - 0.5 + (w + 1) * k / 6, -1.05, -h / 2 - 0.6), (-w / 2 - 0.5 + (w + 1) * k / 6, -1.05, -h / 2 + 0.35)], 0.04, F("steel")) for k in range(7)]
        for k in range(m_ := max(3, round(w / 3.4))):
            xk = -w / 2 + w * (k + 0.5) / m_
            parts += [tube(f"{n}_arm{k}", [(xk, 0.3, h / 2 + 0.35), (xk, 0.1, h / 2 + 1.0), (xk, -0.9, h / 2 + 1.15), (xk, -1.5, h / 2 + 0.95)], 0.05, dark), bevel(box(f"{n}_lamp{k}", (1.1, 0.42, 0.2), (xk, -1.6, h / 2 + 0.88), dark), 0.05, 2), box(f"{n}_glow{k}", (0.92, 0.3, 0.03), (xk, -1.6, h / 2 + 0.77), neon("warm", 5))]
        for s in (-1, 1): parts += mast(f"{n}_m{s}", s * w * 0.3, 1.5, -z - 3, h / 2 - 0.5, 0.55, None, dark)
        for o in parts: o.parent = g
        out += [q, *parts]
    # Slim lightboxes fixed to the atrium walls
    for k, (i, side, x, c) in enumerate([(0, "W", 7, "red"), (1, "N", -9, "blue"), (1, "S", 6, "yellow"), (2, "E", -6, "red"), (2, "N", 8, "blue"), (3, "N", -8, "yellow"), (3, "E", 5, "blue"), (4, "W", -4, "red"), (0, "S", -9, "blue")]):
        s, z = half(i), -H * (i + 1)
        q = quad(f"pic_blade{k}", [(-0.55, -1.32, 0), (0.55, -1.32, 0), (0.55, -1.32, 3.9), (-0.55, -1.32, 3.9)], mat("blade_" + c, NEON[c], emit=3))
        uv = q.data.uv_layers.new(name="UVMap")
        for l, cc in zip(q.data.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[l.index].uv = cc
        case = [q, X.frame(f"bladef{k}", 1.1, 3.9, [(0, 0.0), (0, 0.05), (0.03, 0.08), (0.08, 0.08), (0.11, 0.05), (0.11, -0.3)], F("alu"), (0, -1.32, 1.95)), box(f"bladeb{k}", (1.24, 0.24, 4.05), (0, -1.16, 1.95), F("black"))] + [box(f"bladek{k}{e}", (0.12, 1.1, 0.12), (0, -0.5, 1.95 + e * 1.4), dark) for e in (-1, 1)]
        for o in case:
            o.data.transform(o.matrix_basis); o.matrix_basis.identity(); out.append(place(o, side, s, z + 1.2)); a = ANG[side]; o.location.x += math.cos(a) * x; o.location.y += math.sin(a) * x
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
    light("AREA", (0, -6, 26), 1500, "#8fb9d8", 26, (0, 2, -8), "skyfill")
    light("AREA", (0, 0, -H * LEVELS + 0.6), 260, "#3f9fd0", 10, (0, 0, 0), "floorglow")
    for i in range(LEVELS):
        s, z = half(i), -H * (i + 1)
        for side in "NESW":  # light grazing down the walls from under each slab
            a = ANG[side]; d, r = Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0))
            if SIDES[i] == side:
                light("AREA", d * (s - 3.2) + Vector((0, 0, z + 5.9)), 90, "#e9f2f8", 11, d * (s - 1) + Vector((0, 0, z + 3)), "shellwash", 0.4)
            else: light("AREA", d * (s - 0.62) + Vector((0, 0, z + H - 0.7)), 1100, "#a9cde6", 2 * s - 3, d * (s - 0.3) + Vector((0, 0, z)), "wash", 0.08)
    for i, side, c in ((0, "W", "red"), (1, "S", "yellow"), (2, "E", "red"), (3, "N", "yellow")):
        s, z, a = half(i), -H * (i + 1), ANG[side]
        light("POINT", (-math.sin(a) * (s - 2.6), math.cos(a) * (s - 2.6), z + 3.2), 60, NEON[c], 0.6, None, "neon")
    light("AREA", (4, S0 - 12, 17), 1500, "#a8c6dc", 14, (0, S0 + 9, 4), "crown")
    light("AREA", (-1.6, S0 + 11, 20), 1700, "#4fb2ff", 13, (0, S0 + 2, 6), "ring")
