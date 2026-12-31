# The interface, the menu and the events. Run by game.py. Objects of the interface are shared by the two tracks.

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


def link(name):
    return {'type': 'BuiltinCommonInstructions::Link', 'include': {'includeConfig': 0}, 'target': name}


def set_string(name, value):
    return act('SetStringVariable', name, '=', value)


def is_string(name, sign, value):
    return cond('StringVariable', name, sign, value)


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
MIDDLE = anchor(left=4, top=4)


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


extension_names = ['Terrain3D', 'Water3D', 'Road3D', 'CarEffects3D', 'Reflections3D', 'Clouds3D', 'Rain3D', 'WetGround3D', 'CameraDrops3D', 'PhysicsCar3DKeyMapper', 'SpriteMultitouchJoystick',
                   'MultitouchDrivingControls', 'ThirdPersonCamera', 'ButtonStates', 'ParticleEmitter3D']
exec(compile(open(os.path.join(HERE, 'interface.py')).read(), 'interface.py', 'exec'))


def show(name, x, y, layer='Interface', size=None, z_order=10, **options):
    return place(name, x, y, layer=layer, size=size and (*size, 0), z_order=z_order, **options)


def button(name, file, identifier, extra=()):
    return sprite('Touch controls', name, [('', file)], [BOTTOM_RIGHT, {
        'name': 'MultitouchButton', 'type': 'SpriteMultitouchJoystick::MultitouchButton', 'ControllerIdentifier': 1,
        'ButtonIdentifier': identifier, 'TouchId': 0, 'TouchIndex': 0, 'IsReleased': False, 'Radius': 0}, *extra], centered=True)


sprite('Interface', 'Stripes', [('', 'stripes.png')], [TOP_LEFT])
text('Interface', 'Title', 'FUJI DRIFT', 18, behaviors=[TOP_LEFT])
text('Interface', 'DriftText', '', 34, behaviors=[TOP_LEFT])
text('Interface', 'LapText', 'Lap', 18, NORMAL, behaviors=[TOP_LEFT])
sprite('Interface', 'Compass', [('', 'compass.png')], [TOP_RIGHT], centered=True)
text('Interface', 'North', 'N', 16, NORMAL, behaviors=[TOP_RIGHT])
sprite('Interface', 'PauseButton', [('', 'pause.png')], [TOP_RIGHT], centered=True)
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
show('PauseButton', 1230, 118)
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

# ---------------------------------------------------------------- menus and dialogs, from the asset store
RANKING_BUTTONS = 'Weekly ranking,All-time ranking,Settings'
add_store_object('Dialogs', 'PauseDialog', 'Racing Pause Dialog', {
    'OtherButtons': RANKING_BUTTONS, 'MainMenuScene': MENU.name}, [MIDDLE])
add_store_object('Dialogs', 'Notifications', 'Racing Toast Stack', {'MaxShownCount': 2, 'DisplayDuration': 4}, [TOP_LEFT])
# The identifiers are written as they are (not in variables): GDevelop replaces them when somebody opens a copy of the game.
leaderboards = json.load(open(os.path.join(HERE, 'data', 'leaderboards.json')))
add_store_object('Dialogs', 'SettingsDialog', 'Racing Compact Settings Dialog', {'StorageName': 'FujiDriftSettings'}, [MIDDLE])
show_centered('PauseDialog')
show('Notifications', 30, 136, 'Dialogs', z_order=90)

interface_layers = [layer('Interface'), layer('TouchControls'), layer('Dialogs')]

# ---------------------------------------------------------------- shared by the menu and the tracks

global_variables = [
    variable('SelectedTrack', 'North Shore'),
]


def notify(title, message, kind):
    return act('ToastStack::ToastStack::ShowToast', 'Notifications', title, message, '"%s"' % kind, '')


def format_time(value):
    """1:23.45"""
    return ('ToString(floor((%s) / 60)) + ":" + SubStr(ToString(100 + floor(mod(%s, 60))), 1, 2) + "." + SubStr(ToString(100 + floor(mod((%s) * 100, 100))), 1, 2)'
            % (value, value, value))


settings_events = [
    comment('The settings of the menu and of the pause. The dialog saves and loads them by itself: to add one, add an action here, and read its value where it is used.'),
    event([AT_START], [
        act('Create', '', 'SettingsDialog', 'SceneWindowWidth() / 2 - %d' % (object_sizes['SettingsDialog'][0] / 2),
            'SceneWindowHeight() / 2 - %d' % (object_sizes['SettingsDialog'][1] / 2), '"Dialogs"'),
        act('ChangePlan', 'SettingsDialog', '=', '200'),
        act('SettingsDialog::SettingsDialog::AddSlider', 'SettingsDialog', '"Music"', '"Music"', '0', '100', '60', '5', '"%"', '""', ''),
        act('SettingsDialog::SettingsDialog::AddSlider', 'SettingsDialog', '"Sounds"', '"Engine and sounds"', '0', '100', '80', '5', '"%"', '""', ''),
        act('SettingsDialog::SettingsDialog::AddChoice', 'SettingsDialog', '"Graphics"', '"Graphics"', '"Automatic,Beautiful,Fast"', '0', '""', ''),
        act('SettingsDialog::SettingsDialog::AddToggle', 'SettingsDialog', '"Ghost"', '"Ghost of your best lap"', 'yes', '""', ''),
    ]),
    event([], [act('ModVolumeMusicCanal', '', '1', '=', 'SettingsDialog.NumberValue("Music") * 0.7')]),
]

# ---------------------------------------------------------------- race


