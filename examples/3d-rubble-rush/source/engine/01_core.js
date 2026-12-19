// Destruction engine (the "Destruction" extension).
//
// Buildings are made of "pieces": boxes with a composite material (a brick wall
// has a brick face outside, plaster inside and broken masonry where it is cut).
// - Rendering: every piece is an instance of a few instanced meshes (one draw
//   call for all standing pieces), with a shader projecting tiling textures on
//   each face, so that a piece split in two keeps its texture in place.
// - Physics: standing pieces are grouped in static compound bodies (one per
//   4 m cell); falling parts of a building are compound dynamic bodies that
//   break into smaller parts on impact; small fragments are particles.
// - Structure: a support graph from the ground (Dijkstra with cantilever
//   costs) finds what still stands; loads are carried down this graph and
//   supports carrying much more than at the start crush (progressive collapse).
if (gdjs.__destruction) return;

const THREE = globalThis.THREE;
/** Scene units per meter: the player is 80 units (1.8 m) tall. */
const M = 44;
const M3 = M * M * M;
const DEG = Math.PI / 180;
const GRAVITY = 9.8 * M;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const rnd = (a, b) => a + Math.random() * (b - a);

const S_STATIC = 0;
const S_BODY = 1;
const S_GROUP = 2;
const S_GONE = 3;

/** Albedo layers of the texture array (files assets/mat/<name>.jpg). */
const TEXTURES = ['white', 'concrete', 'brick', 'stone', 'plaster', 'limestone', 'wood_floor', 'tile_floor',
  'carpet', 'ceiling', 'roof', 'metal', 'wood', 'fabric', 'rubble', 'signs', 'clock', 'siding', 'shingles',
  // The texture of the sidewalk objects of the scene (a resource of its own, not in mat/).
  'gen/sidewalk.png'];
/** Normal map layers ('flat' is generated). */
const NORMALS = ['flat', 'concrete_n', 'brick_n', 'stone_n', 'plaster_n', 'limestone_n', 'wood_floor_n',
  'tile_floor_n', 'roof_n', 'rubble_n', 'siding_n', 'shingles_n'];

/**
 * Looks of a face: texture, size of the texture in meters, color, roughness,
 * metalness, normal strength, emissive strength and, for signs, the row of
 * the atlas (decals are not repeated).
 */
