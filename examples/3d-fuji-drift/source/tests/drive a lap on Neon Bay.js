// The same automatic driver on Neon Bay, where the rain stops in the tunnel.
harness.setTimeoutMs(300000);
await harness.goToScene('Neon Bay');
await harness.stepFrames(30);
const car = harness.getRuntimeObject('Car');
const road = harness.getRuntimeObject('Road');
const angleDifference = gdjs.evtTools.common.angleDifference;
const press = (key, isPressed) => harness.setKeyPressed(key, isPressed);
const drive = () => {
  const distance = harness.getSceneVariable('RoadDistance').value;
  const speed = harness.getSceneVariable('Speed').value;
  const target = distance + 50 + speed * 1.8;
  const direction = gdjs.toDegrees(
    Math.atan2(road.PointY(target) - car.getCenterYInScene(), road.PointX(target) - car.getCenterXInScene())
  );
  const turn = angleDifference(direction, car.getAngle());
  // The speed at which each of the next bends can be taken, and the braking distance.
  let maxSpeed = 160;
  for (let ahead = 0; ahead < 1800; ahead += 90) {
    const bend = Math.abs(angleDifference(road.PointAngle(distance + ahead + 110), road.PointAngle(distance + ahead)));
    const radius = 5.5 / Math.max(gdjs.toRad(bend), 0.001);
    maxSpeed = Math.min(maxSpeed, 3.6 * Math.sqrt(9 * radius + (10 * ahead) / 20));
  }
  press('Left', turn < -1.5);
  press('Right', turn > 1.5);
  press('Up', speed < maxSpeed);
  press('Down', speed > maxSpeed + 6);
};
let framesDriven = 0;
let framesOffRoad = 0;
let leastRain = 1;
let leastPaved = 1;
const isLapDone = await harness.stepUntil(() => harness.getSceneVariable('BestLap').value > 0 && framesDriven > 1200, {
  maxFrames: 14000,
  onFrame: ({ frame }) => {
    framesDriven = frame;
    if (frame % 3 === 0) drive();
    if (harness.getSceneVariable('OffRoad').value) framesOffRoad++;
    if (frame > 5) leastPaved = Math.min(leastPaved, harness.getSceneVariable('Paved').value);
    leastRain = Math.min(leastRain, harness.getSceneVariable('RainAmount').value);
  },
});
await harness.takeScreenshot('end of the lap');
harness.assert(isLapDone, `The lap is done (${Math.round(harness.getSceneVariable('BestLap').value)} s)`);
harness.assert(framesOffRoad < 60, `The car stays on the road (${framesOffRoad} frames off the road)`);
harness.assert(leastPaved === 1, 'There is no dust in the city: the road is paved everywhere');
harness.assert(leastRain === 0, 'The rain stops in the tunnel');
harness.assert(harness.getSceneVariable('RainAmount').value === 1, 'It rains again after the tunnel');
