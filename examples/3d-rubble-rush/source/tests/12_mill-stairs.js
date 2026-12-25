// The player walks into the Old Mill by its open roller door and climbs the stairs to the first floor.
await harness.goToScene('City');
harness.setRandomSeed(4);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(30);
const scene = harness.getCurrentRuntimeScene();
const player = scene.getObjects('Player')[0];
const world = scene.__destructionWorld;
const mill = world.buildings.find((b) => b.name === 'Old Mill');
// Building meters to scene units (the Old Mill's corner is at -1610, -1460).
const at = (x, y) => ({ x: -1610 + x * 44, y: -1460 + y * 44 });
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
    await harness.stepFrames(Math.max(1, Math.min(25, Math.round((distance - 25) / 7))));
    harness.setKeyPressed('w', false);
    await harness.stepFrames(4);
  }
  console.log('could not reach ' + label + ': at ' + player.getCenterXInScene().toFixed(0) + ',' + player.getCenterYInScene().toFixed(0) + ',' + player.getZ().toFixed(0));
  return false;
};
player.setX(at(1.7, 12.5).x - 25); player.setY(at(1.7, 12.5).y - 25);
await harness.stepFrames(20);
const z0 = player.getZ();
const path = [[1.7, 9.0, 'the open roller door'], [1.99, 6.5, 'the foot of the stairs'], [1.99, 1.35, 'the landing'],
  [3.66, 1.35, 'the second flight'], [3.66, 6.4, 'the first floor']];
let ok = true;
for (const [x, y, label] of path) ok = ok && (await walkTo(x, y, label));
await harness.lookTowardWithMouseDelta('Player', { x: at(8, 8).x, y: at(8, 8).y, z: player.getZ() + 60 }, { fromCamera: '', toleranceDegrees: 3 });
await harness.takeScreenshot('first-floor');
harness.assert(ok, 'the player walks in by the open roller door and reaches every point of the stairs');
harness.assert(player.getZ() - z0 > 4.4 * 44, 'the player is on the first floor (' + ((player.getZ() - z0) / 44).toFixed(2) + ' m up)');
harness.assert(mill.standing > mill.massInit * 0.99, 'walking does not break the mill');
