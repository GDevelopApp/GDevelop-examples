# The landscape of North Shore: terrain, road, water, forests and buildings. Run by build.py.

go_to(NORTH_SHORE)

WHITE = '255;255;255'


def terrain_content(**options):
    return {'Relief': 'Flat', 'Seed': 1, 'HeightmapImage': '', 'Edits': '',
            'Layer1Color': '196;214;150', 'Layer1Texture': resource('ground-grass.webp'), 'Layer1NormalMap': '',
            'Layer2Color': WHITE, 'Layer2Texture': resource('ground-forest.webp'), 'Layer2NormalMap': '',
            'Layer3Color': WHITE, 'Layer3Texture': resource('ground-cliff.webp'),
            'Layer3NormalMap': resource('ground-cliff-normal.webp'),
            'Layer4Color': '225;215;200', 'Layer4Texture': resource('ground-gravel.webp'), 'Layer4NormalMap': '',
            'NormalMapStrength': 1, 'TextureSize': 130, 'HeightBlending': 0.6, 'TextureVariation': 0.8, 'WetShore': False,
            'WetShoreZ': 0, 'WetShoreFade': 20, 'CliffLayer': '3', 'CliffAngle': 40, 'ReceiveShadow': True,
            'Anisotropy': '4', **options}


for name, key, options in (
    ('Terrain', 'main', {'CastShadow': False}),
    ('FarTerrain', 'outer', {'CastShadow': False, 'TextureSize': 400, 'Layer2Color': '150;190;110'}),
):
    data = map_data[key]
    add_custom('Landscape', name, 'Terrain3D::Terrain3D',
               terrain_content(Resolution=str(data['resolution']), SculptData=data['data'], **options),
               [physics(friction=0.8)] if key == 'main' else [])
    place_on_map(name, data['x'], data['z'], data['y'],
                 size=(data['size'] * SCALE, data['size'] * SCALE, data['depth'] * SCALE))

add_custom('Landscape', 'Road', 'Road3D::Road', {
    'Points': map_data['road'], 'IsLoop': True, 'FollowGround': False, 'SegmentLength': 50, 'RoadWidth': 236, 'EdgeSoftness': 46, 'EdgeDrop': 3,
    'TrackOffset': 17, 'RutDepth': 2, 'Texture': resource('road-dirt.webp'), 'NormalMap': resource('road-dirt-normal.webp'),
    'TextureSize': 110, 'Color': '255;236;214', 'PavedSections': map_data['paved'], 'PavedTexture': resource('road-asphalt.webp'),
    'PavedColor': '215;215;220', 'Wetness': 1, 'Puddles': 0.85}, [physics(friction=1.25)])
place('Road', 0, 0, 0, size=(1000, 1000, 100))
add_custom('Landscape', 'Guardrail', 'Road3D::RoadBarrier', {
    'RoadObject': 'Road', 'Sections': map_data['rails'], 'SideOffset': 122, 'PostHeight': 15, 'RailHeight': 7,
    'PostSpacing': 60, 'Texture': resource('guardrail.webp'), 'Color': '240;238;230', 'CastShadow': True},
    [physics(friction=0.1)])
place('Guardrail', 0, 0, 0, size=(1000, 1000, 100))
add_custom('Landscape', 'River', 'Road3D::River', {
    'Points': map_data['river'], 'WidthFactor': 1.25, 'SegmentLength': 80, 'Color': '52;84;82', 'OpacityRatio': 0.82,
    'NormalMap': '', 'TextureSize': 260, 'FlowSpeed': 90, 'Foam': 0.7, 'FoamColor': '222;232;232', 'EdgeSoftness': 36})
place('River', 0, 0, 0, size=(1000, 1000, 100))

add_custom('Landscape', 'Lake', 'Water3D::Water3D', {
    'Style': 'Default', 'Color': '46;98;122', 'DeepColor': '16;48;72', 'WaveHeight': 0})
