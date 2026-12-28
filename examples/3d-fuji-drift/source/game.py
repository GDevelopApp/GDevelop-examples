# The car, the camera, the interface and the events. Run by build.py.

PLAYER = 'Car'
go_to(SHARED)

car_behaviors = [
    physics('Dynamic', friction=0.25, shapeDimensionA=88, shapeDimensionB=33, shapeDimensionC=14, shapeOffsetZ=14.8,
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
add_model('Car', 'GhostCar', 'car-ghost.glb', scale=20, material='KeepOriginal', shadow=False)
for track, track_road in ((NORTH_SHORE, map_data['road']), (MOMIJI_PASS, pass_data['road']), (NEON_BAY, neon_data['road'])):
    go_to(track)
    start_x, start_y, start_z = [float(value) for value in track_road.split('\n')[2].split(';')[:3]]
    next_x, next_y = [float(value) for value in track_road.split('\n')[3].split(';')[:2]]
    place('GhostCar', start_x, start_y, start_z - 200)
    place(PLAYER, start_x, start_y, start_z + 3, math.degrees(math.atan2(next_y - start_y, next_x - start_x)))
go_to(SHARED)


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

sunset = {face + 'FaceResourceName': resource('sunset-%s.webp' % face) for face in ('front', 'back', 'left', 'right', 'top', 'bottom')}
SUNSET_ANGLE = 210
pass_layer = layer('', [
    effect('Skybox', 'Sky', {'environmentIntensity': 1.05, 'backgroundIntensity': 1.1}, {**sunset, 'top': 'Z+'}),
    effect('HemisphereLight', 'Sky light', {'intensity': 1, 'elevation': 90, 'rotation': 0},
           {'skyColor': '206;204;240', 'groundColor': '224;164;128', 'top': 'Z+'}),
    effect('DirectionalLight', 'Sun', {'intensity': 1.75, 'elevation': 15, 'rotation': SUNSET_ANGLE, 'frustumSize': 4000,
                                       'distanceFromCamera': 4000, 'minimumShadowBias': 0, 'shadowDistance': 2200,
                                       'distantShadowDistance': 14000, 'shadowNormalBias': 1},
           {'color': '255;186;120', 'top': 'Z+', 'shadowQuality': 'high', 'shadowRenderingMode': 'fittedToCameraView'},
           {'isCastingShadow': True}),
    effect('ExponentialFog', 'Haze', {'density': 0.000021}, {'color': '232;192;178'}),
    effect('N8AO', 'Contact shadows', {'radius': 45, 'intensity': 2.2, 'distanceFalloff': 4, 'brightAreasPreservation': 0.8}, {'color': '0;0;0', 'quality': 'Performance'}),
    effect('LightShafts', 'Sun rays', {'intensity': 0.3, 'distance': 1800, 'hazeDensity': 1.4}, {'color': '255;196;140'}),
    effect('Bloom', 'Glow', {'strength': 0.18, 'radius': 0.6, 'threshold': 0.9}),
    effect('ToneMapping', 'Tone mapping', {'exposure': 1}, {'mode': 'ACESFilmic'}),
    effect('HueAndSaturation', 'Vivid colors', {'hue': 0, 'saturation': 0.02}),
    effect('ColorGrading', 'Mood', {'contrast': 0.12, 'sharpness': 0.35, 'vignette': 0.22, 'grain': 0.1},
           {'shadowsColor': '122;122;140', 'highlightsColor': '133;128;126'}),
    effect('AdaptiveResolution', 'Smooth on slow devices', {'targetFramerate': 60, 'minimumResolution': 60, 'maximumResolution': 100}),
], camera3DFarPlaneDistance=130000, camera3DNearPlaneDistance=6, camera3DFieldOfView=64)

night = {face + 'FaceResourceName': resource('night-%s.webp' % face) for face in ('front', 'back', 'left', 'right', 'top', 'bottom')}
night_layer = layer('', [
    effect('Skybox', 'Sky', {'environmentIntensity': 1.6, 'backgroundIntensity': 1}, {**night, 'top': 'Z+'}),
    effect('HemisphereLight', 'Sky light', {'intensity': 0.9, 'elevation': 90, 'rotation': 0},
           {'skyColor': '128;142;186', 'groundColor': '176;128;138', 'top': 'Z+'}),
    # Only the car and what is near it have shadows: nearly free.
    effect('DirectionalLight', 'Sun', {'intensity': 0.55, 'elevation': 62, 'rotation': 250, 'frustumSize': 1000,
                                       'distanceFromCamera': 1500, 'minimumShadowBias': 0, 'shadowDistance': 420,
                                       'distantShadowDistance': 0, 'shadowNormalBias': 1},
           {'color': '150;170;255', 'top': 'Z+', 'shadowQuality': 'medium', 'shadowRenderingMode': 'fittedToCameraView'},
           {'isCastingShadow': True}),
    effect('ExponentialFog', 'Haze', {'density': 0.00004}, {'color': '44;38;72'}),
    effect('N8AO', 'Contact shadows', {'radius': 40, 'intensity': 2, 'distanceFalloff': 4, 'brightAreasPreservation': 0.9}, {'color': '0;0;0', 'quality': 'Performance'}),
    effect('Bloom', 'Glow', {'strength': 0.2, 'radius': 0.65, 'threshold': 0.85}),
    effect('ToneMapping', 'Tone mapping', {'exposure': 1.1}, {'mode': 'ACESFilmic'}),
    effect('ColorGrading', 'Mood', {'contrast': 0.08, 'sharpness': 0.3, 'vignette': 0.3, 'grain': 0.14},
           {'shadowsColor': '118;122;146', 'highlightsColor': '133;127;130'}),
    effect('AdaptiveResolution', 'Smooth on slow devices', {'targetFramerate': 60, 'minimumResolution': 60, 'maximumResolution': 100}),
], camera3DFarPlaneDistance=70000, camera3DNearPlaneDistance=6, camera3DFieldOfView=64)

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
    'name': 'Fuji Drift', 'description': 'Three roads in Japan to drift on: around a lake at the foot of Mount Fuji, on a mountain pass in autumn, and in a neon city by the sea, in the rain. Race against the ghost of your best lap. Adapted from and inspired by Fuji Drift by Diffusion Studio (MIT License): https://github.com/diffusionstudio/fuji-drift', 'projectUuid': stable_id('project'),
    'packageName': 'com.example.fujidrift', 'windowWidth': 1280, 'windowHeight': 720, 'maxFPS': 60, 'minFPS': 20,
    'orientation': 'landscape', 'antialiasingMode': 'MSAA', 'antialisingEnabledOnMobile': False,
    'sizeOnStartupMode': 'adaptWidth', 'playableDevices': ['keyboard', 'mobile']})
