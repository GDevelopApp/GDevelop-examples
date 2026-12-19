// ---------------------------------------------------------------- generator
/**
 * Building styles. Sizes in meters. ground: type of ground floor; interior:
 * furniture of the upper floors.
 */
const STYLES = {
  hotel: { wall: 'stoneWall', pier: 'stonePier', frame: 'frameDark', slab: 'slabCarpet', groundSlab: 'slabTile',
    bay: 2.9, win: [1.25, 2.0], sill: 0.85, floorH: 3.4, groundH: 4.8, wallT: 0.38, ground: 'shops',
    interior: 'hotel', cornice: 'large', courses: true, keystones: true, header: false, roofKit: 'ac' },
  brick: { wall: 'brickWall', pier: 'brickPier', frame: 'frameWhite', slab: 'slabWood', groundSlab: 'slabTile',
    bay: 2.6, win: [1.1, 1.6], sill: 0.95, floorH: 3.2, groundH: 4.3, wallT: 0.32, ground: 'shops',
    interior: 'apartment', cornice: 'small', header: true, fireEscape: true, roofKit: 'tank' },
  warehouse: { wall: 'brickWall', pier: 'brickPier', frame: 'frameDark', slab: 'slabConcrete', groundSlab: 'slabConcrete',
    bay: 3.4, win: [2.3, 2.4], sill: 1.0, floorH: 4.0, groundH: 4.6, wallT: 0.36, ground: 'loading',
    interior: 'warehouse', cornice: 'small', header: true, transom: true, grid: true, roofKit: 'vents' },
  tower: { curtain: true, frame: 'frameDark', slab: 'slabCarpet', groundSlab: 'slabTile', bay: 1.5, floorH: 3.6,
    groundH: 5.0, wallT: 0.2, ground: 'lobby', interior: 'office', perimeterColumns: true, core: true, roofKit: 'antenna' },
  shops: { wall: 'paintWall', pier: 'paintPier', frame: 'frameWhite', slab: 'slabWood', groundSlab: 'slabTile',
    bay: 2.8, win: [1.4, 1.5], sill: 0.95, floorH: 3.2, groundH: 4.3, wallT: 0.3, ground: 'shops',
    interior: 'apartment', cornice: 'small', balconies: true, roofKit: 'ac' },
  office: { ribbon: true, wall: 'concreteWall', pier: 'concreteCol', frame: 'frameDark', slab: 'slabCarpet',
    groundSlab: 'slabTile', bay: 1.8, floorH: 3.5, groundH: 4.6, wallT: 0.3, ground: 'lobby', interior: 'office',
    perimeterColumns: true, core: true, roofKit: 'ac' },
  clock: { wall: 'stoneWall', pier: 'stonePier', frame: 'frameDark', slab: 'slabWood', groundSlab: 'slabTile',
    bay: 2.5, win: [0.9, 2.1], sill: 1.0, floorH: 3.6, groundH: 4.6, wallT: 0.45, ground: 'hall', interior: 'sparse',
    cornice: 'large', courses: true, keystones: true, clock: true, roofKit: 'belfry' },
  house: { house: true, wall: 'sidingWall', pier: 'sidingWall', frame: 'frameWhite', bay: 2.55, wallT: 0.2 },
};

/** Face of a box toward the inside of the building, for each side. */
const INNER_FACE = [2, 1, 3, 0];

class BuildingGenerator {
  /**
   * Pieces are generated in the frame of the building: from (0, 0, 0) to (w, d, height), side 0 (toward -y)
   * is the front. `place` puts them in the scene.
   * @param {{name: string, w: number, d: number, floors: number, style: string, seed?: number, signs?: number[],
   *   fronts?: number[], backdrop?: boolean, entrance?: number, stairs?: object}} spec w, d: size (m).
   */
  constructor(spec) {
    this.spec = spec;
    this.style = STYLES[spec.style] || STYLES.brick;
    this.random = seeded(spec.seed || hashString(spec.name));
    this.ox = 0;
    this.oy = 0;
    this.oz = 0;
    this.W = spec.w;
    this.D = spec.d;
    this.t = this.style.wallT;
    this.pieces = [];
    this.obstacles = [];
    this.tint = null;
    // The side of the main sign (hotel, warehouse, lobby): the street side of a building of the skyline.
    this.signSide = (spec.fronts || [0])[0];
  }

  rnd(a, b) {
    return a + this.random() * (b - a);
  }

  pick(list) {
    return list[Math.floor(this.random() * list.length)];
  }

  /** A box in building meters (z from the base). */
  box(x0, y0, z0, x1, y1, z1, mat, faces, col) {
    if (x1 - x0 < 0.015 || y1 - y0 < 0.015 || z1 - z0 < 0.015) return null;
    const p = new Piece(MAT[mat], [this.ox + ((x0 + x1) / 2) * M, this.oy + ((y0 + y1) / 2) * M, this.oz + ((z0 + z1) / 2) * M],
      [((x1 - x0) / 2) * M, ((y1 - y0) / 2) * M, ((z1 - z0) / 2) * M]);
    if (MAT[mat] === undefined) throw new Error('Unknown material ' + mat);
    p.faces = faces === undefined ? ALL_SKIN : faces;
    p.col = col || null;
    if (MATERIAL_LIST[p.mat].looks.some((look) => LOOKS[look].decal)) p.u = [0, 0, 0];
    this.pieces.push(p);
    return p;
  }

  /** A box on a facade: a along the side, d depth from the outer face (negative: outside). */
  fbox(side, a0, a1, d0, d1, z0, z1, mat, faces, col) {
    const W = this.W, D = this.D;
    if (side === 0) return this.box(a0, d0, z0, a1, d1, z1, mat, faces, col);
    if (side === 2) return this.box(a0, D - d1, z0, a1, D - d0, z1, mat, faces, col);
    if (side === 1) return this.box(W - d1, a0, z0, W - d0, a1, z1, mat, faces, col);
    return this.box(d0, a0, z0, d1, a1, z1, mat, faces, col);
  }

  /** A box tilted around the axis of a side (awnings, stairs): center at (a, d, z) in facade coordinates. */
  tilted(side, a, d, z, length, depth, thick, angle, mat, col) {
    const W = this.W, D = this.D;
    let x, y, h, q;
    if (side === 0) { x = a; y = d; h = [length / 2, depth / 2, thick / 2]; q = qAxis(1, 0, 0, angle); }
    else if (side === 2) { x = a; y = D - d; h = [length / 2, depth / 2, thick / 2]; q = qAxis(1, 0, 0, -angle); }
    else if (side === 1) { x = W - d; y = a; h = [depth / 2, length / 2, thick / 2]; q = qAxis(0, 1, 0, angle); }
    else { x = d; y = a; h = [depth / 2, length / 2, thick / 2]; q = qAxis(0, 1, 0, -angle); }
    const p = new Piece(MAT[mat], [this.ox + x * M, this.oy + y * M, this.oz + z * M], [h[0] * M, h[1] * M, h[2] * M]);
    p.q = q;
    p.col = col || null;
    this.pieces.push(p);
    return p;
  }

  /** A rotated box, centered at (cx, cy, cz) in building meters. */
  rbox(cx, cy, cz, hx, hy, hz, q, mat, faces, col) {
    const p = new Piece(MAT[mat], [this.ox + cx * M, this.oy + cy * M, this.oz + cz * M], [hx * M, hy * M, hz * M]);
    p.q = q;
    p.faces = faces === undefined ? ALL_SKIN : faces;
    p.col = col || null;
    this.pieces.push(p);
    return p;
  }

  sideRange(side) {
    return side === 0 || side === 2 ? [0, this.W] : [this.t, this.D - this.t];
  }

  wallFaces(side) {
    return setFace(ALL_SKIN, INNER_FACE[side], 2);
  }

  /** Split a facade span into segments of at most `max` meters. */
  segments(a0, a1, max) {
    const n = Math.max(1, Math.ceil((a1 - a0) / max - 1e-6));
    const out = [];
    for (let i = 0; i < n; i++) out.push([a0 + ((a1 - a0) * i) / n, a0 + ((a1 - a0) * (i + 1)) / n]);
    return out;
  }

  // ---------------------------------------------------------------- whole building
  generate() {
    const s = this.style;
    const floors = this.spec.floors;
    this.tint = this.facadeTint();
    if (s.house) return this.house();
    let z = 0;
    this.floor0 = 0.12;
    this.levels = [];
    for (let f = 0; f < floors; f++) {
      const height = f === 0 ? s.groundH : s.floorH;
      this.levels.push([z, z + height]);
      z += height;
    }
    this.top = z;
    if (this.spec.backdrop) return this.backdrop();
    for (let f = 0; f < floors; f++) this.level(f);
    this.roof();
    return this.pieces;
  }

