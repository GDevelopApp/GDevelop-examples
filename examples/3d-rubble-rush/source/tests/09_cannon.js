// The cannon (key 4) punches round holes through a wall: the wall is split around the hole, which can be seen through.
await harness.goToScene('City');
harness.setRandomSeed(4);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const world = harness.getCurrentRuntimeScene().__destructionWorld;
const mill = world.buildings.find((b) => b.name === 'Old Mill');
const player = harness.getObjects('Player')[0];
// The Old Mill's east wall is at x = -1161.
harness.setObjectPosition(player.id, -900, -1235);
await harness.stepFrames(10);
harness.setKeyPressed('Num4', true); await harness.stepFrames(2); harness.setKeyPressed('Num4', false); await harness.stepFrames(2);
harness.assert(harness.getSceneVariable('Weapon').value === 4, 'key 4 selects the cannon');
const piecesBefore = mill.pieces.size;
// Where the player looks, as computed by the events.
const cameraRay = () => {
  const v = (name) => harness.getSceneVariable(name).value;
  return { x: v('EyeX'), y: v('EyeY'), z: v('EyeZ'), dx: v('AimX'), dy: v('AimY'), dz: v('AimZ') };
};
const targets = [{ x: -1161, y: -1305, z: 330 }, { x: -1161, y: -1305, z: 200 }];
const throughHoles = [];
for (const target of targets) {
  await harness.lookTowardWithMouseDelta('Player', target, { fromCamera: '', toleranceDegrees: 0.3 });
  const r = cameraRay();
  const before = world.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, 3000, false);
  const standingBefore = mill.standing;
  harness.setMouseButtonPressed(true); await harness.stepFrames(1); harness.setMouseButtonPressed(false);
  await harness.stepFrames(40);
  const after = world.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, 3000, false);
  const deeper = !after || after.t > before.t + 0.3 * 44;
  throughHoles.push(deeper);
  console.log('shot: wall at ' + before.t.toFixed(0) + ', now ' + (after ? after.t.toFixed(0) + ' (' + after.kind + ')' : 'nothing') +
    ', removed ' + (standingBefore - mill.standing).toFixed(2) + ' t');
  // The hole, and what the pier no longer carries above it.
  harness.assert(standingBefore - mill.standing < 4, 'one shot removes a hole, not the wall (' + (standingBefore - mill.standing).toFixed(2) + ' t)');
  await harness.stepFrames(12);
}
await harness.takeScreenshot('holes');
harness.assert(throughHoles.every(Boolean), 'the crosshair now sees through each hole');
harness.assert(mill.pieces.size > piecesBefore, 'the wall is split around the holes (' + piecesBefore + ' -> ' + mill.pieces.size + ' pieces)');
harness.assert(harness.getSceneVariable("Score").value > 0, 'the holes score (' + Math.round(harness.getSceneVariable("Score").value) + ')');
