"""Bounding box of a GLB model (node translations, rotations and scales applied)."""
import json, struct, sys
import numpy as np

def quat_to_mat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])

def node_matrix(n):
    m = np.eye(4)
    if 'matrix' in n:
        return np.array(n['matrix']).reshape(4, 4).T
    s = np.diag(n.get('scale', [1, 1, 1]))
    r = quat_to_mat(n.get('rotation', [0, 0, 0, 1]))
    m[:3, :3] = r @ s
    m[:3, 3] = n.get('translation', [0, 0, 0])
    return m

def bounds(path):
    data = open(path, 'rb').read()
    length = struct.unpack_from('<I', data, 8)[0]
    clen, ctype = struct.unpack_from('<II', data, 12)
    g = json.loads(data[20:20 + clen])
    lo = np.array([1e9] * 3); hi = np.array([-1e9] * 3)
    def walk(ni, parent):
        n = g['nodes'][ni]
        m = parent @ node_matrix(n)
        nonlocal lo, hi
        if 'mesh' in n:
            for p in g['meshes'][n['mesh']]['primitives']:
                a = g['accessors'][p['attributes']['POSITION']]
                mn, mx = a['min'], a['max']
                for cx in (mn[0], mx[0]):
                    for cy in (mn[1], mx[1]):
                        for cz in (mn[2], mx[2]):
                            v = m @ np.array([cx, cy, cz, 1])
                            lo = np.minimum(lo, v[:3]); hi = np.maximum(hi, v[:3])
        for c in n.get('children', []):
            walk(c, m)
    scene = g['scenes'][g.get('scene', 0)]
    for ni in scene['nodes']:
        walk(ni, np.eye(4))
    return lo.tolist(), hi.tolist()

if __name__ == '__main__':
    for p in sys.argv[1:]:
        lo, hi = bounds(p)
        print(p.split('/')[-1], 'size(x,y,z)=', [round(h - l, 3) for l, h in zip(lo, hi)], 'min', [round(v, 3) for v in lo])