  /**
   * A building of the skyline, outside the play area: its facades on the streets (sides `fronts`) as on the
   * buildings of the game, but with windows of one pane and no shop interiors; blank party walls on the other
   * sides; a roof; and a dark block inside, seen through the windows. About a fifth of the pieces of a playable
   * building of the same size.
   */
  backdrop() {
    const s = this.style;
    // Towers and office blocks stand on their own: facades all around.
    const fronts = s.curtain || s.ribbon ? [0, 1, 2, 3] : this.spec.fronts || [0];
    const t = this.t;
    this.lite = true;
    for (let side = 0; side < 4; side++) {
      if (fronts.includes(side)) {
        for (let f = 0; f < this.levels.length; f++) {
          const [z0, z1] = this.levels[f];
          this.facade(side, f, z0, z1);
          if (s.courses && f > 0) this.band(side, z1 - 0.2, z1, 0.08, 'trim');
        }
      } else {
        const [a0, a1] = this.sideRange(side);
        this.fbox(side, a0, a1, 0, t, 0, this.top, s.curtain ? 'panel' : s.wall, this.wallFaces(side), this.tint);
      }
    }
    const shade = this.rnd(0.75, 1.2);
    this.box(t, t, 0, this.W - t, this.D - t, this.top - 0.25, 'backdropCore', ALL_SKIN,
      [shade, shade * this.rnd(0.95, 1.02), shade * this.rnd(0.95, 1.08)]);
    // Offices: the ceiling lights of each floor, behind the glass.
    if (s.curtain || s.ribbon) {
      for (const [z0, z1] of this.levels.slice(1)) {
        for (let side = 0; side < 4; side++) {
          const [a0, a1] = this.sideRange(side);
          this.fbox(side, a0 + 0.3, a1 - 0.3, t, t + 0.6, z1 - (s.ribbon ? 0.75 : 1.0), z1 - (s.ribbon ? 0.65 : 0.9), 'light');
        }
      }
    }
    this.box(t, t, this.top - 0.25, this.W - t, this.D - t, this.top, 'slabRoof', faceCode([1, 1, 1, 1, 3, 1]));
    this.roof();
    return this.pieces;
  }

  facadeTint() {
    const s = this.spec.style;
    if (s === 'shops') return linear(this.pick([0xd8b48a, 0xc9d3c0, 0xe0c9a8, 0xb9c7d2]));
    if (s === 'brick' || s === 'warehouse') return linear(this.pick([0xffffff, 0xf2e2da, 0xe8d8cf]));
    if (s === 'hotel' || s === 'clock') return linear(this.pick([0xffffff, 0xf6efe2]));
    if (s === 'house') return linear(this.pick([0xdbe6ee, 0xf3ead2, 0xd3e2cf, 0xf0dcd4, 0xffffff]));
    return null;
  }

  level(f) {
    const s = this.style;
    const [z0, z1] = this.levels[f];
    const ts = 0.25;
    this.obstacles = [];
    // Floor of the ground level, then the facades, the slab above, the inside.
    const floorZ = f === 0 ? this.floor0 : z0;
    if (f === 0) this.slabTiles(0, 0.12, s.groundSlab);
    for (let side = 0; side < 4; side++) this.facade(side, f, z0, z1);
    if (s.perimeterColumns || s.core || s.curtain) this.structure(f, floorZ, z1 - ts);
    this.columns(floorZ, z1 - ts);
    this.stairs(f, floorZ, z1);
    this.slabTiles(z1 - ts, z1, f === this.spec.floors - 1 ? 'slabRoof' : s.slab, this.stairHole(f));
    if (s.balconies && f > 0) this.balconies(f, z0);
    if (s.fireEscape && f > 0) this.fireEscape(f, z0, z1);
    this.interior(f, floorZ, z1 - ts);
  }

  /** Floor tiles of about 2 m, around an opening (a stairwell) if there is one. */
  slabTiles(z0, z1, mat, hole) {
    const t = this.t;
    const x0 = t, x1 = this.W - t, y0 = t, y1 = this.D - t;
    const nx = Math.max(1, Math.round((x1 - x0) / 2.2)), ny = Math.max(1, Math.round((y1 - y0) / 2.2));
    const faces = faceCode([0, 0, 0, 0, 3, 2]);
    for (let i = 0; i < nx; i++)
      for (let j = 0; j < ny; j++) {
        const a0 = x0 + ((x1 - x0) * i) / nx, a1 = x0 + ((x1 - x0) * (i + 1)) / nx;
        const b0 = y0 + ((y1 - y0) * j) / ny, b1 = y0 + ((y1 - y0) * (j + 1)) / ny;
        if (!hole || a1 <= hole[0] || a0 >= hole[2] || b1 <= hole[1] || b0 >= hole[3]) {
          this.box(a0, b0, z0, a1, b1, z1, mat, faces);
          continue;
        }
        // The tile around the opening: in front, behind, then on both sides of it.
        this.box(a0, b0, z0, a1, Math.max(b0, hole[1]), z1, mat, faces);
        this.box(a0, Math.min(b1, hole[3]), z0, a1, b1, z1, mat, faces);
        const c0 = Math.max(b0, hole[1]), c1 = Math.min(b1, hole[3]);
        this.box(a0, c0, z0, Math.max(a0, hole[0]), c1, z1, mat, faces);
        this.box(Math.min(a1, hole[2]), c0, z0, a1, c1, z1, mat, faces);
      }
  }

  // ---------------------------------------------------------------- stairs
  /**
   * The stairwell, if the building has stairs (spec.stairs: {side: 'left' or
   * 'right', flip, levels}): two flights and a landing per level, between
   * walls that carry the steps. In "stair coordinates" the flights go up
   * toward +y; flip mirrors them (the stairwell then opens toward +y).
   */
  stairwell() {
    if (this._stairwell !== undefined) return this._stairwell;
    const st = this.spec.stairs;
    if (!st || !this.levels) return (this._stairwell = null);
    const fw = 1.55, dw = 0.12, wt = 0.15, run = 0.27, landing = 1.7;
    const levels = Math.min(st.levels || this.levels.length, this.levels.length);
    let steps = 0;
    for (let f = 0; f < levels; f++) steps = Math.max(steps, this.stepCount(f) / 2);
    const width = 2 * fw + dw;
    const x0 = st.side === 'right' ? this.W - this.t - 0.7 - wt - width : this.t + 0.7 + wt;
    const y1 = this.D - this.t - 0.05 - wt;
    const y0 = y1 - steps * run - landing;
    const flip = !!st.flip;
    // Plan rectangles in building coordinates: the stairwell with its walls, and the way in, in front of it.
    const ys = (a, b) => (flip ? [this.D - b, this.D - a] : [a, b]);
    const [wy0, wy1] = ys(y0, y1 + wt);
    const [ay0, ay1] = ys(y0 - 1.7, y0);
    this._stairwell = { fw, dw, wt, run, x0, x1: x0 + width, y0, y1, flip, levels,
      rect: [x0 - wt, wy0, x0 + width + wt, wy1], access: [x0 - wt, ay0, x0 + width + wt, ay1],
      wood: this.spec.style === 'house' };
    return this._stairwell;
  }

  /** Steps from the floor of a level to the floor above (an even number, about 19 cm high). */
  stepCount(f) {
    const [z0, z1] = this.levels[f];
    const floorZ = f === 0 ? this.floor0 : z0;
    return 2 * Math.max(1, Math.round((z1 - floorZ) / 0.38));
  }

  /** The opening in the slab at the top of level f. */
  stairHole(f) {
    const sw = this.stairwell();
    return sw && f < sw.levels ? sw.rect : null;
  }

  inStairwell(x0, y0, x1, y1, margin) {
    const sw = this.stairwell();
    if (!sw) return false;
    for (const r of [sw.rect, sw.access]) if (x0 < r[2] + margin && x1 > r[0] - margin && y0 < r[3] + margin && y1 > r[1] - margin) return true;
    return false;
  }

  stairs(f, floorZ, z1) {
    const sw = this.stairwell();
    if (!sw) return;
    if (f >= sw.levels) {
      // The floor the stairs arrive at: keep the furniture away from the opening.
      if (f === sw.levels) this.obstacles.push(sw.rect, sw.access);
      return;
    }
    const { fw, dw, wt, run, x0, x1, y0, y1 } = sw;
    const sb = (a0, b0, c0, a1, b1, c1, mat, faces, col) => (sw.flip
      ? this.box(a0, this.D - b1, c0, a1, this.D - b0, c1, mat, faces, col)
      : this.box(a0, b0, c0, a1, b1, c1, mat, faces, col));
    const n = this.stepCount(f), half = n / 2;
    const rise = (z1 - floorZ) / n;
    const zm = floorZ + half * rise;
    const step = sw.wood ? 'stairWood' : 'stairConcrete';
    const wall = sw.wood ? 'partition' : 'concreteWall';
    // Each step is a block under its tread, overlapping the step below it.
    const block = (top) => Math.max(floorZ, top - 0.32);
    for (let i = 0; i < half; i++) {
      const top = floorZ + (i + 1) * rise;
      sb(x0, y0 + i * run, block(top), x0 + fw, y0 + (i + 1) * run, top, step);
      const topB = zm + (i + 1) * rise;
      sb(x0 + fw + dw, y0 + (half - 1 - i) * run, block(topB), x1, y0 + (half - i) * run, topB, step);
    }
    sb(x0, y0 + half * run, block(zm), x1, y1, zm, step);
    // Walls from floor to floor (they stand on the walls of the level below: the slab is open here).
    const zw = f === 0 ? 0 : floorZ;
    sb(x0 + fw, y0, zw, x0 + fw + dw, y0 + half * run, z1, wall);
    sb(x0 - wt, y0, zw, x0, y1 + wt, z1, wall);
    sb(x1, y0, zw, x1 + wt, y1 + wt, z1, wall);
    sb(x0, y1, zw, x1, y1 + wt, z1, wall);
    // Where the stairs end (an upper floor or the roof), a low wall around the opening, except at the top step
    // (between the flights, it stops before the landing to leave headroom there).
    if (f === sw.levels - 1) {
      sb(x0 - wt, y0, z1, x0, y1 + wt, z1 + 1.05, wall);
      sb(x1, y0, z1, x1 + wt, y1 + wt, z1 + 1.05, wall);
      sb(x0, y1, z1, x1, y1 + wt, z1 + 1.05, wall);
      sb(x0, y0 - 0.12, z1, x0 + fw, y0, z1 + 1.05, wall);
      sb(x0 + fw, y0, z1, x0 + fw + dw, y0 + half * run, z1 + 1.05, wall);
    }
    this.obstacles.push(sw.rect, sw.access);
  }

