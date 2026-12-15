// ---------------------------------------------------------------- structures, damage and frame
Object.assign(DestructionWorld.prototype, {
  // ---------------------------------------------------------------- structures
  /**
   * Add a destructible structure: its pieces stand, are simulated and break.
   * @param {string} name Name of the building (given back when it is demolished).
   * @param {Piece[]} pieces
   * @param {number[]} center Center of its base (x, y), toward which nothing tips.
   * @param {number} baseZ Pieces at this height stand on the ground.
   * @param {boolean} [isBuilding] False for a smaller structure (a wall, a crate): it is not counted in the
   * buildings, and is not reported as a demolished building.
   */
  addBuilding(name, pieces, center, baseZ, isBuilding = true) {
    this.init();
    const b = { name, pieces: new Set(), dirty: false, solveTimer: 0, capsReady: false, standing: 0, massInit: 0,
      down: false, center, baseZ, isBuilding };
    if (this.editorMode) return b;
    for (const p of pieces) {
      p.b = b;
      this.addStatic(p);
      p.anchor = p.bb[2] <= baseZ + 1;
    }
    for (const p of pieces) this.link(p);
    this.buildings.push(b);
    this.solve(b);
    // What could not stand (a lamp without a ceiling) has fallen: the rest is the building.
    b.massInit = b.standing;
    this.piecesTotal += b.pieces.size;
    this.lastTons = this.getTons();
    this.structuresChanged = true;
    return b;
  },

  /** Remove what still stands of a destructible structure (what fell stays). */
  removeBuilding(b) {
    if (this.disposed) return;
    const index = this.buildings.indexOf(b);
    if (index < 0) return;
    for (const p of Array.from(b.pieces)) {
      this.removeStatic(p);
      p.state = S_GONE;
    }
    this.buildings.splice(index, 1);
    if (b.down && b.isBuilding) this.buildingsDown--;
    this.lastTons = this.getTons();
  },

  /**
   * Add a structure that is only drawn: it never breaks. Its pieces are drawn by the meshes of the cell of
   * the scene they are in, uploaded once.
   * @param {Piece[]} pieces
   * @param {{c: number[], h: number[], q: number[] | null} | null} box A box around it: rays stop on it.
   * @param {boolean} collide The box is also a static physics body (characters walk against it).
   */
  addBackdrop(pieces, box, collide) {
    this.init();
    const handle = { pieces, solid: null, body: null };
    for (const p of pieces) {
      p.state = S_STATIC;
      const bb = p.computeBB();
      const chunk = this.backdropChunk((bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2);
      (p.material.kind === 'glass' ? chunk.glass : chunk.solid).add(p);
    }
    if (box) {
      handle.solid = { c: box.c, h: box.h, q: box.q, kind: 'backdrop' };
      this.solids.add(handle.solid);
      if (collide && this.phys) {
        const shape = this.phys.box(box.h);
        handle.body = this.phys.createBody(shape, box.c, box.q, false);
      }
    }
    this.backdropPieces += pieces.length;
    for (const pool of this.pools) pool.flush();
    return handle;
  },

  removeBackdrop(handle) {
    if (this.disposed) return;
    for (const p of handle.pieces) if (p.pool) p.pool.remove(p);
    if (handle.solid) this.solids.delete(handle.solid);
    if (handle.body) this.phys.removeBody(handle.body);
    this.backdropPieces -= handle.pieces.length;
    handle.pieces = [];
    for (const pool of this.pools) pool.flush();
  },

  /**
   * In the scene editor: draw pieces in meshes of their own, children of a Three.js object (usually the one of
   * the object they belong to, so that the editor picks and moves the object when they are clicked or dragged).
   * The pieces are in the coordinates of the returned group.
   * @param {THREE.Object3D} parent
   * @param {Piece[]} pieces
   * @returns {{group: THREE.Group, dispose: () => void}}
   */
  createPreview(parent, pieces) {
    this.init();
    const r = gdjs.__destruction.render;
    const glassPieces = pieces.filter((p) => p.material.kind === 'glass');
    const group = new THREE.Group();
    const solid = new InstancePool(group, r.box, r.pieceMaterial, Math.max(1, pieces.length - glassPieces.length), false);
    const glass = new InstancePool(group, r.box, r.glassMaterial, Math.max(1, glassPieces.length), false);
    for (const p of pieces) {
      p.state = S_STATIC;
      (p.material.kind === 'glass' ? glass : solid).add(p);
    }
    for (const pool of [solid, glass]) {
      pool.culled = true;
      pool.flush();
    }
    parent.add(group);
    return {
      group,
      dispose() {
        group.removeFromParent();
        solid.dispose();
        glass.dispose();
      },
    };
  },

  /** A box debris lands on and rays stop on (a sidewalk, a floor): [x0, y0, x1, y1, z of its top]. */
  addGround(area, box) {
    this.ground.push(area);
    const solid = { c: box.c, h: box.h, q: box.q, kind: 'ground' };
    this.solids.add(solid);
    return { area, solid };
  },

  removeGround(handle) {
    if (this.disposed) return;
    const index = this.ground.indexOf(handle.area);
    if (index >= 0) this.ground.splice(index, 1);
    this.solids.delete(handle.solid);
  },

  /**
   * Make a 3D box object destructible: it becomes pieces of a material, in parts of about partSize meters
   * that can break apart. The object itself is hidden (it stays in the scene, as a handle).
   */
  makeDestructible(obj, materialId, partSize) {
    const w = obj.getWidth(), h = obj.getHeight(), d = obj.getDepth();
    const center = [obj.getCenterXInScene(), obj.getCenterYInScene(), obj.getZ() + d / 2];
    const whole = new Piece(materialId, center, [w / 2, h / 2, d / 2]);
    if (obj.getAngle()) whole.q = qAxis(0, 0, 1, obj.getAngle() * DEG);
    if (obj.getColor) {
      const [r, g, b] = obj.getColor().split(';').map((v) => Number(v) / 255);
      if (r < 1 || g < 1 || b < 1) whole.col = linear(new THREE.Color(r, g, b).getHex());
    }
    const part = Math.max(0.2, partSize || 2) * M;
    const n = [Math.max(1, Math.round(w / part)), Math.max(1, Math.round(h / part)), Math.max(1, Math.round(d / part))];
    const parts = [];
    for (let i = 0; i < n[0]; i++)
      for (let j = 0; j < n[1]; j++)
        for (let k = 0; k < n[2]; k++)
          parts.push(whole.sub(
            [-w / 2 + (w * i) / n[0], -h / 2 + (h * j) / n[1], -d / 2 + (d * k) / n[2]],
            [-w / 2 + (w * (i + 1)) / n[0], -h / 2 + (h * (j + 1)) / n[1], -d / 2 + (d * (k + 1)) / n[2]]));
    for (const p of parts) p.faces = ALL_SKIN;
    const baseZ = Math.max(this.groundAt(center[0], center[1]), obj.getZ());
    return this.addBuilding(obj.getName(), parts, [center[0], center[1]], baseZ, false);
  },

  getBuildingsCount() {
    return this.buildings.filter((b) => b.isBuilding).length;
  },

  getTons() {
    let tons = 0;
    for (const b of this.buildings) tons += Math.max(0, b.massInit - b.standing);
    return tons;
  },

  getStandingPieces() {
    let count = 0;
    for (const b of this.buildings) count += b.pieces.size;
    return count;
  },

  getMovingPieces() {
    return this.poolMoving.count + this.poolGlassMoving.count;
  },

  // ---------------------------------------------------------------- effects
  /**
   * Create each effect once, under the ground: their shaders compile now
   * instead of at the first explosion.
   */
  prewarmEffects() {
    this.prewarm = [];
    for (const kind of Object.keys(this.settings.effects)) {
      const obj = this.effect(kind, 0, 0, -400);
      if (obj) this.prewarm.push(obj);
    }
  },

  removePrewarmedEffects() {
    if (!this.prewarm) return;
    for (const obj of this.prewarm) obj.deleteFromScene();
    this.prewarm = null;
  },

  // ---------------------------------------------------------------- rays
  /**
   * A ray from the events. glassMode: 'stop' (glass stops it), 'ignore' (it goes through glass) or 'shatter'
   * (the glass on its way shatters and it goes on).
   * @returns {object | null} The hit, also kept for the expressions.
   */
  castRay(o, d, maxDistance, glassMode) {
    this.init();
    const len = Math.hypot(d[0], d[1], d[2]) || 1;
    const dx = d[0] / len, dy = d[1] / len, dz = d[2] / len;
    let hit = this.raycast(o[0], o[1], o[2], dx, dy, dz, maxDistance, glassMode === 'ignore');
    for (let k = 0; k < 8 && glassMode === 'shatter' && hit && hit.piece && hit.piece.material.kind === 'glass'; k++) {
      this.shatter(hit.piece, [hit.x - dx * 40, hit.y - dy * 40, hit.z - dz * 40]);
      hit = this.raycast(o[0], o[1], o[2], dx, dy, dz, maxDistance, false);
    }
    this.lastRay = hit;
    this.lastRayEnd = hit ? [hit.x, hit.y, hit.z] : [o[0] + dx * maxDistance, o[1] + dy * maxDistance, o[2] + dz * maxDistance];
    return hit;
  },

  // ---------------------------------------------------------------- blasts
  /**
   * A blast: a hole in what it reaches, debris thrown away, wreckable objects
   * pushed and damaged.
   * @param {number[]} c Center of the blast.
   * @param {number} radius Radius of the hole in concrete (scene units).
   * @param {number} power 1 for a rocket, 2 for a demolition charge: speed of the debris, damage, shake.
   */
  explode(c, radius, power) {
    this.init();
    if (this.editorMode) return;
    const [x, y, z] = c;
    power = Math.max(0.1, power || 1);
    this.pendingFacts.explosions.push({ x, y, z, radius, power });
    this.impact(0.6 * power);
    this.effect('Explosion', x, y, z);
    this.effect('ExplosionSmoke', x, y, z);
    if (this.time - this.lastExplosionSoundTime > 0.06) {
      this.lastExplosionSoundTime = this.time;
      // A list of sounds separated by commas: one of them, at random.
      const names = this.settings.sounds.Explosion.split(',').map((name) => name.trim()).filter(Boolean);
      if (names.length) {
        const name = names[Math.floor(Math.random() * names.length)];
        gdjs.evtTools.sound.playSound(this.scene, name, false, 75 + 15 * (power - 1), 0.85 + Math.random() * 0.25);
      }
    }
    this.dustBudget = Math.max(this.dustBudget, 4);
    const reach = radius * 3;
    const near = [];
    this.hash.query(x - reach, y - reach, z - reach, x + reach, y + reach, z + reach, (p) => {
      if (p.state === S_STATIC) near.push(p);
    });
    const closest = [0, 0, 0];
    const ejected = [];
    for (const p of near) {
      if (p.state !== S_STATIC) continue;
      const m = p.material;
      const d = p.distanceTo(c, closest);
      if (m.kind === 'glass') {
        if (d < radius * 2.6) this.shatter(p, c);
        continue;
      }
      const reachOf = radius / Math.sqrt(m.res);
      if (d >= reachOf) {
        // The shock wave knocks light things loose.
        const light = m.kind === 'furn' || m.kind === 'light' || m.kind === 'awning' || m.kind === 'frame' || m.kind === 'sign' || !p.b;
        if (light && d < reachOf * 1.8 && p.mass < 2) {
          this.removeStatic(p);
          if (p.b) this.piecesDetached++;
          p.b = null;
          ejected.push(p);
        }
        continue;
      }
      const hole = Math.sqrt(reachOf * reachOf - d * d);
      const kept = [];
      if (p.maxHalf < hole * 1.1 || p.maxHalf < m.chunk * M * 1.5 || !p.b) {
        // Inside the blast: the whole piece breaks, the closest chunks fly.
        for (const chunk of this.fragment(p, -1, p.b ? 30 : 10)) {
          const dc = Math.hypot(chunk.c[0] - x, chunk.c[1] - y, chunk.c[2] - z);
          if (!p.b || dc < reachOf * rnd(0.8, 1.15)) ejected.push(chunk);
          else kept.push(chunk);
        }
      } else {
        this.carveHole(p, closest, hole, c, reachOf, kept, ejected);
      }
      if (p.b) this.piecesDetached++;
      this.replace(p, kept);
    }
    const speedFactor = 0.85 + 0.15 * power;
    for (const p of ejected) {
      p.b = null;
      const dx = p.c[0] - x, dy = p.c[1] - y, dz = p.c[2] - z;
      const d = Math.hypot(dx, dy, dz) || 1;
      const f = clamp(1 - d / (radius * 2), 0, 1);
      const speed = (4 + 13 * f) * M * speedFactor;
      this.launch(p, [(dx / d) * speed + rnd(-1, 1) * M, (dy / d) * speed + rnd(-1, 1) * M, (dz / d) * speed + rnd(1, 3) * M], 7);
    }
    // Fine dust and gravel.
    const heat = clamp((power - 1) * 0.4, 0, 0.4);
    for (let i = 0; i < 26; i++) {
      const s = rnd(0.03, 0.08) * M;
      const a = Math.random() * Math.PI * 2, e = rnd(-0.3, 1);
      const speed = rnd(4, 12) * M;
      this.addParticle({ c: [x + rnd(-1, 1) * radius * 0.3, y + rnd(-1, 1) * radius * 0.3, z + rnd(-1, 1) * radius * 0.3],
        h: [s, s * rnd(0.6, 1), s * rnd(0.5, 0.9)], q: qRandom(), u: [rnd(0, 500), rnd(0, 500), rnd(0, 500)], mat: MAT.concreteWall,
        faces: 0, col: null, heat },
      [Math.cos(a) * Math.cos(e) * speed, Math.sin(a) * Math.cos(e) * speed, Math.sin(e) * speed + 2 * M], [rnd(-9, 9), rnd(-9, 9), rnd(-9, 9)]);
    }
    // Moving pieces, rubble and particles are blown away.
    const push = (center, v) => {
      const dx = center[0] - x, dy = center[1] - y, dz = center[2] - z;
      const d = Math.hypot(dx, dy, dz) || 1;
      if (d > radius * 2.5) return false;
      const speed = (1 - d / (radius * 2.5)) * 12 * M;
      v[0] += (dx / d) * speed; v[1] += (dy / d) * speed; v[2] += (dz / d) * speed + 2 * M;
      return true;
    };
    const v = [0, 0, 0], w = [0, 0, 0];
    for (const p of this.bodies) {
      this.phys.readVelocity(p.body, v, w);
      if (push(p.c, v)) this.phys.setVelocity(p.body, v, [w[0] + rnd(-4, 4), w[1] + rnd(-4, 4), w[2]]);
    }
    for (const group of this.groups) {
      this.phys.readVelocity(group.body, v, w);
      if (push(group.c, v)) this.phys.setVelocity(group.body, v, w);
    }
    for (const m of this.flying) push(m.c, m.v);
    const relaunch = [];
    for (const m of this.resting) {
      const dx = m.c[0] - x, dy = m.c[1] - y, dz = m.c[2] - z;
      if (dx * dx + dy * dy + dz * dz < radius * radius * 4) relaunch.push(m);
    }
    for (const m of relaunch) {
      this.resting.delete(m);
      this.poolRest.remove(m);
      const mv = [0, 0, 0];
      push(m.c, mv);
      this.addParticle(m, mv, [rnd(-6, 6), rnd(-6, 6), rnd(-6, 6)]);
    }
    for (const wreckable of this.wreckables) {
      if (wreckable.wrecked) continue;
      const o = wreckable.obj;
      const dx = o.getCenterXInScene() - x, dy = o.getCenterYInScene() - y, dz = o.getCenterZInScene() - z;
      const d = Math.hypot(dx, dy, dz);
      const objectReach = radius * 2.4 + 80;
      if (d > objectReach) continue;
      const f = 1 - d / objectReach;
      const body = o.getBehavior('Physics3D');
      if (body && body.setLinearVelocityX) {
        const inv = 1 / Math.max(1, d);
        body.setLinearVelocityX(body.getLinearVelocityX() + dx * inv * 700 * f);
        body.setLinearVelocityY(body.getLinearVelocityY() + dy * inv * 700 * f);
        body.setLinearVelocityZ(body.getLinearVelocityZ() + 350 + 500 * f);
        body.setAngularVelocityX((Math.random() - 0.5) * 6 * f);
        body.setAngularVelocityY((Math.random() - 0.5) * 6 * f);
      }
      this.damageWreckable(wreckable, (200 + 100 * (power - 1)) * f, 0.25);
    }
  },

  // ---------------------------------------------------------------- wreckable objects
  addWreckable(obj, behavior) {
    const wreckable = { obj, behavior, wrecked: false, wreckedFrame: -1, pending: false };
    this.wreckables.add(wreckable);
    return wreckable;
  },

  removeWreckable(wreckable) {
    if (this.disposed) return;
    this.wreckables.delete(wreckable);
  },

  /** Lower the health of a wreckable object: at 0, it is wrecked after the delay (seconds). */
  damageWreckable(wreckable, damage, delay) {
    if (wreckable.wrecked || wreckable.pending) return;
    const behavior = wreckable.behavior;
    behavior._setHealth(behavior._getHealth() - damage);
    if (behavior._getHealth() > 0) return;
    if (delay > 0) {
      wreckable.pending = true;
      this.pendingWrecks.push({ delay, wreckable });
    } else this.wreck(wreckable);
  },

  /** A wrecked object explodes (if it has an explosion radius). The events replace or remove it. */
  wreck(wreckable) {
    if (wreckable.wrecked || !this.wreckables.has(wreckable)) return;
    wreckable.wrecked = true;
    wreckable.wreckedFrame = this.frameNumber;
    const o = wreckable.obj;
    const radius = wreckable.behavior._getExplosionRadius();
    if (radius > 0) this.explode([o.getCenterXInScene(), o.getCenterYInScene(), o.getCenterZInScene()], radius, 1);
  },

  // ---------------------------------------------------------------- holes and cuts
  /**
   * A heavy shot along a ray: the glass on its way shatters, a wreckable object is pushed and damaged, a
   * falling piece is pushed, and standing pieces get a round hole through them.
   * @returns {number} The number of pieces hit (0 if it hit nothing that breaks).
   */
  punchAlongRay(o, d, maxDistance, radius, depth) {
    this.init();
    if (this.editorMode) return 0;
    const len = Math.hypot(d[0], d[1], d[2]) || 1;
    const dir = [d[0] / len, d[1] / len, d[2] / len];
    const hit = this.castRay(o, dir, maxDistance, 'shatter');
    if (!hit) return 0;
    const back = [hit.x - dir[0] * 8, hit.y - dir[1] * 8, hit.z - dir[2] * 8];
    this.effect('Sparks', back[0], back[1], back[2]);
    this.sound('Impact', 70, 0.8 + Math.random() * 0.2);
    if (this.dustBudget >= 1) {
      this.dustBudget--;
      this.effect('Dust', back[0], back[1], back[2]);
    }
    if (hit.kind === 'object') {
      const body = hit.wreckable.obj.getBehavior('Physics3D');
      if (body && body.setLinearVelocityX) {
        body.setLinearVelocityX(body.getLinearVelocityX() + dir[0] * 250);
        body.setLinearVelocityY(body.getLinearVelocityY() + dir[1] * 250);
        body.setLinearVelocityZ(body.getLinearVelocityZ() + 120);
      }
      this.damageWreckable(hit.wreckable, 60, 0);
      return 1;
    }
    if (hit.kind !== 'piece') return 0;
    if (hit.piece.state !== S_STATIC) {
      const v = [0, 0, 0], w = [0, 0, 0];
      const body = hit.piece.body || (hit.piece.group && hit.piece.group.body);
      if (body) {
        this.phys.readVelocity(body, v, w);
        const kick = (hit.piece.group ? 2 : 8) * M;
        this.phys.setVelocity(body, [v[0] + dir[0] * kick, v[1] + dir[1] * kick, v[2] + dir[2] * kick], w);
      }
      return 1;
    }
    return this.punch([hit.x, hit.y, hit.z], dir, radius, depth);
  },

  /**
   * A cutting beam along a ray, for this frame: it cuts a thin slit where it
   * hits, at a speed set by the material and the power. Call it every frame
   * while the beam is on: the cut follows how the beam moves.
   * @returns {object | null} The hit (the end of the beam).
   */
  cutAlongRay(o, d, maxDistance, power, dt) {
    this.init();
    if (this.editorMode) return null;
    const len = Math.hypot(d[0], d[1], d[2]) || 1;
    const dx = d[0] / len, dy = d[1] / len, dz = d[2] / len;
    // A beam that was off during the last frame starts a new cut.
    if (this.lastBeamFrame !== this.frameNumber - 1 && this.lastBeamFrame !== this.frameNumber) {
      this.lastCut = null;
      this.lastMove = null;
      this.cutProgress = 0;
    }
    this.lastBeamFrame = this.frameNumber;
    const hit = this.castRay(o, [dx, dy, dz], maxDistance, 'stop');
    if (!hit) return null;
    const ex = hit.x, ey = hit.y, ez = hit.z;
    this.cutterSparkTimer = (this.cutterSparkTimer || 0) - dt;
    if (this.cutterSparkTimer <= 0) {
      this.cutterSparkTimer = 0.07;
      this.effect('Sparks', ex - dx * 6, ey - dy * 6, ez - dz * 6);
    }
    if (hit.kind === 'object') {
      this.damageWreckable(hit.wreckable, 120 * power * dt, 0);
      return hit;
    }
    if (hit.kind !== 'piece') return hit;
    const p = hit.piece;
    if (p.material.kind === 'glass') {
      this.shatter(p, [ex - dx * 30, ey - dy * 30, ez - dz * 30]);
      return hit;
    }
    if (p.state !== S_STATIC) {
      // A falling piece is not cut, it is heated (and cools down like a cut face).
      p.heat = 1;
      if (p.pool) p.pool.writeHeat(p);
      this.hot.add(p);
      return hit;
    }
    const point = [ex, ey, ez];
    const thickness = (2 * p.h[hit.axis]) / M;
    this.cutProgress = (this.cutProgress || 0) + (dt * CUT_RATE * power) / (p.material.res * Math.max(0.1, thickness));
    if (this.cutProgress < 1) return hit;
    this.cutProgress = Math.min(this.cutProgress - 1, 1);
    let move = null;
    if (this.lastCut) {
      move = [point[0] - this.lastCut[0], point[1] - this.lastCut[1], point[2] - this.lastCut[2]];
      if (Math.hypot(move[0], move[1], move[2]) < 1) move = this.lastMove || null;
    }
    this.lastMove = move;
    this.lastCut = point;
    this.cutKerf(p, point, hit.axis, move);
    return hit;
  },

  /**
   * Remove a thin cell of material through the piece where the beam hits. The
   * piece is split around it along the direction the beam moves, so that a
   * cut line leaves few pieces.
   */
  cutKerf(p, point, normalAxis, move) {
    const l = p.toLocal(point, [0, 0, 0]);
    const h = p.h;
    let u = normalAxis === 0 ? 1 : 0, v = normalAxis === 2 ? 1 : 2;
    let dir = null;
    if (move) {
      dir = [move[0], move[1], move[2]];
      if (p.q) qRot(qConj(p.q), dir, dir);
    }
    // The cut line runs along u: the removed cell is thin along v.
    if (dir ? Math.abs(dir[v]) > Math.abs(dir[u]) : h[v] > h[u]) { const t = u; u = v; v = t; }
    const half = KERF / 2;
    const snap = 0.06 * M;
    let v0 = clamp(l[v] - half, -h[v], h[v]), v1 = clamp(l[v] + half, -h[v], h[v]);
    let u0 = clamp(l[u] - half, -h[u], h[u]), u1 = clamp(l[u] + half, -h[u], h[u]);
    if (v0 + h[v] < snap) v0 = -h[v];
    if (h[v] - v1 < snap) v1 = h[v];
    if (u0 + h[u] < snap) u0 = -h[u];
    if (h[u] - u1 < snap) u1 = h[u];
    const w = normalAxis;
    const box = (a0, a1, b0, b1) => {
      const lo = [0, 0, 0], hi = [0, 0, 0];
      lo[w] = -h[w]; hi[w] = h[w];
      lo[u] = a0; hi[u] = a1; lo[v] = b0; hi[v] = b1;
      return p.sub(lo, hi);
    };
    // A sliver thinner than 1 cm is cut away with the kerf: a box without
    // thickness would put NaN in the shading.
    const min = 0.01 * M;
    const kept = [];
    if (v0 + h[v] > min) kept.push(box(-h[u], h[u], -h[v], v0));
    if (h[v] - v1 > min) kept.push(box(-h[u], h[u], v1, h[v]));
    if (v1 - v0 > min) {
      if (u0 + h[u] > min) kept.push(box(-h[u], u0, v0, v1));
      if (h[u] - u1 > min) kept.push(box(u1, h[u], v0, v1));
    }
    for (const part of kept) part.heat = 1;
    if (p.b) this.piecesDetached++;
    this.replace(p, kept);
    // Molten drops.
    for (let i = 0; i < 2; i++) {
      const s = rnd(0.015, 0.035) * M;
      this.addParticle({ c: point.slice(), h: [s, s, s], q: qRandom(), u: [0, 0, 0], mat: p.mat, faces: 0, col: null, heat: 1 },
        [rnd(-1, 1) * M, rnd(-1, 1) * M, rnd(0, 1.5) * M], [rnd(-5, 5), rnd(-5, 5), rnd(-5, 5)]);
    }
  },

  // ---------------------------------------------------------------- objects stuck on pieces
  /** Stick an object on the standing piece under its center: it follows the piece when it falls. */
  stick(obj, behavior) {
    const stuck = { obj, behavior, host: null, local: null, lost: false };
    this.findHost(stuck);
    this.stuck.add(stuck);
    return stuck;
  },

  unstick(stuck) {
    if (this.disposed) return;
    this.stuck.delete(stuck);
  },

  stuckCenter(stuck) {
    const o = stuck.obj;
    return [o.getCenterXInScene(), o.getCenterYInScene(), o.getCenterZInScene ? o.getCenterZInScene() : o.getZ()];
  },

  findHost(stuck) {
    if (!this.ready) return;
    const c = this.stuckCenter(stuck);
    const margin = 8 + Math.max(0, stuck.behavior._getMargin());
    let found = null, best = Infinity;
    this.hash.query(c[0] - margin, c[1] - margin, c[2] - margin, c[0] + margin, c[1] + margin, c[2] + margin, (p) => {
      if (p.state !== S_STATIC) return;
      const d = p.distanceTo(c);
      if (d < margin && d < best) { best = d; found = p; }
    });
    stuck.host = found;
    stuck.local = found ? found.toLocal(c, [0, 0, 0]) : null;
  },

  updateStuck() {
    for (const stuck of this.stuck) {
      if (stuck.lost) continue;
      const host = stuck.host;
      // On the ground, or on something that is not a piece: it stays there.
      if (!host) continue;
      if (host.state === S_GONE) {
        // The piece was cut or broken: stick to what is left there, if anything.
        this.findHost(stuck);
        if (!stuck.host) stuck.lost = true;
        continue;
      }
      if (host.state === S_BODY || host.state === S_GROUP) {
        const p = host.toWorld(stuck.local, [0, 0, 0]);
        const o = stuck.obj;
        o.setCenterPositionInScene(p[0], p[1]);
        if (o.setCenterZInScene) o.setCenterZInScene(p[2]);
      }
    }
  },

  /** Is the center of the object in a blast since the start of the last frame (radius times the factor)? */
  isInBlast(obj, factor) {
    const x = obj.getCenterXInScene(), y = obj.getCenterYInScene(), z = obj.getCenterZInScene ? obj.getCenterZInScene() : obj.getZ();
    for (const e of this.facts.explosions) {
      const r = e.radius * factor;
      const dx = x - e.x, dy = y - e.y, dz = z - e.z;
      if (dx * dx + dy * dy + dz * dz < r * r) return true;
    }
    return false;
  },

  // ---------------------------------------------------------------- per frame
  update(dt) {
    if (!this.ready || this.editorMode) return;
    this.frameNumber = (this.frameNumber || 0) + 1;
    if (this.structuresChanged) {
      this.structuresChanged = false;
      this.flushClusters();
      this.phys.system.OptimizeBroadPhase();
      this.built = true;
    }
    if (dt <= 0) {
      for (const pool of this.pools) pool.flush();
      return;
    }
    dt = Math.min(dt, 0.05);
    this.time += dt;
    if (!this.prewarm && this.time < 0.5) this.prewarmEffects();
    else if (this.time > 1) this.removePrewarmedEffects();
    // Dust clouds are expensive: only a few per second.
    this.dustBudget = Math.min(this.dustBudget + dt * this.settings.dustRate, 4);
    this.smokeBudget = Math.min(this.smokeBudget + dt * this.settings.smokeRate, 4);

    // Time of each stage, when profiling (world.timings = {}).
    const timings = this.timings;
    let t = timings ? performance.now() : 0;
    const mark = timings ? (name) => {
      const now = performance.now();
      const entry = timings[name] || (timings[name] = { total: 0, max: 0, count: 0 });
      entry.total += now - t; entry.max = Math.max(entry.max, now - t); entry.count++;
      t = now;
    } : () => {};
    for (let i = this.pendingWrecks.length - 1; i >= 0; i--) {
      const pending = this.pendingWrecks[i];
      pending.delay -= dt;
      if (pending.delay > 0) continue;
      this.pendingWrecks.splice(i, 1);
      pending.wreckable.pending = false;
      this.wreck(pending.wreckable);
    }
    this.updateStuck();
    mark('objects');
    for (const b of this.buildings) {
      b.solveTimer -= dt;
      if (b.dirty && b.solveTimer <= 0) this.solve(b);
    }
    mark('solve');
    this.updateGroups(dt);
    mark('groups');
    this.updateBodies(dt);
    mark('bodies');
    this.updateParticles(dt);
    mark('particles');
    if (this.wakeQueue.size) {
      const queue = Array.from(this.wakeQueue);
      this.wakeQueue.clear();
      for (const p of queue) this.wake(p);
    }
    this.updateHeat(dt);
    this.flushClusters();
    mark('clusters');
    for (const pool of this.pools) pool.flush();
    const tons = this.getTons();
    if (tons - this.lastTons > 1e-4) this.pendingFacts.tonsDown += tons - this.lastTons;
    this.lastTons = tons;
    mark('pools');
  },
});

gdjs.__destruction = {
  DestructionWorld,
  Piece,
  MAT,
  MATERIAL_LIST,
  LOOKS,
  QUALITY,
  deriveMaterial,
  M,
  DEG,
  ALL_SKIN,
  S_STATIC,
  faceCode,
  setFace,
  qAxis,
  qMul,
  qRot,
  seeded,
  linear,
  hashString,
  /** Textures and materials, shared by the scenes (created by the first one). */
  render: null,
  /** @param {gdjs.RuntimeInstanceContainer} container */
  get(container) {
    const s = container.getScene ? container.getScene() : container;
    if (!s.__destructionWorld) s.__destructionWorld = new DestructionWorld(s);
    return s.__destructionWorld;
  },
};
gdjs.registerRuntimeSceneUnloadedCallback((scene) => {
  if (scene.__destructionWorld) scene.__destructionWorld.dispose();
});
// Extensions that use the engine (like the destructible buildings) install themselves once it is defined.
for (const install of gdjs.__destructionUsers || []) install(gdjs.__destruction);
gdjs.__destructionUsers = null;
