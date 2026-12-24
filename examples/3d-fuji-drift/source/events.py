# The interface, the menu and the events. Run by game.py.

# ---------------------------------------------------------------- short ways to write events


def act(kind, *parameters):
    return {'type': {'value': kind}, 'parameters': list(parameters)}


def cond(kind, *parameters, inverted=False, sub=None):
    data = {'type': {'value': kind}, 'parameters': list(parameters)}
    if inverted:
        data['type']['inverted'] = True
    if sub:
        data['subInstructions'] = sub
    return data


def event(conditions, actions, children=()):
    return {'type': 'BuiltinCommonInstructions::Standard', 'conditions': conditions, 'actions': actions, 'events': list(children)}


def comment(text):
    return {'type': 'BuiltinCommonInstructions::Comment', 'color': {'r': 255, 'g': 230, 'b': 109, 'textR': 0, 'textG': 0, 'textB': 0},
            'comment': text}


def group(name, children):
    return {'type': 'BuiltinCommonInstructions::Group', 'colorB': 228, 'colorG': 176, 'colorR': 74, 'creationTime': 0, 'name': name,
            'source': '', 'events': children, 'parameters': []}


def variable(name, value):
    kind = 'boolean' if isinstance(value, bool) else 'number' if isinstance(value, (int, float)) else 'string'
    return {'name': name, 'type': kind, 'value': value}


def set_number(name, sign, value):
    return act('SetNumberVariable', name, sign, value)


def is_number(name, sign, value):
    return cond('NumberVariable', name, sign, value)


def layer_effect(name, parameter, value):
    return act('SetLayerEffectParameter', '', '""', '"%s"' % name, '"%s"' % parameter, value)


def layer_effect_color(name, parameter, color, forest_color):
    parts = ['ToString(round(%s + %s * ForestShade))' % (a, b - a) for a, b in zip(color, forest_color)]
    return act('SetLayerEffectStringParameter', '', '""', '"%s"' % name, '"%s"' % parameter, ' + ";" + '.join(parts))


def set_flag(name, value):
    return act('SetBooleanVariable', name, 'True' if value else 'False', '')


def is_flag(name, value=True):
    return cond('BooleanVariable', name, 'True' if value else 'False', '')


def set_text(name, value):
    return act('TextContainerCapability::TextContainerBehavior::SetValue', name, 'Text', '=', value)


def is_key_pressed_now(key):
    return cond('KeyFromTextJustPressed', '', '"%s"' % key)


def is_true(expression_a, sign, expression_b):
    return cond('BuiltinCommonInstructions::CompareNumbers', expression_a, sign, expression_b)


def any_of(*conditions):
    return cond('BuiltinCommonInstructions::Or', sub=list(conditions))


ONCE = cond('BuiltinCommonInstructions::Once')
AT_START = cond('DepartScene', '')

# ---------------------------------------------------------------- interface objects

BOLD, NORMAL = resource('Barlow-BoldItalic.ttf', 'font'), resource('Barlow-SemiBold.ttf', 'font')


def anchor(left=0, top=0, right=0, bottom=0):
    return {'name': 'Anchor', 'type': 'AnchorBehavior::AnchorBehavior', 'leftEdgeAnchor': left, 'topEdgeAnchor': top,
            'rightEdgeAnchor': right, 'bottomEdgeAnchor': bottom, 'relativeToOriginalWindowSize': True, 'useLegacyBottomAndRightAnchors': False}


TOP_LEFT, TOP_RIGHT = anchor(left=1, top=1), anchor(left=2, top=1)
BOTTOM_LEFT, BOTTOM_RIGHT, CENTERED = anchor(left=1, top=2), anchor(left=2, top=2), anchor(left=4, top=2)


def sprite(folder, name, images, behaviors=(), centered=False):
    size = None
    animations = []
    for animation_name, file in images:
        from PIL import Image
        size = Image.open(os.path.join(ROOT, 'assets', file)).size
        origin = [size[0] / 2, size[1] / 2] if centered else [0, 0]
        animations.append({'name': animation_name, 'useMultipleDirections': False, 'directions': [{
            'looping': False, 'timeBetweenFrames': 0.08, 'sprites': [{
                'hasCustomCollisionMask': False, 'image': resource(file), 'points': [],
                'originPoint': {'name': 'origine', 'x': origin[0], 'y': origin[1]},
                'centerPoint': {'automatic': True, 'name': 'centre', 'x': 0, 'y': 0}, 'customCollisionMask': []}]}]})
    return add_object(folder, {'name': name, 'type': 'Sprite', 'adaptCollisionMaskAutomatically': False,
                               'updateIfNotVisible': False, 'behaviors': list(behaviors), 'animations': animations})


