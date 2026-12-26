// Steering with the hand brake makes the car drift, and counter-steering stops the drift.
harness.setTimeoutMs(100000);
await harness.goToScene('North Shore');
// Before a wide bend to the left.
const car = harness.getRuntimeObject('Car');
const road = harness.getRuntimeObject('Road');
harness.setObjectPosition(car.id, road.PointX(61000), road.PointY(61000), road.PointZ(61000) + 20);
car.setAngle(road.PointAngle(61000));
await harness.stepFrames(30);
harness.setKeyPressed('Up', true);
await harness.stepFrames(190);
harness.setKeyPressed('Left', true);
harness.setKeyPressed('Space', true);
await harness.stepFrames(20);
harness.setKeyPressed('Space', false);
const angle = () => Math.abs(car.getBehavior('DriftHandling').DriftAngle());
let largestAngle = 0;
for (let frame = 0; frame < 60; frame++) {
  await harness.stepFrames(1);
  largestAngle = Math.max(largestAngle, angle());
}
await harness.takeScreenshot('drift');
harness.assert(largestAngle > 15 && largestAngle < 60, `The car drifts without spinning (${Math.round(largestAngle)}°)`);
harness.assert(harness.getSceneVariable('DriftPoints').value > 0, 'The drift gives points');
harness.setKeyPressed('Left', false);
harness.setKeyPressed('Right', true);
await harness.stepFrames(40);
harness.setKeyPressed('Right', false);
await harness.stepFrames(90);
harness.assert(angle() < 15, `The car is stable again (${Math.round(angle())}°)`);
