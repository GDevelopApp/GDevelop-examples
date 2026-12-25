// The cutter beam (key 2) cuts a thin, glowing slit where it is dragged; a wall section cut free falls.
await harness.goToScene('City');
harness.setRandomSeed(3);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const world = harness.getCurrentRuntimeScene().__destructionWorld;
const mill = world.buildings.find((b) => b.name === 'Old Mill');
const player = harness.getObjects('Player')[0];
// The Old Mill's east wall is at x = -1161.
harness.setObjectPosition(player.id, -1000, -1235);
await harness.stepFrames(10);
harness.setKeyPressed('Num2', true); await harness.stepFrames(2); harness.setKeyPressed('Num2', false); await harness.stepFrames(2);
harness.assert(harness.getSceneVariable('Weapon').value === 2, 'key 2 selects the cutter');
const piecesBefore = mill.pieces.size;
// A brick pier of the first floor, between two windows.
await harness.lookTowardWithMouseDelta('Player', { x: -1161, y: -1305, z: 370 }, { fromCamera: '', toleranceDegrees: 0.5 });
harness.setMouseButtonPressed(true);
for (let k = 0; k <= 30; k++) {
  await harness.lookTowardWithMouseDelta('Player', { x: -1161, y: -1305, z: 370 - k * 5 }, { fromCamera: '', toleranceDegrees: 0.3 });
  await harness.stepFrames(3);
}
const hot = Array.from(mill.pieces).filter((p) => p.heat > 0.2).length;
harness.assert(harness.getSceneVariable("CutterOn").value, 'the beam is on while the button is held');
harness.assert(hot > 0, 'the cut faces glow (' + hot + ' hot pieces)');
await harness.takeScreenshot('cutting');
const removed = mill.massInit - mill.standing;
harness.assert(mill.pieces.size > piecesBefore, 'the cut splits the wall instead of removing it (' + piecesBefore + ' -> ' + mill.pieces.size + ' pieces)');
harness.assert(removed < 0.6, 'the slit removes little material (' + removed.toFixed(3) + ' t)');
for (let k = 0; k <= 30; k++) {
  await harness.lookTowardWithMouseDelta('Player', { x: -1161, y: -1340 + k * 2.5, z: 300 }, { fromCamera: '', toleranceDegrees: 0.3 });
  await harness.stepFrames(3);
}
harness.setMouseButtonPressed(false);
await harness.stepFrames(2);
harness.assert(!harness.getSceneVariable("CutterOn").value, 'the beam stops when the button is released');
harness.assert(harness.getSceneVariable("Score").value > 0, 'cutting scores (' + Math.round(harness.getSceneVariable("Score").value) + ')');