  columnPositions() {
    if (this._columns) return this._columns;
    const t = this.t;
    const xs = [], ys = [];
    const nx = Math.floor((this.W - 2 * t) / 5.5), ny = Math.floor((this.D - 2 * t) / 5.5);
    for (let i = 1; i <= nx; i++) xs.push(t + ((this.W - 2 * t) * i) / (nx + 1));
    for (let j = 1; j <= ny; j++) ys.push(t + ((this.D - 2 * t) * j) / (ny + 1));
    const columns = [];
    for (const x of xs) for (const y of ys) if (!this.inCore(x, y, 0.6) && !this.inStairwell(x, y, x, y, 0.4)) columns.push([x, y]);
    this._columns = columns;
    return columns;
  }

  coreRect() {
    if (!this.style.core) return null;
    const cw = Math.min(5, this.W * 0.32), cd = Math.min(4.4, this.D * 0.3);
    return [this.W / 2 - cw / 2, this.D / 2 - cd / 2, this.W / 2 + cw / 2, this.D / 2 + cd / 2];
  }

  inCore(x, y, margin) {
    const r = this.coreRect();
    return r && x > r[0] - margin && x < r[2] + margin && y > r[1] - margin && y < r[3] + margin;
  }

  columns(z0, z1) {
    for (const [x, y] of this.columnPositions()) {
      this.box(x - 0.22, y - 0.22, z0, x + 0.22, y + 0.22, z1, 'concreteCol');
      this.obstacles.push([x - 0.5, y - 0.5, x + 0.5, y + 0.5]);
    }
  }

  /** Columns along the facades and the concrete core of the frame buildings. */
  structure(f, z0, z1) {
    const s = this.style;
    if (s.perimeterColumns) {
      const inset = this.t + 0.5;
      for (const [x, y] of this.perimeterPositions(inset)) {
        if (this.inStairwell(x, y, x, y, 0.3)) continue;
        this.box(x - 0.2, y - 0.2, z0, x + 0.2, y + 0.2, z1, 'concreteCol');
        this.obstacles.push([x - 0.45, y - 0.45, x + 0.45, y + 0.45]);
      }
    }
    const r = this.coreRect();
    if (r) {
      const wt = 0.25;
      const faces = ALL_SKIN;
      const door = 1.1;
      const mid = (r[0] + r[2]) / 2;
      this.box(r[0], r[1], z0, mid - door / 2, r[1] + wt, z1, 'concreteWall', faces);
      this.box(mid + door / 2, r[1], z0, r[2], r[1] + wt, z1, 'concreteWall', faces);
      this.box(mid - door / 2, r[1], z0 + 2.2, mid + door / 2, r[1] + wt, z1, 'concreteWall', faces);
      this.box(r[0], r[3] - wt, z0, r[2], r[3], z1, 'concreteWall', faces);
      this.box(r[0], r[1] + wt, z0, r[0] + wt, r[3] - wt, z1, 'concreteWall', faces);
      this.box(r[2] - wt, r[1] + wt, z0, r[2], r[3] - wt, z1, 'concreteWall', faces);
      this.obstacles.push([r[0] - 0.3, r[1] - 0.6, r[2] + 0.3, r[3] + 0.3]);
    }
  }

  perimeterPositions(inset) {
    const out = [];
    const nx = Math.max(1, Math.round((this.W - 2 * inset) / 5.5)), ny = Math.max(1, Math.round((this.D - 2 * inset) / 5.5));
    for (let i = 0; i <= nx; i++) {
      const x = inset + ((this.W - 2 * inset) * i) / nx;
      out.push([x, inset], [x, this.D - inset]);
    }
    for (let j = 1; j < ny; j++) {
      const y = inset + ((this.D - 2 * inset) * j) / ny;
      out.push([inset, y], [this.W - inset, y]);
    }
    return out;
  }

  // ---------------------------------------------------------------- facades
  facade(side, f, z0, z1) {
    const s = this.style;
    if (s.curtain) return this.curtainWall(side, f, z0, z1);
    if (s.ribbon && f > 0) return this.ribbonWindows(side, f, z0, z1);
    if (f === 0) return this.groundFacade(side, z0, z1);
    this.windowsFacade(side, f, z0, z1);
  }

  bays(side) {
    const [a0, a1] = this.sideRange(side);
    const n = Math.max(1, Math.round((a1 - a0) / this.style.bay));
    const bw = (a1 - a0) / n;
    const out = [];
    for (let i = 0; i < n; i++) out.push([a0 + i * bw, a0 + (i + 1) * bw]);
    return out;
  }

  /** Piers at the bay limits, and a callback for each opening between them. */
  piers(side, z0, z1, openingWidth, opening) {
    const s = this.style;
    const t = this.t;
    const faces = this.wallFaces(side);
    const bays = this.bays(side);
    const [a0, a1] = this.sideRange(side);
    for (let i = 0; i < bays.length; i++) {
      const [b0, b1] = bays[i];
      const ww = Math.min(openingWidth, b1 - b0 - 0.5);
      const pw = b1 - b0 - ww;
      const p0 = i === 0 ? a0 : b0 - pw / 2;
      this.fbox(side, p0, b0 + pw / 2, 0, t, z0, z1, s.pier, faces, this.tint);
      opening(b0 + pw / 2, b0 + pw / 2 + ww, i);
      if (i === bays.length - 1) this.fbox(side, b1 - pw / 2, a1, 0, t, z0, z1, s.pier, faces, this.tint);
    }
  }

  windowsFacade(side, f, z0, z1) {
    const s = this.style;
    const t = this.t;
    const faces = this.wallFaces(side);
    const [ww, wh] = s.win;
    const sill = s.sill;
    this.piers(side, z0, z1, ww, (w0, w1) => {
      const wz0 = z0 + sill, wz1 = Math.min(z1 - 0.3, wz0 + wh);
      this.fbox(side, w0, w1, 0, t, z0, wz0 - 0.07, s.wall, faces, this.tint);
      this.fbox(side, w0, w1, -0.08, t, wz0 - 0.07, wz0, 'trim', faces);
      let lintel0 = wz1;
      if (s.header) {
        this.fbox(side, w0, w1, 0, t, wz1, wz1 + 0.22, 'trim', faces);
        lintel0 = wz1 + 0.22;
      }
      this.fbox(side, w0, w1, 0, t, lintel0, z1, s.wall, faces, this.tint);
      if (s.keystones) this.fbox(side, (w0 + w1) / 2 - 0.2, (w0 + w1) / 2 + 0.2, -0.06, 0, wz1, wz1 + 0.42, 'trim', faces);
      this.window(side, w0, w1, wz0, wz1, s.grid ? 3 : w1 - w0 > 1.15 ? 2 : 1, s.transom || s.grid);
    });
    if (s.courses) this.band(side, z1 - 0.2, z1, 0.08, 'trim');
    if (f === this.spec.floors - 1 && s.clock) this.clockFace(side, z0, z1);
  }

  /** A window: frame bars, glass panes between them, set back in the wall. */
  window(side, w0, w1, z0, z1, columns, transom) {
    const s = this.style;
    const fd0 = 0.1, fd1 = 0.18, bar = 0.06;
    const frameFaces = ALL_SKIN;
    if (this.lite) {
      columns = 1;
      transom = false;
    }
    this.fbox(side, w0, w1, fd0, fd1, z0, z0 + bar, s.frame, frameFaces);
    this.fbox(side, w0, w1, fd0, fd1, z1 - bar, z1, s.frame, frameFaces);
    this.fbox(side, w0, w0 + bar, fd0, fd1, z0 + bar, z1 - bar, s.frame, frameFaces);
    this.fbox(side, w1 - bar, w1, fd0, fd1, z0 + bar, z1 - bar, s.frame, frameFaces);
    const cuts = [w0 + bar];
    for (let i = 1; i < columns; i++) {
      const a = w0 + ((w1 - w0) * i) / columns;
      this.fbox(side, a - 0.025, a + 0.025, fd0, fd1, z0 + bar, z1 - bar, s.frame, frameFaces);
      cuts.push(a - 0.025, a + 0.025);
    }
    cuts.push(w1 - bar);
    const rows = [z0 + bar];
    if (transom) {
      const zt = z0 + (z1 - z0) * 0.68;
      for (let i = 0; i < cuts.length; i += 2) this.fbox(side, cuts[i], cuts[i + 1], fd0, fd1, zt - 0.025, zt + 0.025, s.frame, frameFaces);
      rows.push(zt - 0.025, zt + 0.025);
    }
    rows.push(z1 - bar);
    for (let i = 0; i < cuts.length; i += 2)
      for (let j = 0; j < rows.length; j += 2) this.fbox(side, cuts[i], cuts[i + 1], 0.135, 0.145, rows[j], rows[j + 1], 'glass');
  }

  /** A band of trim along the whole side, in front of the wall. */
  band(side, z0, z1, depth, mat, col) {
    const [a0, a1] = side === 0 || side === 2 ? [-depth, this.W + depth] : [0, this.D];
    for (const [s0, s1] of this.segments(a0, a1, this.lite ? 12 : 3)) this.fbox(side, s0, s1, -depth, 0, z0, z1, mat, ALL_SKIN, col);
  }

  groundFacade(side, z0, z1) {
    const s = this.style;
    if (s.ground === 'shops') return this.storefronts(side, z0, z1);
    if (s.ground === 'loading') return this.loadingDocks(side, z0, z1);
    if (s.ground === 'lobby') return this.lobby(side, z0, z1);
    return this.hall(side, z0, z1);
  }