const LOOKS = {
  concrete: { tex: 'concrete', nrm: 'concrete_n', size: [3, 3], color: 0xd6d2ca, rough: 0.9 },
  concreteCore: { tex: 'rubble', nrm: 'rubble_n', size: [1.1, 1.1], color: 0xc4c0b8, rough: 0.95, nstr: 1.5 },
  brick: { tex: 'brick', nrm: 'brick_n', size: [1.84, 1.8], rough: 0.85 },
  brickCore: { tex: 'rubble', nrm: 'rubble_n', size: [0.9, 0.9], color: 0xc98a6e, rough: 0.95, nstr: 1.5 },
  stone: { tex: 'stone', nrm: 'stone_n', size: [2.4, 2.4], rough: 0.8 },
  stoneCore: { tex: 'rubble', nrm: 'rubble_n', size: [1.1, 1.1], color: 0xe2d8c4, rough: 0.95, nstr: 1.5 },
  limestone: { tex: 'limestone', nrm: 'limestone_n', size: [1.6, 1.6], rough: 0.7 },
  plaster: { tex: 'plaster', nrm: 'plaster_n', size: [2, 2], color: 0xf0ede6, rough: 0.92, nstr: 0.6 },
  paint: { tex: 'plaster', nrm: 'plaster_n', size: [2, 2], rough: 0.85, nstr: 0.5 },
  ceiling: { tex: 'ceiling', size: [1.2, 1.2], rough: 0.9 },
  carpet: { tex: 'carpet', size: [1.5, 1.5], rough: 1 },
  woodFloor: { tex: 'wood_floor', nrm: 'wood_floor_n', size: [1.6, 1.6], rough: 0.55 },
  tile: { tex: 'tile_floor', nrm: 'tile_floor_n', size: [1.2, 1.2], rough: 0.3 },
  roof: { tex: 'roof', nrm: 'roof_n', size: [3, 3], rough: 1 },
  siding: { tex: 'siding', nrm: 'siding_n', size: [2, 2], rough: 0.7, nstr: 1.2 },
  shingles: { tex: 'shingles', nrm: 'shingles_n', size: [1.6, 1.6], rough: 0.95, nstr: 1.4 },
  metal: { tex: 'metal', size: [1, 1], color: 0xb4b8bc, rough: 0.45, metal: 0.7 },
  metalDark: { tex: 'metal', size: [1, 1], color: 0x3a4048, rough: 0.5, metal: 0.5 },
  metalWhite: { tex: 'metal', size: [1, 1], color: 0xf0f0ec, rough: 0.4, metal: 0.1 },
  panel: { tex: 'white', color: 0x222c36, rough: 0.12, metal: 0.7 },
  wood: { tex: 'wood', size: [0.9, 0.9], rough: 0.6 },
  woodDark: { tex: 'wood', size: [0.9, 0.9], color: 0x7a5a48, rough: 0.5 },
  cloth: { tex: 'plaster', nrm: 'plaster_n', size: [0.6, 0.6], rough: 0.95, nstr: 1.2 },
  awning: { tex: 'fabric', size: [1.5, 1.5], rough: 0.9 },
  light: { tex: 'white', color: 0xfff4e2, rough: 0.5, emis: 2.2 },
  screen: { tex: 'white', color: 0x101418, rough: 0.15, metal: 0.4 },
  leaves: { tex: 'rubble', nrm: 'rubble_n', size: [0.5, 0.5], color: 0x4a8a36, rough: 0.9, nstr: 2 },
  glassShard: { tex: 'white', color: 0x9cc0d0, rough: 0.05, metal: 0.9 },
  room: { tex: 'ceiling', size: [3, 3], color: 0x6a6660, rough: 1 },
  sidewalk: { tex: 'gen/sidewalk.png', size: [3.5, 3.5], rough: 0.9 },
  clock: { tex: 'clock', size: [2.6, 2.6], rough: 0.6, emis: 0.12, decal: [0, 1] },
  signHotel: { tex: 'signs', size: [9.6, 1.2], rough: 0.4, emis: 0.5, decal: [0, 8] },
};
for (let k = 0; k < 8; k++) LOOKS['sign' + k] = { tex: 'signs', size: [4.8, 0.6], rough: 0.4, emis: 0.5, decal: [k, 8] };

/**
 * Composite materials. Faces use one of 4 looks: 0 core (cut faces), 1 skin
 * (outside), 2 inner (inside of walls, ceilings), 3 top (floors).
 * res: blast resistance, cant: how far it holds sideways (m), hang: how far it
 * holds hanging below a support (m), dens: t/m3, chunk: size of the fragments (m).
 */
