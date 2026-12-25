// ---------------------------------------------------------------- rendering

const VERT_DECL = `
attribute float aFace;
attribute vec4 aUvo;
attribute vec2 aMat;
uniform highp sampler2D uMatTable;
varying vec2 vUvA;
flat varying float vAlb;
flat varying float vNrm;
flat varying vec3 vTintA;
flat varying vec4 vPbr;
varying vec3 vTanV;
varying vec3 vBitV;
varying vec3 vLocal;
flat varying vec3 vScale;
flat varying int vCode;
flat varying float vHeat;
`;

const VERT_MAIN = `
{
  vec3 sc = vec3(length(instanceMatrix[0].xyz), length(instanceMatrix[1].xyz), length(instanceMatrix[2].xyz));
  vec3 lp = (position + 0.5) * sc;
  vec3 bp = lp + aUvo.xyz;
  int face = int(aFace + 0.5);
  int code = int(aMat.y + 0.5);
  int sel = (code >> (2 * face)) & 3;
  int row = int(aMat.x + 0.5);
  vec4 tA = texelFetch(uMatTable, ivec2(sel * 3, row), 0);
  vec4 tB = texelFetch(uMatTable, ivec2(sel * 3 + 1, row), 0);
  vec4 tC = texelFetch(uMatTable, ivec2(sel * 3 + 2, row), 0);
  vec3 ua; vec3 va;
  if (face < 2) { ua = vec3(0.0, face == 0 ? 1.0 : -1.0, 0.0); va = vec3(0.0, 0.0, 1.0); }
  else if (face < 4) { ua = vec3(face == 2 ? -1.0 : 1.0, 0.0, 0.0); va = vec3(0.0, 0.0, 1.0); }
  else { ua = vec3(1.0, 0.0, 0.0); va = vec3(0.0, face == 4 ? 1.0 : -1.0, 0.0); }
  float pu = dot(bp, ua);
  float pv = dot(bp, va);
  if (tC.w >= 0.0) {
    // Decal (sign, clock): one copy of the texture, read left to right from outside.
    float rows = floor(tC.w / 64.0);
    float decalRow = tC.w - rows * 64.0;
    // The layer mirrors Y: read the decal from its other end so that the text is not mirrored.
    float uL = 1.0 - (pu + ((ua.x + ua.y + ua.z) < 0.0 ? tA.z : 0.0)) / tA.z;
    float vL = clamp((pv + ((va.x + va.y + va.z) < 0.0 ? tA.w : 0.0)) / tA.w, 0.02, 0.98);
    vUvA = vec2(uL, (decalRow + 1.0 - vL) / rows);
  } else {
    vUvA = vec2(pu / tA.z, 1.0 - pv / tA.w);
  }
  vAlb = tA.x;
  vNrm = tA.y;
  vTintA = tB.rgb;
  vPbr = vec4(tB.a, tC.x, tC.y, tC.z);
  mat3 im = mat3(instanceMatrix);
  vTanV = normalize(mat3(modelViewMatrix) * (im * ua));
  vBitV = normalize(mat3(modelViewMatrix) * (im * va));
  vLocal = lp;
  vScale = sc;
  vCode = code;
  vHeat = aUvo.w;
}
`;

const FRAG_DECL = `
uniform highp sampler2DArray uAlbedo;
uniform highp sampler2DArray uNormals;
uniform vec3 uHeatColor;
varying vec2 vUvA;
flat varying float vAlb;
flat varying float vNrm;
flat varying vec3 vTintA;
flat varying vec4 vPbr;
varying vec3 vTanV;
varying vec3 vBitV;
varying vec3 vLocal;
flat varying vec3 vScale;
flat varying int vCode;
flat varying float vHeat;
`;

const FRAG_MAP = `
  vec4 albedoTexel = texture(uAlbedo, vec3(vUvA, vAlb));
  diffuseColor.rgb *= albedoTexel.rgb * vTintA;
`;

const FRAG_NORMAL = `
  {
    vec3 mapN = texture(uNormals, vec3(vUvA, vNrm)).xyz * 2.0 - 1.0;
    mapN.xy *= vPbr.w;
    normal = normalize(normalize(vTanV) * mapN.x + normalize(vBitV) * mapN.y + normal * mapN.z);
  }
`;

// The layer is drawn in a half-float target: a glint brighter than 65504 (a
// shiny shard seen at a grazing angle in the sun) becomes infinite there, and
// the bloom turns it into NaN over the whole screen (a black frame).
const FRAG_OUTPUT = `
#include <opaque_fragment>
  gl_FragColor.rgb = any(isnan(gl_FragColor.rgb)) ? vec3(0.0) : min(gl_FragColor.rgb, vec3(64.0));
`;