  storefronts(side, z0, z1) {
    const s = this.style;
    const t = this.t;
    const faces = this.wallFaces(side);
    const bays = this.bays(side);
    const [a0, a1] = this.sideRange(side);
    const signs = this.spec.signs || [1, 2, 3];
    const awnings = [0xb8342c, 0x2f6e4a, 0x2c4f7c, 0xc9902c];
    const pw = 0.6;
    const glassTop = z0 + 3.0;
    // Stores of 2 bays: piers between stores, a sign and an awning over each.
    for (let i = 0; i < bays.length; i += 2) {
      const b0 = bays[i][0], b1 = bays[Math.min(bays.length - 1, i + 1)][1];
      const s0 = i === 0 ? a0 : b0;
      this.fbox(side, s0, b0 + pw, 0, t, z0, z1, s.pier, faces, this.tint);
      const g0 = b0 + pw, g1 = b1 - (b1 >= a1 - 0.01 ? pw : 0);
      if (b1 >= a1 - 0.01) this.fbox(side, g1, a1, 0, t, z0, z1, s.pier, faces, this.tint);
      const store = (i / 2 + side * 3) % signs.length;
      // Bulkhead, glass and door, then the sign band.
      const doorW = 1.1;
      const door0 = clamp((g0 + g1) / 2 - doorW / 2 + (store % 2 ? 0.8 : -0.8), g0 + 0.3, g1 - doorW - 0.3);
      this.fbox(side, g0, door0, 0.05, 0.25, z0, z0 + 0.5, 'woodDark', faces);
      this.fbox(side, door0 + doorW, g1, 0.05, 0.25, z0, z0 + 0.5, 'woodDark', faces);
      this.shopWindow(side, g0, door0, z0 + 0.5, glassTop);
      this.shopWindow(side, door0 + doorW, g1, z0 + 0.5, glassTop);
      this.shopWindow(side, door0, door0 + doorW, z0, glassTop);
      this.fbox(side, g0, g1, 0, t, glassTop, z1, s.wall, faces, this.tint);
      const signW = 4.8;
      if (g1 - g0 >= signW + 0.2) {
        const mid = (g0 + g1) / 2;
        this.fbox(side, mid - signW / 2, mid + signW / 2, -0.1, 0, glassTop + 0.45, glassTop + 1.05, 'sign' + signs[store]);
      }
      const angle = 0.38;
      const depth = 1.4;
      // Fixed 10 cm into the facade, above the shop window.
      this.tilted(side, (g0 + g1) / 2, 0.1 - Math.cos(angle) * depth / 2, glassTop + 0.25 - Math.sin(angle) * depth / 2,
        g1 - g0 - 0.1, depth, 0.04, angle, 'awning', linear(awnings[(store + side) % awnings.length]));
      if (!this.lite) this.shopInterior(side, g0, g1);
    }
    if (this.spec.style === 'hotel' && side === this.signSide && !this.lite) {
      const mid = (a0 + a1) / 2;
      this.fbox(side, mid - 4.8, mid + 4.8, -0.14, -0.02, z1 - 1.3, z1 - 0.1, 'signHotel');
    }
  }

  shopWindow(side, w0, w1, z0, z1) {
    const frame = this.style.frame;
    const fd0 = 0.08, fd1 = 0.16, bar = 0.05;
    this.fbox(side, w0, w1, fd0, fd1, z1 - bar, z1, frame);
    this.fbox(side, w0, w1, fd0, fd1, z0, z0 + bar, frame);
    const n = this.lite ? 1 : Math.max(1, Math.round((w1 - w0) / 1.3));
    let last = w0;
    for (let i = 1; i <= n; i++) {
      const a = i === n ? w1 : w0 + ((w1 - w0) * i) / n;
      const b0 = i === n ? a - bar : a - bar / 2;
      this.fbox(side, b0, a + (i === n ? 0 : bar / 2), fd0, fd1, z0 + bar, z1 - bar, frame);
      this.fbox(side, last + (i === 1 ? bar : 0), b0, 0.115, 0.125, z0 + bar, z1 - bar, 'glass');
      last = a + bar / 2;
    }
    if (n >= 1) this.fbox(side, w0, w0 + bar, fd0, fd1, z0 + bar, z1 - bar, frame);
  }

  loadingDocks(side, z0, z1) {
    const s = this.style;
    const t = this.t;
    const faces = this.wallFaces(side);
    this.piers(side, z0, z1, 2.6, (w0, w1, i) => {
      if (i % 2 === 0) {
        // A roller door: metal slats. The first one of the entrance side is open (rolled up).
        const open = side === this.spec.entrance && i === 0;
        for (let k = open ? 5 : 0; k < 6; k++) this.fbox(side, w0, w1, 0.08, 0.16, z0 + k * 0.6, z0 + (k + 1) * 0.6, 'machine', faces, linear(0x8a949c));
        if (open) this.fbox(side, w0, w1, 0.08, 0.5, z0 + 3.1, z0 + 3.6, 'machine', faces, linear(0x6c757c));
        this.fbox(side, w0, w1, 0, t, z0 + 3.6, z1, s.wall, faces, this.tint);
      } else {
        this.fbox(side, w0, w1, 0, t, z0, z0 + 1.2, s.wall, faces, this.tint);
        this.window(side, w0, w1, z0 + 1.2, z0 + 3.4, 3, true);
        this.fbox(side, w0, w1, 0, t, z0 + 3.4, z1, s.wall, faces, this.tint);
      }
    });
    const [a0, a1] = this.sideRange(side);
    const mid = (a0 + a1) / 2;
    if (side === this.signSide) this.fbox(side, mid - 2.4, mid + 2.4, -0.1, 0, z1 - 0.85, z1 - 0.25, 'sign7');
  }

  lobby(side, z0, z1) {
    const s = this.style;
    const t = this.t;
    const faces = this.wallFaces(side);
    const [a0, a1] = this.sideRange(side);
    const glassTop = z1 - 0.9;
    // An open doorway on the entrance side, between the columns behind the facade if there are some.
    const doorMid = s.perimeterColumns ? this.W * 0.3 : this.W / 2;
    const door = side === this.spec.entrance ? [doorMid - 0.9, doorMid + 0.9] : null;
    for (const [b0, b1] of this.segments(a0, a1, this.lite ? 6 : 3)) {
      if (door && b0 < door[1] && b1 > door[0]) {
        if (door[0] - b0 > 0.3) this.shopWindow(side, b0, door[0], z0, glassTop);
        if (b1 - door[1] > 0.3) this.shopWindow(side, door[1], b1, z0, glassTop);
        this.fbox(side, door[0] - 0.06, door[0], 0.06, 0.18, z0, glassTop, this.style.frame);
        this.fbox(side, door[1], door[1] + 0.06, 0.06, 0.18, z0, glassTop, this.style.frame);
        this.fbox(side, door[0] - 0.06, door[1] + 0.06, 0.06, 0.18, glassTop - 0.08, glassTop, this.style.frame);
      } else {
        this.shopWindow(side, b0, b1, z0, glassTop);
      }
      this.fbox(side, b0, b1, 0, t, glassTop, z1, s.curtain ? 'panel' : s.wall, faces, this.tint);
    }
    const mid = (a0 + a1) / 2;
    if (side === this.signSide) this.fbox(side, mid - 2.4, mid + 2.4, -0.12, 0, glassTop + 0.15, glassTop + 0.75, 'sign6');
  }

  hall(side, z0, z1) {
    const s = this.style;
    const t = this.t;
    const faces = this.wallFaces(side);
    this.piers(side, z0, z1, 1.6, (w0, w1, i) => {
      const door = side === 0 && i === 1;
      const g0 = door ? z0 : z0 + 0.9;
      if (!door) this.fbox(side, w0, w1, 0, t, z0, g0, s.wall, faces, this.tint);
      this.window(side, w0, w1, g0, z0 + 3.2, 2, true);
      this.fbox(side, w0, w1, 0, t, z0 + 3.2, z1, s.wall, faces, this.tint);
      if (s.keystones) this.fbox(side, (w0 + w1) / 2 - 0.22, (w0 + w1) / 2 + 0.22, -0.07, 0, z0 + 3.2, z0 + 3.7, 'trim', faces);
    });
    this.band(side, z1 - 0.25, z1, 0.1, 'trim');
  }

  curtainWall(side, f, z0, z1) {
    if (f === 0) return this.lobby(side, z0, z1);
    const t = this.t;
    const [a0, a1] = this.sideRange(side);
    // On the skyline, panes of up to 6 m: a fifth of the pieces, and the same look from afar.
    const n = Math.max(1, Math.round((a1 - a0) / (this.lite ? 6 : this.style.bay)));
    const spandrel = 0.75;
    for (let i = 0; i < n; i++) {
      const b0 = a0 + ((a1 - a0) * i) / n, b1 = a0 + ((a1 - a0) * (i + 1)) / n;
      this.fbox(side, b0, b0 + 0.07, 0, 0.16, z0, z1, 'frameDark');
      this.fbox(side, b0 + 0.07, b1, 0.06, 0.075, z0, z1 - spandrel, 'glass');
      this.fbox(side, b0 + 0.07, b1, 0, t, z1 - spandrel, z1, 'panel');
    }
    this.fbox(side, a1 - 0.07, a1, 0, 0.16, z0, z1, 'frameDark');
  }

  ribbonWindows(side, f, z0, z1) {
    const s = this.style;
    const t = this.t;
    const faces = this.wallFaces(side);
    const [a0, a1] = this.sideRange(side);
    const sill = 1.0, head = 0.6;
    for (const [b0, b1] of this.segments(a0, a1, this.lite ? 8 : 3)) {
      this.fbox(side, b0, b1, -0.05, t, z0, z0 + sill, s.wall, faces);
      this.fbox(side, b0, b1, 0, t, z1 - head, z1, s.wall, faces);
    }
    const n = Math.max(1, Math.round((a1 - a0) / (this.lite ? 6 : s.bay)));
    for (let i = 0; i < n; i++) {
      const b0 = a0 + ((a1 - a0) * i) / n, b1 = a0 + ((a1 - a0) * (i + 1)) / n;
      this.fbox(side, b0, b0 + 0.08, 0.04, 0.16, z0 + sill, z1 - head, s.frame);
      this.fbox(side, b0 + 0.08, b1, 0.1, 0.11, z0 + sill, z1 - head, 'glass');
    }
    this.fbox(side, a1 - 0.08, a1, 0.04, 0.16, z0 + sill, z1 - head, s.frame);
  }

