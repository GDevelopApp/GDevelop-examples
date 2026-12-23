// The pedal, the joystick and the nitro button drive the car on a phone.
harness.setTimeoutMs(100000);
await harness.goToScene('Race');
harness.getCurrentRuntimeScene().getLayer('TouchControls').show(true);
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
const [x, y] = center('Joystick');
harness.touchStart(2, x, y, 'TouchControls');
await harness.stepFrames(2);
harness.touchMove(2, x + 60, y, 'TouchControls');
await harness.stepFrames(25);
await harness.takeScreenshot('touch controls');
const turn = gdjs.evtTools.common.angleDifference(car.getAngle(), angleBefore);
harness.assert(turn > 3, `The joystick turns the car to the right (${Math.round(turn)}°)`);
harness.touchEnd(2);
harness.touchStart(3, ...center('NitroButton'), 'TouchControls');
await harness.stepFrames(30);
harness.assert(harness.getSceneVariable('Nitro').value < 1.8, 'The nitro button uses the nitro');