def text(folder, name, string, size, font=BOLD, color='255;255;255', behaviors=(), align='left'):
    return add_object(folder, {
        'name': name, 'type': 'TextObject::Text', 'behaviors': list(behaviors), 'string': string, 'font': font,
        'textAlignment': align, 'characterSize': size, 'color': dict(zip('rgb', map(int, color.split(';')))),
        'bold': False, 'italic': False, 'underlined': False, 'smoothed': True, 'tags': 'TEXT',
        'content': {'bold': False, 'isOutlineEnabled': False, 'isShadowEnabled': True, 'italic': False,
                    'outlineColor': '255;255;255', 'outlineThickness': 2, 'shadowAngle': 90, 'shadowBlurRadius': 5,
                    'shadowColor': '5;19;28', 'shadowDistance': 2, 'shadowOpacity': 160, 'smoothed': True, 'underlined': False,
                    'text': string, 'font': font, 'textAlignment': align, 'verticalTextAlignment': 'top', 'characterSize': size,
                    'lineHeight': 0, 'color': color}})


def show(name, x, y, layer='Interface', size=None, z_order=10, **options):
    return place(name, x, y, layer=layer, size=size and (*size, 0), z_order=z_order, **options)


def button(name, file, identifier, extra=()):
    return sprite('Touch controls', name, [('', file)], [BOTTOM_RIGHT, {
        'name': 'MultitouchButton', 'type': 'SpriteMultitouchJoystick::MultitouchButton', 'ControllerIdentifier': 1,
        'ButtonIdentifier': identifier, 'TouchId': 0, 'TouchIndex': 0, 'IsReleased': False, 'Radius': 0}, *extra], centered=True)


sprite('Interface', 'Stripes', [('', 'stripes.png')], [TOP_LEFT])
text('Interface', 'Title', 'FUJI DRIFT', 18, behaviors=[TOP_LEFT])
text('Interface', 'DriftText', 'North Shore', 34, behaviors=[TOP_LEFT])
text('Interface', 'LapText', 'Lap', 18, NORMAL, behaviors=[TOP_LEFT])
sprite('Interface', 'Compass', [('', 'compass.png')], [TOP_RIGHT], centered=True)
text('Interface', 'North', 'N', 16, NORMAL, behaviors=[TOP_RIGHT])
sprite('Interface', 'SoundButton', [('On', 'sound-on.png'), ('Off', 'sound-off.png')], [TOP_RIGHT], centered=True)
sprite('Interface', 'RestartButton', [('', 'restart.png')], [TOP_RIGHT], centered=True)
sprite('Interface', 'Dial', [('', 'dial.png')], [BOTTOM_RIGHT], centered=True)
sprite('Interface', 'Needle', [('', 'needle.png')], [BOTTOM_RIGHT], centered=True)
text('Interface', 'GearText', '1', 62, color='11;28;37', behaviors=[BOTTOM_RIGHT])
text('Interface', 'SpeedText', '0', 58, behaviors=[BOTTOM_RIGHT], align='right')
sprite('Interface', 'NitroIcon', [('', 'nitro.png')], [BOTTOM_RIGHT], centered=True)
sprite('Interface', 'NitroBarBackground', [('', 'bar-background.png')], [BOTTOM_RIGHT])
sprite('Interface', 'NitroBar', [('', 'bar.png')], [BOTTOM_RIGHT])

show('Stripes', 28, 26)
show('Title', 98, 30)
show('DriftText', 34, 54)
show('LapText', 36, 98)
show('Compass', 1230, 62)
show('North', 1224, 16)
show('SoundButton', 1230, 118)
show('RestartButton', 1230, 170)
DIAL_X, DIAL_Y, DIAL_SIZE = 1128, 574, 290
show('Dial', DIAL_X, DIAL_Y, size=(DIAL_SIZE, DIAL_SIZE), z_order=10)
show('Needle', DIAL_X, DIAL_Y, size=(DIAL_SIZE, DIAL_SIZE), z_order=11)
show('GearText', DIAL_X - 72, DIAL_Y - 53, z_order=12)
show('SpeedText', DIAL_X + 82, DIAL_Y - 53, z_order=12)
show('NitroIcon', DIAL_X - 34, DIAL_Y + 66, size=(34, 34), z_order=12)
show('NitroBarBackground', DIAL_X - 12, DIAL_Y + 64, size=(64, 6), z_order=12)
show('NitroBar', DIAL_X - 12, DIAL_Y + 64, size=(64, 6), z_order=13)