  clockFace(side, z0, z1) {
    const [a0, a1] = this.sideRange(side);
    const mid = (a0 + a1) / 2, size = 2.6;
    this.fbox(side, mid - size / 2, mid + size / 2, -0.12, -0.01, z1 - size - 0.25, z1 - 0.25, 'clock');
  }

  // ---------------------------------------------------------------- outside details
  balconies(f, z0) {
    const side = 0;
    const bays = this.bays(side);
    const s = this.style;
    for (let i = 1; i < bays.length; i += 2) {
      const [b0, b1] = bays[i];
      this.fbox(side, b0 + 0.1, b1 - 0.1, -1.2, 0, z0 - 0.15, z0, 'slabConcrete', faceCode([1, 1, 1, 1, 3, 1]));
      for (const [s0, s1] of this.segments(b0 + 0.1, b1 - 0.1, 3)) this.fbox(side, s0, s1, -1.2, -1.15, z0, z0 + 1.0, 'glass');
      this.fbox(side, b0 + 0.1, b1 - 0.1, -1.22, -1.13, z0 + 1.0, z0 + 1.05, s.frame);
    }
  }

  fireEscape(f, z0, z1) {
    const side = 3;
    const [a0, a1] = this.sideRange(side);
    const mid = (a0 + a1) / 2;
    const len = Math.min(5, a1 - a0 - 1);
    const p0 = mid - len / 2, p1 = mid + len / 2;
    const col = linear(0x2a2e33);
    // Anchored 10 cm into the wall.
    this.fbox(side, p0, p1, -1.3, 0.1, z0 - 0.06, z0, 'machine', ALL_SKIN, col);
    this.fbox(side, p0, p1, -1.29, -1.23, z0 + 0.95, z0 + 1.0, 'machine', ALL_SKIN, col);
    for (const a of [p0, p0 + len / 3, p0 + (2 * len) / 3, p1 - 0.04])
      this.fbox(side, a, a + 0.04, -1.28, -1.24, z0, z0 + 0.95, 'machine', ALL_SKIN, col);
    this.fbox(side, p0, p0 + 0.04, -1.3, -0.04, z0 + 0.95, z0 + 1.0, 'machine', ALL_SKIN, col);
    this.fbox(side, p1 - 0.04, p1, -1.3, -0.04, z0 + 0.95, z0 + 1.0, 'machine', ALL_SKIN, col);
    if (f < this.spec.floors - 1) {
      // Stairs to the next platform.
      const rise = z1 - z0, run = len * 0.7;
      const length = Math.hypot(rise, run);
      const angle = Math.atan2(rise, run);
      const p = this.tilted(side, mid, -0.65, z0 + rise / 2, length, 0.7, 0.05, 0, 'machine', col);
      // Tilt around the facade normal (stairs climb along the facade).
      p.q = side === 3 ? qAxis(1, 0, 0, angle) : qAxis(0, 1, 0, -angle);
      p.h = [0.35 * M, (length / 2) * M, 0.025 * M];
    }
  }

  roof() {
    const s = this.style;
    const t = this.t;
    const z = this.top;
    for (let side = 0; side < 4; side++) {
      const faces = this.wallFaces(side);
      const [a0, a1] = this.sideRange(side);
      if (s.curtain) {
        for (const [s0, s1] of this.segments(a0, a1, this.lite ? 12 : 3)) this.fbox(side, s0, s1, 0, t, z, z + 1.1, 'panel', faces);
        continue;
      }
      for (const [s0, s1] of this.segments(a0, a1, this.lite ? 12 : 3)) {
        this.fbox(side, s0, s1, 0, t, z, z + 0.9, s.wall, faces, this.tint);
        this.fbox(side, s0, s1, -0.05, t + 0.05, z + 0.9, z + 1.02, 'trim', faces);
      }
      if (s.cornice === 'large') {
        this.band(side, z - 0.55, z - 0.15, 0.42, 'trim');
        this.band(side, z - 0.15, z, 0.22, 'trim');
      } else if (s.cornice === 'small') {
        this.band(side, z - 0.3, z, 0.18, 'trim');
      }
    }
    const kit = s.roofKit;
    const cx = this.W / 2, cy = this.D / 2;
    if (kit === 'ac' || kit === 'vents') {
      const count = kit === 'ac' ? 3 : 4;
      for (let i = 0; i < count; i++) {
        const x = this.rnd(1.5, this.W - 3), y = this.rnd(1.5, this.D - 2.5);
        if (this.inStairwell(x, y, x + 1.6, y + 1.0, 0.5)) continue;
        if (kit === 'ac') {
          this.box(x, y, z, x + 1.6, y + 1.0, z + 1.1, 'machine');
          this.box(x + 0.4, y + 0.2, z + 1.1, x + 1.2, y + 0.8, z + 1.2, 'machine', ALL_SKIN, linear(0x3a3f45));
        } else {
          this.box(x, y, z, x + 0.6, y + 0.6, z + 1.4, 'machine');
          this.box(x - 0.1, y - 0.1, z + 1.4, x + 0.7, y + 0.7, z + 1.5, 'machine');
        }
      }
    } else if (kit === 'tank') {
      const x = this.W * 0.65, y = this.D * 0.4;
      for (const [dx, dy] of [[0, 0], [1.8, 0], [0, 1.8], [1.8, 1.8]]) this.box(x + dx, y + dy, z, x + dx + 0.18, y + dy + 0.18, z + 1.6, 'woodDark');
      this.box(x - 0.1, y - 0.1, z + 1.6, x + 2.1, y + 2.1, z + 1.75, 'woodDark');
      this.box(x, y, z + 1.75, x + 1.98, y + 1.98, z + 3.0, 'woodDark');
      this.box(x, y, z + 3.0, x + 1.98, y + 1.98, z + 4.2, 'woodDark');
      this.box(x + 0.2, y + 0.2, z + 4.2, x + 1.78, y + 1.78, z + 4.5, 'machine', ALL_SKIN, linear(0x3a3f45));
      this.box(x + 0.6, y + 0.6, z + 4.5, x + 1.38, y + 1.38, z + 4.75, 'machine', ALL_SKIN, linear(0x3a3f45));
    } else if (kit === 'antenna') {
      this.box(cx - 2, cy - 1.6, z, cx + 2, cy + 1.6, z + 2.6, 'concreteWall');
      this.box(cx - 0.1, cy - 0.1, z + 2.6, cx + 0.1, cy + 0.1, z + 9, 'machine');
      this.box(cx - 0.05, cy - 0.05, z + 9, cx + 0.05, cy + 0.05, z + 12, 'machine');
    } else if (kit === 'belfry') {
      const inset = 1.2, h = 4.2;
      const x0 = inset, y0 = inset, x1 = this.W - inset, y1 = this.D - inset;
      // Piers, and lintels resting on them.
      for (const [x, y] of [[x0, y0], [x1 - 1, y0], [x0, y1 - 1], [x1 - 1, y1 - 1], [x0, cy - 0.5], [x1 - 1, cy - 0.5]])
        this.box(x, y, z, x + 1, y + 1, z + h - 1, 'stonePier');
      this.box(x0, y0, z + h - 1, x1, y0 + 1, z + h, 'stoneWall');
      this.box(x0, y1 - 1, z + h - 1, x1, y1, z + h, 'stoneWall');
      this.box(x0, y0 + 1, z + h - 1, x0 + 1, y1 - 1, z + h, 'stoneWall');
      this.box(x1 - 1, y0 + 1, z + h - 1, x1, y1 - 1, z + h, 'stoneWall');
      let zz = z + h;
      for (let k = 0; k < 5; k++) {
        const inset2 = k * 0.75 - 0.2;
        this.box(x0 + inset2, y0 + inset2, zz, x1 - inset2, y1 - inset2, zz + 0.7, k === 0 ? 'trim' : 'slabRoof', faceCode([1, 1, 1, 1, 3, 2]));
        zz += 0.7;
      }
      this.box(cx - 0.08, cy - 0.08, zz, cx + 0.08, cy + 0.08, zz + 2.2, 'machine');
    }
  }

  // ---------------------------------------------------------------- house
  /**
   * A two-floor wood house: clapboard walls on a concrete foundation, a gable
   * roof (ridge along x) with shingles, a porch at the front (side 0), wood
   * stairs to the upper floor.
   */
  house() {
    const t = this.t;
    this.floor0 = 0.45;
    this.levels = [[0, 3.45], [3.45, 6.25]];
    this.top = 6.25;
    this.shutter = linear(this.pick([0x2f4a3a, 0x2b3a55, 0x6a2c2c, 0x3a3a3a]));
    this.white = linear(0xf4f2ec);
    this.obstacles = [];
    // The ground floor stands on a concrete foundation filled up to the floor.
    for (let side = 0; side < 4; side++) {
      const [a0, a1] = this.sideRange(side);
      for (const [s0, s1] of this.segments(a0, a1, 3)) this.fbox(side, s0, s1, 0, t, 0, 0.45, 'concreteWall', this.wallFaces(side));
    }
    this.slabTiles(0, 0.45, 'slabWood');
    for (let f = 0; f < 2; f++) {
      const [z0, z1] = this.levels[f];
      const floorZ = f === 0 ? this.floor0 : z0;
      this.obstacles = [];
      for (let side = 0; side < 4; side++) this.houseFacade(side, f, floorZ, z1);
      this.stairs(f, floorZ, z1);
      this.slabTiles(z1 - 0.2, z1, 'floorWood', this.stairHole(f));
      this.houseInterior(f, floorZ, z1 - 0.2);
    }
    // Corner boards and a trim band between the floors and under the eaves.
    const span = (a, b) => [Math.min(a, b), Math.max(a, b)];
    for (const [x, y] of [[0, 0], [this.W, 0], [0, this.D], [this.W, this.D]]) {
      const sx = x === 0 ? -1 : 1, sy = y === 0 ? -1 : 1;
      for (const [z0, z1] of [[0.45, 3.35], [3.5, 6.0]]) {
        const [ax0, ax1] = span(x - sx * 0.16, x + sx * 0.04), [ay0, ay1] = span(y, y + sy * 0.04);
        this.box(ax0, ay0, z0, ax1, ay1, z1, 'woodTrim', ALL_SKIN, this.white);
        const [bx0, bx1] = span(x, x + sx * 0.04), [by0, by1] = span(y - sy * 0.16, y);
        this.box(bx0, by0, z0, bx1, by1, z1, 'woodTrim', ALL_SKIN, this.white);
      }
    }
    for (let side = 0; side < 4; side++) {
      this.band(side, 3.35, 3.5, 0.04, 'woodTrim', this.white);
      if (side % 2 === 0) this.band(side, 6.0, 6.25, 0.04, 'woodTrim', this.white);
    }
    this.houseRoof();
    this.porch();
    return this.pieces;
  }

