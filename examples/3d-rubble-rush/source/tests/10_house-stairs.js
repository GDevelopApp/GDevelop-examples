// The player walks into the Family House by its front door, then climbs its wood stairs to the upper floor.
await harness.goToScene('City');
harness.setRandomSeed(4);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(30);
const scene = harness.getCurrentRuntimeScene();
const player = scene.getObjects('Player')[0];
const world = scene.__destructionWorld;
const house = world.buildings.find((b) => b.name === 'Family House');
// Building meters to scene units (the house's corner is at 1500, 760).
const at = (x, y) => ({ x: 1500 + x * 44, y: 760 + y * 44 });
/** Walk to a point: aim at it, hold W until close enough (or out of time). */
const walkTo = async (x, y, label) => {
  const target = at(x, y);
  for (let k = 0; k < 40; k++) {
    const dx = target.x - player.getCenterXInScene(), dy = target.y - player.getCenterYInScene();
    const distance = Math.hypot(dx, dy);
    if (distance < 30) return true;
    await harness.lookTowardWithMouseDelta('Player', { x: target.x, y: target.y, z: player.getZ() + 70 }, { fromCamera: '', toleranceDegrees: 3 });
    // The player stops over about 30 units: walk in short bursts near the target.
    harness.setKeyPressed('w', true);
    await harness.stepFrames(Math.max(1, Math.min(10, Math.round((distance - 25) / 7))));
    harness.setKeyPressed('w', false);
    await harness.stepFrames(4);
  }
  console.log('could not reach ' + label + ': at ' + player.getCenterXInScene().toFixed(0) + ',' + player.getCenterYInScene().toFixed(0) + ',' + player.getZ().toFixed(0));
  return false;
};
player.setX(at(3.83, -5).x - 25); player.setY(at(3.83, -5).y - 25);
await harness.stepFrames(20);
const z0 = player.getZ();
const path = [[3.83, -1.2, 'the porch'], [3.83, 1.6, 'the hall'], [6.7, 3.5, 'the foot of the stairs'], [6.7, 7.45, 'the landing'],
  [8.38, 7.45, 'the second flight'], [8.38, 3.4, 'the upper floor'], [6.4, 3.8, 'the bedroom door'], [4.2, 3.8, 'the bedroom']];
const reached = [];
for (const [x, y, label] of path) {
  reached.push(await walkTo(x, y, label));
  if (label === 'the landing') harness.assert(player.getZ() - z0 > 50, 'the landing is half way up (' + (player.getZ() - z0).toFixed(0) + ')');
}
await harness.lookTowardWithMouseDelta('Player', { x: at(1, 1).x, y: at(1, 1).y, z: player.getZ() + 60 }, { fromCamera: '', toleranceDegrees: 3 });
await harness.takeScreenshot('upstairs');
harness.assert(reached.every(Boolean), 'the player reaches every point of the path');
harness.assert(player.getZ() - z0 > 2.9 * 44, 'the player is on the upper floor (' + ((player.getZ() - z0) / 44).toFixed(2) + ' m up)');
harness.assert(house.standing > house.massInit * 0.99, 'walking does not break the house');