def child_sprite(file):
    return {'adaptCollisionMaskAutomatically': False, 'updateIfNotVisible': False, 'animations': [{
        'name': 'Idle', 'useMultipleDirections': False, 'directions': [{'looping': False, 'timeBetweenFrames': 0.08, 'sprites': [{
            'hasCustomCollisionMask': False, 'image': resource(file), 'points': [],
            'originPoint': {'name': 'origine', 'x': 0, 'y': 0}, 'centerPoint': {'automatic': True, 'name': 'centre', 'x': 0, 'y': 0},
            'customCollisionMask': []}]}]}]}


add_object('Touch controls', {
    'name': 'Joystick', 'type': 'SpriteMultitouchJoystick::SpriteMultitouchJoystick', 'variant': '', 'behaviors': [],
    'content': {'ControllerIdentifier': 1, 'JoystickIdentifier': 'Primary', 'DeadZoneRadius': 0.1},
    'childrenContent': {'Border': child_sprite('joystick-border.png'), 'Thumb': child_sprite('joystick-thumb.png')}})
pedal = {'name': 'Pedal', 'type': 'MultitouchDrivingControls::Pedal', 'ControllerIdentifier': 1, 'JoystickIdentifier': 'Secondary'}
sprite('Touch controls', 'AcceleratePedal', [('', 'button-accelerate.png')], [BOTTOM_RIGHT, {**pedal, 'Direction': 'Up'}], centered=True)
sprite('Touch controls', 'BrakePedal', [('', 'button-brake.png')], [BOTTOM_RIGHT, {**pedal, 'Direction': 'Down'}], centered=True)
button('DriftButton', 'button-drift.png', 'B')
button('NitroButton', 'button-nitro.png', 'X')
show('Joystick', 170, 560, 'TouchControls')
show('AcceleratePedal', 1170, 590, 'TouchControls', size=(150, 150))
show('BrakePedal', 1012, 636, 'TouchControls', size=(112, 112))
show('DriftButton', 1046, 500, 'TouchControls', size=(112, 112))
show('NitroButton', 1186, 430, 'TouchControls', size=(100, 100))

interface_layers = [layer('Interface'), layer('TouchControls')]

# ---------------------------------------------------------------- race

# The gears, the friction or the camera are settings of the behaviors of the car: only the rules of the game are here.
scene_variables = [
    variable('RoadDistance', 0), variable('PreviousRoadDistance', 0), variable('Speed', 0), variable('Paved', 0),
    variable('Wetness', 0), variable('DustAmount', 0), variable('ForestShade', 0), variable('Nitro', 2), variable('IsNitroUsed', False), variable('IsLapValid', False),
    variable('BestLap', 0), variable('DriftPoints', 0), variable('FieldOfView', 64), variable('IsSoundOn', True), variable('MustGoBackToRoad', False),
    variable('RoadSide', 0),
]
object_groups = []
extension_names = ['Terrain3D', 'Water3D', 'Road3D', 'CarEffects3D', 'Reflections3D', 'PhysicsCar3DKeyMapper', 'SpriteMultitouchJoystick',
                   'MultitouchDrivingControls', 'ThirdPersonCamera']

CAR_X, CAR_Y = 'Car.CenterX()', 'Car.CenterY()'
put_on_road = [
    act('SetAngle', 'Car', '=', 'Road.PointAngle(RoadDistance)'),
    act('Scene3D::Base3DBehavior::SetRotationX', 'Car', 'Object3D', '=', '0'),
    act('Scene3D::Base3DBehavior::SetRotationY', 'Car', 'Object3D', '=', '0'),
    act('SetX', 'Car', '=', 'Road.PointX(RoadDistance)'),
    act('SetY', 'Car', '=', 'Road.PointY(RoadDistance)'),
    act('Scene3D::Base3DBehavior::SetZ', 'Car', 'Object3D', '=', 'Road.PointZ(RoadDistance) + 18'),
    *[act('Physics3D::Physics3DBehavior::Set%sVelocity%s' % (kind, axis), 'Car', 'Physics3D', '=', '0')
      for kind in ('Linear', 'Angular') for axis in 'XYZ'],
    act('ThirdPersonCamera::ThirdPersonCamera::JumpToTargetedRotation', 'Car', 'ThirdPersonCamera', ''),
]

