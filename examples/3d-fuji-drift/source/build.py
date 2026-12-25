#!/usr/bin/env python3
"""Builds 3d-fuji-drift.json from the maps (data/map.json, data/pass.json and data/neon.json), the models and the extensions.

The project can be edited in GDevelop: this script is only needed to import the maps again.
usage: python3 source/build.py [path of the GDevelop-extensions repository]
"""
import copy
import json
import math
import os
import struct
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXTENSIONS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '..', '..', '..', 'GDevelop-extensions')
# Pixels by unit of the original map: a meter is 20 pixels.
SCALE = 17.265
SLUG = '3d-fuji-drift'
map_data = json.load(open(os.path.join(HERE, 'data', 'map.json')))
pass_data = json.load(open(os.path.join(HERE, 'data', 'pass.json')))
neon_data = json.load(open(os.path.join(HERE, 'data', 'neon.json')))

resources = {}


def resource(name, kind='image'):
    path = 'assets/' + name
    if path not in resources:
        assert os.path.exists(os.path.join(ROOT, path)), path
        resources[path] = {'file': path, 'kind': kind, 'metadata': '', 'name': path, 'userAdded': False}
        if kind == 'image':
            resources[path]['smoothed'] = True
    return path


def stable_id(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'fuji-drift/' + '/'.join(map(str, parts))))


def model_bounds(name):
    """The box of a .glb file, with the transformations of its nodes."""
    data = open(os.path.join(ROOT, 'assets', name), 'rb').read()
    gltf = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
    low, high = [math.inf] * 3, [-math.inf] * 3
    for node in gltf['nodes']:
        if 'mesh' not in node:
            continue
        scale, move = node.get('scale', [1, 1, 1]), node.get('translation', [0, 0, 0])
        assert 'matrix' not in node and node.get('rotation', [0, 0, 0, 1]) == [0, 0, 0, 1], name
        for primitive in gltf['meshes'][node['mesh']]['primitives']:
            accessor = gltf['accessors'][primitive['attributes']['POSITION']]
            divisor = {5122: 32767, 5120: 127}.get(accessor['componentType'], 1) if accessor.get('normalized') else 1
            for axis in range(3):
                for value in (accessor['min'][axis], accessor['max'][axis]):
                    value = value / divisor * scale[axis] + move[axis]
                    low[axis], high[axis] = min(low[axis], value), max(high[axis], value)
    return low, high


# ---------------------------------------------------------------- objects

object_sizes = {}


class Place:
    """Where objects and instances are added: a scene, or what is shared by all the scenes."""

    def __init__(self, name):
        self.name, self.objects, self.instances, self.folders = name, [], [], {}


SHARED, MENU, NORTH_SHORE, MOMIJI_PASS, NEON_BAY = Place(''), Place('Menu'), Place('North Shore'), Place('Momiji Pass'), Place('Neon Bay')
TRACK_PLACES = (NORTH_SHORE, MOMIJI_PASS, NEON_BAY)
current = SHARED


def go_to(place_to_fill):
    global current
    current = place_to_fill


def add_object(folder, data):
    data = {'assetStoreId': '', 'variables': [], 'effects': [], 'behaviors': [], **data,
            'persistentUuid': stable_id('object', *([current.name] if current.name else []), data['name'])}
    current.objects.append(data)
    current.folders.setdefault(folder, []).append(data['name'])
    return data


def physics(body_type='Static', shape='Box', friction=0.5, **options):
    return {'name': 'Physics3D', 'type': 'Physics3D::Physics3DBehavior', 'object3D': 'Object3D', 'bodyType': body_type,
            'bullet': False, 'fixedRotation': False, 'shape': shape, 'meshShapeResourceName': '', 'shapeOrientation': 'Z',
            'shapeDimensionA': 0, 'shapeDimensionB': 0, 'shapeDimensionC': 0, 'shapeOffsetX': 0, 'shapeOffsetY': 0,
            'shapeOffsetZ': 0, 'massCenterOffsetX': 0, 'massCenterOffsetY': 0, 'massCenterOffsetZ': 0,
            'massOverride': 0, 'density': 1, 'friction': friction, 'restitution': 0, 'linearDamping': 0.1,
            'angularDamping': 0.1, 'gravityScale': 1, 'layers': 17 if body_type == 'Dynamic' else 1,
            'masks': 17 if body_type == 'Dynamic' else 1, **options}


def add_model(folder, name, file, scale=SCALE, behaviors=(), material='StandardWithoutMetalness', shadow=True):
    low, high = model_bounds(file)
    # Models stand on Y in their file: they are stood up along Z.
    width, height, depth = [(high[axis] - low[axis]) * scale for axis in (0, 2, 1)]
    object_sizes[name] = (width, height, depth)
    return add_object(folder, {
        'name': name, 'type': 'Scene3D::Model3DObject', 'behaviors': list(behaviors), 'animations': [],
        'content': {'modelResourceName': resource(file, 'model3D'), 'width': width, 'height': height, 'depth': depth,
                    'rotationX': 90, 'rotationY': 0, 'rotationZ': 0, 'keepAspectRatio': True, 'materialType': material,
                    'originLocation': 'ModelOrigin', 'centerLocation': 'ModelOrigin', 'animations': [],
                    'crossfadeDuration': 0, 'isCastingShadow': shadow, 'isReceivingShadow': True}})


def add_custom(folder, name, object_type, content, behaviors=()):
    return add_object(folder, {'name': name, 'type': object_type, 'variant': '', 'content': content,
                               'behaviors': list(behaviors)})


def place(name, x, y, z=0, angle=0, size=None, layer='', z_order=1, locked=True, opacity=255):
    width, height, depth = size or (0, 0, 0)
    instances = current.instances
    instances.append({
        'angle': round(angle, 2), 'customSize': bool(size), 'width': width, 'height': height, 'depth': depth,
        'keepRatio': True, 'layer': layer, 'locked': locked, 'sealed': False, 'name': name,
        'persistentUuid': stable_id('instance', current.name, len(instances), name), 'x': round(x, 2), 'y': round(y, 2),
        'z': round(z, 2), 'zOrder': z_order, 'rotationX': 0, 'rotationY': 0, 'opacity': opacity,
        'numberProperties': [], 'stringProperties': [], 'initialVariables': []})
    if not size:
        # The default size of 3D objects is only used when the instance has no depth.
        del instances[-1]['depth']
    return instances[-1]


def place_on_map(name, x, y, z, yaw=0, **options):
    """Place an object from its position in the original game, where Y is the height and Z goes south."""
    return place(name, x * SCALE, z * SCALE, y * SCALE, -math.degrees(yaw), **options)


for script in ('world_north_shore.py', 'world_momiji_pass.py', 'world_neon_bay.py', 'game.py'):
    exec(compile(open(os.path.join(HERE, script)).read(), script, 'exec'))
