# The landscape of Momiji Pass: a mountain in autumn, out of a sea of clouds. Run by build.py.

go_to(MOMIJI_PASS)
SIZE = pass_data['main']['size']
METER = 20


def pass_terrain(**options):
    return terrain_content(**{
        'Layer1Color': '255;240;214', 'Layer1Texture': resource('ground-dry-grass.webp'),
        'Layer2Color': '255;236;224', 'Layer2Texture': resource('ground-leaves.webp'),
        'Layer3Color': '255;244;236', 'Layer3Texture': resource('ground-cliff-layers.webp'), 'Layer3NormalMap': resource('ground-cliff-layers-normal.webp'),
        'Layer4Color': '222;206;192', 'TextureSize': 170, 'CliffAngle': 42, **options})


data = pass_data['main']
add_custom('Landscape', 'Terrain', 'Terrain3D::Terrain3D',
           pass_terrain(Resolution=str(data['resolution']), SculptData=data['data'], CastShadow=False), [physics(friction=0.8)])
place('Terrain', 0, 0, data['z'], size=(SIZE, SIZE, data['depth']))
data = pass_data['outer']
add_custom('Landscape', 'FarTerrain', 'Terrain3D::Terrain3D', pass_terrain(
    Resolution=str(data['resolution']), SculptData=data['data'], CastShadow=False, TextureSize=2200,
    Layer2Color='150;112;132', Layer3Color='158;146;170', CliffAngle=80))
place('FarTerrain', data['x'], data['x'], data['z'], size=(data['size'], data['size'], data['depth']))
data = pass_data['fuji']
add_custom('Landscape', 'MountFuji', 'Terrain3D::Terrain3D', pass_terrain(
    Resolution=str(data['resolution']), SculptData=data['data'], CastShadow=False, TextureSize=2600, Layer1Color='104;98;122',
    Layer1Texture=resource('ground-gravel.webp'), Layer4Color='255;250;250', Layer4Texture='', CliffAngle=89))
FUJI_X, FUJI_Y, FUJI_HEIGHT = -39000, -24000, 14500
place('MountFuji', FUJI_X - data['size'] / 2, FUJI_Y - data['size'] / 2, -2600, size=(data['size'], data['size'], FUJI_HEIGHT))

add_custom('Landscape', 'Clouds', 'Clouds3D::SeaOfClouds', {
    'Color': '255;244;236', 'ShadeColor': '168;160;196', 'OpacityRatio': 1, 'BillowSize': 8200, 'BillowHeight': 1500, 'EdgeSoftness': 260,
    'WindSpeed': 55, 'WindAngle': 25, 'SegmentCount': 170})
place('Clouds', -86000, -86000, -1150, size=(200000, 200000, 100))

add_custom('Landscape', 'Road', 'Road3D::Road', {
    'Points': pass_data['road'], 'IsLoop': True, 'FollowGround': False, 'SegmentLength': 40, 'RoadWidth': 236, 'EdgeSoftness': 14, 'EdgeDrop': 3,
    'TrackOffset': 17, 'RutDepth': 0, 'TrackVisibility': 0, 'Texture': resource('road-pass.webp'), 'NormalMap': resource('road-pass-normal.webp'),
    'TextureSize': 236, 'ImageLayout': 'Across', 'Color': '255;246;240', 'PavedSections': '0-%d' % (pass_data['length'] + 200),
    'PavedTexture': resource('road-pass.webp'), 'PavedColor': '255;246;240', 'Wetness': 1, 'Puddles': 0.8}, [physics(friction=1.25)])
place('Road', 0, 0, 0, size=(1000, 1000, 100))
add_custom('Landscape', 'Guardrail', 'Road3D::RoadBarrier', {
    'RoadObject': 'Road', 'Sections': pass_data['rails'], 'SideOffset': 126, 'PostHeight': 15, 'RailHeight': 7,
    'PostSpacing': 60, 'Texture': resource('guardrail.webp'), 'Color': '240;238;230', 'CastShadow': True}, [physics(friction=0.1)])
place('Guardrail', 0, 0, 0, size=(1000, 1000, 100))
add_custom('Landscape', 'River', 'Road3D::River', {
    'Points': pass_data['river'], 'WidthFactor': 1.1, 'SegmentLength': 50, 'Color': '70;108;104', 'OpacityRatio': 0.85,
    'NormalMap': '', 'TextureSize': 230, 'FlowSpeed': 190, 'Foam': 1, 'FoamColor': '244;244;248', 'EdgeSoftness': 26})