const MATERIAL_LIST = [];
const MAT = {};
const defMat = (name, looks, props) => {
  // row: the row of the material table of the shader (a derived material is drawn like its base).
  const m = Object.assign({ name, id: MATERIAL_LIST.length, row: MATERIAL_LIST.length, looks, res: 1, cant: 2, hang: 1,
    dens: 2, chunk: 0.4, kind: 'wall', collide: true }, props);
  // Only masonry, concrete and stone can carry masonry, concrete and stone (not a window frame or a shelf).
  m.carries = m.kind === 'wall' || m.kind === 'struct' || m.kind === 'trim';
  MATERIAL_LIST.push(m);
  MAT[name] = m.id;
};
const wallProps = (res, dens, chunk) => ({ res, cant: 2, hang: 1.2, dens, chunk, kind: 'wall' });
const pierProps = (res, dens, chunk) => ({ res, cant: 2.6, hang: 1.5, dens, chunk, kind: 'struct' });
const slabProps = { res: 1.3, cant: 4.5, hang: 1.5, dens: 2.4, chunk: 0.5, kind: 'struct' };
const furnProps = (res, dens, chunk, collide) => ({ res, cant: 1.3, hang: 0.6, dens, chunk, kind: 'furn', collide: collide !== false });
defMat('brickWall', ['brickCore', 'brick', 'plaster', 'plaster'], wallProps(0.85, 1.9, 0.3));
defMat('brickPier', ['brickCore', 'brick', 'plaster', 'plaster'], pierProps(1, 1.9, 0.32));
defMat('stoneWall', ['stoneCore', 'stone', 'plaster', 'plaster'], wallProps(0.95, 2.3, 0.4));
defMat('stonePier', ['stoneCore', 'stone', 'plaster', 'plaster'], pierProps(1.1, 2.3, 0.4));
defMat('trim', ['stoneCore', 'limestone', 'limestone', 'limestone'], { res: 0.8, cant: 1.6, hang: 0.8, dens: 2.3, chunk: 0.3, kind: 'trim' });
defMat('concreteWall', ['concreteCore', 'concrete', 'plaster', 'concrete'], wallProps(1.05, 2.4, 0.45));
defMat('concreteCol', ['concreteCore', 'concrete', 'concrete', 'concrete'], pierProps(1.35, 2.4, 0.45));
defMat('paintWall', ['concreteCore', 'paint', 'plaster', 'paint'], wallProps(0.9, 2, 0.35));
defMat('paintPier', ['concreteCore', 'paint', 'plaster', 'paint'], pierProps(1, 2, 0.35));
defMat('partition', ['plaster', 'plaster', 'plaster', 'plaster'], { res: 0.35, cant: 2, hang: 1.5, dens: 1, chunk: 0.4, kind: 'wall' });
defMat('slabCarpet', ['concreteCore', 'concrete', 'ceiling', 'carpet'], slabProps);
defMat('slabWood', ['concreteCore', 'concrete', 'plaster', 'woodFloor'], slabProps);
defMat('slabTile', ['concreteCore', 'concrete', 'plaster', 'tile'], slabProps);
defMat('slabConcrete', ['concreteCore', 'concrete', 'concrete', 'concrete'], slabProps);
defMat('slabRoof', ['concreteCore', 'concrete', 'plaster', 'roof'], slabProps);
defMat('frameWhite', ['metalWhite', 'metalWhite', 'metalWhite', 'metalWhite'], { res: 0.6, cant: 1.6, hang: 1.2, dens: 2.7, chunk: 0.3, kind: 'frame', collide: false });
defMat('frameDark', ['metalDark', 'metalDark', 'metalDark', 'metalDark'], { res: 0.6, cant: 1.6, hang: 1.2, dens: 2.7, chunk: 0.3, kind: 'frame', collide: false });
// The inside of the buildings of the skyline, seen through their windows.
defMat('backdropCore', ['room', 'room', 'room', 'room'], { res: 1, kind: 'wall', collide: false });
defMat('sidewalk', ['concreteCore', 'concrete', 'concrete', 'sidewalk'], { res: 1, kind: 'struct', collide: false });
defMat('glass', ['glassShard', 'glassShard', 'glassShard', 'glassShard'], { res: 0.05, cant: 0.8, hang: 0.8, dens: 2.5, chunk: 0.3, kind: 'glass' });
defMat('panel', ['metalDark', 'panel', 'metalDark', 'metalDark'], { res: 0.5, cant: 1.6, hang: 1.2, dens: 1.5, chunk: 0.4, kind: 'frame' });
defMat('wood', ['wood', 'wood', 'wood', 'wood'], furnProps(0.45, 0.7, 0.25));
defMat('woodDark', ['woodDark', 'woodDark', 'woodDark', 'woodDark'], furnProps(0.45, 0.7, 0.25));
defMat('cloth', ['cloth', 'cloth', 'cloth', 'cloth'], furnProps(0.3, 0.3, 0.3));
defMat('metalFurn', ['metal', 'metal', 'metal', 'metal'], furnProps(0.7, 1.2, 0.3));
defMat('screen', ['screen', 'screen', 'screen', 'screen'], furnProps(0.3, 1, 0.2, false));
defMat('product', ['paint', 'paint', 'paint', 'paint'], furnProps(0.2, 0.3, 0.2, false));
defMat('leaves', ['leaves', 'leaves', 'leaves', 'leaves'], furnProps(0.2, 0.3, 0.3, false));
defMat('light', ['light', 'light', 'light', 'light'], { res: 0.2, cant: 0.5, hang: 0.6, dens: 0.5, chunk: 0.3, kind: 'light', collide: false });
defMat('awning', ['awning', 'awning', 'awning', 'awning'], { res: 0.3, cant: 2.5, hang: 1, dens: 0.2, chunk: 0.5, kind: 'awning' });
defMat('machine', ['metal', 'metal', 'metal', 'metal'], Object.assign(furnProps(0.8, 0.6, 0.4), { cant: 2.4, hang: 1.5 }));
// The house: wood-framed walls with clapboards, a shingle roof, painted wood trim, a wood porch.
defMat('sidingWall', ['wood', 'siding', 'plaster', 'plaster'], wallProps(0.6, 0.9, 0.3));
defMat('shingleRoof', ['wood', 'shingles', 'wood', 'wood'], { res: 0.5, cant: 3.5, hang: 1.5, dens: 0.9, chunk: 0.4, kind: 'struct' });
defMat('woodTrim', ['wood', 'paint', 'paint', 'paint'], { res: 0.4, cant: 1.6, hang: 1, dens: 0.7, chunk: 0.25, kind: 'trim' });
defMat('floorWood', ['wood', 'plaster', 'plaster', 'woodFloor'], { res: 0.5, cant: 3.5, hang: 1.5, dens: 0.8, chunk: 0.35, kind: 'struct' });
defMat('deck', ['wood', 'woodFloor', 'wood', 'wood'], { res: 0.5, cant: 2.5, hang: 1.2, dens: 0.8, chunk: 0.35, kind: 'struct' });
defMat('woodPost', ['wood', 'paint', 'paint', 'paint'], pierProps(0.5, 0.8, 0.3));
// Stairs: steps hang from the walls of the stairwell.
defMat('stairConcrete', ['concreteCore', 'concrete', 'concrete', 'concrete'], pierProps(1.2, 2.4, 0.4));
defMat('stairWood', ['wood', 'woodFloor', 'wood', 'wood'], pierProps(0.5, 0.8, 0.3));
defMat('clock', ['stoneCore', 'clock', 'stone', 'stone'], { res: 0.8, cant: 1.6, hang: 1, dens: 2, chunk: 0.35, kind: 'trim' });
defMat('signHotel', ['metalDark', 'signHotel', 'metalDark', 'metalDark'], { res: 0.5, cant: 1.6, hang: 1.6, dens: 0.6, chunk: 0.4, kind: 'sign', collide: false });
for (let k = 0; k < 8; k++)
  defMat('sign' + k, ['metalDark', 'sign' + k, 'metalDark', 'metalDark'], { res: 0.5, cant: 1.6, hang: 1.6, dens: 0.6, chunk: 0.4, kind: 'sign', collide: false });

