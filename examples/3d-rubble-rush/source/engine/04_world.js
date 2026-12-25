// ---------------------------------------------------------------- world
const CLUSTER = 4 * M;
const CONTACT = 0.35;
const MICRO = 0.12 * M;
const IMPACT_GROUP = 2.2 * M;
const IMPACT_SINGLE = 3.5 * M;
/** Width of a beam cut, and how fast it cuts (cells per second through 1 m of a material of resistance 1). */
const KERF = 0.12 * M;
const CUT_RATE = 2.2;
/** Size of the cells grouping the pieces of non-destructible buildings in meshes, culled when out of view. */
const BACKDROP_CHUNK = 2400;

/**
 * Quality presets. maxSections: falling pieces and sections simulated at once; maxFlying and maxResting: small
 * debris flying and lying on the ground; debrisShadows: falling pieces and debris cast shadows; dustRate and
 * smokeRate: dust clouds and smoke trails created per second, at most.
 */
const QUALITY = {
  low: { maxSections: 90, maxFlying: 700, maxResting: 2000, debrisShadows: false, dustRate: 2, smokeRate: 1.5 },
  medium: { maxSections: 160, maxFlying: 1400, maxResting: 4500, debrisShadows: true, dustRate: 4, smokeRate: 3 },
  high: { maxSections: 240, maxFlying: 2400, maxResting: 7000, debrisShadows: true, dustRate: 6, smokeRate: 5 },
};

/** What happened since the beginning of the previous frame: read by the conditions and expressions. */
const createFacts = () => ({
  /** Tons of building that stopped standing. */
  tonsDown: 0,
  /** Tons of the sections that started to fall. */
  collapsedTons: 0,
  /** Names of the buildings that lost the demolished ratio of their mass. */
  demolished: [],
  /** Blasts: center, radius (scene units) and power. */
  explosions: [],
  /** How strong the strongest blast or collapse was (0 to 1): for camera shakes and vibrations. */
  impact: 0,
});
const SUPPORT_KINDS = { struct: true, wall: true };

const touching = (a, b) => {
  const A = a.bb, B = b.bb;
  let overlapping = 0;
  for (let k = 0; k < 3; k++) {
    const gap = Math.max(A[k] - B[k + 3], B[k] - A[k + 3]);
    if (gap > CONTACT) return false;
    if (gap < -1) overlapping++;
  }
  return overlapping >= 2;
};

/** Binary heap of pieces by cost (entries can be stale: checked on pop). */
class CostHeap {
  constructor() { this.items = []; this.costs = []; }
  get size() { return this.items.length; }
  push(item, cost) {
    const items = this.items, costs = this.costs;
    let i = items.length;
    items.push(item); costs.push(cost);
    while (i > 0) {
      const parent = (i - 1) >> 1;
      if (costs[parent] <= cost) break;
      items[i] = items[parent]; costs[i] = costs[parent];
      i = parent;
    }
    items[i] = item; costs[i] = cost;
  }
  pop() {
    const items = this.items, costs = this.costs;
    const top = items[0], topCost = costs[0];
    const last = items.pop(), lastCost = costs.pop();
    const n = items.length;
    if (n) {
      let i = 0;
      while (true) {
        let child = 2 * i + 1;
        if (child >= n) break;
        if (child + 1 < n && costs[child + 1] < costs[child]) child++;
        if (costs[child] >= lastCost) break;
        items[i] = items[child]; costs[i] = costs[child];
        i = child;
      }
      items[i] = last; costs[i] = lastCost;
    }
    this.lastCost = topCost;
    return top;
  }
}

const _v = [0, 0, 0], _w = [0, 0, 0], _t = [0, 0, 0], _hit = [0, 0, 0];

class DestructionWorld {
  /** @param {gdjs.RuntimeScene} scene */
  constructor(scene) {
    this.scene = scene;
    this.ready = false;
    this.buildings = [];
    this.hash = new SpatialHash(2 * M);
    this.clusters = new Map();
    this.dirtyClusters = new Set();
    this.bodies = new Set();
    this.groups = new Set();
    this.flying = [];
    this.resting = new Set();
    this.hot = new Set();
    this.wakeQueue = new Set();
    /** Objects with the Wreckable behavior: {obj, behavior}. */
    this.wreckables = new Set();
    /** Objects with the "Stuck on a piece" behavior: {obj, behavior, host, local, lost}. */
    this.stuck = new Set();
    this.pendingWrecks = [];
    this.piecesDetached = 0;
    this.piecesTotal = 0;
    this.buildingsDown = 0;
    this.time = 0;
    this.lastExplosionSoundTime = -1;
    this.dustBudget = 0;
    this.smokeBudget = 0;
    /** Boxes the debris lands on: [x0, y0, x1, y1, z] (the ground is at 0 elsewhere). */
    this.ground = [];
    /** Boxes of the non-destructible buildings and of the ground, stopping the rays: {c, h, q, kind}. */
    this.solids = new Set();
    this.backdropPieces = 0;
    /** Meshes of the non-destructible buildings, by cell. */
    this.backdropChunks = new Map();
    this.lastRay = null;
    /** Where the last ray of the events ended: the point hit, or its end when it hit nothing. */
    this.lastRayEnd = [0, 0, 0];
    this.lastHitWreckable = null;
    this.facts = createFacts();
    this.pendingFacts = createFacts();
    this.lastTons = 0;
    this.frameNumber = 0;
    this.lastBeamFrame = -10;
    this.deferred = [];
    this.settings = Object.assign({
      /** A building is demolished when it lost this part of its mass. */
      demolishedRatio: 0.5,
      /** Objects created as effects (3D particle emitters), by kind. */
      effects: { Explosion: '', ExplosionSmoke: '', Dust: '', DebrisSmoke: '', Sparks: '' },
      /** Sounds played, by kind (several sounds separated by commas: one of them at random). */
      sounds: { Explosion: '', Collapse: '', Crush: '', Impact: '' },
    }, QUALITY.high);
    /** In the scene editor: buildings are only drawn, nothing moves or breaks. */
    this.editorMode = !!(scene.getGame && scene.getGame().isInGameEdition && scene.getGame().isInGameEdition());
    this.built = false;
  }

  init() {
    if (this.ready) return;
    this.phys = this.editorMode ? null : new Physics(this.scene);
    const shared = gdjs.__destruction;
    if (!shared.render) shared.render = createRenderResources(this.scene);
    const r = shared.render;
    this.threeGroup = this.scene.getLayer('').getRenderer().getThreeGroup();
    this.poolStatic = new InstancePool(this.threeGroup, r.box, r.pieceMaterial, 16384, true);
    this.poolMoving = new InstancePool(this.threeGroup, r.box, r.pieceMaterial, 2048, true);
    this.poolGlass = new InstancePool(this.threeGroup, r.box, r.glassMaterial, 2048, false);
    this.poolGlassMoving = new InstancePool(this.threeGroup, r.box, r.glassMaterial, 256, false);
    this.poolFly = new InstancePool(this.threeGroup, r.rock, r.pieceMaterial, 1024, true);
    this.poolRest = new InstancePool(this.threeGroup, r.rock, r.pieceMaterial, 2048, true);
    this.pools = [this.poolStatic, this.poolMoving, this.poolGlass, this.poolGlassMoving, this.poolFly, this.poolRest];
    this.applyQuality();
    this.ready = true;
  }

  dispose() {
    if (this.disposed) return;
    this.disposed = true;
    if (!this.ready) return;
    for (const pool of this.pools) pool.dispose();
    this.pools = [];
    this.backdropChunks.clear();
  }