place_on_map('Lake', -4000, 0, 560, size=(10000 * SCALE, 6000 * SCALE, 1))

# ---------------------------------------------------------------- forests and flowers, painted on the ground
main = map_data['main']
plants = [
    # name, model, far model, size, smallest and largest scale, maximum slope, ground layer, draw distance, distance of the far model, shadow, wind
    ('Cedars', 'cedar', 'cedar-far', 95, 0.7, 1.25, 75, '2', 26000, 1000, True, 0.7),
    ('YoungCedars', 'cedar-young', 'cedar-young-far', 90, 0.6, 1.3, 75, '0', 6000, 900, True, 1),
    ('Maples', 'maple', 'maple-far', 105, 0.65, 1.35, 75, '0', 20000, 1000, True, 1),
    ('Cherries', 'cherry', 'cherry-far', 95, 0.75, 1.15, 75, '0', 16000, 1500, True, 1),
    ('Bushes', 'bushes', '', 100, 0.6, 1.4, 75, '0', 3600, 0, False, 1),
    ('Shrubs', 'shrubs', '', 100, 0.7, 1.4, 75, '0', 3200, 0, False, 1.4),
    ('Ferns', 'ferns', '', 100, 0.8, 1.5, 75, '0', 2800, 0, False, 1.2),
    ('Foxtails', 'foxtails', '', 100, 0.8, 1.6, 75, '0', 2400, 0, False, 2),
    ('Flowers', 'flowers-meadow', '', 100, 0.8, 1.5, 75, '0', 2300, 0, False, 1.6),
    ('Hydrangeas', 'hydrangea', '', 100, 1.4, 2.1, 75, '0', 3000, 0, False, 0.6),
    ('Azaleas', 'azalea', '', 100, 1, 2, 75, '0', 3000, 0, False, 0.5),
    ('Tufts', 'tufts', '', 100, 0.7, 1.4, 70, '1', 3200, 0, False, 1.8),
    ('Sunflowers', 'sunflowers', '', 100, 0.85, 1.15, 70, '0', 5000, 0, False, 1),
    ('RiceField', 'rice', '', 100, 0.8, 1.1, 70, '0', 3600, 0, False, 1.5),
    ('Rocks', 'rocks', '', 100, 0.35, 1.5, 90, '0', 4000, 0, False, 0),
]
# Small plants are drawn as clusters: fewer of them are needed. Copies in a square of 100 x 100 pixels.
densities = {'Bushes': 2, 'Shrubs': 3, 'Ferns': 4.5, 'Foxtails': 2.4, 'Flowers': 2.6, 'Tufts': 7, 'Sunflowers': 2.4,
             'RiceField': 2, 'Rocks': 1.2}
masks = {'RiceField': 'Rice'}
# Nothing grows on the road and in the buildings.
buildings = ['House' + kind for kind in ('Farm', 'Town', 'Court', 'Cottage', 'Inn', 'Workshop', 'Kura', 'Shed')]
buildings += ['Farm' + kind for kind in ('Loft', 'Granary', 'Barn', 'Cottage', 'Boathouse')]
cleared_objects = ', '.join(['Road', 'Shop', 'Sawmill', 'Shrine', 'BusShelter'] + buildings)
for (name, model, far_model, size, low, high, slope, layer, distance, far_distance, shadow, wind) in plants:
    mask = map_data['scatter'][masks.get(name, name)]
    add_custom('Plants', name, 'Terrain3D::ScatteredModels', {
        'Model': resource(model + '.glb', 'model3D'), 'ModelUpAxis': 'Y', 'ModelAnchor': 'ModelOrigin',
        'ScaleFactor': SCALE * size / 100, 'Size': 0, 'MinScale': low, 'MaxScale': high, 'RandomRotation': True,
        'RandomTint': '205;215;150' if wind else '215;205;190', 'Density': densities.get(name, mask['density']), 'Seed': 1,
        'Coverage': 'Painted', 'GroundLayer': layer, 'MaxSlope': slope, 'ClearedObjects': cleared_objects,
        'ClearedMargin': 30 if shadow else 8, 'MinGroundZ': 4, 'MaxGroundZ': 100000,
        'TrunkCollisions': name in ('Cedars', 'Maples', 'Cherries'), 'TrunkDiameter': 16, 'DrawDistance': distance, 'FadeLength': 600, 'ThinningLength': round(distance * 0.4),
        'FarModel': resource(far_model + '.glb', 'model3D') if far_model else '', 'FarModelDistance': far_distance,
        'WindStrength': wind, 'LeafTranslucency': 0.8, 'CastShadow': shadow, 'ReceiveShadow': True, 'Edits': '', 'PaintData': mask['paint']},
        [physics(friction=0.2)] if name in ('Cedars', 'Maples', 'Cherries') else [])
    place_on_map(name, main['x'], main['z'], main['y'], size=(main['size'] * SCALE, main['size'] * SCALE, 200))