def race_variables(name, key, *more, distant_shadows=14000, is_city=False):
    """Variables of the scene of a track. The gears, the friction or the camera are settings of the behaviors of the car."""
    numbers = {'type': 'array', 'children': []}
    lap = [{'name': part, **copy.deepcopy(numbers)} for part in ('X', 'Y', 'Z', 'Angle', 'RotationX', 'RotationY')]
    return [
        variable('TrackName', name), variable('TrackKey', key),
        variable('RoadDistance', 0), variable('PreviousRoadDistance', 0), variable('Speed', 0), variable('Paved', 0),
        variable('Wetness', 0), variable('DustAmount', 0), variable('ForestShade', 0), variable('Nitro', 2), variable('IsNitroUsed', False),
        variable('IsLapValid', False), variable('BestLap', 0), variable('LastLap', 0), variable('LapsCount', 0), variable('Checkpoint', 0),
        variable('LapToSend', 0), variable('LapToSendWeek', 0), variable('MustSendLap', True), variable('IsSendingLap', False), variable('SentLap', 0), variable('IsLoginSuggested', False), variable('BestDrift', 0), variable('DriftPoints', 0),
        variable('FieldOfView', 64), variable('MustGoBackToRoad', False), variable('RoadSide', 0), variable('OffRoad', False), variable('IsCity', 1 if is_city else 0), variable('IsFast', False),
        {'name': 'RecordedLap', 'type': 'structure', 'children': lap}, {'name': 'GhostLap', 'type': 'structure', 'children': copy.deepcopy(lap)},
        variable('GhostJson', ''), variable('GhostFrame', 0),
        variable('DistantShadows', distant_shadows), *more,
    ]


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

GHOST_STEP = 0.15
GHOST_PARTS = {'X': 'Car.X()', 'Y': 'Car.Y()', 'Z': 'Car.Object3D::Z()', 'Angle': 'Car.Angle()',
               'RotationX': 'Car.Object3D::RotationX()', 'RotationY': 'Car.Object3D::RotationY()'}


def ghost(part, mix='lerp'):
    return '%s(GhostLap.%s[floor(GhostFrame)], GhostLap.%s[floor(GhostFrame) + 1], mod(GhostFrame, 1))' % (mix, part, part)


def fast_graphics(is_fast):
    on = 'no' if is_fast else 'yes'
    return [
        *[act('EnableLayerEffect', '', '""', '"%s"' % name, on) for name in ('Glow', 'Sun rays', 'Mood', 'Contact shadows')],
        act('SetLayerEffectParameter', '', '""', '"Sun"', '"distantShadowDistance"', '0' if is_fast else 'DistantShadows'),
        act('SetLayerEffectStringParameter', '', '""', '"Sun"', '"shadowQuality"', '"medium"' if is_fast else '"high"'),
        act('Reflections3D::RealTimeReflections::SetUpdated', 'Car', 'Reflections', on, ''),
        act('Hide' if is_fast else 'Montre', 'GrassObjects', *([] if is_fast else [''])),
    ]


SAVE_LAP_TO_SEND = [
    act('EcrireFichierExp', '"FujiDrift"', '"%s" + TrackKey' % name, name) for name in ('LapToSend', 'LapToSendWeek')]
