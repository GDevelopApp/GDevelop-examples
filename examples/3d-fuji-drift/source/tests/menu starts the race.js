// The menu shows the map, and starts the race with the Enter key.
harness.setTimeoutMs(100000);
await harness.goToScene('Menu');
await harness.stepFrames(20);
await harness.takeScreenshot('menu');
harness.setKeyPressed('Return', true);
await harness.stepFrames(2);
harness.setKeyPressed('Return', false);
const isRaceStarted = await harness.stepUntil(() => harness.getSceneName() === 'Race', { maxFrames: 600 });
harness.assert(isRaceStarted, 'The race starts from the menu');
await harness.stepFrames(60);
await harness.takeScreenshot('race');
harness.setKeyPressed('Escape', true);
const isBackToMenu = await harness.stepUntil(() => harness.getSceneName() === 'Menu', { maxFrames: 600 });
harness.setKeyPressed('Escape', false);
harness.assert(isBackToMenu, 'Escape goes back to the menu');
