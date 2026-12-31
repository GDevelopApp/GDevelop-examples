"""Used by the scripts making the maps: the data of the 3D terrain extension, and smooth curves."""
import base64

import numpy as np


def write_number(out, value):
    while value > 127:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)


def write_grid(out, grid):
    grid = grid.astype(np.int64)
    predicted = np.zeros_like(grid)
    predicted[0, 1:], predicted[1:, 0] = grid[0, :-1], grid[:-1, 0]
    predicted[1:, 1:] = grid[1:, :-1] + grid[:-1, 1:] - grid[:-1, :-1]
    zeros = 0
    for error in (grid - predicted).ravel().tolist():
        if error == 0:
            zeros += 1
            continue
        if zeros:
            out.append(0)
            write_number(out, zeros)
            zeros = 0
        write_number(out, error * 2 if error > 0 else -error * 2 - 1)
    if zeros:
        out.append(0)
        write_number(out, zeros)


def encode_terrain(height, layers, color):
    out = bytearray()
    write_grid(out, np.round(height * 65535))
    for index in range(4):
        write_grid(out, np.round(layers[index]) - (255 if index == 0 else 0))
    for index in range(4):
        write_grid(out, np.round(color[index]) - (255 if index < 3 else 0))
    return '2;%d;%s' % (height.shape[0] - 1, base64.b64encode(bytes(out)).decode())


def encode_paint(amount):
    out = bytearray()
    write_grid(out, np.round(np.clip(amount, 0, 1) * 255))
    return '1;256;' + base64.b64encode(bytes(out)).decode()


def smoothstep(value, low, high):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def smooth_path(points, step, closed):
    """A Catmull-Rom curve through the points, resampled every `step` meters."""
    points = np.array(points, float)
    count = len(points)
    result = []
    for index in range(count if closed else count - 1):
        if closed:
            a, b, c, d = [points[(index + k) % count] for k in (-1, 0, 1, 2)]
        else:
            a, b, c, d = [points[np.clip(index + k, 0, count - 1)] for k in (-1, 0, 1, 2)]
        # Centripetal: no loop in tight bends.
        t = [0]
        for p, q in ((a, b), (b, c), (c, d)):
            t.append(t[-1] + max(np.linalg.norm(q[:2] - p[:2]), 1e-3) ** 0.5)
        for time in np.linspace(t[1], t[2], 60, endpoint=False):
            mix = lambda p, q, i, j: p * (t[j] - time) / (t[j] - t[i]) + q * (time - t[i]) / (t[j] - t[i])
            ab, bc, cd = mix(a, b, 0, 1), mix(b, c, 1, 2), mix(c, d, 2, 3)
            result.append(mix(mix(ab, bc, 0, 2), mix(bc, cd, 1, 3), 1, 2))
    result = np.array(result + ([result[0]] if closed else [points[-1]]))
    lengths = np.r_[0, np.cumsum(np.hypot(*np.diff(result[:, :2], axis=0).T))]
    samples = np.linspace(0, lengths[-1], max(2, round(lengths[-1] / step)) + 1)
    path = np.stack([np.interp(samples, lengths, result[:, i]) for i in range(result.shape[1])], 1)
    return path[:-1] if closed else path
