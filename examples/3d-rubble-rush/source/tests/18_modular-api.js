// The parts of the extensions the game is made of: Building objects, sidewalks drawn by the Destructible behavior, boxes it makes breakable, a car wrecked by a blast (Wreckable behavior, replaced in events), F2 shows the performance stats, F3 changes the quality preset.
await harness.goToScene('City');
harness.setRandomSeed(3);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(30);
const scene = harness.getCurrentRuntimeScene();
const world = scene.__destructionWorld;
const engine = gdjs.__destruction;

// Building objects: one destructible building per instance, named by its property.
const names = world.buildings.filter((b) => b.isBuilding).map((b) => b.name).sort();
harness.assert(names.length === 8 && names.includes('Grand Hotel') && names.includes('Family House'),
  'the 8 buildings come from Building instances (' + names.join(', ') + ')');
const hotel = scene.getObjects('GrandHotel')[0];
harness.assert(hotel && hotel.__building && hotel.__building.getBuilding() === world.buildings.find((b) => b.name === 'Grand Hotel'),
  'the Grand Hotel instance holds its building');

// Sidewalks: drawn by the engine (the objects are hidden), and debris land on them.
const sidewalks = scene.getObjects('Sidewalk');
harness.assert(sidewalks.length === 12 && sidewalks.every((o) => o.isHidden()), 'the 12 sidewalks are drawn by the engine (' + sidewalks.length + ')');
harness.assert(world.groundAt(1000, -500) === 8 && world.groundAt(0, 0) === 0, 'debris land on the sidewalks, not on the road');

// Boxes made breakable by the Destructible behavior: hidden, replaced by pieces of their material, which a
// rocket breaks without counting them as buildings.
const boxStructure = (name) => {
  const box = scene.getObjects(name)[0];
  return box && box.isHidden() && box.getBehavior('Destructible').__building;
};
const wall = boxStructure('BrickWall');
harness.assert(!!wall && wall.pieces.size >= 20 && !wall.isBuilding && [...wall.pieces][0].material.name.startsWith('brickWall'),
  'the brick wall is made of brick parts (' + (wall && wall.pieces.size) + ')');
harness.assert(!!boxStructure('ConcreteBarrier') && !!boxStructure('WoodCrate'), 'the barriers and the crates too');
harness.assert(names.length === 8 && harness.getSceneVariable('BuildingsDown').value === 0, 'they are not buildings');
const wallMass = wall.standing;
const wallBox = scene.getObjects('BrickWall')[0];
world.explode([wallBox.getCenterXInScene(), wallBox.getCenterYInScene() - 30, wallBox.getZ() + 40], 68, 1);
await harness.stepFrames(60);
harness.assert(wall.standing < wallMass * 0.8, 'a rocket blast breaks the wall (' + Math.round((1 - wall.standing / wallMass) * 100) + '% of it)');
harness.assert(world.getBuildingsCount() === 8 && world.buildingsDown === 0, 'and no building counts as demolished');
await harness.takeScreenshot('broken-wall', {});

// A blast next to a car wrecks it: the events replace it by a burning wreck and score it.
const distanceTo = (o, x, y) => Math.hypot(o.getCenterXInScene() - x, o.getCenterYInScene() - y);
const taxi = scene.getObjects('CarTaxi').sort((a, b) => distanceTo(a, -820, 250) - distanceTo(b, -820, 250))[0];
harness.assert(!!taxi, 'the taxi is parked at the corner');
const carsBefore = scene.getObjects('CarTaxi').length;
world.explode([taxi.getCenterXInScene(), taxi.getCenterYInScene() + 30, taxi.getCenterZInScene()], 68, 1);
await harness.stepFrames(40);
harness.assert(scene.getObjects('CarTaxi').length === carsBefore - 1, 'the wrecked taxi is removed');
harness.assert(scene.getObjects('CarWreck').length >= 1, 'a wreck replaces it');
harness.assert(harness.getSceneVariable('CarsWrecked').value === 1, 'the wreck is counted');
harness.assert(harness.getSceneVariable('Score').value >= 750, 'and scored (' + Math.round(harness.getSceneVariable('Score').value) + ')');

// F2: the performance stats.
harness.setKeyPressed('F2', true); await harness.stepFrames(2); harness.setKeyPressed('F2', false); await harness.stepFrames(5);
const debugText = scene.getObjects('DebugText')[0];
harness.assert(!debugText.isHidden() && /fps .* draw calls .* triangles/.test(debugText.getText()),
  'F2 shows the frame rate and the draw calls (' + debugText.getText().split('\n')[0] + ')');
await harness.takeScreenshot('stats', {});

// F3: the quality presets.
harness.setKeyPressed('F3', true); await harness.stepFrames(2); harness.setKeyPressed('F3', false); await harness.stepFrames(2);
harness.assert(world.settings.maxSections === engine.QUALITY.medium.maxSections, 'F3 sets the medium quality');
harness.setKeyPressed('F3', true); await harness.stepFrames(2); harness.setKeyPressed('F3', false); await harness.stepFrames(2);
harness.assert(world.settings.maxSections === engine.QUALITY.low.maxSections && !world.poolMoving.castShadow,
  'then the low quality, without the shadows of the debris');
harness.assert(/Quality {2}Low/.test(debugText.getText()), 'the stats show the quality');
harness.setKeyPressed('F3', true); await harness.stepFrames(2); harness.setKeyPressed('F3', false); await harness.stepFrames(2);
harness.assert(world.settings.maxSections === engine.QUALITY.high.maxSections, 'then the high quality again');
