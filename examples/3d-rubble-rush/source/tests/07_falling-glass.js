// The cutter and rockets hit the glass of a collapsing tower: panes break out of falling sections without breaking the engine.
await harness.goToScene('City');
harness.setRandomSeed(11);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(50);
const world = harness.getCurrentRuntimeScene().__destructionWorld;
const problems = [];
const check = (label) => {
  for (const group of world.groups) {
    if (!group.members.length) problems.push(label + ': empty falling section');
    for (const p of group.members) {
      if (!p.pool) problems.push(label + ': a piece of a falling section is not drawn');
      if (p.group !== group) problems.push(label + ': a piece is in a falling section it does not belong to');
    }
  }
  for (const p of world.bodies) if (!p.pool) problems.push(label + ': a moving piece is not drawn');
  for (const pool of world.pools) {
    const matrices = pool.mesh.instanceMatrix.array;
    for (let i = 0; i < pool.count * 16; i++) if (!Number.isFinite(matrices[i])) { problems.push(label + ': NaN in the drawn pieces'); break; }
  }
};
const player = harness.getObjects('Player')[0];
harness.setObjectPosition(player.id, 860, 200);
await harness.stepFrames(5);
harness.setKeyPressed('Num3', true); await harness.stepFrames(2); harness.setKeyPressed('Num3', false); await harness.stepFrames(2);
for (const x of [600, 720, 840, 960, 1080]) {
  await harness.lookTowardWithMouseDelta('Player', { x, y: 561, z: 40 }, { fromCamera: '', toleranceDegrees: 1 });
  harness.setMouseButtonPressed(true); await harness.stepFrames(2); harness.setMouseButtonPressed(false); await harness.stepFrames(4);
}
harness.setKeyPressed('f', true); await harness.stepFrames(2); harness.setKeyPressed('f', false);
await harness.stepFrames(20);
// The cutter sweeps the falling glass.
harness.setKeyPressed('Num2', true); await harness.stepFrames(2); harness.setKeyPressed('Num2', false); await harness.stepFrames(2);
harness.setMouseButtonPressed(true);
let maxGroups = 0;
for (let k = 0; k < 120; k++) {
  await harness.lookTowardWithMouseDelta('Player', { x: 600 + ((k * 37) % 480), y: 561, z: 60 + ((k * 53) % 700) }, { fromCamera: '', toleranceDegrees: 2 });
  await harness.stepFrames(1);
  maxGroups = Math.max(maxGroups, world.groups.size);
  check('cutter ' + k);
}
harness.setMouseButtonPressed(false);
// Rockets through the falling debris.
harness.setKeyPressed('Num1', true); await harness.stepFrames(2); harness.setKeyPressed('Num1', false); await harness.stepFrames(2);
for (let k = 0; k < 5; k++) {
  await harness.lookTowardWithMouseDelta('Player', { x: 650 + k * 80, y: 561, z: 200 + k * 60 }, { fromCamera: '', toleranceDegrees: 2 });
  harness.setMouseButtonPressed(true); await harness.stepFrames(1); harness.setMouseButtonPressed(false);
  for (let f = 0; f < 25; f++) { await harness.stepFrames(1); check('rocket ' + k); }
}
await harness.stepFrames(120);
check('end');
harness.assert(maxGroups > 0, 'sections of the tower were falling while cut (' + maxGroups + ' at most)');
harness.assert(problems.length === 0, 'every falling and moving piece stays consistent' + (problems.length ? ': ' + problems.slice(0, 3).join(' | ') : ''));