/**
 * A material drawn like another one, with other physical properties (from the properties of a Destructible
 * behavior): strength (res), density (dens, t/m3), size of the fragments (chunk, m), how far it holds sideways
 * (cant, m) and hanging (hang, m). Values of 0 or less keep the ones of the base material.
 * @returns {number} The id of the material (the same for the same base and values).
 */
const deriveMaterial = (baseName, overrides) => {
  const base = MATERIAL_LIST[MAT[baseName] === undefined ? MAT.concreteWall : MAT[baseName]];
  const props = {};
  for (const key of ['res', 'dens', 'chunk', 'cant', 'hang']) if (overrides[key] > 0) props[key] = overrides[key];
  if (!Object.keys(props).length) return base.id;
  const name = base.name + JSON.stringify(props);
  if (MAT[name] === undefined) {
    const m = Object.assign({}, base, props, { name, id: MATERIAL_LIST.length });
    MATERIAL_LIST.push(m);
    MAT[name] = m.id;
  }
  return MAT[name];
};

/** Face codes: 2 bits per face, in the order of THREE.BoxGeometry (+X, -X, +Y, -Y, +Z, -Z). */
const ALL_SKIN = 0x555;
const faceCode = (sels) => sels.reduce((code, sel, face) => code | (sel << (2 * face)), 0);
const getFace = (code, face) => (code >> (2 * face)) & 3;
const setFace = (code, face, sel) => (code & ~(3 << (2 * face))) | (sel << (2 * face));

