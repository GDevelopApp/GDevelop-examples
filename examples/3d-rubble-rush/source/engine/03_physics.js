// ---------------------------------------------------------------- physics
/** Direct use of the Jolt world of the Physics3D extension (meters inside Jolt). */
class Physics {
  constructor(scene) {
    const shared = scene.physics3DSharedData;
    if (!shared || typeof Jolt === 'undefined') throw new Error('The Destruction extension needs the 3D physics engine: add a 3D physics behavior to an object of the scene.');
    this.J = Jolt;
    this.shared = shared;
    this.bi = shared.bodyInterface;
    this.system = shared.physicsSystem;
    this.toM = 1 / shared.worldScale;
    this.toU = shared.worldScale;
    const mask = Jolt.ObjectLayerPairFilterMask.prototype;
    this.staticLayer = mask.sGetObjectLayer(0x01, 0xff);
    this.dynamicLayer = mask.sGetObjectLayer(0x10, 0x11);
    this.v1 = new Jolt.Vec3(0, 0, 0);
    this.v2 = new Jolt.Vec3(0, 0, 0);
    this.r1 = new Jolt.RVec3(0, 0, 0);
    this.q1 = new Jolt.Quat(0, 0, 0, 1);
    this.bpFilter = new Jolt.BroadPhaseLayerFilter();
    this.olFilter = new Jolt.ObjectLayerFilter();
    this.shapes = new Map();
    this.bodiesCount = 0;
  }

  vec(x, y, z) {
    this.v1.Set(x * this.toM, y * this.toM, z * this.toM);
    return this.v1;
  }

  vec2(x, y, z) {
    this.v2.Set(x * this.toM, y * this.toM, z * this.toM);
    return this.v2;
  }

  quat(q) {
    if (q) this.q1.Set(q[0], q[1], q[2], q[3]);
    else this.q1.Set(0, 0, 0, 1);
    return this.q1;
  }

  /** A box shape (cached by size, rounded to half a unit). */
  box(h) {
    const kx = Math.max(1, Math.round(h[0] * 2)), ky = Math.max(1, Math.round(h[1] * 2)), kz = Math.max(1, Math.round(h[2] * 2));
    const key = kx + ky * 8192 + kz * 67108864;
    let shape = this.shapes.get(key);
    if (!shape) {
      const hx = (kx / 2) * this.toM, hy = (ky / 2) * this.toM, hz = (kz / 2) * this.toM;
      this.v2.Set(hx, hy, hz);
      shape = new this.J.BoxShape(this.v2, Math.min(0.02, 0.8 * Math.min(hx, hy, hz)));
      shape.AddRef();
      this.shapes.set(key, shape);
    }
    return shape;
  }

  /**
   * A compound shape from pieces placed at p.l (local position, units) with
   * the rotation p.lq. The caller owns a reference (release it once used).
   * With a margin, boxes are made smaller by it (at most by 30%): a falling
   * section then does not rub on the faces it shared with what still stands.
   */
  compound(pieces, margin) {
    const J = this.J;
    const settings = new J.StaticCompoundShapeSettings();
    const h = [0, 0, 0];
    let count = 0;
    for (const p of pieces) {
      for (let k = 0; k < 3; k++) h[k] = margin ? Math.max(p.h[k] * 0.7, p.h[k] - margin) : p.h[k];
      settings.AddShapeShape(this.vec(p.l[0], p.l[1], p.l[2]), this.quat(p.lq), this.box(h), 0);
      count++;
    }
    if (!count) {
      J.destroy(settings);
      return null;
    }
    const result = settings.Create();
    if (result.HasError()) {
      console.warn('Destruction: compound shape error', result.GetError().c_str());
      J.destroy(settings);
      return null;
    }
    const shape = result.Get();
    shape.AddRef();
    J.destroy(settings);
    return shape;
  }

  createBody(shape, c, q, dynamic) {
    const J = this.J;
    this.r1.Set(c[0] * this.toM, c[1] * this.toM, c[2] * this.toM);
    const settings = new J.BodyCreationSettings(shape, this.r1, this.quat(q),
      dynamic ? J.EMotionType_Dynamic : J.EMotionType_Static, dynamic ? this.dynamicLayer : this.staticLayer);
    settings.mFriction = 0.8;
    settings.mRestitution = 0.04;
    if (dynamic) {
      settings.mLinearDamping = 0.05;
      settings.mAngularDamping = 0.2;
    }
    const body = this.bi.CreateBody(settings);
    J.destroy(settings);
    if (!body || !J.getPointer(body)) return null;
    this.bi.AddBody(body.GetID(), dynamic ? J.EActivation_Activate : J.EActivation_DontActivate);
    this.bodiesCount++;
    return body;
  }

  removeBody(body) {
    const id = body.GetID();
    this.bi.RemoveBody(id);
    this.bi.DestroyBody(id);
    this.bodiesCount--;
  }

  setShape(body, shape) {
    this.bi.SetShape(body.GetID(), shape, false, this.J.EActivation_DontActivate);
  }

  /** Velocity in units/s, angular velocity in rad/s. */
  setVelocity(body, v, w) {
    this.v1.Set(v[0] * this.toM, v[1] * this.toM, v[2] * this.toM);
    this.v2.Set(w ? w[0] : 0, w ? w[1] : 0, w ? w[2] : 0);
    this.bi.SetLinearAndAngularVelocity(body.GetID(), this.v1, this.v2);
  }

  /** Position (units) and rotation of a body into c and q. */
  readTransform(body, c, q) {
    const p = body.GetPosition();
    c[0] = p.GetX() * this.toU; c[1] = p.GetY() * this.toU; c[2] = p.GetZ() * this.toU;
    const r = body.GetRotation();
    q[0] = r.GetX(); q[1] = r.GetY(); q[2] = r.GetZ(); q[3] = r.GetW();
  }

  readVelocity(body, v, w) {
    const l = body.GetLinearVelocity();
    v[0] = l.GetX() * this.toU; v[1] = l.GetY() * this.toU; v[2] = l.GetZ() * this.toU;
    if (w) {
      const a = body.GetAngularVelocity();
      w[0] = a.GetX(); w[1] = a.GetY(); w[2] = a.GetZ();
    }
  }

  /** Wake the bodies in a box (they may rest on something that disappeared). */
  wake(bb, margin) {
    const J = this.J;
    const box = new J.AABox(this.vec(bb[0] - margin, bb[1] - margin, bb[2] - margin), this.vec2(bb[3] + margin, bb[4] + margin, bb[5] + margin));
    this.bi.ActivateBodiesInAABox(box, this.bpFilter, this.olFilter);
    J.destroy(box);
  }
}