const FRAG_EMISSIVE = `
  totalEmissiveRadiance += diffuseColor.rgb * vPbr.z;
  if (vHeat > 0.001) {
    // Cut faces glow near the cut, while they cool down.
    float d = 1e5;
    if (((vCode >> 0) & 3) == 0) d = min(d, vScale.x - vLocal.x);
    if (((vCode >> 2) & 3) == 0) d = min(d, vLocal.x);
    if (((vCode >> 4) & 3) == 0) d = min(d, vScale.y - vLocal.y);
    if (((vCode >> 6) & 3) == 0) d = min(d, vLocal.y);
    if (((vCode >> 8) & 3) == 0) d = min(d, vScale.z - vLocal.z);
    if (((vCode >> 10) & 3) == 0) d = min(d, vLocal.z);
    totalEmissiveRadiance += uHeatColor * (vHeat * exp(-d / 2.5) * 4.0);
  }
`;

/** Shared GPU resources: texture arrays, material table, materials, geometries. */
const createRenderResources = (scene) => {
  const imageManager = scene.getGame().getImageManager();
  const getImage = (name) => {
    const texture = imageManager.getPIXITexture(name.includes('/') ? name : 'mat/' + name);
    const source = texture && texture.baseTexture && texture.baseTexture.resource && texture.baseTexture.resource.source;
    return source && source.width ? source : null;
  };
  const SIZE = 512;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  const makeArray = (names, srgb) => {
    const data = new Uint8Array(SIZE * SIZE * 4 * names.length);
    names.forEach((name, i) => {
      const image = name === 'flat' ? null : getImage(name);
      if (image) {
        ctx.clearRect(0, 0, SIZE, SIZE);
        ctx.drawImage(image, 0, 0, SIZE, SIZE);
        data.set(ctx.getImageData(0, 0, SIZE, SIZE).data, i * SIZE * SIZE * 4);
      } else {
        const fill = name === 'flat' || name.endsWith('_n') ? [128, 128, 255, 255] : [200, 200, 200, 255];
        for (let k = i * SIZE * SIZE * 4; k < (i + 1) * SIZE * SIZE * 4; k += 4) data.set(fill, k);
        if (name !== 'flat') console.warn('Destruction: missing texture mat/' + name);
      }
    });
    const texture = new THREE.DataArrayTexture(data, SIZE, SIZE, names.length);
    texture.format = THREE.RGBAFormat;
    texture.type = THREE.UnsignedByteType;
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.magFilter = THREE.LinearFilter;
    texture.minFilter = THREE.LinearMipmapLinearFilter;
    texture.generateMipmaps = true;
    texture.anisotropy = 8;
    texture.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    texture.needsUpdate = true;
    return texture;
  };
  const albedo = makeArray(TEXTURES, true);
  const normals = makeArray(NORMALS, false);

  // Material table: a row per material, 3 texels per look (4 looks).
  const baseMaterials = MATERIAL_LIST.filter((m) => m.row === m.id);
  const rows = baseMaterials.length;
  const table = new Float32Array(12 * rows * 4);
  const color = new THREE.Color();
  baseMaterials.forEach((m, row) => {
    m.looks.forEach((lookName, sel) => {
      const look = LOOKS[lookName];
      const o = (row * 12 + sel * 3) * 4;
      const size = look.size || [1, 1];
      table[o] = Math.max(0, TEXTURES.indexOf(look.tex));
      table[o + 1] = Math.max(0, NORMALS.indexOf(look.nrm || 'flat'));
      table[o + 2] = size[0] * M;
      table[o + 3] = size[1] * M;
      color.setHex(look.color === undefined ? 0xffffff : look.color);
      table[o + 4] = color.r; table[o + 5] = color.g; table[o + 6] = color.b;
      table[o + 7] = look.rough === undefined ? 0.8 : look.rough;
      table[o + 8] = look.metal || 0;
      table[o + 9] = look.emis || 0;
      table[o + 10] = look.nstr === undefined ? 1 : look.nstr;
      table[o + 11] = look.decal ? look.decal[1] * 64 + look.decal[0] : -1;
    });
  });
  const matTable = new THREE.DataTexture(table, 12, rows, THREE.RGBAFormat, THREE.FloatType);
  matTable.magFilter = matTable.minFilter = THREE.NearestFilter;
  matTable.needsUpdate = true;

  const uniforms = {
    uAlbedo: { value: albedo },
    uNormals: { value: normals },
    uMatTable: { value: matTable },
    uHeatColor: { value: new THREE.Color(1.0, 0.42, 0.08) },
  };
  const pieceMaterial = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0 });
  pieceMaterial.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + VERT_DECL)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VERT_MAIN);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + FRAG_DECL)
      .replace('#include <map_fragment>', FRAG_MAP)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vPbr.x;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vPbr.y;')
      .replace('#include <normal_fragment_maps>', FRAG_NORMAL)
      .replace('#include <emissivemap_fragment>', FRAG_EMISSIVE)
      .replace('#include <opaque_fragment>', FRAG_OUTPUT);
  };
  pieceMaterial.customProgramCacheKey = () => 'destructionPieces1';

  const glassMaterial = new THREE.MeshStandardMaterial({
    color: 0x6f8a9c, roughness: 0.04, metalness: 0.35, transparent: true, opacity: 0.42,
    envMapIntensity: 1.8, depthWrite: false,
  });
  glassMaterial.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', FRAG_OUTPUT);
  };
  glassMaterial.customProgramCacheKey = () => 'destructionGlass1';

  // A box with the index of its face on each vertex.
  const box = new THREE.BoxGeometry(1, 1, 1);
  const faces = new Float32Array(box.attributes.position.count);
  for (let i = 0; i < faces.length; i++) faces[i] = Math.floor(i / 4);
  box.setAttribute('aFace', new THREE.BufferAttribute(faces, 1));

  // An irregular chunk for the small fragments: the corners of a box, moved.
  const random = seeded(99);
  let rock = new THREE.BoxGeometry(1, 1, 1);
  rock.setAttribute('aFace', new THREE.BufferAttribute(faces.slice(), 1));
  const offsets = [];
  for (let k = 0; k < 8; k++) offsets.push([(random() - 0.5) * 0.34, (random() - 0.5) * 0.34, (random() - 0.5) * 0.34]);
  const pos = rock.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const key = (pos.getX(i) > 0 ? 1 : 0) + (pos.getY(i) > 0 ? 2 : 0) + (pos.getZ(i) > 0 ? 4 : 0);
    pos.setXYZ(i, pos.getX(i) * 0.92 + offsets[key][0], pos.getY(i) * 0.92 + offsets[key][1], pos.getZ(i) * 0.92 + offsets[key][2]);
  }
  rock = rock.toNonIndexed();
  rock.computeVertexNormals();

  return { albedo, normals, matTable, pieceMaterial, glassMaterial, box, rock };
};