  houseFacade(side, f, z0, z1) {
    const t = this.t;
    const s = this.style;
    const faces = this.wallFaces(side);
    const door = side === this.spec.entrance && f === 0;
    this.piers(side, z0, z1, door ? 1.5 : 1.05, (w0, w1, i) => {
      if (door && i === 1) return this.houseDoor(side, w0, w1, z0, z1);
      const wz0 = z0 + 0.85, wz1 = Math.min(z1 - 0.35, wz0 + 1.4);
      this.fbox(side, w0, w1, 0, t, z0, wz0 - 0.06, s.wall, faces, this.tint);
      this.fbox(side, w0 - 0.06, w1 + 0.06, -0.07, t, wz0 - 0.06, wz0, 'woodTrim', faces, this.white);
      this.fbox(side, w0, w1, 0, t, wz1, z1, s.wall, faces, this.tint);
      this.fbox(side, w0 - 0.08, w1 + 0.08, -0.04, 0, wz1, wz1 + 0.14, 'woodTrim', ALL_SKIN, this.white);
      this.window(side, w0, w1, wz0, wz1, 2, true);
      // Shutters on both sides of the window.
      for (const [a0, a1] of [[w0 - 0.46, w0 - 0.08], [w1 + 0.08, w1 + 0.46]])
        this.fbox(side, a0, a1, -0.04, 0, wz0 + 0.02, wz1 - 0.02, 'woodTrim', ALL_SKIN, this.shutter);
    });
  }

  houseDoor(side, w0, w1, z0, z1) {
    const t = this.t;
    const top = z0 + 2.3;
    this.fbox(side, w0, w1, 0, t, top, z1, this.style.wall, this.wallFaces(side), this.tint);
    // Casing around the opening, and two door leaves open inward against the jambs.
    this.fbox(side, w0 - 0.12, w0, -0.04, 0, z0, top, 'woodTrim', ALL_SKIN, this.white);
    this.fbox(side, w1, w1 + 0.12, -0.04, 0, z0, top, 'woodTrim', ALL_SKIN, this.white);
    this.fbox(side, w0 - 0.12, w1 + 0.12, -0.04, 0, top, top + 0.14, 'woodTrim', ALL_SKIN, this.white);
    const leaf = linear(0x7a2e2a);
    this.fbox(side, w0, w0 + 0.05, t, t + 0.72, z0, top - 0.02, 'woodDark', ALL_SKIN, leaf);
    this.fbox(side, w1 - 0.05, w1, t, t + 0.72, z0, top - 0.02, 'woodDark', ALL_SKIN, leaf);
    if (side === 0) this.obstacles.push([w0 - 0.2, 0, w1 + 0.2, t + 1.6]);
  }

  houseRoof() {
    const W = this.W, D = this.D, z = this.top;
    const theta = (35 * Math.PI) / 180, tan = Math.tan(theta), sin = Math.sin(theta), cos = Math.cos(theta);
    const eave = 0.45, gable = 0.35, thick = 0.18;
    const ridgeZ = z + (D / 2) * tan;
    const length = (D / 2 + eave) / cos;
    const qFront = qAxis(1, 0, 0, theta);
    const qBack = qMul(qAxis(0, 0, 1, Math.PI), qFront);
    const roofFaces = faceCode([3, 3, 3, 3, 1, 2]);
    // A point of the front slope: s along the slope from the eave, n along its normal from the underside.
    const front = (s, n) => [-eave + s * cos - n * sin, z - eave * tan + s * sin + n * cos];
    const plane = (x0, x1, s0, s1, n0, n1, mat, faces, col) => {
      const [y, zz] = front((s0 + s1) / 2, (n0 + n1) / 2);
      const h = [(x1 - x0) / 2, (s1 - s0) / 2, (n1 - n0) / 2];
      this.rbox((x0 + x1) / 2, y, zz, h[0], h[1], h[2], qFront, mat, faces, col);
      this.rbox((x0 + x1) / 2, D - y, zz, h[0], h[1], h[2], qBack, mat, faces, col);
    };
    const rows = this.segments(0, length, 2.1);
    for (const [x0, x1] of this.segments(-gable, W + gable, 2.2)) for (const [s0, s1] of rows) plane(x0, x1, s0, s1, 0, thick, 'shingleRoof', roofFaces);
    // Barge boards along the gable edges, a ridge cap, a fascia along the eaves.
    for (const x of [-gable, W + gable - 0.05]) plane(x, x + 0.05, 0, length, -0.25, thick + 0.02, 'woodTrim', ALL_SKIN, this.white);
    for (const [x0, x1] of this.segments(-gable, W + gable, 2.2)) {
      this.box(x0, D / 2 - 0.2, ridgeZ + 0.06, x1, D / 2 + 0.2, ridgeZ + 0.26, 'shingleRoof', faceCode([1, 1, 1, 1, 1, 2]), linear(0x9a9a9a));
      plane(x0, x1, -0.05, 0, -0.15, thick, 'woodTrim', ALL_SKIN, this.white);
    }
    // The gables: rows of clapboard wall following the slopes (hidden under the barge boards), around a small window.
    const wz0 = z + 1.0, wz1 = z + 1.75, ww = 0.35;
    for (const side of [1, 3]) {
      for (let zr = z; zr < ridgeZ - 0.1; zr += 0.25) {
        const half = Math.max(0, D / 2 - (zr + 0.125 - z) / tan);
        if (half < 0.1) continue;
        const spans = zr >= wz0 - 0.01 && zr < wz1 - 0.01 ? [[D / 2 - half, D / 2 - ww], [D / 2 + ww, D / 2 + half]] : [[D / 2 - half, D / 2 + half]];
        for (const [b0, b1] of spans)
          for (const [a0, a1] of this.segments(b0, b1, 3))
            this.fbox(side, a0, a1, 0, this.t, zr, Math.min(zr + 0.25, ridgeZ), 'sidingWall', this.wallFaces(side), this.tint);
      }
      this.window(side, D / 2 - ww, D / 2 + ww, wz0, wz1, 1, false);
      this.fbox(side, D / 2 - ww - 0.08, D / 2 + ww + 0.08, -0.04, 0, wz1, wz1 + 0.12, 'woodTrim', ALL_SKIN, this.white);
      this.fbox(side, D / 2 - ww - 0.06, D / 2 + ww + 0.06, -0.07, 0, wz0 - 0.06, wz0, 'woodTrim', ALL_SKIN, this.white);
    }
    // A brick chimney against the gable of side 3, through the overhang.
    const cy0 = D / 2 + 0.9, cy1 = cy0 + 0.9;
    for (let zc = 0; zc < ridgeZ + 0.9; zc += 1.6)
      this.box(-0.8, cy0, zc, -0.02, cy1, Math.min(zc + 1.6, ridgeZ + 0.9), 'brickPier', ALL_SKIN);
    this.box(-0.88, cy0 - 0.08, ridgeZ + 0.9, 0.06, cy1 + 0.08, ridgeZ + 1.05, 'trim');
  }

  porch() {
    const z = this.floor0;
    const a0 = 1.0, a1 = 6.65, depth = 2.3;
    const mid = this.W > 7 ? 3.825 : this.W / 2;
    for (const [s0, s1] of this.segments(a0, a1, 2.2)) for (const [d0, d1] of this.segments(-depth, 0, 2.3))
      this.fbox(0, s0, s1, d0, d1, 0, z, 'deck', faceCode([1, 1, 1, 1, 3, 2]));
    this.fbox(0, mid - 0.85, mid + 0.85, -depth - 0.3, -depth, 0, 0.3, 'deck', faceCode([1, 1, 1, 1, 3, 2]));
    this.fbox(0, mid - 0.85, mid + 0.85, -depth - 0.6, -depth - 0.3, 0, 0.15, 'deck', faceCode([1, 1, 1, 1, 3, 2]));
    // Posts, a beam on them, and a shed roof from the beam to the wall.
    const beamTop = z + 2.75;
    for (const a of [a0 + 0.1, mid - 1.0, mid + 1.0, a1 - 0.26]) this.fbox(0, a, a + 0.16, -depth + 0.06, -depth + 0.22, z, beamTop - 0.2, 'woodPost', ALL_SKIN, this.white);
    for (const [s0, s1] of this.segments(a0, a1, 2.9)) this.fbox(0, s0, s1, -depth + 0.02, -depth + 0.26, beamTop - 0.2, beamTop, 'woodTrim', ALL_SKIN, this.white);
    const angle = (14 * Math.PI) / 180;
    const over = 0.3, run = depth + over, len = run / Math.cos(angle), thick = 0.12;
    const dMid = -run / 2, zMid = beamTop + (dMid + depth) * Math.tan(angle);
    for (const [s0, s1] of this.segments(a0 - 0.15, a1 + 0.15, 2.2))
      this.tilted(0, (s0 + s1) / 2, dMid - (thick / 2) * Math.sin(angle), zMid + (thick / 2) * Math.cos(angle), s1 - s0, len, thick, angle, 'shingleRoof');
    // A railing on both sides of the steps.
    for (const [s0, s1] of [[a0, mid - 1.0], [mid + 1.0, a1]]) {
      this.fbox(0, s0, s1, -depth + 0.1, -depth + 0.18, z + 0.85, z + 0.95, 'woodTrim', ALL_SKIN, this.white);
      for (let a = s0 + 0.25; a < s1 - 0.1; a += 0.3) this.fbox(0, a, a + 0.05, -depth + 0.11, -depth + 0.17, z, z + 0.85, 'woodTrim', ALL_SKIN, this.white);
    }
  }

