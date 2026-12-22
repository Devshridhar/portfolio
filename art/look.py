# Renders a room as the site's camera sees it, to judge the models before baking.
# Usage: blender -b --factory-startup -P look.py -- <bay 0-4> <out.png> [x,y,z,distance for a close-up; on the roof x,y,z,angle] [samples]
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import world as W, props as P, finish as F
a = sys.argv[sys.argv.index("--") + 1:]
n, out, close, smp = int(a[0]), a[1], a[2] if len(a) > 2 and a[2] != "-" else "", int(a[3]) if len(a) > 3 else 24
reset()
if n == 9:  # the roof, with the real city around it for the reflections
    import skyline as K
    W.rim(); W.signs(); W.lights(); K.night(); None if close else K.mid(); F.F("black")
    F.stamp([o for o in bpy.data.objects if o.type == "MESH"]); camera(Vector((-3, -33, 11.5)), Vector(tuple(map(float, close.split(",")[:3]))) if close else Vector((0, 9, 2.2)), float(close.split(",")[3]) if close else 90)
    gpu(bpy.context.scene, smp); bpy.context.scene.view_settings.view_transform = "AgX"; render(out, 1200, 750); sys.exit()
W.level(n); W.sky(0.8); W.lights()
b = [P.about, P.work, P.skills, P.awards, P.contact][n]()
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for o in list(bpy.data.objects):
    if o.type == "MESH" and o.modifiers:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
F.stamp([o for o in bpy.data.objects if o.type == "MESH"])
P.dress_pics(b)
at = lambda x, y, z: b.root.matrix_world @ Vector((x, y, z))
if close == "side": camera(at(3, -13, 4), at(-17, -8, 3.0), 66); w, h = 960, 700
elif close:
    x, y, z, d = map(float, close.split(","))
    camera(at(x - d * 0.25, y - d, z + d * 0.28), at(x, y, z), 34); w, h = 900, 760
else: camera(at(-1.5, -13.6, 3.3), at(-1.5, 2, 1.6), 60); w, h = 960, 700
gpu(bpy.context.scene, smp); bpy.context.scene.view_settings.view_transform = "AgX"
bpy.context.scene.view_settings.look = next((l.identifier for l in bpy.types.ColorManagedViewSettings.bl_rna.properties["look"].enum_items if "Medium High" in l.identifier), "None")
render(out, w, h)
