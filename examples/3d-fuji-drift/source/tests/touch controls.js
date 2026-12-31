// The pedal, the joystick and the nitro button drive the car on a phone.
harness.setTimeoutMs(100000);
gdjs.evtTools.systemInfo.hasTouchScreen = () => true;
await harness.goToScene('North Shore');
await harness.stepFrames(30);
const center = (name) => {
  const object = harness.getRuntimeObject(name);
  return [object.getCenterXInScene(), object.getCenterYInScene()];
};
const speed = () => harness.getSceneVariable('Speed').value;
const car = harness.getRuntimeObject('Car');
harness.touchStart(1, ...center('AcceleratePedal'), 'TouchControls');
await harness.stepFrames(150);
harness.assert(speed() > 50, `The pedal accelerates (${Math.round(speed())} km/h)`);
const angleBefore = car.getAngle();
const joystick = harness.getRuntimeObject('Joystick');
harness.assert(joystick.isHidden(), 'The joystick is hidden until the left of the screen is touched');
const [x, y] = [320, 380];
harness.touchStart(2, x, y, 'TouchControls');
await harness.stepFrames(2);
harness.assert(
  !joystick.isHidden() && Math.hypot(joystick.getX() - x, joystick.getY() - y) < 2,
  'The joystick appears under the thumb'
);
harness.touchMove(2, x + 60, y, 'TouchControls');
await harness.stepFrames(25);
await harness.takeScreenshot('touch controls');
const turn = gdjs.evtTools.common.angleDifference(car.getAngle(), angleBefore);
harness.assert(turn > 3, `The joystick turns the car to the right (${Math.round(turn)}°)`);
harness.touchEnd(2);
await harness.stepFrames(3);
harness.assert(joystick.isHidden(), 'The joystick is hidden again when released');
harness.touchStart(3, ...center('NitroButton'), 'TouchControls');
await harness.stepFrames(30);
harness.assert(harness.getSceneVariable('Nitro').value < 1.8, 'The nitro button uses the nitro');