# The number of the week since 1970: weeks start on Monday at 00:00 UTC, like the reset of the leaderboards. The first day of 1970 was a Thursday.
THIS_WEEK = 'floor((Time("timestamp") / 86400000 + 3) / 7)'
race_events = [
    comment('The rules of the race, for all the tracks: the scene of a track has a link to these events.\n'
            'Drive a lap as fast as you can, and drift: steer and tap the hand brake (Space), then counter-steer.\n\n'
            'The car is a global object, set up in its behaviors (3D physics car, drift handling, wheel dust, engine sound...). '
            'The interface is in the external layout "Race interface".'),
    group('Start', [
        event([AT_START], [
            act('BuiltinExternalLayouts::CreateObjectsFromExternalLayout', '', '"Race interface"', '0', '0', '0'),
            act('ReadNumberFromStorage', '"FujiDrift"', '"BestLap" + TrackKey', '', 'BestLap'),
            act('ReadNumberFromStorage', '"FujiDrift"', '"BestDrift" + TrackKey', '', 'BestDrift'),
            act('ReadNumberFromStorage', '"FujiDrift"', '"LapToSend" + TrackKey', '', 'LapToSend'),
            act('ReadNumberFromStorage', '"FujiDrift"', '"LapToSendWeek" + TrackKey', '', 'LapToSendWeek'),
            act('ReadStringFromStorage', '"FujiDrift"', '"Ghost" + TrackKey', '', 'GhostJson'),
            act('ResetTimer', '', '"Lap"'),
            act('ResetTimer', '', '"GhostRecord"'),
            act('HideLayer', '', '"TouchControls"'),
        ]),
        event([AT_START], [set_text('DriftText', 'TrackName')]),
        event([AT_START, is_string('GhostJson', '!=', '""')], [act('JSONToVariableStructure2', 'GhostJson', 'GhostLap')]),
        event([AT_START, cond('SystemInfo::HasTouchScreen', '')], [
            act('ShowLayer', '', '"TouchControls"'),
            act('Hide', 'Joystick'),
            act('SpriteMultitouchJoystick::SpriteMultitouchJoystick::ActivateControl', 'Joystick', '', ''),
            *[act('Hide', name) for name in ('Dial', 'Needle', 'GearText', 'NitroIcon')],
            act('SetXY', 'NitroBarBackground', '=', 'NitroButton.X() - 32', '=', 'NitroButton.Y() - 66'),
            act('SetXY', 'NitroBar', '=', 'NitroButton.X() - 32', '=', 'NitroButton.Y() - 66'),
        ]),
        comment('The joystick appears under the thumb, anywhere on the left of the screen.'),
        event([cond('SystemInfo::HasTouchScreen', ''), cond('PauseMenu::PauseDialog::IsOpen', 'PauseDialog', '', inverted=True),
               cond('SpriteMultitouchJoystick::HasTouchStartedOnScreenSide', '', 'Joystick', '"Left"', '')], [
            act('SpriteMultitouchJoystick::SpriteMultitouchJoystick::TeleportAndPress', 'Joystick', '')]),
    ]),
    group('Settings', [
        link('Settings'),
        comment('Lighter visuals for phones, unless the player chooses "Beautiful".'),
        event([], [set_flag('IsFast', False)]),
        event([cond('SettingsDialog::SettingsDialog::ChoiceValue', 'SettingsDialog', '=', '"Fast"', '"Graphics"', '')], [set_flag('IsFast', True)]),
        event([cond('SettingsDialog::SettingsDialog::ChoiceValue', 'SettingsDialog', '=', '"Automatic"', '"Graphics"', ''), cond('SystemInfo::IsMobile', '')],
              [set_flag('IsFast', True)]),
        event([is_flag('IsFast'), ONCE], fast_graphics(True)),
        event([is_flag('IsFast', False), ONCE], fast_graphics(False)),
    ]),
    group('Ground under the car', [
        event([], [
            set_number('PreviousRoadDistance', '=', 'RoadDistance'),
            set_number('RoadDistance', '=', 'Road.DistanceAt(%s, %s)' % (CAR_X, CAR_Y)),
            set_number('RoadSide', '=', 'abs(Road.SideAt(%s, %s))' % (CAR_X, CAR_Y)),
            set_number('Speed', '=', 'Car.Physics3D::LinearVelocityLength() / 20 * 3.6'),
            set_number('Paved', '=', 'max(IsCity, Road.PavedAt(%s, %s))' % (CAR_X, CAR_Y)),
            set_number('Wetness', '=', 'Road.WetnessAt(%s, %s)' % (CAR_X, CAR_Y)),
        ]),
        comment('The road is not as wide everywhere.'),
        event([], [set_flag('OffRoad', False)]),
        event([is_number('RoadSide', '>', '135'), cond('Road3D::Road::IsOnRoad', 'Road', CAR_X, CAR_Y, '', inverted=True)], [set_flag('OffRoad', True)]),
        comment('Less dust on grass, asphalt and wet dirt, and none of its tracks.'),
        event([], [
            set_number('DustAmount', '=', '0.9 * (1 - 0.75 * max(Paved, Wetness))'),
        ]),
        event([is_flag('OffRoad')], [set_number('DustAmount', '=', '0.2')]),
        event([], [
            act('CarEffects3D::WheelDust::SetDustAmount', 'Car', 'WheelDust', 'DustAmount', '0.35 * DustAmount', ''),
            act('CarEffects3D::TireTracks::SetRollingOpacity', 'Car', 'TireTracks', '0.18 * (1 - Paved)', ''),
            act('CarEffects3D::EngineSound::SetGround', 'Car', 'EngineSound', '1 - Paved', 'Wetness', ''),
        ]),
        event([is_true('max(Paved, Wetness)', '>', '0.5')], [act('CarEffects3D::WheelDust::SetDustColor', 'Car', 'WheelDust', '"235;238;240"', '')]),
        event([is_true('max(Paved, Wetness)', '<=', '0.5')], [act('CarEffects3D::WheelDust::SetDustColor', 'Car', 'WheelDust', '"216;188;150"', '')]),
    ]),
    group('Slower off the road', [
        comment('Plants and soft ground slow the car down, above 25 km/h.'),
        event([is_flag('OffRoad'), is_number('Speed', '>', '25')], [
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
        event([cond('CompareTimer', '', '"DriftEnd"', '>', '0.8'), ONCE], [set_text('DriftText', '"+" + ToString(round(DriftPoints)) + " points"')], [
            event([is_number('DriftPoints', '>', 'BestDrift')], [
                set_number('BestDrift', '=', 'round(DriftPoints)'), act('EcrireFichierExp', '"FujiDrift"', '"BestDrift" + TrackKey', 'BestDrift'),
                set_text('DriftText', '"Best drift: " + ToString(BestDrift) + " points"')])]),
        event([cond('CompareTimer', '', '"DriftEnd"', '>', '3')], [
            set_number('DriftPoints', '=', '0'), set_text('DriftText', 'TrackName'), act('RemoveTimer', '', '"DriftEnd"')]),
    ]),
    group('Laps', [
        comment('The middle of the lap must be reached: turning back at the start does not count.'),
        event([is_true('abs(RoadDistance - Road.Length() / 2)', '<', '2000')], [set_flag('IsLapValid', True)]),
        event([is_true('PreviousRoadDistance', '>', 'Road.Length() * 0.9'), is_true('RoadDistance', '<', 'Road.Length() * 0.1')], [], [
            event([is_flag('IsLapValid')], [set_text('DriftText', '"Lap: " + ' + format_time('TimerElapsedTime("Lap")')), act('ResetTimer', '', '"DriftEnd"')], [
                event([any_of(is_number('BestLap', '=', '0'), cond('CompareTimer', '', '"Lap"', '<', 'BestLap'))], [
                    set_number('BestLap', '=', 'TimerElapsedTime("Lap")'),
                    set_text('DriftText', '"New best lap: " + ' + format_time('BestLap')),
                    set_string('GhostJson', 'ToJSON(RecordedLap)'),
                    act('JSONToVariableStructure2', 'GhostJson', 'GhostLap'),
                    act('EcrireFichierExp', '"FujiDrift"', '"BestLap" + TrackKey', 'BestLap'),
                    act('EcrireFichierTxt', '"FujiDrift"', '"Ghost" + TrackKey', 'GhostJson'),
                ]),
                event([], [set_number('LastLap', '=', 'round(TimerElapsedTime("Lap") * 1000) / 1000'), set_number('LapsCount', '+', '1')]),
                comment('The lap is sent to the leaderboards (see below), unless a better one of the same week is still waiting. They refuse the laps under 60 seconds.'),
                event([is_number('LastLap', '>=', '60'), any_of(is_number('LapToSend', '=', '0'), is_number('LapToSend', '>', 'LastLap'), is_number('LapToSendWeek', '!=', THIS_WEEK))], [
                    set_number('LapToSend', '=', 'LastLap'), set_number('LapToSendWeek', '=', THIS_WEEK), *SAVE_LAP_TO_SEND]),
                event([is_number('LapToSend', '>', '0')], [set_flag('MustSendLap', True)]),
                comment('For the analytics of the game: how many laps are done, and their times. The player is now at the end of the track.'),
                event([], [
                    act('PlayerAnalytics::MarkStepAsReached', '', 'TrackName', '"Track"'),
                    act('PlayerAnalytics::MarkStepAsCompleted', '', 'TrackName', '"Track"'),
                    act('PlayerAnalytics::RecordEventWithValue', '', 'TrackName + " lap"', 'LastLap', '"Lap"')]),
            ]),
            event([], [set_flag('IsLapValid', False), act('ResetTimer', '', '"Lap"'), act('ResetTimer', '', '"GhostRecord"'),
                       *[act('ClearVariableChildren', 'RecordedLap.' + part) for part in GHOST_PARTS]]),
        ]),
    ]),
    group('Analytics: how much of the track is done', [
        comment('The analytics of the game show how many players reach each quarter of a track before their first lap, and where they stop playing. Nothing is sent in previews.'),
        event([AT_START], [act('PlayerAnalytics::MarkStepAsReached', '', 'TrackName', '"Track"')]),
        event([is_number('LapsCount', '=', '0'), is_number('Checkpoint', '<', '3'), is_true('RoadDistance', '>', 'Road.Length() * (Checkpoint + 1) / 4'),
               is_true('RoadDistance', '<', 'Road.Length() * (Checkpoint + 1.5) / 4')], [
            set_number('Checkpoint', '+', '1'), act('PlayerAnalytics::MarkStepAsReached', '', 'TrackName + " " + ToString(Checkpoint * 25) + "%"', '"Track progress"')]),
    ]),
    group('Ghost of the best lap', [
        comment('The position of the car is recorded about 7 times by second, and played again by another car.'),
        event([is_true('TimerElapsedTime("Lap")', '>=', 'VariableChildCount(RecordedLap.X) * %s' % GHOST_STEP)], [
            act('PushNumber', 'RecordedLap.' + part, 'round(10 * %s) / 10' % value) for part, value in GHOST_PARTS.items()]),
        event([], [set_number('GhostFrame', '=', 'TimerElapsedTime("Lap") / %s' % GHOST_STEP), act('Hide', 'GhostCar')]),
        event([cond('SettingsDialog::SettingsDialog::IsToggleOn', 'SettingsDialog', '"Ghost"', ''),
               is_true('GhostFrame + 1', '<', 'VariableChildCount(GhostLap.X)')], [
            act('Montre', 'GhostCar', ''),
            act('SetXY', 'GhostCar', '=', ghost('X'), '=', ghost('Y')),
            act('Scene3D::Base3DBehavior::SetZ', 'GhostCar', 'Object3D', '=', ghost('Z')),
            act('SetAngle', 'GhostCar', '=', ghost('Angle', 'lerpAngle')),
            act('Scene3D::Base3DBehavior::SetRotationX', 'GhostCar', 'Object3D', '=', ghost('RotationX', 'lerpAngle')),
            act('Scene3D::Base3DBehavior::SetRotationY', 'GhostCar', 'Object3D', '=', ghost('RotationY', 'lerpAngle')),
        ]),
        comment('Too near, it would hide the car.'),
        event([is_true('DistanceBetweenPositions(Car.X(), Car.Y(), GhostCar.X(), GhostCar.Y())', '<', '170')], [act('Hide', 'GhostCar')]),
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
    group('Pause', [
        comment('Escape, P and the Start button of a gamepad are handled by the dialog.'),
        event([cond('MouseButtonFromTextReleased', '', '"Left"'), cond('IsCursorOnObject', 'PauseButton', '', '', '')],
              [act('PauseMenu::PauseDialog::Open', 'PauseDialog', '')]),
        event([cond('PauseMenu::PauseDialog::IsButtonClicked', 'PauseDialog', '"Settings"', '')], [act('SettingsDialog::SettingsDialog::Open', 'SettingsDialog', '')]),
        comment('The engine is silent during the pause.'),
        event([], [act('CarEffects3D::EngineSound::SetVolume', 'Car', 'EngineSound', '0.9 * SettingsDialog.NumberValue("Sounds")', '')]),
        event([cond('PauseMenu::PauseDialog::IsOpen', 'PauseDialog', '')], [act('CarEffects3D::EngineSound::SetVolume', 'Car', 'EngineSound', '0', '')]),
    ]),
    group('Player account', [
        comment('Players log in to appear in the leaderboards: from the main menu, or from the pause. They stay logged in on their device.'),
        *[event([cond('PlayerAuthentication::IsPlayerAuthenticated', inverted=not is_logged_in), ONCE], [
            act('PauseMenu::PauseDialog::SetButtons', 'PauseDialog', '"Resume"', '"Restart"', '"%s"' % buttons, '"Main menu"', '')])
          for is_logged_in, buttons in ((False, 'Log in,' + RANKING_BUTTONS), (True, RANKING_BUTTONS))],
        event([cond('PauseMenu::PauseDialog::IsButtonClicked', 'PauseDialog', '"Log in"', '')], [act('PlayerAuthentication::OpenAuthenticationWindow', '')]),
        event([cond('PlayerAuthentication::HasPlayerLoggedIn')], [set_flag('MustSendLap', True)]),
    ]),
    group('Leaderboards', [
        comment('Each track has two leaderboards: the best laps of all time, and the ones of the week (emptied every Monday by its reset schedule). '
                'Each lap is sent to both while the player keeps driving. They only show the best lap of each player.\n'
                'A lap which can\'t be sent (the player is not logged in, there is no connection) is kept on the device, and sent later.'),
        event([is_flag('MustSendLap'), is_number('LapToSend', '>', '0'), cond('PlayerAuthentication::IsPlayerAuthenticated', inverted=True)], [set_flag('MustSendLap', False)], [
            event([is_number('LapsCount', '>', '0'), is_flag('IsLoginSuggested', False)], [
                set_flag('IsLoginSuggested', True), notify('"Join the rankings"', '"Log in from the pause menu"', 'Info')])]),
        event([is_flag('MustSendLap'), is_flag('IsSendingLap', False), is_number('LapToSend', '>', '0'), cond('PlayerAuthentication::IsPlayerAuthenticated')],
              [set_flag('MustSendLap', False), set_flag('IsSendingLap', True), set_number('SentLap', '=', 'LapToSend')], [
            event([is_string('TrackKey', '=', '"%s"' % key)], [act('Leaderboards::SaveConnectedPlayerScore', '', '"%s"' % ids['AllTime'], 'SentLap')], [
                event([is_number('LapToSendWeek', '=', THIS_WEEK)], [act('Leaderboards::SaveConnectedPlayerScore', '', '"%s"' % ids['Week'], 'SentLap')]),
            ]) for key, ids in leaderboards.items()]),
        *[event([is_flag('IsSendingLap'), is_string('TrackKey', '=', '"%s"' % key)], [], [
            event([any_of(*[cond('Leaderboards::HasLastSaveErrored', '"%s"' % ids[kind]) for kind in ('AllTime', 'Week')])], [
                set_flag('IsSendingLap', False), notify('"Lap not sent"', '"It will be sent after the next one"', 'Warning')]),
            event([is_flag('IsSendingLap'), cond('Leaderboards::HasLastSaveSucceeded', '"%s"' % ids['AllTime']),
                   any_of(cond('Leaderboards::HasLastSaveSucceeded', '"%s"' % ids['Week']), is_number('LapToSendWeek', '!=', THIS_WEEK))], [
                set_flag('IsSendingLap', False), notify('"Lap " + ' + format_time('SentLap'), '"Sent to the rankings"', 'Success')], [
                comment('A better lap can have been done meanwhile.'),
                event([is_number('LapToSend', '=', 'SentLap')], [set_number('LapToSend', '=', '0'), *SAVE_LAP_TO_SEND]),
            ])]) for key, ids in leaderboards.items()],
        *[event([cond('PauseMenu::PauseDialog::IsButtonClicked', 'PauseDialog', '"%s"' % button, '')], [], [
            event([is_string('TrackKey', '=', '"%s"' % key)], [act('Leaderboards::DisplayLeaderboard', '', '"%s"' % ids[kind], 'yes')]) for key, ids in leaderboards.items()])
          for button, kind in (('Weekly ranking', 'Week'), ('All-time ranking', 'AllTime'))],
    ]),
]


def detailed_trees(distances):
    """How far trees are detailed, by object: on computers, and on phones."""
    return group('Distance of the detailed trees', [
        event([is_flag('IsFast', is_fast), ONCE], [
            act('Terrain3D::ScatteredModels::SetFarModelDistance', name, str(distance[is_fast]), '') for name, distance in distances.items()])
        for is_fast in (False, True)])


def track_events(music, mood):
    return [
        link('Race rules'),
        event([AT_START], [act('PlayMusicCanal', '', resource(music, 'audio'), '1', 'yes', '40', '1')]),
        *mood,
    ]


north_shore_events = track_events('music-north-shore.m4a', [
    detailed_trees({'Cedars': (1500, 1000), 'YoungCedars': (1300, 900), 'Maples': (1600, 1000), 'Cherries': (1800, 1500)}),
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
    group('Water and dirt on the camera', [
        comment('Some water when driving fast in the wet forest, and dirt when driving fast off the road.'),
        event([], [
            act('CameraDrops3D::CameraDrops::SetWaterAmount', 'CameraDrops', 'Wetness * clamp((Speed - 50) / 60, 0, 1) * 7', ''),
            act('CameraDrops3D::CameraDrops::SetDirtAmount', 'CameraDrops', '0', ''),
            act('CameraDrops3D::CameraDrops::SetWind', 'CameraDrops', 'clamp(Speed / 130, 0, 1)', ''),
        ]),
        event([is_flag('OffRoad'), is_number('Speed', '>', '30')], [
            act('CameraDrops3D::CameraDrops::SetDirtAmount', 'CameraDrops', 'Speed / 12', '')]),
    ]),
])
momiji_pass_events = track_events('music-momiji-pass.m4a', [
    detailed_trees({name: (1400, 850) for name in ('RedMaples', 'OrangeMaples', 'GoldenMaples', 'Cedars')}),
    group('Mist near the clouds', [
        event([is_flag('IsFast'), ONCE], [act('Clouds3D::SeaOfClouds::SetDetailed', 'Clouds', 'no', '')]),
        event([is_flag('IsFast', False), ONCE], [act('Clouds3D::SeaOfClouds::SetDetailed', 'Clouds', 'yes', '')]),
        comment('ForestShade slowly goes from 0 (on the ridge) to 1 (near the clouds).'),
        event([], [
            set_number('ForestShade', '=', 'lerp(ForestShade, clamp(1 - Car.Object3D::Z() / 1000, 0, 1), 1 - exp(-1.2 * TimeDelta()))'),
            layer_effect('Haze', 'density', '0.000021 + 0.00006 * ForestShade'),
            layer_effect('Sun rays', 'intensity', '0.3 + 0.25 * ForestShade'),
        ]),
    ]),
    group('Leaves in the wind', [
        comment('They fall ahead of the car: the faster, the farther.'),
        event([], [
            act('SetXY', 'FallingLeaves', '=', 'Car.CenterX() + Car.Physics3D::LinearVelocityX() * 1.4', '=', 'Car.CenterY() + Car.Physics3D::LinearVelocityY() * 1.4'),
            act('ParticleEmitter3D::ParticleEmitter3D::SetZ', 'FallingLeaves', '=', 'Car.Object3D::Z() + 190'),
        ]),
    ]),
])
TUNNEL_START, TUNNEL_END = neon_data['marks']['tunnel'], neon_data['marks']['port']
KOI_START, KOI_LENGTH = neon_data['marks']['street'], neon_data['marks']['tunnel'] - neon_data['marks']['street']
is_in_tunnel = [is_true('RoadDistance', '>', str(round(TUNNEL_START))), is_true('RoadDistance', '<', str(round(TUNNEL_END)))]
neon_bay_events = track_events('music-neon-bay.m4a', [
    detailed_trees({'Blossoms': (1400, 800), 'NightCedars': (900, 500)}),
    group('Rain, except in the tunnel', [
        event([AT_START], [act('PlaySoundCanal', '', resource('rain.m4a', 'audio'), '2', 'yes', '50', '1')]),
        comment('RainAmount slowly goes from 1 (outside) to 0 (in the tunnel).'),
        event([], [set_number('RainAmount', '=', 'min(1, RainAmount + 2 * TimeDelta())')]),
        event(is_in_tunnel, [set_number('RainAmount', '=', 'max(0, RainAmount - 6 * TimeDelta())')]),
        event([], [
            act('Rain3D::Rain::SetAmount', 'Rain', 'RainAmount', ''),
            act('WetGround3D::WetGround::SetRainAmount', 'Road', 'WetGround', 'RainAmount', ''),
            act('WetGround3D::WetGround::SetWetness', 'Road', 'WetGround', '0.75 + 0.25 * RainAmount', ''),
            act('CameraDrops3D::CameraDrops::SetWaterAmount', 'CameraDrops', 'RainAmount * (8 + Speed * 0.08)', ''),
            act('CameraDrops3D::CameraDrops::SetWind', 'CameraDrops', 'clamp(Speed / 130, 0, 1)', ''),
            act('ModVolumeSoundCanal', '', '2', '=', '(0.1 + 0.9 * RainAmount) * 0.5 * SettingsDialog.NumberValue("Sounds")'),
        ]),
        comment('Fewer drops, reflected lights and small things for phones.'),
        event([is_flag('IsFast'), ONCE], [
            act('Rain3D::Rain::SetDropCount', 'Rain', '2200', ''),
            set_number('SmallThingsDistance', '=', '4500'),
            *[act('WetGround3D::WetGround::SetLightCount', name, 'WetGround', '6', '') for name in ('Road', 'Terrain')]]),
        event([is_flag('IsFast', False), ONCE], [
            act('Rain3D::Rain::SetDropCount', 'Rain', '5200', ''),
            set_number('SmallThingsDistance', '=', '7000'),
            *[act('WetGround3D::WetGround::SetLightCount', name, 'WetGround', '12', '') for name in ('Road', 'Terrain')]]),
    ]),
    group('Lights of the car', [
        event([], [
            act('SetXY', 'CarLights', '=', 'Car.X()', '=', 'Car.Y()'),
            act('Scene3D::Base3DBehavior::SetZ', 'CarLights', 'Object3D', '=', 'Car.Object3D::Z() + 3'),
            act('SetAngle', 'CarLights', '=', 'Car.Angle()'),
            act('Scene3D::Base3DBehavior::SetRotationX', 'CarLights', 'Object3D', '=', 'Car.Object3D::RotationX()'),
            act('Scene3D::Base3DBehavior::SetRotationY', 'CarLights', 'Object3D', '=', 'Car.Object3D::RotationY()'),
        ]),
    ]),
    group('Things of the street are only drawn near the camera', [
        comment('There are hundreds of them: this keeps the game fast. Increase the distance to see them from farther.'),
        event([AT_START], [act('ResetTimer', '', '"SmallThings"')]),
        event([cond('CompareTimer', '', '"SmallThings"', '>', '0.25')], [act('ResetTimer', '', '"SmallThings"'), act('Montre', 'SmallThings', '')], [
            event([cond('Distance', 'SmallThings', 'Car', 'SmallThingsDistance', '', inverted=True)], [act('Hide', 'SmallThings')]),
        ]),
    ]),
    group('Life in the city', [
        comment('The Ferris wheel turns. The second one is seen in the water, upside down.'),
        event([], [act('Scene3D::Base3DBehavior::SetRotationY', 'FerrisWheel', 'Object3D', '=', 'TimeFromStart() * 5')]),
        event([cond('Scene3D::Base3DBehavior::Z', 'FerrisWheel', 'Object3D', '<', '0')], [
            act('Scene3D::Base3DBehavior::SetRotationY', 'FerrisWheel', 'Object3D', '=', '-TimeFromStart() * 5')]),
        comment('Trains go over the street, then over the sea. The second one goes the other way.'),
        event([], [act('SetXY', 'Train', '=', 'Train.X()', '=', '%d + mod(Train.Start + TimeFromStart() * 460, %d)' % (neon_data['railway'][1], neon_data['railway'][2] - neon_data['railway'][1]))]),
        event([cond('Angle', 'Train', '=', '180')], [act('SetXY', 'Train', '=', 'Train.X()', '=', '%d - Train.Y()' % (neon_data['railway'][1] + neon_data['railway'][2]))]),
        comment('The hologram of a carp swims over the street, and comes back.'),
        event([AT_START], [act('Create', '', 'HologramKoi', '0', '0', '""')]),
        event([], [
            set_number('KoiDistance', '=', '%d + mod(TimeFromStart() * 110, %d)' % (KOI_START, KOI_LENGTH)),
            act('SetXY', 'HologramKoi', '=', 'Road.PointX(KoiDistance)', '=', 'Road.PointY(KoiDistance)'),
            act('Scene3D::Base3DBehavior::SetZ', 'HologramKoi', 'Object3D', '=', '400 + 35 * sin(TimeFromStart() * 0.5)'),
            act('SetAngle', 'HologramKoi', '=', 'Road.PointAngle(KoiDistance)'),
        ]),
    ]),
])


# ---------------------------------------------------------------- the menu: it only needs pictures, so the game shows something very quickly
go_to(MENU)
TRACKS = (('North Shore', 'NorthShore', 'north-shore', '3.56 km around the lake, at the foot of Mount Fuji'),
          ('Momiji Pass', 'MomijiPass', 'momiji-pass', '3.67 km in the maples, above a sea of clouds'),
          ('Neon Bay', 'NeonBay', 'neon-bay', '3.64 km of neon lights, bridges and rain'))
sprite('Background', 'Picture', [(name, 'menu-%s.webp' % file) for name, _, file, _ in TRACKS], centered=True)
sprite('Background', 'NextPicture', [(name, 'menu-%s.webp' % file) for name, _, file, _ in TRACKS], centered=True)
LEFT_MIDDLE = anchor(left=1, top=4)
add_store_object('Menus', 'MainMenu', 'Racing Side Title Menu', {
    'TitleText': 'Fuji Drift', 'SubtitleText': 'Three roads in Japan', 'PlayText': 'Race', 'ContinueText': '', 'ExtraButtons': 'Log in', 'SettingsText': 'Settings',
    'CreditsText': 'Credits', 'QuitText': '', 'FooterText': 'Press Enter or A'}, [LEFT_MIDDLE])
add_store_object('Menus', 'TrackMenu', 'Racing Side Title Menu', {
    'TitleText': 'Choose', 'SubtitleText': 'a road', 'PlayText': '', 'ContinueText': '', 'ExtraButtons': '', 'SettingsText': '', 'CreditsText': '', 'QuitText': '',
    'FooterText': 'Log in to enter the rankings', 'ShouldShowOnCreation': False}, [LEFT_MIDDLE])
add_store_object('Dialogs', 'CreditsDialog', 'Racing Info Dialog', {
    'TitleText': 'Credits', 'ButtonLabel': 'OK', 'MessageText': 'Adapted from and inspired by\nFuji Drift, by Diffusion Studio\n(MIT License)'}, [MIDDLE])
text('Infos', 'TrackTitle', 'North Shore', 54, behaviors=[BOTTOM_RIGHT], align='right')
text('Infos', 'TrackInfo', '', 22, NORMAL, behaviors=[BOTTOM_RIGHT], align='right')
text('Infos', 'TrackBest', '', 26, color='255;205;60', behaviors=[BOTTOM_RIGHT], align='right')
text('Infos', 'Keys', 'Drive  Arrows or WASD      Drift  Space      Nitro  Shift      Back on the road  R      Pause  Esc', 17, NORMAL, behaviors=[BOTTOM_LEFT])
show('Picture', 640, 360, '', size=(1280, 720), z_order=1)
show('NextPicture', 640, 360, '', size=(1280, 720), z_order=2, opacity=0)
show('MainMenu', 48, 118, 'Menu')
show('TrackMenu', 48, 172, 'Menu')
show('TrackTitle', 900, 520, 'Menu')
show('TrackInfo', 900, 588, 'Menu')
show('TrackBest', 900, 622, 'Menu')
show('Keys', 440, 680, 'Menu')
show('Notifications', 790, 24, 'Dialogs')
menu_layers = [layer(''), layer('Menu'), layer('Dialogs')]
menu_variables = [variable('IsLoggingOut', False), variable('TrackKey', 'NorthShore'), variable('BestLap', 0), variable('BestDrift', 0), variable('ShownTrack', 'North Shore')]
menu_title = lambda visible: act('TitleMenu::TitleMenu::' + ('ShowMenu' if visible else 'HideMenu'), 'MainMenu', '')
track_title = lambda visible: act('TitleMenu::TitleMenu::' + ('ShowMenu' if visible else 'HideMenu'), 'TrackMenu', '')
is_clicked = lambda menu, name: cond('TitleMenu::TitleMenu::WasButtonClicked', menu, '"%s"' % name, '')
cover = lambda name: [
    act('ScalableCapability::ScalableBehavior::SetValue', name, 'Scale', '=',
        'max(SceneWindowWidth() / 1600, SceneWindowHeight() / 900) * (1.04 + 0.03 * sin(TimeFromStart() / 7))'),
    act('SetCenter', name, '=', 'SceneWindowWidth() / 2', '=', 'SceneWindowHeight() / 2')]
menu_events = [
    comment('The main menu, then the choice of a track. The two menus are objects of the asset store ("Racing UI").'),
    link('Settings'),
    event([AT_START], [
        act('PlayMusicCanal', '', resource('music-menu.m4a', 'audio'), '1', 'yes', '40', '1'),
        act('TitleMenu::TitleMenu::ClearButtons', 'TrackMenu', ''),
        *[act('TitleMenu::TitleMenu::AddButton', 'TrackMenu', '"%s"' % name, '"%s"' % name, '') for name, *_ in TRACKS],
        act('TitleMenu::TitleMenu::AddButton', 'TrackMenu', '"Week"', '"Weekly ranking"', ''),
        act('TitleMenu::TitleMenu::AddButton', 'TrackMenu', '"AllTime"', '"All-time ranking"', ''),
        act('TitleMenu::TitleMenu::AddButton', 'TrackMenu', '"Back"', '"Back"', ''),
        track_title(False),
        act('SetAnimationName', 'Picture', 'SelectedTrack'),
        set_string('ShownTrack', 'SelectedTrack'),
        act('PrioritizeLoadingOfScene', '', 'SelectedTrack'),
    ]),
    event([AT_START, cond('SystemInfo::HasTouchScreen', '')], [act('Hide', 'Keys')]),
    group('Player account', [
        comment('The laps done before logging in are sent the next time their track is started.'),
        event([cond('PlayerAuthentication::IsPlayerAuthenticated', inverted=True), ONCE], [
            act('TitleMenu::TitleMenu::SetButtonLabel', 'MainMenu', '"Log in"', '"Log in"', ''),
            act('TitleMenu::TitleMenu::SetFooter', 'MainMenu', '"Press Enter or A"', ''), act('TitleMenu::TitleMenu::SetFooter', 'TrackMenu', '"Log in to enter the rankings"', '')]),
        event([cond('PlayerAuthentication::IsPlayerAuthenticated'), ONCE], [
            act('TitleMenu::TitleMenu::SetButtonLabel', 'MainMenu', '"Log in"', '"Log out"', ''),
            *[act('TitleMenu::TitleMenu::SetFooter', menu, '"Playing as " + PlayerAuthentication::Username()', '') for menu in ('MainMenu', 'TrackMenu')]]),
        event([is_clicked('MainMenu', 'Log in')], [], [
            event([cond('PlayerAuthentication::IsPlayerAuthenticated')], [act('PlayerAuthentication::LogOut', ''), notify('"Logged out"', '"Your laps stay on this device"', 'Info'), set_flag('IsLoggingOut', True)]),
            event([is_flag('IsLoggingOut', False)], [act('PlayerAuthentication::OpenAuthenticationWindow', '')]),
            event([], [set_flag('IsLoggingOut', False)]),
        ]),
    ]),
    group('Main menu', [
        event([is_clicked('MainMenu', 'Play')], [menu_title(False), track_title(True), act('TitleMenu::TitleMenu::SelectButton', 'TrackMenu', 'SelectedTrack', '')]),
        event([is_clicked('MainMenu', 'Settings')], [act('SettingsDialog::SettingsDialog::Open', 'SettingsDialog', '')]),
        event([is_clicked('MainMenu', 'Credits')], [
            menu_title(False),
            act('Create', '', 'CreditsDialog', 'SceneWindowWidth() / 2 - %d' % (object_sizes['CreditsDialog'][0] / 2),
                'SceneWindowHeight() / 2 - %d' % (object_sizes['CreditsDialog'][1] / 2), '"Dialogs"')]),
        event([cond('Dialogs::InfoDialog::IsClosed', 'CreditsDialog', '')], [act('Delete', 'CreditsDialog', ''), menu_title(True)]),
    ]),
    group('Choice of a track', [
        *[event([cond('TitleMenu::TitleMenu::IsOpen', 'TrackMenu', ''),
                 cond('BuiltinCommonInstructions::CompareStrings', 'TrackMenu.SelectedButtonId()', '=', '"%s"' % name.lower())], [
            set_string('SelectedTrack', '"%s"' % name)]) for name, *_ in TRACKS],
        *[event([is_string('SelectedTrack', '=', '"%s"' % name)], [
            set_string('TrackKey', '"%s"' % key), set_text('TrackTitle', '"%s"' % name), set_text('TrackInfo', '"%s"' % info)]) for name, key, _, info in TRACKS],
        *[event([is_clicked('TrackMenu', name)], [set_string('SelectedTrack', '"%s"' % name), act('Scene', '', '"%s"' % name, '')]) for name, *_ in TRACKS],
        comment('The leaderboards of the selected track.'),
        *[event([is_clicked('TrackMenu', kind)], [], [
            event([is_string('TrackKey', '=', '"%s"' % key)], [act('Leaderboards::DisplayLeaderboard', '', '"%s"' % ids[kind], 'yes')]) for key, ids in leaderboards.items()])
          for kind in ('Week', 'AllTime')],
        event([is_clicked('TrackMenu', 'Back')], [track_title(False), menu_title(True)]),
        event([is_key_pressed_now('Escape'), cond('TitleMenu::TitleMenu::IsOpen', 'TrackMenu', '')], [track_title(False), menu_title(True)]),
    ]),
    group('Best lap of the selected track', [
        event([], [
            set_number('BestLap', '=', '0'), set_number('BestDrift', '=', '0'),
            act('ReadNumberFromStorage', '"FujiDrift"', '"BestLap" + TrackKey', '', 'BestLap'),
            act('ReadNumberFromStorage', '"FujiDrift"', '"BestDrift" + TrackKey', '', 'BestDrift'),
            set_text('TrackBest', '"No lap yet"')]),
        event([is_number('BestLap', '>', '0')], [set_text('TrackBest', '"Best lap " + ' + format_time('BestLap') + ' + "    Best drift " + ToString(BestDrift)')]),
        event([], [act('SetX', name, '=', 'SceneWindowWidth() - 40 - %s.Width()' % name) for name in ('TrackTitle', 'TrackInfo', 'TrackBest')]),
    ]),
    group('Background', [
        comment('The picture of the selected track fades in, covers the screen, and moves slowly.'),
        event([cond('BuiltinCommonInstructions::CompareStrings', 'ShownTrack', '!=', 'SelectedTrack')], [
            act('SetAnimationName', 'Picture', 'ShownTrack'), act('SetAnimationName', 'NextPicture', 'SelectedTrack'),
            act('OpacityCapability::OpacityBehavior::SetValue', 'NextPicture', 'Opacity', '=', '0'), set_string('ShownTrack', 'SelectedTrack')]),
        event([], [*cover('Picture'), *cover('NextPicture'),
                   act('OpacityCapability::OpacityBehavior::SetValue', 'NextPicture', 'Opacity', '+', '500 * TimeDelta()')]),
    ]),
]
