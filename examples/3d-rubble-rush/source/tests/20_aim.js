// Aiming: the distance next to the crosshair follows what it points at, and a rocket fired at the sky after one fired at the hotel flies toward the sky, not toward the hotel.
await harness.goToScene('City');
harness.setRandomSeed(1);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const player = harness.getObjects('Player')[0];
harness.setObjectPosition(player.id, 935, -150);
await harness.stepFrames(10);
const scene = harness.getCurrentRuntimeScene();
const aimText = () => scene.getObjects('AimText')[0].getText();
const direction = (rocket) => ['DirectionX', 'DirectionY', 'DirectionZ'].map((n) => rocket.getVariables().get(n).getAsNumber());
const fireAndGetRocket = async () => {
  const rocketsBefore = new Set(scene.getObjects('Rocket'));
  harness.setMouseButtonPressed(true); await harness.stepFrames(2);
  harness.setMouseButtonPressed(false); await harness.stepFrames(1);
  return scene.getObjects('Rocket').find((r) => !rocketsBefore.has(r));
};

// At the hotel, about 9 m away.
await harness.lookTowardWithMouseDelta('Player', { x: 935, y: -560, z: 150 }, { fromCamera: '', toleranceDegrees: 1 });
await harness.stepFrames(10);
const distance = harness.getSceneVariable('AimDistance').value;
harness.assert(distance > 300 && distance < 500 && /^\d+ m$/.test(aimText()),
  'the crosshair shows the distance to the hotel (' + aimText() + ')');
const atHotel = await fireAndGetRocket();
harness.assert(!!atHotel && direction(atHotel)[1] < -0.9, 'the rocket flies toward the hotel (' + direction(atHotel).map((v) => v.toFixed(2)) + ')');
await harness.stepFrames(45);

// Up in the sky: nothing is hit.
await harness.lookTowardWithMouseDelta('Player', { x: 2000, y: -150, z: 3000 }, { fromCamera: '', toleranceDegrees: 1 });
await harness.stepFrames(10);
harness.assert(harness.getSceneVariable('AimDistance').value === -1 && aimText() === '',
  'no distance is shown when the crosshair points at the sky');
const atSky = await fireAndGetRocket();
const [dx, dy, dz] = direction(atSky);
harness.assert(!!atSky && dz > 0.8 && dx > 0.3 && Math.abs(dy) < 0.1,
  'the next rocket flies toward the sky, along the crosshair (' + [dx, dy, dz].map((v) => v.toFixed(2)) + ')');
const startZ = atSky.getCenterZInScene();
await harness.stepFrames(20);
harness.assert(atSky.getCenterZInScene() > startZ + 300, 'and keeps climbing (from ' + Math.round(startZ) + ' to ' + Math.round(atSky.getCenterZInScene()) + ')');
