#!/usr/bin/env python3
"""Renders the fronts of the buildings of Neon Bay with Blender: real rooms, shops and lights, seen from the front.

Only needed to change them, before make_neon.py. It needs the "bpy" Python package (Blender 5):
python3 source/render_neon_facades.py <folder of the GDevelop-assets repository> <output folder> [names of the pictures]
Lengths are in meters. X goes right, Y goes inside the building and Z goes up. The street is at Y = 0.
"""
import math
import os
import random
import sys
import zlib

import bpy
import bmesh  # Provided by bpy, once loaded.

STORE, OUTPUT = os.path.join(sys.argv[1], 'assets', 'public'), sys.argv[2]
SAMPLES = int(os.environ.get('SAMPLES', 96))
WIDTH, SHOP_HEIGHT, FLOOR, FLOORS = 12, 4.6, 3.3, 4
SIDE_WIDTH = 6


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    materials.clear()
    models.clear()


materials, models = {}, {}


def material(name, color=(0.5, 0.5, 0.5), rough=0.6, metal=0.0, light=None, strength=0.0, texture=None, size=3.0, tint=(1, 1, 1), bump=0.0):
    """A plain, textured (a picture of ambientCG, `size` meters wide) or lighted material."""
    if name in materials:
        return materials[name]
    result = materials[name] = bpy.data.materials.new(name)
    result.use_nodes = True
    nodes, links = result.node_tree.nodes, result.node_tree.links
    shader = nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Metallic'].default_value = metal
    if light:
        shader.inputs['Emission Color'].default_value = (*light, 1)
        shader.inputs['Emission Strength'].default_value = strength
    if texture:
        where, scale, image, mix = (nodes.new(kind) for kind in ('ShaderNodeTexCoord', 'ShaderNodeMapping', 'ShaderNodeTexImage', 'ShaderNodeMix'))
        image.image = bpy.data.images.load(os.path.join(STORE, '3D Cubes', 'AmbientCG', 'ambientcg-%s-color.jpg' % texture), check_existing=True)
        image.projection, image.projection_blend = 'BOX', 0.1
        scale.inputs['Scale'].default_value = (1 / size,) * 3
        mix.data_type, mix.blend_type = 'RGBA', 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        mix.inputs['B'].default_value = (*tint, 1)
        links.new(where.outputs['Object'], scale.inputs['Vector'])
        links.new(scale.outputs['Vector'], image.inputs['Vector'])
        links.new(image.outputs['Color'], mix.inputs['A'])
        links.new(mix.outputs['Result'], shader.inputs['Base Color'])
        if bump:
            relief = nodes.new('ShaderNodeBump')
            relief.inputs['Strength'].default_value = bump
            relief.inputs['Distance'].default_value = 0.02
            links.new(image.outputs['Color'], relief.inputs['Height'])
            links.new(relief.outputs['Normal'], shader.inputs['Normal'])
    return result


def glass():
    """Clear from the front, with a hint of the street reflected."""
    if 'glass' not in materials:
        result = materials['glass'] = bpy.data.materials.new('glass')
        result.use_nodes = True
        nodes, links = result.node_tree.nodes, result.node_tree.links
        clear, shiny, mix = nodes.new('ShaderNodeBsdfTransparent'), nodes.new('ShaderNodeBsdfGlossy'), nodes.new('ShaderNodeMixShader')
        clear.inputs['Color'].default_value = (0.86, 0.92, 0.92, 1)
        shiny.inputs['Roughness'].default_value = 0.08
        mix.inputs['Fac'].default_value = 0.07
        links.new(clear.outputs[0], mix.inputs[1])
        links.new(shiny.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes['Material Output'].inputs['Surface'])
    return materials['glass']


