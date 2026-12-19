// ---------------------------------------------------------------- the Building object
/** Styles of the "Style" property. */
const STYLE_OF_CHOICE = {
  Hotel: 'hotel', Apartments: 'brick', Warehouse: 'warehouse', GlassTower: 'tower', Shops: 'shops',
  OfficeBlock: 'office', ClockTower: 'clock', House: 'house',
};
/** Sides with a facade, for a simplified building (side 0 is the front, 1 the right, 2 the back, 3 the left). */
const FRONTS_OF_CHOICE = { AllSides: [0, 1, 2, 3], Front: [0], FrontAndLeft: [0, 3], FrontAndRight: [0, 1] };
/** Rows of the sign atlas with shop names (row 0 is the Grand Hotel, row 6 "OFFICES"). */
const SHOP_SIGNS = [1, 2, 3, 4, 5, 7];

/**
 * A building of a Building object: generated from the properties of the object and from its size (its
 * width and height are the footprint, its depth the height of the building: the number of floors follows),
 * placed at the object position and turned like it. It is generated again when they change in the editor.
 */
class BuildingOfObject {
  /** @param {gdjs.CustomRuntimeObject3D} object */
  constructor(object) {
    this.object = object;
    this.world = engine.get(object.getRuntimeScene());
    this.structure = null;
    this.preview = null;
    this.key = '';
    this.disposed = false;
    // In the editor, the building follows the changes of the instance (while it is resized, at most every 0.15 s).
    this.lastBuildTime = 0;
    // In the editor, the building is generated at the first update, once the instance has its size.
    if (!this.world.editorMode) this.world.defer(() => this.build());
  }

  /**
   * @returns {string} What the building depends on: it is generated again when it changes. In the editor, the
   * building is drawn in the coordinates of the object: moving or turning the object does not change it.
   */
  getKey() {
    const o = this.object;
    const key = [o._getStyle(), o._getDestructible(), o._getSimplified(), o._getFacades(), o._getSigns(),
      o._getEntrance(), o._getStairs(), o._getStairsTop(), o._getBuildingName(), o._getCollisions(),
      Math.round(o.getWidth()), Math.round(o.getHeight()), Math.round(o.getDepth())];
    // Copies without a building name have a seed depending on their position.
    if (!this.world.editorMode || !o._getBuildingName()) key.push(Math.round(o.getX()), Math.round(o.getY()));
    if (!this.world.editorMode) key.push(Math.round(o.getZ()), Math.round(o.getAngle() * 100));
    return key.join('|');
  }

  getSpec() {
    const o = this.object;
    const style = STYLE_OF_CHOICE[o._getStyle()] || 'brick';
    const w = Math.max(3, o.getWidth() / M), d = Math.max(3, o.getHeight() / M);
    const floors = floorsForHeight(style, o.getDepth() / M);
    const name = o._getBuildingName() || o.getName();
    // Copies of an object without a name differ: their seed depends on their position.
    const seed = o._getBuildingName()
      ? hashString(name)
      : (hashString(o.getName()) ^ Math.imul(Math.round(o.getX()), 73856093) ^ Math.imul(Math.round(o.getY()), 19349663)) >>> 0;
    let signs = o._getSigns().split(',').map((s) => parseInt(s, 10)).filter((n) => n >= 0 && n < 8);
    if (!signs.length) {
      const random = seeded(seed + 7);
      const pool = SHOP_SIGNS.slice();
      for (let k = 0; k < 3; k++) signs.push(pool.splice(Math.floor(random() * pool.length), 1)[0]);
    }
    const destructible = o._getDestructible();
    const spec = { name, w, d, floors, style, seed, signs };
    if (!destructible && o._getSimplified()) {
      spec.backdrop = true;
      spec.fronts = FRONTS_OF_CHOICE[o._getFacades()] || [0];
    }
    const entrance = { Front: 0, Back: 2 }[o._getEntrance()];
    if (entrance !== undefined) spec.entrance = entrance;
    if (o._getStairs() === 'Left' || o._getStairs() === 'Right') {
      spec.stairs = { side: o._getStairs() === 'Left' ? 'left' : 'right', flip: entrance === 2,
        levels: o._getStairsTop() === 'TopFloor' ? Math.max(1, floors - 1) : floors };
    }
    return spec;
  }

  build() {
    if (this.disposed) return;
    this.remove();
    const o = this.object;
    this.key = this.getKey();
    this.lastBuildTime = performance.now();
    const spec = this.getSpec();
    const pieces = new BuildingGenerator(spec).generate();
    if (this.world.editorMode) {
      this.buildPreview(spec, pieces);
      return;
    }
    const cx = o.getCenterXInScene(), cy = o.getCenterYInScene(), z = o.getZ();
    const q = place(pieces, spec.w, spec.d, cx, cy, z, o.getAngle());
    if (o._getDestructible()) {
      this.structure = { building: this.world.addBuilding(spec.name, pieces, [cx, cy], z) };
      return;
    }
    let top = z;
    for (const p of pieces) top = Math.max(top, p.bb[5]);
    const box = { c: [cx, cy, (z + top) / 2], h: [(spec.w * M) / 2, (spec.d * M) / 2, (top - z) / 2], q };
    this.structure = { backdrop: this.world.addBackdrop(pieces, box, o._getCollisions()) };
  }

  /**
   * In the editor: the pieces are drawn by meshes of the object, in its coordinates. The editor then selects the
   * object when they are clicked, and moves or turns them with it.
   */
  buildPreview(spec, pieces) {
    const o = this.object;
    const rendererObject = o.getRenderer().get3DRendererObject();
    // Centered on the center of the object, its base at the bottom of the object.
    place(pieces, spec.w, spec.d, 0, 0, -o.getUnscaledCenterZ() * o.getScaleZ(), 0);
    this.preview = this.world.createPreview(rendererObject, pieces);
    this.updatePreviewTransform();
  }

  /** The object is scaled to its size: the preview undoes it, the building is generated at the right size. */
  updatePreviewTransform() {
    const o = this.object, group = this.preview.group;
    const rendererObject = o.getRenderer().get3DRendererObject();
    if (group.parent !== rendererObject) {
      // The renderer of the object was emptied (its variant changed): draw the building in it again.
      rendererObject.add(group);
    }
    const sx = o.getScaleX() || 1, sy = o.getScaleY() || 1, sz = o.getScaleZ() || 1;
    group.scale.set(1 / sx, 1 / sy, 1 / sz);
    group.position.set(o.getUnscaledCenterX(), o.getUnscaledCenterY(), o.getUnscaledCenterZ());
  }

  remove() {
    if (this.preview) {
      this.preview.dispose();
      this.preview = null;
    }
    if (!this.structure) return;
    if (this.structure.building) this.world.removeBuilding(this.structure.building);
    if (this.structure.backdrop) this.world.removeBackdrop(this.structure.backdrop);
    this.structure = null;
  }

  /** In the editor: generate the building again when the size or the properties of the instance changed. */
  update() {
    if (!this.world.editorMode || this.disposed) return;
    if (!this.preview) this.build();
    else if (this.getKey() !== this.key && performance.now() - this.lastBuildTime > 150) this.build();
    else this.updatePreviewTransform();
  }

  onHotReloading() {
    if (this.getKey() !== this.key) this.build();
  }

  getBuilding() {
    return this.structure && this.structure.building;
  }

  dispose() {
    this.disposed = true;
    this.remove();
  }
}

Object.assign(gdjs.__destructibleBuildings, { STYLES, BuildingGenerator, buildingHeight, floorsForHeight, place,
  BuildingOfObject });
