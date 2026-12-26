// The menu starts the tracks, and the pause dialog goes back to it.
harness.setTimeoutMs(200000);
const press = async (key) => {
  harness.setKeyPressed(key, true);
  await harness.stepFrames(2);
  harness.setKeyPressed(key, false);
  await harness.stepFrames(8);
};
await harness.goToScene('Menu');
await harness.stepFrames(20);
await harness.takeScreenshot('main menu');
await press('Return');
harness.assert(harness.getRuntimeObject('TrackMenu').IsOpen(), 'The tracks are shown');
await press('Escape');
harness.assert(harness.getRuntimeObject('MainMenu').IsOpen(), 'Escape goes back to the main menu');
await press('Return');
await press('Down');
await harness.stepFrames(40);
harness.assert(harness.getRuntimeObject('TrackTitle').getString() === 'Momiji Pass', 'The second track is selected');
await harness.takeScreenshot('tracks');
await press('Return');
const isStarted = await harness.stepUntil(() => harness.getSceneName() === 'Momiji Pass', { maxFrames: 900 });
harness.assert(isStarted, 'Momiji Pass starts');
await harness.stepFrames(60);
await harness.takeScreenshot('Momiji Pass');
await press('Escape');
const pause = harness.getRuntimeObject('PauseDialog');
harness.assert(pause.IsOpen(), 'Escape opens the pause dialog');
await press('Up');
await press('Return');
const isBack = await harness.stepUntil(() => harness.getSceneName() === 'Menu', { maxFrames: 600 });
harness.assert(isBack, 'The pause dialog goes back to the menu');
await harness.stepFrames(20);
await press('Return');
await harness.stepFrames(10);
harness.assert(
  harness.getRuntimeObject('TrackTitle').getString() === 'Momiji Pass',
  'The menu remembers the last track'
);
await press('Up');
await press('Return');
harness.assert(
  await harness.stepUntil(() => harness.getSceneName() === 'North Shore', { maxFrames: 900 }),
  'North Shore starts'
);
await harness.goToScene('Menu');
await harness.stepFrames(20);
await press('Return');
while (harness.getRuntimeObject('TrackTitle').getString() !== 'Neon Bay') await press('Down');
await harness.stepFrames(40);
await harness.takeScreenshot('Neon Bay in the menu');
await press('Return');
harness.assert(
  await harness.stepUntil(() => harness.getSceneName() === 'Neon Bay', { maxFrames: 900 }),
  'Neon Bay starts'
);
