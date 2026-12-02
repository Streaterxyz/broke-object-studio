"""Catalogue stills for the ED 01 Shopify listing.

blender -b --python design/lighter/product/render_products.py [-- shot ...] [--samples N]
Writes transparent passes to product/passes/; composite.py lays them on the shop backdrop.
"""
import bpy, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PASSES = os.path.join(HERE, 'passes')
os.makedirs(PASSES, exist_ok=True)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
samples = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 160
wanted = [a for a in argv if not a.startswith('--') and not a.isdigit()]

bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, '../ed01-lighter.blend'))
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = samples
s.cycles.use_denoising = True
try:
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices:
        d.use = d.type == 'METAL'
    s.cycles.device = 'GPU'
except Exception:
    pass
s.render.resolution_x = s.render.resolution_y = 1620
s.render.film_transparent = True
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGBA'
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'

# Pale seamless studio: the world is what the metal reflects, so it stays light and soft.
bg = s.world.node_tree.nodes['Background']
bg.inputs[0].default_value = (.62, .62, .63, 1)
bg.inputs[1].default_value = .55

def aim(o, t):
    o.rotation_euler = (Vector(t) - o.location).to_track_quat('-Z', 'Y').to_euler()

for name in ['Tall left softbox', 'Right strip reflection', 'Rim', 'Front fill']:
    bpy.data.objects[name].hide_render = True

def area(name, pos, energy, size, size_y=None, target=(0, 0, 0)):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy = energy
    d.shape = 'RECTANGLE'
    d.size = size
    d.size_y = size_y or size
    o = bpy.data.objects.new(name, d)
    s.collection.objects.link(o)
    o.location = pos
    aim(o, target)
    return o

area('Key softbox', (-3.2, -3.6, 2.6), 520, 2.6, 4.2)
area('Top bounce', (0, -.6, 4.2), 220, 3.5, 2.5)
accents = [area('Strip right', (3.0, -1.6, .6), 260, .5, 4.0), area('Back rim', (.6, 3.0, 2.4), 300, 2.0, 1.0)]
model_coll = bpy.data.collections['ED01 — export assembly']

def render_pair(path):
    """Product alone, then a key-light-only floor shadow with the product invisible to camera."""
    # The floor stays in reflections and bounce light, just not in frame.
    ground.is_shadow_catcher = False
    ground.visible_camera = False
    s.render.filepath = path + '.png'
    bpy.ops.render.render(write_still=True)
    ground.is_shadow_catcher = True
    ground.visible_camera = True
    for a in accents + flags:
        a.hide_render = True
    meshes = [o for o in model_coll.all_objects if o.type == 'MESH']
    for o in meshes:
        o.visible_camera = False
        o.visible_glossy = False
    keep = s.cycles.samples
    s.cycles.samples = 64
    s.render.filepath = path + '.shadow.png'
    bpy.ops.render.render(write_still=True)
    s.cycles.samples = keep
    for o in meshes:
        o.visible_camera = True
        o.visible_glossy = True
    for a in accents + flags:
        a.hide_render = False

ground = bpy.data.objects['Studio ground']
ground.is_shadow_catcher = True
ground.location.z = -.862

cam = s.camera
cam.data.type = 'PERSP'
cam.data.lens = 105
cam.data.sensor_width = 36

# Black flags off-camera give the polished faces something dark to mirror, as in a real product studio.
flag_mat = bpy.data.materials.new('Flag black')
flag_mat.use_nodes = True
flag_mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
flag_mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
flags = []
for name, pos, size in [('Flag left', (-3.6, -2.2, .4), (2.2, 5)), ('Flag right', (3.4, -3.6, .2), (1.6, 5)), ('Flag rear', (0, 4, .5), (6, 4))]:
    bpy.ops.mesh.primitive_plane_add(size=1, location=pos)
    fl = bpy.context.object
    fl.name = name
    fl.scale = (*size, 1)
    aim(fl, (0, 0, 0))
    fl.rotation_euler.rotate_axis('X', math.pi)
    fl.data.materials.append(flag_mat)
    fl.visible_camera = False
    fl.visible_shadow = False
    fl.visible_diffuse = False
    fl.visible_transmission = False
    fl.visible_volume_scatter = False
    flags.append(fl)

mats = {n: bpy.data.materials[n] for n in ['FinishBrushed', 'FinishPolished', 'FinishKnurl', 'Engraving']}

