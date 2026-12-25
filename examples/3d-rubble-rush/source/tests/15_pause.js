// The pause dialog: leaving the pointer lock (Escape) or the pause button opens it and stops the round;
// "Resume" goes back to it, "Main menu" to the title screen.
await harness.goToScene('City');
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(30);
const scene = harness.getCurrentRuntimeScene();
const dialog = scene.getObjects('PauseDialog')[0];
harness.assert(dialog.isHidden() && document.pointerLockElement, 'the round runs with the pointer locked');
// Escape leaves the pointer lock (the browser does it before the game sees the key).
document.exitPointerLock();
await harness.stepFrames(3);
harness.assert(!dialog.isHidden(), 'leaving the pointer lock opens the pause dialog');
harness.assert(scene.getTimeManager().getTimeScale() === 0, 'the game is paused');
const timeLeft = harness.getSceneVariable('TimeLeft').value;
await harness.stepFrames(30);
harness.assert(harness.getSceneVariable('TimeLeft').value === timeLeft, 'the timer stops');
await harness.takeScreenshot('paused');
// Escape again: "Resume".
harness.setKeyPressed('Escape', true); await harness.stepFrames(2);
harness.setKeyPressed('Escape', false); await harness.stepFrames(3);
harness.assert(dialog.isHidden() && scene.getTimeManager().getTimeScale() === 1, 'Escape resumes the round');
harness.assert(!!document.pointerLockElement, 'the pointer is locked again');
await harness.stepFrames(10);
harness.assert(harness.getSceneVariable('TimeLeft').value < timeLeft, 'the timer runs again');
// The browser can refuse to lock the pointer again (Chrome does, just after Escape left the lock): the player
// still walks with the keys, and the camera must follow.
document.exitPointerLock();
await harness.stepFrames(3);
harness.assert(!dialog.isHidden(), 'leaving the pointer lock again opens the pause dialog');
const canvas = harness.getRuntimeGame().getRenderer().getCanvas();
const requestPointerLock = canvas.requestPointerLock;
canvas.requestPointerLock = () => {};
harness.setKeyPressed('Escape', true); await harness.stepFrames(2);
harness.setKeyPressed('Escape', false); await harness.stepFrames(3);
harness.assert(dialog.isHidden() && !document.pointerLockElement, 'the round resumes without the pointer lock');
const player = scene.getObjects('Player')[0];
const startX = player.getCenterXInScene(), startY = player.getCenterYInScene();
harness.setKeyPressed('w', true); await harness.stepFrames(40); harness.setKeyPressed('w', false);
await harness.stepFrames(2);
const camera = harness.getCameraState('');
const walked = Math.hypot(player.getCenterXInScene() - startX, player.getCenterYInScene() - startY);
const eyesGap = Math.hypot(camera.x - player.getCenterXInScene(), camera.y - player.getCenterYInScene());
harness.assert(walked > 100 && eyesGap < 5, 'the camera follows the player walking without the pointer lock (walked ' +
  Math.round(walked) + ' px, camera ' + eyesGap.toFixed(1) + ' px away)');
canvas.requestPointerLock = requestPointerLock;
// The pause button of the HUD (here with a finger).
const button = scene.getObjects('PauseButton')[0];
harness.touchStart(1, button.getCenterXInScene(), button.getCenterYInScene(), 'HUD'); await harness.stepFrames(2);
harness.touchEnd(1); await harness.stepFrames(3);
harness.assert(!dialog.isHidden(), 'the pause button opens the dialog');
// Down twice: "Main menu".
for (const key of ['Down', 'Down', 'Return']) {
  harness.setKeyPressed(key, true); await harness.stepFrames(2);
  harness.setKeyPressed(key, false); await harness.stepFrames(3);
}
await harness.stepFrames(5);
harness.assert(harness.getSceneName() === 'Title', '"Main menu" goes to the title screen (scene: ' + harness.getSceneName() + ')');
