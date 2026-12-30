// Each lap is sent to the two leaderboards of the track, once the player is logged in. The laps are followed by the analytics.
harness.setTimeoutMs(300000);
await harness.goToScene('North Shore');
await harness.stepFrames(30);
const car = harness.getRuntimeObject('Car');
const road = harness.getRuntimeObject('Road');
const runtimeScene = car.getRuntimeScene();
const { playerAuthentication } = gdjs;
const getVariable = (name) => harness.getSceneVariable(name).value;

// Nothing is really sent during the tests.
const sentScores = [];
let isConnected = true;
const originalFetch = window.fetch;
window.fetch = async (url, options) => {
  const leaderboard = String(url).match(/\/leaderboard\/([^/?]+)\/entry\?playerId=([^&]+)/);
  if (!leaderboard || !options || options.method !== 'POST') return new Response('', { status: 404 });
  if (!isConnected) return new Response('', { status: 500 });
  sentScores.push({ leaderboardId: leaderboard[1], playerId: leaderboard[2], score: JSON.parse(options.body).score });
  return new Response(JSON.stringify({ id: 'test-entry-' + sentScores.length }), { status: 200 });
};
const putCarAt = async (part) => {
  const distance = road.Length() * part;
  car.setPosition(road.PointX(distance), road.PointY(distance));
  car.setZ(road.PointZ(distance) + 18);
  await harness.stepFrames(3);
};
const finishLap = async (seconds) => {
  for (const part of [0.05, 0.27, 0.51, 0.77, 0.97]) await putCarAt(part);
  runtimeScene.getTimeManager().getTimer('Lap').updateTime(seconds * 1000 - runtimeScene.getTimeManager().getTimer('Lap').getTime());
  await putCarAt(0.02);
  await harness.stepFrames(40);
};
const getToastsCount = () => harness.getRuntimeObject('Notifications').ShownToastCount();

playerAuthentication.logout(runtimeScene);
await finishLap(131);
harness.assert(getVariable('LapsCount') === 1, 'The lap is counted');
harness.assert(sentScores.length === 0, 'Nothing is sent when the player is not logged in');
harness.assert(Math.abs(getVariable('LapToSend') - 131) < 0.2, 'The lap is kept to be sent later');
harness.assert(getToastsCount() === 1, 'The player is told that they can log in');
await harness.takeScreenshot('not logged in');

playerAuthentication.login({ runtimeScene, userId: 'test-player', username: 'TestPlayer', userToken: 'test-token' });
await harness.stepFrames(60);
harness.assert(sentScores.length === 2, `The lap is sent to both leaderboards after the login (${sentScores.length} scores sent)`);
harness.assert(new Set(sentScores.map(({ leaderboardId }) => leaderboardId)).size === 2, 'The two leaderboards are different');
harness.assert(sentScores.every(({ score, playerId }) => Math.abs(score - 131) < 0.2 && playerId === 'test-player'), 'With the time and the account of the player');
harness.assert(getVariable('LapToSend') === 0, 'It is not sent again');
await harness.takeScreenshot('lap sent');

isConnected = false;
await finishLap(140);
harness.assert(sentScores.length === 2 && Math.abs(getVariable('LapToSend') - 140) < 0.2, 'A lap is kept when it could not be sent');
isConnected = true;
await finishLap(150);
harness.assert(sentScores.length === 4 && Math.abs(sentScores[3].score - 140) < 0.2, 'The best of the waiting laps is sent after the next one');
await finishLap(20);
harness.assert(sentScores.length === 4, 'Impossible laps are not sent');
await finishLap(145);
harness.assert(sentScores.length === 6 && Math.abs(sentScores[5].score - 145) < 0.2, 'Each lap is sent on its own');
harness.assert(!harness.getRuntimeObject('PauseDialog').IsOpen(), 'The player can keep driving');
playerAuthentication.logout(runtimeScene);
window.fetch = originalFetch;

const journey = runtimeScene.getGame().getPlayerAnalytics().getPlayerJourneySummary();
const steps = journey.steps.map(({ name }) => name);
harness.assert(['North Shore', 'North Shore 25%', 'North Shore 50%', 'North Shore 75%'].every((name) => steps.includes(name)), `The analytics know how much of the track was done (${steps.join(', ')})`);
harness.assert(journey.steps[journey.lastStepIndex].name === 'North Shore' && journey.lastStepOutcome === 'completed', 'The track is completed');
const laps = (journey.events || []).find(({ name }) => name === 'North Shore lap');
harness.assert(!!laps && laps.count === 5 && Math.abs(laps.lastValue - 145) < 0.2, `The analytics count the laps, with their time (${JSON.stringify(laps)})`);