/** Column-major matrix of a box: translation c, rotation q, size 2h. */
const writeMatrix = (arr, o, c, q, h) => {
  let x = 0, y = 0, z = 0, w = 1;
  if (q) { x = q[0]; y = q[1]; z = q[2]; w = q[3]; }
  const x2 = x + x, y2 = y + y, z2 = z + z;
  const xx = x * x2, xy = x * y2, xz = x * z2, yy = y * y2, yz = y * z2, zz = z * z2;
  const wx = w * x2, wy = w * y2, wz = w * z2;
  // A box without thickness would divide by zero in the normal transform, and
  // the bloom would spread that NaN pixel over the screen.
  const sx = Math.max(h[0] * 2, 0.05), sy = Math.max(h[1] * 2, 0.05), sz = Math.max(h[2] * 2, 0.05);
  arr[o] = (1 - (yy + zz)) * sx; arr[o + 1] = (xy + wz) * sx; arr[o + 2] = (xz - wy) * sx; arr[o + 3] = 0;
  arr[o + 4] = (xy - wz) * sy; arr[o + 5] = (1 - (xx + zz)) * sy; arr[o + 6] = (yz + wx) * sy; arr[o + 7] = 0;
  arr[o + 8] = (xz + wy) * sz; arr[o + 9] = (yz - wx) * sz; arr[o + 10] = (1 - (xx + yy)) * sz; arr[o + 11] = 0;
  arr[o + 12] = c[0]; arr[o + 13] = c[1]; arr[o + 14] = c[2]; arr[o + 15] = 1;
};

/**
 * Instances of a geometry: pieces or particles are added and removed (the last
 * one fills the hole), only the changed part is sent to the GPU.
 */
class InstancePool {
  constructor(group, geometry, material, capacity, castShadow) {
    this.group = group;
    this.geometry = geometry;
    this.material = material;
    this.castShadow = castShadow;
    this.count = 0;
    this.capacity = 0;
    this.items = [];
    this.mesh = null;
    this.dirtyMin = Infinity;
    this.dirtyMax = -1;
    this.allocate(capacity);
  }

