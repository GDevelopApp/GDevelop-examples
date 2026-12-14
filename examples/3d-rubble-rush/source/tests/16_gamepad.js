// Gamepad controls: A on the title screen plays, the left stick walks, the right stick aims, RT fires (held for the
// cutter), LB and RB change the weapon, LT detonates the charges, Start pauses. The browser's gamepad is replaced by a
// fake one with the standard layout.
const BUTTONS = { A: 0, B: 1, LB: 4, RB: 5, LT: 6, RT: 7, Start: 9 };
const pad = {
  id: 'Test gamepad (STANDARD GAMEPAD)', index: 0, connected: true, mapping: 'standard', timestamp: 0,
  axes: [0, 0, 0, 0],
  buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })),
};
Object.defineProperty(navigator, 'getGamepads', { value: () => [pad], configurable: true });
const setButton = (name, pressed) => {
  const button = pad.buttons[BUTTONS[name]];
  button.pressed = button.touched = pressed;
  button.value = pressed ? 1 : 0;
  pad.timestamp++;
};
const press = async (name) => {
  setButton(name, true); await harness.stepFrames(2);
  setButton(name, false); await harness.stepFrames(3);
};
const setStick = (index, x, y) => { pad.axes[index] = x; pad.axes[index + 1] = y; pad.timestamp++; };

// The title screen: A presses the focused "Play" button.
await harness.stepFrames(30);
harness.assert(harness.getSceneName() === 'Title', 'the game starts on the title screen');
await press('A');
await harness.stepFrames(30);
harness.assert(harness.getSceneName() === 'City', 'A on the title screen starts the round (scene: ' + harness.getSceneName() + ')');
harness.assert(harness.getGlobalVariable('ControlKind').value === 'Gamepad', 'a gamepad button chooses the gamepad controls');
const scene = harness.getCurrentRuntimeScene();
const world = scene.__destructionWorld;
harness.assert(!scene.getLayer('MobileControls').isVisible(), 'the touch controls are hidden');
harness.assert(scene.getObjects('KeyBadge').every((o) => o.isHidden()), 'the keyboard badges are hidden');
harness.assert(harness.getObjects("Rocket").length === 0, 'pressing A to play does not fire');

// The left stick walks forward, and the camera follows the player.
const player = scene.getObjects('Player')[0];
const startX = player.getCenterXInScene(), startY = player.getCenterYInScene();
setStick(0, 0, -1);
await harness.stepFrames(40);
const camera = harness.getCameraState('');
const eyesGap = Math.hypot(camera.x - player.getCenterXInScene(), camera.y - player.getCenterYInScene());
setStick(0, 0, 0);
await harness.stepFrames(10);
const walked = Math.hypot(player.getCenterXInScene() - startX, player.getCenterYInScene() - startY);
harness.assert(walked > 100, 'the left stick walks (' + Math.round(walked) + ' px)');
harness.assert(eyesGap < 5, 'the camera follows the player (' + eyesGap.toFixed(1) + ' px away)');

// The right stick turns the camera.
const angle = player.getAngle();
setStick(2, 1, 0);
await harness.stepFrames(20);
setStick(2, 0, 0);
await harness.stepFrames(10);
const turned = Math.abs(gdjs.evtTools.common.angleDifference(player.getAngle(), angle));
harness.assert(turned > 20, 'the right stick turns the camera (' + turned.toFixed(1) + ' degrees)');
harness.assert(harness.getObjects("Rocket").length === 0, 'moving and aiming do not fire');

// RT fires a rocket.
await press('RT');
harness.assert(harness.getObjects("Rocket").length === 1, 'RT fires a rocket (' + harness.getObjects("Rocket").length + ')');
await harness.takeScreenshot('a rocket fired with the gamepad');

// RB: the cutter, cutting while RT is held.
await press('RB');
harness.assert(harness.getSceneVariable('Weapon').value === 2, 'RB chooses the next weapon, the cutter');
setButton('RT', true); await harness.stepFrames(10);
harness.assert(harness.getSceneVariable("CutterOn").value, 'holding RT cuts');
setButton('RT', false); await harness.stepFrames(3);
harness.assert(!harness.getSceneVariable("CutterOn").value, 'releasing RT stops the cutter');

// RB again: the charges. RT plants one (where a wall is in reach), LT detonates them.
await press('RB');
harness.assert(harness.getSceneVariable('Weapon').value === 3, 'RB chooses the charges');
await press('RT');
const planted = harness.getObjects('Charge').length;
const message = harness.getSceneVariable('Message').value;
harness.assert(planted === 1 || /TOO FAR/.test(message), 'RT plants a charge, or says the wall is out of reach (' + planted + ' planted, "' + message + '")');
if (planted) {
  await press('LT');
  await harness.stepFrames(20);
  harness.assert(harness.getObjects('Charge').length === 0, 'LT detonates the charges');
}

// LB goes back: the cutter, then the rocket; and from the rocket to the cannon.
await press('LB');
harness.assert(harness.getSceneVariable('Weapon').value === 2, 'LB chooses the previous weapon');
await press('LB'); await press('LB');
harness.assert(harness.getSceneVariable('Weapon').value === 4, 'LB goes round from the rocket to the cannon');

// Start opens the pause dialog and stops the round; Start again resumes it.
const dialog = scene.getObjects('PauseDialog')[0];
await press('Start');
harness.assert(!dialog.isHidden() && scene.getTimeManager().getTimeScale() === 0, 'Start pauses the round');
const rocketsBefore = harness.getObjects("Rocket").length;
await press('RT');
harness.assert(harness.getObjects("Rocket").length === rocketsBefore, 'RT does not fire while paused');
await harness.takeScreenshot('paused with the gamepad');
await press('Start');
harness.assert(dialog.isHidden() && scene.getTimeManager().getTimeScale() === 1, 'Start again resumes the round');