add_custom('Plants', 'FarForest', 'Terrain3D::ScatteredModels', {
    'Model': resource('cedar-grove.glb', 'model3D'), 'ModelUpAxis': 'Y', 'ModelAnchor': 'ModelOrigin', 'ScaleFactor': SCALE * 1.2,
    'Size': 0, 'MinScale': 0.8, 'MaxScale': 1.3, 'RandomRotation': True, 'RandomTint': '225;235;190', 'Density': 0.022, 'Seed': 2,
    'Coverage': 'Everywhere', 'GroundLayer': '2', 'MaxSlope': 60, 'ClearedObjects': 'Road', 'ClearedMargin': 1500, 'MinGroundZ': 40, 'MaxGroundZ': 100000,
    'TrunkCollisions': False, 'TrunkDiameter': 16, 'DrawDistance': 24000, 'FadeLength': 600, 'ThinningLength': 9600, 'FarModel': '', 'FarModelDistance': 3000,
    'WindStrength': 0, 'LeafTranslucency': 0.5, 'CastShadow': False, 'ReceiveShadow': False, 'Edits': '', 'PaintData': ''})
add_custom('Plants', 'Grass', 'Terrain3D::TerrainGrass', {
    'Density': 110, 'BladeHeight': 10, 'BladeWidth': 1.5, 'BaseColor': '58;78;26', 'TipColor': '150;170;70', 'LeafTranslucency': 0.6, 'Seed': 1, 'GroundLayer': '1',
    'MaxSlope': 60, 'ClearedObjects': cleared_objects, 'ClearedMargin': -6, 'WindStrength': 0.8, 'WindSpeed': 2, 'BendingObject': 'Car', 'FadeDistance': 1100, 'ThinningLength': 550})
# Ferns under all the trees of the forest, on the ground covered by leaves.
add_custom('Plants', 'Undergrowth', 'Terrain3D::ScatteredModels', {
    'Model': resource('ferns.glb', 'model3D'), 'ModelUpAxis': 'Y', 'ModelAnchor': 'ModelOrigin', 'ScaleFactor': SCALE, 'Size': 0,
    'MinScale': 0.7, 'MaxScale': 1.4, 'RandomRotation': True, 'RandomTint': '190;205;130', 'Density': 2.2, 'Seed': 3,
    'Coverage': 'Everywhere', 'GroundLayer': '2', 'MaxSlope': 70, 'ClearedObjects': cleared_objects, 'ClearedMargin': 10, 'MinGroundZ': 4,
    'MaxGroundZ': 100000, 'TrunkCollisions': False, 'TrunkDiameter': 16, 'DrawDistance': 2600, 'FadeLength': 600, 'ThinningLength': 1040, 'FarModel': '', 'FarModelDistance': 3000,
    'WindStrength': 1, 'LeafTranslucency': 0.8, 'CastShadow': False, 'ReceiveShadow': True, 'Edits': '', 'PaintData': ''})
