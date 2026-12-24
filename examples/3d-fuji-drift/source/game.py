# The car, the camera, the interface and the events. Run by build.py.

PLAYER = 'Car'
start_x, start_y, start_z = [float(value) for value in map_data['road'].split('\n')[2].split(';')[:3]]
next_x, next_y = [float(value) for value in map_data['road'].split('\n')[3].split(';')[:2]]

car_behaviors = [
    physics('Dynamic', friction=0.25, shapeDimensionA=88, shapeDimensionB=33, shapeDimensionC=14, shapeOffsetZ=3,
            massCenterOffsetZ=-9, massOverride=1450, linearDamping=0.03, angularDamping=0.3),
    {'name': 'PhysicsCar3D', 'type': 'Physics3D::PhysicsCar3D', 'physics3D': 'Physics3D', 'steerAngleMax': 32,
     'beginningSteerSpeed': 60, 'endSteerSpeed': 90, 'steerReturnSpeed': 220, 'corneringForceMax': 1.5,
     'engineTorqueMax': 620, 'engineSpeedMax': 8000, 'engineInertia': 0.12, 'reverseGearRatio1': -3.8,
     'gearRatio1': 3.6, 'gearRatio2': 2.36, 'gearRatio3': 1.69, 'gearRatio4': 1.31, 'gearRatio5': 1, 'gearRatio6': 0.79,
     'backWheelOffsetX': -10.8, 'frontWheelOffsetX': -10.8, 'wheelOffsetY': 0.8, 'wheelOffsetZ': -7, 'wheelRadius': 6.53,
     'wheelWidth': 4.9, 'brakeTorqueMax': 3600, 'handBrakeTorqueMax': 5200, 'hasBackWheelDrive': True,
     'hasFrontWheelDrive': True, 'pitchRollAngleMax': 30, 'suspensionTravel': 5, 'suspensionFrequency': 2.2,
     'suspensionDamping': 0.65, 'gearSwitchDuration': 0.15, 'gearShiftUpEngineSpeed': 7300,
     'gearShiftDownEngineSpeed': 3600},
    {'name': 'ArrowKeys', 'type': 'PhysicsCar3DKeyMapper::PhysicsCar3DKeyboardMapper', 'PhysicsCar3D': 'PhysicsCar3D',
     'HandBrake': 'Space', 'Up': 'Up', 'Left': 'Left', 'Down': 'Down', 'Right': 'Right'},
    {'name': 'LetterKeys', 'type': 'PhysicsCar3DKeyMapper::PhysicsCar3DKeyboardMapper', 'PhysicsCar3D': 'PhysicsCar3D',
     'HandBrake': 'Space', 'Up': 'w', 'Left': 'a', 'Down': 's', 'Right': 'd'},
    {'name': 'TouchControls', 'type': 'SpriteMultitouchJoystick::PhysicsCar3DMultitouchMapper', 'PhysicsCar3D': 'PhysicsCar3D',
     'ControllerIdentifier': 1, 'SteerJoystickIdentifier': 'Primary', 'SpeedJoystickIdentifier': 'Secondary', 'HandBrakeButton': 'B'},
    {'name': 'AnimatedWheels', 'type': 'CarEffects3D::AnimatedWheels', 'PhysicsCar3D': 'PhysicsCar3D',
     'FrontLeftWheel': 'WheelFL', 'FrontRightWheel': 'WheelFR', 'RearLeftWheel': 'WheelRL', 'RearRightWheel': 'WheelRR'},
    {'name': 'DriftHandling', 'type': 'CarEffects3D::DriftHandling', 'PhysicsCar3D': 'PhysicsCar3D', 'DriftGrip': 0.55,
     'MinSpeed': 35, 'MaxAngle': 50, 'TurnSpeed': 62, 'Push': 7},
    {'name': 'WheelDust', 'type': 'CarEffects3D::WheelDust', 'PhysicsCar3D': 'PhysicsCar3D', 'Texture': resource('dust.webp'),
     'Color': '216;188;150', 'Size': 26, 'Lifespan': 1.1, 'Amount': 1, 'RollingAmount': 0.35, 'MaxCount': 160},
    {'name': 'TireTracks', 'type': 'CarEffects3D::TireTracks', 'PhysicsCar3D': 'PhysicsCar3D', 'TireWidth': 4.8,
     'Color': '38;30;24', 'RollingOpacity': 0.18, 'SegmentCount': 220},
    {'name': 'Reflections', 'type': 'Reflections3D::RealTimeReflections', 'Strength': 1, 'Distance': 4000,
     'IsUpdated': True},
    {'name': 'EngineSound', 'type': 'CarEffects3D::EngineSound', 'PhysicsCar3D': 'PhysicsCar3D', 'Volume': 70,
     'IdleSpeed': 900, 'MaxSpeed': 8000},
    {'name': 'ThirdPersonCamera', 'type': 'ThirdPersonCamera::ThirdPersonCamera', 'Object3D': 'Object3D',
     'RotationHalfwayDuration': 0.12, 'ElevationHalfwayDuration': 0.1, 'TranslationZHalfwayDuration': 0.06, 'Distance': 132,
     'OffsetX': 0, 'OffsetY': 0, 'OffsetZ': 26, 'RotationAngleOffset': 0, 'ElevationAngleOffset': 1,
     'FollowFreeAreaZMax': 0, 'FollowFreeAreaZMin': 0, 'RotationLogSpeed': 0, 'ElevationLogSpeed': 0, 'TranslationZLogSpeed': 0,
     'IsCalledManually': False, 'CameraZ': 0, 'HasJustBeenCreated': True, 'IsRotatingWithObject': True,
     'IsElevatingWithObject': False, 'RotationMode': 'Z', 'TargetedRotationAngle': 0, 'TargetedElevationAngle': 0},
]
add_model('Car', PLAYER, 'car.glb', scale=20, behaviors=car_behaviors, material='KeepOriginal')
place(PLAYER, start_x, start_y, start_z + 3, math.degrees(math.atan2(next_y - start_y, next_x - start_x)))