  /** Apply the quality settings that change the meshes. */
  applyQuality() {
    for (const pool of [this.poolMoving, this.poolFly, this.poolRest]) {
      pool.castShadow = this.settings.debrisShadows;
      if (pool.mesh) pool.mesh.castShadow = this.settings.debrisShadows;
    }
  }

  /**
   * The meshes drawing the non-destructible buildings of a cell of the scene. They never change once built: they
   * are uploaded once and cast no shadow, and each cell is skipped when it is out of view.
   */
  backdropChunk(x, y) {
    const ix = Math.floor(x / BACKDROP_CHUNK), iy = Math.floor(y / BACKDROP_CHUNK);
    const key = ix + ',' + iy;
    let chunk = this.backdropChunks.get(key);
    if (!chunk) {
      const r = gdjs.__destruction.render;
      chunk = {
        solid: new InstancePool(this.threeGroup, r.box, r.pieceMaterial, 1024, false),
        glass: new InstancePool(this.threeGroup, r.box, r.glassMaterial, 256, false),
      };
      for (const pool of [chunk.solid, chunk.glass]) {
        pool.culled = true;
        this.pools.push(pool);
      }
      this.backdropChunks.set(key, chunk);
    }
    return chunk;
  }

  get dynamicCount() {
    return this.bodies.size + this.groups.size;
  }

  /** Play the sound set for a kind of event (settings.sounds), if any. */
  sound(kind, volume, pitch) {
    const name = this.settings.sounds[kind];
    if (name) gdjs.evtTools.sound.playSound(this.scene, name, false, volume, pitch || 1);
  }

  /** Create the effect set for a kind of event (settings.effects), centered on a point. */
  effect(kind, x, y, z) {
    const objectName = this.settings.effects[kind];
    if (!objectName) return null;
    const obj = this.scene.createObject(objectName);
    if (!obj) return null;
    obj.setCenterPositionInScene(x, y);
    if (obj.setZ) obj.setZ(z);
    return obj;
  }

  /** Report how strong a blast or a collapse was (0 to 1). */
  impact(intensity) {
    this.pendingFacts.impact = Math.max(this.pendingFacts.impact, Math.min(1, intensity));
  }

  /**
   * Run a setup once every object of the scene is created (at the start of the next frame): the physics engine
   * and all the structures are then there. In the scene editor, it runs at once.
   */
  defer(setup) {
    if (this.editorMode) setup();
    else this.deferred.push(setup);
  }

  /** Start a frame: what happened since the start of the previous frame becomes readable. */
  beginFrame() {
    this.facts = this.pendingFacts;
    this.pendingFacts = createFacts();
    if (this.deferred.length) {
      this.init();
      const setups = this.deferred;
      this.deferred = [];
      for (const setup of setups) setup();
    }
  }

  groundAt(x, y) {
    let z = 0;
    for (const g of this.ground) if (x >= g[0] && x <= g[2] && y >= g[1] && y <= g[3] && g[4] > z) z = g[4];
    return z;
  }

  // ---------------------------------------------------------------- static pieces
  addStatic(p) {
    p.state = S_STATIC;
    p.body = null;
    p.group = null;
    this.hash.insert(p);
    (p.material.kind === 'glass' ? this.poolGlass : this.poolStatic).add(p);
    if (p.material.collide && p.minHalf >= 0.5) this.clusterAdd(p);
    if (p.b) {
      p.b.pieces.add(p);
      p.b.standing += p.mass;
    }
    if (p.heat > 0) this.hot.add(p);
  }

  removeStatic(p) {
    this.hash.remove(p);
    if (p.pool) p.pool.remove(p);
    if (p.cluster) this.clusterRemove(p);
    for (const n of p.nbrs) {
      const i = n.nbrs.indexOf(p);
      if (i >= 0) {
        n.nbrs[i] = n.nbrs[n.nbrs.length - 1];
        n.nbrs.pop();
      }
    }
    p.nbrs = [];
    if (p.b && p.b.pieces.delete(p)) {
      p.b.standing -= p.mass;
      p.b.dirty = true;
    }
    this.hot.delete(p);
    if (p.microOn) {
      this.relaunchMicro(p.microOn);
      p.microOn = null;
    }
    // Rubble lying on it falls again.
    const bb = p.bb;
    this.hash.query(bb[0] - 2, bb[1] - 2, bb[5] - 4, bb[3] + 2, bb[4] + 2, bb[5] + 6, (r) => {
      if (r.b === null && r.state === S_STATIC && r !== p && r.bb[2] >= bb[5] - 6) this.wakeQueue.add(r);
    });
  }

  /** Link a static piece with the static pieces of its building that it touches. */
  link(p) {
    const bb = p.bb;
    this.hash.query(bb[0] - CONTACT, bb[1] - CONTACT, bb[2] - CONTACT, bb[3] + CONTACT, bb[4] + CONTACT, bb[5] + CONTACT, (n) => {
      if (n === p || n.b !== p.b || n.state !== S_STATIC) return;
      if (!touching(p, n) || p.nbrs.indexOf(n) >= 0) return;
      p.nbrs.push(n);
      n.nbrs.push(p);
    });
  }

  /** Replace a static piece by parts of it (the rest of it is gone). */
  replace(p, parts) {
    const anchorZ = p.bb[2] + 1;
    const area = p.h[0] * p.h[1];
    this.removeStatic(p);
    p.state = S_GONE;
    for (const part of parts) {
      this.addStatic(part);
      part.anchor = p.anchor && part.bb[2] <= anchorZ;
      part.cap = p.cap * Math.min(1, (part.h[0] * part.h[1]) / Math.max(1e-6, area));
    }
    if (p.b) for (const part of parts) this.link(part);
  }

  clusterAdd(p) {
    const ix = Math.floor(p.c[0] / CLUSTER), iy = Math.floor(p.c[1] / CLUSTER), iz = Math.floor(p.c[2] / CLUSTER);
    const key = this.hash.key(ix, iy, iz);
    let cluster = this.clusters.get(key);
    if (!cluster) {
      cluster = { key, pieces: new Set(), body: null, o: [(ix + 0.5) * CLUSTER, (iy + 0.5) * CLUSTER, (iz + 0.5) * CLUSTER] };
      this.clusters.set(key, cluster);
    }
    cluster.pieces.add(p);
    p.cluster = cluster;
    this.dirtyClusters.add(cluster);
  }

  clusterRemove(p) {
    p.cluster.pieces.delete(p);
    this.dirtyClusters.add(p.cluster);
    p.cluster = null;
  }

  /** Rebuild the static compound bodies of the cells that changed. */
  flushClusters() {
    for (const cluster of this.dirtyClusters) {
      let shape = null;
      if (cluster.pieces.size) {
        for (const p of cluster.pieces) {
          p.l = [p.c[0] - cluster.o[0], p.c[1] - cluster.o[1], p.c[2] - cluster.o[2]];
          p.lq = p.q;
        }
        shape = this.phys.compound(cluster.pieces);
      }
      if (!shape) {
        if (cluster.body) this.phys.removeBody(cluster.body);
        cluster.body = null;
        if (!cluster.pieces.size) this.clusters.delete(cluster.key);
      } else if (cluster.body) {
        this.phys.setShape(cluster.body, shape);
        shape.Release();
      } else {
        cluster.body = this.phys.createBody(shape, cluster.o, null, false);
        shape.Release();
      }
      if (this.built) {
        const o = cluster.o, half = CLUSTER / 2;
        this.phys.wake([o[0] - half, o[1] - half, o[2] - half, o[0] + half, o[1] + half, o[2] + half], 20);
      }
    }
    this.dirtyClusters.clear();
  }

