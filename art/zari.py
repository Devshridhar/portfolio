# Zari, the guide: a small porcelain robot in East Vest's own Nehru vest, riding a hover disc. Also the build crew and the data cores.
# Every moving part is its own object with its origin at the joint, so the site can pose it in code.
# Usage: blender -b --factory-startup -P zari.py -- <out.glb | out.png> [front|back|bot|core]
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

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


# The vest's body for Zari's round frame: height, half width, half depth, in the vest's own units (props.vest)
K = 0.385
BODY = [(0.0, 0.55, 0.54), (0.13, 0.66, 0.65), (0.42, 0.70, 0.69), (0.72, 0.655, 0.64), (0.93, 0.565, 0.55), (1.08, 0.475, 0.45), (1.17, 0.405, 0.375), (1.235, 0.33, 0.30), (1.285, 0.26, 0.245), (1.34, 0.225, 0.22), (1.46, 0.215, 0.21)]


def build(face=True):
    import finish as X, props as P
    F, pbr, auto = X.F, X.pbr, X.auto
    white = pbr("z_shell", None, "#eef1ee", 1, 0.24, 0.1, bump=0.012, dirt=0.4, edge=0.006); dark = pbr("z_graphite", None, "#171c20", 1, 0.45, 0.18, bump=0.03, dirt=0.35, wear=0.35, wear_col="#5f6a72", edge=0.004)
    rubber = pbr("z_rubber", None, "#0e1113", 1, 0.78, 0.15, bump=0.12, dirt=0.4); brass, alu = F("brass"), F("alu")
    seam = F("blackrubber"); glow = mat("glow", "#7fd6ff", 0.4, emit=6); glass = mat("visor", "#05090c", 0.06, coat=1.0); hazard = pbr("z_yellow", None, "#f2c614", 1, 0.4, 0.12, bump=0.02, dirt=0.4, wear=0.3, wear_col="#6b5a1c", edge=0.004)
    T = lambda n, prof, m, par, loc=(0, 0, 0), seg=40, deg=38: auto(lathe(n, prof, m, seg, loc, par), deg)
    bellow = lambda n, r, z0, z1, k, par, sq=0.82: T(n, [(0, z0)] + [(r * (1 if i % 2 else sq), z0 + (z1 - z0) * i / (2 * k)) for i in range(2 * k + 1)] + [(0, z1)], rubber, par, seg=28, deg=20)
    def bolt(n, loc, par, rot=(0, 0, 0), r=0.011):
        o = T(n, [(0, 0), (r, 0), (r, 0.003), (r * 0.8, 0.0052), (r * 0.42, 0.0052), (r * 0.4, 0.002), (0, 0.002)], alu, par, loc, 14, 30); o.rotation_euler = rot
    def loop(n, dims, m, par, loc, p, at, r=0.0032, axis=1):
        """A panel seam: the outline of a rounded block cut at one height, laid on its surface."""
        a, b, c = dims; e = 2 / p; k = (1 - abs(at / dims[axis]) ** p) ** (1 / p); pts = []
        for i in range(96):
            t = math.tau * i / 96; q = lambda f: math.copysign(abs(f) ** e, f)
            pts.append((a * k * q(math.cos(t)), at, c * k * q(math.sin(t))) if axis == 1 else (a * k * q(math.cos(t)), b * k * q(math.sin(t)), at))
        return tube(n, pts, r, m, par, loc, True, 4)

    root = empty("zari"); body = empty("body", (0, 0, 0.574), root)

    # Torso and vest
    N = 56; o = X.loft("torso", [[tuple(P.torso(math.tau * i / N, 1.30 * k / 30, 0, BODY)) for i in range(N)] for k in range(31)], white); o.parent = body; o.scale = (K,) * 3; o.location.z = -0.115
    def put(*os):
        for o in os: o.parent = body; o.scale = (K,) * 3; o.location = Vector(o.location) * K + Vector((0, 0, -0.115))
    P.vest(put, BODY, wide=0.50, fine=0.7, thread=2.2)
    T("hip", [(0, -0.165), (0.12, -0.16), (0.165, -0.135), (0.185, -0.1), (0.17, -0.07), (0, -0.07)], dark, body); T("hipring", ringprof(0.183, 0.006, -0.1), brass, body)
    bellow("neck", 0.078, 0.36, 0.475, 5, body)

    # Head
    head = empty("head", (0, 0, 0.45), body); a, b, c, p = 0.40, 0.33, 0.31, 3.4; zc = 0.29; H = (0, 0, zc)
    blobcube("skull", (a, b, c), white, p, 24, H, head)
    loop("seamhead", (a, b, c), seam, head, H, p, 0.045); loop("seamhead2", (a, b, c), seam, head, H, p, 0.215)
    for s in (-1, 1):
        for z in (-0.17, 0.17): bolt(f"boltb{s}{z}", (s * 0.2, 0.322, zc + z), head, (-math.pi / 2, 0, 0), 0.013)
    for k in range(5): box(f"vent{k}", (0.17, 0.012, 0.011), (0, 0.327, zc - 0.06 + k * 0.03), dark, 0.004, head)
    va, vb, vc, vp, vy = 0.315, 0.10, 0.205, 4.0, -0.262
    blobcube("bezel", (va + 0.02, vb - 0.012, vc + 0.02), rubber, vp, 20, (0, vy + 0.004, zc - 0.005), head)
    blobcube("visor_m", (va, vb, vc), glass, vp, 20, (0, vy, zc - 0.005), head)
    n, v, f = 16, [], []  # the face is drawn on this patch at runtime
    for i in range(n + 1):
        for j in range(n + 1):
            x, z = (i / n - 0.5) * 2 * va * 0.86, (j / n - 0.5) * 2 * vc * 0.86
            v.append((x, -vb * max(0, 1 - abs(x / va) ** vp - abs(z / vc) ** vp) ** (1 / vp) - 0.004, z))
    for i in range(n):
        for j in range(n): q = i * (n + 1) + j; f.append((q, q + n + 1, q + n + 2, q + 1))
    fo = obj("face", v, f, mat("face", "#7fd6ff", 0.4, alpha=0.999), True, head, (0, vy, zc - 0.005)); uv = fo.data.uv_layers.new(name="UVMap")
    for poly in fo.data.polygons:
        for li in poly.loop_indices: k = fo.data.loops[li].vertex_index; uv.data[li].uv = ((k // (n + 1)) / n, (k % (n + 1)) / n)
    if face:  # stand-in eyes and mouth for still renders
        fo.hide_render = True
        for s in (-1, 1): blobcube(f"eye{s}", (0.034, 0.008, 0.062), glow, 2.4, 8, (s * 0.115, vy - 0.108, zc + 0.03), head)
        tube("smile", [(0.075 * math.cos(t), vy - 0.107, zc - 0.055 + 0.045 * math.sin(t)) for t in [math.pi + math.pi * i / 12 for i in range(13)]], 0.011, glow, head)
    for s in (-1, 1):  # ears: rubber seat, white cup, brass ring, lit ring, speaker holes
        L = (s * 0.375, 0, zc); R = (0, s * math.pi / 2, 0)
        es = [T(f"earseat{s}", [(0, 0), (0.128, 0), (0.132, 0.012), (0.126, 0.026), (0, 0.026)], rubber, head, L), T(f"ear{s}", [(0, 0.02), (0.116, 0.02), (0.12, 0.034), (0.112, 0.058), (0.094, 0.066), (0.09, 0.056), (0, 0.056)], white, head, L),
              T(f"earglow{s}", ringprof(0.081, 0.0085, 0.06), glow, head, L), T(f"earcap{s}", [(0, 0.05), (0.066, 0.05), (0.068, 0.066), (0.06, 0.074), (0.02, 0.078), (0, 0.078)], dark, head, L), T(f"earring{s}", ringprof(0.066, 0.004, 0.069), brass, head, L)]
        for o in es: o.rotation_euler = R
        for k in range(6): bolt(f"earhole{s}{k}", (s * 0.4505, 0.036 * math.cos(k * math.tau / 6), zc + 0.036 * math.sin(k * math.tau / 6)), head, R, 0.006)
    T("lampcup", [(0, 0.29), (0.05, 0.293), (0.052, 0.306), (0.024, 0.318), (0.016, 0.335), (0.034, 0.348), (0.036, 0.356), (0, 0.352)], brass, head, H, 28)
    T("lamp", smoothprof([(0, 0), (0.034, 0.012), (0.045, 0.045), (0.028, 0.095), (0, 0.145)], 5), glow, head, (0, 0, zc + 0.342), 20)

    # Arms and legs. L is screen-left.
    for s, side in ((-1, "L"), (1, "R")):
        arm = empty(f"arm{side}", (s * 0.245, 0, 0.275), body)
        blobcube(f"shoulder{side}", (0.07, 0.07, 0.07), dark, 2, 12, parent=arm); T(f"cap{side}", smoothprof([(0.052, -0.052), (0.078, -0.03), (0.083, 0.005), (0.066, 0.05), (0.03, 0.076), (0, 0.082)], 4), white, arm, seg=32)
        bellow(f"armb{side}", 0.047, -0.085, -0.04, 3, arm); T(f"upper{side}", smoothprof([(0, -0.182), (0.04, -0.18), (0.05, -0.165), (0.053, -0.12), (0.048, -0.082), (0, -0.08)], 4), white, arm, seg=28); T(f"armr{side}", ringprof(0.051, 0.0042, -0.096), brass, arm, seg=28)
        fore = empty(f"fore{side}", (0, 0, -0.21), arm)
        bellow(f"elbow{side}", 0.045, -0.035, 0.034, 4, fore); T(f"lower{side}", smoothprof([(0, -0.166), (0.058, -0.165), (0.069, -0.155), (0.067, -0.12), (0.055, -0.06), (0.044, -0.03), (0, -0.026)], 4), white, fore, seg=32)
        T(f"lseam{side}", ringprof(0.0655, 0.003, -0.108), seam, fore, seg=32); T(f"cuff{side}", ringprof(0.066, 0.0062, -0.153), brass, fore, seg=32); bolt(f"fbolt{side}", (0, -0.0585, -0.078), fore, (math.pi / 2, 0, 0), 0.0085)
        hand = empty(f"hand{side}", (0, 0, -0.18), fore); bellow(f"wrist{side}", 0.036, -0.012, 0.018, 2, hand)
        blobcube(f"palm{side}", (0.052, 0.034, 0.045), dark, 3.2, 12, (0, 0, -0.045), hand); blobcube(f"back{side}", (0.041, 0.012, 0.034), white, 3, 10, (0, 0.03, -0.045), hand)
        def finger(nm, at, l, bend, splay, r=0.0155):
            q = at; d = 0.0
            for i in range(2):
                d += bend; vec = Vector((math.sin(splay), -math.sin(d) * math.cos(splay), -math.cos(d) * math.cos(splay)))
                o = auto(lathe(f"{nm}{i}", capsule(r - i * 0.0012, l + r), dark if i == 0 else white, 14, tuple(q), hand), 60); o.rotation_euler = Vector((0, 0, 1)).rotation_difference(vec).to_euler(); q = q + vec * l * 0.93
        for k in range(3): finger(f"finger{side}{k}", Vector(((k - 1) * 0.034, 0, -0.078)), 0.031, 0.2 + 0.05 * k, (k - 1) * 0.09)
        finger(f"thumb{side}", Vector((-s * 0.047, -0.012, -0.03)), 0.031, 0.3, -s * 0.85, 0.017)
        arm.rotation_euler[1] = -s * 0.28
        leg = empty(f"leg{side}", (s * 0.105, 0, -0.10), body)
        bellow(f"thigh{side}", 0.062, -0.17, -0.02, 6, leg)
        shin = empty(f"shin{side}", (0, 0, -0.18), leg)
        T(f"calf{side}", smoothprof([(0, -0.212), (0.084, -0.21), (0.094, -0.195), (0.092, -0.16), (0.078, -0.09), (0.063, -0.03), (0.054, -0.006), (0, 0.0)], 4), white, shin, seg=36); T(f"kcuff{side}", ringprof(0.0575, 0.0055, -0.012), brass, shin, seg=32); T(f"cseam{side}", ringprof(0.0885, 0.003, -0.135), seam, shin, seg=36)
        bolt(f"cbolt{side}", (s * 0.074, 0, -0.075), shin, (0, s * math.pi / 2, 0), 0.0095)
        D = (0.098, 0.145, 0.06); L = (0, -0.045, -0.236); blobcube(f"foot{side}", D, white, 2.8, 16, L, shin); loop(f"fseam{side}", D, seam, shin, L, 2.8, -0.052)
        blobcube(f"sole{side}", (0.106, 0.154, 0.021), rubber, 3.4, 14, (0, -0.045, -0.288), shin); blobcube(f"stripe{side}", (0.1045, 0.1525, 0.008), hazard, 3.4, 14, (0, -0.045, -0.266), shin)

    # Hover disc: a bevelled deck with a grip pad, brass rim, stepped housing with vents and a lit nozzle
    disc = empty("disc", (0, 0, 0), root); E8 = lambda n, prof, m, w=0.006, seg=8: auto(bevel(lathe(n, prof, m, seg, parent=disc, smooth=False), w, 2) if w else lathe(n, prof, m, seg, parent=disc, smooth=False), 30)
    E8("deck", [(0, -0.022), (0.405, -0.022), (0.412, -0.03), (0.452, -0.03), (0.482, -0.05), (0.482, -0.088), (0.45, -0.108), (0, -0.108)], dark)
    for k in range(5): E8(f"grip{k}", [(0.10 + k * 0.062, -0.022), (0.105 + k * 0.062, -0.0135), (0.137 + k * 0.062, -0.0135), (0.142 + k * 0.062, -0.022)], rubber, 0)
    E8("hub", [(0, -0.013), (0.07, -0.013), (0.076, -0.022), (0, -0.022)], alu, 0, 24)
    E8("rim", [(0.4805, -0.055), (0.492, -0.058), (0.492, -0.08), (0.4805, -0.083)], brass, 0); E8("edge", [(0.425, -0.0295), (0.433, -0.0265), (0.441, -0.0265), (0.447, -0.0295)], glow, 0)
    for i, (r0, r1, z0, z1) in enumerate(((0.40, 0.375, -0.108, -0.155), (0.31, 0.29, -0.165, -0.205), (0.205, 0.19, -0.215, -0.25))):
        E8(f"tier{i}", [(0, z0), (r0, z0), (r1, z1), (0, z1)], white, 0.008); E8(f"gap{i}", [(0, z1), (r1 - 0.05, z1), (r1 - 0.05, z1 - 0.012), (0, z1 - 0.012)], dark, 0)
    for k in range(32):
        t = math.tau * (k + 0.5) / 32; o = box(f"fin{k}", (0.006, 0.05, 0.03), (0.334 * math.cos(t), 0.334 * math.sin(t), -0.16), dark, 0, disc); o.rotation_euler.z = t + math.pi / 2
    for k in range(8): t = math.tau * k / 8; bolt(f"dbolt{k}", (0.452 * math.cos(t), 0.452 * math.sin(t), -0.034), disc, (0, 0, 0), 0.009)
    E8("jetring", [(0, -0.262), (0.125, -0.262), (0.135, -0.275), (0.115, -0.285), (0.1, -0.272), (0, -0.272)], brass, 0, 32); E8("jet", [(0, -0.272), (0.1, -0.272), (0.085, -0.28), (0, -0.28)], glow, 0, 32)
    return root


def crew():
    """One of the build bots: a shell with a visor, hard hat with a lamp, two grippers and a thruster. One solid part, one lit part."""
    import finish as X
    F, pbr, auto = X.F, X.pbr, X.auto; g = empty("bot"); B = lib_mats()
    blobcube("b_head", (0.40, 0.33, 0.29), B["z_shell"], 3.4, 10, (0, 0, 0.05), g); blobcube("b_bez", (0.32, 0.075, 0.185), B["z_rubber"], 4, 8, (0, -0.268, 0.03), g); blobcube("b_vis", (0.295, 0.08, 0.16), B["z_graphite"], 4, 8, (0, -0.275, 0.03), g)
    auto(lathe("b_hat", smoothprof([(0.5, 0.235), (0.505, 0.255), (0.42, 0.275), (0.405, 0.36), (0.33, 0.47), (0.17, 0.535), (0, 0.55)], 2), B["z_yellow"], 24, parent=g), 40)
    for k in (-1, 0, 1): tube(f"b_ridge{k}", [(k * 0.12, -0.40 * math.cos(t) * (1 - abs(k) * 0.05), 0.275 + 0.29 * math.sin(t) - abs(k) * 0.012) for t in [math.pi * i / 10 for i in range(11)]], 0.022, B["z_yellow"], g, res=4)
    auto(lathe("b_lampb", [(0, 0), (0.075, 0), (0.08, 0.03), (0.06, 0.06), (0, 0.06)], F("alu"), 14, (0, -0.4, 0.33), g), 30).rotation_euler.x = math.pi / 2
    for s in (-1, 1): e = auto(lathe(f"b_ear{s}", [(0, 0), (0.11, 0), (0.115, 0.03), (0.08, 0.055), (0, 0.055)], B["z_graphite"], 14, (s * 0.385, 0, 0.03), g), 30); e.rotation_euler.y = s * math.pi / 2
    auto(lathe("b_neck", [(0.12, -0.27), (0.1, -0.24), (0.12, -0.21)], B["z_rubber"], 14, parent=g), 30)
    auto(lathe("b_body", smoothprof([(0, -0.56), (0.12, -0.55), (0.2, -0.49), (0.235, -0.38), (0.2, -0.28), (0.1, -0.25), (0, -0.25)], 2), B["z_shell"], 20, parent=g), 40); lathe("b_belt", ringprof(0.222, 0.014, -0.44, 6), F("brass"), 20, parent=g)
    auto(lathe("b_jetb", [(0, -0.6), (0.085, -0.62), (0.1, -0.59), (0.09, -0.54), (0, -0.54)], B["z_graphite"], 14, parent=g), 30)
    for s in (-1, 1):
        blobcube(f"b_sh{s}", (0.075, 0.075, 0.075), B["z_graphite"], 2, 6, (s * 0.25, 0, -0.33), g)
        tube(f"b_arm{s}", [(s * 0.26, 0, -0.34), (s * 0.36, -0.05, -0.46), (s * 0.36, -0.16, -0.6)], 0.04, B["z_rubber"], g, res=4); tube(f"b_fore{s}", [(s * 0.36, -0.1, -0.53), (s * 0.355, -0.19, -0.64)], 0.062, B["z_shell"], g, res=4)
        for k in (-1, 1): tube(f"b_grip{s}{k}", [(s * 0.355, -0.19, -0.64), (s * 0.355 + k * 0.055, -0.22, -0.7), (s * 0.355 + k * 0.03, -0.25, -0.77)], 0.02, B["z_graphite"], g, res=4)
    L = empty("botlit"); m = mat("botglow", "#ffffff", emit=4)
    for s in (-1, 1): blobcube(f"bl_eye{s}", (0.045, 0.012, 0.075), m, 2.4, 5, (s * 0.125, -0.35, 0.04), L)
    lathe("bl_jet", [(0, -0.605), (0.07, -0.612), (0.02, -0.72), (0, -0.75)], m, 10, parent=L); o = lathe("bl_lamp", [(0, 0.061), (0.052, 0.061), (0, 0.075)], m, 12, (0, -0.4, 0.33), L); o.rotation_euler.x = math.pi / 2


def data_core():
    """The collectible: a hexagonal cartridge, one hidden on every floor."""
    import finish as X
    F, auto = X.F, X.auto; g = empty("core"); B = lib_mats(); m = mat("coreglow", "#ffe11a", emit=6); six = lambda n, prof, mm, w=0.0: auto(bevel(lathe(n, prof, mm, 6, parent=g, smooth=False), w, 2) if w else lathe(n, prof, mm, 6, parent=g, smooth=False), 30)
    for s in (-1, 1):
        six(f"core_cap{s}", [(0, s * 0.055), (0.3, s * 0.055), (0.35, s * 0.075), (0.35, s * 0.105), (0.3, s * 0.13), (0.2, s * 0.13), (0.185, s * 0.115), (0, s * 0.115)][::s], B["z_graphite"], 0.006)
        six(f"core_ring{s}", [(0.2, s * 0.131), (0.215, s * 0.137), (0.235, s * 0.137), (0.25, s * 0.131)][::s], F("brass")); six(f"core_eye{s}", [(0, s * 0.121), (0.17, s * 0.121), (0.18, s * 0.116)][::s], m)
        for k in range(6): t = math.tau * (k + 0.5) / 6; auto(lathe(f"core_b{s}{k}", [(0, s * 0.1), (0.016, s * 0.1), (0.016, s * 0.137), (0, s * 0.139)][::s], F("alu"), 10, (0.275 * math.cos(t), 0.275 * math.sin(t), 0), g), 30)
    six("core_mid", [(0, -0.055), (0.31, -0.055), (0.31, 0.055), (0, 0.055)], m)
    for k in range(6): t = math.tau * k / 6; tube(f"core_post{k}", [(0.33 * math.cos(t), 0.33 * math.sin(t), -0.08), (0.33 * math.cos(t), 0.33 * math.sin(t), 0.08)], 0.018, F("brass"), g, res=4)


def lib_mats():
    import lib; return lib._mats


LIT = {"glow", "face", "visor", "botglow", "coreglow", "z_seam"}


def flatten():
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.modifiers: me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me


def merge():
    """One mesh per joint for the finished parts, plus one per lit material, so the browser draws few objects."""
    groups = {}
    for o in bpy.data.objects:
        if o.type == "MESH": groups.setdefault((o.parent.name, n if (n := o.data.materials[0].name) in LIT - {"z_seam"} else "skin"), []).append(o)
    out = []
    for (p, m), objs in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: o.data.transform(o.matrix_basis); o.matrix_basis.identity(); o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        if len(objs) > 1: bpy.ops.object.join()
        objs[0].name = f"{p}_{m}"
        if m == "skin": out.append(objs[0])
    return out


def bake_skin(objs, folder, size=2048):
    """Bakes colour, occlusion, roughness, metal and surface detail of every finished part into one shared set of textures."""
    import numpy as np
    sc = bpy.context.scene; gpu(sc, 32); sc.render.bake.margin = 6
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UVMap")
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.0, area_weight=0.6)
    bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=2.0 / size); bpy.ops.object.mode_set(mode="OBJECT")
    mats = {m for o in objs for m in o.data.materials}; saved = {}
    im = bpy.data.images.new("skin", size, size, float_buffer=True); im.colorspace_settings.name = "Non-Color"
    for m in mats:
        N = m.node_tree.nodes; t = N.new("ShaderNodeTexImage"); t.image = im; e = N.new("ShaderNodeEmission"); saved[m.name] = e
        N.active = t
        for q in N: q.select = q == t
    def wire(sock):  # show one input of the material as plain light
        for m in mats:
            nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); e = saved[m.name]
            if sock is None: nt.links.new(b.outputs[0], o.inputs[0]); continue
            i, c = b.inputs[sock], e.inputs[0]
            for l in list(c.links): nt.links.remove(l)
            if i.links: nt.links.new(i.links[0].from_socket, c)
            else: c.default_value = tuple(i.default_value) if sock == "Base Color" else (i.default_value,) * 3 + (1,)
            nt.links.new(e.outputs[0], o.inputs[0])
    def run(kind):
        bpy.ops.object.bake(type=kind, use_clear=True); px = np.empty(size * size * 4, "f4"); im.pixels.foreach_get(px); return px.reshape(size, size, 4)[..., :3].copy()
    wire("Base Color"); col = run("EMIT"); wire("Roughness"); rgh = run("EMIT")[..., 0]; wire("Metallic"); met = run("EMIT")[..., 0]; wire(None); nor = run("NORMAL"); sc.cycles.samples = 96; ao = run("AO")[..., 0]
    if not col.any() or not ao.any(): sys.exit("BLACK skin")
    col = col * (0.55 + 0.45 * ao[..., None]); srgb = np.where(col <= .0031308, col * 12.92, 1.055 * np.clip(col, 0, 1) ** (1 / 2.4) - .055)
    print("STATS skin", "colour", srgb.mean((0, 1)), "ao", ao[ao > 0].mean(), "rough", rgh.mean())
    files = {}
    for n, a in (("col", srgb), ("orm", np.dstack([ao, rgh, met])), ("nor", nor)):
        q = bpy.data.images.new("skin_" + n, size, size); q.colorspace_settings.name = "sRGB" if n == "col" else "Non-Color"
        q.pixels.foreach_set(np.dstack([a.clip(0, 1), np.ones((size, size))]).astype("f4").ravel()); q.filepath_raw = files[n] = os.path.join(folder, f"skin_{n}.png"); q.file_format = "PNG"; q.save(); q.pack()
    m = bpy.data.materials.new("skin"); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = lambda n: [t := nt.nodes.new("ShaderNodeTexImage"), setattr(t, "image", bpy.data.images["skin_" + n])][0]
    nt.links.new(tx("col").outputs[0], b.inputs["Base Color"]); sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tx("orm").outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[1], b.inputs["Roughness"]); nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tx("nor").outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    for o in objs:
        for q in ("opos", "ornd"):
            if q in o.data.attributes: o.data.attributes.remove(o.data.attributes[q])
        o.data.materials.clear(); o.data.materials.append(m)
        for p in o.data.polygons: p.material_index = 0