// ---------------------------------------------------------------- quaternions
const qMul = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
];
/** Rotate v by q into out. */
const qRot = (q, v, out) => {
  const x = v[0], y = v[1], z = v[2];
  const qx = q[0], qy = q[1], qz = q[2], qw = q[3];
  const ix = qw * x + qy * z - qz * y, iy = qw * y + qz * x - qx * z, iz = qw * z + qx * y - qy * x, iw = -qx * x - qy * y - qz * z;
  out[0] = ix * qw + iw * -qx + iy * -qz - iz * -qy;
  out[1] = iy * qw + iw * -qy + iz * -qx - ix * -qz;
  out[2] = iz * qw + iw * -qz + ix * -qy - iy * -qx;
  return out;
};
const qConj = (q) => [-q[0], -q[1], -q[2], q[3]];
const qAxis = (ax, ay, az, angle) => {
  const s = Math.sin(angle / 2);
  return [ax * s, ay * s, az * s, Math.cos(angle / 2)];
};
const qRandom = () => {
  const u1 = Math.random(), u2 = Math.random() * Math.PI * 2, u3 = Math.random() * Math.PI * 2;
  const a = Math.sqrt(1 - u1), b = Math.sqrt(u1);
  return [a * Math.sin(u2), a * Math.cos(u2), b * Math.sin(u3), b * Math.cos(u3)];
};
const qNormalize = (q) => {
  const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1;
  q[0] /= l; q[1] /= l; q[2] /= l; q[3] /= l;
  return q;
};

// ---------------------------------------------------------------- pieces
let nextPieceId = 1;
class Piece {
  /**
   * @param {number} mat Material id.
   * @param {number[]} c Center (scene units).
   * @param {number[]} h Half extents (scene units).
   */
  constructor(mat, c, h) {
    this.id = nextPieceId++;
    this.mat = mat;
    this.c = c;
    this.h = h;
    /** @type {number[] | null} Rotation, null when aligned with the axes. */
    this.q = null;
    /** Texture origin: keeps textures in place when the piece is split. */
    this.u = [c[0] - h[0], c[1] - h[1], c[2] - h[2]];
    this.faces = ALL_SKIN;
    /** @type {number[] | null} Linear color multiplying the material. */
    this.col = null;
    this.heat = 0;
    this.state = S_STATIC;
    this.b = null;
    this.pool = null;
    this.slot = -1;
    this.cells = null;
    this.bb = null;
    this.cluster = null;
    /** @type {Piece[]} Static pieces touching this one. */
    this.nbrs = [];
    this.anchor = false;
    this.cost = 0;
    this.parent = null;
    this.load = 0;
    this.cap = 0;
    this.stamp = 0;
    this.body = null;
    this.group = null;
    this.l = null;
    this.lq = null;
    this.rest = 0;
    this.age = 0;
    this.lastV = 0;
    /** Particles resting on this piece. */
    this.microOn = null;
  }

  get material() {
    return MATERIAL_LIST[this.mat];
  }

  get volume() {
    return (8 * this.h[0] * this.h[1] * this.h[2]) / M3;
  }

  /** Mass in tons. */
  get mass() {
    return this.volume * MATERIAL_LIST[this.mat].dens;
  }

  get maxHalf() {
    return Math.max(this.h[0], this.h[1], this.h[2]);
  }

  get minHalf() {
    return Math.min(this.h[0], this.h[1], this.h[2]);
  }