def effect(effect_type, name, numbers=None, texts=None, booleans=None):
    return {'effectType': 'Scene3D::' + effect_type, 'name': name, 'doubleParameters': numbers or {},
            'stringParameters': texts or {}, 'booleanParameters': booleans or {}}


def layer(name, effects=(), **options):
    return {'ambientLightColorB': 200, 'ambientLightColorG': 200, 'ambientLightColorR': 200,
            'camera2DPlaneMaxDrawingDistance': 5000, 'camera3DFarPlaneDistance': 10000, 'camera3DFieldOfView': 45,
            'camera3DNearPlaneDistance': 3, 'cameraType': '', 'followBaseLayerCamera': False, 'isLightingLayer': False,
            'isLocked': False, 'name': name, 'renderingType': '', 'visibility': True, 'effects': list(effects),
            'cameras': [{'defaultSize': True, 'defaultViewport': True, 'height': 0, 'viewportBottom': 1, 'viewportLeft': 0,
                         'viewportRight': 1, 'viewportTop': 0, 'width': 0}], **options}


sky = {face + 'FaceResourceName': resource('sky-%s.webp' % face) for face in ('front', 'back', 'left', 'right', 'top', 'bottom')}
base_layer = layer('', [
    effect('Skybox', 'Sky', {'environmentIntensity': 0.75, 'backgroundIntensity': 1.05}, {**sky, 'top': 'Z+'}),
    effect('HemisphereLight', 'Sky light', {'intensity': 0.45, 'elevation': 90, 'rotation': 0},
           {'skyColor': '200;220;255', 'groundColor': '186;167;148', 'top': 'Z+'}),
    effect('DirectionalLight', 'Sun', {'intensity': 1.35, 'elevation': 14.6, 'rotation': 177, 'frustumSize': 4000,
                                       'distanceFromCamera': 4000, 'minimumShadowBias': 0, 'shadowDistance': 2200,
                                       'distantShadowDistance': 14000, 'shadowNormalBias': 1},
           {'color': '255;226;182', 'top': 'Z+', 'shadowQuality': 'high', 'shadowRenderingMode': 'fittedToCameraView'},
           {'isCastingShadow': True}),
    effect('ExponentialFog', 'Haze', {'density': 0.00003}, {'color': '170;194;220'}),
    effect('N8AO', 'Contact shadows', {'radius': 45, 'intensity': 2.5, 'distanceFalloff': 4, 'brightAreasPreservation': 0.8}, {'color': '0;0;0', 'quality': 'Performance'}),
    effect('LightShafts', 'Sun rays', {'intensity': 0.22, 'distance': 1800, 'hazeDensity': 1.4}, {'color': '255;226;182'}),
    effect('Bloom', 'Glow', {'strength': 0.12, 'radius': 0.5, 'threshold': 0.92}),
    effect('ToneMapping', 'Tone mapping', {'exposure': 1}, {'mode': 'ACESFilmic'}),
    effect('HueAndSaturation', 'Softer colors', {'hue': 0, 'saturation': -0.08}),
    effect('ColorGrading', 'Mood', {'contrast': 0.15, 'sharpness': 0.35, 'vignette': 0.28, 'grain': 0.12},
           {'shadowsColor': '118;128;140', 'highlightsColor': '134;129;120'}),
    effect('AdaptiveResolution', 'Smooth on slow devices', {'targetFramerate': 60, 'minimumResolution': 60, 'maximumResolution': 100}),
], camera3DFarPlaneDistance=90000, camera3DNearPlaneDistance=6, camera3DFieldOfView=64)

