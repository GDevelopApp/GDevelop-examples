// The pause stops the car, the settings are applied, and the player can log in or see the rankings.
harness.setTimeoutMs(100000);
const press = async (key) => {
  harness.setKeyPressed(key, true);
  await harness.stepFrames(2);
  harness.setKeyPressed(key, false);
  await harness.stepFrames(6);
};
await harness.goToScene('North Shore');
await harness.stepFrames(30);
const car = harness.getRuntimeObject('Car');
harness.setKeyPressed('Up', true);
await harness.stepFrames(90);
harness.setKeyPressed('Up', false);
await press('Escape');
const x = car.getX();
await harness.stepFrames(30);
harness.assert(harness.getRuntimeObject('PauseDialog').IsOpen(), 'The pause dialog is open');
harness.assert(Math.abs(car.getX() - x) < 0.01, 'The car does not move during the pause');

const settings = harness.getRuntimeObject('SettingsDialog');
for (let row = 0; row < 5; row++) await press('Down');
await press('Return');
harness.assert(settings.IsOpen(), 'The settings are opened from the pause dialog');
await harness.takeScreenshot('settings');
harness.assert(!harness.getSceneVariable('IsFast').value, 'The graphics are beautiful on a computer');
settings.SetChoice('Graphics', 'Fast');
await harness.stepFrames(5);
harness.assert(harness.getSceneVariable('IsFast').value, 'The graphics can be faster');
settings.SetChoice('Graphics', 'Automatic');
await press('Escape');
harness.assert(!settings.IsOpen(), 'Escape closes the settings');

await press('Escape');
await press('Escape');
await harness.takeScreenshot('pause');