  /** World bounding box: [minx, miny, minz, maxx, maxy, maxz]. */
  computeBB() {
    const c = this.c, h = this.h;
    let ex = h[0], ey = h[1], ez = h[2];
    if (this.q) {
      const [x, y, z, w] = this.q;
      const m00 = 1 - 2 * (y * y + z * z), m01 = 2 * (x * y - w * z), m02 = 2 * (x * z + w * y);
      const m10 = 2 * (x * y + w * z), m11 = 1 - 2 * (x * x + z * z), m12 = 2 * (y * z - w * x);
      const m20 = 2 * (x * z - w * y), m21 = 2 * (y * z + w * x), m22 = 1 - 2 * (x * x + y * y);
      ex = Math.abs(m00) * h[0] + Math.abs(m01) * h[1] + Math.abs(m02) * h[2];
      ey = Math.abs(m10) * h[0] + Math.abs(m11) * h[1] + Math.abs(m12) * h[2];
      ez = Math.abs(m20) * h[0] + Math.abs(m21) * h[1] + Math.abs(m22) * h[2];
    }
    const bb = this.bb || (this.bb = [0, 0, 0, 0, 0, 0]);
    bb[0] = c[0] - ex; bb[1] = c[1] - ey; bb[2] = c[2] - ez;
    bb[3] = c[0] + ex; bb[4] = c[1] + ey; bb[5] = c[2] + ez;
    return bb;
  }

  /** World point to local coordinates (relative to the center, in the axes of the piece). */
  toLocal(p, out) {
    out[0] = p[0] - this.c[0]; out[1] = p[1] - this.c[1]; out[2] = p[2] - this.c[2];
    if (this.q) qRot(qConj(this.q), out, out);
    return out;
  }

  toWorld(l, out) {
    if (this.q) qRot(this.q, l, out);
    else { out[0] = l[0]; out[1] = l[1]; out[2] = l[2]; }
    out[0] += this.c[0]; out[1] += this.c[1]; out[2] += this.c[2];
    return out;
  }

  /**
   * A new piece covering a part of this one (local box lo..hi). Faces on the
   * faces of this piece keep their look; the others are cut faces.
   */
  sub(lo, hi) {
    const lc = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2];
    const p = new Piece(this.mat, this.toWorld(lc, [0, 0, 0]), [(hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2]);
    p.q = this.q ? this.q.slice() : null;
    let faces = 0;
    for (let k = 0; k < 3; k++) {
      p.u[k] = this.u[k] + lo[k] + this.h[k];
      if (hi[k] >= this.h[k] - 0.01) faces = setFace(faces, 2 * k, getFace(this.faces, 2 * k));
      if (lo[k] <= -this.h[k] + 0.01) faces = setFace(faces, 2 * k + 1, getFace(this.faces, 2 * k + 1));
    }
    p.faces = faces;
    p.col = this.col;
    p.b = this.b;
    p.heat = this.heat;
    return p;
  }

  /** Distance from a world point to the box (0 inside), and the closest point. */
  distanceTo(point, closest) {
    const l = this.toLocal(point, [0, 0, 0]);
    let d2 = 0;
    for (let k = 0; k < 3; k++) {
      const v = clamp(l[k], -this.h[k], this.h[k]);
      d2 += (l[k] - v) * (l[k] - v);
      l[k] = v;
    }
    if (closest) this.toWorld(l, closest);
    return Math.sqrt(d2);
  }
}

const hashString = (s) => {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
};

const linear = (hex) => {
  const c = new THREE.Color(hex);
  return [c.r, c.g, c.b];
};