place_on_map('Undergrowth', main['x'], main['z'], main['y'], size=(main['size'] * SCALE, main['size'] * SCALE, 200))
add_custom('Plants', 'ForestGrass', 'Terrain3D::TerrainGrass', {
    'Density': 95, 'BladeHeight': 9, 'BladeWidth': 1.6, 'BaseColor': '20;34;14', 'TipColor': '74;104;44', 'LeafTranslucency': 0.6, 'Seed': 2, 'GroundLayer': '2',
    'MaxSlope': 60, 'ClearedObjects': cleared_objects, 'ClearedMargin': -4, 'WindStrength': 0.5, 'WindSpeed': 1.6, 'BendingObject': 'Car', 'FadeDistance': 1000, 'ThinningLength': 500})
place_on_map('ForestGrass', main['x'], main['z'], main['y'], size=(main['size'] * SCALE, main['size'] * SCALE, 200))
place_on_map('Grass', main['x'], main['z'], main['y'], size=(main['size'] * SCALE, main['size'] * SCALE, 200))
outer = map_data['outer']
place_on_map('FarForest', outer['x'], outer['z'], outer['y'], size=(outer['size'] * SCALE, outer['size'] * SCALE, 200))

# ---------------------------------------------------------------- buildings
box = [physics(friction=0.3)]
for kind in ('farm', 'town', 'court', 'cottage', 'inn', 'workshop', 'kura', 'shed'):
    add_model('Village', 'House' + kind.capitalize(), 'house-%s.glb' % kind, behaviors=box)
for kind, x, z, width, depth, yaw, ground in map_data['lots']:
    place_on_map('House' + kind.capitalize(), x, ground, z, yaw)
add_model('Village', 'Shop', 'shop.glb', behaviors=box)
kind, x, z, width, depth, yaw, ground = map_data['shop']
place_on_map('Shop', x, ground, z, yaw)
for kind in ('loft', 'granary', 'barn', 'cottage', 'boathouse'):
    add_model('Village', 'Farm' + kind.capitalize(), 'farm-%s.glb' % kind, behaviors=box)
for farm in map_data['farms']:
    place_on_map('Farm' + farm['kind'].capitalize(), farm['x'], farm['level'], farm['z'], farm['yaw'])
for region in json.load(open(os.path.join(HERE, 'data', 'buildings.json'))):
    names = {'shrine': 'Shrine', 'lookout': 'Lookout', 'bus-shelter': 'BusShelter', 'sawmill': 'Sawmill',
             'bridge-upper': 'UpperBridge', 'bridge-lake': 'LakeBridge'}
    if region['name'] in names:
        name = names[region['name']]
        add_model('Landmarks', name, region['name'] + '.glb', behaviors=[])
        place_on_map(name, region['r']['x'], region['o']['originY'], region['r']['z'], region['r']['yaw'])
add_model('Roadside', 'UtilityPole', 'utility-pole.glb', behaviors=[])
for x, y, z, yaw, _ in map_data['poles']:
    place_on_map('UtilityPole', x, y, z, yaw)
add_model('Roadside', 'Wires', 'wires.glb', shadow=False)
place_on_map('Wires', *map_data['poles'][0][:3])
add_model('Roadside', 'ChevronSign', 'chevron-sign.glb')
for x, y, z, yaw in map_data['chevrons']:
    place_on_map('ChevronSign', x, y - 0.6, z, yaw)

# ---------------------------------------------------------------- water and dirt on the camera
add_custom('Weather', 'CameraDrops', 'CameraDrops3D::CameraDrops', {
    'WaterAmount': 0, 'DropSize': 2.2, 'DropLifespan': 2.6, 'Refraction': 0.6, 'DirtAmount': 0, 'DirtSize': 2.2, 'DirtLifespan': 5, 'DirtColor': '82;60;40', 'Wind': 0})
place('CameraDrops', 0, 0, 0, size=(100, 100, 100))