  houseInterior(f, z0, z1) {
    const t = this.t, W = this.W, D = this.D;
    // Ceiling lamps.
    for (const [x, y] of [[W * 0.25, D * 0.35], [W * 0.25, D * 0.75], [W * 0.7, D * 0.2]])
      if (this.free(x - 0.2, y - 0.2, x + 0.2, y + 0.2)) this.box(x - 0.18, y - 0.18, z1 - 0.08, x + 0.18, y + 0.18, z1, 'light');
    const cloth = linear(this.pick([0x5a6b7d, 0x8c4a3c, 0x4e6b52, 0x7d6a8c]));
    if (f === 0) {
      // Kitchen along the back wall, a dining table, a sofa facing the front windows.
      const counter = [[-1.4, -0.3, 0, 1.4, 0.3, 0.88, 'woodDark'], [-1.42, -0.32, 0.88, 1.42, 0.32, 0.92, 'wood', linear(0xd8d2c4)],
        [-1.4, 0.0, 1.45, 1.4, 0.3, 2.1, 'woodDark']];
      this.item(t + 1.75, D - t - 0.35, z0, 0, counter);
      this.item(2.6, D * 0.55, z0, 0, [[-0.7, -0.45, 0.72, 0.7, 0.45, 0.76, 'wood'], [-0.66, -0.41, 0, -0.6, -0.35, 0.72, 'wood'],
        [0.6, -0.41, 0, 0.66, -0.35, 0.72, 'wood'], [-0.66, 0.35, 0, -0.6, 0.41, 0.72, 'wood'], [0.6, 0.35, 0, 0.66, 0.41, 0.72, 'wood'],
        [-0.2, -0.95, 0.44, 0.2, -0.55, 0.48, 'wood'], [-0.2, 0.55, 0.44, 0.2, 0.95, 0.48, 'wood'],
        [-0.04, -0.79, 0, 0.04, -0.71, 0.44, 'metalFurn'], [-0.04, 0.71, 0, 0.04, 0.79, 0.44, 'metalFurn']]);
      this.item(2.2, 1.9, z0, 2, [[-1, -0.42, 0, 1, 0.42, 0.42, 'cloth', cloth], [-1, 0.22, 0.42, 1, 0.42, 0.85, 'cloth', cloth],
        [-1, -0.42, 0.42, -0.8, 0.22, 0.65, 'cloth', cloth], [0.8, -0.42, 0.42, 1, 0.22, 0.65, 'cloth', cloth]]);
      this.item(W - t - 0.5, 1.0, z0, 0, [[-0.2, -0.2, 0, 0.2, 0.2, 0.42, 'trim'], [-0.32, -0.32, 0.42, 0.32, 0.32, 1.25, 'leaves']]);
      return;
    }
    // Upper floor: a partition with a wide doorway between the bedroom and the stair landing.
    const px = 5.55, dy0 = 3.0, dy1 = 4.6;
    this.box(px, t, z0, px + 0.12, dy0, z1, 'partition');
    this.box(px, dy1, z0, px + 0.12, D - t, z1, 'partition');
    this.box(px, dy0, z0 + 2.15, px + 0.12, dy1, z1, 'partition');
    this.obstacles.push([px - 0.4, t, px + 0.5, D - t], [px - 1.2, dy0, px + 1.2, dy1]);
    const bed = [[-0.8, -1.0, 0, 0.8, 1.0, 0.3, 'woodDark'], [-0.75, -0.95, 0.3, 0.75, 0.95, 0.52, 'cloth'],
      [-0.8, 1.0, 0, 0.8, 1.08, 0.95, 'woodDark'], [-0.6, 0.55, 0.52, -0.08, 0.9, 0.64, 'cloth'],
      [0.08, 0.55, 0.52, 0.6, 0.9, 0.64, 'cloth'], [-0.75, -0.95, 0.52, 0.75, 0.2, 0.56, 'cloth', cloth]];
    this.item(2.0, D - t - 1.15, z0, 0, bed);
    this.item(4.3, D - t - 0.4, z0, 0, [[-0.5, -0.3, 0, 0.5, 0.3, 2.0, 'woodDark']]);
    this.item(W - t - 1.2, t + 1.2, z0, 1, bed);
    this.item(1.2, 1.3, z0, 0, [[-0.5, -0.25, 0.72, 0.5, 0.25, 0.76, 'wood'], [-0.48, -0.23, 0, -0.44, 0.23, 0.72, 'wood'], [0.44, -0.23, 0, 0.48, 0.23, 0.72, 'wood']]);
  }

  // ---------------------------------------------------------------- inside
  free(x0, y0, x1, y1) {
    if (x0 < this.t + 0.15 || y0 < this.t + 0.15 || x1 > this.W - this.t - 0.15 || y1 > this.D - this.t - 0.15) return false;
    for (const o of this.obstacles) if (x0 < o[2] && x1 > o[0] && y0 < o[3] && y1 > o[1]) return false;
    return true;
  }

  /** Furniture: boxes [x0, y0, z0, x1, y1, z1, material, color] in the item's frame, turned by quarter turns. */
  item(x, y, z, turns, parts) {
    let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
    const placed = parts.map((part) => {
      let [x0, y0, z0, x1, y1, z1] = part;
      for (let k = 0; k < turns; k++) [x0, y0, x1, y1] = [-y1, x0, -y0, x1];
      bx0 = Math.min(bx0, x0); by0 = Math.min(by0, y0); bx1 = Math.max(bx1, x1); by1 = Math.max(by1, y1);
      return [x0, y0, z0, x1, y1, z1, part[6], part[7]];
    });
    if (!this.free(x + bx0, y + by0, x + bx1, y + by1)) return false;
    for (const [x0, y0, z0, x1, y1, z1, mat, col] of placed) this.box(x + x0, y + y0, z + z0, x + x1, y + y1, z + z1, mat, ALL_SKIN, col);
    this.obstacles.push([x + bx0 - 0.3, y + by0 - 0.3, x + bx1 + 0.3, y + by1 + 0.3]);
    return true;
  }

  interior(f, z0, z1) {
    const type = f === 0 ? null : this.style.interior;
    if (this.style.ground === 'lobby' && f === 0) this.lobbyInterior(z0, z1);
    if (type === 'hotel' || type === 'apartment') this.rooms(z0, z1, type);
    const height = z1 - z0;
    const random = () => this.random();
    // Ceiling lights first (they hang under the slab).
    const lights = type === 'office' || f === 0 ? 'panel' : 'lamp';
    for (let x = this.t + 1.4; x < this.W - this.t - 1; x += 2.6)
      for (let y = this.t + 1.3; y < this.D - this.t - 1; y += 2.5) {
        if (type === 'warehouse' && random() < 0.5) continue;
        if (lights === 'panel') {
          if (this.free(x - 0.6, y - 0.15, x + 0.6, y + 0.15)) this.box(x - 0.6, y - 0.15, z1 - 0.05, x + 0.6, y + 0.15, z1, 'light');
        } else if (this.free(x - 0.2, y - 0.2, x + 0.2, y + 0.2)) this.box(x - 0.18, y - 0.18, z1 - 0.07, x + 0.18, y + 0.18, z1, 'light');
      }
    if (!type) return;
    const items = this.furnitureFor(type);
    let placed = 0;
    for (let x = this.t + 1.2; x < this.W - this.t - 1; x += 2.4)
      for (let y = this.t + 1.2; y < this.D - this.t - 1; y += 2.3) {
        if (placed > 22 || random() < 0.25) continue;
        const [make, turns] = items[Math.floor(random() * items.length)];
        if (this.item(x + this.rnd(-0.3, 0.3), y + this.rnd(-0.3, 0.3), z0, turns, make())) placed++;
      }
    if (height > 3.6 && type === 'warehouse') return;
  }

