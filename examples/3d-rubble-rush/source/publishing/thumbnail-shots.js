// Not a test: renders the shots of the thumbnail (`python3 source/run_tests.py source/publishing/thumbnail-shots.js`).
// Charges along the ground floor of the Brick Flats, the player steps back, and the collapse is shot every few frames.
harness.setMaxScreenshots(20);
await harness.goToScene('City');
harness.setRandomSeed(3);
harness.setGameResolutionSize(1280, 720);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const player = harness.getObjects('Player')[0];
harness.setObjectPosition(player.id, -860, -200);
await harness.stepFrames(10);
harness.setKeyPressed('Num3', true); await harness.stepFrames(2); harness.setKeyPressed('Num3', false); await harness.stepFrames(2);
for (const x of [-1100, -980, -860, -740, -620]) {
  await harness.lookTowardWithMouseDelta('Player', { x, y: -561, z: 40 }, { fromCamera: '', toleranceDegrees: 1 });
  harness.setMouseButtonPressed(true); await harness.stepFrames(2); harness.setMouseButtonPressed(false); await harness.stepFrames(8);
}
harness.setObjectPosition(player.id, -700, -40);
await harness.stepFrames(5);
await harness.lookTowardWithMouseDelta('Player', { x: -900, y: -561, z: 300 }, { fromCamera: '', toleranceDegrees: 1 });
await harness.stepFrames(5);
const hidden = { width: 1920, hideLayers: ['HUD', 'Crosshair Layer', 'MobileControls', 'Overlay'] };
harness.setKeyPressed('f', true); await harness.stepFrames(2); harness.setKeyPressed('f', false);
harness.setKeyPressed('Num1', true); await harness.stepFrames(2); harness.setKeyPressed('Num1', false);
await harness.stepFrames(40);
await harness.lookTowardWithMouseDelta('Player', { x: -820, y: -561, z: 520 }, { fromCamera: '', toleranceDegrees: 1 });
harness.setMouseButtonPressed(true); await harness.stepFrames(2); harness.setMouseButtonPressed(false);
await harness.lookTowardWithMouseDelta('Player', { x: -930, y: -561, z: 330 }, { fromCamera: '', toleranceDegrees: 1 });
let frame = 0;
for (const target of [90, 150, 210, 250, 280, 310, 340, 370, 400, 440, 480]) {
  await harness.stepFrames(target - frame);
  frame = target;
  await harness.takeScreenshot('after ' + frame + ' frames', hidden);
}
