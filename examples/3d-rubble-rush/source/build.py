"""Builds the GDevelop project of Rubble Rush (../3d-rubble-rush.json).

Starts from the GDevelop "first person shooter" starter (player controller,
pointer lock, crosshair, 3D particles, camera shake extensions), then adds the
city (Building objects), the Destruction, Destructible buildings and helper
extensions (extensions.py, engine/*.js, buildings/*.js), the HUD, the touch controls,
the title scene, the scene events and the gameplay tests (tests/*.js).

Models, sounds, particle presets and the title menu and pause dialog are
copied from the GDevelop-assets repository: set GDEVELOP_ASSETS to its
"assets/public" folder if it is not cloned next to GDevelop-examples.
The extensions of the menus and of the touch controls come from the
GDevelop-extensions repository: set GDEVELOP_EXTENSIONS to its "extensions"
folder if it is not cloned next to GDevelop-examples.
"""
import copy, json, os, shutil, sys, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
EXAMPLES = os.path.dirname(GAME)
STARTER = os.path.join(EXAMPLES, 'starting-first-person-shooter')
ASSETS_SRC = os.environ.get('GDEVELOP_ASSETS') or os.path.join(
    os.path.dirname(os.path.dirname(EXAMPLES)), 'GDevelop-assets', 'assets', 'public')
EXTENSIONS_SRC = os.environ.get('GDEVELOP_EXTENSIONS') or os.path.join(
    os.path.dirname(os.path.dirname(EXAMPLES)), 'GDevelop-extensions', 'extensions')
BASE = os.path.join(STARTER, 'starting-first-person-shooter.json')
sys.path.insert(0, HERE)
from glb_bounds import bounds  # noqa: E402
import extensions  # noqa: E402

base = json.load(open(BASE))
project = copy.deepcopy(base)
# Ids derived from a counter: a rebuild gives the same ids, so the project only changes where the sources do.
_uid_count = [0]


def uid():
    _uid_count[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'rubble-rush/%d' % _uid_count[0]))

# ------------------------------------------------------------------ resources
resources = []
res_names = set()


def add_resource(name, file, kind, **extra):
    if name in res_names:
        return name
    res_names.add(name)
    r = {'file': file, 'kind': kind, 'metadata': '', 'name': name, 'userAdded': True, 'alwaysLoaded': False}
    if kind == 'image':
        r['smoothed'] = True
    if kind == 'audio':
        r['preloadAsMusic'] = False
        r['preloadAsSound'] = True
        r['preloadInCache'] = False
    r.update(extra)
    resources.append(r)
    return name


