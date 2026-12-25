// The collapse of the tallest tower stays within the frame budget: logic time per frame and draw calls are bounded.
await harness.goToScene('City');
harness.setRandomSeed(7);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const world = harness.getCurrentRuntimeScene().__destructionWorld;
const renderInfo = harness.getCurrentRuntimeScene().getGame().getRenderer().getThreeRenderer().info.render;
await harness.takeScreenshot('before');
// The screenshot drew the frame: read what it cost the renderer.
const callsBefore = renderInfo.calls;
harness.startProfiling();
// Demolish the Glass Tower, the tallest building, from its two street sides.
const player = harness.getObjects('Player')[0];
harness.setObjectPosition(player.id, 860, 200);
await harness.stepFrames(5);
harness.setKeyPressed('Num3', true); await harness.stepFrames(2); harness.setKeyPressed('Num3', false); await harness.stepFrames(2);
for (const x of [600, 720, 840, 960, 1080]) {
  await harness.lookTowardWithMouseDelta('Player', { x, y: 561, z: 40 }, { fromCamera: '', toleranceDegrees: 1 });
  harness.setMouseButtonPressed(true); await harness.stepFrames(2); harness.setMouseButtonPressed(false); await harness.stepFrames(4);
}
harness.setKeyPressed('f', true); await harness.stepFrames(2); harness.setKeyPressed('f', false);
await harness.stepFrames(240);
const profile = harness.stopProfiling();
await harness.takeScreenshot('tower-collapse');
const tower = world.buildings.find((b) => b.name === 'Glass Tower');
console.log('tower standing', tower.standing.toFixed(0) + '/' + tower.massInit.toFixed(0), 'down', tower.down, 'moving', world.getMovingPieces(), 'debris', world.flying.length + world.resting.size,
  'avg', profile.avgStepTimeMs, 'max', profile.maxStepTimeMs, 'drawCalls before', callsBefore, 'during', renderInfo.calls, 'triangles', renderInfo.triangles);
harness.assert(tower.standing < tower.massInit * 0.9, 'the Glass Tower is collapsing (' + (100 - tower.standing / tower.massInit * 100).toFixed(0) + '% down)');
harness.assert(profile.avgStepTimeMs < 12, 'average frame under 12 ms during the collapse (' + profile.avgStepTimeMs + ' ms)');
harness.assert(callsBefore < 300, 'the standing city is drawn in few draw calls (' + callsBefore + ')');
harness.assert(renderInfo.calls < 700, 'draw calls stay bounded during the collapse (' + renderInfo.calls + ')');