events = [
    comment('Fuji Drift\nDrive around the lake, and drift: steer and tap the hand brake (Space), then counter-steer.\n\n'
            'The car is set up in its behaviors (3D physics car, drift handling, wheel dust, engine sound...), '
            'and the landscape in the properties of its objects (terrain, road, trees...).'),
    group('Start', [
        event([AT_START], [
            act('ReadNumberFromStorage', '"FujiDrift"', '"BestLap"', '', 'BestLap'),
            act('ResetTimer', '', '"Lap"'),
            act('HideLayer', '', '"TouchControls"'),
        ]),
        event([AT_START, cond('SystemInfo::HasTouchScreen', '')], [
            act('ShowLayer', '', '"TouchControls"'),
            act('Hide', 'Joystick'),
            act('SpriteMultitouchJoystick::SpriteMultitouchJoystick::ActivateControl', 'Joystick', '', ''),
            *[act('Hide', name) for name in ('Dial', 'Needle', 'GearText', 'NitroIcon')],
            act('SetXY', 'NitroBarBackground', '=', 'NitroButton.X() - 32', '=', 'NitroButton.Y() - 66'),
            act('SetXY', 'NitroBar', '=', 'NitroButton.X() - 32', '=', 'NitroButton.Y() - 66'),
        ]),
        comment('The joystick appears under the thumb, anywhere on the left of the screen.'),
        event([cond('SystemInfo::HasTouchScreen', ''),
               cond('SpriteMultitouchJoystick::HasTouchStartedOnScreenSide', '', 'Joystick', '"Left"', '')], [
            act('SpriteMultitouchJoystick::SpriteMultitouchJoystick::TeleportAndPress', 'Joystick', '')]),
        comment('Lighter visuals for phones.'),
        event([AT_START, cond('SystemInfo::IsMobile', '')], [act('EnableLayerEffect', '', '""', '"Glow"', 'no'),
            act('EnableLayerEffect', '', '""', '"Sun rays"', 'no'), act('Hide', 'Grass'), act('Hide', 'ForestGrass'),
            act('EnableLayerEffect', '', '""', '"Mood"', 'no'),
            act('EnableLayerEffect', '', '""', '"Contact shadows"', 'no'),
            act('SetLayerEffectParameter', '', '""', '"Sun"', '"distantShadowDistance"', '0'),
            act('SetLayerEffectStringParameter', '', '""', '"Sun"', '"shadowQuality"', '"medium"'),
            act('Reflections3D::RealTimeReflections::SetUpdated', 'Car', 'Reflections', 'no', '')]),
    ]),
    group('Ground under the car', [
        event([], [
            set_number('PreviousRoadDistance', '=', 'RoadDistance'),
            set_number('RoadDistance', '=', 'Road.DistanceAt(%s, %s)' % (CAR_X, CAR_Y)),
            set_number('RoadSide', '=', 'abs(Road.SideAt(%s, %s))' % (CAR_X, CAR_Y)),
            set_number('Speed', '=', 'Car.Physics3D::LinearVelocityLength() / 20 * 3.6'),
            set_number('Paved', '=', 'Road.PavedAt(%s, %s)' % (CAR_X, CAR_Y)),
            set_number('Wetness', '=', 'Road.WetnessAt(%s, %s)' % (CAR_X, CAR_Y)),
        ]),
        comment('Less dust on grass, asphalt and wet dirt, and none of its tracks.'),
        event([], [
            set_number('DustAmount', '=', '0.9 * (1 - 0.75 * max(Paved, Wetness))'),
        ]),
        event([is_number('RoadSide', '>', '135')], [set_number('DustAmount', '=', '0.2')]),
        event([], [
            act('CarEffects3D::WheelDust::SetDustAmount', 'Car', 'WheelDust', 'DustAmount', '0.35 * DustAmount', ''),
            act('CarEffects3D::TireTracks::SetRollingOpacity', 'Car', 'TireTracks', '0.18 * (1 - Paved)', ''),
            act('CarEffects3D::EngineSound::SetGround', 'Car', 'EngineSound', '1 - Paved', 'Wetness', ''),
        ]),
        event([is_true('max(Paved, Wetness)', '>', '0.5')], [act('CarEffects3D::WheelDust::SetDustColor', 'Car', 'WheelDust', '"235;238;240"', '')]),
        event([is_true('max(Paved, Wetness)', '<=', '0.5')], [act('CarEffects3D::WheelDust::SetDustColor', 'Car', 'WheelDust', '"216;188;150"', '')]),
    ]),
    group('Darker and mistier in the forest', [
        comment('The road is wet where the forest is dense. ForestShade slowly goes from 0 (open fields) to 1 (forest).'),
        event([], [
            set_number('ForestShade', '=', 'lerp(ForestShade, clamp(Wetness * 1.6, 0, 1), 1 - exp(-1.2 * TimeDelta()))'),
            layer_effect('Haze', 'density', '0.00003 + 0.00012 * ForestShade'),
            layer_effect_color('Haze', 'color', (170, 194, 220), (104, 126, 132)),
            layer_effect('Sky light', 'intensity', '0.45 + 0.25 * ForestShade'),
            layer_effect('Sky', 'environmentIntensity', '0.75 + 0.15 * ForestShade'),
            layer_effect('Sun', 'intensity', '1.35 + 0.45 * ForestShade'),
            layer_effect('Sun rays', 'intensity', '0.22 + 0.2 * ForestShade'),
        ]),
    ]),
    group('Slower off the road', [
        comment('Plants and soft ground slow the car down, above 25 km/h.'),
        event([is_number('RoadSide', '>', '135'), is_number('Speed', '>', '25')], [
            act('Physics3D::Physics3DBehavior::ApplyForceAtCenter', 'Car', 'Physics3D', '-Car.Physics3D::LinearVelocityX() * 32',
                '-Car.Physics3D::LinearVelocityY() * 32', '0')]),
    ]),
    group('Nitro', [
        event([], [set_flag('IsNitroUsed', False)]),
        event([any_of(cond('KeyFromTextPressed', '', '"LShift"'), cond('KeyFromTextPressed', '', '"RShift"'),
                      cond('SpriteMultitouchJoystick::IsButtonPressed', '', '1', '"X"', '')),
               is_number('Nitro', '>', '0')], [
            set_flag('IsNitroUsed', True),
            set_number('Nitro', '-', 'TimeDelta()'),
            act('Physics3D::Physics3DBehavior::ApplyForceAtCenter', 'Car', 'Physics3D', 'XFromAngleAndDistance(Car.Angle(), 9500)',
                'YFromAngleAndDistance(Car.Angle(), 9500)', '0'),
        ]),
        comment('Two seconds of nitro, filled again in ten seconds, and faster by drifting.'),
        event([is_flag('IsNitroUsed', False)], [set_number('Nitro', '=', 'min(2, Nitro + TimeDelta() * 0.2)')]),
        event([], [act('CarEffects3D::EngineSound::SetNitro', 'Car', 'EngineSound', 'no', '')]),
        event([is_flag('IsNitroUsed')], [act('CarEffects3D::EngineSound::SetNitro', 'Car', 'EngineSound', 'yes', '')]),
    ]),
    group('Drift', [
        event([cond('CarEffects3D::DriftHandling::IsDrifting', 'Car', 'DriftHandling', ''),
               is_true('abs(Car.DriftHandling::DriftAngle())', '>', '8')], [
            set_number('DriftPoints', '+', 'abs(Car.DriftHandling::DriftAngle()) * Speed / 60 * TimeDelta()'),
            set_number('Nitro', '=', 'min(2, Nitro + TimeDelta() * 0.25)'),
            act('ResetTimer', '', '"DriftEnd"'),
        ], [
            event([is_true('Car.DriftHandling::DriftAngle()', '>', '0')], [
                set_text('DriftText', '"Left drift · " + ToString(round(Car.DriftHandling::DriftAngle())) + "°"')]),
            event([is_true('Car.DriftHandling::DriftAngle()', '<', '0')], [
                set_text('DriftText', '"Right drift · " + ToString(round(-Car.DriftHandling::DriftAngle())) + "°"')]),
        ]),
        event([cond('CompareTimer', '', '"DriftEnd"', '>', '0.8'), ONCE], [set_text('DriftText', '"+" + ToString(round(DriftPoints)) + " points"')]),
        event([cond('CompareTimer', '', '"DriftEnd"', '>', '3')], [
            set_number('DriftPoints', '=', '0'), set_text('DriftText', '"North Shore"'), act('RemoveTimer', '', '"DriftEnd"')]),
    ]),
    group('Laps', [
        comment('The middle of the lap must be reached: turning back at the start does not count.'),
        event([is_true('abs(RoadDistance - Road.Length() / 2)', '<', '2000')], [set_flag('IsLapValid', True)]),
        event([is_true('PreviousRoadDistance', '>', 'Road.Length() * 0.9'), is_true('RoadDistance', '<', 'Road.Length() * 0.1')], [], [
            event([is_flag('IsLapValid')], [], [
                event([any_of(is_number('BestLap', '=', '0'), cond('CompareTimer', '', '"Lap"', '<', 'BestLap'))], [
                    set_number('BestLap', '=', 'TimerElapsedTime("Lap")'),
                    act('EcrireFichierExp', '"FujiDrift"', '"BestLap"', 'BestLap'),
                ]),
            ]),
            event([], [set_flag('IsLapValid', False), act('ResetTimer', '', '"Lap"')]),
        ]),
    ]),
    group('Put the car back on the road', [
        event([any_of(is_key_pressed_now('r'), cond('CompareTimer', '', '"Flipped"', '>', '2'))], [set_flag('MustGoBackToRoad', True)]),
        event([is_true('Car.Object3D::Z()', '<', '-30')], [set_flag('MustGoBackToRoad', True)]),
        event([cond('MouseButtonFromTextReleased', '', '"Left"'), cond('IsCursorOnObject', 'RestartButton', '', '', '')],
              [set_flag('MustGoBackToRoad', True)]),
        event([is_true('abs(Car.Object3D::RotationX())', '<', '70')], [act('RemoveTimer', '', '"Flipped"')]),
        event([is_true('abs(Car.Object3D::RotationX())', '>=', '70'), is_true('TimerElapsedTime("Flipped")', '<=', '0')], [act('ResetTimer', '', '"Flipped"')]),
        event([is_flag('MustGoBackToRoad')], [*put_on_road, act('RemoveTimer', '', '"Flipped"'), set_flag('MustGoBackToRoad', False)]),
    ]),
    group('Camera', [
        comment('A wider view with the speed, and even more with the nitro.'),
        event([is_flag('IsNitroUsed', False)], [set_number('FieldOfView', '=', 'lerp(FieldOfView, 62 + min(Speed, 200) * 0.06, min(1, 3 * TimeDelta()))')]),
        event([is_flag('IsNitroUsed')], [set_number('FieldOfView', '=', 'lerp(FieldOfView, 84, min(1, 3 * TimeDelta()))')]),
        event([], [act('Scene3D::SetCameraFov', '', '=', 'FieldOfView', '""', '0')]),
    ]),
    group('Interface', [
        event([], [
            act('SetAngle', 'Needle', '=', '135 + clamp(Car.PhysicsCar3D::EngineSpeed() / 9000, 0, 1) * 270'),
            set_text('SpeedText', 'ToString(round(Speed))'),
            act('SetX', 'SpeedText', '=', 'Dial.X() + 84 - SpeedText.Width()'),
            set_text('GearText', 'ToString(max(1, Car.PhysicsCar3D::CurrentGear()))'),
            act('ResizableCapability::ResizableBehavior::SetWidth', 'NitroBar', 'Resizable', '=', '64 * Nitro / 2'),
            act('SetAngle', 'Compass', '=', '-CameraAngle("", 0)'),
            set_text('LapText', '"Lap " + ToString(floor(TimerElapsedTime("Lap") / 60)) + ":" + SubStr(ToString(100 + floor(mod(TimerElapsedTime("Lap"), 60))), 1, 2)'),
        ]),
        comment('The dial is hidden with touch controls: the speed goes to the top of the screen.'),
        event([cond('LayerVisible', '', '"TouchControls"')], [
            set_text('SpeedText', 'ToString(round(Speed)) + " km/h"'),
            act('SetXY', 'SpeedText', '=', 'SceneWindowWidth() / 2 - SpeedText.Width() / 2', '=', '18')]),
        event([is_true('Car.PhysicsCar3D::CurrentGear()', '<', '0')], [set_text('GearText', '"R"')]),
        event([is_number('BestLap', '>', '0')], [
            set_text('LapText', 'LapText.Text::Value() + "   Best " + ToString(floor(BestLap / 60)) + ":" + SubStr(ToString(100 + floor(mod(BestLap, 60))), 1, 2)')]),
    ]),
    group('Sound and menu', [
        event([is_key_pressed_now('m')], [act('SetBooleanVariable', 'IsSoundOn', 'Toggle', '')]),
        event([cond('MouseButtonFromTextReleased', '', '"Left"'), cond('IsCursorOnObject', 'SoundButton', '', '', '')], [act('SetBooleanVariable', 'IsSoundOn', 'Toggle', '')]),
        event([is_flag('IsSoundOn'), ONCE], [act('SetGlobalVolume', '', '=', '100'), act('SetAnimationName', 'SoundButton', '"On"')]),
        event([is_flag('IsSoundOn', False), ONCE], [act('SetGlobalVolume', '', '=', '0'), act('SetAnimationName', 'SoundButton', '"Off"')]),
        event([is_key_pressed_now('Escape')], [act('Scene', '', '"Menu"', '')]),
    ]),
]