def copy_asset(src_rel, dst_rel):
    src = os.path.join(ASSETS_SRC, src_rel)
    dst = os.path.join(GAME, dst_rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
        shutil.copyfile(src, dst)
    return dst_rel


# Starter assets kept: crosshair images, particle glow, floating joystick.
for f in ['Classic Crosshair Center.png', 'Classic Crosshair Arm.png', 'Classic Crosshair Hit Marker.png', 'LightGlow.png',
          'Flat dark joystick border.png', 'Flat dark joystick thumb.png']:
    shutil.copyfile(os.path.join(STARTER, 'assets', f), os.path.join(GAME, 'assets', f))
    add_resource(f, 'assets/' + f, 'image')

for f in sorted(os.listdir(os.path.join(GAME, 'assets', 'gen'))):
    # Blocks change their faces at runtime: these images must always be loaded.
    add_resource('gen/' + f, 'assets/gen/' + f, 'image', alwaysLoaded=True)

# Materials of the destructible pieces: loaded in texture arrays by the engine.
for f in sorted(os.listdir(os.path.join(GAME, 'assets', 'mat'))):
    add_resource('mat/' + os.path.splitext(f)[0], 'assets/mat/' + f, 'image', alwaysLoaded=True)

for f in ['Smoke.png']:
    copy_asset('3D Particles/' + f, 'assets/particles/' + f)
    add_resource(f, 'assets/particles/' + f, 'image')

SKY = 'Partly Cloudy Day'
for face in ['Front', 'Back', 'Left', 'Right', 'Top', 'Bottom']:
    copy_asset('3D Skyboxes/%s_%s.jpg' % (SKY, face), 'assets/sky/%s.jpg' % face)
    add_resource('sky/' + face, 'assets/sky/%s.jpg' % face, 'image')

SOUNDS = {
    'Explosion1': 'Western FPS 2D/Sound/Explosion 1.aac',
    'Explosion2': 'Western FPS 2D/Sound/Explosion 2.aac',
    'Explosion3': 'Western FPS 2D/Sound/Explosion 3.aac',
    'Impact': 'Western FPS 2D/Sound/Impact 1.aac',
    'CannonShot': 'Western FPS 2D/Sound/Gun 4.aac',
    'Impact2': 'Western FPS 2D/Sound/Impact 2.aac',
}
for name, src in SOUNDS.items():
    add_resource(name, copy_asset(src, 'assets/sfx/' + os.path.basename(src)), 'audio')
for name, f in [('Laser', 'laser_loop.wav'), ('RocketLaunch', 'rocket_launch.wav'), ('Rumble', 'rumble.wav'),
                ('Beep', 'beep.wav'), ('Plant', 'plant.wav')]:
    add_resource(name, 'assets/sfx/' + f, 'audio')

for name, src in [('HudFont', 'Open Font License/Roboto-Bold.ttf'), ('TitleFont', 'Open Font License/Goldman-Bold.ttf')]:
    add_resource(name, copy_asset(src, 'assets/fonts/' + os.path.basename(src)), 'font')

# Title menu and pause dialog of the asset store ("Glossy Casual" style): their object, their variants
# (the look of the menu and of its buttons) and their images and font.
ui_variants = {}


def ui_asset(path):
    asset = json.load(open(os.path.join(ASSETS_SRC, path)))['objectAssets'][0]
    folder_rel = os.path.dirname(path)
    for r in asset['resources']:
        add_resource(r['name'], copy_asset(os.path.join(folder_rel, r['file']), 'assets/ui/' + r['file']), r['kind'])
    for v in asset['variants']:
        ui_variants.setdefault(v['objectType'], {})[v['variant']['name']] = v['variant']
    return asset['object']


TITLE_MENU = ui_asset('Title menus/Glossy Casual UI/Glossy Casual Side Title Menu.asset.json')
PAUSE_DIALOG = ui_asset('Pause dialogs/Glossy Casual UI/Glossy Casual Pause Dialog.asset.json')
UI_BUTTON_VARIANT = 'Glossy Casual Red Button'

# ------------------------------------------------------------------ objects
objects = []
folder = []


def add_object(obj, folder_name=None):
    obj.setdefault('assetStoreId', '')
    obj.setdefault('persistentUuid', uid())
    obj.setdefault('variables', [])
    obj.setdefault('effects', [])
    obj.setdefault('behaviors', [])
    objects.append(obj)
    folder.append((folder_name, obj['name']))
    return obj


def physics(body_type='Static', shape='Box', density=1.0, friction=0.5, restitution=0.05, damping=0.1, layers=17, masks=17, **extra):
    b = {'name': 'Physics3D', 'type': 'Physics3D::Physics3DBehavior', 'object3D': 'Object3D', 'bodyType': body_type,
         'bullet': False, 'fixedRotation': False, 'shape': shape, 'meshShapeResourceName': '', 'shapeOrientation': 'Z',
         'shapeDimensionA': 0, 'shapeDimensionB': 0, 'shapeDimensionC': 0, 'shapeOffsetX': 0, 'shapeOffsetY': 0,
         'shapeOffsetZ': 0, 'massCenterOffsetX': 0, 'massCenterOffsetY': 0, 'massCenterOffsetZ': 0, 'massOverride': 0,
         'density': density, 'friction': friction, 'restitution': restitution, 'linearDamping': damping,
         'angularDamping': damping, 'gravityScale': 1, 'layers': layers, 'masks': masks}
    b.update(extra)
    return b


def cube(name, texture, w, h, d, behaviors=(), shadow=True, receive=True, repeat=False, tile=1.0,
         faces=None, material='StandardWithoutMetalness', transparent=False, tint='255;255;255'):
    faces = faces or {}
    content = {'width': w, 'height': h, 'depth': d, 'enableTextureTransparency': transparent,
               'facesOrientation': 'Z', 'backFaceUpThroughWhichAxisRotation': 'X', 'materialType': material,
               'isCastingShadow': shadow, 'isReceivingShadow': receive, 'tileScale': tile, 'tint': tint}
    for face in ['front', 'back', 'left', 'right', 'top', 'bottom']:
        content[face + 'FaceResourceName'] = faces.get(face, texture)
        content[face + 'FaceVisible'] = True
        content[face + 'FaceResourceRepeat'] = repeat
    return add_object({'name': name, 'type': 'Scene3D::Cube3DObject', 'behaviors': list(behaviors), 'content': content})


model_sizes = {}


def model(name, src, scale, rot_z=0, behaviors=(), shadow=True, receive=True, center='ObjectCenter',
          origin='ModelOrigin', rot_x=90, rot_y=0, folder_name=None):
    dst = copy_asset(src, 'assets/models/' + os.path.basename(src))
    res = add_resource('models/' + os.path.basename(src), dst, 'model3D')
    lo, hi = bounds(os.path.join(ASSETS_SRC, src))
    sx, sy, sz = [(h - l) * scale for l, h in zip(lo, hi)]
    # Kenney models are Y-up: rotationX 90 puts them Z-up; rotationZ +-90 turns them along X.
    if rot_x == 90 and rot_z in (90, -90):
        w, hh, d = sz, sx, sy
    elif rot_x == 90:
        w, hh, d = sx, sz, sy
    else:
        w, hh, d = sx, sy, sz
    model_sizes[name] = (w, hh, d)
    return add_object({'name': name, 'type': 'Scene3D::Model3DObject', 'behaviors': list(behaviors), 'content': {
        'centerLocation': center, 'crossfadeDuration': 0, 'width': round(w, 2), 'height': round(hh, 2),
        'depth': round(d, 2), 'isCastingShadow': shadow, 'isReceivingShadow': receive, 'keepAspectRatio': True,
        'materialType': 'StandardWithoutMetalness', 'modelResourceName': res, 'originLocation': origin,
        'rotationX': rot_x, 'rotationY': rot_y, 'rotationZ': rot_z, 'animations': []}}, folder_name)


def particle_asset(name, asset_file, overrides=None, image=None):
    a = json.load(open(os.path.join(ASSETS_SRC, '3D Particles', asset_file + '.asset.json')))
    o = copy.deepcopy(a['objectAssets'][0]['object'])
    o['name'] = name
    o['content'].update(overrides or {})
    sprite = o['childrenContent']['Particle']['animations'][0]['directions'][0]['sprites'][0]
    if image:
        sprite['image'] = image
    if sprite['image'] not in res_names:
        add_resource(sprite['image'], 'assets/particles/' + sprite['image'], 'image')
    o['variant'] = ''
    return add_object(o, 'Effects')


def sprite(name, images, folder_name='HUD'):
    """images: list of (animation name, resource)."""
    anims = []
    for anim_name, res in images:
        anims.append({'name': anim_name, 'useMultipleDirections': False, 'directions': [{
            'looping': False, 'timeBetweenFrames': 0.08, 'sprites': [{
                'hasCustomCollisionMask': False, 'image': res, 'points': [],
                'originPoint': {'name': 'origine', 'x': 0, 'y': 0},
                'centerPoint': {'automatic': True, 'name': 'centre', 'x': 0, 'y': 0},
                'customCollisionMask': []}]}]})
    return add_object({'name': name, 'type': 'Sprite', 'updateIfNotVisible': False,
                       'adaptCollisionMaskAutomatically': True, 'animations': anims}, folder_name)


def panel(name, texture, margin=14, folder_name='HUD'):
    return add_object({'name': name, 'type': 'PanelSpriteObject::PanelSprite', 'texture': texture, 'tiled': False,
                       'width': 96, 'height': 96, 'leftMargin': margin, 'rightMargin': margin,
                       'topMargin': margin, 'bottomMargin': margin}, folder_name)


def text(name, value, size, color='255;255;255', font='HudFont', align='left', bold=False, outline=False,
         shadow=True, folder_name='HUD'):
    return add_object({'name': name, 'type': 'TextObject::Text', 'content': {
        'bold': bold, 'italic': False, 'smoothed': True, 'underlined': False, 'text': value, 'font': font,
        'textAlignment': align, 'verticalTextAlignment': 'top', 'characterSize': size, 'lineHeight': 0,
        'color': color, 'isOutlineEnabled': outline, 'outlineColor': '0;0;0', 'outlineThickness': 3,
        'isShadowEnabled': shadow, 'shadowColor': '0;0;0', 'shadowOpacity': 140, 'shadowAngle': 90,
        'shadowDistance': 2, 'shadowBlurRadius': 3}}, folder_name)


base_objects = {o['name']: o for o in base['layouts'][0]['objects']}

# Player: the starter's first person controller: keyboard and mouse, or the joystick of the touch controls
# (a drag on the right of the screen aims, as the mouse does).
player = copy.deepcopy(base_objects['Player'])
player['behaviors'] = [b for b in player['behaviors'] if b['type'] != 'SpriteMultitouchJoystick::FirstPersonMultitouchMapper']
for b in player['behaviors']:
    if b['type'] == 'Physics3D::PhysicsCharacter3D':
        b.update({'jumpHeight': 130, 'forwardSpeedMax': 380, 'sidewaysSpeedMax': 340, 'forwardAcceleration': 1400,
                  'sidewaysAcceleration': 1400, 'forwardDeceleration': 2200, 'sidewaysDeceleration': 2200,
                  'gravity': 1100, 'fallingSpeedMax': 900, 'stairHeightMax': 26, 'canBePushed': False})
    if b['type'] == 'MousePointerLock::FirstPersonPointerMapper':
        b.update({'HorizontalSpeed': 90, 'VerticalSpeed': 75, 'VerticalAngleMin': -85, 'VerticalAngleMax': 85, 'OffsetZ': 0})
# The player is a first person capsule: it is never seen, and must not cast a shadow in front of the camera.
for face in ['front', 'back', 'left', 'right', 'top', 'bottom']:
    player['content'][face + 'FaceVisible'] = False
    player['content'][face + 'FaceResourceName'] = 'gen/white.png'
player['content']['isCastingShadow'] = False
# Gamepad: the left stick walks, A jumps, the right stick turns the camera.
player['behaviors'] += [
    {'name': 'Shooter3DGamepadMapper', 'type': 'Gamepads::Shooter3DGamepadMapper', 'PhysicsCharacter3D': 'PhysicsCharacter3D',
     'GamepadIdentifier': 1, 'WalkStick': 'Left', 'CameraStick': 'Right', 'JumpButton': 'A or Cross'},
    {'name': 'FirstPersonGamepadMapper', 'type': 'Gamepads::FirstPersonGamepadMapper', 'Object3D': 'Object3D',
     'GamepadIdentifier': 1, 'CameraStick': 'Right', 'HorizontalRotationSpeedMax': 180, 'HorizontalRotationAcceleration': 540,
     'HorizontalRotationDeceleration': 1080, 'VerticalRotationSpeedMax': 120, 'VerticalRotationAcceleration': 360,
     'VerticalRotationDeceleration': 720, 'VerticalAngleMin': -85, 'VerticalAngleMax': 85, 'OffsetZ': 0},
]
add_object(player, 'World')
crosshair = copy.deepcopy(base_objects['Crosshair'])
crosshair['content'].update({'Color': '255;255;255', 'TargetColor': '255;120;60', 'MaxSpread': 14})
add_object(crosshair, 'HUD')

# The Destruction extension reads the material images of the pieces: these objects, never placed, make the scene
# load them.
MAT_IMAGES = sorted('mat/' + os.path.splitext(f)[0] for f in os.listdir(os.path.join(GAME, 'assets', 'mat')))
for k in range(0, len(MAT_IMAGES), 6):
    names = (MAT_IMAGES[k:k + 6] * 6)[:6]
    cube('MaterialPalette%d' % (k // 6 + 1), names[0], 10, 10, 10,
         faces={f: n for f, n in zip(['front', 'back', 'left', 'right', 'top', 'bottom'], names)})
    folder[-1] = ('Technical', 'MaterialPalette%d' % (k // 6 + 1))
cube('Ground', 'gen/asphalt.png', 18000, 18000, 60, [physics('Static', friction=0.9)], shadow=False, repeat=True, tile=0.25)
folder[-1] = ('World', 'Ground')
# Sidewalks are drawn by the Destruction extension, with the pieces (one draw call for all of them): they never
# break, and debris land on them.
DESTRUCTIBLE_SIDEWALK = {'name': 'Destructible', 'type': 'Destruction::Destructible', 'Material': 'sidewalk',
                         'Breakable': False, 'GroundForDebris': True, 'PartSize': 2, 'Strength': 0, 'Density': 0,
                         'FragmentSize': 0, 'SidewaysReach': 0, 'HangingReach': 0}
cube('Sidewalk', 'gen/sidewalk.png', 100, 100, 8, [physics('Static', friction=0.9), DESTRUCTIBLE_SIDEWALK], shadow=False,
     repeat=True, tile=0.6,
     faces={'left': 'gen/concrete.png', 'right': 'gen/concrete.png', 'top': 'gen/concrete.png', 'bottom': 'gen/concrete.png'})
folder[-1] = ('World', 'Sidewalk')
def destructible(material, part_size, **properties):
    """The Destructible behavior: the box becomes pieces of the material, in parts of about part_size meters."""
    behavior = {'name': 'Destructible', 'type': 'Destruction::Destructible', 'Material': material, 'Breakable': True,
                'GroundForDebris': False, 'PartSize': part_size, 'Strength': 0, 'Density': 0, 'FragmentSize': 0,
                'SidewaysReach': 0, 'HangingReach': 0}
    behavior.update(properties)
    return behavior


# 3D boxes made destructible with the behavior (in the editor, they show their own textures).
cube('BrickWall', 'mat/brick', 160, 22, 88, [destructible('brickWall', 0.5)], repeat=True, tile=0.5)
folder[-1] = ('Destructible boxes', 'BrickWall')
cube('ConcreteBarrier', 'mat/concrete', 130, 26, 40, [destructible('concreteWall', 0.65)], repeat=True, tile=0.5)
folder[-1] = ('Destructible boxes', 'ConcreteBarrier')
cube('WoodCrate', 'mat/wood', 40, 40, 40, [destructible('wood', 0.4, FragmentSize=0.2)], repeat=True, tile=0.5)
folder[-1] = ('Destructible boxes', 'WoodCrate')
cube('RoadLine', 'gen/road_dashes.png', 220, 10, 1, shadow=False, repeat=True)
folder[-1] = ('World', 'RoadLine')
cube('Crosswalk', 'gen/crosswalk.png', 100, 100, 1, shadow=False, repeat=False)
folder[-1] = ('World', 'Crosswalk')
cube('Boundary', 'gen/dark.png', 100, 100, 100, [physics('Static')], shadow=False)
folder[-1] = ('World', 'Boundary')

CAR_SCALE = 80
CARS = [('CarSedan', '3D Cars/Sedan.glb'), ('CarTaxi', '3D Cars/Taxi.glb'), ('CarPolice', '3D Cars/Police.glb'),
        ('CarVan', '3D Cars/Van.glb'), ('CarSuv', '3D Cars/Suv.glb'), ('CarTruck', '3D Cars/Truck.glb'),
        ('CarHatch', '3D Cars/Hatchback Sports.glb'), ('CarDelivery', '3D Cars/Delivery.glb')]
# Blasts push and damage the cars: at 0 health they are wrecked (with a blast) and the events replace them by a wreck.
WRECKABLE_CAR = {'name': 'Wreckable', 'type': 'Destruction::Wreckable', 'Health': 140, 'ExplosionRadius': 70}
for name, src in CARS:
    model(name, src, CAR_SCALE, rot_z=90, behaviors=[physics('Dynamic', density=3.0, friction=0.7, damping=0.3),
                                                    dict(WRECKABLE_CAR)], folder_name='Cars')
model('CarWreck', '3D Toon Shooter/Prop/Debris Broken Car.glb', 38, rot_z=90,
      behaviors=[physics('Dynamic', density=3.0, friction=0.8, damping=0.3)], folder_name='Cars')

model('StreetLight', '3D City Kit (Roads)/Light Square.glb', 560, rot_z=0, folder_name='Props')
model('TrafficLight', '3D City Kit (Roads)/Lights/Traffic Light.glb', 520, rot_z=0, folder_name='Props')
model('Tree', '3D City Kit (Suburban)/Nature/Tree Large.glb', 420, rot_z=0,
      behaviors=[physics('Static', shape='Capsule', shapeDimensionA=10)], folder_name='Props')
model('Cone', '3D Cars/Cone.glb', 70, behaviors=[physics('Dynamic', density=0.5)], folder_name='Props')
model('Dumpster', '3D City Kit (Roads)/Props/Dumpster.glb', 420, rot_z=90, behaviors=[physics('Dynamic', density=2.0)],
      folder_name='Props')

model('Rocket', '3D Blaster Kit/Projectile/Bullet Foam Tip Thick.glb', 700, rot_z=90, shadow=False, folder_name='Weapons')
objects[-1]['variables'] = [{'name': n, 'type': 'number', 'value': v} for n, v in
                            [('DirectionX', 0), ('DirectionY', 0), ('DirectionZ', 0), ('Life', 3)]]
# A charge sticks on the piece it is planted on: it falls with it.
model('Charge', '3D Blaster Kit/Weapon/Grenade B.glb', 150, shadow=False, folder_name='Weapons',
      behaviors=[{'name': 'StuckOnPiece', 'type': 'Destruction::StuckOnPiece', 'Margin': 0}])
objects[-1]['variables'] = [{'name': 'Armed', 'type': 'boolean', 'value': False},
                            {'name': 'Fuse', 'type': 'number', 'value': 0}]
# First person weapons, drawn on the "Gun Layer" with its own camera.
for name, src, scale in [('ViewRocket', '3D Blaster Kit/Weapon/Blaster H.glb', 900),
                         ('ViewCutter', '3D Blaster Kit/Weapon/Blaster P.glb', 760),
                         ('ViewCharge', '3D Blaster Kit/Weapon/Grenade A.glb', 900),
                         ('ViewCannon', '3D Blaster Kit/Weapon/Blaster O.glb', 760)]:
    model(name, src, scale, rot_x=0, rot_y=0, shadow=False, receive=False, center='ObjectCenter', folder_name='Weapons')

particle_asset('Explosion', 'Big Explosion', {'StartSpeedMin': 250, 'StartSpeedMax': 560, 'StartSizeMin': 70, 'StartSizeMax': 110})
particle_asset('ExplosionSmoke', 'Explosion with Smoke and Sparks', {'StartColor': '90;86;80', 'EndColor': '150;145;138', 'Blending': 'Normal',
               'StartOpacity': 200, 'EndScale': 3.2, 'LifespanMin': 1.4, 'LifespanMax': 2.4, 'Flow': 600, 'Duration': 0.12,
               'StartSpeedMin': 60, 'StartSpeedMax': 200, 'Gravity': -40}, image='Smoke.png')
particle_asset('Dust', 'Dust Puff', {'StartSizeMin': 30, 'StartSizeMax': 60, 'EndScale': 3, 'LifespanMin': 1.2,
               'LifespanMax': 2.2, 'StartSpeedMin': 40, 'StartSpeedMax': 130, 'Flow': 700, 'Duration': 0.05,
               'StartOpacity': 140})
particle_asset('Sparks', 'Impact Sparks', {'Flow': 900, 'Duration': 0.04, 'StartSpeedMin': 200, 'StartSpeedMax': 520, 'SpayConeAngle': 90})
particle_asset('MuzzleFlash', 'Muzzle Flash')
particle_asset('RocketTrail', 'Smoke', {'Flow': 90, 'LifespanMin': 0.7, 'LifespanMax': 1.2, 'StartSizeMin': 18,
               'StartSizeMax': 28, 'EndScale': 3.5, 'StartColor': '230;225;215', 'EndColor': '160;160;160',
               'StartSpeedMin': 5, 'StartSpeedMax': 20, 'Gravity': -10, 'ShouldAutodestruct': False, 'Duration': 0})
# Smoke left behind by falling sections of buildings.
particle_asset('DebrisSmoke', 'Smoke', {'Duration': 0.35, 'ShouldAutodestruct': True, 'Flow': 70, 'StartSizeMin': 70,
               'StartSizeMax': 120, 'EndScale': 2.6, 'StartColor': '150;140;128', 'EndColor': '185;180;172',
               'StartOpacity': 150, 'LifespanMin': 1.8, 'LifespanMax': 2.8, 'StartSpeedMin': 15, 'StartSpeedMax': 45,
               'SpayConeAngle': 80, 'Gravity': -20, 'ZoneRadius': 40})
particle_asset('Fire', 'Red Flame', {'Duration': 7, 'StartSizeMin': 50, 'StartSizeMax': 80, 'StartColor': '255;170;60',
               'EndColor': '200;40;0', 'Flow': 60, 'StartSpeedMin': 60, 'StartSpeedMax': 140, 'LifespanMin': 0.4,
               'LifespanMax': 0.8, 'SpayConeAngle': 20, 'GravityTop': 'Z+', 'Blending': 'Additive'})

# HUD
panel('HudPanel', 'gen/ui_panel.png', 18)
panel('HudAccent', 'gen/ui_bar.png', 4)
panel('Divider', 'gen/ui_bar.png', 4)
sprite('SlotPanel', [('Idle', 'gen/ui_panel.png'), ('Active', 'gen/ui_panel_active.png')])
sprite('SlotIcon', [('Rocket', 'gen/icon_rocket.png'), ('Cutter', 'gen/icon_laser.png'), ('Charge', 'gen/icon_charge.png'),
                     ('Cannon', 'gen/icon_cannon.png')])
panel('KeyBadge', 'gen/ui_key.png', 6)
panel('HintPanel', 'gen/ui_panel.png', 18)
panel('OverlayDim', 'gen/ui_dim.png', 0)
panel('OverlayCard', 'gen/ui_panel_accent.png', 18)
text('TimerText', '3:00', 40, bold=True)
text('LabelText', 'DEMOLITION', 16, color='255;176;140')
text('ScoreText', '0 pts', 22, bold=True)
text('ChainText', '', 26, color='255;140;60', bold=True, outline=True)
text('StatsText', '', 16, color='230;230;230')
text('SlotName', '', 20, bold=True, align='center')
text('KeyText', '1', 14, bold=True, align='center', shadow=False)
text('HintText', '', 18, align='center')
text('AimText', '', 14, color='160;255;200', shadow=True)
text('MessageText', '', 40, color='255;210;80', bold=True, align='center', outline=True)
text('Popup', '', 26, color='255;255;255', bold=True, outline=True)
text('TitleText', 'RUBBLE RUSH', 64, font='TitleFont', color='255;120;50', align='center', outline=True)
text('BodyText', '', 22, align='center')
# Performance overlay (F2) and quality presets (F3).
text('DebugText', '', 15, color='170;255;170', folder_name='HUD')['behaviors'].append(
    {'name': 'Anchor', 'type': 'AnchorBehavior::AnchorBehavior', 'leftEdgeAnchor': 2, 'rightEdgeAnchor': 0,
     'topEdgeAnchor': 0, 'bottomEdgeAnchor': 0, 'relativeToOriginalWindowSize': True,
     'useLegacyBottomAndRightAnchors': False})


def anchor(left=0, right=0, top=0, bottom=0):
    """Anchor behavior: 1 window left/top, 2 window right/bottom, 4 window center."""
    return {'name': 'Anchor', 'type': 'AnchorBehavior::AnchorBehavior', 'leftEdgeAnchor': left, 'rightEdgeAnchor': right,
            'topEdgeAnchor': top, 'bottomEdgeAnchor': bottom, 'relativeToOriginalWindowSize': True,
            'useLegacyBottomAndRightAnchors': False}


# The game is as high as 720 and as wide as the screen: what is not on the left follows the center or the right.
CENTERED = ['SlotPanel', 'SlotIcon', 'KeyBadge', 'KeyText', 'SlotName', 'HintPanel', 'HintText', 'AimText', 'MessageText',
            'OverlayCard', 'TitleText', 'BodyText']
for o in objects:
    if o['name'] in CENTERED:
        o['behaviors'].append(anchor(left=4))
for o in objects:
    if o['name'] == 'OverlayDim':
        o['behaviors'].append(anchor(left=1, right=2))

# Touch controls (as in the first person starter): a floating joystick where the left thumb touches the screen,
# a drag on the right of the screen aims, a quick tap fires. The fire button is held for the cutter.
add_object(copy.deepcopy(base_objects['MovementJoystick']), 'Touch controls')
button_behaviors = [b for b in base_objects['ShootButton']['behaviors'] if b['type'] != 'ButtonStates::ButtonScaleTween']
button_tween = next(b for b in base_objects['ShootButton']['behaviors'] if b['type'] == 'ButtonStates::ButtonScaleTween')


def touch_button(name, images, scale, extra_behaviors=()):
    o = sprite(name, images, 'Touch controls')
    tween = dict(copy.deepcopy(button_tween), IdleScale=scale, FocusedScale=scale * 1.04, PressedScale=scale * 0.92)
    o['behaviors'] = copy.deepcopy(button_behaviors) + [tween] + list(extra_behaviors) + [anchor(left=2)]
    return o


touch_button('FireButton', [('Idle', 'gen/touch_button.png'), ('Pressed', 'gen/touch_button_pressed.png')], 0.9)
jump_multitouch = next(b for b in base_objects['JumpButton']['behaviors'] if b['type'] == 'SpriteMultitouchJoystick::MultitouchButton')
touch_button('JumpButton', [('Idle', 'gen/touch_jump.png')], 0.85, [copy.deepcopy(jump_multitouch)])
touch_button('DetonateButton', [('Idle', 'gen/touch_detonate.png')], 0.85)
touch_button('PauseButton', [('Idle', 'gen/touch_pause.png')], 0.7)
sprite('FireIcon', [('Rocket', 'gen/icon_rocket.png'), ('Cutter', 'gen/icon_laser.png'), ('Charge', 'gen/icon_charge.png'),
                    ('Cannon', 'gen/icon_cannon.png')], 'Touch controls')


def ui_object(asset_object, name, content, behaviors=(), folder_name='Menus'):
    o = copy.deepcopy(asset_object)
    o.update({'name': name, 'behaviors': list(behaviors)})
    o['content'].update(content)
    o.pop('persistentUuid', None)
    return add_object(o, folder_name)


def ui_button(name, label, folder_name='Menus'):
    return add_object({'name': name, 'type': 'PanelSpriteButton::PanelSpriteButton', 'variant': UI_BUTTON_VARIANT,
                       'behaviors': [anchor(left=4)], 'content': {'LabelText': label, 'PressedLabelOffsetY': 0}}, folder_name)


# Escape, P, the Start button of a gamepad or the pause button open it. It pauses the scene (time scale 0).
ui_object(PAUSE_DIALOG, 'PauseDialog', {'TitleText': 'Paused', 'ResumeText': 'Resume', 'RestartText': 'Restart',
                                        'MainMenuText': 'Main menu', 'MainMenuScene': 'Title', 'ShouldRestartScene': True,
                                        'ShouldPauseGame': True, 'ShouldOpenWithKeys': True, 'ShouldOpenOnCreation': False},
          [anchor(left=4)])
ui_button('PlayAgainButton', 'Play again')
ui_button('MainMenuButton', 'Main menu')

# ------------------------------------------------------------------ city layout
import math, random  # noqa: E402
BASEZ = 8
EXTENT = 2600
M_PX = 44
# Height (m) of the buildings of each style: ground floor, then each floor (as the generator of the
# DestructibleBuildings extension). The depth of a Building instance gives its number of floors.
STYLE_FLOORS = {'hotel': (4.8, 3.4), 'brick': (4.3, 3.2), 'warehouse': (4.6, 4.0), 'tower': (5.0, 3.6),
                'shops': (4.3, 3.2), 'office': (4.6, 3.5), 'clock': (4.6, 3.6), 'house': None}
STYLE_CHOICE = {'hotel': 'Hotel', 'brick': 'Apartments', 'warehouse': 'Warehouse', 'tower': 'GlassTower',
                'shops': 'Shops', 'office': 'OfficeBlock', 'clock': 'ClockTower', 'house': 'House'}


def building_height(style, floors):
    if STYLE_FLOORS[style] is None:
        return 9.5
    ground, floor = STYLE_FLOORS[style]
    return ground + (floors - 1) * floor


def building_object(name, style, folder_name, **properties):
    """A Building object of the DestructibleBuildings extension: its properties are the same for all its instances."""
    content = {'Style': STYLE_CHOICE[style]}
    content.update(properties)
    return add_object({'name': name, 'type': 'DestructibleBuildings::Building', 'content': content}, folder_name)


# The buildings of the game: name, object, x, y (scene units, corner), width and depth (meters), floors, style,
# rows of the sign atlas, and for the ones the player can walk into: the side of the open door and of the stairs.
# Their name gives their seed: the same names give the same buildings.
BUILDINGS = [
    ('Grand Hotel', 'GrandHotel', 560, -1160, 17.0, 13.6, 8, 'hotel', [1, 2, 3], {}),
    ('Brick Flats', 'BrickFlats', -1160, -1010, 13.6, 10.2, 6, 'brick', [5, 7], {}),
    ('Old Mill', 'OldMill', -1610, -1460, 10.2, 10.2, 4, 'warehouse', [], {'Entrance': 'Back', 'Stairs': 'Left'}),
    ('Glass Tower', 'GlassTower', 560, 560, 13.6, 13.6, 12, 'tower', [6], {}),
    ('Corner Shops', 'CornerShops', -1310, 560, 17.0, 10.2, 4, 'shops', [4, 1, 7, 3], {}),
    ('Office Block', 'OfficeBlock', 1460, -860, 13.6, 13.6, 7, 'office', [6], {'Entrance': 'Back', 'Stairs': 'Left'}),
    ('Clock Tower', 'ClockTower', -860, 1260, 10.2, 10.2, 9, 'clock', [2], {}),
    ('Family House', 'FamilyHouse', 1500, 760, 10.2, 8.6, 2, 'house', [],
     {'Entrance': 'Front', 'Stairs': 'Right', 'StairsTop': 'TopFloor'}),
]
for name, obj_name, x, y, w, d, floors, style, signs, extra in BUILDINGS:
    building_object(obj_name, style, 'Buildings', BuildingName=name, Signs=','.join(str(s) for s in signs), **extra)

# The skyline: rows of buildings along the street around the play area, facing it. They never break and only
# collide with the player (rays stop on them): "Building" objects that are not destructible, simplified to
# their facades. A road of 700 crosses each row.
RING = 700
RING_OUTER = EXTENT + RING
OUTER = 4600
OUTER_BLOCKS = []
for k in (-1, 1):
    for a0, a1 in ((-OUTER, -350), (350, OUTER)):
        y0, y1 = (RING_OUTER, OUTER) if k > 0 else (-OUTER, -RING_OUTER)
        OUTER_BLOCKS.append((a0, y0, a1, y1))
    for a0, a1 in ((-RING_OUTER, -350), (350, RING_OUTER)):
        x0, x1 = (RING_OUTER, OUTER) if k > 0 else (-OUTER, -RING_OUTER)
        OUTER_BLOCKS.append((x0, a0, x1, a1))
SKYLINE_STYLES = [('brick', 4, 7), ('brick', 3, 6), ('shops', 3, 5), ('shops', 4, 6), ('hotel', 6, 9),
                  ('office', 6, 10), ('warehouse', 3, 4), ('tower', 10, 15)]
SKYLINE_SIZES = {'brick': (10.4, 15.6), 'shops': (11.2, 16.8), 'hotel': (14.5, 20.3), 'office': (12.6, 18.0),
                 'warehouse': (13.6, 20.4), 'tower': (12.0, 16.5)}
# One object per style (its instances differ by their position: they get their own seed).
for style in ['brick', 'shops', 'hotel', 'office', 'warehouse', 'tower']:
    building_object('Skyline' + STYLE_CHOICE[style], style, 'Skyline', Destructible=False, Simplified=True,
                    Facades='Front', Collisions=False)
# Angle of the buildings of each row, so that their front faces the street.
ROW_ANGLE = {0: 180, 1: -90, 2: 0, 3: 90}
skyline_random = random.Random(11)
skyline = []


def skyline_building(style, cx, cy, width, depth, floors, angle):
    """width: along the street; depth: from the street (meters). (cx, cy): center of the footprint."""
    skyline.append({'object': 'Skyline' + STYLE_CHOICE[style], 'cx': cx, 'cy': cy, 'w': width * M_PX, 'h': depth * M_PX,
                    'd': building_height(style, floors) * M_PX, 'angle': angle})


def skyline_row(side, a_from, a_to, corner_end):
    """Buildings along the street side `side` (0: north row, facing +y; 1: east, facing -x; 2: south; 3: west),
    from a_from to a_to along the row. The building at corner_end also faces the main road: an office block or
    a tower, which have facades all around."""
    a = a_from
    while a_to - a > 6 * M_PX:
        style, f0, f1 = skyline_random.choice(SKYLINE_STYLES)
        w0, w1 = SKYLINE_SIZES[style]
        width = min(skyline_random.uniform(w0, w1), (a_to - a) / M_PX)
        if (a_to - a) / M_PX - width < 6:
            width = (a_to - a) / M_PX
        depth = skyline_random.uniform(11, 16)
        floors = skyline_random.randint(f0, f1)
        a0, a1 = a, a + width * M_PX
        if (abs(a0 - corner_end) < 1 or abs(a1 - corner_end) < 1) and style not in ('office', 'tower'):
            style = 'office'
            floors = min(10, max(6, floors))
        setback = 1.6 * M_PX
        mid = (a0 + a1) / 2
        if side == 0:
            cx, cy = mid, -RING_OUTER - setback - depth * M_PX / 2
        elif side == 2:
            cx, cy = mid, RING_OUTER + setback + depth * M_PX / 2
        elif side == 1:
            cx, cy = RING_OUTER + setback + depth * M_PX / 2, mid
        else:
            cx, cy = -RING_OUTER - setback - depth * M_PX / 2, mid
        skyline_building(style, cx, cy, width, depth, floors, ROW_ANGLE[side])
        # Now and then a narrow alley between two buildings.
        a = a1 + (skyline_random.choice([0, 0, 0, 2.5]) * M_PX)


for side in range(4):
    # The north and south rows go on past the corners, behind the ends of the east and west rows.
    end = RING_OUTER + (16.6 * M_PX if side in (0, 2) else 0)
    for a_from, a_to, corner_end in ((-end, -350 - 1.6 * M_PX, -350 - 1.6 * M_PX),
                                     (350 + 1.6 * M_PX, end, 350 + 1.6 * M_PX)):
        skyline_row(side, a_from, a_to, corner_end)
# At the end of each main road, a taller building closes the view.
for side, (cx, cy) in enumerate([(0, -OUTER - 10 * M_PX), (OUTER + 10 * M_PX, 0), (0, OUTER + 10 * M_PX),
                                 (-OUTER - 10 * M_PX, 0)]):
    skyline_building(['hotel', 'office', 'tower', 'hotel'][side], cx, cy, 18, 16, [10, 12, 16, 9][side],
                     ROW_ANGLE[side])

instances = []


def inst(name, x, y, z=0, layer='', w=None, h=None, d=None, angle=0, rx=0, ry=0, variables=None, locked=False):
    i = {'angle': angle, 'customSize': w is not None, 'layer': layer, 'name': name, 'persistentUuid': uid(),
         'x': x, 'y': y, 'z': z, 'zOrder': len(instances) + 1, 'numberProperties': [], 'stringProperties': [],
         'initialVariables': variables or [], 'locked': locked}
    if rx:
        i['rotationX'] = rx
    if ry:
        i['rotationY'] = ry
    if w is not None:
        i['width'], i['height'] = w, h
        if d is not None:
            i['depth'] = d
    instances.append(i)
    return i


inst('Ground', -9000, -9000, -60, w=18000, h=18000, d=60, locked=True)
# Sidewalk blocks: one per quadrant, around the crossroads (roads are 700 wide).
for qx in (-1, 1):
    for qy in (-1, 1):
        x0 = 350 if qx > 0 else -EXTENT
        y0 = 350 if qy > 0 else -EXTENT
        inst('Sidewalk', x0, y0, 0, w=EXTENT - 350, h=EXTENT - 350, d=BASEZ, locked=True)
# The sidewalks of the skyline.
for x0, y0, x1, y1 in OUTER_BLOCKS:
    inst('Sidewalk', x0, y0, 0, w=x1 - x0, h=y1 - y0, d=BASEZ, locked=True)
# The buildings: the width and height of an instance are its footprint, its depth its height (the number of
# floors follows). Turned, it turns around its center.
for name, obj_name, x, y, w, d, floors, style, signs, extra in BUILDINGS:
    inst(obj_name, x, y, BASEZ, w=round(w * M_PX, 2), h=round(d * M_PX, 2),
         d=round(building_height(style, floors) * M_PX, 2))
for b in skyline:
    z = BASEZ if abs(b['cx']) < OUTER and abs(b['cy']) < OUTER else 0
    inst(b['object'], round(b['cx'] - b['w'] / 2, 1), round(b['cy'] - b['h'] / 2, 1), z, angle=b['angle'],
         w=round(b['w'], 1), h=round(b['h'], 1), d=round(b['d'], 1))
# Lane markings and crosswalks.
# Each road arm has one dashed line, repeating its texture (a single draw call).
# They go on through the streets of the skyline.
LINE = OUTER - 500
for start in (-OUTER, 480):
    inst('RoadLine', start, -5, 0, w=LINE, h=10, d=1)
    # Rotated around its center: place the center on the vertical road.
    inst('RoadLine', -LINE / 2, start + LINE / 2 - 5, 0, angle=90, w=LINE, h=10, d=1)
for (x, y, w, h) in [(-350, -520, 700, 150), (-350, 370, 700, 150), (-520, -350, 150, 700), (370, -350, 150, 700)]:
    inst('Crosswalk', x, y, 0, w=w, h=h, d=1, angle=0)
# Invisible walls keeping the player in the block.
for (x, y, w, h) in [(-EXTENT - 100, -EXTENT - 100, 2 * EXTENT + 200, 100), (-EXTENT - 100, EXTENT, 2 * EXTENT + 200, 100),
                     (-EXTENT - 100, -EXTENT, 100, 2 * EXTENT), (EXTENT, -EXTENT, 100, 2 * EXTENT)]:
    inst('Boundary', x, y, 0, w=w, h=h, d=600)

# Parked cars along the sidewalks (angle 0: along X, 90: along Y).
car_spots = [('CarTaxi', -820, 250, 0), ('CarSedan', -1250, 250, 180), ('CarPolice', 760, -250, 180),
             ('CarVan', 1250, -250, 0), ('CarSuv', 250, -900, 90), ('CarHatch', -250, -1300, 270),
             ('CarTruck', 250, 1250, 90), ('CarDelivery', -250, 900, 270), ('CarSedan', 1700, 250, 0),
             ('CarTaxi', -250, -700, 90), ('CarSuv', -1700, -250, 180), ('CarHatch', 1100, 250, 0)]
for name, cx, cy, angle in car_spots:
    w, h, d = model_sizes[name]
    inst(name, cx - w / 2, cy - h / 2, BASEZ if abs(cx) > 350 and abs(cy) > 350 else 0, angle=angle)

for x, y in [(-420, -420), (420, -420), (-420, 420), (420, 420)]:
    inst('TrafficLight', x, y, BASEZ, angle=45 if x < 0 else 135)
for k in [-2200, -1700, -1200, 1200, 1700, 2200]:
    inst('StreetLight', k, -400, BASEZ, angle=90)
    inst('StreetLight', k, 400, BASEZ, angle=-90)
    inst('Tree', k + 250, -420, BASEZ)
    inst('Tree', -420, k + 250, BASEZ)
for x, y in [(380, -620), (420, -660), (-640, 380), (-600, 420), (380, 1500), (420, 1540)]:
    inst('Cone', x, y, BASEZ)
inst('Dumpster', 1300, -460, BASEZ, angle=0)
inst('Dumpster', -1450, 420, BASEZ, angle=180)

# The title scene shows the same streets.
WORLD_INSTANCES = copy.deepcopy(instances)

# Destructible boxes at the corner in front of the hotel: a garden wall, barriers along the road, crates.
inst('BrickWall', 420, -450, BASEZ)
inst('ConcreteBarrier', 380, -335, 0)
inst('ConcreteBarrier', 160, -335, 0, angle=-8)
inst('WoodCrate', 390, -650, BASEZ, angle=12)
inst('WoodCrate', 440, -630, BASEZ, angle=-20)
inst('WoodCrate', 405, -595, BASEZ, w=30, h=30, d=30)

# Player starts at the crossroads, looking at the hotel.
inst('Player', -150, 260, 0, w=50, h=50, d=80, angle=-60)

# First person weapons (Gun Layer: same placement as the starter's gun).
VIEW_MODELS = ['ViewRocket', 'ViewCutter', 'ViewCharge', 'ViewCannon']
for name in VIEW_MODELS:
    # Turned toward the crosshair, so that the side of the weapon shows.
    inst(name, 1010, 620, -100, layer='Gun Layer', angle=-6, ry=15)
inst('Crosshair', 640, 360, layer='Crosshair Layer')

# HUD layout (1280x720).
inst('HudPanel', 24, 24, layer='HUD', w=400, h=78)
inst('HudAccent', 24, 24, layer='HUD', w=6, h=78)
inst('TimerText', 44, 37, layer='HUD')
inst('Divider', 168, 36, layer='HUD', w=2, h=54)
inst('LabelText', 186, 34, layer='HUD')
inst('ScoreText', 186, 56, layer='HUD')
inst('HudPanel', 24, 108, layer='HUD', w=400, h=36)
inst('StatsText', 44, 117, layer='HUD')
inst('ChainText', 28, 156, layer='HUD')
# Narrow enough to leave room for the fire button on a 4:3 tablet (960 wide).
SLOT_W, SLOT_H, GAP = 140, 96, 8
WEAPONS = [('Rocket', 'Rocket'), ('Cutter', 'Cutter'), ('Charge', 'Charges'), ('Cannon', 'Cannon')]
x0 = 640 - (len(WEAPONS) * SLOT_W + (len(WEAPONS) - 1) * GAP) / 2
for k, (anim, label) in enumerate(WEAPONS):
    sx = x0 + k * (SLOT_W + GAP)
    slot_var = [{'name': 'Slot', 'type': 'number', 'value': k + 1}]
    inst('SlotPanel', sx, 600, layer='HUD', w=SLOT_W, h=SLOT_H, variables=slot_var)
    inst('SlotIcon', sx + (SLOT_W - 64) / 2, 614, layer='HUD', w=64, h=32, variables=slot_var)
    inst('KeyBadge', sx + 8, 606, layer='HUD', w=24, h=24)
    inst('KeyText', sx + 8, 609, layer='HUD', w=24, h=20, variables=slot_var)
    inst('SlotName', sx, 656, layer='HUD', w=SLOT_W, h=30, variables=slot_var)
inst('HintPanel', 640 - 210, 548, layer='HUD', w=420, h=40)
inst('HintText', 640 - 210, 557, layer='HUD', w=420, h=30)
inst('AimText', 664, 322, layer='HUD')
inst('MessageText', 140, 120, layer='HUD', w=1000, h=60)
# Overlay: results of the round.
inst('OverlayDim', -10, -10, layer='Overlay', w=1300, h=740)
inst('OverlayCard', 340, 150, layer='Overlay', w=600, h=420)
inst('TitleText', 290, 175, layer='Overlay', w=700, h=90)
inst('BodyText', 360, 270, layer='Overlay', w=560, h=200)
inst('PlayAgainButton', 400, 490, layer='Overlay', w=230, h=65)
inst('MainMenuButton', 650, 490, layer='Overlay', w=230, h=65)
inst('PauseDialog', 640 - 230, 150, layer='UI')
inst('DebugText', 1280 - 24 - 67 - 16 - 330, 30, layer='HUD', w=330, h=80)

# Touch controls (top-left corners, for 1280x720: the buttons follow the right edge of the screen).
inst('PauseButton', 1280 - 24 - 67, 24, layer='HUD')
inst('MovementJoystick', 170, 560, layer='MobileControls')
inst('FireButton', 1280 - 24 - 144, 720 - 24 - 144, layer='MobileControls')
inst('FireIcon', 1280 - 24 - 72 - 51, 720 - 24 - 72 - 26, layer='MobileControls', w=102, h=51)
inst('JumpButton', 1280 - 24 - 72 - 48, 720 - 24 - 144 - 16 - 95, layer='MobileControls')
inst('DetonateButton', 1280 - 24 - 72 - 48 - 16 - 95, 720 - 24 - 144 - 16 - 95, layer='MobileControls')

# ------------------------------------------------------------------ events DSL


def cond(t, *params, inverted=False, sub=None):
    c = {'type': {'value': t}, 'parameters': list(params)}
    if inverted:
        c['type']['inverted'] = True
    if sub is not None:
        c['subInstructions'] = sub
    return c


def act(t, *params):
    return {'type': {'value': t}, 'parameters': list(params)}


def ev(conds=(), acts=(), subs=None):
    e = {'type': 'BuiltinCommonInstructions::Standard', 'conditions': list(conds), 'actions': list(acts)}
    if subs:
        e['events'] = list(subs)
    return e


def comment(t):
    return {'type': 'BuiltinCommonInstructions::Comment', 'color': {'b': 109, 'g': 230, 'r': 255, 'textB': 0,
            'textG': 0, 'textR': 0}, 'comment': t}


def group(name, events, color=(66, 105, 160)):
    return {'type': 'BuiltinCommonInstructions::Group', 'name': name, 'source': '', 'creationTime': 0,
            'colorR': color[0], 'colorG': color[1], 'colorB': color[2], 'events': list(events)}


def js(code, objects=''):
    return {'type': 'BuiltinCommonInstructions::JsCode', 'inlineCode': code, 'parameterObjects': objects,
            'useStrict': True, 'eventsSheetExpanded': False}


ONCE = cond('BuiltinCommonInstructions::Once')


def set_text(obj, value):
    return act('TextContainerCapability::TextContainerBehavior::SetValue', obj, 'Text', '=', value)


def var_is(name, op, value):
    return cond('NumberVariable', name, op, value)


def svar_is(name, value):
    return cond('StringVariable', name, '=', '"%s"' % value)


def set_var(name, value, op='='):
    return act('SetNumberVariable', name, op, value)


def set_svar(name, value):
    return act('SetStringVariable', name, '=', '"%s"' % value)


def key_just(k):
    return cond('KeyFromTextJustPressed', '', '"%s"' % k)


def or_(*cs):
    return cond('BuiltinCommonInstructions::Or', sub=list(cs))


# The pointer is locked by the browser. "Pointer is locked" of the extension is also true while a finger, or the mouse
# where the lock is refused, drags the camera.
LOCKED = cond('MousePointerLock::isPointerActuallyLocked', '', '')
# The browser refuses the lock for good (in a frame of another website that does not allow it, like embedded
# players): the mouse aims while its button is held, and a quick click fires.
NO_LOCK = cond('MousePointerLock::isPointerLockUnavailable', '', '')
PLAYING = svar_is('State', 'playing')
KEYBOARD = svar_is('ControlKind', 'Keyboard')
TOUCH = svar_is('ControlKind', 'Touch')
GAMEPAD = svar_is('ControlKind', 'Gamepad')


def pad(button, just=False):
    """A button of the first gamepad (Xbox names; the PlayStation buttons at the same place work too)."""
    return cond('Gamepads::IsButtonJustPressed' if just else 'Gamepads::C_Button_pressed', '', '1', '"%s"' % button, '')


def pad_stick_pushed(stick):
    return cond('Gamepads::StickForce', '', '>', '0.3', '1', '"%s"' % stick, '')
PAUSED = cond('PauseMenu::PauseDialog::IsOpen', 'PauseDialog', '')
NOT_PAUSED = cond('PauseMenu::PauseDialog::IsOpen', 'PauseDialog', '', inverted=True)


def cursor_on(obj, inverted=False):
    return cond('IsCursorOnObject', obj, '', '', '', inverted=inverted)


def button(obj, condition='IsPressed', inverted=False):
    return cond('ButtonStates::ButtonFSM::' + condition, obj, 'ButtonFSM', '', inverted=inverted)


def and_(*cs):
    return cond('BuiltinCommonInstructions::And', sub=list(cs))


def scene_change(name):
    return act('Scene', '', '"%s"' % name, '')


# The last device used chooses the controls: "Touch" after a finger touches the screen, "Keyboard" after a key
# or a mouse click (touches stop the mouse events that browsers send after them), "Gamepad" after a button or a
# stick of a gamepad.
CONTROL_KIND_JS = '''const input = runtimeScene.getGame().getInputManager();
const controlKind = runtimeScene.getGame().getVariables().get('ControlKind');
const startedTouches = input.getStartedTouchIdentifiers();
if (startedTouches.some((id) => id !== gdjs.InputManager.MOUSE_TOUCH_ID)) {
  controlKind.setString('Touch');
} else if (input.anyKeyPressed() || startedTouches.includes(gdjs.InputManager.MOUSE_TOUCH_ID)) {
  controlKind.setString('Keyboard');
}
'''


def control_kind_at_start():
    return [
        comment('Touch controls on touchscreens, until a key or a mouse button is pressed.'),
        ev([cond('DepartScene', ''), svar_is('ControlKind', '')], [], [
            ev([cond('SystemInfo::HasTouchScreen', '')], [set_svar('ControlKind', 'Touch')]),
            ev([cond('SystemInfo::HasTouchScreen', '', inverted=True)], [set_svar('ControlKind', 'Keyboard')]),
        ]),
        js(CONTROL_KIND_JS),
        ev([or_(cond('Gamepads::C_Any_Button_pressed', '', '1', ''), pad_stick_pushed('Left'), pad_stick_pushed('Right'))],
           [set_svar('ControlKind', 'Gamepad')]),
    ]


# Where the browser refuses to lock the pointer: the mouse drags the camera.
DRAG_HINTS = ['DRAG  to aim  -  CLICK  to fire a rocket', 'DRAG  to aim  -  HOLD CLICK  to cut through walls',
              'CLICK  plant a charge  -  RIGHT CLICK / F  detonate', 'DRAG  to aim  -  CLICK  to punch through a wall']


def tap_start():
    """Follow a touch (or the mouse) that may be a quick tap: it fires if it ends soon, without moving."""
    return [act('SetBooleanVariable', 'Tapping', 'True', ''), set_var('TapTouchId', 'StartedTouchOrMouseId(0)'),
            set_var('TapStartX', 'TouchX(TapTouchId, "MobileControls", 0)'),
            set_var('TapStartY', 'TouchY(TapTouchId, "MobileControls", 0)'), act('ResetTimer', '', '"TapTouch"')]


WEAPON_HINTS = {
    'Keyboard': ['CLICK  to fire a rocket', 'HOLD CLICK  and drag to cut through walls',
                 'CLICK  plant a charge  -  RIGHT CLICK / F  detonate', 'CLICK  to punch through a wall'],
    'Gamepad': ['RT  fire a rocket     LB RB  weapons', 'HOLD RT  to cut through walls     LB RB  weapons',
                'RT  plant a charge  -  LT  detonate', 'RT  punch through a wall     LB RB  weapons'],
    'Touch': ['TAP  to fire a rocket', 'HOLD FIRE  and drag to cut through walls',
              'TAP  plant a charge  -  BLAST BUTTON  detonate', 'TAP  to punch through a wall'],
}

def X(name, *params):
    """Action of the Destruction extension."""
    return act('Destruction::' + name, '', *params, '')


def XC(name, *params, inverted=False):
    """Condition of the Destruction extension."""
    return cond('Destruction::' + name, '', *params, '', inverted=inverted)


def ray(origin, direction, max_distance, glass='Stop', inverted=False):
    return XC('Raycast', *origin, *direction, str(max_distance), '"%s"' % glass, inverted=inverted)


def set_xyz(prefix, xyz):
    return [set_var(prefix + axis, value) for axis, value in zip('XYZ', xyz)]


def muzzle(forward, right, down):
    """A point in front of the eye, on the right and below it, where the weapon is held."""
    return ['EyeX + AimX * %s + RightX * %s' % (forward, right), 'EyeY + AimY * %s + RightY * %s' % (forward, right),
            'EyeZ + AimZ * %s - %s' % (forward, down)]


def create_at(obj, xyz):
    """Create an object centered on a point."""
    return [act('Create', '', obj, xyz[0], xyz[1], '""'),
            act('SetCenter', obj, '=', xyz[0], '=', xyz[1]),
            act('Scene3D::Base3DBehavior::SetCenterZ', obj, 'Object3D', '=', xyz[2])]


def for_each(obj, conds=(), acts=(), subs=None):
    e = {'type': 'BuiltinCommonInstructions::ForEach', 'object': obj, 'conditions': list(conds), 'actions': list(acts)}
    if subs:
        e['events'] = list(subs)
    return e


def play(sound, volume, pitch):
    return act('PlaySound', '', sound, '', str(volume), pitch)



def destruction_settings():
    """The effects and sounds of the destruction, and its quality."""
    return [ev([cond('DepartScene', '')], [
        X('SetEffectObject', '"%s"' % kind, '"%s"' % obj) for kind, obj in
        [('Explosion', 'Explosion'), ('ExplosionSmoke', 'ExplosionSmoke'), ('Dust', 'Dust'), ('DebrisSmoke', 'DebrisSmoke'),
         ('Sparks', 'Sparks')]] + [
        X('SetSound', '"%s"' % kind, '"%s"' % sounds) for kind, sounds in
        [('Explosion', 'Explosion1, Explosion2, Explosion3'), ('Collapse', 'Rumble'), ('Crush', 'Impact'),
         ('Impact', 'Impact2')]])]


def for_each_demolished():
    return ev([cond('BuiltinCommonInstructions::CompareNumbers', 'Destruction::DemolishedBuildingsCount()', '>', '0')],
              add_points('5000 * Destruction::DemolishedBuildingsCount()', 'BUILDING DOWN') +
              message('ToUpperCase(Destruction::DemolishedBuildingName(0)) + " DEMOLISHED"'))


def cast_aim_ray():
    """A ray from the eye along the crosshair (7000 pixels, about 160 m)."""
    return X('CastRay', *EYE, *AIM, '7000', '"Stop"')


def orbit_camera():
    """Slowly circle above the city (behind the title menu and the results)."""
    center_x, center_y, radius, height = -200, -300, 2900, 2300
    return [set_var('OrbitTime', 'TimeDelta()', '+'), set_var('OrbitAngle', '2.2 + OrbitTime * 0.05'),
            act('SetCameraX', '', '=', '%d + cos(OrbitAngle) * %d' % (center_x, radius), '""', ''),
            act('SetCameraY', '', '=', '%d + sin(OrbitAngle) * %d' % (center_y, radius), '""', ''),
            act('Scene3D::SetCameraZ', '', '=', str(height), '""', ''),
            # Same convention as the first person camera: angle = yaw + 90, rotation X = pitch + 90.
            act('SetCameraAngle', '', '=', 'ToDeg(atan2(%d - CameraY(""), %d - CameraX(""))) + 90' % (center_y, center_x),
                '""', ''),
            act('Scene3D::SetCameraRotationX', '', '=', '90 - ToDeg(atan2(%d, %d))' % (height - 300, radius), '""', '')]


EYE = ('EyeX', 'EyeY', 'EyeZ')
AIM = ('AimX', 'AimY', 'AimZ')


def add_points(points, label):
    """Points, multiplied by the chain, with a big popup."""
    return [set_var('Chain', '1', '+'), act('ResetTimer', '', '"Chain"'),
            set_var('Gained', 'round(%s * Multiplier)' % points), set_var('Score', 'Gained', '+'),
            act('ScorePopups::Show', '', 'Popup', '"HUD"', '"%s  +" + NumberFormatting::FormatNumber(Gained)' % label, 'yes', '')]


def message(text_expr):
    return [act('SetStringVariable', 'Message', '=', text_expr), act('ResetTimer', '', '"Message"')]


ROCKET_SPEED = 3600
ROCKET_RADIUS = round(1.55 * M_PX, 1)
CHARGE_RADIUS = round(2.4 * M_PX, 1)
MAX_CHARGES = 5

events = [
    comment('Rubble Rush: tear the city down before the time runs out. The buildings are "Building" objects of the '
            '"Destructible buildings" extension; the destruction itself (pieces, structural collapse, blasts, holes '
            'and cuts) is done by the "Destruction" extension. The weapons and the score are made with its actions, '
            'conditions and expressions.'),
    group('Start of the round', [
        ev([cond('DepartScene', '')], [
            set_svar('State', 'playing'),
            set_var('Weapon', '1'),
            act('HideLayer', '', '"Overlay"'),
            act('Cache', 'ViewCutter'),
            act('Cache', 'ViewCharge'),
            act('Cache', 'ViewCannon'),
            act('Cache', 'Boundary'),
            act('Cache', 'MovementJoystick'),
            act('Cache', 'DebugText'),
            act('SpriteMultitouchJoystick::SpriteMultitouchJoystick::ActivateControl', 'MovementJoystick', '', ''),
            act('CameraShake::SetLayerShakable', '', 'yes', '"Gun Layer"', ''),
            act('CameraShake::SetLayerShakable', '', 'yes', '"Crosshair Layer"', ''),
            act('CameraShake::SetLayerZoomAmplitude', '', '1.5', '"Gun Layer"', ''),
            act('CameraShake::SetLayerZoomAmplitude', '', '2', '"Crosshair Layer"', ''),
            act('ResetTimer', '', '"Round"'),
            act('ResetTimer', '', '"RocketCooldown"'),
            act('ResetTimer', '', '"CannonCooldown"'),
            act('ResetTimer', '', '"LockClick"'),
            act('ResetTimer', '', '"Popup"'),
        ]),
    ] + destruction_settings()),
    group('Controls', control_kind_at_start() + [
        comment('Show the touch controls or the keys of the weapons when the controls change.'),
        ev([cond('StringVariable', 'ControlKind', '!=', 'ShownControlKind')],
           [act('SetStringVariable', 'ShownControlKind', '=', 'ControlKind')], [
            ev([TOUCH], [act('ShowLayer', '', '"MobileControls"'), act('Cache', 'KeyBadge'), act('Cache', 'KeyText'),
                         act('ActivateBehavior', 'JumpButton', 'MultitouchButton', 'yes'),
                         act('ActivateBehavior', 'FireButton', 'ButtonFSM', 'yes'),
                         act('ActivateBehavior', 'DetonateButton', 'ButtonFSM', 'yes')]),
            ev([or_(KEYBOARD, GAMEPAD)], [act('HideLayer', '', '"MobileControls"'),
                                          act('ActivateBehavior', 'JumpButton', 'MultitouchButton', 'no'),
                                          act('ActivateBehavior', 'FireButton', 'ButtonFSM', 'no'),
                                          act('ActivateBehavior', 'DetonateButton', 'ButtonFSM', 'no')]),
            ev([KEYBOARD], [act('Montre', 'KeyBadge', ''), act('Montre', 'KeyText', '')]),
            ev([GAMEPAD], [act('Cache', 'KeyBadge'), act('Cache', 'KeyText')]),
        ]),
        comment('Touch: the left thumb moves with a floating joystick, the right one aims by dragging (the pointer lock '
                'extension follows the finger) and fires with a quick tap. A tap on a weapon of the bar chooses it.'),
        ev([TOUCH, PLAYING, NOT_PAUSED, cursor_on('PauseButton', inverted=True)], [], [
            ev([cond('HasAnyTouchOrMouseStarted', ''), cursor_on('SlotPanel')],
               [set_var('Weapon', 'SlotPanel.Variable(Slot)')]),
            # "Not": an inverted "cursor is on SlotPanel" would be true as soon as one of the 4 slots is not under the finger.
            ev([cond('BuiltinCommonInstructions::Not', sub=[cursor_on('SlotPanel')])], [], [
                ev([cond('SpriteMultitouchJoystick::HasTouchStartedOnScreenSide', '', 'MovementJoystick', '"Left"', '')],
                   [act('SpriteMultitouchJoystick::SpriteMultitouchJoystick::TeleportAndPress', 'MovementJoystick', '')]),
                ev([cond('HasAnyTouchOrMouseStarted', ''),
                    cond('SpriteMultitouchJoystick::HasTouchStartedOnScreenSide', '', 'MovementJoystick', '"Left"', '', inverted=True)],
                   [act('MousePointerLock::RequestPointerLock', '', '')], [
                    ev([cond('SpriteMultitouchJoystick::MultitouchButton::IsPressed', 'JumpButton', 'MultitouchButton', '', inverted=True),
                        button('FireButton', inverted=True), button('DetonateButton', inverted=True)], tap_start()),
                ]),
            ]),
        ]),
        comment('A quick tap that does not move fires. Dragging only aims. (Touch identifiers can be any number, '
                'negative ones on iOS: "Tapping" says if one is followed.)'),
        ev([cond('BooleanVariable', 'Tapping', 'True', ''), cond('HasTouchEnded', '', 'TapTouchId')], [], [
            ev([cond('CompareTimer', '', '"TapTouch"', '<', '0.25'),
                cond('BuiltinCommonInstructions::CompareNumbers', 'DistanceBetweenPositions(TapStartX, TapStartY, '
                     'TouchX(TapTouchId, "MobileControls", 0), TouchY(TapTouchId, "MobileControls", 0))', '<', '30')],
               [act('SetBooleanVariable', 'TapShot', 'True', '')]),
            ev([], [act('SetBooleanVariable', 'Tapping', 'False', '')]),
        ]),
        comment('Keyboard and mouse: a click locks the pointer for mouse-look. That click does not fire. Where the '
                'browser refuses the lock (in a frame of another website, like embedded players), the extension makes '
                'the mouse aim while its button is held, and a quick click fires like a tap.'),
        ev([KEYBOARD, PLAYING, NOT_PAUSED, cond('HasAnyTouchOrMouseStarted', ''), cursor_on('PauseButton', inverted=True),
            cond('MousePointerLock::isPointerActuallyLocked', '', '', inverted=True)],
           [act('MousePointerLock::RequestPointerLock', '', ''), act('ResetTimer', '', '"LockClick"')],
           [ev([NO_LOCK], tap_start())]),
    ]),
    group('Pause', [
        comment('The pause button, Escape or P open the pause dialog. Escape first leaves the pointer lock: leaving '
                'it during the round pauses the game too (the lock of the browser, not the mouse dragging the camera '
                'where the lock is refused).'),
        ev([PLAYING, button('PauseButton', 'IsClicked')], [act('PauseMenu::PauseDialog::Toggle', 'PauseDialog', '')]),
        ev([KEYBOARD, PLAYING, NOT_PAUSED, cond('BooleanVariable', 'WasLocked', 'True', ''),
            cond('MousePointerLock::isPointerActuallyLocked', '', '', inverted=True)],
           [act('PauseMenu::PauseDialog::Open', 'PauseDialog', '')]),
        ev([], [act('SetBooleanVariable', 'WasLocked', 'False', '')]),
        ev([KEYBOARD, LOCKED], [act('SetBooleanVariable', 'WasLocked', 'True', '')]),
        ev([cond('PauseMenu::PauseDialog::WasOpened', 'PauseDialog', '')],
           [act('MousePointerLock::ExitPointerLock', '', ''), act('SetBooleanVariable', 'WasLocked', 'False', '')]),
        ev([cond('PauseMenu::PauseDialog::WasResumed', 'PauseDialog', ''), KEYBOARD],
           [act('MousePointerLock::RequestPointerLock', '', ''), act('ResetTimer', '', '"LockClick"')]),
    ]),
    group('First person camera', [
        comment('The camera looks through the eyes of the player every frame. The mouse-look behavior only moves it while '
                'the pointer is locked: without this, the camera would stay behind while the player walks with the '
                'joystick (the finger only "locks" the pointer while it drags to aim), or with the keys when the browser '
                'refuses to lock the pointer again (just after Escape left the lock).'),
        ev([cond('StringVariable', 'State', '!=', '"over"')], [
            act('CenterCameraOnObject', '', 'Player', '', '""', ''),
            act('Scene3D::SetCameraZ', '', '=', 'Player.Object3D::Z() + Player.Object3D::Depth()', '""', ''),
            act('Scene3D::SetCameraRotationX', '', '=', '90 - Player.Object3D::RotationY()', '""', ''),
            act('Scene3D::SetCameraRotationY', '', '=', 'Player.Object3D::RotationX()', '""', ''),
            act('SetCameraAngle', '', '=', 'Player.Angle() + 90', '""', ''),
        ]),
        comment('Where the player looks: the eye, the direction of the crosshair (and the right of the player, where '
                'the weapons are held), and what the crosshair points at.'),
        ev([], set_xyz('Eye', ['CameraX("")', 'CameraY("")', 'Scene3D::CameraZ("")']) + [
            set_var('Yaw', 'ToRad(CameraAngle("") - 90)'),
            set_var('Pitch', 'ToRad(Scene3D::CameraRotationX("") - 90)'),
        ] + set_xyz('Aim', ['cos(Yaw) * cos(Pitch)', 'sin(Yaw) * cos(Pitch)', 'sin(Pitch)']) + [
            set_var('RightX', '-sin(Yaw)'), set_var('RightY', 'cos(Yaw)'),
        ]),
        comment('The distance shown next to the crosshair: a ray every 0.1 second is enough (a ray tests every '
                'falling piece).'),
        ev([var_is('AimRayDelay', '<=', '0')],
           [set_var('AimRayDelay', '0.1'), cast_aim_ray(), set_var('AimDistance', 'Destruction::RayHitDistance()')]),
        ev([], [set_var('AimRayDelay', 'TimeDelta()', '-')]),
    ]),
    group('Round timer', [
        ev([PLAYING], [set_var('TimeLeft', 'max(0, RoundDuration - TimerElapsedTime("Round"))')]),
        ev([PLAYING, var_is('TimeLeft', '<=', '0')], [set_svar('State', 'over')]),
    ]),
    group('Weapons', [
        ev([PLAYING, or_(key_just('Num1'), key_just('Numpad1'))], [set_var('Weapon', '1')]),
        ev([PLAYING, or_(key_just('Num2'), key_just('Numpad2'))], [set_var('Weapon', '2')]),
        ev([PLAYING, or_(key_just('Num3'), key_just('Numpad3'))], [set_var('Weapon', '3')]),
        ev([PLAYING, or_(key_just('Num4'), key_just('Numpad4'))], [set_var('Weapon', '4')]),
        ev([PLAYING, or_(key_just('q'), cond('IsMouseWheelScrollingDown', ''))], [set_var('Weapon', 'mod(Weapon, 4) + 1')]),
        ev([PLAYING, cond('IsMouseWheelScrollingUp', '')], [set_var('Weapon', 'mod(Weapon + 2, 4) + 1')]),
        ev([PLAYING, NOT_PAUSED, or_(pad('RB', True), pad('Right', True))], [set_var('Weapon', 'mod(Weapon, 4) + 1')]),
        ev([PLAYING, NOT_PAUSED, or_(pad('LB', True), pad('Left', True))], [set_var('Weapon', 'mod(Weapon + 2, 4) + 1')]),
        ev([], [act('SetBooleanVariable', 'CutterOn', 'False', ''), set_var('Recoil', 'max(0, Recoil - TimeDelta() * 5)')]),
        comment('Fire with the mouse (pointer locked), the right trigger of a gamepad, the fire button of the touch '
                'controls (held: it keeps firing while the finger drags away to aim) or a quick tap (or click, where '
                'the pointer cannot be locked: there, the cutter cuts while the button is held).'),
        ev([PLAYING, NOT_PAUSED, or_(
                and_(KEYBOARD, LOCKED, cond('CompareTimer', '', '"LockClick"', '>=', '0.2'), cond('MouseButtonPressed', '', 'Left')),
                and_(GAMEPAD, pad('RT')),
                and_(TOUCH, or_(button('FireButton'), button('FireButton', 'IsPressedOutside'))),
                and_(KEYBOARD, NO_LOCK, var_is('Weapon', '=', '2'), cond('MouseButtonPressed', '', 'Left'),
                     cond('CompareTimer', '', '"LockClick"', '>=', '0.2')),
                cond('BooleanVariable', 'TapShot', 'True', ''))], [], [
            ev([var_is('Weapon', '=', '1'), cond('CompareTimer', '', '"RocketCooldown"', '>=', '0.7')],
               [act('ResetTimer', '', '"RocketCooldown"'), act('SetBooleanVariable', 'FireRocket', 'True', '')]),
            ev([var_is('Weapon', '=', '2')], [act('SetBooleanVariable', 'CutterOn', 'True', '')]),
            ev([var_is('Weapon', '=', '3'), ONCE], [act('SetBooleanVariable', 'PlantCharge', 'True', '')]),
            ev([var_is('Weapon', '=', '4'), cond('CompareTimer', '', '"CannonCooldown"', '>=', '0.45')],
               [act('ResetTimer', '', '"CannonCooldown"'), act('SetBooleanVariable', 'FireCannon', 'True', '')]),
        ]),
        ev([PLAYING, NOT_PAUSED, var_is('Weapon', '=', '3'), or_(
                and_(KEYBOARD, or_(LOCKED, NO_LOCK), or_(cond('MouseButtonPressed', '', 'Right'), cond('KeyPressed', '', 'f'),
                                           cond('KeyPressed', '', 'e'))),
                and_(GAMEPAD, pad('LT')),
                and_(TOUCH, button('DetonateButton'))), ONCE],
           [act('SetBooleanVariable', 'Detonate', 'True', '')]),
        ev([], [act('SetBooleanVariable', 'TapShot', 'False', '')]),
    ]),
    group('Rockets', [
        comment('A rocket starts on the right of the eye, toward what the crosshair points at: the end of a ray cast '
                'when it is fired (what it hits, or 160 m away in the sky). It flies in a straight line: each frame, a '
                'ray along its move tells if it hits something (it goes through windows).'),
        ev([cond('BooleanVariable', 'FireRocket', 'True', '')],
           [act('SetBooleanVariable', 'FireRocket', 'False', ''), cast_aim_ray()] +
           set_xyz('Target', ['Destruction::RayEndX()', 'Destruction::RayEndY()', 'Destruction::RayEndZ()']) +
           set_xyz('Start', muzzle(40, 14, 10)) +
           set_xyz('Direction', ['TargetX - StartX', 'TargetY - StartY', 'TargetZ - StartZ']) +
           [set_var('Length', 'max(1, sqrt(DirectionX * DirectionX + DirectionY * DirectionY + DirectionZ * DirectionZ))')] +
           create_at('Rocket', ['StartX', 'StartY', 'StartZ']) + [
               act('SetNumberObjectVariable', 'Rocket', 'DirectionX', '=', 'DirectionX / Length'),
               act('SetNumberObjectVariable', 'Rocket', 'DirectionY', '=', 'DirectionY / Length'),
               act('SetNumberObjectVariable', 'Rocket', 'DirectionZ', '=', 'DirectionZ / Length'),
               act('SetAngle', 'Rocket', '=', 'ToDeg(atan2(DirectionY, DirectionX))'),
               act('Scene3D::Base3DBehavior::SetRotationY', 'Rocket', 'Object3D', '=', '-ToDeg(asin(clamp(DirectionZ / Length, -1, 1)))'),
           ] + create_at('RocketTrail', ['StartX', 'StartY', 'StartZ']) + [
               act('LinkedObjects::LinkObjects', '', 'Rocket', 'RocketTrail'),
           ] + create_at('MuzzleFlash', muzzle(60, 14, 10)) + [
               play('RocketLaunch', 70, '0.9 + RandomFloat(0.15)'),
               set_var('Impact', 'max(Impact, 0.25)'), set_var('Recoil', '1'),
           ]),
        for_each('Rocket', [], [act('SetNumberObjectVariable', 'Rocket', 'Life', '-', 'TimeDelta()'),
                                set_var('Step', '%d * TimeDelta()' % ROCKET_SPEED)], [
            ev([XC('Raycast', 'Rocket.CenterX()', 'Rocket.CenterY()', 'Rocket.Object3D::CenterZ()',
                   'Rocket.Variable(DirectionX)', 'Rocket.Variable(DirectionY)', 'Rocket.Variable(DirectionZ)', 'Step',
                   '"Shatter"')],
               [X('Explode', 'Destruction::RayHitX() - Rocket.Variable(DirectionX) * 6',
                  'Destruction::RayHitY() - Rocket.Variable(DirectionY) * 6',
                  'max(5, Destruction::RayHitZ() - Rocket.Variable(DirectionZ) * 6)', str(ROCKET_RADIUS), '1'),
                act('SetNumberObjectVariable', 'Rocket', 'Life', '=', '-1'), set_var('Chain', '1', '+'),
                act('ResetTimer', '', '"Chain"')]),
            ev([cond('NumberObjectVariable', 'Rocket', 'Life', '>', '0')], [
                act('SetCenter', 'Rocket', '+', 'Rocket.Variable(DirectionX) * Step', '+', 'Rocket.Variable(DirectionY) * Step'),
                act('Scene3D::Base3DBehavior::SetCenterZ', 'Rocket', 'Object3D', '+', 'Rocket.Variable(DirectionZ) * Step'),
            ], [
                ev([cond('LinkedObjects::PickObjectsLinkedTo', '', 'RocketTrail', 'Rocket')], [
                    act('SetCenter', 'RocketTrail', '=', 'Rocket.CenterX() - Rocket.Variable(DirectionX) * 30', '=',
                        'Rocket.CenterY() - Rocket.Variable(DirectionY) * 30'),
                    act('Scene3D::Base3DBehavior::SetCenterZ', 'RocketTrail', 'Object3D', '=',
                        'Rocket.Object3D::CenterZ() - Rocket.Variable(DirectionZ) * 30'),
                ]),
            ]),
            ev([cond('NumberObjectVariable', 'Rocket', 'Life', '<=', '0')], [], [
                comment('At the end of its range, a rocket explodes in the air.'),
                ev([cond('NumberObjectVariable', 'Rocket', 'Life', '>', '-1')],
                   [X('Explode', 'Rocket.CenterX()', 'Rocket.CenterY()', 'Rocket.Object3D::CenterZ()', str(ROCKET_RADIUS), '1')]),
                ev([cond('LinkedObjects::PickObjectsLinkedTo', '', 'RocketTrail', 'Rocket')], [act('Delete', 'RocketTrail', '')]),
                ev([], [act('Delete', 'Rocket', '')]),
            ]),
        ]),
    ]),
    group('Cannon', [
        comment('A heavy shot: a round hole through what it hits (through windows), a push for a car or a falling piece.'),
        ev([cond('BooleanVariable', 'FireCannon', 'True', '')],
           [act('SetBooleanVariable', 'FireCannon', 'False', '')] + create_at('MuzzleFlash', muzzle(50, 16, 12)) + [
               play('CannonShot', 75, '0.62 + RandomFloat(0.08)'),
               set_var('Impact', 'max(Impact, 0.3)'), set_var('Recoil', '1'),
               X('PunchHole', *EYE, *AIM, '6000', '22', '44'),
           ], [
            ev([cond('BuiltinCommonInstructions::CompareNumbers', 'Destruction::PunchedPieces()', '>', '0')],
               [set_var('Chain', '1', '+'), act('ResetTimer', '', '"Chain"')]),
        ]),
    ]),
    group('Cutter', [
        comment('The beam cuts a thin slit where it hits, every frame while it is on. It starts at the muzzle of the '
                'cutter and ends where the cut is (the hit of the last ray).'),
        ev([cond('BooleanVariable', 'CutterOn', 'True', '')],
           [X('Cut', *EYE, *AIM, '1600', '1')] + set_xyz('BeamEnd', ['EyeX + AimX * 1600', 'EyeY + AimY * 1600',
                                                                     'EyeZ + AimZ * 1600']) +
           [set_var('Recoil', 'max(Recoil, 0.15 + RandomFloat(0.1))')], [
            ev([cond('BuiltinCommonInstructions::CompareNumbers', 'Destruction::RayHitDistance()', '>=', '0')],
               set_xyz('BeamEnd', ['Destruction::RayHitX()', 'Destruction::RayHitY()', 'Destruction::RayHitZ()'])),
            ev([], [act('LaserBeam3D::Draw', '', '""', *muzzle(60, 25, 19), 'BeamEndX', 'BeamEndY', 'BeamEndZ', '1.2', '')]),
            ev([cond('BooleanVariable', 'CutterSound', 'False', '')],
               [act('PlaySoundCanal', '', 'Laser', '7', 'yes', '45', '1'),
                act('SetBooleanVariable', 'CutterSound', 'True', '')]),
        ]),
        ev([cond('BooleanVariable', 'CutterOn', 'False', '')], [act('LaserBeam3D::Hide', '', '""', '')], [
            ev([cond('BooleanVariable', 'CutterSound', 'True', '')],
               [act('StopSoundCanal', '', '7'), act('SetBooleanVariable', 'CutterSound', 'False', '')]),
        ]),
    ]),
    group('Charges', [
        comment('A charge is planted where the crosshair points, up to 9 m away. It sticks on the piece it is on (the '
                '"Stuck on a piece" behavior): it falls with it.'),
        ev([cond('BooleanVariable', 'PlantCharge', 'True', '')], [act('SetBooleanVariable', 'PlantCharge', 'False', '')], [
            ev([var_is('ChargesCount', '>=', str(MAX_CHARGES))],
               message('"%d CHARGES MAX - DETONATE THEM FIRST"' % MAX_CHARGES)),
            ev([var_is('ChargesCount', '<', str(MAX_CHARGES)), ray(EYE, AIM, 900)],
               create_at('Charge', ['Destruction::RayHitX() + Destruction::RayHitNormalX() * 6',
                                    'Destruction::RayHitY() + Destruction::RayHitNormalY() * 6',
                                    'Destruction::RayHitZ() + Destruction::RayHitNormalZ() * 6']) +
               [act('SetAngle', 'Charge', '=', 'ToDeg(atan2(Destruction::RayHitNormalY(), Destruction::RayHitNormalX()))'),
                play('Plant', 60, '1')]),
            ev([var_is('ChargesCount', '<', str(MAX_CHARGES)), ray(EYE, AIM, 900, inverted=True)],
               message('"TOO FAR - GET CLOSER TO PLANT A CHARGE"')),
        ]),
        comment('Detonation: the charges blow one after the other.'),
        ev([cond('BooleanVariable', 'Detonate', 'True', '')], [act('SetBooleanVariable', 'Detonate', 'False', ''),
                                                               set_var('Fuse', '0')], [
            for_each('Charge', [cond('ObjectVariableAsBoolean', 'Charge', 'Armed', 'False')], [
                act('SetBooleanObjectVariable', 'Charge', 'Armed', 'True', ''),
                act('SetNumberObjectVariable', 'Charge', 'Fuse', '=', 'Fuse'), set_var('Fuse', '0.14', '+')]),
            ev([var_is('Fuse', '>', '0')], [play('Beep', 60, '1.2')]),
        ]),
        comment('A blast next to a charge, or the loss of the piece it was on, sets it off.'),
        ev([cond('ObjectVariableAsBoolean', 'Charge', 'Armed', 'False'), XC('IsInBlast', 'Charge', '1.5')],
           [act('SetBooleanObjectVariable', 'Charge', 'Armed', 'True', ''), act('SetNumberObjectVariable', 'Charge', 'Fuse', '=', '0.15')]),
        ev([cond('ObjectVariableAsBoolean', 'Charge', 'Armed', 'False'),
            cond('Destruction::StuckOnPiece::HasLostItsPiece', 'Charge', 'StuckOnPiece', '')],
           [act('SetBooleanObjectVariable', 'Charge', 'Armed', 'True', ''), act('SetNumberObjectVariable', 'Charge', 'Fuse', '=', '0.1')]),
        ev([cond('ObjectVariableAsBoolean', 'Charge', 'Armed', 'True')],
           [act('SetNumberObjectVariable', 'Charge', 'Fuse', '-', 'TimeDelta()')]),
        for_each('Charge', [cond('ObjectVariableAsBoolean', 'Charge', 'Armed', 'True'),
                            cond('NumberObjectVariable', 'Charge', 'Fuse', '<=', '0')], [
            X('Explode', 'Charge.CenterX()', 'Charge.CenterY()', 'Charge.Object3D::CenterZ()', str(CHARGE_RADIUS), '2'),
            set_var('Chain', '1', '+'), act('ResetTimer', '', '"Chain"'),
            act('Delete', 'Charge', '')]),
        ev([], [set_var('ChargesCount', '0')]),
        ev([cond('ObjectVariableAsBoolean', 'Charge', 'Armed', 'False')],
           [set_var('ChargesCount', 'PickedInstancesCount(Charge)')]),
    ]),
    group('Cars', [
        comment('A wrecked car (its health reached 0: it exploded) is replaced by a burning wreck thrown in the air.'),
        for_each('Cars', [cond('Destruction::Wreckable::WasWrecked', 'Cars', 'Wreckable', '')],
                 [act('Create', '', 'CarWreck', 'Cars.X()', 'Cars.Y()', '""'),
                  act('SetCenter', 'CarWreck', '=', 'Cars.CenterX()', '=', 'Cars.CenterY()'),
                  act('Scene3D::Base3DBehavior::SetZ', 'CarWreck', 'Object3D', '=', 'Cars.Object3D::Z()'),
                  act('SetAngle', 'CarWreck', '=', 'Cars.Angle()'),
                  act('Physics3D::Physics3DBehavior::SetLinearVelocityZ', 'CarWreck', 'Physics3D', '=', '450'),
                  act('Physics3D::Physics3DBehavior::SetAngularVelocityX', 'CarWreck', 'Physics3D', '=', 'RandomFloatInRange(-2, 2)'),
                  act('Physics3D::Physics3DBehavior::SetAngularVelocityY', 'CarWreck', 'Physics3D', '=', 'RandomFloatInRange(-2, 2)')] +
                 create_at('Fire', ['Cars.CenterX()', 'Cars.CenterY()', 'Cars.Object3D::CenterZ()']) +
                 [act('Delete', 'Cars', ''), set_var('CarsWrecked', '1', '+')] +
                 add_points(750, 'CAR WRECKED')),
    ]),
    group('Score', [
        comment('Points for the tons brought down, multiplied by the chain: every blast, hole or collapse in less than '
                '2.5 seconds after the previous one makes the chain longer, every 6 of them add 1 to the multiplier.'),
        ev([], [set_var('Impact', 'max(Impact, Destruction::ImpactIntensity())')]),
        ev([cond('BuiltinCommonInstructions::CompareNumbers', 'Destruction::CollapsedTons()', '>', '0')],
           [set_var('Chain', '1', '+'), act('ResetTimer', '', '"Chain"')]),
        ev([var_is('Chain', '>', '0'), cond('CompareTimer', '', '"Chain"', '>=', '2.5')], [set_var('Chain', '0')]),
        ev([], [set_var('Multiplier', '1 + min(4, floor(Chain / 6))'), set_var('BestChain', 'max(BestChain, Chain)')]),
        ev([cond('BuiltinCommonInstructions::CompareNumbers', 'Destruction::TonsDown()', '>', '0')], [
            set_var('Gained', 'Destruction::TonsDown() * 40 * Multiplier'),
            set_var('Score', 'Gained', '+'), set_var('PopupPoints', 'Gained', '+'),
            set_var('PopupTons', 'Destruction::TonsDown()', '+')]),
        for_each_demolished(),
        comment('The points of the last 0.7 seconds, in a popup.'),
        ev([var_is('PopupPoints', '>=', '1'), cond('CompareTimer', '', '"Popup"', '>=', '0.7')], [act('ResetTimer', '', '"Popup"')], [
            ev([var_is('PopupPoints', op, '2000')], [
                act('ScorePopups::Show', '', 'Popup', '"HUD"', '"+" + NumberFormatting::FormatNumber(PopupPoints) + "   " + '
                    'ToString(round(PopupTons * 10) / 10) + " t"', big, '')]) for op, big in (('>=', 'yes'), ('<', 'no'))] + [
            ev([], [set_var('PopupPoints', '0'), set_var('PopupTons', '0')])]),
        ev([], [set_var('BuildingsDown', 'Destruction::BuildingsDown()'), set_var('Tons', 'Destruction::Tons()')]),
        ev([cond('CompareTimer', '', '"Message"', '>=', '2.5')], [act('SetStringVariable', 'Message', '=', '""')]),
        comment('The camera shakes with the blasts and the collapses (the gamepad vibrates).'),
        ev([var_is('Impact', '>', '0.05')], [act('CameraShake::ShakeCamera', '', '0.12 + Impact * 0.5', '0', '0.25', '')]),
        ev([var_is('Impact', '>', '0.3'), GAMEPAD], [act('Gamepads::A_Vibrate_controller', '', '1', '0.1 + Impact * 0.3', '')]),
        ev([], [set_var('Impact', '0')]),
    ]),
    group('HUD', [
        ev([], [
            set_text('TimerText', 'NumberFormatting::FormatTime(TimeLeft)'),
            set_text('ScoreText', 'NumberFormatting::FormatNumber(Score) + " pts"'),
            set_text('StatsText', '"BUILDINGS  " + ToString(BuildingsDown) + "/" + ToString(Destruction::BuildingsCount())'
                     ' + "     CARS  " + ToString(CarsWrecked) + "     TONS  " + ToString(round(Tons))'),
            set_text('MessageText', 'Message'),
            act('ScorePopups::Update', '', ''),
        ]),
        ev([var_is('Multiplier', '>', '1')], [
            set_text('ChainText', '"x" + ToString(Multiplier) + " CHAIN  (" + ToString(Chain) + ")"'),
            act('Montre', 'ChainText', '')]),
        ev([var_is('Multiplier', '<=', '1')], [act('Cache', 'ChainText')]),
        ev([cond('NumberObjectVariable', 'SlotPanel', 'Slot', '=', 'Weapon')], [act('SetAnimationName', 'SlotPanel', '"Active"')]),
        ev([cond('NumberObjectVariable', 'SlotPanel', 'Slot', '!=', 'Weapon')], [act('SetAnimationName', 'SlotPanel', '"Idle"')]),
        ev([cond('DepartScene', '')], [], [
            ev([cond('NumberObjectVariable', 'SlotIcon', 'Slot', '=', str(k + 1))], [act('SetAnimationName', 'SlotIcon', '"%s"' % anim)])
            for k, (anim, _) in enumerate(WEAPONS)] + [
            ev([cond('NumberObjectVariable', 'KeyText', 'Slot', '=', str(k + 1))], [set_text('KeyText', '"%d"' % (k + 1))])
            for k in range(len(WEAPONS))] + [
            ev([cond('NumberObjectVariable', 'SlotName', 'Slot', '=', str(k + 1))], [set_text('SlotName', '"%s"' % label)])
            for k, (weapon, label) in enumerate(WEAPONS) if weapon != 'Charge']),
        ev([cond('NumberObjectVariable', 'SlotName', 'Slot', '=', '3')],
           [set_text('SlotName', '"Charges " + ToString(ChargesCount) + "/%d"' % MAX_CHARGES)]),
    ] + [
        ev([var_is('Weapon', '=', str(k + 1))],
           [act('SetAnimationName', 'FireIcon', '"%s"' % WEAPONS[k][0])] +
           [act('Montre', m, '') if m == VIEW_MODELS[k] else act('Cache', m) for m in VIEW_MODELS],
           [ev([svar_is('ControlKind', kind)], [set_text('HintText', '"%s"' % WEAPON_HINTS[kind][k])]) for kind in WEAPON_HINTS] +
           [ev([KEYBOARD, NO_LOCK], [set_text('HintText', '"%s"' % DRAG_HINTS[k])])])
        for k in range(len(WEAPONS))
    ] + [
        ev([KEYBOARD, PLAYING, cond('MousePointerLock::isPointerActuallyLocked', '', '', inverted=True),
            cond('BuiltinCommonInstructions::Not', sub=[NO_LOCK])],
           [set_text('HintText', '"CLICK  to aim with the mouse"')]),
        ev([var_is('AimDistance', '>=', '0')], [set_text('AimText', 'ToString(round(AimDistance / 50)) + " m"')]),
        ev([var_is('AimDistance', '<', '0')], [set_text('AimText', '""')]),
        comment('Touch controls: the fire button shows the weapon, the detonator shows once a charge is planted.'),
        ev([TOUCH], [act('MettreXY', 'FireIcon', '=', 'FireButton.CenterX() - FireIcon.Width() / 2',
                         '=', 'FireButton.CenterY() - FireIcon.Height() / 2')]),
        ev([or_(button('FireButton'), button('FireButton', 'IsPressedOutside'))], [act('SetAnimationName', 'FireButton', '"Pressed"')]),
        ev([button('FireButton', inverted=True), button('FireButton', 'IsPressedOutside', inverted=True)],
           [act('SetAnimationName', 'FireButton', '"Idle"')]),
        ev([var_is('Weapon', '=', '3'), var_is('ChargesCount', '>', '0')], [act('Montre', 'DetonateButton', '')]),
        ev([or_(var_is('Weapon', '!=', '3'), var_is('ChargesCount', '=', '0'))], [act('Cache', 'DetonateButton')]),
        comment('First person weapon: recoil kick.'),
        ev([], [act('Scene3D::Base3DBehavior::SetZ', 'ViewRocket', 'Object3D', '=', '-100 + Recoil * 45'),
                act('Scene3D::Base3DBehavior::SetZ', 'ViewCutter', 'Object3D', '=', '-100 + Recoil * 12'),
                act('Scene3D::Base3DBehavior::SetZ', 'ViewCharge', 'Object3D', '=', '-100 + Recoil * 20'),
                act('Scene3D::Base3DBehavior::SetZ', 'ViewCannon', 'Object3D', '=', '-100 + Recoil * 35')]),
    ]),
    group('Performance and quality', [
        comment('F2 shows the frame rate, the draw calls and the pieces. F3 changes the quality of the destruction '
                '(falling pieces, debris, their shadows, dust and smoke).'),
        ev([key_just('F2')], [act('SetBooleanVariable', 'ShowStats', 'Toggle', '')]),
        ev([cond('BooleanVariable', 'ShowStats', 'True', '')], [
            act('Montre', 'DebugText', ''),
            set_text('DebugText', 'PerformanceStats::Summary() + NewLine() + "Pieces  " + '
                     'ToString(Destruction::StandingPieces()) + " standing, " + ToString(Destruction::MovingPieces()) + '
                     '" falling" + NewLine() + "Quality  " + Destruction::Quality() + "  (F3)"')]),
        ev([cond('BooleanVariable', 'ShowStats', 'False', '')], [act('Cache', 'DebugText')]),
        ev([key_just('F3')], [set_var('QualityLevel', 'mod(QualityLevel + 1, 3)')], [
            ev([var_is('QualityLevel', '=', str(k))], [X('SetQuality', '"%s"' % q)])
            for k, q in enumerate(['High', 'Medium', 'Low'])]),
    ]),
    group('End of the round', [
        comment('Behind the results, the camera circles above the city.'),
        ev([svar_is('State', 'over')], orbit_camera()),
        ev([svar_is('State', 'over'), ONCE], [
            act('SetBooleanVariable', 'CutterOn', 'False', ''),
            # No pause during the results: Escape goes back to the title.
            act('PauseMenu::PauseDialog::Close', 'PauseDialog', ''),
            act('Delete', 'PauseDialog', ''),
            act('ActivateBehavior', 'Player', 'Shooter3DKeyboardMapper', 'no'),
            act('ActivateBehavior', 'Player', 'Shooter3DMultitouchMapper', 'no'),
            act('ActivateBehavior', 'Player', 'Shooter3DGamepadMapper', 'no'),
            act('ActivateBehavior', 'Player', 'FirstPersonGamepadMapper', 'no'),
            act('MousePointerLock::ExitPointerLock', '', ''),
            act('LaserBeam3D::Hide', '', '""', ''),
            act('StopSoundCanal', '', '7'),
            act('ReadNumberFromStorage', '"RubbleRush"', '"BestScore"', '', 'BestScore'),
            set_var('BestScore', 'max(BestScore, round(Score))'),
            act('EcrireFichierExp', '"RubbleRush"', '"BestScore"', 'BestScore'),
            act('ShowLayer', '', '"Overlay"'),
            act('HideLayer', '', '"HUD"'),
            act('HideLayer', '', '"Gun Layer"'),
            act('HideLayer', '', '"Crosshair Layer"'),
            act('HideLayer', '', '"MobileControls"'),
            act('ResetTimer', '', '"Results"'),
            set_text('TitleText', '"TIME\'S UP"'),
            set_text('BodyText', '"SCORE  " + NumberFormatting::FormatNumber(Score) + "" + NewLine() + "BEST  " + '
                     'NumberFormatting::FormatNumber(BestScore) + "" + NewLine() + "" + NewLine() + "Buildings demolished  " + '
                     'ToString(BuildingsDown) + " / " + ToString(Destruction::BuildingsCount()) + "" + NewLine() + '
                     '"Tons of rubble  " + ToString(round(Tons)) + "" + NewLine() + "Cars wrecked  " + ToString(CarsWrecked) + '
                     '"" + NewLine() + "Longest chain  " + ToString(BestChain)'),
        ]),
        ev([svar_is('State', 'over'), cond('CompareTimer', '', '"Results"', '>=', '1')], [], [
            ev([or_(cond('PanelSpriteButton::PanelSpriteButton::IsClicked', 'PlayAgainButton', ''),
                    cond('KeyPressed', '', 'r'), cond('KeyPressed', '', 'Return'), pad('A', True), pad('Start', True))],
               [scene_change('City')]),
            ev([or_(cond('PanelSpriteButton::PanelSpriteButton::IsClicked', 'MainMenuButton', ''),
                    cond('KeyPressed', '', 'Escape'), pad('B', True))], [scene_change('Title')]),
        ]),
    ]),
]

# ------------------------------------------------------------------ title scene events
title_events = [
    comment('Title screen: the menu on the left, the city seen from above behind it. "Play" starts the round.'),
    ev([cond('DepartScene', '')], [
        act('ReadNumberFromStorage', '"RubbleRush"', '"BestScore"', '', 'BestScore'),
        act('TitleMenu::TitleMenu::SetFooter', 'Menu', '"BEST SCORE  " + NumberFormatting::FormatNumber(BestScore)', ''),
    ]),
    ev([], orbit_camera()),
] + control_kind_at_start() + [
    ev([KEYBOARD], [set_text('HowToText', '"WASD  move     SPACE  jump" + NewLine() + "MOUSE  aim     CLICK  fire" + '
                                         'NewLine() + "1 2 3 4  /  Q  /  WHEEL  weapons" + NewLine() + "ESC  pause"')]),
    ev([GAMEPAD], [set_text('HowToText', '"LEFT STICK  move     A  jump" + NewLine() + "RIGHT STICK  aim     RT  fire" + '
                                        'NewLine() + "LB  RB  weapons     LT  detonate" + NewLine() + "START  pause"')]),
    ev([TOUCH], [set_text('HowToText', '"LEFT THUMB  move" + NewLine() + "RIGHT THUMB  drag to aim, tap to fire" + '
                                      'NewLine() + "FIRE  hold it for the cutter" + NewLine() + "Tap a weapon to choose it"')]),
    comment('With the mouse, the click on "Play" already locks the pointer for the round.'),
    ev([cond('TitleMenu::TitleMenu::WasPlayClicked', 'Menu', '')], [], [
        ev([KEYBOARD], [act('MousePointerLock::RequestPointerLock', '', '')]),
        ev([], [scene_change('City')]),
    ]),
]

# ------------------------------------------------------------------ assemble
keep_ext = ['PhysicsCharacter3DKeyMapper', 'ParticleEmitter3D', 'CameraShake', 'Crosshair']
# Mouse Pointer Lock 0.4.0, fixed for iOS touch identifiers and frames that refuse the lock (see
# extensions/README.md): to be replaced by the extension of the store once it has these fixes.
pointer_lock_ext = json.load(open(os.path.join(HERE, 'extensions', 'MousePointerLock.json')))


def load_extension(name):
    for sub in ('reviewed', 'community'):
        path = os.path.join(EXTENSIONS_SRC, sub, name + '.json')
        if os.path.exists(path):
            return json.load(open(path))
    raise FileNotFoundError(name + ' extension not found in ' + EXTENSIONS_SRC)


# Touch controls, title menu and pause dialog, with the variants of the menus and of their buttons.
store_ext = [load_extension(n) for n in ['SpriteMultitouchJoystick', 'ButtonStates', 'Gamepads', 'PanelSpriteButton',
                                         'PauseMenu', 'TitleMenu']]
for e in store_ext:
    for o in e.get('eventsBasedObjects', []):
        variants = ui_variants.get(e['name'] + '::' + o['name'], {})
        o['variants'] = o.get('variants', []) + [variants[n] for n in sorted(variants)]
# The destruction, the buildings and the helpers of the game (extensions.py), with the area placeholder of the
# Building object as in the 3D terrain extension.
area_placeholder = next(o for o in load_extension('Terrain3D')['eventsBasedObjects'][0]['objects']
                        if o['name'] == 'AreaPlaceholder')
game_ext = ([extensions.destruction_extension(), extensions.buildings_extension(copy.deepcopy(area_placeholder))] +
            extensions.helper_extensions())
project['eventsFunctionsExtensions'] = ([e for e in base['eventsFunctionsExtensions'] if e['name'] in keep_ext] +
                                       [pointer_lock_ext] + store_ext + game_ext)
project['resources'] = {'resources': resources, 'resourceFolders': []}
project['properties']['name'] = 'Rubble Rush'
project['properties']['description'] = 'Tear a city block down in three minutes with rockets, a cutter and demolition charges.'
project['properties']['version'] = '2.0.0'
project['properties']['templateSlug'] = ''
project['properties']['projectUuid'] = '9776a0bf-ef05-4033-bf8b-6b5b1941f8e6'
project['properties']['packageName'] = 'com.example.rubblerush'
project['properties']['antialiasingMode'] = 'MSAA'
# The game is 720 high and as wide as the screen (phones, tablets and monitors).
project['properties']['sizeOnStartupMode'] = 'adaptWidth'
project['properties']['adaptGameResolutionAtRuntime'] = True
project['properties']['orientation'] = 'landscape'
project['firstLayout'] = 'Title'
# "Touch" or "Keyboard": the controls shown, from the last device used.
project['variables'] = [{'name': 'ControlKind', 'type': 'string', 'value': ''}]
project['tests'] = []

scene = copy.deepcopy(base['layouts'][0])
scene['name'] = 'City'
scene['mangledName'] = 'City'
scene['r'], scene['v'], scene['b'] = 170, 200, 230
scene['objects'] = objects
scene['instances'] = instances
scene['events'] = events
scene['objectsGroups'] = [{'name': 'Cars', 'objects': [{'name': n} for n, _ in CARS]}]


def var(name, typ, value):
    return {'name': name, 'type': typ, 'value': value, 'persistentUuid': uid()}


scene['variables'] = [var('State', 'string', 'playing'), var('Weapon', 'number', 1), var('RoundDuration', 'number', 180),
                      var('TimeLeft', 'number', 180), var('Shake', 'number', 0), var('Score', 'number', 0),
                      var('BuildingsDown', 'number', 0), var('Tons', 'number', 0),
                      var('ShownControlKind', 'string', ''), var('WasLocked', 'boolean', False),
                      var('TapShot', 'boolean', False), var('Tapping', 'boolean', False), var('TapTouchId', 'number', 0), var('TapStartX', 'number', 0),
                      var('TapStartY', 'number', 0)]
# Score and chain.
scene['variables'] += [var(n, 'number', 1 if n == 'Multiplier' else 0) for n in
                       ['Chain', 'Multiplier', 'BestChain', 'Gained', 'PopupPoints', 'PopupTons', 'CarsWrecked', 'BestScore']]
scene['variables'] += [var('Message', 'string', '')]
# Aim, weapons and effects.
scene['variables'] += [var(n, 'number', -1 if n == 'AimDistance' else 0) for n in
                       ['EyeX', 'EyeY', 'EyeZ', 'Yaw', 'Pitch', 'AimX', 'AimY', 'AimZ', 'RightX', 'RightY', 'AimDistance', 'AimRayDelay',
                        'TargetX', 'TargetY', 'TargetZ', 'StartX', 'StartY', 'StartZ', 'DirectionX', 'DirectionY',
                        'DirectionZ', 'Length', 'Step', 'BeamEndX', 'BeamEndY', 'BeamEndZ', 'ChargesCount', 'Fuse',
                        'Impact', 'Recoil', 'OrbitTime', 'OrbitAngle', 'QualityLevel']]
scene['variables'] += [var(n, 'boolean', False) for n in
                       ['FireRocket', 'FireCannon', 'CutterOn', 'CutterSound', 'PlantCharge', 'Detonate', 'ShowStats']]

# Layers: 3D world, first person weapon, crosshair, HUD, overlay.
layers = copy.deepcopy(base['layouts'][0]['layers'])
world_layer = layers[0]
for e in world_layer['effects']:
    if e['effectType'] == 'Scene3D::Skybox':
        e['stringParameters'].update({'frontFaceResourceName': 'sky/Front', 'backFaceResourceName': 'sky/Back',
                                      'leftFaceResourceName': 'sky/Left', 'rightFaceResourceName': 'sky/Right',
                                      'topFaceResourceName': 'sky/Top', 'bottomFaceResourceName': 'sky/Bottom'})
    if e['effectType'] == 'Scene3D::DirectionalLight':
        e['doubleParameters'].update({'elevation': 50, 'rotation': 35, 'intensity': 1.05, 'frustumSize': 4000,
                                      'shadowDistance': 3000, 'distanceFromCamera': 2000})
    if e['effectType'] == 'Scene3D::AmbientLight':
        e['doubleParameters']['intensity'] = 0.15
world_layer['effects'].append({'effectType': 'Scene3D::HemisphereLight', 'name': 'Sky light', 'doubleParameters':
                               {'elevation': 90, 'intensity': 0.55, 'rotation': 0}, 'stringParameters':
                               {'groundColor': '120;110;100', 'skyColor': '200;220;255', 'top': 'Z+'}, 'booleanParameters': {}})
world_layer['effects'].append({'effectType': 'Scene3D::LinearFog', 'name': 'Haze', 'doubleParameters': {'near': 2500, 'far': 9000},
                               'stringParameters': {'color': '205;215;225'}, 'booleanParameters': {}})
world_layer['effects'].append({'effectType': 'Scene3D::N8AO', 'name': 'Ambient occlusion', 'doubleParameters':
                               {'radius': 55, 'distanceFalloff': 1, 'intensity': 2.2},
                               'stringParameters': {'color': '0;0;0', 'quality': 'Medium'}, 'booleanParameters': {}})
world_layer['effects'].append({'effectType': 'Scene3D::Bloom', 'name': 'Bloom', 'doubleParameters':
                               {'strength': 0.25, 'radius': 0.4, 'threshold': 0.9}, 'stringParameters': {}, 'booleanParameters': {}})
world_layer['effects'].append({'effectType': 'Scene3D::ToneMapping', 'name': 'Tone mapping', 'doubleParameters': {'exposure': 1.0},
                               'stringParameters': {'mode': 'AgX'}, 'booleanParameters': {}})
world_layer['camera3DFarPlaneDistance'] = 12000
world_layer['camera3DFieldOfView'] = 70
world_layer['camera3DNearPlaneDistance'] = 2


def ui_layer(name):
    l = copy.deepcopy(base['layouts'][0]['layers'][1])
    l['name'] = name
    l['effects'] = []
    return l


by_name = {l['name']: l for l in layers}
# The weapon and the crosshair stay at the center of the screen, whatever its width.
for name in ['Gun Layer', 'Crosshair Layer']:
    by_name[name]['defaultCameraBehavior'] = 'do-nothing'
scene['layers'] = [world_layer, by_name['Crosshair Layer'], by_name['Gun Layer'], ui_layer('HUD'), by_name['MobileControls'],
                   ui_layer('Overlay'), ui_layer('UI')]
# Physics: 44 scene units per meter, as the destructible pieces.
for b in scene['behaviorsSharedData']:
    if b['type'] == 'Physics3D::Physics3DBehavior':
        b['worldScale'] = 44
scene['behaviorsSharedData'] = [b for b in scene['behaviorsSharedData']
                                if b['type'] != 'SpriteMultitouchJoystick::FirstPersonMultitouchMapper']
scene['behaviorsSharedData'] += [{'name': 'Anchor', 'type': 'AnchorBehavior::AnchorBehavior'},
                                 {'name': 'Shooter3DGamepadMapper', 'type': 'Gamepads::Shooter3DGamepadMapper'},
                                 {'name': 'FirstPersonGamepadMapper', 'type': 'Gamepads::FirstPersonGamepadMapper'}]


def folder_structure(folder_list):
    children = []
    folders = {}
    for fname, oname in folder_list:
        if fname is None:
            children.append({'objectName': oname})
        else:
            if fname not in folders:
                folders[fname] = {'folderName': fname, 'children': []}
                children.append(folders[fname])
            folders[fname]['children'].append({'objectName': oname})
    return {'folderName': '__ROOT', 'children': children}


scene['objectsFolderStructure'] = folder_structure(folder)

# Title scene: the same streets and buildings, seen from above, behind the title menu.
city_objects, city_folder, city_instances = objects, folder, instances
objects, folder, instances = [], [], []
title_instances = [i for i in WORLD_INSTANCES if i['name'] != 'Boundary']
title_object_names = {i['name'] for i in title_instances}
for fname, oname in city_folder:
    if oname in title_object_names or oname.startswith('MaterialPalette'):
        o = copy.deepcopy(next(o for o in city_objects if o['name'] == oname))
        o['persistentUuid'] = uid()
        add_object(o, fname)
for i in title_instances:
    instances.append(dict(copy.deepcopy(i), persistentUuid=uid(), zOrder=len(instances) + 1))
ui_object(TITLE_MENU, 'Menu', {'TitleText': 'RUBBLE RUSH', 'SubtitleText': 'Bring the block down in 3 minutes',
                               'FooterText': 'BEST SCORE  0', 'PlayText': 'Play', 'ContinueText': '', 'ExtraButtons': '', 'SettingsText': '',
                               'CreditsText': '', 'QuitText': '', 'PlayScene': '', 'ShouldShowOnCreation': True})
panel('HowToPanel', 'gen/ui_panel.png', 18, 'Menus')['behaviors'].append(anchor(left=2))
text('HowToTitle', 'HOW TO PLAY', 16, color='255;176;140', folder_name='Menus')['behaviors'].append(anchor(left=2))
text('HowToText', '', 19, folder_name='Menus')['behaviors'].append(anchor(left=2))
inst('Menu', 56, 211, layer='UI')
inst('HowToPanel', 1280 - 24 - 440, 720 - 24 - 172, layer='UI', w=440, h=172)
inst('HowToTitle', 1280 - 24 - 440 + 22, 720 - 24 - 172 + 18, layer='UI')
inst('HowToText', 1280 - 24 - 440 + 22, 720 - 24 - 172 + 46, layer='UI', w=400, h=120)
title_scene = copy.deepcopy(scene)
title_scene.update({'name': 'Title', 'mangledName': 'Title', 'objects': objects, 'instances': instances,
                    'events': title_events, 'objectsGroups': [],
                    'objectsFolderStructure': folder_structure(folder), 'layers': [world_layer, ui_layer('UI')],
                    'variables': [var('BestScore', 'number', 0), var('OrbitTime', 'number', 0),
                                  var('OrbitAngle', 'number', 0)]})
objects, folder, instances = city_objects, city_folder, city_instances
project['layouts'] = [title_scene, scene]
project['externalLayouts'] = []
project['externalEvents'] = []

# Gameplay tests.
tests_dir = os.path.join(HERE, 'tests')
if os.path.isdir(tests_dir):
    for f in sorted(os.listdir(tests_dir)):
        if f.endswith('.js'):
            src = open(os.path.join(tests_dir, f)).read()
            lines = src.split('\n')
            description = lines[0][2:].strip() if lines[0].startswith('//') else ''
            project['tests'].append({'name': f[:-3].split('_', 1)[-1].replace('-', ' '), 'description': description,
                                     'type': 'gameplay', 'source': src})

out = os.path.join(GAME, '3d-rubble-rush.json')
json.dump(project, open(out, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
print('Wrote', out, '-', len(objects), 'objects,', len(instances), 'instances,', len(resources), 'resources,',
      len(BUILDINGS), 'buildings,', len(title_scene['objects']), 'objects in the title scene')
