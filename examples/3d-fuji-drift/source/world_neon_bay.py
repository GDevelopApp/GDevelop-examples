# The landscape of Neon Bay: a city by the sea, at night in the rain. Run by build.py.

go_to(NEON_BAY)
data = neon_data['main']
CENTER_X, CENTER_Y = neon_data['center']


def wet_ground(reflection=1, rain=1):
    return {'name': 'WetGround', 'type': 'WetGround3D::WetGround', 'Wetness': 1, 'Reflection': reflection, 'RainAmount': rain, 'LightCount': 12}


add_custom('Landscape', 'Terrain', 'Terrain3D::Terrain3D', terrain_content(**{
    'Layer1Color': '150;152;166', 'Layer1Texture': resource('ground-pavement.webp'), 'Layer2Color': '120;136;128',
    'Layer2Texture': resource('ground-grass.webp'), 'Layer3Color': '90;90;100', 'Layer3Texture': resource('ground-gravel.webp'),
    'Layer4Color': '90;90;100', 'TextureSize': 160, 'CliffAngle': 60, 'Resolution': str(data['resolution']), 'SculptData': data['data'],
    'CastShadow': False}), [physics(friction=0.8), wet_ground(0.8)])
place('Terrain', 0, 0, data['z'], size=(data['size'], data['size'], data['depth']))
add_custom('Landscape', 'Sea', 'Water3D::Water3D', {
    'Style': 'Default', 'Color': '20;30;58', 'DeepColor': '8;12;30', 'CrestColor': '60;70;120', 'Opacity': '185', 'WaveHeight': 0, 'Foam': 0, 'FoamWidth': 0})
place('Sea', CENTER_X - 60000, CENTER_Y - 60000, -20, size=(120000, 120000, 20))
add_custom('Landscape', 'Road', 'Road3D::Road', {
    'Points': neon_data['road'], 'IsLoop': True, 'FollowGround': False, 'SegmentLength': 40, 'RoadWidth': 236, 'EdgeSoftness': 4, 'EdgeDrop': 3,
    'TrackOffset': 17, 'RutDepth': 0, 'TrackVisibility': 0, 'Texture': resource('road-city.webp'), 'NormalMap': resource('road-pass-normal.webp'),
    'TextureSize': 236, 'ImageLayout': 'Across', 'Color': '236;240;255', 'PavedSections': '0-%d' % (neon_data['length'] + 200),
    'PavedTexture': resource('road-city.webp'), 'PavedColor': '236;240;255', 'Wetness': 1, 'Puddles': 0.5}, [physics(friction=1.2), wet_ground()])
place('Road', 0, 0, 0, size=(1000, 1000, 100))
add_custom('Landscape', 'Guardrail', 'Road3D::RoadBarrier', {
    'RoadObject': 'Road', 'Sections': neon_data['rails'], 'SideOffset': 126, 'PostHeight': 15, 'RailHeight': 7,
    'PostSpacing': 60, 'Texture': resource('guardrail.webp'), 'Color': '190;196;215', 'CastShadow': False}, [physics(friction=0.1)])
place('Guardrail', 0, 0, 0, size=(1000, 1000, 100))

add_custom('Landscape', 'WoodenFence', 'Road3D::RoadBarrier', {
    'RoadObject': 'Road', 'Sections': neon_data['fences'], 'SideOffset': 152, 'PostHeight': 14, 'RailHeight': 5,
    'PostSpacing': 50, 'Texture': '', 'Color': '92;58;40', 'CastShadow': False}, [physics(friction=0.1)])
place('WoodenFence', 0, 0, 0, size=(1000, 1000, 100))

# ---------------------------------------------------------------- the city. Its lights are reflected by the ground.
reflected = lambda **options: {
    'name': 'ReflectedLights', 'type': 'WetGround3D::ReflectedLights', 'Color': '255;200;120', 'Intensity': 1, 'Width': 20, 'Height': 40, 'Glow': 0, 'Lights': '', **options}
