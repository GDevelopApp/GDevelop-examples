// The skyline: buildings generated around the play area, only drawn. A rocket fired at one explodes on its facade
// and breaks nothing; its pieces are not in the physics or in the spatial hash.
await harness.goToScene('City');
harness.setRandomSeed(2);
await harness.stepFrames(5);
harness.setMouseButtonPressed(true); await harness.stepFrames(1);
harness.setMouseButtonPressed(false); await harness.stepFrames(30);
const world = harness.getCurrentRuntimeScene().__rubbleWorld;
harness.assert(world.backdrop.length >= 30 && world.backdropPieces > 8000,
  'the skyline is built (' + world.backdrop.length + ' buildings, ' + world.backdropPieces + ' pieces)');
harness.assert(world.poolBackdrop.count + world.poolBackdropGlass.count >= world.backdropPieces,
  'the skyline is drawn by its own meshes');
let inHash = 0;
for (const list of world.hash.map.values()) for (const p of list) if (!p.b && p.pool === world.poolBackdrop) inHash++;
harness.assert(inHash === 0, 'the skyline is not in the spatial hash (' + inHash + ')');
// From the north edge of the play area, aim at the row of buildings across the street.
const player = harness.getObjects('Player')[0];
harness.setObjectPosition(player.id, -1800, -2450);
await harness.stepFrames(10);
const explosions = [];
const explode = world.explode.bind(world);
world.explode = (at, ...rest) => { explosions.push(at.slice()); return explode(at, ...rest); };
const tonsBefore = world.getTons();
await harness.lookTowardWithMouseDelta('Player', { x: -1800, y: -3500, z: 300 }, { fromCamera: '', toleranceDegrees: 1 });
harness.setMouseButtonPressed(true); await harness.stepFrames(2); harness.setMouseButtonPressed(false);
await harness.stepFrames(40);
harness.assert(explosions.length === 1 && explosions[0][1] < -3300 && explosions[0][1] > -3450,
  'the rocket explodes on the facade across the street (' + explosions.map((e) => e.map(Math.round).join(', ')).join(' / ') + ')');
harness.assert(world.getTons() === tonsBefore, 'nothing of the city breaks');
await harness.takeScreenshot('rocket on the skyline', { hideLayers: ['HUD', 'MobileControls'] });