  allocate(capacity) {
    const geometry = this.geometry.clone();
    const matrices = new Float32Array(capacity * 16);
    const uvo = new Float32Array(capacity * 4);
    const mat = new Float32Array(capacity * 2);
    const colors = new Float32Array(capacity * 3).fill(1);
    const old = this.mesh;
    if (old) {
      matrices.set(old.instanceMatrix.array);
      uvo.set(old.geometry.attributes.aUvo.array);
      mat.set(old.geometry.attributes.aMat.array);
      colors.set(old.instanceColor.array);
      this.group.remove(old);
      old.geometry.dispose();
    }
    const uvoAttribute = new THREE.InstancedBufferAttribute(uvo, 4);
    const matAttribute = new THREE.InstancedBufferAttribute(mat, 2);
    geometry.setAttribute('aUvo', uvoAttribute);
    geometry.setAttribute('aMat', matAttribute);
    const mesh = new THREE.InstancedMesh(geometry, this.material, capacity);
    mesh.instanceMatrix = new THREE.InstancedBufferAttribute(matrices, 16);
    mesh.instanceColor = new THREE.InstancedBufferAttribute(colors, 3);
    for (const a of [mesh.instanceMatrix, mesh.instanceColor, uvoAttribute, matAttribute]) a.setUsage(THREE.DynamicDrawUsage);
    mesh.count = this.count;
    mesh.frustumCulled = false;
    mesh.castShadow = this.castShadow;
    mesh.receiveShadow = true;
    this.group.add(mesh);
    this.mesh = mesh;
    this.capacity = capacity;
    this.attributes = [mesh.instanceMatrix, mesh.instanceColor, uvoAttribute, matAttribute];
    this.dirtyMin = 0;
    this.dirtyMax = this.count - 1;
  }

  add(item) {
    if (this.count >= this.capacity) this.allocate(Math.ceil(this.capacity * 1.5) + 64);
    const slot = this.count++;
    this.items[slot] = item;
    item.pool = this;
    item.slot = slot;
    this.write(item);
    this.mesh.count = this.count;
  }

  remove(item) {
    if (item.pool !== this) return;
    const slot = item.slot;
    const last = --this.count;
    if (slot !== last) {
      const moved = this.items[last];
      this.items[slot] = moved;
      moved.slot = slot;
      this.write(moved);
    }
    this.items[last] = null;
    item.pool = null;
    item.slot = -1;
    this.mesh.count = this.count;
  }

  mark(slot) {
    if (slot < this.dirtyMin) this.dirtyMin = slot;
    if (slot > this.dirtyMax) this.dirtyMax = slot;
  }

  write(item) {
    const slot = item.slot;
    const mesh = this.mesh;
    writeMatrix(mesh.instanceMatrix.array, slot * 16, item.c, item.q, item.h);
    const uvo = mesh.geometry.attributes.aUvo.array;
    uvo[slot * 4] = item.u[0]; uvo[slot * 4 + 1] = item.u[1]; uvo[slot * 4 + 2] = item.u[2]; uvo[slot * 4 + 3] = item.heat;
    const mat = mesh.geometry.attributes.aMat.array;
    mat[slot * 2] = MATERIAL_LIST[item.mat].row; mat[slot * 2 + 1] = item.faces;
    const colors = mesh.instanceColor.array;
    const col = item.col;
    colors[slot * 3] = col ? col[0] : 1; colors[slot * 3 + 1] = col ? col[1] : 1; colors[slot * 3 + 2] = col ? col[2] : 1;
    this.mark(slot);
  }

  writeTransform(item) {
    writeMatrix(this.mesh.instanceMatrix.array, item.slot * 16, item.c, item.q, item.h);
    this.mark(item.slot);
  }

  writeHeat(item) {
    this.mesh.geometry.attributes.aUvo.array[item.slot * 4 + 3] = item.heat;
    this.mark(item.slot);
  }

  /** Send the changed instances to the GPU. */
  flush() {
    if (this.dirtyMax < this.dirtyMin) return;
    const min = this.dirtyMin, max = Math.min(this.dirtyMax, this.capacity - 1);
    for (const attribute of this.attributes) {
      attribute.clearUpdateRanges();
      attribute.addUpdateRange(min * attribute.itemSize, (max - min + 1) * attribute.itemSize);
      attribute.needsUpdate = true;
    }
    this.dirtyMin = Infinity;
    this.dirtyMax = -1;
    if (this.culled) {
      // A mesh of pieces that do not move: skipped when its bounds are out of view.
      this.mesh.computeBoundingSphere();
      this.mesh.frustumCulled = true;
    }
  }

  dispose() {
    this.group.remove(this.mesh);
    this.mesh.geometry.dispose();
  }
}