/** Seeded random numbers, to generate the same buildings each time. */
const seeded = (seed) => {
  let s = seed >>> 0 || 1;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

/** Uniform grid of the static pieces, for neighbors, blasts and ray casts. */
class SpatialHash {
  constructor(cell) {
    this.cell = cell;
    this.inv = 1 / cell;
    this.map = new Map();
    this.stamp = 1;
  }

  key(ix, iy, iz) {
    return ((clamp(iz, -64, 63) + 64) * 2048 + (clamp(iy, -1024, 1023) + 1024)) * 2048 + (clamp(ix, -1024, 1023) + 1024);
  }

  insert(p) {
    const bb = p.computeBB();
    const inv = this.inv;
    const keys = [];
    const x0 = Math.floor(bb[0] * inv), x1 = Math.floor(bb[3] * inv);
    const y0 = Math.floor(bb[1] * inv), y1 = Math.floor(bb[4] * inv);
    const z0 = Math.floor(bb[2] * inv), z1 = Math.floor(bb[5] * inv);
    for (let iz = z0; iz <= z1; iz++)
      for (let iy = y0; iy <= y1; iy++)
        for (let ix = x0; ix <= x1; ix++) {
          const k = this.key(ix, iy, iz);
          let list = this.map.get(k);
          if (!list) this.map.set(k, (list = []));
          list.push(p);
          keys.push(k);
        }
    p.cells = keys;
  }

  remove(p) {
    if (!p.cells) return;
    for (const k of p.cells) {
      const list = this.map.get(k);
      if (!list) continue;
      const i = list.indexOf(p);
      if (i >= 0) {
        list[i] = list[list.length - 1];
        list.pop();
      }
      if (!list.length) this.map.delete(k);
    }
    p.cells = null;
  }

  /** Call fn once for every piece in the cells overlapping the box. */
  query(x0, y0, z0, x1, y1, z1, fn) {
    const s = ++this.stamp;
    const inv = this.inv;
    const ix0 = Math.floor(x0 * inv), ix1 = Math.floor(x1 * inv);
    const iy0 = Math.floor(y0 * inv), iy1 = Math.floor(y1 * inv);
    const iz0 = Math.floor(z0 * inv), iz1 = Math.floor(z1 * inv);
    for (let iz = iz0; iz <= iz1; iz++)
      for (let iy = iy0; iy <= iy1; iy++)
        for (let ix = ix0; ix <= ix1; ix++) {
          const list = this.map.get(this.key(ix, iy, iz));
          if (!list) continue;
          for (let i = 0; i < list.length; i++) {
            const p = list[i];
            if (p.stamp === s) continue;
            p.stamp = s;
            fn(p);
          }
        }
  }
}

/**
 * Ray against a piece: distance along the ray (or Infinity), and the local axis
 * and sign of the face hit in hitOut = [t, axis, sign].
 */
const _ro = [0, 0, 0], _rd = [0, 0, 0];
const rayPiece = (p, o, d, maxT, hitOut) => {
  let ox = o[0] - p.c[0], oy = o[1] - p.c[1], oz = o[2] - p.c[2];
  let dx = d[0], dy = d[1], dz = d[2];
  if (p.q) {
    const qc = qConj(p.q);
    _ro[0] = ox; _ro[1] = oy; _ro[2] = oz;
    qRot(qc, _ro, _ro);
    _rd[0] = dx; _rd[1] = dy; _rd[2] = dz;
    qRot(qc, _rd, _rd);
    ox = _ro[0]; oy = _ro[1]; oz = _ro[2];
    dx = _rd[0]; dy = _rd[1]; dz = _rd[2];
  }
  let tmin = 0, tmax = maxT, axis = -1, sign = 0;
  const h = p.h;
  const os = [ox, oy, oz], ds = [dx, dy, dz];
  for (let k = 0; k < 3; k++) {
    const ok = os[k], dk = ds[k];
    if (Math.abs(dk) < 1e-9) {
      if (ok < -h[k] || ok > h[k]) return Infinity;
      continue;
    }
    let t1 = (-h[k] - ok) / dk, t2 = (h[k] - ok) / dk;
    let s = -1;
    if (t1 > t2) { const t = t1; t1 = t2; t2 = t; s = 1; }
    if (t1 > tmin) { tmin = t1; axis = k; sign = s; }
    if (t2 < tmax) tmax = t2;
    if (tmin > tmax) return Infinity;
  }
  if (axis < 0) {
    // The origin is inside the box: report the face it exits from the ray's start.
    axis = 0; sign = 1;
  }
  hitOut[0] = tmin; hitOut[1] = axis; hitOut[2] = sign;
  return tmin;
};