place('River', 0, 0, 0, size=(1000, 1000, 100))

# ---------------------------------------------------------------- the road, to place things along it
road_points = [[float(value) for value in line.split(';')[:3]] for line in pass_data['road'].split('\n')]
road_distances = [0]
for a, b in zip(road_points, road_points[1:] + road_points[:1]):
    road_distances.append(road_distances[-1] + math.dist(a, b))


def along_road(distance, side=0):
    """The position beside the road (positive on its right side), and its direction in degrees."""
    distance %= road_distances[-1]
    index = max(i for i, d in enumerate(road_distances[:-1]) if d <= distance)
    a, b = road_points[index], road_points[(index + 1) % len(road_points)]
    t = (distance - road_distances[index]) / (road_distances[index + 1] - road_distances[index])
    x, y, z = [p + (q - p) * t for p, q in zip(a, b)]
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    return x - math.sin(angle) * side, y + math.cos(angle) * side, z, math.degrees(angle)


def nearest_distance(x, y):
    index = min(range(len(road_points)), key=lambda i: math.dist(road_points[i][:2], (x * METER, y * METER)))
    return road_distances[index]


# ---------------------------------------------------------------- landmarks
add_model('Landmarks', 'Torii', 'torii.glb', scale=METER, material='StandardWithoutMetalness')
tunnel = nearest_distance(585, 300)
for index in range(14):
    x, y, z, angle = along_road(tunnel + index * 170)
    place('Torii', x, y, z - 4, angle + 90)
for x, y in ((262, 412), (1022, 868)):
    x, y, z, angle = along_road(nearest_distance(x, y))
    place('Torii', x, y, z - 4, angle + 90)
add_model('Landmarks', 'StoneLantern', 'stone-lantern.glb', scale=METER * 0.8, material='KeepOriginal')
lanterns = [(tunnel - 420 + index * 170, side) for index in range(18) for side in (-1, 1)]
for center in ((1016, 812), (1000, 660)):
    lanterns += [(nearest_distance(*center) + offset, side) for offset in (-120, 0, 120) for side in (-1, 1)]
for distance, side in lanterns:
    x, y, z, angle = along_road(distance, side * 178)
    place('StoneLantern', x, y, z - 8, angle)
bridge = pass_data['bridge']
add_model('Landmarks', 'Bridge', 'vermilion-bridge.glb', scale=METER)
place('Bridge', bridge['x'], bridge['y'], bridge['z'] - 3, bridge['angle'])

