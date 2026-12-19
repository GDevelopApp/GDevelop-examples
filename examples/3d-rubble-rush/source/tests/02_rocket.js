// A rocket fired at the hotel carves a hole in its facade and scores; a volley opens the ground floor, which is not enough to bring the building down.
await harness.goToScene('City');
harness.setRandomSeed(1);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const scene = harness.getCurrentRuntimeScene();
const world = scene.__destructionWorld;
const hotel = world.buildings.find((b) => b.name === 'Grand Hotel');
const player = harness.getObjects('Player')[0];
// Stand on the sidewalk in front of the hotel, with a clear line of fire.
harness.setObjectPosition(player.id, 935, -150);
await harness.stepFrames(10);
const fire = async (target) => {
  await harness.lookTowardWithMouseDelta('Player', target, { fromCamera: '', toleranceDegrees: 1 });
  harness.setMouseButtonPressed(true); await harness.stepFrames(2);
  harness.setMouseButtonPressed(false); await harness.stepFrames(45);
};
const piecesBefore = hotel.pieces.size;
await fire({ x: 935, y: -560, z: 150 });
const tons = hotel.massInit - hotel.standing;
harness.assert(world.piecesDetached >= 5, 'one rocket breaks pieces off the hotel (' + world.piecesDetached + ')');
harness.assert(tons > 2 && tons < 200, 'one rocket brings down a few tons, not the building (' + tons.toFixed(1) + ' t)');
harness.assert(hotel.pieces.size > piecesBefore - 200, 'the hole is local (' + (piecesBefore - hotel.pieces.size) + ' pieces fewer)');
harness.assert(harness.getSceneVariable('Score').value > 0, 'the rocket scores points (' + Math.round(harness.getSceneVariable('Score').value) + ')');
await harness.takeScreenshot('one-rocket');
for (const x of [700, 1170, 620, 820, 1050, 1250]) await fire({ x, y: -560, z: 70 });
await harness.stepFrames(120);
const lost = 1 - hotel.standing / hotel.massInit;
console.log('hotel standing', hotel.standing.toFixed(0) + '/' + hotel.massInit.toFixed(0), 't, score', Math.round(harness.getSceneVariable("Score").value));
// The front of the ground floor is about 2.7% of the hotel. What falls with it depends on the exact random
// sequence of the fractures, which any change to the game shifts: only the facade itself is checked.
harness.assert(lost > 0.02, 'the volley tears the ground floor facade down (' + (lost * 100).toFixed(1) + '% of the mass)');
harness.assert(!hotel.down, 'the inner columns still carry the floors above');
await harness.takeScreenshot('ground-floor-open');
