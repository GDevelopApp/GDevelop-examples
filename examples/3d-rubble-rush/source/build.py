"""Builds the GDevelop project of Rubble Rush (../3d-rubble-rush.json).

Starts from the GDevelop "first person shooter" starter (player controller,
pointer lock, crosshair, 3D particles, camera shake extensions), then adds the
city, the Demolition extension (engine2/*.js), the HUD, the touch controls,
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

# Buildings are not objects: the Demolition extension generates and draws their pieces.
# The engine reads the material images: these objects, never placed, make the scene load them.
MAT_IMAGES = sorted('mat/' + os.path.splitext(f)[0] for f in os.listdir(os.path.join(GAME, 'assets', 'mat')))
for k in range(0, len(MAT_IMAGES), 6):
    names = (MAT_IMAGES[k:k + 6] * 6)[:6]
    cube('MaterialPalette%d' % (k // 6 + 1), names[0], 10, 10, 10,
         faces={f: n for f, n in zip(['front', 'back', 'left', 'right', 'top', 'bottom'], names)})
    folder[-1] = ('Technical', 'MaterialPalette%d' % (k // 6 + 1))
cube('Ground', 'gen/asphalt.png', 18000, 18000, 60, [physics('Static', friction=0.9)], shadow=False, repeat=True, tile=0.25)
folder[-1] = ('World', 'Ground')
cube('Sidewalk', 'gen/sidewalk.png', 100, 100, 8, [physics('Static', friction=0.9)], shadow=False, repeat=True, tile=0.6,
     faces={'left': 'gen/concrete.png', 'right': 'gen/concrete.png', 'top': 'gen/concrete.png', 'bottom': 'gen/concrete.png'})
folder[-1] = ('World', 'Sidewalk')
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
for name, src in CARS:
    model(name, src, CAR_SCALE, rot_z=90, behaviors=[physics('Dynamic', density=3.0, friction=0.7, damping=0.3)],
          folder_name='Cars')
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
model('Charge', '3D Blaster Kit/Weapon/Grenade B.glb', 150, shadow=False, folder_name='Weapons')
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
# Buildings: name, x, y (scene units, corner), width and depth (meters), floors, style, rows of the sign atlas.
# Scene units: 44 per meter (the player is 1.8 m tall).
BUILDINGS = [
    ('Grand Hotel', 560, -1160, 17.0, 13.6, 8, 'hotel', [1, 2, 3]),
    ('Brick Flats', -1160, -1010, 13.6, 10.2, 6, 'brick', [5, 7]),
    ('Old Mill', -1610, -1460, 10.2, 10.2, 4, 'warehouse', []),
    ('Glass Tower', 560, 560, 13.6, 13.6, 12, 'tower', [6]),
    ('Corner Shops', -1310, 560, 17.0, 10.2, 4, 'shops', [4, 1, 7, 3]),
    ('Office Block', 1460, -860, 13.6, 13.6, 7, 'office', [6]),
    ('Clock Tower', -860, 1260, 10.2, 10.2, 9, 'clock', [2]),
    ('Family House', 1500, 760, 10.2, 8.6, 2, 'house', []),
]
# Buildings the player can walk into (entrance: side of the open door, 0 = toward -y, 1 = +x, 2 = +y, 3 = -x)
# and climb (stairs: side of the stairwell, mirrored toward +y if flip, number of levels served).
WALKABLE = {
    'Office Block': {'entrance': 2, 'stairs': {'side': 'left', 'flip': True, 'levels': 7}},
    'Old Mill': {'entrance': 2, 'stairs': {'side': 'left', 'flip': True, 'levels': 4}},
    'Family House': {'entrance': 0, 'stairs': {'side': 'right', 'levels': 1}},
}
# Height of the ground: sidewalks are raised, roads are at 0.
GROUND = [[x0, y0, x0 + EXTENT - 350, y0 + EXTENT - 350, BASEZ] for x0 in (-EXTENT, 350) for y0 in (-EXTENT, 350)]
# The skyline: rows of buildings along the street around the play area, facing it, generated like the buildings
# of the game but only drawn (they neither break nor collide; shots stop on them). A road of 700 crosses each row.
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
# Rows of the sign atlas with shop names (row 0 is the Grand Hotel, row 6 "OFFICES").
SHOP_SIGNS = [1, 2, 3, 4, 5, 7]
SKYLINE_STYLES = [('brick', 4, 7), ('brick', 3, 6), ('shops', 3, 5), ('shops', 4, 6), ('hotel', 6, 9),
                  ('office', 6, 10), ('warehouse', 3, 4), ('tower', 10, 15)]
SKYLINE_SIZES = {'brick': (10.4, 15.6), 'shops': (11.2, 16.8), 'hotel': (14.5, 20.3), 'office': (12.6, 18.0),
                 'warehouse': (13.6, 20.4), 'tower': (12.0, 16.5)}
skyline_random = random.Random(11)


def skyline_row(side, a_from, a_to, corridor_end):
    """Buildings along the street side `side` (0: north row, facing +y; 1: east, facing -x; 2: south; 3: west),
    from a_from to a_to along the row; the building at corridor_end (a_from or a_to) also faces the main road."""
    out = []
    a = a_from
    while a_to - a > 6 * M_PX:
        style, f0, f1 = skyline_random.choice(SKYLINE_STYLES)
        w0, w1 = SKYLINE_SIZES[style]
        width = min(skyline_random.uniform(w0, w1), (a_to - a) / M_PX)
        if (a_to - a) / M_PX - width < 6:
            width = (a_to - a) / M_PX
        depth = skyline_random.uniform(11, 16)
        setback = 1.6 * M_PX
        front = {0: 2, 2: 0, 1: 3, 3: 1}[side]
        fronts = [front]
        a0, a1 = a, a + width * M_PX
        if abs(a0 - corridor_end) < 1:
            fronts.append(3 if side in (0, 2) else 0)
        if abs(a1 - corridor_end) < 1:
            fronts.append(1 if side in (0, 2) else 2)
        if side == 0:
            x, y, w, d = a0, -RING_OUTER - setback - depth * M_PX, width, depth
        elif side == 2:
            x, y, w, d = a0, RING_OUTER + setback, width, depth
        elif side == 1:
            x, y, w, d = RING_OUTER + setback, a0, depth, width
        else:
            x, y, w, d = -RING_OUTER - setback - depth * M_PX, a0, depth, width
        out.append({'name': 'Skyline %d' % (len(skyline) + len(out)), 'x': round(x, 1), 'y': round(y, 1),
                    'w': round(w, 2), 'd': round(d, 2), 'floors': skyline_random.randint(f0, f1), 'style': style,
                    'signs': skyline_random.sample(SHOP_SIGNS, 3), 'fronts': fronts, 'baseZ': BASEZ})
        # Now and then a narrow alley between two buildings.
        a = a1 + (skyline_random.choice([0, 0, 0, 2.5]) * M_PX)
    return out


M_PX = 44
skyline = []
for side in range(4):
    # The north and south rows go on past the corners, behind the ends of the east and west rows.
    end = RING_OUTER + (16.6 * M_PX if side in (0, 2) else 0)
    for a_from, a_to, corridor_end in ((-end, -350 - 1.6 * M_PX, -350 - 1.6 * M_PX),
                                       (350 + 1.6 * M_PX, end, 350 + 1.6 * M_PX)):
        skyline += skyline_row(side, a_from, a_to, corridor_end)
# At the end of each main road, a taller building closes the view.
for side, (x, y, w, d, fronts) in enumerate([(-9 * M_PX, -OUTER - 18 * M_PX, 18, 16, [2]),
                                              (OUTER + 2 * M_PX, -9 * M_PX, 16, 18, [3]),
                                              (-9 * M_PX, OUTER + 2 * M_PX, 18, 16, [0]),
                                              (-OUTER - 18 * M_PX, -9 * M_PX, 16, 18, [1])]):
    style = ['hotel', 'office', 'tower', 'hotel'][side]
    skyline.append({'name': 'Skyline end %d' % side, 'x': x, 'y': y, 'w': w, 'd': d,
                    'floors': [10, 12, 16, 9][side], 'style': style, 'signs': skyline_random.sample(SHOP_SIGNS, 3), 'fronts': fronts,
                    'baseZ': 0})
city_layout = {'buildings': [dict({'name': n, 'x': x, 'y': y, 'w': w, 'd': d, 'floors': f, 'style': st, 'signs': sg,
                                   'baseZ': BASEZ}, **WALKABLE.get(n, {})) for n, x, y, w, d, f, st, sg in BUILDINGS],
               'ground': GROUND, 'backdrop': skyline,
               # The sidewalks of the skyline, drawn with it (a block of sidewalk object would cost ~6 draw calls).
               'backdropBoxes': [[x0, y0, 0, x1, y1, BASEZ, 'sidewalk'] for x0, y0, x1, y1 in OUTER_BLOCKS]}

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


def D(name, *params):
    """Call of an action/condition of the Demolition extension."""
    return act('Demolition::' + name, '', *params, '')


def DC(name, *params, inverted=False):
    return cond('Demolition::' + name, '', *params, '', inverted=inverted)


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


LOCKED = cond('MousePointerLock::isPointerLocked', '', '')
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


WEAPON_HINTS = {
    'Keyboard': ['CLICK  to fire a rocket', 'HOLD CLICK  and drag to cut through walls',
                 'CLICK  plant a charge  -  RIGHT CLICK / F  detonate', 'CLICK  to punch through a wall'],
    'Gamepad': ['RT  fire a rocket     LB RB  weapons', 'HOLD RT  to cut through walls     LB RB  weapons',
                'RT  plant a charge  -  LT  detonate', 'RT  punch through a wall     LB RB  weapons'],
    'Touch': ['TAP  to fire a rocket', 'HOLD FIRE  and drag to cut through walls',
              'TAP  plant a charge  -  BLAST BUTTON  detonate', 'TAP  to punch through a wall'],
}

events = [
    comment('Rubble Rush: tear the city down before the time runs out. The destruction itself (blocks, '
            'structural collapse, explosions, cutter, charges, score) is handled by the "Demolition" extension.'),
    group('Start of the round', [
        ev([cond('DepartScene', '')], [
            D('Reset'),
            D('BuildCity', '"CityLayout"'),
            D('RegisterCars', '"' + ','.join(n for n, _ in CARS) + '"'),
            set_svar('State', 'playing'),
            set_var('Weapon', '1'),
            act('HideLayer', '', '"Overlay"'),
            act('Cache', 'ViewCutter'),
            act('Cache', 'ViewCharge'),
            act('Cache', 'ViewCannon'),
            act('Cache', 'Boundary'),
            act('Cache', 'MovementJoystick'),
            act('SpriteMultitouchJoystick::SpriteMultitouchJoystick::ActivateControl', 'MovementJoystick', '', ''),
            act('CameraShake::SetLayerShakable', '', 'yes', '"Gun Layer"', ''),
            act('CameraShake::SetLayerShakable', '', 'yes', '"Crosshair Layer"', ''),
            act('CameraShake::SetLayerZoomAmplitude', '', '1.5', '"Gun Layer"', ''),
            act('CameraShake::SetLayerZoomAmplitude', '', '2', '"Crosshair Layer"', ''),
            act('ResetTimer', '', '"Round"'),
            act('ResetTimer', '', '"RocketCooldown"'),
            act('ResetTimer', '', '"CannonCooldown"'),
            act('ResetTimer', '', '"LockClick"'),
        ]),
    ]),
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
                        button('FireButton', inverted=True), button('DetonateButton', inverted=True)], [
                        set_var('TapTouchId', 'StartedTouchOrMouseId(0)'),
                        set_var('TapStartX', 'TouchX(TapTouchId, "MobileControls", 0)'),
                        set_var('TapStartY', 'TouchY(TapTouchId, "MobileControls", 0)'),
                        act('ResetTimer', '', '"TapTouch"'),
                    ]),
                ]),
            ]),
        ]),
        comment('A quick tap that does not move fires. Dragging only aims.'),
        ev([cond('HasTouchEnded', '', 'TapTouchId')], [], [
            ev([cond('CompareTimer', '', '"TapTouch"', '<', '0.25'),
                cond('BuiltinCommonInstructions::CompareNumbers', 'DistanceBetweenPositions(TapStartX, TapStartY, '
                     'TouchX(TapTouchId, "MobileControls", 0), TouchY(TapTouchId, "MobileControls", 0))', '<', '30')],
               [act('SetBooleanVariable', 'TapShot', 'True', '')]),
            ev([], [set_var('TapTouchId', '0')]),
        ]),
        comment('Keyboard and mouse: a click locks the pointer for mouse-look. That click does not fire.'),
        ev([KEYBOARD, PLAYING, NOT_PAUSED, cond('MouseButtonPressed', '', 'Left'), cursor_on('PauseButton', inverted=True),
            cond('MousePointerLock::isPointerLocked', '', '', inverted=True)],
           [act('MousePointerLock::RequestPointerLock', '', ''), act('ResetTimer', '', '"LockClick"')]),
    ]),
    group('Pause', [
        comment('The pause button, Escape or P open the pause dialog. Escape first leaves the pointer lock: leaving '
                'it during the round pauses the game too.'),
        ev([PLAYING, button('PauseButton', 'IsClicked')], [act('PauseMenu::PauseDialog::Toggle', 'PauseDialog', '')]),
        ev([KEYBOARD, PLAYING, NOT_PAUSED, cond('BooleanVariable', 'WasLocked', 'True', ''),
            cond('MousePointerLock::isPointerLocked', '', '', inverted=True)],
           [act('PauseMenu::PauseDialog::Open', 'PauseDialog', '')]),
        ev([], [act('SetBooleanVariable', 'WasLocked', 'False', '')]),
        ev([KEYBOARD, LOCKED], [act('SetBooleanVariable', 'WasLocked', 'True', '')]),
        ev([cond('PauseMenu::PauseDialog::WasOpened', 'PauseDialog', '')],
           [act('MousePointerLock::ExitPointerLock', '', ''), D('SetCutterActive', 'no'),
            act('SetBooleanVariable', 'WasLocked', 'False', '')]),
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
        ev([], [D('SetCutterActive', 'no')]),
        comment('Fire with the mouse (pointer locked), the right trigger of a gamepad, the fire button of the touch '
                'controls (held: it keeps firing while the finger drags away to aim) or a quick tap.'),
        ev([PLAYING, NOT_PAUSED, or_(
                and_(KEYBOARD, LOCKED, cond('CompareTimer', '', '"LockClick"', '>=', '0.2'), cond('MouseButtonPressed', '', 'Left')),
                and_(GAMEPAD, pad('RT')),
                and_(TOUCH, or_(button('FireButton'), button('FireButton', 'IsPressedOutside'))),
                and_(TOUCH, cond('BooleanVariable', 'TapShot', 'True', '')))], [], [
            ev([var_is('Weapon', '=', '1'), cond('CompareTimer', '', '"RocketCooldown"', '>=', '0.7')],
               [act('ResetTimer', '', '"RocketCooldown"'), D('FireRocket')]),
            ev([var_is('Weapon', '=', '2')], [D('SetCutterActive', 'yes')]),
            ev([var_is('Weapon', '=', '3'), ONCE], [D('PlaceCharge')]),
            ev([var_is('Weapon', '=', '4'), cond('CompareTimer', '', '"CannonCooldown"', '>=', '0.45')],
               [act('ResetTimer', '', '"CannonCooldown"'), D('FireCannon')]),
        ]),
        ev([PLAYING, NOT_PAUSED, var_is('Weapon', '=', '3'), or_(
                and_(KEYBOARD, LOCKED, or_(cond('MouseButtonPressed', '', 'Right'), cond('KeyPressed', '', 'f'),
                                           cond('KeyPressed', '', 'e'))),
                and_(GAMEPAD, pad('LT')),
                and_(TOUCH, button('DetonateButton'))), ONCE],
           [D('DetonateCharges')]),
        ev([], [act('SetBooleanVariable', 'TapShot', 'False', '')]),
    ]),
    group('Destruction', [
        comment('Physics, blasts and collapses (Demolition extension).'),
        ev([], [D('Update')]),
        ev([], [set_var('Shake', 'Demolition::TakeShake()')]),
        ev([var_is('Shake', '>', '0.05')], [act('CameraShake::ShakeCamera', '', '0.12 + Shake * 0.5', '0', '0.25', '')]),
        ev([var_is('Shake', '>', '0.3'), GAMEPAD], [act('Gamepads::A_Vibrate_controller', '', '1', '0.1 + Shake * 0.3', '')]),
        comment('Values read by the HUD and the gameplay tests.'),
        ev([], [
            set_var('Score', 'Demolition::Score()'),
            set_var('BuildingsDown', 'Demolition::BuildingsDown()'),
            set_var('Tons', 'Demolition::Tons()'),
        ]),
    ]),
    group('HUD', [
        ev([], [
            set_text('TimerText', 'Demolition::FormatTime(TimeLeft)'),
            set_text('ScoreText', 'Demolition::FormatNumber(Score) + " pts"'),
            set_text('StatsText', '"BUILDINGS  " + ToString(BuildingsDown) + "/" + ToString(Demolition::BuildingsTotal())'
                     ' + "     CARS  " + ToString(Demolition::CarsWrecked()) + "     TONS  " + ToString(round(Tons))'),
            set_text('MessageText', 'Demolition::Message()'),
        ]),
        ev([cond('Demolition::Multiplier', '', '>', '1', '')], [
            set_text('ChainText', '"x" + ToString(Demolition::Multiplier()) + " CHAIN  (" + ToString(Demolition::Chain()) + ")"'),
            act('Montre', 'ChainText', '')]),
        ev([cond('Demolition::Multiplier', '', '<=', '1', '')], [act('Cache', 'ChainText')]),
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
           [set_text('SlotName', '"Charges " + ToString(Demolition::ChargesCount()) + "/5"')]),
    ] + [
        ev([var_is('Weapon', '=', str(k + 1))],
           [act('SetAnimationName', 'FireIcon', '"%s"' % WEAPONS[k][0])] +
           [act('Montre', m, '') if m == VIEW_MODELS[k] else act('Cache', m) for m in VIEW_MODELS],
           [ev([svar_is('ControlKind', kind)], [set_text('HintText', '"%s"' % WEAPON_HINTS[kind][k])]) for kind in WEAPON_HINTS])
        for k in range(len(WEAPONS))
    ] + [
        ev([KEYBOARD, PLAYING, cond('MousePointerLock::isPointerLocked', '', '', inverted=True)],
           [set_text('HintText', '"CLICK  to aim with the mouse"')]),
        ev([cond('Demolition::AimDistance', '', '>=', '0', '')],
           [set_text('AimText', 'ToString(round(Demolition::AimDistance() / 50)) + " m"')]),
        ev([cond('Demolition::AimDistance', '', '<', '0', '')], [set_text('AimText', '""')]),
        comment('Touch controls: the fire button shows the weapon, the detonator shows once a charge is planted.'),
        ev([TOUCH], [act('MettreXY', 'FireIcon', '=', 'FireButton.CenterX() - FireIcon.Width() / 2',
                         '=', 'FireButton.CenterY() - FireIcon.Height() / 2')]),
        ev([or_(button('FireButton'), button('FireButton', 'IsPressedOutside'))], [act('SetAnimationName', 'FireButton', '"Pressed"')]),
        ev([button('FireButton', inverted=True), button('FireButton', 'IsPressedOutside', inverted=True)],
           [act('SetAnimationName', 'FireButton', '"Idle"')]),
        ev([var_is('Weapon', '=', '3'), cond('Demolition::ChargesCount', '', '>', '0', '')], [act('Montre', 'DetonateButton', '')]),
        ev([or_(var_is('Weapon', '!=', '3'), cond('Demolition::ChargesCount', '', '=', '0', ''))], [act('Cache', 'DetonateButton')]),
        comment('First person weapon: recoil kick.'),
        ev([], [act('Scene3D::Base3DBehavior::SetZ', 'ViewRocket', 'Object3D', '=', '-100 + Demolition::Recoil() * 45'),
                act('Scene3D::Base3DBehavior::SetZ', 'ViewCutter', 'Object3D', '=', '-100 + Demolition::Recoil() * 12'),
                act('Scene3D::Base3DBehavior::SetZ', 'ViewCharge', 'Object3D', '=', '-100 + Demolition::Recoil() * 20'),
                act('Scene3D::Base3DBehavior::SetZ', 'ViewCannon', 'Object3D', '=', '-100 + Demolition::Recoil() * 35')]),
        ev([], [D('ShowPopups', '"Popup"', '"HUD"')]),
    ]),
    group('End of the round', [
        comment('Behind the results, the camera circles above the city.'),
        ev([svar_is('State', 'over')], [D('OrbitCamera')]),
        ev([svar_is('State', 'over'), ONCE], [
            D('SetCutterActive', 'no'),
            # No pause during the results: Escape goes back to the title.
            act('PauseMenu::PauseDialog::Close', 'PauseDialog', ''),
            act('Delete', 'PauseDialog', ''),
            act('ActivateBehavior', 'Player', 'Shooter3DKeyboardMapper', 'no'),
            act('ActivateBehavior', 'Player', 'Shooter3DMultitouchMapper', 'no'),
            act('ActivateBehavior', 'Player', 'Shooter3DGamepadMapper', 'no'),
            act('ActivateBehavior', 'Player', 'FirstPersonGamepadMapper', 'no'),
            act('MousePointerLock::ExitPointerLock', '', ''),
            D('SaveBestScore', '"RubbleRush"'),
            act('ShowLayer', '', '"Overlay"'),
            act('HideLayer', '', '"HUD"'),
            act('HideLayer', '', '"Gun Layer"'),
            act('HideLayer', '', '"Crosshair Layer"'),
            act('HideLayer', '', '"MobileControls"'),
            act('ResetTimer', '', '"Results"'),
            set_text('TitleText', '"TIME\'S UP"'),
            set_text('BodyText', '"SCORE  " + Demolition::FormatNumber(Score) + "" + NewLine() + "BEST  " + '
                     'Demolition::FormatNumber(Demolition::BestScore()) + "" + NewLine() + "" + NewLine() + "Buildings demolished  " + '
                     'ToString(BuildingsDown) + " / " + ToString(Demolition::BuildingsTotal()) + "" + NewLine() + "Tons of rubble  " + '
                     'ToString(round(Tons)) + "" + NewLine() + "Cars wrecked  " + ToString(Demolition::CarsWrecked()) + '
                     '"" + NewLine() + "Longest chain  " + ToString(Demolition::BestChain())'),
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
        D('Reset'),
        D('BuildCity', '"CityLayout"'),
        act('TitleMenu::TitleMenu::SetFooter', 'Menu',
            '"BEST SCORE  " + Demolition::FormatNumber(Demolition::SavedBestScore("RubbleRush"))', ''),
    ]),
    ev([], [D('OrbitCamera')]),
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


# ------------------------------------------------------------------ extension
ENGINE_DIR = os.path.join(HERE, 'engine2')
engine_code = '\n'.join(open(os.path.join(ENGINE_DIR, f)).read()
                        for f in sorted(os.listdir(ENGINE_DIR)) if f.endswith('.js'))


def param(name, typ, description, extra=None, optional=False, default=''):
    p = {'codeOnly': False, 'defaultValue': default, 'description': description, 'longDescription': '', 'name': name,
         'optional': optional, 'supplementaryInformation': extra or '', 'type': typ}
    return p


def func(name, ftype, full, description, code, params=(), sentence='', expression_type=None, private=False):
    f = {'description': description, 'fullName': full, 'functionType': ftype, 'name': name,
         'sentence': sentence or full, 'events': [js(code)], 'parameters': list(params), 'objectGroups': []}
    if expression_type:
        f['expressionType'] = {'type': expression_type}
    if private:
        f['private'] = True
    return f


W = 'const world = gdjs.__rubbleRush.get(runtimeScene);\n'
ret = lambda expr: W + 'eventsFunctionContext.returnValue = ' + expr + ';\n'

ext_functions = [
    func('onFirstSceneLoaded', 'Action', '', '', engine_code),
    func('Reset', 'Action', 'Reset the demolition', 'Start a new demolition: forget the buildings, score and chains.',
         'gdjs.__rubbleRush.reset(runtimeScene);\n', sentence='Reset the demolition'),
    func('BuildCity', 'Action', 'Build the city', 'Generate the buildings described in a scene structure variable: '
         '"buildings" (name, x, y, w and d in meters, floors, style, signs) and "ground" ([x0, y0, x1, y1, z] areas).',
         W + 'const variable = runtimeScene.getVariables().get(eventsFunctionContext.getArgument("LayoutVariable"));\n'
         'const specs = JSON.parse(gdjs.evtTools.network.variableStructureToJSON(variable));\n'
         'world.buildCity(specs);\n',
         [param('LayoutVariable', 'string', 'Name of the scene variable with the layout')],
         sentence='Build the city from the layout in scene variable _PARAM1_'),
    func('MakeDestructible', 'Action', 'Make objects destructible',
         'Replace the instances of a 3D box object by destructible pieces of a material (brickWall, stoneWall, '
         'concreteWall, concreteCol, paintWall, wood, metalFurn...). They can be cut, blasted and collapse.',
         W + 'world.makeDestructible(eventsFunctionContext.getArgument("ObjectName"), eventsFunctionContext.getArgument("Material"));\n',
         [param('ObjectName', 'string', 'Name of the 3D box object'), param('Material', 'string', 'Material')],
         sentence='Make _PARAM1_ destructible as _PARAM2_'),
    func('RegisterCars', 'Action', 'Register cars', 'Make the instances of these objects explode under blasts.',
         W + 'world.registerCars(eventsFunctionContext.getArgument("ObjectNames").split(",").map(s => s.trim()));\n',
         [param('ObjectNames', 'string', 'Object names, separated by commas')], sentence='Register the cars _PARAM1_'),
    func('Update', 'Action', 'Update the demolition', 'Move rockets, apply the cutter, collapse buildings. Run it every frame.',
         W + 'world.update(runtimeScene.getElapsedTime() / 1000);\n', sentence='Update the demolition'),
    func('OrbitCamera', 'Action', 'Orbit the camera', 'Circle the camera slowly above the city. Run it every frame.',
         W + 'world.orbitCamera(runtimeScene.getElapsedTime() / 1000);\n', sentence='Orbit the camera above the city'),
    func('FireRocket', 'Action', 'Fire a rocket', 'Fire a rocket from the camera toward the crosshair.',
         W + 'world.fireRocket();\n', sentence='Fire a rocket'),
    func('FireCannon', 'Action', 'Fire the cannon', 'Fire a cannon shot toward the crosshair: it punches a round hole through what it hits.',
         W + 'world.fireCannon();\n', sentence='Fire the cannon'),
    func('SetCutterActive', 'Action', 'Cutter beam', 'Turn the cutter beam on or off.',
         W + 'world.setCutter(eventsFunctionContext.getArgument("Active"));\n',
         [param('Active', 'yesorno', 'Beam on')], sentence='Cutter beam on: _PARAM1_'),
    func('PlaceCharge', 'Action', 'Plant a charge', 'Plant a demolition charge where the crosshair points.',
         W + 'world.placeCharge();\n', sentence='Plant a charge'),
    func('DetonateCharges', 'Action', 'Detonate charges', 'Detonate every planted charge, one after the other.',
         W + 'world.detonateCharges();\n', sentence='Detonate the charges'),
    func('ShowPopups', 'Action', 'Show score popups', 'Show the score popups with a text object, on a layer.',
         W + 'world.updatePopups(eventsFunctionContext.getArgument("TextObjectName"), eventsFunctionContext.getArgument("Layer"), '
         'runtimeScene.getElapsedTime() / 1000);\n',
         [param('TextObjectName', 'string', 'Text object name'), param('Layer', 'string', 'Layer')],
         sentence='Show score popups with _PARAM1_ on layer _PARAM2_'),
    func('SaveBestScore', 'Action', 'Save the best score', 'Save the score if it is the best one.',
         W + 'world.saveBestScore(eventsFunctionContext.getArgument("Key"));\n',
         [param('Key', 'string', 'Storage key')], sentence='Save the best score in _PARAM1_'),
]
for name, desc, expr in [
    ('Score', 'Score of the demolition', 'world.score'),
    ('Multiplier', 'Current chain multiplier', 'world.getMultiplier()'),
    ('Chain', 'Number of hits of the current chain', 'world.chain'),
    ('BestChain', 'Longest chain', 'world.bestChain'),
    ('Tons', 'Tons of building brought down', 'world.getTons()'),
    ('PiecesDetached', 'Number of pieces broken off the buildings', 'world.piecesDetached'),
    ('StandingPieces', 'Number of pieces still standing', 'world.getStandingPieces()'),
    ('MovingPieces', 'Number of falling pieces', 'world.getMovingPieces()'),
    ('BuildingsDown', 'Number of demolished buildings', 'world.buildingsDown'),
    ('BuildingsTotal', 'Number of buildings', 'world.buildings.length'),
    ('CarsWrecked', 'Number of wrecked cars', 'world.carsWrecked'),
    ('ChargesCount', 'Number of planted charges', 'world.getChargesCount()'),
    ('AimDistance', 'Distance to what the crosshair points at (-1 if nothing)', 'world.aim ? world.aim.t : -1'),
    ('TakeShake', 'Camera shake requested since the last call (0 to 1)', 'world.takeShake()'),
    ('Recoil', 'Recoil of the weapon (0 to 1)', 'world.recoil'),
    ('BestScore', 'Best score saved', 'world.bestScore || 0'),
]:
    ext_functions.append(func(name, 'ExpressionAndCondition', desc, desc + '.', ret(expr), sentence='the ' + desc.lower(),
                              expression_type='expression'))
ext_functions.append(func('SavedBestScore', 'Expression', 'Saved best score', 'Best score saved with a storage key.',
                          ret('world.loadBestScore(eventsFunctionContext.getArgument("Key"))'),
                          [param('Key', 'string', 'Storage key')], expression_type='expression'))
for name, desc, expr, params in [
    ('Message', 'Big message of the last event', 'world.lastMessage', []),
    ('FormatTime', 'Time as m:ss', '(() => { const s = Math.max(0, Math.ceil(eventsFunctionContext.getArgument("Seconds"))); '
     'return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); })()', [param('Seconds', 'expression', 'Seconds')]),
    ('FormatNumber', 'Number with thousands separators', 'Math.round(eventsFunctionContext.getArgument("Value")).toLocaleString("en-US")',
     [param('Value', 'expression', 'Value')]),
]:
    ext_functions.append(func(name, 'StringExpression', desc, desc + '.', ret(expr), params, expression_type='string'))

extension = {
    'author': '', 'category': 'Game mechanic', 'extensionNamespace': '', 'fullName': 'Demolition',
    'gdevelopVersion': '>=5.5.222', 'helpPath': '', 'iconUrl': '', 'name': 'Demolition', 'previewIconUrl': '',
    'shortDescription': 'Destructible buildings with fine fracture, structural collapse, rockets, a cutter and charges.',
    'description': 'Buildings are generated from a layout as thousands of pieces (walls, piers, slabs, window frames, '
                   'glass, furniture), drawn with a few instanced meshes and simulated with Jolt (Physics3D). Blasts '
                   'carve holes in the pieces they hit, the cutter cuts thin slits, and pieces that lose their support '
                   'fall as whole sections that break on impact. Overloaded supports crush, so buildings collapse '
                   'progressively. Any 3D box object can also be made destructible.',
    'version': '2.0.0', 'tags': ['demolition', 'destruction', '3d', 'physics'], 'authorIds': [], 'dependencies': [],
    'globalVariables': [], 'sceneVariables': [], 'eventsFunctions': ext_functions, 'eventsBasedBehaviors': [],
    'eventsBasedObjects': [],
}

# ------------------------------------------------------------------ assemble
keep_ext = ['PhysicsCharacter3DKeyMapper', 'MousePointerLock', 'ParticleEmitter3D', 'CameraShake', 'Crosshair']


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
project['eventsFunctionsExtensions'] = ([e for e in base['eventsFunctionsExtensions'] if e['name'] in keep_ext] +
                                       store_ext + [extension])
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


def to_variable(name, value):
    if isinstance(value, dict):
        return {'name': name, 'type': 'structure', 'children': [to_variable(k, v) for k, v in value.items()]}
    if isinstance(value, list):
        return {'name': name, 'type': 'array', 'children': [to_variable('', v) for v in value]}
    if isinstance(value, str):
        return {'name': name, 'type': 'string', 'value': value}
    if isinstance(value, bool):
        return {'name': name, 'type': 'boolean', 'value': value}
    return {'name': name, 'type': 'number', 'value': value}


scene['variables'] = [var('State', 'string', 'playing'), var('Weapon', 'number', 1), var('RoundDuration', 'number', 180),
                      var('TimeLeft', 'number', 180), var('Shake', 'number', 0), var('Score', 'number', 0),
                      var('BuildingsDown', 'number', 0), var('Tons', 'number', 0),
                      var('ShownControlKind', 'string', ''), var('WasLocked', 'boolean', False),
                      var('TapShot', 'boolean', False), var('TapTouchId', 'number', 0), var('TapStartX', 'number', 0),
                      var('TapStartY', 'number', 0), to_variable('CityLayout', city_layout)]
scene['variables'][-1]['persistentUuid'] = uid()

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
                    'variables': [to_variable('CityLayout', city_layout)]})
title_scene['variables'][0]['persistentUuid'] = uid()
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