# Shaders are compiled behind the loading screen.
project['properties']['loadingScreen']['warmUpScenes'] = True
project['resources'] = {'resources': list(resources.values())}


def folder_structure(content):
    return {'folderName': '__ROOT', 'children': [
        {'folderName': folder, 'children': [{'objectName': child} for child in children]} for folder, children in content.folders.items()]}


def make_scene(content, color, layers, scene_events, variables=()):
    return {**copy.deepcopy(template['layouts'][0]), 'name': content.name, 'mangledName': content.name.replace(' ', '_32_'), 'title': '',
            **dict(zip('rvb', color)), 'objects': content.objects, 'instances': content.instances, 'layers': layers, 'events': scene_events,
            'variables': list(variables), 'objectsGroups': [{'name': 'GrassObjects', 'objects': [{'name': o['name']} for o in content.objects if o['type'] == 'Terrain3D::TerrainGrass' or o['name'] in ('Foxtails', 'Shrubs') and content is MOMIJI_PASS]}] + ([{'name': 'SmallThings', 'objects': [{'name': object_name(model)} for folder in ('Street', 'Port', 'Signs', 'Old town') for model in city_folders[folder]
                                            if model not in ('crane', 'cargo-ship', 'viaduct', 'footbridge') and not model.startswith('screen')]}] if content is NEON_BAY else []) if content is not MENU else [],
            'behaviorsSharedData': shared_data(content.objects + SHARED.objects),
            'objectsFolderStructure': folder_structure(content)}


project['layouts'] = [
    make_scene(MENU, (10, 32, 42), menu_layers, menu_events, menu_variables),
    make_scene(NORTH_SHORE, (150, 190, 230), [base_layer] + interface_layers, north_shore_events, race_variables('North Shore', 'NorthShore')),
    make_scene(MOMIJI_PASS, (222, 186, 184), [pass_layer] + interface_layers, momiji_pass_events, race_variables('Momiji Pass', 'MomijiPass')),
    make_scene(NEON_BAY, (20, 16, 40), [night_layer] + interface_layers, neon_bay_events, race_variables('Neon Bay', 'NeonBay', variable('RainAmount', 1), variable('KoiDistance', 0), variable('SmallThingsDistance', 7000), distant_shadows=0, is_city=True)),
]
project['firstLayout'] = MENU.name
project['objects'], project['objectsFolderStructure'] = SHARED.objects, folder_structure(SHARED)
project['variables'] = global_variables
project['externalEvents'] = [{'name': name, 'associatedLayout': NORTH_SHORE.name, 'lastChangeTimeStamp': 0, 'events': content}
                             for name, content in (('Race rules', race_events), ('Settings', settings_events))]
project['externalLayouts'] = [{'name': 'Race interface', 'associatedLayout': NORTH_SHORE.name, 'instances': SHARED.instances,
                               'editionSettings': copy.deepcopy(template['layouts'][0].get('uiSettings', {}))}]
project['eventsFunctionsExtensions'] = [load_extension(name) for name in extension_names]
add_variants(project['eventsFunctionsExtensions'])
tests_folder = os.path.join(HERE, 'tests')
project['tests'] = []
for file in sorted(os.listdir(tests_folder)):
    source = open(os.path.join(tests_folder, file)).read()
    project['tests'].append({'name': file[:-3], 'type': 'gameplay', 'source': source.split('\n'),
                             'description': source.split('\n')[0].lstrip('/ ')})
path = os.path.join(ROOT, SLUG + '.json')
json.dump(project, open(path, 'w'), indent=1, ensure_ascii=False)
print(path, os.path.getsize(path) // 1024, 'KB', len(resources), 'resources')
