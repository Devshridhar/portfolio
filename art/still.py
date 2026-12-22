# Renders the picture for the presenter medal card. Usage: blender -b --factory-startup -P still.py -- <out.png>
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, props
from mathutils import Vector
lib.reset()
b = props.awards()
def world_x(o): return [(o.matrix_world @ Vector(c)) for c in o.bound_box]
bpy.context.view_layer.update()
keep = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("mic") or "presenter" in o.name)]
for o in bpy.data.objects:
    if o.type == "MESH" and o not in keep: o.hide_render = True
pts = [p for o in keep for p in world_x(o)]
c = sum(pts, Vector()) / len(pts)
med = next(o for o in keep if o.name.startswith("star_")); mc = sum(world_x(med), Vector()) / 8
front = (med.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized(); side = Vector((0, 0, 1)).cross(front) # the room faces its own way
at3 = lambda v: aim + side * v[0] - front * v[1] + Vector((0, 0, v[2]))
top = max(p.z for p in pts); aim = Vector((mc.x, mc.y, (mc.z + top) / 2 - 0.1))
# A closer look than the room needs: a real grille on the microphone and a round medal edge
head = next(o for o in keep if o.name.startswith("michead")); hc = sum(world_x(head), Vector()) / 8; head.hide_render = True
for r, wire in ((0.205, True), (0.19, False)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=26, radius=r, location=hc); g = bpy.context.object; g.scale.z = 1.08
    g.data.materials.append(props.M("silver" if wire else "ink")); bpy.ops.object.shade_smooth()
    if wire: g.modifiers.new("w", "WIREFRAME").thickness = 0.011
def light(at, size, power, col):
    d = bpy.data.lights.new("l", "AREA"); d.size, d.energy, d.color = size, power, col
    o = bpy.data.objects.new("l", d); o.location = at3(at); o.rotation_euler = (aim - o.location).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o)
light((-2.5, -3, 2), 1.6, 170, (1, .93, .82)); light((3, -1.5, 1), 1.2, 190, (.18, .55, 1)); light((-2, 2.5, 1.5), 1, 160, (1, .17, .3)); light((0, -3.4, -.6), 2.4, 45, (1, 1, 1))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(cam)
cam.data.lens = 70; cam.location = at3((1.5, -5.4, 0.35)); cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
s = bpy.context.scene; s.camera = cam
w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
next(n for n in w.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.006, .013, .02, 1)
s.render.engine = "CYCLES"; s.cycles.samples = 128; s.cycles.use_denoising = True
p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
for d in p.devices: d.use = True
s.cycles.device = "GPU"; s.render.resolution_x, s.render.resolution_y = 1200, 900; s.render.filepath = sys.argv[-1]
bpy.ops.render.render(write_still=True)