  furnitureFor(type) {
    const cloth = () => linear(this.pick([0x5a6b7d, 0x8c4a3c, 0x4e6b52, 0x7d6a8c, 0xc2b08e, 0x3e4450]));
    const desk = () => {
      const chair = linear(0x2c3036);
      return [[-0.7, -0.35, 0.72, 0.7, 0.35, 0.76, 'wood'], [-0.68, -0.33, 0, -0.64, 0.33, 0.72, 'metalFurn'],
        [0.64, -0.33, 0, 0.68, 0.33, 0.72, 'metalFurn'], [-0.28, 0.12, 0.76, 0.28, 0.16, 1.1, 'screen'],
        [-0.22, -0.97, 0.42, 0.22, -0.55, 0.48, 'cloth', chair], [-0.22, -1.02, 0.44, 0.22, -0.94, 0.95, 'cloth', chair],
        [-0.03, -0.78, 0, 0.03, -0.72, 0.42, 'metalFurn']];
    };
    const bed = () => [[-0.75, -1.0, 0, 0.75, 1.0, 0.3, 'woodDark'], [-0.7, -0.95, 0.3, 0.7, 0.95, 0.52, 'cloth'],
      [-0.75, 1.0, 0, 0.75, 1.08, 0.95, 'woodDark'], [-0.6, 0.55, 0.52, -0.08, 0.9, 0.64, 'cloth'],
      [0.08, 0.55, 0.52, 0.6, 0.9, 0.64, 'cloth'], [-0.7, -0.95, 0.52, 0.7, 0.2, 0.56, 'cloth', cloth()]];
    const sofa = () => {
      const c = cloth();
      return [[-1, -0.42, 0, 1, 0.42, 0.42, 'cloth', c], [-1, 0.22, 0.42, 1, 0.42, 0.85, 'cloth', c],
        [-1, -0.42, 0.42, -0.8, 0.22, 0.65, 'cloth', c], [0.8, -0.42, 0.42, 1, 0.22, 0.65, 'cloth', c],
        [-0.5, -1.3, 0, 0.5, -0.8, 0.42, 'wood']];
    };
    const table = () => [[-0.6, -0.4, 0.72, 0.6, 0.4, 0.76, 'wood'], [-0.56, -0.36, 0, -0.5, -0.3, 0.72, 'wood'],
      [0.5, -0.36, 0, 0.56, -0.3, 0.72, 'wood'], [-0.56, 0.3, 0, -0.5, 0.36, 0.72, 'wood'], [0.5, 0.3, 0, 0.56, 0.36, 0.72, 'wood'],
      [-0.2, -0.85, 0.44, 0.2, -0.45, 0.48, 'wood'], [-0.2, 0.45, 0.44, 0.2, 0.85, 0.48, 'wood'],
      [-0.04, -0.69, 0, 0.04, -0.61, 0.44, 'metalFurn'], [-0.04, 0.61, 0, 0.04, 0.69, 0.44, 'metalFurn']];
    const wardrobe = () => [[-0.5, -0.3, 0, 0.5, 0.3, 2.0, 'woodDark']];
    const plant = () => [[-0.2, -0.2, 0, 0.2, 0.2, 0.42, 'trim'], [-0.32, -0.32, 0.42, 0.32, 0.32, 1.25, 'leaves']];
    const crates = () => {
      const parts = [[-0.6, -0.6, 0, 0.6, 0.6, 0.12, 'wood']];
      const n = 1 + Math.floor(this.random() * 3);
      for (let k = 0; k < n; k++) parts.push([-0.55, -0.55, 0.12 + k * 0.8, 0.55, 0.55, 0.12 + (k + 1) * 0.8, 'wood']);
      return parts;
    };
    const rack = () => {
      const parts = [[-1.2, -0.45, 0, -1.15, 0.45, 2.4, 'machine'], [1.15, -0.45, 0, 1.2, 0.45, 2.4, 'machine']];
      for (const z of [0.1, 1.2, 2.3]) parts.push([-1.15, -0.45, z, 1.15, 0.45, z + 0.06, 'machine', linear(0xd06a20)]);
      for (const z of [0.16, 1.26]) for (const x of [-0.8, 0.3]) parts.push([x, -0.35, z, x + 0.7, 0.35, z + 0.6, 'wood']);
      return parts;
    };
    if (type === 'office') return [[desk, 0], [desk, 2], [desk, 1], [plant, 0], [table, 0]];
    if (type === 'hotel') return [[bed, 0], [bed, 1], [wardrobe, 0], [sofa, 0], [table, 1]];
    if (type === 'apartment') return [[sofa, 0], [sofa, 1], [table, 0], [bed, 0], [wardrobe, 1], [plant, 0]];
    if (type === 'warehouse') return [[crates, 0], [crates, 1], [rack, 0], [rack, 1]];
    return [[table, 0], [plant, 0]];
  }

  /** Partition walls: a corridor along the building, rooms on both sides. */
  rooms(z0, z1) {
    const t = this.t;
    const y = this.D / 2;
    const corridor = 1.6;
    const th = 0.12;
    const door = 0.9, doorH = 2.1;
    const roomW = 3.6;
    for (const wy of [y - corridor / 2, y + corridor / 2]) {
      const n = Math.max(1, Math.round((this.W - 2 * t) / roomW));
      for (let i = 0; i < n; i++) {
        const r0 = t + ((this.W - 2 * t) * i) / n, r1 = t + ((this.W - 2 * t) * (i + 1)) / n;
        const d0 = (r0 + r1) / 2 - door / 2;
        this.box(r0, wy - th / 2, z0, d0, wy + th / 2, z1, 'partition', ALL_SKIN, null);
        this.box(d0 + door, wy - th / 2, z0, r1, wy + th / 2, z1, 'partition');
        this.box(d0, wy - th / 2, z0 + doorH, d0 + door, wy + th / 2, z1, 'partition');
        if (i > 0) {
          this.box(r0 - th / 2, t, z0, r0 + th / 2, y - corridor / 2 - th / 2, z1, 'partition');
          this.box(r0 - th / 2, y + corridor / 2 + th / 2, z0, r0 + th / 2, this.D - t, z1, 'partition');
          this.obstacles.push([r0 - 0.4, t, r0 + 0.4, this.D - t]);
        }
      }
      this.obstacles.push([t, wy - 0.45, this.W - t, wy + 0.45]);
    }
  }

  shopInterior(side, g0, g1) {
    // Shelves of products and a counter, behind the shop window.
    const [z0] = this.levels[0];
    const depth = 1.6;
    const mid = (g0 + g1) / 2;
    const colors = [0xd23c32, 0xf0c030, 0x3a78c8, 0x46a050, 0xf08a28, 0xe8e2d4, 0x8a3ab0];
    const base = this.pieces.length;
    const shelf = (a0, a1) => {
      this.fbox(side, a0, a0 + 0.04, depth, depth + 0.45, z0 + 0.12, z0 + 1.9, 'woodDark');
      this.fbox(side, a1 - 0.04, a1, depth, depth + 0.45, z0 + 0.12, z0 + 1.9, 'woodDark');
      for (const z of [0.3, 0.85, 1.4]) {
        this.fbox(side, a0 + 0.04, a1 - 0.04, depth, depth + 0.45, z0 + z, z0 + z + 0.03, 'woodDark');
        let a = a0 + 0.08;
        while (a < a1 - 0.3) {
          const w = this.rnd(0.12, 0.28);
          this.fbox(side, a, a + w, depth + 0.08, depth + 0.38, z0 + z + 0.03, z0 + z + 0.03 + this.rnd(0.15, 0.4), 'product',
            ALL_SKIN, linear(this.pick(colors)));
          a += w + 0.04;
        }
      }
    };
    if (g1 - g0 > 3) {
      shelf(g0 + 0.3, mid - 0.4);
      this.fbox(side, mid + 0.4, g1 - 0.4, depth + 0.6, depth + 1.2, z0 + 0.12, z0 + 1.05, 'woodDark');
      this.fbox(side, mid + 0.35, g1 - 0.35, depth + 0.55, depth + 1.25, z0 + 1.05, z0 + 1.1, 'wood', ALL_SKIN, linear(0xd8d2c4));
    }
    // Keep the furniture of this floor away from the shop.
    for (let i = base; i < this.pieces.length; i++) {
      const p = this.pieces[i];
      const bb = p.computeBB();
      this.obstacles.push([(bb[0] - this.ox) / M - 0.3, (bb[1] - this.oy) / M - 0.3, (bb[3] - this.ox) / M + 0.3, (bb[4] - this.oy) / M + 0.3]);
    }
  }

  lobbyInterior(z0, z1) {
    const mid = this.W / 2;
    this.box(mid - 1.6, 2.4, z0, mid + 1.6, 3.2, z0 + 1.1, 'woodDark');
    this.box(mid - 1.65, 2.35, z0 + 1.1, mid + 1.65, 3.25, z0 + 1.15, 'wood', ALL_SKIN, linear(0xd8d2c4));
    this.obstacles.push([mid - 2, 2, mid + 2, 3.6]);
    for (const x of [1.5, this.W - 2]) this.item(x, 1.5, z0, 0, [[-0.2, -0.2, 0, 0.2, 0.2, 0.42, 'trim'], [-0.32, -0.32, 0.42, 0.32, 0.32, 1.25, 'leaves']]);
  }
}

/** Height (m) of a building of a style with a number of floors (the house always has 2 floors and a roof). */
const buildingHeight = (style, floors) => {
  const s = STYLES[style] || STYLES.brick;
  if (s.house) return 9.5;
  return s.groundH + (floors - 1) * s.floorH;
};

/** The number of floors of a building of a style that fits in a height (m). */
const floorsForHeight = (style, height) => {
  const s = STYLES[style] || STYLES.brick;
  if (s.house) return 2;
  return Math.max(1, 1 + Math.round((height - s.groundH) / s.floorH));
};

/**
 * Move pieces generated in the frame of a building into the scene: the center of its base at (x, y, z),
 * turned by angle (degrees) around Z.
 */
const place = (pieces, w, d, x, y, z, angle) => {
  const cx = (w * M) / 2, cy = (d * M) / 2;
  const a = (angle || 0) * DEG;
  const q = a ? qAxis(0, 0, 1, a) : null;
  const cos = Math.cos(a), sin = Math.sin(a);
  for (const p of pieces) {
    const lx = p.c[0] - cx, ly = p.c[1] - cy;
    p.c[0] = x + lx * cos - ly * sin;
    p.c[1] = y + lx * sin + ly * cos;
    p.c[2] += z;
    if (q) p.q = p.q ? qMul(q, p.q) : q.slice();
    p.bb = null;
    p.computeBB();
  }
  return q;
};