  // ---------------------------------------------------------------- structure
  /** Cost to support n from p (load goes from n to p). */
  edgeCost(p, n) {
    const m = n.material;
    if (n.bb[2] >= p.bb[5] - CONTACT) return 0;
    if (n.bb[5] <= p.bb[2] + CONTACT) return (n.bb[5] - n.bb[2]) / (m.hang * M);
    // Side by side: how far the supported piece reaches past the edge of its support.
    const dx = Math.max(p.bb[0] - n.c[0], 0, n.c[0] - p.bb[3]), dy = Math.max(p.bb[1] - n.c[1], 0, n.c[1] - p.bb[4]);
    return (Math.sqrt(dx * dx + dy * dy) + 0.1 * M) / (Math.min(m.cant, p.material.cant * 1.5) * M);
  }

  solve(b) {
    b.dirty = false;
    b.solveTimer = 0.06;
    const pieces = Array.from(b.pieces);
    const heap = new CostHeap();
    for (const p of pieces) {
      p.cost = Infinity;
      p.parent = null;
      p.load = 0;
      p.kids = null;
      if (p.anchor) {
        p.cost = 0;
        heap.push(p, 0);
      }
    }
    while (heap.size) {
      const p = heap.pop();
      if (heap.lastCost > p.cost) continue;
      for (const n of p.nbrs) {
        if (n.b !== b || n.state !== S_STATIC || n.anchor) continue;
        if (n.material.carries && !p.material.carries) continue;
        const c = p.cost + this.edgeCost(p, n);
        if (c > 1) continue;
        if (c < n.cost - 1e-9) {
          n.cost = c;
          n.parent = p;
          heap.push(n, c);
        } else if (c <= n.cost + 1e-9 && n.parent && p.id < n.parent.id) {
          // Ties go to the oldest support, so that loads stay where they were.
          n.parent = p;
        }
      }
    }
    // Loads: each piece carries its mass and what it supports.
    const roots = [];
    for (const p of pieces) {
      if (p.cost === Infinity) continue;
      if (p.parent) (p.parent.kids || (p.parent.kids = [])).push(p);
      else roots.push(p);
    }
    const stack = [];
    for (const root of roots) {
      stack.push(root);
      root.visit = 0;
      while (stack.length) {
        const p = stack[stack.length - 1];
        if (p.kids && p.visit < p.kids.length) {
          const kid = p.kids[p.visit++];
          kid.visit = 0;
          stack.push(kid);
        } else {
          stack.pop();
          p.load += p.mass;
          if (p.parent) p.parent.load += p.load;
        }
      }
    }
    if (!b.capsReady) {
      b.capsReady = true;
      const random = seeded(b.seed + 17);
      for (const p of pieces) p.cap = p.load * (1.7 + random() * 0.9) + p.mass * 2 + 0.5;
    } else {
      const overloaded = [];
      for (const p of pieces)
        if (p.cost !== Infinity && SUPPORT_KINDS[p.material.kind] && p.load > p.cap) overloaded.push(p);
      if (overloaded.length) {
        overloaded.sort((a, c) => c.load / c.cap - a.load / a.cap);
        // The most overloaded supports give way first. Supports carrying twice
        // their strength give way at once: a floor without support comes down
        // in a second, a slightly overloaded one fails progressively.
        let count = 3;
        while (count < overloaded.length && count < 40 && overloaded[count].load > overloaded[count].cap * 2) count++;
        for (let i = 0; i < Math.min(count, overloaded.length); i++) this.crush(overloaded[i]);
        b.dirty = true;
        b.solveTimer = 0.1;
      }
    }
    // Pieces without support fall, by connected parts.
    const falling = pieces.filter((p) => p.cost === Infinity && p.state === S_STATIC);
    if (falling.length) this.dropUnsupported(b, falling);
    this.updateBuildingDown(b);
  }

  updateBuildingDown(b) {
    if (!b.down && b.standing < b.massInit * (1 - this.settings.demolishedRatio)) {
      b.down = true;
      if (b.isBuilding) {
        this.buildingsDown++;
        this.pendingFacts.demolished.push(b.name);
      }
    }
  }

  dropUnsupported(b, falling) {
    const stamp = ++this.hash.stamp;
    const components = [];
    for (const start of falling) {
      if (start.stamp === stamp) continue;
      const component = [];
      const queue = [start];
      start.stamp = stamp;
      while (queue.length) {
        const p = queue.pop();
        component.push(p);
        for (const n of p.nbrs)
          if (n.stamp !== stamp && n.cost === Infinity && n.state === S_STATIC && n.b === b) {
            n.stamp = stamp;
            queue.push(n);
          }
      }
      components.push(component);
    }
    let total = 0;
    for (const component of components) {
      let mx = 0, my = 0, mass = 0;
      for (const p of component) {
        mx += p.c[0] * p.mass; my += p.c[1] * p.mass; mass += p.mass;
        this.removeStatic(p);
        p.b = null;
        this.piecesDetached++;
      }
      total += mass;
      // Tip over away from the building.
      let dx = mx / Math.max(1e-6, mass) - b.center[0], dy = my / Math.max(1e-6, mass) - b.center[1];
      const len = Math.hypot(dx, dy) || 1;
      dx /= len; dy /= len;
      const tip = Math.min(0.35, 0.05 + mass / 400);
      this.makeGroup(component, [0, 0, -0.3 * M], [-dy * tip, dx * tip, 0]);
    }
    this.pendingFacts.collapsedTons += total;
    if (total > 3) {
      this.impact(total / 80);
      if (total > 15) {
        this.sound('Collapse', Math.min(100, 50 + total), 0.75 + Math.random() * 0.2);
        this.dustBudget = Math.max(this.dustBudget, 8);
      }
    }
  }

  /** An overloaded support gives way: it breaks into chunks that fall. */
  crush(p) {
    const chunks = this.fragment(p, -1, 18);
    this.removeStatic(p);
    p.state = S_GONE;
    this.piecesDetached++;
    for (const chunk of chunks) {
      chunk.b = null;
      this.launch(chunk, [rnd(-0.5, 0.5) * M, rnd(-0.5, 0.5) * M, -0.5 * M], 2);
    }
    if (this.dustBudget >= 1) {
      this.dustBudget--;
      this.effect('Dust', p.c[0], p.c[1], p.bb[2]);
    }
    this.sound('Crush', 40, 0.6 + Math.random() * 0.3);
  }

  // ---------------------------------------------------------------- fracture
  static cuts(a, b, n, jitter) {
    const cuts = [a];
    for (let i = 1; i < n; i++) cuts.push(a + ((b - a) * (i + rnd(-jitter, jitter))) / n);
    cuts.push(b);
    return cuts;
  }