if __name__ == "__main__":
    out, view = (sys.argv[sys.argv.index("--") + 1:] + ["front"])[:2]
    reset(); import finish as X
    glb = out.endswith(".glb"); build(face=not glb)
    if glb or view in ("bot", "core"): crew(); data_core()
    bpy.context.view_layer.update(); flatten(); X.stamp([o for o in bpy.data.objects if o.type == "MESH"])
    if glb:
        for n, d in (("bot", 6), ("botlit", 6), ("core", 10)): bpy.data.objects[n].location.x = d  # out of each other's shade while baking
        bpy.context.view_layer.update(); bake_skin(merge(), os.path.dirname(os.path.abspath(out)))
        for n in ("bot", "botlit", "core"): bpy.data.objects[n].location.x = 0
        print("FACES", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
        bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True, export_animations=False, export_tangents=False); sys.exit()
    objs = bpy.data.objects
    if view in ("bot", "core"):
        for o in objs:
            r = o
            while r.parent: r = r.parent
            if o.type == "MESH" and r.name not in ((("bot", "botlit") if view == "bot" else ("core",))): o.hide_render = True
        if view == "core": objs["core"].rotation_euler = (1.0, 0.2, 0.3)
    objs["armR"].rotation_euler = (0, -2.0, 0); objs["foreR"].rotation_euler = (0, -0.75, 0); objs["head"].rotation_euler = (0.05, 0.09, 0.12)
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*lin("#2b3c48"), 1); bg.inputs[1].default_value = 0.35
    y = 1 if view == "back" else -1
    light("AREA", (-3, y * 4, 4), 330, "#fff0dc", 1.6, (0, 0, 0.8)); light("AREA", (3.5, -y * 2.4, 3), 420, "#5fb4ff", 1.4, (0, 0, 0.8)); light("AREA", (2.4, y * 4, 0.6), 60, "#ffffff", 3, (0, 0, 0.8))
    if view == "bot": camera((0.9, -4.2, 0.7), (0, 0, -0.08), 24)
    elif view == "core": camera((0, -3.4, 0.5), (0, 0, 0), 17)
    elif view == "close": camera((0.7, -3.4, 1.35), (0, 0, 0.98), 17)
    else: camera((1.1, y * 4.6, 1.35), (0, 0, 0.72), 27)
    gpu(bpy.context.scene, 24); bpy.context.scene.view_settings.view_transform = "AgX"; render(out, 900, 1000)
