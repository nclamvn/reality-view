# nạp splat ra hệ đường: s (m dọc tuyến), lat (m, dương = phải), h (m trên mặt đất)
import json, numpy as np
from scipy.spatial import cKDTree
A = json.load(open('viewer/align.json')); M = np.array(A['M']); S = A['scale']; TS = A.get('train_scale', 1); CAMH = A['cam_h']
T = np.array([f['p'] for f in A['frames']]); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T[:, [0, 2]], axis=0), axis=1))]
R = json.load(open('viewer/road.json'))
def load(f):
    raw = open(f, 'rb').read(); he = raw.index(b'end_header\n') + 11; head = raw[:he].decode(); props = [l.split()[2] for l in head.splitlines() if l.startswith('property')]
    n = int([l for l in head.splitlines() if l.startswith('element vertex')][0].split()[2]); D = np.frombuffer(raw, np.float32, n * len(props), he).reshape(n, len(props)).copy(); ix = {p: i for i, p in enumerate(props)}
    return head, n, D, ix
def road_coords(P):
    st = np.array(R['st']); X = np.c_[R['x'], R['z']]; tr = cKDTree(X); d, i = tr.query(P[:, [0, 2]]); i = np.clip(i, 0, len(st) - 2)
    t = X[i + 1] - X[i]; t /= np.linalg.norm(t, axis=1, keepdims=True); v = P[:, [0, 2]] - X[i]; along = (v * t).sum(1); s = st[i] + along
    nrm = np.c_[-t[:, 1], t[:, 0]]; lat = (v * nrm).sum(1); gy = np.interp(s, st, R['y']); return s, lat, P[:, 1] - gy
def world(D, ix): return D[:, [ix['x'], ix['y'], ix['z']]] * TS @ M[:3, :3].T + M[:3, 3]
def attrs(D, ix):
    op = 1 / (1 + np.exp(-D[:, ix['opacity']])); sc = np.exp(D[:, [ix['scale_0'], ix['scale_1'], ix['scale_2']]]) * S * TS
    rgb = np.clip(D[:, [ix['f_dc_0'], ix['f_dc_1'], ix['f_dc_2']]] * 0.2820948 + 0.5, 0, 1); return op, sc, rgb
