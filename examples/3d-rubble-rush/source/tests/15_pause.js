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