add_model('City', 'City', 'neon-city.glb', scale=METER, behaviors=[reflected(Lights=neon_data['lights'])], material='KeepOriginal', shadow=False)
place('City', CENTER_X, CENTER_Y, 0)
add_model('City', 'Skyline', 'neon-skyline.glb', scale=METER, material='KeepOriginal', shadow=False)
place('Skyline', CENTER_X, CENTER_Y, 0)
wheel_x, wheel_y, wheel_z = neon_data['wheel']
add_model('City', 'FerrisWheel', 'ferris-wheel.glb', scale=METER, material='KeepOriginal', shadow=False)
place('FerrisWheel', wheel_x, wheel_y, wheel_z)
place('FerrisWheel', wheel_x, wheel_y, -wheel_z)  # The one seen in the water.
add_model('City', 'FerrisWheelStand', 'ferris-wheel-stand.glb', scale=METER, behaviors=[
    reflected(Color='190;90;255', Width=900, Height=1000, Intensity=0.5, Lights='0;0;620;d060ff;0.5;900;900;0')], material='KeepOriginal', shadow=False)
place('FerrisWheelStand', wheel_x, wheel_y, 20)
add_model('City', 'HologramKoi', 'hologram-koi.glb', scale=METER, material='KeepOriginal', shadow=False)
current.objects[-1]['content']['animations'] = [{'loop': True, 'name': 'Swim', 'source': 'Swim'}]
add_model('Car', 'CarLights', 'car-lights.glb', scale=METER, behaviors=[
    reflected(Lights='150;0;16;fff0d2;0.9;34;8;110\n330;0;24;fff0d2;0.9;24;6;190\n-46;-13;6;ff1808;1.1;7;5;34\n-46;13;6;ff1808;1.1;7;5;34')], material='KeepOriginal', shadow=False)
place('CarLights', 0, 0, 0)

# ---------------------------------------------------------------- plants, painted on the ground
night_plants = [
    # name, model, far model, size, density, tint, draw distance, distance of the far model, wind
    ('Blossoms', 'cherry', 'cherry-far', 80, 1.1, '255;205;205', 9000, 800, 1.2),
    ('NightCedars', 'cedar', 'cedar-far', 90, 0.6, '150;170;170', 12000, 500, 0.8),
    ('NightBushes', 'bushes', '', 90, 2.5, '170;190;190', 2600, 0, 1.2),
]
for name, model, far_model, size, density, tint, distance, far_distance, wind in night_plants:
    add_custom('Plants', name, 'Terrain3D::ScatteredModels', {
        'Model': resource(model + '.glb', 'model3D'), 'ModelUpAxis': 'Y', 'ModelAnchor': 'ModelOrigin', 'ScaleFactor': SCALE * size / 100, 'Size': 0,
        'MinScale': 0.7, 'MaxScale': 1.2, 'RandomRotation': True, 'RandomTint': tint, 'Density': density, 'Seed': 2 + len(name), 'Coverage': 'Painted',
        'GroundLayer': '0', 'MaxSlope': 60, 'ClearedObjects': 'Road', 'ClearedMargin': 40, 'MinGroundZ': 0, 'MaxGroundZ': 100000, 'TrunkCollisions': False,
        'TrunkDiameter': 16, 'DrawDistance': distance, 'FadeLength': 600, 'ThinningLength': round(distance * 0.4), 'FarModel': resource(far_model + '.glb', 'model3D') if far_model else '', 'FarModelDistance': far_distance,
        'WindStrength': wind, 'LeafTranslucency': 0, 'CastShadow': False, 'ReceiveShadow': False, 'Edits': '', 'PaintData': neon_data['scatter'][name]})
    place(name, 0, 0, 0, size=(data['size'], data['size'], 200))

# ---------------------------------------------------------------- the rain
add_custom('Weather', 'Rain', 'Rain3D::Rain', {
    'Amount': 1, 'Color': '176;190;225', 'OpacityRatio': 0.3, 'DropLength': 30, 'DropWidth': 0.42, 'FallSpeed': 900, 'WindSpeed': 130, 'WindAngle': 40,
    'CameraInfluence': 0.35, 'Radius': 620, 'DropCount': 5200})
place('Rain', 0, 0, 0, size=(100, 100, 100))
add_custom('Weather', 'CameraDrops', 'CameraDrops3D::CameraDrops', {
    'WaterAmount': 9, 'DropSize': 2.6, 'DropLifespan': 3.2, 'Refraction': 0.6, 'DirtAmount': 0, 'DirtSize': 2.4, 'DirtLifespan': 6, 'DirtColor': '74;56;40', 'Wind': 0})
place('CameraDrops', 0, 0, 0, size=(100, 100, 100))
