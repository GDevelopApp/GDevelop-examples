// The player walks into the Office Block lobby and climbs its stairwell, flight after flight, up to the roof.
await harness.goToScene('City');
harness.setRandomSeed(4);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(30);
const scene = harness.getCurrentRuntimeScene();
const player = scene.getObjects('Player')[0];
const world = scene.__destructionWorld;
const office = world.buildings.find((b) => b.name === 'Office Block');
// Building meters to scene units (the Office Block's corner is at 1460, -860).
const at = (x, y) => ({ x: 1460 + x * 44, y: -860 + y * 44 });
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
player.setX(at(4.08, 16).x - 25); player.setY(at(4.08, 16).y - 25);
await harness.stepFrames(20);
const z0 = player.getZ();
let ok = (await walkTo(4.08, 12.0, 'the lobby')) && (await walkTo(1.93, 6.4, 'the stairs'));
// Each level: up the first flight to the landing, across, up the second flight to the floor above.
const heights = [];
for (let level = 0; level < 7 && ok; level++) {
  ok = (await walkTo(1.93, 1.3, 'landing ' + level)) && (await walkTo(3.6, 1.3, 'second flight ' + level)) &&
    (await walkTo(3.6, 6.3, 'floor ' + (level + 1)));
  heights.push(((player.getZ() - z0) / 44).toFixed(1));
  if (ok && level < 6) ok = await walkTo(1.93, 6.3, 'stairs ' + (level + 1));
}
console.log('heights reached (m): ' + heights.join(', '));
await harness.lookTowardWithMouseDelta('Player', { x: 1460 - 800, y: -860 + 600, z: player.getZ() - 100 }, { fromCamera: '', toleranceDegrees: 3 });
await harness.takeScreenshot('roof');
harness.assert(ok, 'the player reaches every flight and landing');
harness.assert(heights.length === 7 && heights.every((h, i) => i === 0 || +h > +heights[i - 1] + 3), 'each flight goes one floor up');
harness.assert(player.getZ() - z0 > 25 * 44, 'the player is on the roof (' + ((player.getZ() - z0) / 44).toFixed(1) + ' m up)');
harness.assert(office.standing > office.massInit * 0.99, 'walking does not break the building');
