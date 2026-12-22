# The vest on a clear background, for the East Vest billboard. Usage: blender -b --factory-startup -P poster_vest.py -- <out.png>
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
import props as P, finish as F
reset()
class Tray: 
    def add(self, *o): pass
P.nehru(Tray(), (0, 0, 0), 1.0)
for n in ("formbody", "formcap"): bpy.data.objects[n].hide_render = n == "formcap"
bpy.data.objects["vestform"].rotation_euler.z = 0.3
bpy.context.view_layer.update(); F.stamp([o for o in bpy.data.objects if o.type == "MESH"])
light("AREA", (-2.6, -3, 3), 210, "#fff1dc", 1.2, (0, 0, .8)); light("AREA", (2.6, 0.8, 2), 260, "#ffb45e", 0.8, (0, 0, .8)); light("AREA", (-2.4, 1.6, 1.2), 160, "#69b8ff", 0.8, (0, 0, .8)); light("AREA", (0.5, -4, 0.3), 26, "#ffffff", 2.5, (0, 0, .8))
camera((0, -5, 1.0), (0, 0, 0.73), 21); s = bpy.context.scene; gpu(s, 96); s.render.film_transparent = True; s.render.image_settings.color_mode = "RGBA"; s.view_settings.view_transform = "AgX"
render(sys.argv[-1], 800, 1100)