# ---------------------------------------------------------------- forests
cleared = 'Road, Torii, StoneLantern'
pass_plants = [
    # name, model, far model, size, smallest and largest scale, density, tint, draw distance, distance of the far model, shadow, wind
    ('RedMaples', 'maple-red', 'maple-red-far', 100, 0.7, 1.35, 0.85, '255;205;190', 30000, 850, True, 1),
    ('OrangeMaples', 'maple-orange', 'maple-orange-far', 100, 0.65, 1.3, 0.7, '255;220;190', 30000, 850, True, 1),
    ('GoldenMaples', 'maple-gold', 'maple-gold-far', 105, 0.7, 1.25, 0.7, '255;235;190', 30000, 850, True, 1),
    ('Cedars', 'cedar', 'cedar-far', 90, 0.7, 1.25, 0.7, '205;215;150', 30000, 800, True, 0.7),
    ('FarRedMaples', 'maple-red-far', '', 112, 0.8, 1.4, 0.6, '255;205;190', 36000, 0, False, 0.4),
    ('FarOrangeMaples', 'maple-orange-far', '', 112, 0.75, 1.35, 0.5, '255;220;190', 36000, 0, False, 0.4),
    ('FarGoldenMaples', 'maple-gold-far', '', 116, 0.8, 1.3, 0.5, '255;235;190', 36000, 0, False, 0.4),
    ('FarCedars', 'cedar-far', '', 100, 0.8, 1.3, 0.5, '205;215;150', 36000, 0, False, 0.3),
    ('Bushes', 'bushes-red', '', 100, 0.6, 1.4, 5, '255;200;170', 3600, 0, False, 1),
    ('Shrubs', 'shrubs-orange', '', 90, 0.6, 1.2, 4, '255;215;180', 3200, 0, False, 1.2),
    ('Ferns', 'ferns-russet', '', 100, 0.8, 1.4, 6, '255;225;190', 2800, 0, False, 1.2),
    ('Pampas', 'pampas', '', 130, 0.8, 1.6, 4, '255;240;215', 3400, 0, False, 1.8),
    ('Foxtails', 'foxtails-gold', '', 110, 0.8, 1.5, 7, '255;235;205', 2600, 0, False, 2),
    ('Boulders', 'boulder', 'boulder-far', 116, 0.5, 3.2, 0.5, '230;212;200', 9000, 700, True, 0),
    ('Rocks', 'rocks', '', 130, 0.4, 2.2, 0.8, '225;205;195', 3000, 0, False, 0),
]
pass_masks = {'Shrubs': 'Bushes', 'Foxtails': 'Verge'}
for (name, model, far_model, size, smallest, largest, density, tint, distance, far_distance, shadow, wind) in pass_plants:
    is_tree, is_near = 'Maples' in name or 'Cedars' in name, bool(far_model)
    add_custom('Plants', name, 'Terrain3D::ScatteredModels', {
        'Model': resource(model + '.glb', 'model3D'), 'ModelUpAxis': 'Y', 'ModelAnchor': 'ModelOrigin',
        'ScaleFactor': SCALE * size / 100, 'Size': 0, 'MinScale': smallest, 'MaxScale': largest, 'RandomRotation': True,
        'RandomTint': tint, 'Density': density, 'Seed': 1 + len(name), 'Coverage': 'Painted', 'GroundLayer': '0', 'MaxSlope': 60 if wind else 90,
        'ClearedObjects': cleared, 'ClearedMargin': 34 if is_tree else 8, 'MinGroundZ': -400, 'MaxGroundZ': 100000,
        'TrunkCollisions': is_tree and is_near, 'TrunkDiameter': 16, 'DrawDistance': distance, 'FadeLength': 600, 'ThinningLength': round(distance * 0.4),
        'FarModel': resource(far_model + '.glb', 'model3D') if is_near else '', 'FarModelDistance': far_distance,
        'WindStrength': wind, 'LeafTranslucency': 0.7 if wind else 0, 'CastShadow': shadow, 'ReceiveShadow': True, 'Edits': '',
        'PaintData': pass_data['scatter'][pass_masks.get(name, name)]},
        [physics(friction=0.2)] if is_tree and is_near else [])
    place(name, 0, 0, 0, size=(SIZE, SIZE, 200))
add_custom('Plants', 'Grass', 'Terrain3D::TerrainGrass', {
    'Density': 110, 'BladeHeight': 11, 'BladeWidth': 1.5, 'BaseColor': '92;66;28', 'TipColor': '226;186;104', 'LeafTranslucency': 0.8, 'Seed': 1,
    'GroundLayer': '1', 'MaxSlope': 60, 'ClearedObjects': cleared, 'ClearedMargin': -6, 'WindStrength': 1, 'WindSpeed': 2.4, 'BendingObject': 'Car',
    'FadeDistance': 1100, 'ThinningLength': 550})
place('Grass', 0, 0, 0, size=(SIZE, SIZE, 200))

# ---------------------------------------------------------------- leaves in the wind, around the car
add_object('Plants', {
    'name': 'FallingLeaves', 'type': 'ParticleEmitter3D::ParticleEmitter3D', 'variant': '', 'behaviors': [], 'content': {
        'StartColor': '255;150;70', 'EndColor': '214;44;24', 'StartOpacity': 255, 'EndOpacity': 255, 'Flow': 45, 'StartSizeMin': 3, 'StartSizeMax': 6,
        'EndScale': 1, 'StartSpeedMin': 20, 'StartSpeedMax': 60, 'LifespanMin': 4, 'LifespanMax': 6, 'Duration': 100000, 'AreParticlesRelative': False,
        'SpayConeAngle': 80, 'ZoneRadius': 700, 'Blending': 'Normal', 'GravityTop': 'Z-', 'Gravity': 14, 'ShouldAutodestruct': False,
        'RenderMode': 'Billboard'},
    'childrenContent': {'Particle': {'adaptCollisionMaskAutomatically': False, 'updateIfNotVisible': False, 'animations': [{
        'name': 'Image', 'useMultipleDirections': False, 'directions': [{'looping': False, 'timeBetweenFrames': 0.08, 'sprites': [{
            'hasCustomCollisionMask': False, 'image': resource('leaf.png'), 'points': [], 'originPoint': {'name': 'origine', 'x': 0, 'y': 0},
            'centerPoint': {'automatic': True, 'name': 'centre', 'x': 0, 'y': 0}, 'customCollisionMask': []}]}]}]}}})
place('FallingLeaves', 0, 0, 0)