exec(compile(open(os.path.join(HERE, 'events.py')).read(), 'events.py', 'exec'))

# ---------------------------------------------------------------- project

extension_folders = ('reviewed', 'community')


def load_extension(name):
    for folder in extension_folders:
        path = os.path.join(EXTENSIONS, 'extensions', folder, name + '.json')
        if os.path.exists(path):
            data = json.load(open(path))
            # The store writes multi-line texts as lists of lines.
            for key in ('description',):
                if isinstance(data.get(key), list):
                    data[key] = '\n'.join(data[key])

            def join_code(value):
                if isinstance(value, dict):
                    if isinstance(value.get('inlineCode'), list):
                        value['inlineCode'] = '\n'.join(value['inlineCode'])
                    for child in value.values():
                        join_code(child)
                elif isinstance(value, list):
                    for child in value:
                        join_code(child)
            join_code(data)
            data['origin'] = {'identifier': name, 'name': 'gdevelop-extension-store'}
            return data
    raise FileNotFoundError(name)


def shared_data(scene_objects):
    result = {}
    for scene_object in scene_objects:
        for behavior in scene_object['behaviors']:
            result[behavior['name']] = {'name': behavior['name'], 'type': behavior['type']}
    for name, behavior_type in (
        ('Animation', 'AnimatableCapability::AnimatableBehavior'), ('Effect', 'EffectCapability::EffectBehavior'),
        ('Flippable', 'FlippableCapability::FlippableBehavior'), ('Object3D', 'Scene3D::Base3DBehavior'),
        ('Opacity', 'OpacityCapability::OpacityBehavior'), ('Resizable', 'ResizableCapability::ResizableBehavior'),
        ('Scale', 'ScalableCapability::ScalableBehavior'), ('Text', 'TextContainerCapability::TextContainerBehavior'),
    ):
        result[name] = {'name': name, 'type': behavior_type}
    if 'Physics3D' in result:
        result['Physics3D'].update(gravityX=0, gravityY=0, gravityZ=-11, worldScale=20)
    return [result[name] for name in sorted(result)]


template = json.load(open(os.path.join(HERE, 'data', 'project-template.json')))
project = template
project['properties'].update({
    'name': 'Fuji Drift', 'description': 'Drift around a lake at the foot of Mount Fuji. Adapted from and inspired by Fuji Drift by Diffusion Studio (MIT License): https://github.com/diffusionstudio/fuji-drift', 'projectUuid': stable_id('project'),
    'packageName': 'com.example.fujidrift', 'windowWidth': 1280, 'windowHeight': 720, 'maxFPS': 60, 'minFPS': 20,
    'orientation': 'landscape', 'antialiasingMode': 'MSAA', 'antialisingEnabledOnMobile': False,
    'sizeOnStartupMode': 'adaptWidth', 'playableDevices': ['keyboard', 'mobile']})
# Shaders are compiled behind the loading screen.
project['properties']['loadingScreen']['warmUpScenes'] = True
project['resources'] = {'resources': list(resources.values())}


def make_scene(name, color, scene_objects, scene_instances, scene_folders, layers, scene_events, variables=(), groups=()):
    return {**copy.deepcopy(template['layouts'][0]), 'name': name, 'mangledName': name, 'title': '', **dict(zip('rvb', color)),
            'objects': scene_objects, 'instances': scene_instances, 'layers': layers, 'events': scene_events,
            'variables': list(variables), 'objectsGroups': list(groups), 'behaviorsSharedData': shared_data(scene_objects),
            'objectsFolderStructure': {'folderName': '__ROOT', 'children': [
                {'folderName': folder, 'children': [{'objectName': child} for child in children]}
                for folder, children in scene_folders.items()]}}


project['layouts'] = [
    make_scene('Menu', (10, 32, 42), menu_objects, menu_instances, menu_folders, [layer('')], menu_events),
    make_scene('Race', (150, 190, 230), objects, instances, folders, [base_layer] + interface_layers, events, scene_variables, object_groups),
]
project['firstLayout'] = 'Menu'
project['eventsFunctionsExtensions'] = [load_extension(name) for name in extension_names]
tests_folder = os.path.join(HERE, 'tests')
project['tests'] = []
for file in sorted(os.listdir(tests_folder)):
    source = open(os.path.join(tests_folder, file)).read()
    project['tests'].append({'name': file[:-3], 'type': 'gameplay', 'source': source.split('\n'),
                             'description': source.split('\n')[0].lstrip('/ ')})
path = os.path.join(ROOT, SLUG + '.json')
json.dump(project, open(path, 'w'), indent=1, ensure_ascii=False)
print(path, os.path.getsize(path) // 1024, 'KB', len(objects), 'objects', len(instances), 'instances')
