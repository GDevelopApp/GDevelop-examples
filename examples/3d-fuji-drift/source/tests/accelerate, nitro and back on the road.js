// The car accelerates, goes faster with the nitro, slows down off the road, and comes back on the road.
harness.setTimeoutMs(100000);
await harness.goToScene('North Shore');
const speed = () => harness.getSceneVariable('Speed').value;
await harness.stepFrames(60);
harness.assert(speed() < 5, 'The car waits at the start');

// The wheels of the model are placed for a car whose origin is on the ground.
const waitingCar = harness.getRuntimeObject('Car');
const heightAboveRoad =
  waitingCar.getZ() - harness.getRuntimeObject('Road').PointZ(harness.getSceneVariable('RoadDistance').value);
harness.assert(Math.abs(heightAboveRoad) < 3, `The wheels are on the road (${heightAboveRoad.toFixed(1)} px above)`);
harness.setKeyPressed('Up', true);
await harness.stepFrames(200);
const speedBefore = speed();
harness.assert(speedBefore > 70, `More than 70 km/h in 3 seconds (${Math.round(speedBefore)})`);
harness.setKeyPressed('LShift', true);
// Before the first bend: without the nitro, the car only gains 13 km/h.
await harness.stepFrames(40);
harness.assert(speed() > speedBefore + 15, `Faster with the nitro (${Math.round(speed())})`);
harness.assert(harness.getSceneVariable('Nitro').value < 1.6, 'The nitro is used');
await harness.takeScreenshot('nitro');
harness.setKeyPressed('LShift', false);
harness.setKeyPressed('Up', false);

const car = harness.getRuntimeObject('Car');
harness.setObjectPosition(car.id, car.getX(), car.getY() - 700, car.getZ() + 60);
await harness.stepFrames(90);
harness.assert(harness.getSceneVariable('RoadSide').value > 300, 'The car is off the road');
harness.setKeyPressed('r', true);
await harness.stepFrames(3);
harness.setKeyPressed('r', false);
await harness.stepFrames(30);
harness.assert(harness.getSceneVariable('RoadSide').value < 30, 'R puts the car back on the road');
harness.assert(speed() < 15, 'The car is stopped');
