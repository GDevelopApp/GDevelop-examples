// Two cases where the mouse-look of the pointer lock extension failed: iOS Safari gives large negative touch identifiers (the drag on the right did not turn the camera), and embedded players refuse the pointer lock (the pause dialog opened as soon as the mouse button was released).
await harness.goToScene('City');
harness.setRandomSeed(5);
harness.setGameResolutionSize(1560, 720);
await harness.stepFrames(50);
const scene = harness.getCurrentRuntimeScene();
const player = scene.getObjects('Player')[0];
const dialog = scene.getObjects('PauseDialog')[0];
const hint = () => scene.getObjects('HintText')[0].getText();
const rockets = () => scene.getObjects('Rocket').length;

// iOS: touch identifiers are large negative numbers.
const IOS_ID = -1734567890;
harness.touchStart(IOS_ID, 1100, 300, 'MobileControls'); await harness.stepFrames(2);
harness.touchEnd(IOS_ID); await harness.stepFrames(2);
harness.assert(harness.getGlobalVariable('ControlKind').value === 'Touch' && rockets() === 1,
  'a quick tap with a negative touch identifier fires a rocket');
// The left thumb holds the joystick while the right one drags to aim.
harness.touchStart(IOS_ID + 1, 200, 560, 'MobileControls'); await harness.stepFrames(2);
harness.touchMove(IOS_ID + 1, 200, 500, 'MobileControls'); await harness.stepFrames(2);
let angle = player.getAngle();
harness.touchStart(IOS_ID + 2, 1100, 300, 'MobileControls'); await harness.stepFrames(1);
for (let k = 1; k <= 10; k++) {
  harness.touchMove(IOS_ID + 2, 1100 + k * 15, 300, 'MobileControls'); await harness.stepFrames(1);
}
harness.touchEnd(IOS_ID + 2); harness.touchEnd(IOS_ID + 1); await harness.stepFrames(2);
const turned = player.getAngle() - angle;
harness.assert(turned > 5, 'a drag with a negative touch identifier turns the camera, the joystick held (' + turned.toFixed(1) + ' degrees)');

// An embedded player: the browser refuses the pointer lock, as in a sandboxed frame.
const canvas = harness.getRuntimeGame().getRenderer().getCanvas();
const requestPointerLock = canvas.requestPointerLock;
canvas.requestPointerLock = () => Promise.reject(new DOMException('Blocked pointer lock: the frame is sandboxed.', 'SecurityError'));
harness.setKeyPressed('w', true); await harness.stepFrames(2); harness.setKeyPressed('w', false);
harness.setMousePosition(780, 360);
harness.setMouseButtonPressed(true); await harness.stepFrames(3);
harness.setMouseButtonPressed(false); await harness.stepFrames(10);
harness.assert(harness.getGlobalVariable('ControlKind').value === 'Keyboard', 'a key and a click choose the keyboard and mouse');
harness.assert(dialog.isHidden(), 'releasing the mouse button does not open the pause dialog');
harness.assert(/^DRAG {2}to aim/.test(hint()), 'the hint tells to drag to aim (' + hint() + ')');
// The mouse aims while its button is held.
angle = player.getAngle();
const rocketsBefore = rockets();
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
for (let k = 1; k <= 10; k++) {
  harness.setMousePosition(780 + k * 15, 360); await harness.stepFrames(1);
}
harness.setMouseButtonPressed(false); await harness.stepFrames(3);
harness.assert(player.getAngle() - angle > 5, 'a drag with the mouse turns the camera (' + (player.getAngle() - angle).toFixed(1) + ' degrees)');
harness.assert(rockets() === rocketsBefore && dialog.isHidden(), 'without firing or pausing');
// A quick click fires.
harness.setMouseButtonPressed(true); await harness.stepFrames(2);
harness.setMouseButtonPressed(false); await harness.stepFrames(2);
harness.assert(rockets() === rocketsBefore + 1, 'a quick click fires a rocket');
// Escape still pauses.
harness.setKeyPressed('Escape', true); await harness.stepFrames(2);
harness.setKeyPressed('Escape', false); await harness.stepFrames(3);
harness.assert(!dialog.isHidden(), 'Escape opens the pause dialog');

canvas.requestPointerLock = requestPointerLock;
gdjs._MousePointerLockExtension.handler.unavailable = false;
