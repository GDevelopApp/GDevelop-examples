// When the timer reaches 0, the results screen shows the score; its buttons start a new round or go to the title.
await harness.goToScene('City');
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(45);
// Shorten the round to reach its end quickly.
harness.setSceneVariable('RoundDuration', 3);
await harness.lookTowardWithMouseDelta('Player', { x: 700, y: -560, z: 300 }, { fromCamera: '', toleranceDegrees: 1 });
harness.setMouseButtonPressed(true); await harness.stepFrames(2); harness.setMouseButtonPressed(false);
await harness.stepFrames(200);
harness.assert(harness.getSceneVariable('State').value === 'over', 'the round ends when the timer reaches 0');
harness.assert(harness.getSceneVariable('Score').value > 0, 'the rocket fired during the round scored');
const scene = harness.getCurrentRuntimeScene();
const title = scene.getObjects('TitleText')[0];
const body = scene.getObjects('BodyText')[0];
harness.assert(title.getText() === "TIME'S UP", 'the results screen is shown');
harness.assert(body.getText().indexOf('SCORE') === 0, 'the results show the score');
await harness.takeScreenshot('results');
await harness.stepFrames(65);
// "Play again" (the left button of the results).
const playAgain = scene.getObjects('PlayAgainButton')[0];
harness.setMousePosition(playAgain.getCenterXInScene(), playAgain.getCenterYInScene(), 'Overlay');
await harness.stepFrames(2);
harness.setMouseButtonPressed(true); await harness.stepFrames(2);
harness.setMouseButtonPressed(false); await harness.stepFrames(10);
harness.assert(harness.getSceneName() === 'City' && harness.getCurrentRuntimeScene() !== scene, '"Play again" restarts the scene');
harness.assert(harness.getSceneVariable('State').value === 'playing', 'a new round starts');
harness.assert(harness.getSceneVariable('Score').value === 0, 'the score is reset');