  /**
   * Chunks of a piece (or of the local box lo..hi of it), about `size` large
   * (the material's chunk size if size < 0), with irregular, staggered cuts.
   */
  fragment(p, size, maxCount, lo, hi) {
    lo = lo || [-p.h[0], -p.h[1], -p.h[2]];
    hi = hi || [p.h[0], p.h[1], p.h[2]];
    if (size < 0) size = p.material.chunk * M;
    const ext = [hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]];
    const axes = [0, 1, 2].sort((a, b) => ext[b] - ext[a]);
    const [a0, a1, a2] = axes;
    const count = (s) => Math.max(1, Math.round(ext[a0] / s)) * Math.max(1, Math.round(ext[a1] / s)) * Math.max(1, Math.round(ext[a2] / (s * 1.4)));
    while (count(size) > maxCount) size *= 1.2;
    const n1 = Math.max(1, Math.round(ext[a1] / size)), n2 = Math.max(1, Math.round(ext[a2] / (size * 1.4)));
    const n0 = Math.max(1, Math.round(ext[a0] / size));
    const cuts1 = DestructionWorld.cuts(lo[a1], hi[a1], n1, 0.3);
    const cuts2 = DestructionWorld.cuts(lo[a2], hi[a2], n2, 0.2);
    const parts = [];
    const blo = [0, 0, 0], bhi = [0, 0, 0];
    for (let i1 = 0; i1 < n1; i1++)
      for (let i2 = 0; i2 < n2; i2++) {
        // Every row has its own cuts: the chunks are staggered like masonry.
        const cuts0 = DestructionWorld.cuts(lo[a0], hi[a0], n0, 0.35);
        for (let i0 = 0; i0 < n0; i0++) {
          blo[a0] = cuts0[i0]; bhi[a0] = cuts0[i0 + 1];
          blo[a1] = cuts1[i1]; bhi[a1] = cuts1[i1 + 1];
          blo[a2] = cuts2[i2]; bhi[a2] = cuts2[i2 + 1];
          parts.push(p.sub(blo, bhi));
        }
      }
    return parts;
  }

  /**
   * A hole in a large piece: the piece is split around the hole, the hole is
   * split into chunks; the chunks close to the blast are returned in `ejected`.
   */
  carveHole(p, point, radius, blast, blastRadius, kept, ejected) {
    const l = p.toLocal(point, [0, 0, 0]);
    const h = p.h;
    const w = h[0] <= h[1] && h[0] <= h[2] ? 0 : h[1] <= h[2] ? 1 : 2;
    const u = w === 0 ? 1 : 0, v = w === 2 ? 1 : 2;
    const keepMin = 0.15 * M;
    let u0 = clamp(l[u] - radius, -h[u], h[u]), u1 = clamp(l[u] + radius, -h[u], h[u]);
    let v0 = clamp(l[v] - radius, -h[v], h[v]), v1 = clamp(l[v] + radius, -h[v], h[v]);
    if (u0 - -h[u] < keepMin) u0 = -h[u];
    if (h[u] - u1 < keepMin) u1 = h[u];
    if (v0 - -h[v] < keepMin) v0 = -h[v];
    if (h[v] - v1 < keepMin) v1 = h[v];
    const box = (au0, au1, av0, av1) => {
      const lo = [0, 0, 0], hi = [0, 0, 0];
      lo[w] = -h[w]; hi[w] = h[w];
      lo[u] = au0; hi[u] = au1;
      lo[v] = av0; hi[v] = av1;
      return [lo, hi];
    };
    if (u0 > -h[u]) kept.push(p.sub(...box(-h[u], u0, -h[v], h[v])));
    if (u1 < h[u]) kept.push(p.sub(...box(u1, h[u], -h[v], h[v])));
    if (v0 > -h[v]) kept.push(p.sub(...box(u0, u1, -h[v], v0)));
    if (v1 < h[v]) kept.push(p.sub(...box(u0, u1, v1, h[v])));
    const [lo, hi] = box(u0, u1, v0, v1);
    const chunks = this.fragment(p, -1, 48, lo, hi);
    for (const chunk of chunks) {
      const d = Math.hypot(chunk.c[0] - blast[0], chunk.c[1] - blast[1], chunk.c[2] - blast[2]);
      if (d < blastRadius * rnd(0.85, 1.12)) ejected.push(chunk);
      else kept.push(chunk);
    }
  }

  /**
   * A cannon shot: a round hole through the pieces along the shot, from the
   * impact point to `depth` behind it. Light things are knocked away,
   * glass shatters. Returns the number of pieces hit.
   */
  punch(point, dir, radius, depth) {
    const R = radius;
    const start = [point[0] - dir[0] * 0.1 * M, point[1] - dir[1] * 0.1 * M, point[2] - dir[2] * 0.1 * M];
    const end = [point[0] + dir[0] * depth, point[1] + dir[1] * depth, point[2] + dir[2] * depth];
    const samples = [];
    for (let k = 0; k <= 6; k++) {
      const a = k / 6;
      samples.push([start[0] + (end[0] - start[0]) * a, start[1] + (end[1] - start[1]) * a, start[2] + (end[2] - start[2]) * a]);
    }
    const hits = [];
    this.hash.query(Math.min(start[0], end[0]) - R, Math.min(start[1], end[1]) - R, Math.min(start[2], end[2]) - R,
      Math.max(start[0], end[0]) + R, Math.max(start[1], end[1]) + R, Math.max(start[2], end[2]) + R, (p) => {
        if (p.state !== S_STATIC) return;
        let best = Infinity, at = null;
        for (const sample of samples) {
          const d = p.distanceTo(sample, null);
          if (d < best) { best = d; at = sample; }
        }
        if (best < R * 0.95) hits.push({ p, at });
      });
    const push = [dir[0] * 6 * M, dir[1] * 6 * M, dir[2] * 6 * M + 1 * M];
    let count = 0;
    for (const { p, at } of hits) {
      if (p.state !== S_STATIC) continue;
      count++;
      const kind = p.material.kind;
      if (kind === 'glass') {
        this.shatter(p, [point[0] - dir[0] * 40, point[1] - dir[1] * 40, point[2] - dir[2] * 40]);
        continue;
      }
      const light = kind === 'furn' || kind === 'light' || kind === 'frame' || kind === 'sign' || kind === 'awning';
      if (light || p.maxHalf < R) {
        this.removeStatic(p);
        if (p.b) this.piecesDetached++;
        p.b = null;
        this.launch(p, [push[0] + rnd(-1, 1) * M, push[1] + rnd(-1, 1) * M, push[2] + rnd(0, 1) * M], 6);
        continue;
      }
      const removed = this.roundHole(p, at, dir, R);
      if (!removed) continue;
      // The material of the hole flies through, in small chunks.
      const area = removed.area / (M * M);
      const chunks = clamp(Math.round(area * 30), 4, 16);
      for (let i = 0; i < chunks; i++) {
        const a = Math.random() * Math.PI * 2, r = Math.sqrt(Math.random()) * R;
        const c = [at[0] + removed.u[0] * Math.cos(a) * r + removed.v[0] * Math.sin(a) * r,
          at[1] + removed.u[1] * Math.cos(a) * r + removed.v[1] * Math.sin(a) * r,
          at[2] + removed.u[2] * Math.cos(a) * r + removed.v[2] * Math.sin(a) * r];
        const s = rnd(0.04, 0.11) * M;
        // Most of it goes through; some spalls back toward the shooter.
        const back = Math.random() < 0.25 ? -0.4 : 1;
        const speed = rnd(3, 9) * M * back;
        this.addParticle({ c, h: [s, s * rnd(0.6, 1), s * rnd(0.5, 0.9)], q: qRandom(), u: [rnd(0, 500), rnd(0, 500), rnd(0, 500)],
          mat: p.mat, faces: 0, col: p.col, heat: 0 },
        [dir[0] * speed + rnd(-1.5, 1.5) * M, dir[1] * speed + rnd(-1.5, 1.5) * M, dir[2] * speed + rnd(0, 2) * M],
        [rnd(-9, 9), rnd(-9, 9), rnd(-9, 9)]);
      }
    }
    return count;
  }

  /**
   * Remove a disc of radius R from a piece, through its whole thickness along
   * the axis closest to the shot. The rest of the piece is split in
   * horizontal bands around the hole, of a width that follows the circle.
   * Returns the removed area and the axes of the hole (world), or null.
   */
  roundHole(p, point, dir, R) {
    const l = p.toLocal(point, [0, 0, 0]);
    const ld = dir.slice();
    if (p.q) qRot(qConj(p.q), ld, ld);
    const h = p.h;
    const w = Math.abs(ld[0]) >= Math.abs(ld[1]) && Math.abs(ld[0]) >= Math.abs(ld[2]) ? 0 : Math.abs(ld[1]) >= Math.abs(ld[2]) ? 1 : 2;
    // Bands are horizontal when the hole is in a wall.
    const v = w === 2 ? 1 : 2, u = 3 - w - v;
    const cu = l[u], cv = l[v];
    if (Math.abs(cu) > h[u] + R * 0.9 || Math.abs(cv) > h[v] + R * 0.9) return null;
    const min = 0.02 * M;
    const box = (a0, a1, b0, b1) => {
      const lo = [0, 0, 0], hi = [0, 0, 0];
      lo[w] = -h[w]; hi[w] = h[w];
      lo[u] = a0; hi[u] = a1; lo[v] = b0; hi[v] = b1;
      return p.sub(lo, hi);
    };
    const kept = [];
    const v0 = Math.max(-h[v], cv - R), v1 = Math.min(h[v], cv + R);
    if (v0 + h[v] > min) kept.push(box(-h[u], h[u], -h[v], v0));
    if (h[v] - v1 > min) kept.push(box(-h[u], h[u], v1, h[v]));
    let area = 0;
    const bands = clamp(Math.ceil((v1 - v0) / (0.09 * M)), 1, 14);
    for (let i = 0; i < bands; i++) {
      const b0 = v0 + ((v1 - v0) * i) / bands, b1 = v0 + ((v1 - v0) * (i + 1)) / bands;
      const y = (b0 + b1) / 2 - cv;
      // Rough edges: each band is a bit wider or narrower.
      const hw = Math.sqrt(Math.max(0, R * R - y * y)) * rnd(0.86, 1.06);
      const a0 = Math.max(-h[u], cu - hw), a1 = Math.min(h[u], cu + hw);
      if (a1 - a0 < min) {
        kept.push(box(-h[u], h[u], b0, b1));
        continue;
      }
      if (a0 + h[u] > min) kept.push(box(-h[u], a0, b0, b1));
      if (h[u] - a1 > min) kept.push(box(a1, h[u], b0, b1));
      area += (a1 - a0) * (b1 - b0);
    }
    if (p.b) this.piecesDetached++;
    this.replace(p, kept);
    const ua = [0, 0, 0], va = [0, 0, 0];
    ua[u] = 1; va[v] = 1;
    if (p.q) { qRot(p.q, ua, ua); qRot(p.q, va, va); }
    return { area, u: ua, v: va };
  }

  /** Put a loose piece in motion: its own body, or a particle if small. */
  launch(p, v, spin) {
    const w = [rnd(-spin, spin), rnd(-spin, spin), rnd(-spin, spin)];
    if (p.material.kind === 'glass') {
      this.spawnShards(p, v);
      return;
    }
    if (p.maxHalf < MICRO || this.dynamicCount >= this.settings.maxSections) {
      this.spawnMicro(p, v, w);
      return;
    }
    this.makeBody(p, v, w);
  }

  makeBody(p, v, w) {
    const body = this.phys.createBody(this.phys.box(p.h), p.c, p.q, true);
    if (!body) {
      this.spawnMicro(p, v, w);
      return;
    }
    this.phys.setVelocity(body, v, w);
    p.state = S_BODY;
    p.body = body;
    p.group = null;
    p.age = 0;
    p.rest = 0;
    p.lv = v.slice();
    if (!p.q) p.q = [0, 0, 0, 1];
    this.bodies.add(p);
    (p.material.kind === 'glass' ? this.poolGlassMoving : this.poolMoving).add(p);
  }

  /** Several pieces falling as one rigid body, until they hit something. */
  makeGroup(pieces, v, w) {
    if (pieces.length === 1) {
      this.launch(pieces[0], v, 0.5);
      return;
    }
    let mx = 0, my = 0, mz = 0, mass = 0;
    for (const p of pieces) {
      const m = Math.max(1e-3, p.mass);
      mx += p.c[0] * m; my += p.c[1] * m; mz += p.c[2] * m; mass += m;
    }
    const o = [mx / mass, my / mass, mz / mass];
    for (const p of pieces) {
      p.l = [p.c[0] - o[0], p.c[1] - o[1], p.c[2] - o[2]];
      p.lq = p.q ? p.q.slice() : null;
    }
    const shape = this.phys.compound(pieces, 0.02 * M);
    const body = shape && this.phys.createBody(shape, o, null, true);
    if (shape) shape.Release();
    if (!body) {
      for (const p of pieces) this.spawnMicro(p, v, w);
      return;
    }
    this.phys.setVelocity(body, v, w);
    const group = { body, members: pieces, mass, age: 0, rest: 0, c: o, startZ: o[2], q: [0, 0, 0, 1], lv: v.slice(), smokeT: rnd(0, 0.2) };
    for (const p of pieces) {
      p.state = S_GROUP;
      p.group = group;
      p.body = null;
      if (!p.q) p.q = [0, 0, 0, 1];
      (p.material.kind === 'glass' ? this.poolGlassMoving : this.poolMoving).add(p);
    }
    this.groups.add(group);
  }

  /** The pieces of a small section move on their own. */
  releaseGroup(group) {
    const v = [0, 0, 0], w = [0, 0, 0];
    this.phys.readVelocity(group.body, v, w);
    this.phys.removeBody(group.body);
    this.groups.delete(group);
    for (const p of group.members) {
      p.computeBB();
      if (p.pool) p.pool.remove(p);
      p.group = null;
      this.launch(p, this.velocityAt(group, v, w, p.c), 1);
    }
  }

  leaveMotion(p) {
    if (p.pool) p.pool.remove(p);
    if (p.body) {
      this.phys.removeBody(p.body);
      p.body = null;
    }
    this.bodies.delete(p);
    this.hot.delete(p);
    if (p.group) this.removeFromGroup(p);
  }

  /** Take a piece out of its falling section (a pane that shatters, for example). */
  removeFromGroup(p) {
    const group = p.group;
    p.group = null;
    const members = group.members;
    const i = members.indexOf(p);
    if (i < 0) return;
    members[i] = members[members.length - 1];
    members.pop();
    group.mass -= Math.max(1e-3, p.mass);
    if (!members.length) {
      this.phys.removeBody(group.body);
      this.groups.delete(group);
      return;
    }
    // The collision shape is rebuilt at the next update, once for all the pieces removed meanwhile.
    group.shapeDirty = true;
  }

  /** A moving piece stops: it becomes static rubble (or a particle if small). */
  settle(p) {
    this.leaveMotion(p);
    if (p.maxHalf < 0.22 * M) {
      this.spawnMicro(p, [0, 0, 0], [0, 0, 0], true);
      return;
    }
    p.b = null;
    p.anchor = false;
    this.addStatic(p);
  }

  /** A static rubble piece whose support went away moves again. */
  wake(p) {
    if (p.state !== S_STATIC) return;
    this.removeStatic(p);
    if (this.dynamicCount < this.settings.maxSections) this.makeBody(p, [0, 0, -10], [0, 0, 0]);
    else this.spawnMicro(p, [0, 0, 0], [0, 0, 0]);
  }

  breakGroup(group) {
    const body = group.body;
    const v = [0, 0, 0], w = [0, 0, 0];
    this.phys.readVelocity(body, v, w);
    this.phys.removeBody(body);
    this.groups.delete(group);
    const impact = Math.hypot(v[0] - group.lv[0], v[1] - group.lv[1], v[2] - group.lv[2]) / M;
    let minZ = Infinity;
    for (const p of group.members) {
      p.computeBB();
      if (p.bb[2] < minZ) minZ = p.bb[2];
      if (p.pool) p.pool.remove(p);
      p.group = null;
    }
    // Heavy parts crush what they land on (floors pancake).
    if (group.mass > 6) this.impactBelow(group, minZ, impact);
    if (group.mass > 2 && this.dustBudget >= 1) {
      this.dustBudget--;
      this.effect('Dust', group.c[0], group.c[1], minZ);
    }
    // Split into parts of about 2 m; what hit the ground first crumbles.
    const size = (group.members.length > 400 ? 3.2 : 2) * M;
    const cells = new Map();
    const crumbleZ = minZ + 0.6 * M;
    let crumbled = 0;
    for (const p of group.members) {
      if (p.bb[2] < crumbleZ && crumbled < 24 && p.maxHalf > MICRO && SUPPORT_KINDS[p.material.kind]) {
        crumbled++;
        const chunks = this.fragment(p, -1, 8);
        for (const chunk of chunks) {
          const cv = this.velocityAt(group, v, w, chunk.c);
          cv[0] += rnd(-1.5, 1.5) * M; cv[1] += rnd(-1.5, 1.5) * M; cv[2] += rnd(0.5, 2.5) * M;
          this.spawnMicro(chunk, cv, [rnd(-6, 6), rnd(-6, 6), rnd(-6, 6)]);
        }
        p.state = S_GONE;
        continue;
      }
      const key = Math.floor(p.l[0] / size) + Math.floor(p.l[1] / size) * 1000 + Math.floor(p.l[2] / size) * 1000000;
      let list = cells.get(key);
      if (!list) cells.set(key, (list = []));
      list.push(p);
    }
    for (const list of cells.values()) {
      let cx = 0, cy = 0, cz = 0;
      for (const p of list) { cx += p.c[0]; cy += p.c[1]; cz += p.c[2]; }
      const center = [cx / list.length, cy / list.length, cz / list.length];
      const cv = this.velocityAt(group, v, w, center);
      cv[0] += rnd(-0.8, 0.8) * M; cv[1] += rnd(-0.8, 0.8) * M; cv[2] += rnd(0, 1) * M;
      const cw = [w[0] + rnd(-1, 1), w[1] + rnd(-1, 1), w[2] + rnd(-1, 1)];
      if (this.dynamicCount >= this.settings.maxSections) {
        // No more bodies: small parts become particles, large ones stay together.
        if (list.every((p) => p.maxHalf < 0.5 * M)) {
          for (const p of list) this.spawnMicro(p, cv, cw);
          continue;
        }
      }
      this.makeGroup(list, cv, cw);
    }
  }

  velocityAt(group, v, w, point) {
    const rx = point[0] - group.c[0], ry = point[1] - group.c[1], rz = point[2] - group.c[2];
    return [v[0] + (w[1] * rz - w[2] * ry), v[1] + (w[2] * rx - w[0] * rz), v[2] + (w[0] * ry - w[1] * rx)];
  }

  impactBelow(group, minZ, impact) {
    const momentum = group.mass * impact;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const p of group.members) {
      if (p.bb[2] > minZ + 0.8 * M) continue;
      x0 = Math.min(x0, p.bb[0]); y0 = Math.min(y0, p.bb[1]);
      x1 = Math.max(x1, p.bb[3]); y1 = Math.max(y1, p.bb[4]);
    }
    const crushed = [];
    this.hash.query(x0, y0, minZ - 0.7 * M, x1, y1, minZ + 0.3 * M, (p) => {
      if (p.state !== S_STATIC || !p.b) return;
      const m = p.material;
      if (momentum > m.res * p.mass * 18 + 25) crushed.push(p);
    });
    for (const p of crushed.slice(0, 12)) if (p.state === S_STATIC) this.crush(p);
  }

  /** Glass breaks into shards. */
  shatter(p, from) {
    if (p.state === S_GONE) return;
    if (p.state === S_STATIC) this.removeStatic(p);
    else this.leaveMotion(p);
    p.state = S_GONE;
    this.piecesDetached++;
    const v = [0, 0, -0.5 * M];
    if (from) {
      const d = Math.hypot(p.c[0] - from[0], p.c[1] - from[1], p.c[2] - from[2]) || 1;
      const speed = clamp(12 - d / M, 2, 10) * M;
      v[0] = ((p.c[0] - from[0]) / d) * speed; v[1] = ((p.c[1] - from[1]) / d) * speed; v[2] = ((p.c[2] - from[2]) / d) * speed;
    }
    this.spawnShards(p, v);
  }

  spawnShards(p, v) {
    const area = (4 * Math.max(p.h[0] * p.h[1], p.h[0] * p.h[2], p.h[1] * p.h[2])) / (M * M);
    const count = clamp(Math.round(area * 10), 3, 22);
    const thin = p.minHalf;
    for (let i = 0; i < count; i++) {
      const local = [rnd(-1, 1) * p.h[0], rnd(-1, 1) * p.h[1], rnd(-1, 1) * p.h[2]];
      const c = p.toWorld(local, [0, 0, 0]);
      const s = rnd(0.04, 0.16) * M;
      const shard = { c, h: [s, s * rnd(0.4, 1), Math.max(0.4, thin)], q: qRandom(), u: [0, 0, 0], mat: p.mat, faces: ALL_SKIN, col: null, heat: 0 };
      this.addParticle(shard, [v[0] + rnd(-1.5, 1.5) * M, v[1] + rnd(-1.5, 1.5) * M, v[2] + rnd(-0.5, 2) * M], [rnd(-9, 9), rnd(-9, 9), rnd(-9, 9)]);
    }
  }

  // ---------------------------------------------------------------- particles
  /** A small piece flies as a particle: it lands on what is below it, without colliding. */
  spawnMicro(p, v, w, resting) {
    const particle = { c: p.c.slice(), h: p.h.slice(), q: p.q ? p.q.slice() : qRandom(), u: p.u, mat: p.mat,
      faces: p.faces, col: p.col, heat: p.heat };
    if (p.state !== S_GONE) p.state = S_GONE;
    if (resting) {
      particle.v = [0, 0, 0];
      particle.w = [0, 0, 0];
      this.floorAt(particle.c, particle);
      if (particle.c[2] - this.particleBottom(particle) <= particle.floorZ + 2) {
        this.restParticle(particle);
        return;
      }
    }
    this.addParticle(particle, v, w);
  }

  particleBottom(m) {
    return Math.min(m.h[0], m.h[1], m.h[2]);
  }

  addParticle(m, v, w) {
    if (this.flying.length >= this.settings.maxFlying) {
      const old = this.flying.shift();
      this.poolFly.remove(old);
    }
    m.v = v.slice();
    m.w = w ? w.slice() : [0, 0, 0];
    m.floorT = 0;
    m.floorZ = -Infinity;
    m.restOn = null;
    m.bounces = 0;
    this.flying.push(m);
    this.poolFly.add(m);
  }

  /** Height of what is under a point: the ground or the top of a static piece. */
  floorAt(c, out) {
    let best = this.groundAt(c[0], c[1]);
    let on = null;
    const top = c[2] + 2;
    this.hash.query(c[0], c[1], best, c[0], c[1], top, (p) => {
      if (p.state !== S_STATIC || p.material.kind === 'glass') return;
      const bb = p.bb;
      if (c[0] < bb[0] || c[0] > bb[3] || c[1] < bb[1] || c[1] > bb[4]) return;
      if (bb[5] <= top && bb[5] > best) {
        best = bb[5];
        on = p;
      }
    });
    out.floorZ = best;
    out.restOn = on;
  }

  restParticle(m) {
    this.poolFly.remove(m);
    m.c[2] = m.floorZ + this.particleBottom(m) * 0.8;
    m.v[0] = m.v[1] = m.v[2] = 0;
    if (m.restOn) (m.restOn.microOn || (m.restOn.microOn = [])).push(m);
    this.resting.add(m);
    this.poolRest.add(m);
    if (this.resting.size > this.settings.maxResting) {
      const oldest = this.resting.values().next().value;
      this.resting.delete(oldest);
      this.poolRest.remove(oldest);
    }
  }

  relaunchMicro(list) {
    for (const m of list) {
      if (!this.resting.has(m)) continue;
      this.resting.delete(m);
      this.poolRest.remove(m);
      this.addParticle(m, [rnd(-0.3, 0.3) * M, rnd(-0.3, 0.3) * M, 0], [rnd(-2, 2), rnd(-2, 2), 0]);
    }
  }

  updateParticles(dt) {
    const drag = 1 - 0.25 * dt;
    let write = 0;
    const flying = this.flying;
    for (let i = 0; i < flying.length; i++) {
      const m = flying[i];
      const v = m.v;
      v[2] -= GRAVITY * dt;
      v[0] *= drag; v[1] *= drag;
      m.c[0] += v[0] * dt; m.c[1] += v[1] * dt; m.c[2] += v[2] * dt;
      const w = m.w;
      const speed = Math.hypot(w[0], w[1], w[2]);
      if (speed > 1e-3) {
        const dq = qAxis(w[0] / speed, w[1] / speed, w[2] / speed, speed * dt);
        m.q = qNormalize(qMul(dq, m.q));
      }
      if (m.heat > 0) {
        m.heat = Math.max(0, m.heat - dt * 0.7);
        this.poolFly.writeHeat(m);
      }
      m.floorT -= dt;
      if (m.floorT <= 0) {
        m.floorT = 0.07 + Math.random() * 0.05;
        this.floorAt(m.c, m);
      }
      const bottom = this.particleBottom(m);
      if (m.c[2] - bottom <= m.floorZ) {
        if (v[2] < -2.5 * M && m.bounces < 2) {
          m.bounces++;
          m.c[2] = m.floorZ + bottom;
          v[2] *= -0.3; v[0] *= 0.5; v[1] *= 0.5;
          w[0] *= 0.5; w[1] *= 0.5; w[2] *= 0.5;
        } else {
          this.restParticle(m);
          continue;
        }
      }
      if (m.c[2] < -400) {
        this.poolFly.remove(m);
        continue;
      }
      this.poolFly.writeTransform(m);
      flying[write++] = m;
    }
    flying.length = write;
  }

  // ---------------------------------------------------------------- motion
  updateBodies(dt) {
    const v = _v, w = _w;
    for (const p of this.bodies) {
      this.phys.readTransform(p.body, p.c, p.q);
      this.phys.readVelocity(p.body, v, w);
      p.age += dt;
      const dv = Math.hypot(v[0] - p.lv[0], v[1] - p.lv[1], v[2] - p.lv[2]);
      p.lv[0] = v[0]; p.lv[1] = v[1]; p.lv[2] = v[2];
      if (p.c[2] < -400) {
        this.leaveMotion(p);
        p.state = S_GONE;
        continue;
      }
      if (p.heat > 0) {
        p.heat = Math.max(0, p.heat - dt * 0.6);
        p.pool.writeHeat(p);
      }
      if (p.age > 0.1 && dv > IMPACT_SINGLE) {
        if (p.material.kind === 'glass') {
          this.shatter(p, null);
          continue;
        }
        if (p.maxHalf > p.material.chunk * M * 1.4) {
          // A large piece hitting hard breaks in a few pieces.
          this.leaveMotion(p);
          p.state = S_GONE;
          for (const part of this.fragment(p, p.maxHalf * 0.9, 6)) {
            part.b = null;
            this.launch(part, [v[0] + rnd(-1, 1) * M, v[1] + rnd(-1, 1) * M, v[2] * 0.3 + rnd(0, 1) * M], 3);
          }
          continue;
        }
      }
      const slow = Math.hypot(v[0], v[1], v[2]) < 0.25 * M && Math.hypot(w[0], w[1], w[2]) < 0.6;
      p.rest = slow ? p.rest + dt : 0;
      if (p.rest > 0.35 || p.age > 14 || !p.body.IsActive()) {
        this.settle(p);
        continue;
      }
      p.pool.writeTransform(p);
    }
    // Too many bodies: the slowest ones settle (they are resting, or almost).
    if (this.dynamicCount > this.settings.maxSections) {
      const candidates = Array.from(this.bodies).filter((p) => p.age > 0.5).sort((a, b) => a.rest - b.rest);
      let excess = this.dynamicCount - this.settings.maxSections;
      for (const p of candidates) {
        if (excess-- <= 0) break;
        if (p.rest > 0) this.settle(p);
        else {
          this.leaveMotion(p);
          this.spawnMicro(p, p.lv, [0, 0, 0]);
        }
      }
    }
  }

  updateGroups(dt) {
    const v = _v, w = _w, t = _t;
    for (const group of this.groups) {
      if (group.shapeDirty) {
        group.shapeDirty = false;
        const shape = this.phys.compound(group.members, 0.02 * M);
        if (shape) {
          this.phys.setShape(group.body, shape);
          shape.Release();
        }
      }
      this.phys.readTransform(group.body, group.c, group.q);
      this.phys.readVelocity(group.body, v, w);
      group.age += dt;
      const dv = Math.hypot(v[0] - group.lv[0], v[1] - group.lv[1], v[2] - group.lv[2]);
      const q = group.q;
      for (const p of group.members) {
        qRot(q, p.l, t);
        p.c[0] = group.c[0] + t[0]; p.c[1] = group.c[1] + t[1]; p.c[2] = group.c[2] + t[2];
        if (p.lq) {
          const r = qMul(q, p.lq);
          p.q[0] = r[0]; p.q[1] = r[1]; p.q[2] = r[2]; p.q[3] = r[3];
        } else {
          p.q[0] = q[0]; p.q[1] = q[1]; p.q[2] = q[2]; p.q[3] = q[3];
        }
        p.pool.writeTransform(p);
      }
      // A heavy falling section trails smoke and dust.
      group.smokeT -= dt;
      if (group.smokeT <= 0 && group.mass > 1.5 && Math.hypot(v[0], v[1], v[2]) > 1.5 * M && this.smokeBudget >= 1) {
        this.smokeBudget--;
        group.smokeT = rnd(0.3, 0.5) / Math.min(2, Math.sqrt(group.mass / 4));
        const p = group.members[Math.floor(Math.random() * group.members.length)];
        this.effect('DebrisSmoke', p.c[0], p.c[1], p.c[2]);
      }
      if (group.age > 0.1 && dv > IMPACT_GROUP) {
        this.breakGroup(group);
        continue;
      }
      group.lv[0] = v[0]; group.lv[1] = v[1]; group.lv[2] = v[2];
      if (group.c[2] < -600) {
        this.phys.removeBody(group.body);
        this.groups.delete(group);
        for (const p of group.members) {
          if (p.pool) p.pool.remove(p);
          p.state = S_GONE;
        }
        continue;
      }
      const slow = Math.hypot(v[0], v[1], v[2]) < 0.3 * M && Math.hypot(w[0], w[1], w[2]) < 0.5;
      group.rest = slow ? group.rest + dt : 0;
      // A section that stops before it has fallen is wedged in what stands
      // around it: it breaks instead of staying in the air.
      const wedged = group.rest > 0.25 && group.startZ - group.c[2] < 0.5 * M;
      if (wedged || group.rest > 0.5 || group.age > 12 || !group.body.IsActive()) {
        if (group.startZ - group.c[2] < 0.5 * M && group.members.length > 1) {
          if (group.members.length > 12) this.breakGroup(group);
          else this.releaseGroup(group);
          continue;
        }
        this.phys.removeBody(group.body);
        this.groups.delete(group);
        for (const p of group.members) {
          if (p.pool) p.pool.remove(p);
          p.group = null;
          p.b = null;
          p.anchor = false;
          if (p.maxHalf < 0.22 * M) this.spawnMicro(p, [0, 0, 0], [0, 0, 0], true);
          else this.addStatic(p);
        }
      }
    }
  }

  updateHeat(dt) {
    for (const p of this.hot) {
      p.heat = Math.max(0, p.heat - dt * 0.45);
      if (p.pool) p.pool.writeHeat(p);
      if (p.heat <= 0) this.hot.delete(p);
    }
  }

  // ---------------------------------------------------------------- queries
  /**
   * Nearest hit of a ray on pieces, cars and the ground.
   * @returns {{t: number, x: number, y: number, z: number, nx: number, ny: number, nz: number,
   *   kind: string, piece?: Piece, axis?: number, sign?: number, car?: any} | null}
   */
  raycast(ox, oy, oz, dx, dy, dz, maxT, skipGlass) {
    const o = [ox, oy, oz], d = [dx, dy, dz];
    let best = maxT, bestPiece = null, axis = 0, sign = 0;
    const hash = this.hash;
    const cell = hash.cell;
    let ix = Math.floor(ox / cell), iy = Math.floor(oy / cell), iz = Math.floor(oz / cell);
    const sx = dx > 0 ? 1 : -1, sy = dy > 0 ? 1 : -1, sz = dz > 0 ? 1 : -1;
    const ddx = Math.abs(dx) > 1e-9 ? cell / Math.abs(dx) : Infinity;
    const ddy = Math.abs(dy) > 1e-9 ? cell / Math.abs(dy) : Infinity;
    const ddz = Math.abs(dz) > 1e-9 ? cell / Math.abs(dz) : Infinity;
    let tx = Math.abs(dx) > 1e-9 ? ((ix + (dx > 0 ? 1 : 0)) * cell - ox) / dx : Infinity;
    let ty = Math.abs(dy) > 1e-9 ? ((iy + (dy > 0 ? 1 : 0)) * cell - oy) / dy : Infinity;
    let tz = Math.abs(dz) > 1e-9 ? ((iz + (dz > 0 ? 1 : 0)) * cell - oz) / dz : Infinity;
    const stamp = ++hash.stamp;
    for (let i = 0; i < 600; i++) {
      const list = hash.map.get(hash.key(ix, iy, iz));
      if (list) {
        for (let k = 0; k < list.length; k++) {
          const p = list[k];
          if (p.stamp === stamp) continue;
          p.stamp = stamp;
          if (skipGlass && p.material.kind === 'glass') continue;
          const t = rayPiece(p, o, d, best, _hit);
          if (t < best) {
            best = t; bestPiece = p; axis = _hit[1]; sign = _hit[2];
          }
        }
      }
      const next = Math.min(tx, ty, tz);
      if (best <= next || next > maxT) break;
      if (tx <= ty && tx <= tz) { ix += sx; tx += ddx; }
      else if (ty <= tz) { iy += sy; ty += ddy; }
      else { iz += sz; tz += ddz; }
    }
    // Moving pieces.
    const testMoving = (p) => {
      const rx = p.c[0] - ox, ry = p.c[1] - oy, rz = p.c[2] - oz;
      const along = rx * dx + ry * dy + rz * dz;
      const r2 = p.h[0] * p.h[0] + p.h[1] * p.h[1] + p.h[2] * p.h[2];
      if (along < -Math.sqrt(r2) || along > best + Math.sqrt(r2)) return;
      if (rx * rx + ry * ry + rz * rz - along * along > r2) return;
      if (skipGlass && p.material.kind === 'glass') return;
      const t = rayPiece(p, o, d, best, _hit);
      if (t < best) {
        best = t; bestPiece = p; axis = _hit[1]; sign = _hit[2];
      }
    };
    for (const p of this.bodies) testMoving(p);
    for (const group of this.groups) {
      const rx = group.c[0] - ox, ry = group.c[1] - oy, rz = group.c[2] - oz;
      const along = rx * dx + ry * dy + rz * dz;
      if (along < -2000 || along > best + 2000) continue;
      for (const p of group.members) testMoving(p);
    }
    let result = null;
    if (bestPiece) {
      const n = [0, 0, 0];
      n[axis] = sign;
      if (bestPiece.q) qRot(bestPiece.q, n, n);
      result = { t: best, x: ox + dx * best, y: oy + dy * best, z: oz + dz * best, nx: n[0], ny: n[1], nz: n[2],
        kind: 'piece', piece: bestPiece, axis, sign };
    }
    const boxHit = (box, kind, extra) => {
      const t = rayPiece(box, o, d, best, _hit);
      if (t >= best) return;
      best = t;
      const n = [0, 0, 0];
      n[_hit[1]] = _hit[2];
      if (box.q) qRot(box.q, n, n);
      result = Object.assign({ t, x: ox + dx * t, y: oy + dy * t, z: oz + dz * t, nx: n[0], ny: n[1], nz: n[2], kind }, extra);
    };
    const box = { c: [0, 0, 0], h: [0, 0, 0], q: null };
    for (const wreckable of this.wreckables) {
      if (wreckable.wrecked) continue;
      const obj = wreckable.obj;
      box.c[0] = obj.getCenterXInScene(); box.c[1] = obj.getCenterYInScene(); box.c[2] = obj.getCenterZInScene();
      box.h[0] = obj.getWidth() * 0.42; box.h[1] = obj.getHeight() * 0.42; box.h[2] = obj.getDepth() * 0.42;
      box.q = obj.getAngle() ? qAxis(0, 0, 1, obj.getAngle() * DEG) : null;
      boxHit(box, 'object', { wreckable });
    }
    for (const solid of this.solids) boxHit(solid, solid.kind, null);
    if (dz < -1e-6) {
      const t = -oz / dz;
      if (t > 0 && t < best) result = { t, x: ox + dx * t, y: oy + dy * t, z: 0, nx: 0, ny: 0, nz: 1, kind: 'ground' };
    }
    return result;
  }
}