def add_rough_scale(m):
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    if not b.inputs['Roughness'].is_linked:
        return
    src = b.inputs['Roughness'].links[0].from_socket
    mul = nt.nodes.new('ShaderNodeMath')
    mul.name = 'Roughness scale'
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 1
    nt.links.new(src, mul.inputs[0])
    nt.links.new(mul.outputs[0], b.inputs['Roughness'])
add_rough_scale(mats['FinishBrushed'])

FINISH = {
    'brass': dict(body=(.80, .58, .27), knurl=(.80, .58, .27), rough=-.04, scale=.85, ink=(.03, .022, .012), ink_rough=.5),
    'onyx':  dict(body=(.014, .016, .02), knurl=(.16, .165, .175), rough=-.08, scale=.75, ink=(.74, .75, .77), ink_rough=.65),
    'steel': dict(body=(.60, .62, .65), knurl=(.66, .68, .71), rough=-.12, scale=.45, ink=(.88, .89, .9), ink_rough=.75),
}
BASE_ROUGH = {n: m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value for n, m in mats.items()}

def paint(cw, material_map=None):
    f = FINISH[cw]
    m = material_map or mats
    for n in ['FinishBrushed', 'FinishPolished']:
        nt = m[n].node_tree
        b = nt.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*f['body'], 1)
        if 'Roughness scale' in nt.nodes:
            nt.nodes['Roughness scale'].inputs[1].default_value = f['scale']
        elif not b.inputs['Roughness'].is_linked:
            b.inputs['Roughness'].default_value = max(.05, BASE_ROUGH[n] + f['rough'])
    k = m['FinishKnurl'].node_tree.nodes['Principled BSDF']
    k.inputs['Base Color'].default_value = (*f['knurl'], 1)
    k.inputs['Roughness'].default_value = max(.05, BASE_ROUGH['FinishKnurl'] + f['rough'])
    e = m['Engraving'].node_tree.nodes['Principled BSDF']
    e.inputs['Base Color'].default_value = (*f['ink'], 1)
    e.inputs['Roughness'].default_value = f['ink_rough']
    e.inputs['Metallic'].default_value = .2

root = bpy.data.objects['ED01']
pivot = bpy.data.objects['LidPivot']

def shoot(name, cam_pos, target, lens=105, lid=0.0, rot=0.0):
    if wanted and name not in wanted:
        return
    pivot.rotation_euler.y = lid
    root.rotation_euler.z = rot
    cam.location = cam_pos
    cam.data.lens = lens
    aim(cam, target)
    render_pair(os.path.join(PASSES, name))
    print('rendered', name)

for cw in ['brass', 'onyx', 'steel']:
    paint(cw)
    shoot(f'{cw}-01-hero', (2.6, -8.6, 1.5), (0, 0, -.02), 120, rot=math.radians(-8))
    shoot(f'{cw}-02-front', (0, -9.4, .05), (0, 0, -.02), 115)
    shoot(f'{cw}-03-open', (2.4, -8.4, 2.1), (-.12, 0, .2), 100, lid=-1.78, rot=math.radians(-10))
    # Same camera as 03-open with the lid shut: the home page crossfades the pair.
    shoot(f'{cw}-03-closed', (2.4, -8.4, 2.1), (-.12, 0, .2), 100, rot=math.radians(-10))
    shoot(f'{cw}-04-detail', (1.1, -3.4, .15), (.06, 0, -.40), 105, rot=math.radians(-14))

# Trio: duplicate the assembly twice with their own material copies.
if not wanted or 'trio' in wanted:
    root.rotation_euler.z = 0
    pivot.rotation_euler.y = 0
    paint('onyx')
    def hierarchy(o):
        out = [o]
        for c in o.children:
            out += hierarchy(c)
        return out
    for cw, x in [('brass', -1.18), ('steel', 1.18)]:
        copies = {n: m.copy() for n, m in mats.items()}
        paint(cw, copies)
        mapping = {}
        for o in hierarchy(root):
            c = o.copy()
            if o.data:
                c.data = o.data.copy()
                for slot in c.material_slots:
                    if slot.material and slot.material.name in copies:
                        slot.material = copies[slot.material.name]
            for coll in o.users_collection:
                coll.objects.link(c)
            mapping[o] = c
        for o, c in mapping.items():
            if o.parent in mapping:
                c.parent = mapping[o.parent]
        mapping[root].location.x = x
    cam.data.lens = 105
    cam.location = (0, -11.5, 1.6)
    aim(cam, (0, 0, -.06))
    render_pair(os.path.join(PASSES, 'trio'))
    print('rendered trio')
