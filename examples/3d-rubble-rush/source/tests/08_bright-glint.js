// A glint brighter than the half-float render target can hold (a shiny shard in the sun) stays a glint: no black frame.
await harness.goToScene('City');
harness.setRandomSeed(5);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(30);
const runtimeScene = harness.getCurrentRuntimeScene();
const world = runtimeScene.__destructionWorld;
const gl = runtimeScene.getGame().getRenderer().getThreeRenderer().getContext();
const pixel = new Uint8Array(4);
// The logic steps do not draw: draw the frame, then count the black points of a 7x5 grid.
const blackPoints = () => {
  runtimeScene.render();
  const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
  let black = 0;
  for (let i = 1; i <= 7; i++) for (let j = 1; j <= 5; j++) {
    gl.readPixels(Math.floor((w * i) / 8), Math.floor((h * j) / 6), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    if (pixel[0] + pixel[1] + pixel[2] < 30) black++;
  }
  return black;
};
const player = harness.getObjects('Player')[0];
harness.setObjectPosition(player.id, -1000, -1235);
await harness.stepFrames(5);
await harness.lookTowardWithMouseDelta('Player', { x: -1161, y: -1260, z: 300 }, { fromCamera: '', toleranceDegrees: 1 });
await harness.stepFrames(1);
const blackBefore = blackPoints();
// A molten drop (all its faces glow) far beyond the half-float range.
const mill = world.buildings.find((b) => b.name === 'Old Mill');
const material = Array.from(mill.pieces)[0].mat;
world.addParticle({ c: [-1100, -1250, 290], h: [3, 3, 3], q: [0, 0, 0, 1], u: [0, 0, 0], mat: material, faces: 0, col: null, heat: 1e6 }, [0, 0, 0], [0, 0, 0]);
world.poolFly.flush();
const blackWithGlint = blackPoints();
await harness.takeScreenshot('glint');
harness.assert(blackBefore === 0, 'the view has no black area (' + blackBefore + '/35 black points)');
harness.assert(blackWithGlint === 0, 'the overbright glint does not black out the view (' + blackWithGlint + '/35 black points)');