def make_menu():
    """The first scene: it only needs the picture of the map, so the game shows something very quickly."""
    global objects, instances, folders
    race = objects, instances, folders
    objects, instances, folders = [], [], {}
    sprite('Menu', 'Map', [('', 'menu-map.webp')], centered=True)
    sprite('Menu', 'Stripes', [('', 'stripes.png')], [TOP_LEFT])
    text('Menu', 'Title', 'FUJI DRIFT', 64, behaviors=[TOP_LEFT])
    text('Menu', 'Subtitle', 'North Shore, Mount Fuji · 3.56 km loop', 24, NORMAL, behaviors=[TOP_LEFT])
    sprite('Menu', 'PlayButton', [('', 'button-play.png')], [TOP_LEFT, {
        'name': 'ButtonFSM', 'type': 'ButtonStates::ButtonFSM', 'ShouldCheckHovering': True, 'State': 'Idle', 'TouchId': 0,
        'TouchIsInside': False, 'MouseIsInside': False, 'Index': 0}])
    text('Menu', 'Keys', 'Drive  Arrows or WASD      Drift  Space      Nitro  Shift      Back on the road  R      Sound  M', 18, NORMAL,
         behaviors=[BOTTOM_LEFT])
    text('Menu', 'Credits', 'Adapted from and inspired by Fuji Drift by Diffusion Studio (MIT License) - github.com/diffusionstudio/fuji-drift', 14, NORMAL, color='214;226;232', behaviors=[BOTTOM_LEFT])
    show('Map', 640, 360, '', size=(1280, 853), z_order=1)
    show('Stripes', 38, 40, '')
    show('Title', 46, 66, '')
    show('Subtitle', 48, 146, '')
    show('PlayButton', 40, 196, '')
    show('Keys', 48, 598, '')
    show('Credits', 48, 632, '')
    menu_events = [
        event([AT_START], [act('SetGlobalVolume', '', '=', '100'), act('PrioritizeLoadingOfScene', '', '"Race"')]),
        event([cond('SystemInfo::HasTouchScreen', ''), AT_START], [act('Hide', 'Keys')]),
        comment('The map always covers the screen, and moves slowly.'),
        event([], [
            act('ScalableCapability::ScalableBehavior::SetValue', 'Map', 'Scale', '=',
                'max(SceneWindowWidth() / 1920, SceneWindowHeight() / 1280) * (1.06 + 0.05 * sin(TimeFromStart() / 9))'),
            act('SetCenter', 'Map', '=', 'SceneWindowWidth() / 2', '=', 'SceneWindowHeight() / 2'),
            act('OpacityCapability::OpacityBehavior::SetValue', 'PlayButton', 'Opacity', '=', '255'),
        ]),
        event([cond('ButtonStates::ButtonFSM::IsHovered', 'PlayButton', 'ButtonFSM', '')], [
            act('OpacityCapability::OpacityBehavior::SetValue', 'PlayButton', 'Opacity', '=', '210')]),
        event([any_of(cond('ButtonStates::ButtonFSM::IsClicked', 'PlayButton', 'ButtonFSM', ''), is_key_pressed_now('Return'), is_key_pressed_now('Space'))],
              [act('Scene', '', '"Race"', '')]),
    ]
    menu = (objects, instances, folders, menu_events)
    objects, instances, folders = race
    return menu


menu_objects, menu_instances, menu_folders, menu_events = make_menu()
extension_names.append('ButtonStates')
