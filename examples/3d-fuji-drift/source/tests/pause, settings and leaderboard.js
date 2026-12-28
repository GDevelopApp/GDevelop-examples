// The pause stops the car, the settings are applied, and a new best lap can be sent when the track has a leaderboard.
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
for (let row = 0; row < 4; row++) await press('Down');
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

const pause = harness.getRuntimeObject('PauseDialog');
const runtimeScene = car.getRuntimeScene();
const variables = runtimeScene.getVariables();
// Nothing is really sent to the leaderboards during the tests.
const sentScores = [];
const originalFetch = window.fetch;
window.fetch = async (url, options) => {
  const leaderboard = String(url).match(/\/leaderboard\/([^/?]+)\/entry/);
  if (!leaderboard || !options || options.method !== 'POST') return new Response('', { status: 404 });
  sentScores.push({ leaderboardId: leaderboard[1], ...JSON.parse(options.body) });
  return new Response(JSON.stringify({ id: 'test-entry-' + sentScores.length }), { status: 200 });
};
// The best lap of the track is older than this week: 140 s. The best one of the week is 150.5 s.
variables.get('BestLap').setNumber(140);
variables.get('BestLapOfWeek').setNumber(150.5);
variables.get('IsNewBestLapOfWeek').setBoolean(true);
if (pause.IsOpen()) await press('Escape');
await press('Escape');
harness.assert(pause.IsOpen(), 'The pause dialog is opened again');
await harness.takeScreenshot('pause with a new best lap');
await press('Down');
await press('Down');
await press('Return');
await harness.stepFrames(5);
const dialog = harness.getRuntimeObject('BestTimeDialog');
harness.assert(!!dialog, 'The best lap of the week can be sent to the leaderboards of the track');
harness.assert(Math.abs(dialog.Score() - 150.5) < 0.001, 'It is sent in seconds');
await harness.takeScreenshot('best lap');

const allTimeLeaderboardId = dialog.LeaderboardId();
gdjs.evtTools.leaderboards.savePlayerScore(runtimeScene, allTimeLeaderboardId, dialog.Score(), 'Somebody');
await harness.stepUntil(() => sentScores.length >= 2, { maxFrames: 120 });
await harness.stepFrames(60);
window.fetch = originalFetch;
harness.assert(sentScores.length === 2, `The lap is sent once to each leaderboard (${sentScores.length} scores sent)`);
harness.assert(sentScores[0].leaderboardId === allTimeLeaderboardId, 'It is sent to the all-time leaderboard');
harness.assert(!!sentScores[1] && sentScores[1].leaderboardId !== allTimeLeaderboardId, 'It is also sent to the leaderboard of the week');
harness.assert(sentScores.every(({ score }) => Math.abs(score - 150.5) < 0.001), 'Both receive the same time');
