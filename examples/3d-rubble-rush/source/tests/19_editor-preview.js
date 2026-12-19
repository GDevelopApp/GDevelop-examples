// The editor path of the Building object, driven by hand: the preview is drawn under the object, picked as it,
// follows its moves without being generated again, and is replaced (not duplicated) when the style changes.
await harness.goToScene('City');
harness.setRandomSeed(3);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(10);
const scene = harness.getCurrentRuntimeScene();
const engine = gdjs.__destruction, B = gdjs.__destructibleBuildings;
const realWorld = scene.__destructionWorld;
const editorWorld = new engine.DestructionWorld(scene);
editorWorld.editorMode = true;

const obj = scene.createObject('GlassTower');
obj.__building.dispose();
obj.setX(-200); obj.setY(-900); obj.setZ(8);
obj.setWidth(10 * 44); obj.setHeight(10 * 44); obj.setDepth(20 * 44);
realWorld.editorMode = true;
const bo = new B.BuildingOfObject(obj);
realWorld.editorMode = false;
bo.world = editorWorld;
bo.update();
const rendererObject = obj.getRenderer().get3DRendererObject();
harness.assert(!!bo.preview && bo.preview.group.parent === rendererObject, 'the preview is drawn under the object');
const meshes = () => bo.preview.group.children.filter((c) => c.isInstancedMesh);
const piecesCount = () => meshes().reduce((n, m) => n + m.count, 0);
const countBefore = piecesCount();
const previews = () => rendererObject.children.filter((c) => c.children.some((m) => m.isInstancedMesh)).length;

// Same positions as in the game.
const check = (label) => {
  obj.getRenderer().ensureUpToDate();
  rendererObject.updateMatrixWorld(true);
  const spec = bo.getSpec();
  const expected = new B.BuildingGenerator(spec).generate();
  B.place(expected, spec.w, spec.d, obj.getCenterXInScene(), obj.getCenterYInScene(), obj.getZ(), obj.getAngle());
  const solid = meshes()[0];
  const m = new THREE.Matrix4(), v = new THREE.Vector3();
  const layerGroup = scene.getLayer('').getRenderer().getThreeGroup();
  layerGroup.updateMatrixWorld(true);
  const toLayer = new THREE.Matrix4().copy(solid.matrixWorld).premultiply(new THREE.Matrix4().copy(layerGroup.matrixWorld).invert());
  const solidExpected = expected.filter((p) => p.material.kind !== 'glass');
  let maxError = 0;
  for (let i = 0; i < Math.min(50, solid.count); i++) {
    solid.getMatrixAt(i, m);
    v.setFromMatrixPosition(m).applyMatrix4(toLayer);
    const p = solidExpected[i];
    maxError = Math.max(maxError, Math.abs(v.x - p.c[0]), Math.abs(v.y - p.c[1]), Math.abs(v.z - p.c[2]));
  }
  harness.assert(maxError < 0.5, label + ' (error ' + maxError.toFixed(3) + ' px)');
};
check('the preview is where the game puts the building');

// Picking like the editor: the closest hit leads to the object.
const pick = () => {
  const layerRenderer = scene.getLayer('').getRenderer();
  const camera = layerRenderer.getThreeCamera();
  const raycaster = new THREE.Raycaster();
  camera.updateMatrixWorld(true);
  const target = new THREE.Vector3(obj.getCenterXInScene(), obj.getCenterYInScene(), obj.getZ() + 200);
  const group = layerRenderer.getThreeGroup();
  group.updateMatrixWorld(true);
  target.applyMatrix4(group.matrixWorld);
  const origin = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld);
  raycaster.set(origin, target.sub(origin).normalize());
  const hits = raycaster.intersectObjects(group.children, true);
  for (const hit of hits) {
    let o = hit.object;
    while (o && !o.gdjsRuntimeObject) o = o.parent;
    if (o) return o.gdjsRuntimeObject;
  }
  return null;
};
await harness.stepFrames(2);
harness.assert(pick() === obj, 'a click on the building picks the object');
await harness.takeScreenshot('preview', {});

// Moving and turning: no new generation.
const builtAt = bo.lastBuildTime;
obj.setX(-100); obj.setY(-1000); obj.setAngle(35);
bo.update();
harness.assert(bo.lastBuildTime === builtAt, 'moving and turning the object does not generate the building again');
check('the moved preview follows the object');
await harness.stepFrames(2);
await harness.takeScreenshot('moved', {});

// Changing the style: one preview, of the new style.
obj._setStyle('Hotel');
bo.lastBuildTime = 0;
const oldGroup = bo.preview.group;
bo.update();
harness.assert(!oldGroup.parent && previews() === 1,
  'the preview of the old style is removed');
harness.assert(piecesCount() !== countBefore, 'the preview has the new style (' + countBefore + ' then ' + piecesCount() + ' pieces)');
check('and is at the same place');
// Resized: generated again, at the right size.
obj.setWidth(14 * 44);
bo.lastBuildTime = 0;
bo.update();
check('the resized preview is where the game puts the building');
await harness.stepFrames(2);
await harness.takeScreenshot('restyled', {});
bo.dispose();
harness.assert(!bo.preview && previews() === 0, 'disposing removes the preview');
