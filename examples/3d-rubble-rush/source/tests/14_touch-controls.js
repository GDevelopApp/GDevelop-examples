// Touch controls on a phone: the left thumb moves with a floating joystick, the right one aims by dragging and fires
// with a tap or with the fire button (held for the cutter). The HUD follows the edges of the wider screen.
await harness.goToScene('City');
harness.setRandomSeed(5);
harness.setGameResolutionSize(1560, 720);
await harness.stepFrames(50);
const scene = harness.getCurrentRuntimeScene();
const world = scene.__rubbleWorld;
const center = (name, layer) => {
  const o = scene.getObjects(name)[0];
  return { x: o.getCenterXInScene(), y: o.getCenterYInScene(), o };
};
// A quick tap on the right of the screen fires a rocket.
harness.touchStart(1, 1100, 300, 'MobileControls'); await harness.stepFrames(2);
harness.touchEnd(1); await harness.stepFrames(2);
harness.assert(harness.getGlobalVariable('ControlKind').value === 'Touch', 'a finger chooses the touch controls');
harness.assert(scene.getLayer('MobileControls').isVisible(), 'the touch controls are shown');
harness.assert(world.rockets.length === 1, 'a quick tap fires a rocket (' + world.rockets.length + ')');
await harness.stepFrames(30);
// Layout: the fire and pause buttons follow the right edge, the weapons stay at the center.
const fire = center('FireButton');
harness.assert(Math.abs(fire.o.getX() + fire.o.getWidth() - (1560 - 24)) < 4, 'the fire button is at the right edge (' + Math.round(fire.o.getX() + fire.o.getWidth()) + ')');
const pause = scene.getObjects('PauseButton')[0];
harness.assert(Math.abs(pause.getX() + pause.getWidth() - (1560 - 24)) < 4 && pause.getY() < 40, 'the pause button is at the top right');
const slots = scene.getObjects('SlotPanel');
const slotsCenter = (Math.min(...slots.map((s) => s.getX())) + Math.max(...slots.map((s) => s.getX() + s.getWidth()))) / 2;
harness.assert(Math.abs(slotsCenter - 780) < 2, 'the weapon bar is centered (' + slotsCenter + ')');
// The left thumb walks forward.
const player = scene.getObjects('Player')[0];
const startX = player.getX(), startY = player.getY();
harness.touchStart(2, 200, 560, 'MobileControls'); await harness.stepFrames(2);
harness.touchMove(2, 200, 480, 'MobileControls'); await harness.stepFrames(5);
harness.assert(!scene.getObjects('MovementJoystick')[0].isHidden(), 'the joystick shows under the thumb');
await harness.takeScreenshot('touch controls on a phone');
await harness.stepFrames(35);
harness.touchEnd(2); await harness.stepFrames(2);
const walked = Math.hypot(player.getX() - startX, player.getY() - startY);
harness.assert(walked > 100, 'the joystick walks (' + Math.round(walked) + ' px)');
harness.assert(scene.getObjects('MovementJoystick')[0].isHidden(), 'the joystick hides when the thumb leaves');
// The right thumb aims: a drag turns the camera, without firing.
const angle = player.getAngle();
const rocketsBefore = world.rockets.length;
harness.touchStart(3, 1100, 300, 'MobileControls'); await harness.stepFrames(1);
for (let k = 1; k <= 10; k++) {
  harness.touchMove(3, 1100 + k * 15, 300, 'MobileControls'); await harness.stepFrames(1);
}
harness.touchEnd(3); await harness.stepFrames(2);
const turned = Math.abs(gdjs.evtTools.common.angleDifference(player.getAngle(), angle));
harness.assert(turned > 5, 'a drag turns the camera (' + turned.toFixed(1) + ' degrees)');
harness.assert(world.rockets.length === rocketsBefore, 'a drag does not fire');
// A tap on a weapon of the bar chooses it.
const cutterSlot = slots.find((s) => s.getVariables().get('Slot').getAsNumber() === 2);
harness.touchStart(4, cutterSlot.getCenterXInScene(), cutterSlot.getCenterYInScene(), 'HUD'); await harness.stepFrames(2);
harness.touchEnd(4); await harness.stepFrames(2);
harness.assert(harness.getSceneVariable('Weapon').value === 2, 'a tap on the cutter chooses it');
harness.assert(scene.getObjects('FireIcon')[0].getAnimationName() === 'Cutter', 'the fire button shows the cutter');
// Holding the fire button keeps the cutter on.
harness.touchStart(5, fire.x, fire.y, 'MobileControls'); await harness.stepFrames(10);
harness.assert(world.cutterActive, 'the cutter cuts while the fire button is held');
harness.touchEnd(5); await harness.stepFrames(2);
harness.assert(!world.cutterActive, 'the cutter stops when the button is released');
