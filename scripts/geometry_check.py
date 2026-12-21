#!/usr/bin/env python3
"""Pre-render geometry test for the building data (.bin: float32 xyz per vertex, then uint32 part id per vertex; three vertices per triangle).

  python3 geometry_check.py buildings.bin central.bin

Reports triangles with no area (their normal has zero length, and a shader that normalises it gets NaN) and
slivers (very thin triangles, which rasterise as stray single pixels and flicker). Both are normal in survey data, so they are
reported, not failed: the page's shaders must guard normalize() against a zero normal. Exits 1 only for non-finite coordinates.
"""
import sys, numpy as np
fail = False
for f in sys.argv[1:]:
    raw = np.fromfile(f, dtype=np.uint8); nv = raw.size // 16
    P = raw[: nv * 12].view(np.float32).reshape(-1, 3).astype(np.float64); T = P[: nv // 3 * 3].reshape(-1, 3, 3)
    bad = int((~np.isfinite(P)).any(1).sum())
    e = np.stack([np.linalg.norm(T[:, 1] - T[:, 0], axis=1), np.linalg.norm(T[:, 2] - T[:, 1], axis=1), np.linalg.norm(T[:, 0] - T[:, 2], axis=1)], 1)
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; longest = e.max(1)
    zero = area < 1e-8; height = np.where(longest > 0, 2 * area / np.maximum(longest, 1e-12), 0); sliver = (~zero) & (height < .01) & (longest > 1)
    print(f"{f}: {len(T)} triangles, {bad} non-finite vertices, {int(zero.sum())} with zero area, {int(sliver.sum())} slivers thinner than 1 cm and longer than 1 m")
    fail |= bad > 0
sys.exit(1 if fail else 0)