def box(x0, y0, z0, x1, y1, z1, look, bevel=0.0):
    mesh = bpy.data.meshes.new('box')
    corners = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    mesh.from_pydata(corners, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mesh.materials.append(look)
    result = bpy.data.objects.new('box', mesh)
    bpy.context.collection.objects.link(result)
    if bevel:
        modifier = result.modifiers.new('bevel', 'BEVEL')
        modifier.width, modifier.segments = bevel, 2
    return result


def rounded(kind, look, size, place):
    """A smooth shape. Meshes are shared: some shops have thousands of objects."""
    key = kind + look.name
    if key not in models:
        shape = bmesh.new()
        if kind == 'ball':
            bmesh.ops.create_uvsphere(shape, u_segments=20, v_segments=12, radius=1)
        else:
            bmesh.ops.create_cone(shape, cap_ends=True, segments=20, radius1=1, radius2=0.5 if kind == 'cone' else 1, depth=1)
        for face in shape.faces:
            face.smooth = len(face.verts) < 5
        models[key] = bpy.data.meshes.new(key)
        shape.to_mesh(models[key])
        shape.free()
        models[key].materials.append(look)
    result = bpy.data.objects.new(kind, models[key])
    result.scale, result.location = size, place
    bpy.context.collection.objects.link(result)
    return result


def cylinder(x, y, z0, z1, radius, look, flat=False):
    result = rounded('cylinder', look, (radius, radius, z1 - z0), (x, y, (z0 + z1) / 2))
    if flat:
        result.rotation_euler = (math.pi / 2, 0, 0)
    return result


def ball(x, y, z, radius, look, tall=1.0):
    return rounded('ball', look, (radius, radius, radius * tall), (x, y, z))


def area_light(x, y, z, width, tall, color, power, toward=(0, 0, -1)):
    data = bpy.data.lights.new('light', 'AREA')
    data.shape, data.size, data.size_y, data.color, data.energy = 'RECTANGLE', width, tall, color, power
    result = bpy.data.objects.new('light', data)
    result.location = (x, y, z)
    from mathutils import Vector
    result.rotation_euler = Vector(toward).to_track_quat('-Z', 'Y').to_euler()
    result.visible_camera = result.visible_glossy = False
    bpy.context.collection.objects.link(result)


def model(path, x, y, z, turn=0.0, height=None, width=None, widest=1e9):
    """A model of Poly Haven, standing at a position, with a height or a width in meters."""
    from mathutils import Matrix, Vector
    if path not in models:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(STORE, 'Polyhaven', 'Models', path + '.glb'))
        bpy.context.view_layer.update()
        parts = [part for part in set(bpy.data.objects) - before if part.type == 'MESH']
        models[path] = [(part.data, part.matrix_world.copy()) for part in parts]
        for part in set(bpy.data.objects) - before:
            bpy.data.objects.remove(part)
    points = [matrix @ Vector(corner) for data, matrix in models[path] for corner in (v.co for v in list(data.vertices)[::max(1, len(data.vertices) // 400)])]
    low, high = [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]
    scale = height / max(high[2] - low[2], 1e-3) if height else width / max(high[0] - low[0], 1e-3) if width else 1
    scale = min(scale, widest / max(high[0] - low[0], 1e-3))
    middle = Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2]))
    to = Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Scale(scale, 4) @ middle
    for data, matrix in models[path]:
        part = bpy.data.objects.new('model', data)
        part.matrix_world = to @ matrix
        bpy.context.collection.objects.link(part)
    return (high[0] - low[0]) * scale, (high[1] - low[1]) * scale


WARM, WHITE, COOL, AMBER, PINK, CYAN = (1, 0.72, 0.42), (1, 0.93, 0.82), (0.8, 0.92, 1), (1, 0.55, 0.2), (1, 0.12, 0.42), (0.1, 0.75, 1)
SHELVES = 'Furniture/Storage Furniture/Shelving & Bookcases/'
PLANTS = 'Nature/Plants/Potted Plants/'
SEATS = 'Furniture/Seating/'
TABLES = 'Furniture/Tables/'
FOOD = 'Food & Kitchen/'
BOTTLES = 'Containers & Storage/Cans, Tins & Bottles/'
LAMPS = 'Lighting/Ceiling/'
frame_look = lambda: material('frame', (0.035, 0.037, 0.042), 0.4, 0.6)
silver_look = lambda: material('silver', (0.42, 0.43, 0.45), 0.35, 0.8)
unit_look = lambda: material('unit', (0.55, 0.55, 0.52), 0.6)
dark_look = lambda: material('dark', (0.012, 0.012, 0.015), 0.9)


def room(x0, x1, z0, z1, depth, wall, lamp, power, lit=True, floor=(0.25, 0.2, 0.15)):
    """An open box behind the front, with a lighted ceiling."""
    key = 'wall%.2f%.2f%.2f' % wall
    look = material(key, wall, 0.8) if lit else dark_look()
    box(x0 - 0.05, depth, z0, x1 + 0.05, depth + 0.05, z1, look)
    box(x0 - 0.05, 0.12, z0, x0, depth, z1, look)
    box(x1, 0.12, z0, x1 + 0.05, depth, z1, look)
    box(x0, 0.12, z1, x1, depth, z1 + 0.04, material('ceiling', (0.7, 0.7, 0.68), 0.9) if lit else dark_look())
    box(x0, 0.12, z0 - 0.04, x1, depth, z0, material('floor%.2f' % floor[0], floor, 0.5) if lit else dark_look())
    if lit:
        area_light((x0 + x1) / 2, depth * 0.5, z1 - 0.06, (x1 - x0) * 0.7, depth * 0.5, lamp, power)


def air_conditioner(x, y, z):
    box(x, y, z, x + 0.78, y + 0.3, z + 0.58, unit_look(), 0.02)
    cylinder(x + 0.29, y - 0.005, z + 0.275, z + 0.29, 0.22, dark_look(), True)
    for bar in range(5):
        box(x + 0.09, y - 0.02, z + 0.1 + bar * 0.09, x + 0.49, y - 0.01, z + 0.115 + bar * 0.09, unit_look())


def curtain(x0, x1, z0, z1, y, color, glow):
    """Folds of cloth, letting the light through."""
    mesh = bpy.data.meshes.new('curtain')
    count = max(6, int((x1 - x0) * 40))
    points = [(x0 + (x1 - x0) * i / count, y + 0.03 * math.sin(i * 1.15) + 0.012 * math.sin(i * 0.37), z) for z in (z0, z1) for i in range(count + 1)]
    mesh.from_pydata(points, [], [(i, i + 1, i + count + 2, i + count + 1) for i in range(count)])
    mesh.materials.append(material('curtain%.2f%.2f%.2f' % color, color, 0.9, light=color, strength=glow))
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    bpy.context.collection.objects.link(bpy.data.objects.new('curtain', mesh))


def window(x0, x1, z0, z1, bars=1, frame=0.05):
    look = frame_look()
    pane = box(x0, 0.1, z0, x1, 0.105, z1, glass())
    pane.visible_shadow = False
    for a, b, c, d in ((x0, x1, z0, z0 + frame), (x0, x1, z1 - frame, z1), (x0, x0 + frame, z0, z1), (x1 - frame, x1, z0, z1)):
        box(a, 0.06, c, b, 0.13, d, look)
    for bar in range(1, bars + 1):
        x = x0 + (x1 - x0) * bar / (bars + 1)
        box(x - frame / 2, 0.07, z0, x + frame / 2, 0.13, z1, look)


def wall_around(holes, x0, x1, z0, z1, look, front=0.0, back=0.22):
    """A wall with rectangular holes, sorted from left to right."""
    x = x0
    for a, b, c, d in holes:
        box(x, front, z0, a, back, z1, look)
        box(a, front, z0, b, back, c, look)
        box(a, front, d, b, back, z1, look)
        x = b
    box(x, front, z0, x1, back, z1, look)


WALLS = {  # The pictures of the materials of the walls: texture, size in meters, tint.
    'beige': ('tiles-008', 1.5, (0.72, 0.66, 0.6)), 'brick': ('bricks-059', 2.4, (0.8, 0.62, 0.55)), 'concrete': ('concrete-034', 3, (0.62, 0.62, 0.64)),
    'white': ('tiles-036', 0.9, (0.75, 0.76, 0.78)), 'grey': ('tiles-010', 1.6, (0.5, 0.52, 0.56)), 'plaster': ('tiles-110', 2.2, (0.8, 0.75, 0.7)),
    'dark': ('tiles-138', 2, (1.3, 1.3, 1.4)), 'panels': ('metalplates-004', 2.4, (0.9, 0.9, 0.95)), 'green': ('tiles-032', 1.4, (0.9, 0.95, 0.95)),
    'wood': ('planks-021', 1.6, (0.45, 0.33, 0.24))}


def find_texture(name):
    """Some numbers are missing in the store: the nearest one is used."""
    kind, number = name.rsplit('-', 1)
    folder = os.path.join(STORE, '3D Cubes', 'AmbientCG')
    numbers = [f[len('ambientcg-%s-' % kind):-len('-color.jpg')] for f in os.listdir(folder) if f.startswith('ambientcg-%s-' % kind) and f.endswith('-color.jpg')]
    return '%s-%s' % (kind, min((n for n in numbers if n.isdigit()), key=lambda n: abs(int(n) - int(number))))


def wall_look(name):
    texture, size, tint = WALLS[name]
    return material('wall-' + name, texture=find_texture(texture), size=size, tint=tint, rough=0.65, bump=0.35)


def person(seeds, x, y, z, turn=None, seated=False):
    """Somebody, simple but with the right proportions: they are always small, and behind a window."""
    coat = seeds.choice([(0.03, 0.03, 0.04), (0.1, 0.12, 0.2), (0.35, 0.3, 0.24), (0.5, 0.5, 0.48), (0.25, 0.05, 0.05), (0.08, 0.16, 0.14)])
    look, skin, hair = material('coat%.2f%.2f' % coat[:2], coat, 0.9), material('skin', (0.6, 0.42, 0.32), 0.6), material('hair', (0.02, 0.014, 0.01), 0.5)
    tall = seeds.uniform(0.94, 1.06)
    turn = seeds.uniform(0, 6.28) if turn is None else turn
    c, s = math.cos(turn), math.sin(turn)
    base = z - (0.38 if seated else 0)
    for side in (-1, 1):
        cylinder(x + c * side * 0.09, y + s * side * 0.09, z, base + 0.86 * tall, 0.075, material('trousers', (0.03, 0.035, 0.05), 0.9))
        arm = ball(x + c * side * 0.23, y + s * side * 0.23, base + 1.1 * tall, 0.045, look, 6)
        arm.rotation_euler = (0, side * 0.08, turn)
    torso = rounded('ball', look, (0.21, 0.13, 0.34), (x, y, base + 1.13 * tall))
    torso.rotation_euler = (0, 0, turn)
    cylinder(x, y, base + 1.4 * tall, base + 1.52 * tall, 0.05, skin)
    ball(x, y, base + 1.6 * tall, 0.1, skin, 1.2)
    ball(x + s * 0.018, y + 0.02 * c, base + 1.635 * tall, 0.108, hair, 1.1)


def furnish(seeds, x0, x1, z, depth):
    """Something behind a window: seen from the street, it's what makes a room look real."""
    kind, middle = seeds.randrange(9), seeds.uniform(x0 + 0.5, max(x0 + 0.5, x1 - 0.5))
    if kind == 0:
        model(PLANTS + seeds.choice(['Potted Plant 02', 'Potted Plant 04']), middle, 0.6, z, seeds.uniform(0, 6), height=seeds.uniform(0.9, 1.5))
    elif kind == 1:
        model(SHELVES + seeds.choice(['Shelf 01', 'Wooden Bookshelf Worn', 'Steel Frame Shelves 01']), middle, depth - 0.5, z, 0, height=2)
    elif kind == 2:
        model(LAMPS + seeds.choice(['Pendant Lights/Modern Ceiling Lamp 01', 'Industrial Pendants/Hanging Industrial Lamp']), middle, 1.2, z + 1.5, 0, height=0.9)
    elif kind == 3:
        model(SHELVES + 'Wooden Display Shelves 01', middle, depth - 0.5, z, 0, height=1.9)
        model(PLANTS + 'Potted Plant 04', middle + 0.9, 0.7, z, 1, height=1.1)
    elif kind == 5:
        person(seeds, middle, seeds.uniform(0.6, depth - 0.8), z)
    elif kind == 6:
        model(TABLES + 'Dining Tables/Round Wooden Table 01', middle, 1.3, z, 0, height=0.76)
        person(seeds, middle - 0.75, 1.4, z, seated=True)
        person(seeds, middle + 0.75, 1.4, z, seated=True)
    elif kind == 7:
        model(LAMPS + 'Chandeliers/Lantern Chandelier 01', middle, 1.4, z + 1.7, 0, height=0.8)
        ball(middle, 1.4, z + 2.0, 0.07, material('warm bulb', light=WARM, strength=30))
        model(PLANTS + 'Potted Plant 02', middle + 0.6, 0.5, z, 0, height=0.9)
    elif kind == 8:
        model(SHELVES + 'Steel Frame Shelves 02', middle, depth - 0.5, z, 0, height=2)
        person(seeds, middle + 0.6, 1.6, z)
    elif kind == 4:
        box(middle - 0.6, depth - 0.1, z + 1.1, middle + 0.6, depth - 0.02, z + 1.85, material('picture%d' % seeds.randrange(4), (seeds.random() * 0.6, 0.2, seeds.random() * 0.6)))


def street_glow(tall, seeds, power=1.0):
    """The lights of the street, in several colors. They are even from the bottom to the top: fronts are repeated on tall buildings."""
    for color, x, strength in ((PINK, -9, 420), (CYAN, 9, 330), (WARM, 0, 620)):
        area_light(x + seeds.uniform(-1.5, 1.5), -7, tall / 2, 3, tall * 2.5, color, strength * power, (-x * 0.1, 1, 0.12))
    area_light(0, -16, tall / 2, 18, tall * 2.5, (0.35, 0.42, 0.9), 700 * power, (0, 1, 0))


def flats(seeds, wall, width, floors):
    """Apartments: balconies with air conditioners and laundry, windows with curtains."""
    look = wall_look(wall)
    count = 3 if width > 8 else 1
    bay = width / count
    for floor in range(floors):
        z = floor * FLOOR
        holes = []
        for part in range(count):
            x = -width / 2 + part * bay
            holes += [(x + 0.35, x + bay - 1.45, z + 0.12, z + 2.25), (x + bay - 1.05, x + bay - 0.4, z + 1.15, z + 2.15)] if bay > 3 else [(x + 1, x + bay - 1, z + 0.9, z + 2.2)]
        wall_around(holes, -width / 2, width / 2, z, z + FLOOR, look)
        for part in range(count):
            x = -width / 2 + part * bay
            lit = seeds.random() < 0.62
            lamp = seeds.choice([WARM, WARM, WHITE, COOL])
            tone = seeds.choice([(0.75, 0.7, 0.62), (0.7, 0.72, 0.72), (0.72, 0.62, 0.5)])
            room(x + 0.1, x + bay - 0.1, z + 0.06, z + 2.7, 3.2, tone, lamp, seeds.uniform(35, 110), lit)
            for a, b, c, d in holes[part * (2 if bay > 3 else 1):][:2 if bay > 3 else 1]:
                window(a, b, c, d, 1 if b - a > 1 else 0)
            a, b, c, d = holes[part * (2 if bay > 3 else 1)]
            if lit:
                furnish(seeds, a, b, z + 0.06, 3.2)
            cloth = seeds.choice([(0.8, 0.74, 0.62), (0.62, 0.7, 0.72), (0.72, 0.5, 0.42), (0.75, 0.75, 0.72), (0.45, 0.55, 0.42)])
            cover = seeds.random()
            glow = 0.35 if lit else 0.0
            if cover < 0.4:
                curtain(a, a + (b - a) * seeds.uniform(0.2, 0.45), c, d, 0.24, cloth, glow)
                curtain(b - (b - a) * seeds.uniform(0.15, 0.3), b, c, d, 0.24, cloth, glow)
            elif cover < 0.75:
                curtain(a, b, c, d, 0.24, cloth, glow * 1.4)
            if bay > 3:  # The balcony.
                box(x + 0.12, -0.95, z - 0.1, x + bay - 0.12, 0, z + 0.06, material('slab', (0.32, 0.32, 0.33), 0.8))
                style = zlib.crc32(wall.encode()) % 2
                if style:
                    box(x + 0.12, -0.95, z + 0.06, x + bay - 0.12, -0.88, z + 1.02, look, 0.01)
                    box(x + 0.1, -0.98, z + 1.02, x + bay - 0.1, -0.85, z + 1.07, silver_look())
                else:
                    box(x + 0.12, -0.94, z + 1.02, x + bay - 0.12, -0.88, z + 1.07, silver_look())
                    for bar in range(int((bay - 0.24) / 0.11) + 1):
                        box(x + 0.12 + bar * 0.11, -0.92, z + 0.06, x + 0.135 + bar * 0.11, -0.905, z + 1.02, silver_look())
                if seeds.random() < 0.8:
                    air_conditioner(x + bay - 1.1, -0.5, z + 0.1)
                if seeds.random() < 0.35:
                    box(x + 0.3, -0.62, z + 2.02, x + bay - 1.2, -0.6, z + 2.045, silver_look())
                    spot = x + 0.45
                    while spot < x + bay - 1.8:
                        size = seeds.uniform(0.35, 0.6)
                        curtain(spot, spot + size, z + 2.02 - seeds.uniform(0.5, 0.95), z + 2.02, -0.6, seeds.choice([(0.8, 0.8, 0.8), (0.2, 0.3, 0.5), (0.6, 0.2, 0.2), (0.7, 0.6, 0.3)]), 0)
                        spot += size + 0.08
        for side in (-1, 1):  # Drain pipes.
            cylinder(side * (width / 2 - 0.12), -0.1, z, z + FLOOR, 0.05, unit_look())


def offices(seeds, wall, width, floors, count=4, sill=0.95):
    """Offices, bars and clinics: large windows, with their name written on the glass or on a panel."""
    look = wall_look(wall)
    bay = width / count
    for floor in range(floors):
        z = floor * FLOOR
        holes = [(-width / 2 + part * bay + 0.16, -width / 2 + (part + 1) * bay - 0.16, z + sill, z + 2.75) for part in range(count)]
        wall_around(holes, -width / 2, width / 2, z, z + FLOOR, look)
        box(-width / 2, -0.12, z + 2.85, width / 2, 0, z + 2.97, silver_look())
        lit = seeds.random() < 0.9
        lamp = seeds.choice([WHITE, COOL, WARM, WARM, AMBER, PINK, CYAN])
        room(-width / 2 + 0.1, width / 2 - 0.1, z + 0.06, z + 2.95, 4.5, seeds.choice([(0.55, 0.55, 0.55), (0.55, 0.42, 0.3), (0.3, 0.35, 0.42), (0.42, 0.2, 0.16), (0.2, 0.3, 0.27)]), lamp, seeds.uniform(200, 420), lit)
        for lamp_x in range(3 if lit else 0):
            box(-width / 2 + 1.4 + lamp_x * width / 3.2, 1.0, z + 2.86, -width / 2 + 3 + lamp_x * width / 3.2, 1.25, z + 2.9, material('tube%.1f' % lamp[2], light=lamp, strength=9))
        for a, b, c, d in holes:
            window(a, b, c, d, 1, 0.045)
            chance = seeds.random()
            if lit and chance < 0.3:  # A blind.
                drop = seeds.uniform(0.3, 1) * (d - c)
                for blade in range(int(drop / 0.07)):
                    box(a + 0.04, 0.2, d - 0.03 - blade * 0.07, b - 0.04, 0.24, d - blade * 0.07 + 0.008, material('blind', (0.75, 0.73, 0.68), 0.6, light=lamp, strength=0.18))
            elif lit:
                for _ in range(2):
                    furnish(seeds, a, b, z + 0.06, 4.5)
        if seeds.random() < 0.6:
            air_conditioner(seeds.uniform(-width / 2 + 0.4, width / 2 - 1.3), -0.34, z + 0.18)


def curtain_wall(seeds, wall, width, floors):
    """A modern building: glass from the floor to the ceiling, with thin bars."""
    count = 6
    bay = width / count
    for floor in range(floors):
        z = floor * FLOOR
        box(-width / 2, 0, z - 0.02, width / 2, 0.2, z + 0.34, wall_look(wall))
        lit = seeds.random() < 0.85
        lamp = seeds.choice([WHITE, COOL, WARM])
        room(-width / 2 + 0.05, width / 2 - 0.05, z + 0.34, z + 3.2, 6, seeds.choice([(0.5, 0.5, 0.52), (0.5, 0.36, 0.24), (0.24, 0.3, 0.36), (0.46, 0.2, 0.17)]), lamp, seeds.uniform(420, 760), lit)
        for part in range(count):
            x = -width / 2 + part * bay
            window(x, x + bay, z + 0.34, z + FLOOR, 0, 0.04)
            for _ in range(2 if lit else 0):
                furnish(seeds, x - 0.3, x + bay + 0.3, z + 0.34, 4)
        for tube in range(5 if lit else 0):
            box(-width / 2 + 0.8 + tube * 2.35, 0.6, z + 3.1, -width / 2 + 0.9 + tube * 2.35, 5.5, z + 3.14, material('line%.1f' % lamp[2], light=lamp, strength=11))
        for part in range(count + 1):
            box(-width / 2 + part * bay - 0.035, -0.16, z, -width / 2 + part * bay + 0.035, 0.05, z + FLOOR, silver_look())


def shaft(seeds, wall, width, floors):
    """A narrow building with an outside staircase, and a tenant by floor."""
    look = wall_look(wall)
    split = -width / 2 + 3.6
    for floor in range(floors):
        z = floor * FLOOR
        hole = (split + 0.4, width / 2 - 0.5, z + 0.75, z + 2.7)
        wall_around([hole], split, width / 2, z, z + FLOOR, look)
        lamp = seeds.choice([WARM, AMBER, PINK, CYAN, WHITE])
        room(split + 0.1, width / 2 - 0.1, z + 0.06, z + 2.95, 4, seeds.choice([(0.5, 0.35, 0.24), (0.35, 0.14, 0.12), (0.2, 0.26, 0.32), (0.5, 0.48, 0.44)]), lamp, seeds.uniform(170, 320))
        window(*hole, 3)
        for _ in range(5):
            furnish(seeds, split + 0.5, width / 2 - 0.5, z + 0.06, 4)
        # The staircase, lighted by a tube on each floor.
        box(-width / 2, 2.2, z, split, 2.3, z + FLOOR, wall_look('concrete'))
        box(-width / 2, 0, z - 0.1, split, 1.0, z + 0.08, material('slab', (0.32, 0.32, 0.33), 0.8))
        for step in range(11):
            x = -width / 2 + 0.35 + step * 0.27
            box(x, 0.9, z + 0.1 + step * 0.27, x + 0.3, 2.0, z + 0.16 + step * 0.27, silver_look())
        for bar in range(int(3.6 / 0.12)):
            box(-width / 2 + bar * 0.12, 0.0, z + 0.08, -width / 2 + bar * 0.12 + 0.016, 0.02, z + 1.1, frame_look())
        box(-width / 2, -0.02, z + 1.08, split, 0.03, z + 1.13, silver_look())
        box(-width / 2 + 1, 1.2, z + 3.0, -width / 2 + 2.3, 1.28, z + 3.05, material('stair tube', light=COOL, strength=16))
        area_light(-width / 2 + 1.7, 1.2, z + 2.98, 1.2, 0.2, COOL, 30)
        air_conditioner(width / 2 - 1.4, -0.34, z + 0.05)
        for pipe in (0.14, 0.3):
            cylinder(split + pipe - 0.05, -0.07, z, z + FLOOR, 0.04, unit_look())


def side_wall(seeds, wall, width, floors):
    look = wall_look(wall)
    for floor in range(floors):
        z = floor * FLOOR
        hole = (-0.55, 0.45, z + 1.1, z + 2.2)
        wall_around([hole], -width / 2, width / 2, z, z + FLOOR, look)
        room(-1.5, 1.5, z + 0.06, z + 2.7, 2.5, (0.7, 0.65, 0.55), seeds.choice([WARM, COOL]), 45, seeds.random() < 0.4)
        window(*hole, 1)
        air_conditioner(1.2, -0.34, z + 0.7)
        for pipe in (-2.4, -2.2, 2.6):
            cylinder(pipe, -0.07, z, z + FLOOR, 0.045, unit_look())


# ---------------------------------------------------------------- shops
def shop_front(wall, x0=-WIDTH / 2, x1=WIDTH / 2, top=3.35):
    """The wall over the shop, where its name is written by make_neon.py."""
    box(x0, -0.05, top, x1, 0.2, SHOP_HEIGHT, wall_look(wall))
    for side in (-1, 1):
        box(side * WIDTH / 2 - 0.3, -0.05, 0, side * WIDTH / 2 + 0.3, 0.2, top, wall_look(wall))
    box(x0, -0.05, 0, x1, 0.2, 0.08, wall_look('concrete'))


def shop_room(tone, lamp, power, depth=5.0, tubes=3, floor=(0.4, 0.4, 0.4)):
    room(-5.7, 5.7, 0.08, 3.3, depth, tone, lamp, power, True, floor)
    for row in range(tubes):
        y = 0.8 + row * depth / max(tubes, 1) * 0.8
        for part in range(4):
            box(-5 + part * 2.7, y, 3.2, -5 + part * 2.7 + 1.7, y + 0.1, 3.24, material('shop tube%.1f' % lamp[2], light=lamp, strength=12))


GOODS = [BOTTLES + 'Aerosol & Spray Cans/Spray Paint Bottles', FOOD + 'Packaged & Pantry/Russian Food Cans 01', FOOD + 'Packaged & Pantry/Long Life Food',
         BOTTLES + 'Cleaning & Chemical Bottles/Bleach Bottle', BOTTLES + 'Cleaning & Chemical Bottles/All Purpose Cleaner', BOTTLES + 'Cleaning & Chemical Bottles/Multi Cleaner Bottle',
         BOTTLES + 'Cleaning & Chemical Bottles/Drain Cleaner', FOOD + 'Drinks/Bottles & Wine/Wine Bottles 01']


def packets(seeds, x0, x1, y, z, tall=0.2):
    """A row of boxes and bags of all colors on a shelf."""
    x = x0
    while x < x1 - 0.06:
        size, high = seeds.uniform(0.06, 0.16), tall * seeds.uniform(0.6, 1)
        if x + size > x1:
            break
        hue = seeds.choice([(0.8, 0.08, 0.05), (0.9, 0.5, 0.05), (0.05, 0.25, 0.65), (0.06, 0.45, 0.2), (0.85, 0.85, 0.82), (0.75, 0.15, 0.4), (0.9, 0.75, 0.15), (0.12, 0.6, 0.7), (0.3, 0.12, 0.5)])
        repeat = seeds.randint(1, 4)
        for _ in range(repeat):
            if x + size > x1:
                break
            box(x, y, z, x + size - 0.008, y + 0.1, z + high, material('packet%.2f%.2f%.2f' % hue, hue, 0.35), 0.006)
            box(x + size * 0.15, y - 0.002, z + high * 0.3, x + size * 0.8, y, z + high * 0.68, material('label%d' % seeds.randrange(3), seeds.choice([(0.9, 0.9, 0.9), (0.9, 0.8, 0.2), (0.05, 0.05, 0.08)]), 0.5))
            x += size


def shelf_unit(seeds, x0, x1, y, levels=5, top=1.75, goods=0.25):
    box(x0, y, 0.08, x1, y + 0.45, 0.2, unit_look())
    box(x0, y + 0.42, 0.08, x1, y + 0.45, top + 0.1, unit_look())
    for level in range(levels):
        z = 0.22 + level * (top - 0.2) / levels
        box(x0, y + 0.02, z - 0.03, x1, y + 0.43, z, unit_look())
        box(x0, y, z - 0.05, x1, y + 0.015, z, material('price', (0.9, 0.9, 0.85), 0.5))
        x = x0 + 0.05
        while x < x1 - 0.3:
            if seeds.random() < goods:
                wide, _ = model(seeds.choice(GOODS), x + 0.2, y + 0.22, z, seeds.uniform(-0.1, 0.1), height=(top - 0.2) / levels * 0.75)
                x += wide + 0.03
            else:
                wide = seeds.uniform(0.4, 1.1)
                packets(seeds, x, min(x + wide, x1 - 0.03), y + 0.06, z, (top - 0.2) / levels * 0.78)
                x += wide


def fridges(x0, count, y, seeds):
    for part in range(count):
        x = x0 + part * 0.95
        box(x, y, 0.08, x + 0.95, y + 0.7, 2.25, frame_look())
        box(x + 0.05, y - 0.02, 0.3, x + 0.9, y + 0.0, 2.1, material('fridge back', (0.9, 0.95, 1), 0.5, light=COOL, strength=1.1))
        for level in range(5):
            z = 0.36 + level * 0.35
            box(x + 0.05, y - 0.2, z - 0.02, x + 0.9, y - 0.02, z, silver_look())
            hue = seeds.choice([(0.8, 0.1, 0.05), (0.1, 0.5, 0.2), (0.9, 0.6, 0.1), (0.7, 0.8, 0.85), (0.15, 0.3, 0.7), (0.35, 0.2, 0.08)])
            for bottle in range(9):
                bx = x + 0.1 + bottle * 0.093
                cylinder(bx, y - 0.1, z, z + 0.2, 0.034, material('drink%.2f%.2f' % hue[:2], hue, 0.15))
                cylinder(bx, y - 0.1, z + 0.2, z + 0.25, 0.013, material('cap', (0.9, 0.9, 0.9), 0.4))


def lantern(x, y, z, size=0.42, hue=(1, 0.16, 0.05), glow=2.6):
    ball(x, y, z, size / 2, material('lantern%.2f' % hue[1], hue, 0.8, light=hue, strength=glow), 1.25)
    for end in (-1, 1):
        cylinder(x, y, z + end * size * 0.6 - 0.03, z + end * size * 0.6 + 0.03, size * 0.26, dark_look())
    for ring in range(-3, 4):
        half = math.sqrt(max(0, 1 - (ring / 4.2) ** 2)) * size / 2
        cylinder(x, y, z + ring * size * 0.145 - 0.004, z + ring * size * 0.145 + 0.004, half + 0.004, dark_look())


def konbini(seeds):
    shop_front('white')
    shop_room((0.62, 0.66, 0.68), (0.92, 0.97, 1), 210, floor=(0.65, 0.66, 0.66))
    fridges(-5.5, 7, 4.6, seeds)
    for x in (-5.4, 1.75):
        shelf_unit(seeds, x, x + 2.6, 2.4, 5, 1.55, 0.35)
    shelf_unit(seeds, -5.3, -1.3, 0.45, 4, 1.05, 0.2)
    for a, b in ((-5.7, -3.2), (-3.2, -0.75), (-0.75, 0.5), (0.5, 1.75), (1.75, 5.7)):
        window(a, b, 0.08, 3.35, 0, 0.06)
    box(2.2, 1.6, 0.08, 5.4, 2.1, 1.0, material('counter', (0.8, 0.78, 0.74), 0.4))
    model('Electronics & Appliances/Devices & Instruments/Retail Machines/Cash Register 01', 3.3, 1.8, 1.0, math.pi, height=0.42)
    for x, y in ((3.9, 2.6), (-0.1, 1.9), (0.9, 3.4), (-2.9, 1.6), (4.9, 1.0)):
        person(seeds, x, y, 0.08)
    for stripe, hue in ((0.98, (0.02, 0.35, 0.7)), (1.08, (0.85, 0.85, 0.85)), (1.18, (0.9, 0.3, 0.05))):
        box(-5.7, 0.09, stripe, -0.75, 0.095, stripe + 0.08, material('stripe%.1f' % stripe, hue, 0.5, light=hue, strength=0.5))


def ramen(seeds):
    shop_front('wood')
    shop_room((0.5, 0.3, 0.16), WARM, 330, 3.6, 0, (0.18, 0.12, 0.08))
    box(-5.7, 0.05, 0.08, -2.3, 0.15, 0.95, wall_look('wood'))
    window(-5.7, -2.3, 0.95, 3.0, 2, 0.07)
    window(-2.3, 0.5, 0.08, 2.6, 1, 0.07)
    box(0.5, 0.05, 0.08, 5.7, 0.15, 0.95, wall_look('wood'))
    window(0.5, 5.7, 0.95, 3.0, 3, 0.07)
    box(-5.4, 1.5, 0.08, 5.4, 2.0, 1.05, material('bar', texture=find_texture('wood-066'), size=2, tint=(0.8, 0.6, 0.4), rough=0.25))
    for stool in range(9):
        model(SEATS + 'Stools & Bar Seating/Bar Chair Round 01', -4.9 + stool * 1.2, 1.05, 0.08, seeds.uniform(0, 3), height=0.75)
        lantern(-5 + stool * 1.25, 1.75, 2.55, 0.34, (1, 0.5, 0.18), 3.4)
    for stool in (0, 1, 3, 4, 6, 7):
        person(seeds, -4.9 + stool * 1.2, 1.05, 0.16, 0, True)
    for x in (-3, 2.6):
        person(seeds, x, 2.6, 0.08, 0)
    for level in (1.35, 1.85, 2.35):
        box(-5.4, 3.2, level - 0.04, 5.4, 3.5, level, wall_look('wood'))
        x = -5.2
        while x < 5:
            wide, _ = model(seeds.choice([FOOD + 'Drinks/Bottles & Wine/Wine Bottles 01', FOOD + 'Tableware/Bowls/Wooden Bowl 01', FOOD + 'Cookware/Pots & Pans/Brass Pot 01', FOOD + 'Tableware/Tea & Coffee Sets/Tea Set 01']), x + 0.2, 3.35, level, 0, height=0.3, widest=0.36)
            x += wide + 0.12
    for part in range(5):  # The curtain at the door.
        curtain(-2.25 + part * 0.55, -1.74 + part * 0.55, 1.85, 2.72, -0.12, (0.62, 0.06, 0.03), 0.22)
    for x in (-5.3, -4.3, -3.3, 1.2, 2.3, 3.4, 4.5, 5.5):
        lantern(x, -0.35, 2.95, 0.5)
    box(3.2, -0.5, 0.08, 4.0, -0.2, 1.25, material('board', (0.03, 0.03, 0.03), 0.6))


def arcade(seeds):
    shop_front('panels')
    shop_room((0.35, 0.25, 0.55), (0.85, 0.7, 1), 220, 5, 3, (0.12, 0.1, 0.18))
    hues = [(1, 0.15, 0.5), (0.1, 0.8, 1), (1, 0.75, 0.1), (0.5, 0.25, 1), (0.2, 1, 0.5)]
    for row, y in enumerate((1.0, 3.3)):
        for part in range(8 if row else 7):  # Claw machines full of plush toys.
            x = -5.3 + part * 1.4 + row * 0.3
            hue = hues[(part + row * 2) % 5]
            box(x, y, 0.08, x + 1.1, y + 0.9, 0.85, material('machine%.2f' % hue[0], hue, 0.3, light=hue, strength=0.35), 0.03)
            box(x, y, 1.9, x + 1.1, y + 0.9, 2.35, material('machine top%.2f' % hue[0], hue, 0.3, light=hue, strength=1.1), 0.03)
            for px in (x, x + 1.06):
                box(px, y, 0.85, px + 0.04, y + 0.04, 1.9, silver_look())
            box(x + 0.04, y + 0.86, 0.85, x + 1.06, y + 0.9, 1.9, material('mirror back', (0.8, 0.8, 0.9), 0.3, light=(0.9, 0.9, 1), strength=0.45))
            for _ in range(16):
                tone = seeds.choice([(0.95, 0.7, 0.75), (0.6, 0.8, 0.95), (0.95, 0.9, 0.6), (0.85, 0.85, 0.85), (0.6, 0.45, 0.3), (0.7, 0.9, 0.7)])
                ball(x + seeds.uniform(0.14, 0.96), y + seeds.uniform(0.15, 0.7), 0.9 + seeds.uniform(0.04, 0.3), seeds.uniform(0.07, 0.13), material('plush%.2f%.2f' % tone[:2], tone, 0.95))
    for a, b in ((-5.7, -2.0), (2.0, 5.7)):
        window(a, b, 0.08, 3.35, 2, 0.05)
    for x in (-3.6, -0.7, 0.5, 3.1):
        person(seeds, x, 0.6, 0.08)
    for part in range(24):
        ball(-5.75 + part * 0.5, -0.08, 3.42, 0.055, material('bulb%d' % (part % 2), light=((1, 0.8, 0.4), (1, 0.3, 0.6))[part % 2], strength=9))


def books(seeds):
    shop_front('green')
    shop_room((0.6, 0.5, 0.38), WHITE, 230, 4.5, 2, (0.35, 0.24, 0.15))
    for part in range(6):
        x = -5.5 + part * 1.85
        for level in range(6):
            z = 0.25 + level * 0.45
            box(x, 3.9, z - 0.03, x + 1.75, 4.3, z, wall_look('wood'))
            spot = x + 0.03
            while spot < x + 1.7:
                thick, tall = seeds.uniform(0.02, 0.055), seeds.uniform(0.24, 0.38)
                hue = seeds.choice([(0.6, 0.1, 0.08), (0.1, 0.2, 0.4), (0.75, 0.7, 0.6), (0.1, 0.3, 0.2), (0.7, 0.5, 0.15), (0.2, 0.2, 0.22), (0.8, 0.8, 0.8)])
                box(spot, 3.95, z, spot + thick, 4.2, z + tall, material('book%.2f%.2f' % hue[:2], hue, 0.6))
                spot += thick + 0.003
    for table in (-4.2, -1.6, 2.8):
        box(table - 1, 0.6, 0.08, table + 1, 1.5, 0.85, wall_look('wood'))
        packets(seeds, table - 0.95, table + 0.95, 0.7, 0.85, 0.3)
        packets(seeds, table - 0.95, table + 0.95, 1.1, 0.95, 0.34)
    for x in (-4, -1.4, 1.4, 4):
        model(LAMPS + 'Industrial Pendants/Hanging Industrial Lamp', x, 1.6, 2.3, 0, height=0.95)
        ball(x, 1.6, 2.35, 0.07, material('warm bulb', light=WARM, strength=30))
    window(-5.7, -0.7, 0.08, 3.35, 2, 0.06)
    for x, y in ((-3, 2.4), (0.2, 1.8), (1.2, 3.1), (4.4, 1.9)):
        person(seeds, x, y, 0.08)
    window(-0.7, 1.2, 0.08, 3.35, 0, 0.09)
    window(1.2, 5.7, 0.08, 3.35, 2, 0.06)


def cafe(seeds):
    shop_front('dark')
    shop_room((0.5, 0.36, 0.24), WARM, 520, 5, 0, (0.25, 0.16, 0.1))
    for x in (-4.4, -2.0, 2.6, 4.7):
        model(TABLES + 'Dining Tables/Round Wooden Table 01', x, 1.2, 0.08, 0, height=0.76)
        for way in (-1, 1):
            model(SEATS + 'Chairs/Dining Chair 02', x + way * 0.75, 1.3, 0.08, way * 1.57, height=0.9)
        model(LAMPS + 'Pendant Lights/Modern Ceiling Lamp 01', x, 1.2, 2.2, 0, height=1.0)
        ball(x, 1.2, 2.28, 0.1, material('warm bulb', light=WARM, strength=22))
    box(-2.6, 3.4, 0.08, 4.4, 4.0, 1.1, wall_look('wood'))
    for level in (1.6, 2.1):
        box(-2.6, 4.6, level, 4.4, 4.9, level + 0.04, wall_look('wood'))
        x = -2.4
        while x < 4:
            wide, _ = model(seeds.choice([FOOD + 'Tableware/Tea & Coffee Sets/Tea Set 01', FOOD + 'Tableware/Jugs & Pitchers/Jug 01', PLANTS + 'Potted Plant 02', FOOD + 'Drinks/Bottles & Wine/Wine Bottles 01']), x + 0.2, 4.75, level + 0.04, 0, height=0.35, widest=0.26)
            x += wide + 0.15
    for x, cake in ((-1.8, 'Carrot Cake'), (-1.1, 'Strawberry Chocolate Cake'), (-0.4, 'Croissant'), (0.4, 'Carrot Cake'), (1.2, 'Strawberry Chocolate Cake')):
        model(FOOD + 'Prepared Food/Cakes & Pastries/' + cake, x, 3.6, 1.1, 0, width=0.4)
    model(PLANTS + 'Potted Plant 04', -5.2, 0.8, 0.08, 0, height=1.7)
    for x, y, seated in ((-5.1, 1.35, True), (-1.25, 1.35, True), (1.85, 1.35, True), (0.2, 4.2, False), (2.4, 4.2, False), (-0.2, 2.2, False)):
        person(seeds, x, y, 0.08, None, seated)
    model(PLANTS + 'Potted Plant 02', 1.4, 0.8, 0.08, 0, height=1.3)
    window(-5.7, -0.9, 0.08, 3.35, 2, 0.07)
    window(-0.9, 0.7, 0.08, 3.35, 0, 0.1)
    window(0.7, 5.7, 0.08, 3.35, 2, 0.07)


def boutique(seeds):
    shop_front('panels')
    shop_room((0.6, 0.58, 0.56), WHITE, 230, 5.5, 2, (0.7, 0.7, 0.72))
    for x in (-4.6, -3.2, -1.9, 2.4, 3.7, 4.9):  # Dressed busts on their stands.
        tone = seeds.choice([(0.05, 0.05, 0.07), (0.55, 0.08, 0.1), (0.75, 0.7, 0.6), (0.1, 0.15, 0.3), (0.8, 0.8, 0.8)])
        look = material('cloth%.2f%.2f' % tone[:2], tone, 0.9)
        cylinder(x, 0.9, 0.1, 0.9, 0.02, silver_look())
        cylinder(x, 0.9, 0.09, 0.12, 0.2, silver_look())
        ball(x, 0.9, 1.3, 0.21, look, 1.9)
        rounded('cone', look, (0.33, 0.33, 0.75), (x, 0.9, 0.98))
        cylinder(x, 0.9, 1.6, 1.78, 0.055, material('skin', (0.75, 0.68, 0.6), 0.5))
        area_light(x, 0.4, 3.1, 0.3, 0.3, WHITE, 45, (0, 0.25, -1))
    for x in (-4.5, 0.2, 3.6):  # Racks of clothes.
        box(x - 0.9, 3.39, 1.68, x + 0.9, 3.41, 1.7, silver_look())
        for hanger in range(17):
            tone = seeds.choice([(0.7, 0.7, 0.7), (0.1, 0.12, 0.2), (0.6, 0.2, 0.15), (0.4, 0.45, 0.35), (0.75, 0.65, 0.5)])
            box(x - 0.85 + hanger * 0.1, 3.2, 0.65 + seeds.uniform(0, 0.25), x - 0.79 + hanger * 0.1, 3.65, 1.62, material('dress%.2f%.2f' % tone[:2], tone, 0.9))
    for a, b in ((-5.7, -0.9), (0.9, 5.7)):
        window(a, b, 0.08, 3.35, 0, 0.03)
    box(-5.7, 0.04, 3.28, 5.7, 0.07, 3.33, material('edge light', light=WHITE, strength=8))


def drugstore(seeds):
    shop_front('white')
    shop_room((0.6, 0.6, 0.56), (1, 0.98, 0.92), 210, 5, 3, (0.6, 0.6, 0.58))
    for part in range(4):
        shelf_unit(seeds, -5.6 + part * 2.85, -3.0 + part * 2.85, 3.2, 6, 2.2, 0.25)
    for x in (-5.4, -3.2, 1.4, 3.6):  # Baskets of goods in front of the shop.
        shelf_unit(seeds, x, x + 1.8, -0.6, 3, 1.25, 0.15)
    for x, y in ((-0.9, 1.2), (0.3, 2.2), (3.1, 1.4), (-3.4, 1.0)):
        person(seeds, x, y, 0.08)
    for part in range(9):  # Paper posters hanging.
        hue = seeds.choice([(1, 0.85, 0.05), (0.95, 0.15, 0.1), (1, 1, 1), (0.1, 0.5, 0.9)])
        x = -5.5 + part * 1.25
        box(x, 0.0, 2.65, x + 0.95, 0.01, 3.25, material('poster%.2f%.2f' % hue[:2], hue, 0.6, light=hue, strength=0.55))
        box(x + 0.1, -0.005, 2.9, x + 0.85, 0.0, 3.1, material('ink', (0.6, 0.02, 0.02), 0.6))


def sushi(seeds):
    shop_front('dark')
    shop_room((0.6, 0.48, 0.32), WARM, 300, 3.5, 0, (0.3, 0.22, 0.14))
    slats = material('slats', texture=find_texture('wood-066'), size=1.5, tint=(0.75, 0.5, 0.3), rough=0.45)
    for a, b in ((-5.7, -1.1), (1.3, 5.7)):
        box(a, 0.3, 0.9, b, 0.31, 3.2, material('paper', (0.95, 0.85, 0.68), 0.9, light=(1, 0.72, 0.42), strength=0.85))
        for bar in range(int((b - a) / 0.14) + 1):
            box(a + bar * 0.14, 0.05, 0.1, a + bar * 0.14 + 0.05, 0.14, 3.3, slats)
        for level in (0.85, 2.1, 3.15):
            box(a, 0.03, level, b, 0.1, level + 0.07, slats)
    window(-1.1, 1.3, 0.08, 2.75, 1, 0.06)
    box(-1.1, 0.05, 2.75, 1.3, 0.15, 3.35, slats)
    for part in range(4):
        curtain(-1.05 + part * 0.59, -0.5 + part * 0.59, 1.9, 2.75, -0.12, (0.05, 0.1, 0.32), 0.25)
    model(LAMPS + 'Pendant Lights/Modern Ceiling Lamp 01', 0.1, 1.6, 2.0, 0, height=0.9)
    for x in (-1.5, 1.75):
        lantern(x, -0.35, 2.3, 0.5, (1, 0.8, 0.5), 2.2)
    model(PLANTS + 'Potted Plant 02', -5.1, -0.4, 0.08, 0, height=1.2)
    model(PLANTS + 'Potted Plant 04', 5.0, -0.4, 0.08, 0, height=1.4)


def karaoke(seeds):
    shop_front('panels')
    shop_room((0.3, 0.1, 0.35), (1, 0.45, 0.75), 420, 4.5, 0, (0.08, 0.05, 0.1))
    for row in range(9):
        hue = [(1, 0.1, 0.45), (0.45, 0.2, 1), (0.05, 0.7, 1)][row % 3]
        for part in range(2):
            x0, x1 = (-5.7 + row * 0.13, -2.2 - row * 0.13) if part == 0 else (2.2 + row * 0.13, 5.7 - row * 0.13)
            z0, z1 = 0.25 + row * 0.13, 3.2 - row * 0.13
            if row % 2:
                continue
            look = material('tube%.2f' % hue[0], light=hue, strength=7)
            for a, b, c, d in ((x0, x1, z0, z0 + 0.035), (x0, x1, z1, z1 + 0.035), (x0, x0 + 0.035, z0, z1), (x1, x1 + 0.035, z0, z1)):
                box(a, 0.02, c, b, 0.06, d, look)
    for a, b in ((-5.7, -2.2), (2.2, 5.7)):
        box(a, 0.1, 0.08, b, 0.2, 3.35, material('gloss', (0.03, 0.02, 0.05), 0.12))
    for lamp in range(5):
        for step in range(4):
            ball(-1.6 + lamp * 0.8, 0.8 + step, 3.1 - 0.12 * (lamp % 2), 0.09, material('gold bulb', light=(1, 0.65, 0.3), strength=14))
    model(SEATS + 'Sofas & Couches/Sofa 02', 0, 3.6, 0.08, 0, width=2.6)
    box(-2.2, 4.3, 1.0, 2.2, 4.35, 2.6, material('big screen', light=(0.16, 0.34, 0.8), strength=0.9))


def electronics(seeds):
    shop_front('panels')
    shop_room((0.55, 0.57, 0.6), (0.95, 0.98, 1), 210, 5, 4, (0.6, 0.6, 0.62))
    for row in range(3):  # A wall of televisions.
        for part in range(8):
            x, z = -5.55 + part * 1.4, 0.75 + row * 0.85
            box(x, 3.6, z, x + 1.28, 3.66, z + 0.74, dark_look())
            a, b = seeds.choice([((0.1, 0.4, 1), (1, 0.4, 0.2)), ((0.1, 0.8, 0.5), (0.9, 0.9, 0.3)), ((0.9, 0.2, 0.5), (0.3, 0.3, 1)), ((0.2, 0.7, 1), (0.9, 0.95, 1))])
            for band in range(7):
                hue = tuple(a[i] + (b[i] - a[i]) * band / 6 for i in range(3))
                box(x + 0.03, 3.59, z + 0.03 + band * 0.097, x + 1.25, 3.6, z + 0.03 + (band + 1) * 0.097, material('tv%.2f%.2f%.2f' % hue, light=hue, strength=0.75))
    for x in (-4.6, -2.4, 2.4, 4.6):
        box(x - 0.9, 0.9, 0.08, x + 0.9, 1.6, 0.9, material('stand', (0.85, 0.85, 0.86), 0.35))
        things = ['Audio & Video/Radios & Portable Audio/Boombox', 'Audio & Video/Cameras/Camera 01', 'Computing/Computers/Classic Laptop', 'Audio & Video/Televisions/Television 01']
        for place in (-0.55, 0.3):
            model('Electronics & Appliances/' + seeds.choice(things), x + place, 1.2, 0.9, 0, height=0.4)
    for x, y in ((-3.4, 1.9), (0.1, 1.2), (1.2, 2.6), (3.6, 2.0)):
        person(seeds, x, y, 0.08)
    for part in range(10):
        hue = seeds.choice([(1, 0.85, 0.05), (0.95, 0.12, 0.1), (1, 1, 1)])
        box(-5.6 + part * 1.13, -0.02, 2.95, -4.65 + part * 1.13, -0.01, 3.32, material('poster%.2f%.2f' % hue[:2], hue, 0.6, light=hue, strength=0.7))


def wooden_house(seeds, kind):
    """The front of an old wooden house, 10 meters wide: a restaurant, a shop or a tea house."""
    wood = material('old wood', texture=find_texture('planks-021'), size=1.3, tint=(0.34, 0.22, 0.15), rough=0.6, bump=0.4)
    beam = material('beam', texture=find_texture('wood-066'), size=1.8, tint=(0.24, 0.14, 0.09), rough=0.55)
    clay = material('clay', texture=find_texture('paintedplaster-006'), size=4, tint=(0.62, 0.52, 0.4), rough=0.9)
    paper = material('paper', (0.95, 0.85, 0.68), 0.9, light=(1, 0.66, 0.34), strength=0.8)

    def lattice(x0, x1, z0, z1, step=0.13, lit=True):
        box(x0, 0.3, z0, x1, 0.31, z1, paper if lit else dark_look())
        for bar in range(int((x1 - x0) / step) + 1):
            box(x0 + bar * step, 0.02, z0, x0 + bar * step + 0.045, 0.1, z1, beam)
        for level in range(4):
            z = z0 + (z1 - z0) * level / 3
            box(x0, 0.0, z - 0.03, x1, 0.08, z + 0.03, beam)

    box(-5, 0.35, 2.9, 5, 0.4, 6, dark_look())
    # The upper floor.
    wall_around([(-4.4, -0.7, 3.95, 5.25), (0.7, 4.4, 3.95, 5.25)], -5, 5, 3.3, 6, clay, 0.05, 0.34)
    for a, b in ((-4.4, -0.7), (0.7, 4.4)):
        lattice(a, b, 3.95, 5.25, 0.17, seeds.random() < 0.75)
    if kind != 1:  # A balcony.
        box(-4.8, -0.55, 3.62, 4.8, 0.05, 3.72, beam)
        for level in (3.95, 4.2, 4.42):
            box(-4.8, -0.55, level, 4.8, -0.5, level + 0.05, beam)
        for post in range(9):
            box(-4.8 + post * 1.19, -0.56, 3.7, -4.73 + post * 1.19, -0.49, 4.46, beam)
    # The ground floor.
    if kind == 0:  # A restaurant: a low wall, windows, a bar behind.
        room(-4.9, 4.9, 0.1, 2.9, 3, (0.5, 0.32, 0.18), WARM, 240, True, (0.2, 0.13, 0.08))
        for a, b in ((-4.7, -1.2), (1.4, 4.7)):
            box(a, 0.03, 0, b, 0.2, 0.95, wood)
            window(a, b, 0.95, 2.6, 2, 0.06)
        for x in (-4, -2.6, 2.3, 3.7):
            person(seeds, x, 1.4, 0.1, None, True)
            lantern(x, 1.0, 2.3, 0.3, (1, 0.5, 0.18), 3)
        person(seeds, 0.5, 1.8, 0.1)
        for part in range(4):
            curtain(-1.15 + part * 0.63, -0.56 + part * 0.63, 1.7, 2.6, -0.1, (0.55, 0.05, 0.03), 0.2)
        hue = (1, 0.16, 0.05)
    elif kind == 1:  # A shop, open on the street.
        room(-4.9, 4.9, 0.1, 2.9, 3.2, (0.55, 0.42, 0.28), WHITE, 260, True, (0.3, 0.22, 0.15))
        shelf_unit(seeds, -4.6, -1.3, 2.4, 5, 2.1, 0.35)
        shelf_unit(seeds, 1.3, 4.6, 2.4, 5, 2.1, 0.35)
        for x in (-4.4, -2.5, 1.2, 3.1):
            box(x, 0.2, 0.1, x + 1.5, 1.0, 0.75, wood)
            packets(seeds, x + 0.05, x + 1.45, 0.3, 0.75, 0.22)
            packets(seeds, x + 0.05, x + 1.45, 0.6, 0.85, 0.24)
        person(seeds, 0.2, 1.6, 0.1)
        for part in range(8):
            curtain(-4.7 + part * 1.18, -3.6 + part * 1.18, 2.35, 2.75, -0.08, (0.75, 0.68, 0.5), 0.2)
        hue = (1, 0.75, 0.45)
    else:  # A tea house.
        lattice(-4.7, -1.0, 0.5, 2.7)
        lattice(1.2, 4.7, 0.5, 2.7)
        for a, b in ((-4.7, -1.0), (1.2, 4.7)):
            box(a, 0.02, 0, b, 0.2, 0.5, wood)
        room(-1.0, 1.2, 0.1, 2.9, 3, (0.5, 0.36, 0.2), WARM, 130, True, (0.24, 0.16, 0.1))
        model(PLANTS + 'Potted Plant 04', 0.1, 1.8, 0.1, 0, height=1.3)
        for part in range(3):
            curtain(-0.95 + part * 0.72, -0.29 + part * 0.72, 1.75, 2.65, -0.1, (0.07, 0.12, 0.36), 0.22)
        model(PLANTS + 'Potted Plant 02', 1.7, -0.4, 0, 0, height=1.0)
        hue = (1, 0.8, 0.5)
    for x in (-4.95, -1.1, 1.3, 4.95):
        box(x - 0.09, -0.02, 0, x + 0.09, 0.2, 6, beam)
    for level in (0, 2.85, 3.3, 5.7):
        box(-5, -0.05, level, 5, 0.2, level + 0.16, beam)
    for x in (-3.6, -2.2, 2.5, 3.9) if kind == 0 else (-1.4, 1.6):
        lantern(x, -0.35, 2.45, 0.44, hue, 2.6)
        area_light(x, -0.4, 2.2, 0.3, 0.3, hue, 16)


# ---------------------------------------------------------------- pictures: name, front, wall, number of the seed, shop
BUILDINGS = [
    ('konbini', flats, 'beige', 3, konbini), ('ramen', shaft, 'brick', 5, ramen), ('arcade', offices, 'dark', 8, arcade), ('books', offices, 'green', 12, books),
    ('cafe', offices, 'concrete', 21, cafe), ('boutique', curtain_wall, 'panels', 34, boutique), ('drugstore', flats, 'white', 41, drugstore),
    ('sushi', flats, 'plaster', 55, sushi), ('karaoke', shaft, 'dark', 60, karaoke), ('electronics', curtain_wall, 'white', 71, electronics)]


def render(name, width, tall, pixels_wide, base=0):
    scene = bpy.context.scene
    data = bpy.data.cameras.new('camera')
    data.type, data.ortho_scale, data.sensor_fit = 'ORTHO', width, 'HORIZONTAL'
    camera = bpy.data.objects.new('camera', data)
    camera.location, camera.rotation_euler = (0, -30, base + tall / 2), (math.pi / 2, 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera
    world = bpy.data.worlds.new('night')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.06, 0.13, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
    scene.world = world
    scene.render.engine = 'CYCLES'
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = SAMPLES, True, 6
    scene.cycles.sample_clamp_indirect = 4
    # The game has its own tone mapping.
    scene.view_settings.view_transform, scene.view_settings.look = 'Standard', 'None'
    scene.render.resolution_x, scene.render.resolution_y = pixels_wide, round(pixels_wide * tall / width)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = os.path.join(OUTPUT, name + '.png')
    bpy.ops.render.render(write_still=True)


for kind in range(3):
    if len(sys.argv) > 3 and 'house-%d' % kind not in sys.argv[3:]:
        continue
    reset()
    wooden_house(random.Random(kind + 90), kind)
    area_light(0, -6, 1, 10, 2, WARM, 260, (0, 1, 0.3))
    area_light(0, -14, 5, 14, 8, (0.35, 0.42, 0.9), 220, (0, 1, 0))
    render('house-%d' % kind, 10, 6, 768)
for name, front, wall, number, shop in BUILDINGS:
    for part in ('shop', 'front', 'side'):
        if len(sys.argv) > 3 and name + '-' + part not in sys.argv[3:]:
            continue
        reset()
        seeds = random.Random(number)
        if part == 'shop':
            shop(seeds)
            area_light(0, -5, 3.5, 12, 2, WARM, 120, (0, 1, -0.2))
            for color, x in ((PINK, -6), (CYAN, 6)):
                area_light(x, -4, 2, 2, 3, color, 60, (-x * 0.1, 1, 0.1))
            render(name + '-shop', WIDTH, SHOP_HEIGHT, 1024)
        else:
            width = WIDTH if part == 'front' else SIDE_WIDTH
            (front if part == 'front' else side_wall)(seeds, wall, width, FLOORS)
            street_glow(FLOORS * FLOOR, seeds, 1 if part == 'front' else 0.35)
            render(name + '-' + part, width, FLOORS * FLOOR, 512 if part == 'front' else 256)
