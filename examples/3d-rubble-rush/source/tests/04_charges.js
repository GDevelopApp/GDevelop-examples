// Charges (key 3) stick to the walls and go off together on F: five charges along the ground floor bring a side of the Brick Flats down.
await harness.goToScene('City');
harness.setRandomSeed(3);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const world = harness.getCurrentRuntimeScene().__destructionWorld;
const flats = world.buildings.find((b) => b.name === 'Brick Flats');
const player = harness.getObjects('Player')[0];
harness.setObjectPosition(player.id, -860, -200);
await harness.stepFrames(10);
harness.setKeyPressed('Num3', true); await harness.stepFrames(2); harness.setKeyPressed('Num3', false); await harness.stepFrames(2);
harness.assert(harness.getSceneVariable('Weapon').value === 3, 'key 3 selects the charges');
for (const x of [-1100, -980, -860, -740, -620, -800]) {
  await harness.lookTowardWithMouseDelta('Player', { x, y: -561, z: 40 }, { fromCamera: '', toleranceDegrees: 1 });
  harness.setMouseButtonPressed(true); await harness.stepFrames(2); harness.setMouseButtonPressed(false); await harness.stepFrames(8);
}
harness.assert(harness.getSceneVariable("ChargesCount").value === 5, 'at most 5 charges can be planted (' + harness.getSceneVariable("ChargesCount").value + ')');
harness.assert(flats.standing === flats.massInit, 'planting does not damage the building');
await harness.takeScreenshot('planted');
harness.setKeyPressed('f', true); await harness.stepFrames(2); harness.setKeyPressed('f', false);
await harness.stepFrames(30);
await harness.takeScreenshot('detonation');
await harness.stepFrames(300);
harness.assert(harness.getObjects("Charge").length === 0, 'every charge went off');
const lost = 1 - flats.standing / flats.massInit;
console.log('brick flats standing', flats.standing.toFixed(0) + '/' + flats.massInit.toFixed(0), 't, down', flats.down, 'score', Math.round(harness.getSceneVariable("Score").value));
harness.assert(lost > 0.25, 'the floors above the blasts collapse (' + (lost * 100).toFixed(0) + '% of the mass down)');
harness.lookAt({ from: { x: -300, y: 300, z: 700 }, to: { x: -860, y: -800, z: 100 } });
await harness.takeScreenshot('rubble', { hideLayers: ['Gun Layer', 'HUD', 'Crosshair Layer'] });
