"""Download only the finest (leaf) building tiles of the Hong Kong LandsD 3D tileset inside a box around ORIGIN.
Needs HK_MAP_KEY (the data.map.gov.hk API key) and building_tileset.json (the root tileset) in the current folder.
Env: ORIGIN="lat,lon"  BEARING=deg-from-north the camera looks along  BOX="x0,x1,z0,z1" metres in the scene frame  OUT=leaves.json  COUNT=1 to only count.
Scene frame as in convert.py: x right of the road, -z = north along the road."""
import json, math, os, urllib.request, time, posixpath, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
K = os.environ['HK_MAP_KEY']; BASE = 'https://data.map.gov.hk/api/3d-data/3dsd/WGS84/building/'
ORIGIN = tuple(map(float, os.environ.get('ORIGIN', '22.31931,114.16943').split(','))); BEARING = float(os.environ.get('BEARING', -10.8))
X0, X1, Z0, Z1 = map(float, os.environ.get('BOX', '-230,230,-1900,-480').split(','))
OUT = os.environ.get('OUT', 'leaves_north.json'); COUNT = os.environ.get('COUNT')
t = json.load(open('building_tileset.json')); T = np.array(t['root']['transform']).reshape(4, 4).T
def ecef(lat, lon, h=0):
    a = 6378137.0; e2 = 6.69437999014e-3; la, lo = math.radians(lat), math.radians(lon); N = a / math.sqrt(1 - e2 * math.sin(la) ** 2)
    return np.array([(N + h) * math.cos(la) * math.cos(lo), (N + h) * math.cos(la) * math.sin(lo), (N * (1 - e2) + h) * math.sin(la)])
la, lo = map(math.radians, ORIGIN); O = ecef(*ORIGIN)
E = np.array([-math.sin(lo), math.cos(lo), 0]); Nn = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
b = math.radians(BEARING); F = math.sin(b) * E + math.cos(b) * Nn; Rt = math.cos(b) * E - math.sin(b) * Nn
def hit(box):
    c = (T @ np.append(box[:3], 1))[:3] - O; r = sum(np.linalg.norm(box[i:i + 3]) for i in (3, 6, 9)); x = c @ Rt; z = -(c @ F)
    return X0 - r < x < X1 + r and Z0 - r < z < Z1 + r
def get(path):
    if os.path.exists(path) and os.path.getsize(path) > 0: return
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    for i in range(5):
        try:
            with urllib.request.urlopen(BASE + path + '?key=' + K, timeout=60) as r: d = r.read()
            open(path, 'wb').write(d); return
        except Exception as e: time.sleep(1.5 * (i + 1))
    print('FAIL', path, flush=True)
leaves = []; seen = set()
def walk(node, base):
    if 'boundingVolume' in node and not hit(node['boundingVolume']['box']): return
    c = node.get('content', {}).get('uri'); kids = node.get('children', [])
    if c:
        path = posixpath.normpath(posixpath.join(base, c))
        if path.endswith('.json'):
            if path not in seen: seen.add(path); get(path); walk(json.load(open(path))['root'], posixpath.dirname(path))
        elif not kids: leaves.append(path)
    for k in kids: walk(k, base)
for ch in t['root']['children']: walk(ch, '')
print('leaf tiles', len(leaves), flush=True)
if COUNT: sys.exit()
with ThreadPoolExecutor(8) as ex: list(ex.map(get, leaves))
json.dump(leaves, open(OUT, 'w')); print('done', flush=True)
