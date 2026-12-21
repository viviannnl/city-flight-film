"""HK LandsD 3D Tiles (building, finest R0 level) -> local metres around ORIGIN. Run from a folder that holds data/ (tiles + building_tileset.json); put this file in a tools/ folder beside data/.
Env: ORIGIN="lat,lon"  BEARING=camera heading  CROP="xmax,zmin,zmax"  NAME=output name  LEAVES=leaf list json from hk_fetch_tiles.py.
World frame for the scene: origin at ORIGIN (on Nathan Road), y up, -z = looking north along Nathan Road, x = right of that.
Writes ../buildings.bin: [nTri*3 vertices] float32 xyz, then uint32 part id per vertex; plus buildings.json meta."""
import json, math, struct, glob, os, sys
import numpy as np
D = os.path.join(os.path.dirname(__file__), '..', 'data')
ORIGIN = tuple(map(float, os.environ.get('ORIGIN', '22.31931,114.16943').split(',')))       # Nathan Rd x Argyle St
BEARING = float(os.environ.get('BEARING', 169.2))                      # camera heading (deg from north): 169.2 = looking south down Nathan Road
XMAX, ZMIN, ZMAX = map(float, os.environ.get('CROP', '235,-520,140').split(','))    # crop box in scene frame
NAME = os.environ.get('NAME', 'buildings'); LEAVES = os.environ.get('LEAVES')
t = json.load(open(os.path.join(D, 'building_tileset.json'))); T = np.array(t['root']['transform']).reshape(4, 4).T
def ecef(lat, lon, h=0):
    a = 6378137.0; e2 = 6.69437999014e-3; la, lo = math.radians(lat), math.radians(lon); N = a / math.sqrt(1 - e2 * math.sin(la) ** 2)
    return np.array([(N + h) * math.cos(la) * math.cos(lo), (N + h) * math.cos(la) * math.sin(lo), (N * (1 - e2) + h) * math.sin(la)])
la, lo = map(math.radians, ORIGIN); O = ecef(*ORIGIN)
E = np.array([-math.sin(lo), math.cos(lo), 0]); Nn = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)]); U = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
b = math.radians(BEARING); F = math.sin(b) * E + math.cos(b) * Nn; Rt = math.cos(b) * E - math.sin(b) * Nn   # forward along the road, right of it
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(g, bin_, i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]; n = NC[a['type']]; dt = np.dtype(CT[a['componentType']])
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0) or n * dt.itemsize
    raw = np.frombuffer(bin_, dtype=np.uint8, count=st * (a['count'] - 1) + n * dt.itemsize, offset=off)
    out = np.lib.stride_tricks.as_strided(raw, shape=(a['count'], st), strides=(st, 1))[:, :n * dt.itemsize].copy().view(dt).reshape(a['count'], n)
    return out.astype(np.float64) if n > 1 or a['componentType'] == 5126 else out[:, 0]
pos_all, id_all = [], []; pid = 0; files = sorted(os.path.join(D, q) for q in json.load(open(os.path.join(D, LEAVES))) if os.path.exists(os.path.join(D, q))) if LEAVES else sorted(glob.glob(os.path.join(D, 'Data', 'F_Tile_*', '*+R0_*.b3dm')))
for f in files:
    by = open(f, 'rb').read()
    if by[:4] != b'b3dm' or len(by) < 60: bad = globals().get('bad', 0) + 1; globals()['bad'] = bad; print('skip', os.path.basename(f), len(by), by[:40]); continue
    _, _, _, ftj, ftb, btj, btb = struct.unpack('<4s6I', by[:28]); o = 28 + ftj + ftb + btj + btb
    ft = json.loads(by[28:28 + ftj]); rtc = np.array(ft.get('RTC_CENTER', [0, 0, 0]))
    glb = by[o:]
    if len(glb) < 28: pid += 4096; continue      # tile with no geometry
    jl = struct.unpack('<I', glb[12:16])[0]; g = json.loads(glb[20:20 + jl]); bo = 20 + jl
    if bo + 8 > len(glb):
        eb = f[:-5] + '.bin'
        if not os.path.exists(eb): pid += 4096; continue
        bin_ = open(eb, 'rb').read(); bl = None
    if bo + 8 <= len(glb): bl = struct.unpack('<I', glb[bo:bo + 4])[0]; bin_ = glb[bo + 8:bo + 8 + bl]
    def nodemat(n):
        if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
        M = np.eye(4)
        if 'translation' in n: M[:3, 3] = n['translation']
        if 'rotation' in n or 'scale' in n: raise SystemExit('node TRS not handled')
        return M
    stack = [(i, np.eye(4)) for i in g['scenes'][g.get('scene', 0)]['nodes']]
    while stack:
        i, M = stack.pop(); n = g['nodes'][i]; M = M @ nodemat(n)
        stack += [(c, M) for c in n.get('children', [])]
        if 'mesh' not in n: continue
        for pr in g['meshes'][n['mesh']]['primitives']:
            P = acc(g, bin_, pr['attributes']['POSITION']); B = acc(g, bin_, pr['attributes']['_BATCHID']).astype(np.int64) if '_BATCHID' in pr['attributes'] else np.zeros(len(P), np.int64)
            idx = acc(g, bin_, pr['indices']).astype(np.int64) if 'indices' in pr else np.arange(len(P))
            P = (M @ np.c_[P, np.ones(len(P))].T).T[:, :3]
            P = np.c_[P[:, 0], -P[:, 2], P[:, 1]] + rtc               # glTF y-up -> 3D Tiles z-up
            W = (T @ np.c_[P, np.ones(len(P))].T).T[:, :3] - O          # ECEF relative to origin
            x = W @ Rt; y = W @ U; z = -(W @ F)
            V = np.c_[x, y, z][idx]; bid = B[idx] + pid
            c = V.reshape(-1, 3, 3).mean(1); keep = (np.abs(c[:, 0]) < XMAX) & (c[:, 2] > ZMIN) & (c[:, 2] < ZMAX)
            pos_all.append(V.reshape(-1, 3, 3)[keep].reshape(-1, 3)); id_all.append(bid.reshape(-1, 3)[keep].reshape(-1))
    pid += 4096
P = np.concatenate(pos_all).astype(np.float32); I = np.concatenate(id_all)
u, inv = np.unique(I, return_inverse=True)
ground = float(np.percentile(P[:, 1], 1)); P[:, 1] -= ground
out = os.path.join(D, '..', NAME + '.bin'); open(out, 'wb').write(P.tobytes() + inv.astype(np.uint32).tobytes())
json.dump({'tris': len(P) // 3, 'parts': int(len(u)), 'groundShift': ground, 'origin': ORIGIN, 'bearing': BEARING, 'tiles': len(files),
  'bbox': [P.min(0).tolist(), P.max(0).tolist()]}, open(os.path.join(D, '..', NAME + '.json'), 'w'), indent=1)
print(open(os.path.join(D, '..', NAME + '.json')).read(), os.path.getsize(out) / 1e6, 'MB')
