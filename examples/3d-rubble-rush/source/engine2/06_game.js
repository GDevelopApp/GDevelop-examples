// ---------------------------------------------------------------- game
Object.assign(RubbleWorld.prototype, {
  /**
   * Build the buildings of a layout: [{name, x, y, w, d, floors, style, seed, signs}],
   * and the ground heights: [[x0, y0, x1, y1, z]].
   */
  buildCity(layout) {
    this.init();
    const t0 = performance.now();
    this.ground = layout.ground || [];
    for (const spec of layout.buildings || layout) {
      spec.baseZ = spec.baseZ === undefined ? this.groundAt(spec.x + 1, spec.y + 1) : spec.baseZ;
      const generator = new BuildingGenerator(spec);
      this.addBuilding(spec.name, generator.generate(), spec.seed || hashString(spec.name),
        [spec.x + (spec.w * M) / 2, spec.y + (spec.d * M) / 2], spec.baseZ);
    }
    for (const spec of layout.backdrop || []) {
      const generator = new BuildingGenerator(Object.assign({ backdrop: true }, spec));
      this.addBackdrop(generator.generate(), spec);
    }
    for (const [x0, y0, z0, x1, y1, z1, mat] of layout.backdropBoxes || []) {
      const p = new Piece(MAT[mat], [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], [(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2]);
      p.faces = faceCode([1, 1, 1, 1, 3, 1]);
      p.state = S_STATIC;
      this.poolBackdrop.add(p);
    }
    this.finishBuild();
    this.buildTime = performance.now() - t0;
  },

  addBuilding(name, pieces, seed, center, baseZ) {
    const b = { name, pieces: new Set(), dirty: false, solveTimer: 0, capsReady: false, standing: 0, massInit: 0,
      down: false, seed, center, baseZ };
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
    return b;
  },

  /** A building of the skyline: drawn only. A box around it stops the shots. */
  addBackdrop(pieces, spec) {
    let top = 0;
    for (const p of pieces) {
      p.state = S_STATIC;
      (p.material.kind === 'glass' ? this.poolBackdropGlass : this.poolBackdrop).add(p);
      top = Math.max(top, p.computeBB()[5]);
    }
    const hw = (spec.w * M) / 2, hd = (spec.d * M) / 2, baseZ = spec.baseZ || 0;
    this.backdrop.push({ c: [spec.x + hw, spec.y + hd, (baseZ + top) / 2], h: [hw, hd, (top - baseZ) / 2], q: null });
    this.backdropPieces += pieces.length;
  },

  finishBuild() {
    this.prewarmEffects();
    this.flushClusters();
    this.phys.system.OptimizeBroadPhase();
    for (const pool of this.pools) pool.flush();
    this.built = true;
    this.lastTons = this.getTons();
  },

  /**
   * Create each effect once, under the ground, while the intro shows: their
   * shaders compile now instead of at the first explosion.
   */
  prewarmEffects() {
    this.prewarm = [];
    for (const name of ['Explosion', 'ExplosionSmoke', 'Dust', 'DebrisSmoke', 'Sparks', 'MuzzleFlash', 'RocketTrail', 'Fire']) {
      const obj = this.effect(name, 0, 0, -400);
      if (obj) this.prewarm.push(obj);
    }
  },

  removePrewarmedEffects() {
    if (!this.prewarm) return;
    for (const obj of this.prewarm) obj.deleteFromScene();
    this.prewarm = null;
  },

  /**
   * Make the instances of a 3D box object destructible: each becomes pieces
   * of the material (they are removed from the scene).
   */
  makeDestructible(objectName, materialName) {
    this.init();
    const mat = MAT[materialName] === undefined ? MAT.concreteWall : MAT[materialName];
    for (const obj of (this.scene.getObjects(objectName) || []).slice()) {
      const w = obj.getWidth(), h = obj.getHeight(), d = obj.getDepth();
      const center = [obj.getCenterXInScene(), obj.getCenterYInScene(), obj.getZ() + d / 2];
      const whole = new Piece(mat, center, [w / 2, h / 2, d / 2]);
      if (obj.getAngle()) whole.q = qAxis(0, 0, 1, obj.getAngle() * DEG);
      if (obj.getColor) {
        const [r, g, b] = obj.getColor().split(';').map((v) => Number(v) / 255);
        if (r < 1 || g < 1 || b < 1) whole.col = linear(new THREE.Color(r, g, b).getHex());
      }
      // Parts of about 2 m: the structure can break between them.
      const n = [Math.max(1, Math.round(w / (2 * M))), Math.max(1, Math.round(h / (2 * M))), Math.max(1, Math.round(d / (2 * M)))];
      const parts = [];
      for (let i = 0; i < n[0]; i++)
        for (let j = 0; j < n[1]; j++)
          for (let k = 0; k < n[2]; k++)
            parts.push(whole.sub(
              [-w / 2 + (w * i) / n[0], -h / 2 + (h * j) / n[1], -d / 2 + (d * k) / n[2]],
              [-w / 2 + (w * (i + 1)) / n[0], -h / 2 + (h * (j + 1)) / n[1], -d / 2 + (d * (k + 1)) / n[2]]));
      for (const part of parts) part.faces = ALL_SKIN;
      const baseZ = this.groundAt(center[0], center[1]);
      this.addBuilding(objectName, parts, hashString(objectName) + this.buildings.length, [center[0], center[1]], Math.max(baseZ, obj.getZ()));
      obj.deleteFromScene();
    }
    if (this.built) this.finishBuild();
  },

  registerCars(objectNames) {
    for (const name of objectNames)
      for (const car of this.scene.getObjects(name) || []) this.cars.push({ obj: car, hp: 140, wrecked: false });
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

  // ---------------------------------------------------------------- camera
  /** Camera position and forward direction of the base layer, in scene units. */
  getCameraRay() {
    const layer = this.scene.getLayer('');
    // The first person camera angle is the yaw of the player + 90.
    const yaw = (layer.getCameraRotation() - 90) * DEG;
    const pitch = (layer.getCameraRotationX() - 90) * DEG;
    const cp = Math.cos(pitch);
    return { x: layer.getCameraX(), y: layer.getCameraY(), z: layer.getCameraZ(null),
      dx: Math.cos(yaw) * cp, dy: Math.sin(yaw) * cp, dz: Math.sin(pitch), yaw, pitch };
  },

  /** Slowly circle above the city, behind the intro and results screens. */
  orbitCamera(dt) {
    this.orbitTime = (this.orbitTime || 0) + dt;
    if (this.orbitTime > 1) this.removePrewarmedEffects();
    const angle = 2.2 + this.orbitTime * 0.05;
    const centerX = -200, centerY = -300, radius = 2900, height = 2300;
    const x = centerX + Math.cos(angle) * radius, y = centerY + Math.sin(angle) * radius;
    const layer = this.scene.getLayer('');
    layer.setCameraX(x);
    layer.setCameraY(y);
    gdjs.scene3d.camera.setCameraZ(this.scene, height, '', 0);
    // Same convention as the first person camera: rotation = yaw + 90, rotationX = pitch + 90.
    layer.setCameraRotation(Math.atan2(centerY - y, centerX - x) / DEG + 90);
    gdjs.scene3d.camera.setCameraRotationX(this.scene, 90 - Math.atan2(height - 300, radius) / DEG, '', 0);
  },

  // ---------------------------------------------------------------- blasts
  /**
   * @param {number[]} c Center of the blast.
   * @param {number} radius Radius of the hole in concrete (scene units).
   */
  explode(c, radius, kind) {
    const [x, y, z] = c;
    this.shake = Math.max(this.shake, kind === 'charge' ? 1 : 0.6);
    this.effect('Explosion', x, y, z);
    this.effect('ExplosionSmoke', x, y, z);
    if (this.time - this.lastExplosionSoundTime > 0.06) {
      this.lastExplosionSoundTime = this.time;
      this.sound('Explosion' + (1 + Math.floor(Math.random() * 3)), kind === 'charge' ? 90 : 75, 0.85 + Math.random() * 0.25);
    }
    this.dustBudget = Math.max(this.dustBudget, 4);
    this.bumpChain();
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
    for (const p of ejected) {
      p.b = null;
      const dx = p.c[0] - x, dy = p.c[1] - y, dz = p.c[2] - z;
      const d = Math.hypot(dx, dy, dz) || 1;
      const f = clamp(1 - d / (radius * 2), 0, 1);
      const speed = (4 + 13 * f) * M * (kind === 'charge' ? 1.15 : 1);
      this.launch(p, [(dx / d) * speed + rnd(-1, 1) * M, (dy / d) * speed + rnd(-1, 1) * M, (dz / d) * speed + rnd(1, 3) * M], 7);
    }
    // Fine dust and gravel.
    for (let i = 0; i < 26; i++) {
      const s = rnd(0.03, 0.08) * M;
      const a = Math.random() * Math.PI * 2, e = rnd(-0.3, 1);
      const speed = rnd(4, 12) * M;
      this.addParticle({ c: [x + rnd(-1, 1) * radius * 0.3, y + rnd(-1, 1) * radius * 0.3, z + rnd(-1, 1) * radius * 0.3],
        h: [s, s * rnd(0.6, 1), s * rnd(0.5, 0.9)], q: qRandom(), u: [rnd(0, 500), rnd(0, 500), rnd(0, 500)], mat: MAT.concreteWall,
        faces: 0, col: null, heat: kind === 'charge' ? 0.4 : 0 },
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
    for (const car of this.cars) {
      if (car.wrecked) continue;
      const o = car.obj;
      const dx = o.getCenterXInScene() - x, dy = o.getCenterYInScene() - y, dz = o.getCenterZInScene() - z;
      const d = Math.hypot(dx, dy, dz);
      const carReach = radius * 2.4 + 80;
      if (d > carReach) continue;
      const f = 1 - d / carReach;
      const body = o.getBehavior('Physics3D');
      if (body) {
        const inv = 1 / Math.max(1, d);
        body.setLinearVelocityX(body.getLinearVelocityX() + dx * inv * 700 * f);
        body.setLinearVelocityY(body.getLinearVelocityY() + dy * inv * 700 * f);
        body.setLinearVelocityZ(body.getLinearVelocityZ() + 350 + 500 * f);
        body.setAngularVelocityX((Math.random() - 0.5) * 6 * f);
        body.setAngularVelocityY((Math.random() - 0.5) * 6 * f);
      }
      car.hp -= (kind === 'charge' ? 300 : 200) * f;
      if (car.hp <= 0) this.pendingDetonations.push({ delay: 0.25, car });
    }
    // Charges caught in a blast go off too.
    for (const charge of this.charges) {
      if (charge.armed) continue;
      const dx = charge.x - x, dy = charge.y - y, dz = charge.z - z;
      if (dx * dx + dy * dy + dz * dz < radius * radius * 2.25) {
        charge.armed = true;
        this.pendingDetonations.push({ delay: 0.15, charge });
      }
    }
  },

  wreckCar(car) {
    if (car.wrecked) return;
    car.wrecked = true;
    const o = car.obj;
    const x = o.getCenterXInScene(), y = o.getCenterYInScene(), z = o.getCenterZInScene();
    const wreck = this.scene.createObject('CarWreck');
    if (wreck) {
      wreck.setCenterPositionInScene(x, y);
      wreck.setZ(o.getZ());
      wreck.setAngle(o.getAngle());
      const body = wreck.getBehavior('Physics3D');
      if (body) {
        body.setLinearVelocityZ(450);
        body.setAngularVelocityX((Math.random() - 0.5) * 4);
        body.setAngularVelocityY((Math.random() - 0.5) * 4);
      }
      this.effect('Fire', x, y, z);
    }
    o.deleteFromScene();
    this.carsWrecked++;
    this.addPoints(POINTS.car, 'CAR WRECKED');
    this.explode([x, y, z], 1.6 * M, 'car');
  },

  // ---------------------------------------------------------------- weapons
  fireRocket() {
    const r = this.getCameraRay();
    // The launcher is held on the right: start the rocket a bit to the right and below the eye.
    const rightX = -Math.sin(r.yaw), rightY = Math.cos(r.yaw);
    const x = r.x + r.dx * 40 + rightX * 14, y = r.y + r.dy * 40 + rightY * 14, z = r.z + r.dz * 40 - 10;
    // Aim at what is under the crosshair, so the rocket goes where the player looks.
    const hit = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, 7000, true);
    let tx = r.x + r.dx * 7000, ty = r.y + r.dy * 7000, tz = r.z + r.dz * 7000;
    if (hit) { tx = hit.x; ty = hit.y; tz = hit.z; }
    let dx = tx - x, dy = ty - y, dz = tz - z;
    const len = Math.hypot(dx, dy, dz) || 1;
    dx /= len; dy /= len; dz /= len;
    const rocket = this.scene.createObject('Rocket');
    if (rocket) {
      rocket.setCenterPositionInScene(x, y);
      rocket.setZ(z - rocket.getDepth() / 2);
      rocket.setAngle(Math.atan2(dy, dx) / DEG);
      rocket.setRotationY(-Math.asin(clamp(dz, -1, 1)) / DEG);
    }
    const trail = this.effect('RocketTrail', x, y, z);
    this.rockets.push({ obj: rocket, trail, x, y, z, dx, dy, dz, speed: 3600, life: 3 });
    this.effect('MuzzleFlash', x + dx * 20, y + dy * 20, z + dz * 20);
    this.sound('RocketLaunch', 70, 0.9 + Math.random() * 0.15);
    this.shake = Math.max(this.shake, 0.25);
    this.recoil = 1;
  },

  updateRockets(dt) {
    for (let i = this.rockets.length - 1; i >= 0; i--) {
      const r = this.rockets[i];
      r.life -= dt;
      const step = r.speed * dt;
      let hit = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, step, false);
      // Rockets go through windows.
      while (hit && hit.piece && hit.piece.material.kind === 'glass') {
        this.shatter(hit.piece, [hit.x - r.dx * 40, hit.y - r.dy * 40, hit.z - r.dz * 40]);
        hit = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, step, false);
      }
      if (hit || r.life <= 0) {
        const back = 6;
        const ex = hit ? hit.x - r.dx * back : r.x, ey = hit ? hit.y - r.dy * back : r.y, ez = hit ? Math.max(5, hit.z - r.dz * back) : r.z;
        this.explode([ex, ey, ez], 1.55 * M, 'rocket');
        if (r.obj) r.obj.deleteFromScene();
        if (r.trail) r.trail.deleteFromScene();
        this.rockets.splice(i, 1);
        continue;
      }
      r.x += r.dx * step; r.y += r.dy * step; r.z += r.dz * step;
      if (r.obj) {
        r.obj.setCenterPositionInScene(r.x, r.y);
        r.obj.setZ(r.z - r.obj.getDepth() / 2);
      }
      if (r.trail) {
        r.trail.setCenterPositionInScene(r.x - r.dx * 30, r.y - r.dy * 30);
        r.trail.setZ(r.z - r.dz * 30);
      }
    }
  },

  /** The cannon: a heavy shot that punches a round hole through what it hits. */
  fireCannon() {
    const r = this.getCameraRay();
    const rightX = -Math.sin(r.yaw), rightY = Math.cos(r.yaw);
    const mx = r.x + r.dx * 50 + rightX * 16, my = r.y + r.dy * 50 + rightY * 16, mz = r.z + r.dz * 50 - 12;
    this.effect('MuzzleFlash', mx, my, mz);
    this.sound('CannonShot', 75, 0.62 + Math.random() * 0.08);
    this.shake = Math.max(this.shake, 0.3);
    this.recoil = 1;
    let hit = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, 6000, false);
    // The shot goes through windows.
    for (let k = 0; k < 8 && hit && hit.piece && hit.piece.material.kind === 'glass'; k++) {
      this.shatter(hit.piece, [hit.x - r.dx * 40, hit.y - r.dy * 40, hit.z - r.dz * 40]);
      hit = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, 6000, false);
    }
    if (!hit) return;
    const back = [hit.x - r.dx * 8, hit.y - r.dy * 8, hit.z - r.dz * 8];
    this.effect('Sparks', back[0], back[1], back[2]);
    this.sound('Impact2', 70, 0.8 + Math.random() * 0.2);
    if (this.dustBudget >= 1) {
      this.dustBudget--;
      this.effect('Dust', back[0], back[1], back[2]);
    }
    if (hit.kind === 'car') {
      const body = hit.car.obj.getBehavior('Physics3D');
      if (body) {
        body.setLinearVelocityX(body.getLinearVelocityX() + r.dx * 250);
        body.setLinearVelocityY(body.getLinearVelocityY() + r.dy * 250);
        body.setLinearVelocityZ(body.getLinearVelocityZ() + 120);
      }
      hit.car.hp -= 60;
      if (hit.car.hp <= 0) this.wreckCar(hit.car);
      return;
    }
    if (hit.kind !== 'piece') return;
    const dir = [r.dx, r.dy, r.dz];
    if (hit.piece.state !== S_STATIC) {
      // A falling piece is pushed.
      const v = [0, 0, 0], w = [0, 0, 0];
      const body = hit.piece.body || (hit.piece.group && hit.piece.group.body);
      if (body) {
        this.phys.readVelocity(body, v, w);
        const kick = (hit.piece.group ? 2 : 8) * M;
        this.phys.setVelocity(body, [v[0] + dir[0] * kick, v[1] + dir[1] * kick, v[2] + dir[2] * kick], w);
      }
      return;
    }
    if (this.punch([hit.x, hit.y, hit.z], dir) > 0) this.bumpChain();
  },

  setCutter(active) {
    this.cutterActive = !!active;
  },

  updateCutter(dt) {
    if (!this.cutterActive) {
      this.hideBeam();
      if (this.cutterSoundOn) {
        gdjs.evtTools.sound.stopSoundOnChannel(this.scene, 7);
        this.cutterSoundOn = false;
      }
      this.lastCut = null;
      return;
    }
    if (!this.cutterSoundOn) {
      gdjs.evtTools.sound.playSoundOnChannel(this.scene, 'Laser', 7, true, 45, 1);
      this.cutterSoundOn = true;
    }
    const r = this.getCameraRay();
    const range = 1600;
    const hit = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, range, false);
    const ex = hit ? hit.x : r.x + r.dx * range, ey = hit ? hit.y : r.y + r.dy * range, ez = hit ? hit.z : r.z + r.dz * range;
    const rightX = -Math.sin(r.yaw), rightY = Math.cos(r.yaw);
    // The beam starts at the muzzle of the cutter, held low on the right.
    this.showBeam(r.x + r.dx * 60 + rightX * 25, r.y + r.dy * 60 + rightY * 25, r.z + r.dz * 60 - 19, ex, ey, ez);
    this.recoil = Math.max(this.recoil, 0.15 + Math.random() * 0.1);
    if (!hit) return;
    this.cutterSparkTimer -= dt;
    if (this.cutterSparkTimer <= 0) {
      this.cutterSparkTimer = 0.07;
      this.effect('Sparks', ex - r.dx * 6, ey - r.dy * 6, ez - r.dz * 6);
    }
    if (hit.kind === 'car') {
      hit.car.hp -= 120 * dt;
      if (hit.car.hp <= 0) this.wreckCar(hit.car);
      return;
    }
    if (hit.kind !== 'piece') return;
    const p = hit.piece;
    if (p.material.kind === 'glass') {
      this.shatter(p, [ex - r.dx * 30, ey - r.dy * 30, ez - r.dz * 30]);
      return;
    }
    if (p.state !== S_STATIC) {
      // A falling piece is not cut, it is heated (and cools down like a cut face).
      p.heat = 1;
      if (p.pool) p.pool.writeHeat(p);
      this.hot.add(p);
      return;
    }
    const point = [ex, ey, ez];
    const thickness = (2 * p.h[hit.axis]) / M;
    this.cutProgress += (dt * CUT_RATE) / (p.material.res * Math.max(0.1, thickness));
    if (this.cutProgress < 1) return;
    this.cutProgress = Math.min(this.cutProgress - 1, 1);
    let move = null;
    if (this.lastCut) {
      move = [point[0] - this.lastCut[0], point[1] - this.lastCut[1], point[2] - this.lastCut[2]];
      if (Math.hypot(move[0], move[1], move[2]) < 1) move = this.lastMove || null;
    }
    this.lastMove = move;
    this.lastCut = point;
    this.cutKerf(p, point, hit.axis, move);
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

  showBeam(x1, y1, z1, x2, y2, z2) {
    if (!this.beam) {
      // The layer group holds the objects: it uses scene coordinates.
      const group = new THREE.Group();
      const core = new THREE.Mesh(new THREE.CylinderGeometry(1, 0.3, 1, 6, 1, true),
        new THREE.MeshBasicMaterial({ color: 0xfff2d0, transparent: true, opacity: 0.95, depthWrite: false }));
      const glow = new THREE.Mesh(new THREE.CylinderGeometry(1, 0.3, 1, 8, 1, true),
        new THREE.MeshBasicMaterial({ color: 0xff4a1c, transparent: true, opacity: 0.45, depthWrite: false, blending: THREE.AdditiveBlending }));
      group.add(core);
      group.add(glow);
      group.userData = { core, glow };
      this.threeGroup.add(group);
      this.beam = group;
    }
    const a = new THREE.Vector3(x1, y1, z1);
    const dir = new THREE.Vector3(x2, y2, z2).sub(a);
    const length = dir.length();
    this.beam.visible = true;
    this.beam.position.copy(a).addScaledVector(dir, 0.5);
    this.beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
    const pulse = 1 + Math.sin(this.time * 60) * 0.2;
    this.beam.userData.core.scale.set(1.2 * pulse, length, 1.2 * pulse);
    this.beam.userData.glow.scale.set(3.5 * pulse, length, 3.5 * pulse);
  },

  hideBeam() {
    if (this.beam) this.beam.visible = false;
  },

  placeCharge() {
    if (this.charges.filter((c) => !c.armed).length >= MAX_CHARGES) {
      this.message('5 CHARGES MAX - RIGHT CLICK TO DETONATE');
      return false;
    }
    const r = this.getCameraRay();
    const hit = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, 900, false);
    if (!hit) {
      this.message('TOO FAR - GET CLOSER TO PLANT A CHARGE');
      return false;
    }
    const x = hit.x + hit.nx * 6, y = hit.y + hit.ny * 6, z = hit.z + hit.nz * 6;
    const obj = this.scene.createObject('Charge');
    if (obj) {
      obj.setCenterPositionInScene(x, y);
      obj.setZ(z - obj.getDepth() / 2);
      obj.setAngle(Math.atan2(hit.ny, hit.nx) / DEG);
    }
    const host = hit.kind === 'piece' ? hit.piece : null;
    this.charges.push({ obj, x, y, z, host, local: host ? host.toLocal([x, y, z], [0, 0, 0]) : null, armed: false });
    this.sound('Plant', 60, 1);
    return true;
  },

  detonateCharges() {
    let delay = 0;
    let count = 0;
    for (const charge of this.charges) {
      if (charge.armed) continue;
      charge.armed = true;
      this.pendingDetonations.push({ delay, charge });
      delay += 0.14;
      count++;
    }
    if (count) this.sound('Beep', 60, 1.2);
    return count;
  },

  updateCharges(dt) {
    for (const charge of this.charges) {
      const host = charge.host;
      if (!host) continue;
      if (host.state === S_GONE) {
        // The piece was cut or broken: stick to what is left there, if anything.
        let found = null;
        this.hash.query(charge.x - 8, charge.y - 8, charge.z - 8, charge.x + 8, charge.y + 8, charge.z + 8, (p) => {
          if (!found && p.state === S_STATIC && p.distanceTo([charge.x, charge.y, charge.z]) < 8) found = p;
        });
        charge.host = found;
        charge.local = found ? found.toLocal([charge.x, charge.y, charge.z], [0, 0, 0]) : null;
        if (!found && !charge.armed) {
          charge.armed = true;
          this.pendingDetonations.push({ delay: 0.1, charge });
        }
        continue;
      }
      if (host.state === S_BODY || host.state === S_GROUP) {
        const p = host.toWorld(charge.local, [0, 0, 0]);
        charge.x = p[0]; charge.y = p[1]; charge.z = p[2];
        if (charge.obj) {
          charge.obj.setCenterPositionInScene(charge.x, charge.y);
          charge.obj.setZ(charge.z - charge.obj.getDepth() / 2);
        }
      }
    }
    for (let i = this.pendingDetonations.length - 1; i >= 0; i--) {
      const pending = this.pendingDetonations[i];
      pending.delay -= dt;
      if (pending.delay > 0) continue;
      this.pendingDetonations.splice(i, 1);
      if (pending.charge) {
        const index = this.charges.indexOf(pending.charge);
        if (index < 0) continue;
        this.charges.splice(index, 1);
        if (pending.charge.obj) pending.charge.obj.deleteFromScene();
        this.explode([pending.charge.x, pending.charge.y, pending.charge.z], 2.4 * M, 'charge');
      } else if (pending.car) {
        this.wreckCar(pending.car);
      }
    }
  },

  getChargesCount() {
    return this.charges.filter((c) => !c.armed).length;
  },

  // ---------------------------------------------------------------- per frame
  update(dt) {
    if (dt <= 0 || !this.ready) return;
    dt = Math.min(dt, 0.05);
    this.time += dt;
    if (this.time > 1) this.removePrewarmedEffects();
    if (this.chainTimer > 0) {
      this.chainTimer -= dt;
      if (this.chainTimer <= 0) this.chain = 0;
    }
    if (this.messageTimer > 0) {
      this.messageTimer -= dt;
      if (this.messageTimer <= 0) this.lastMessage = '';
    }
    this.recoil = Math.max(0, this.recoil - dt * 5);
    // Dust clouds are expensive: only a few per frame.
    this.dustBudget = Math.min(this.dustBudget + dt * 6, 4);
    this.smokeBudget = Math.min(this.smokeBudget + dt * 5, 4);

    // Time of each stage, when profiling (world.timings = {}).
    const timings = this.timings;
    let t = timings ? performance.now() : 0;
    const mark = timings ? (name) => {
      const now = performance.now();
      const entry = timings[name] || (timings[name] = { total: 0, max: 0, count: 0 });
      entry.total += now - t; entry.max = Math.max(entry.max, now - t); entry.count++;
      t = now;
    } : () => {};
    this.updateRockets(dt);
    this.updateCutter(dt);
    this.updateCharges(dt);
    mark('weapons');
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
    this.updateScore(dt);
    mark('pools');

    this.aimTimer -= dt;
    if (this.aimTimer <= 0) {
      this.aimTimer = 0.1;
      const r = this.getCameraRay();
      this.aim = this.raycast(r.x, r.y, r.z, r.dx, r.dy, r.dz, 7000, false);
    }
    mark('aim');
  },

  updateScore(dt) {
    const tons = this.getTons();
    const delta = tons - this.lastTons;
    this.lastTons = tons;
    if (delta > 1e-4) {
      const points = delta * POINTS_PER_TON * this.getMultiplier();
      this.score += points;
      this.popupPoints += points;
      this.popupTons += delta;
    }
    this.popupTimer -= dt;
    if (this.popupTimer <= 0 && this.popupPoints >= 1) {
      const points = Math.round(this.popupPoints);
      this.popups.push({ text: '+' + points.toLocaleString('en-US') + '   ' + this.popupTons.toFixed(1) + ' t', big: points >= 2000 });
      this.popupPoints = 0;
      this.popupTons = 0;
      this.popupTimer = 0.7;
    }
  },

  /** Show the queued score popups with a text object, and animate them. */
  updatePopups(objectName, layerName, dt) {
    if (!this.popupObjects) this.popupObjects = [];
    let p;
    while ((p = this.popups.shift())) {
      const obj = this.scene.createObject(objectName);
      if (!obj) break;
      obj.setLayer(layerName);
      if (obj.setCharacterSize) obj.setCharacterSize(p.big ? 34 : 24);
      if (obj.setColor) obj.setColor(p.big ? '255;200;60' : '255;255;255');
      obj.setText(p.text);
      for (const other of this.popupObjects) other.targetY -= p.big ? 44 : 34;
      this.popupObjects.push({ obj, age: 0, targetY: 330, y: 360 });
      // Keep the stack short so that it never reaches the message above.
      while (this.popupObjects.length > 4) this.popupObjects.shift().obj.deleteFromScene();
    }
    // Right of the crosshair, whatever the width of the screen.
    const x = this.scene.getLayer(layerName).getCameraX() + 60;
    for (let i = this.popupObjects.length - 1; i >= 0; i--) {
      const popup = this.popupObjects[i];
      popup.age += dt;
      popup.y += (popup.targetY - popup.y) * Math.min(1, dt * 10);
      const obj = popup.obj;
      obj.setX(x);
      obj.setY(popup.y);
      obj.setOpacity(255 * clamp((2.2 - popup.age) / 0.5, 0, 1) * clamp(popup.age / 0.12, 0, 1));
      if (popup.age > 2.2) {
        obj.deleteFromScene();
        this.popupObjects.splice(i, 1);
      }
    }
  },

  loadBestScore(key) {
    try {
      return parseFloat(localStorage.getItem(key + '.best') || '0') || 0;
    } catch {
      return 0;
    }
  },

  saveBestScore(key) {
    let best = this.loadBestScore(key);
    if (this.score > best) {
      best = Math.round(this.score);
      try {
        localStorage.setItem(key + '.best', String(best));
      } catch {
        // Storage can be unavailable (private browsing): keep the best score of this session.
      }
    }
    this.bestScore = best;
  },

  takeShake() {
    const s = this.shake;
    this.shake = 0;
    return s;
  },
});

gdjs.__rubbleRush = {
  RubbleWorld,
  Piece,
  BuildingGenerator,
  MAT,
  M,
  /** Textures and materials, shared by the scenes (created by the first one). */
  render: null,
  /** @param {gdjs.RuntimeScene} scene */
  get(scene) {
    const s = scene.getScene ? scene.getScene() : scene;
    if (!s.__rubbleWorld) s.__rubbleWorld = new RubbleWorld(s);
    return s.__rubbleWorld;
  },
  reset(scene) {
    const s = scene.getScene ? scene.getScene() : scene;
    s.__rubbleWorld = new RubbleWorld(s);
    return s.__rubbleWorld;
  },
};
