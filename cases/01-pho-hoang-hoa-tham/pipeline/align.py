"""Căn cảnh COLMAP về hệ mét: y lên, mặt đường y = 0, gốc ở vị trí camera đầu. Ra web/align.json (nguồn sự thật cho trang xem).
Tỉ lệ mét là GIẢ ĐỊNH: camera gắn cao CAM_H mét trên mặt đường (chưa có OpenStreetMap để khớp)."""
import pycolmap, numpy as np, json
CAM_H = 1.3
r = pycolmap.Reconstruction("dataset/sparse"); ims = sorted(r.images.values(), key=lambda i: i.name)
C = np.array([i.projection_center() for i in ims]); Rs = [i.cam_from_world().rotation.matrix() for i in ims]
P = np.array([p.xyz for p in r.points3D.values()])
down = np.mean([R[1] for R in Rs], 0); down /= np.linalg.norm(down)
# điểm mặt đường: nằm dưới camera gần nhất, lệch ngang ít; khớp mặt phẳng bằng RANSAC
from scipy.spatial import cKDTree
d, k = cKDTree(C).query(P); v = P - C[k]; h = v @ down; lat = np.linalg.norm(v - np.outer(h, down), axis=1)
step = np.median(np.linalg.norm(np.diff(C, axis=0), axis=1)); cand = P[(h > 0) & (lat < 60 * step)]
hh = h[(h > 0) & (lat < 60 * step)]; cand = cand[hh > np.percentile(hh, 55)]
rng = np.random.default_rng(0); best = (0, None)
for _ in range(2000):
    a, b, c = cand[rng.choice(len(cand), 3, replace=False)]; n = np.cross(b - a, c - a); ln = np.linalg.norm(n)
    if ln < 1e-9: continue
    n /= ln
    if abs(n @ down) < 0.9: continue
    inl = np.abs((cand - a) @ n) < 0.15 * step * 3
    if inl.sum() > best[0]: best = (inl.sum(), (n, a, inl))
n, a, inl = best[1]; Q = cand[inl]; c0 = Q.mean(0); n = np.linalg.svd(Q - c0)[2][2]
if n @ down > 0: n = -n            # n = hướng lên
hcam = (C - c0) @ n; s = CAM_H / np.median(hcam)
print("điểm mặt đường", len(Q), "/", len(cand), "| cao camera (đv COLMAP) tv", round(float(np.median(hcam)), 4), "độ lệch", round(float(hcam.std()), 4), "| tỉ lệ m/đv", round(float(s), 3), "| quãng đường", round(float(s * np.linalg.norm(np.diff(C, axis=0), axis=1).sum()), 1), "m")
# khung mới: y = n, -z = hướng đi ban đầu (chiếu lên mặt đường), x = phải
f = C[20] - C[0]; f -= (f @ n) * n; f /= np.linalg.norm(f); x = np.cross(f, n); Rw = np.stack([x, n, -f])     # hàng = trục mới
o = C[0] - ((C[0] - c0) @ n) * n                                                                              # chân camera đầu trên mặt đường
M = np.eye(4); M[:3, :3] = s * Rw; M[:3, 3] = -s * Rw @ o
T = lambda p: (np.c_[p, np.ones(len(p))] @ M.T)[:, :3]
Cm = T(C); cams = []
for i, R in zip(ims, Rs):
    Rc2w = Rw @ R.T                                           # trục camera (x phải, y xuống, z tới) trong khung mới
    cams.append(dict(name=i.name, p=[round(float(v), 4) for v in T(np.array([i.projection_center()]))[0]], fwd=[round(float(v), 4) for v in Rc2w[:, 2]], up=[round(float(v), 4) for v in -Rc2w[:, 1]]))
cam = list(r.cameras.values())[0]
Pm = T(P); road = T(Q)
json.dump(dict(gia_dinh=f"tỉ lệ mét suy từ giả định camera cao {CAM_H} m trên mặt đường", M=[[round(float(v), 6) for v in row] for row in M], scale=float(s),
               cam=dict(w=cam.width, h=cam.height, fx=cam.params[0], fy=cam.params[1], cx=cam.params[2], cy=cam.params[3]), frames=cams,
               bbox=[[round(float(v), 2) for v in np.percentile(Pm, 2, 0)], [round(float(v), 2) for v in np.percentile(Pm, 98, 0)]],
               road_rms_m=round(float(np.sqrt((road[:, 1] ** 2).mean())), 3), length_m=round(float(np.linalg.norm(np.diff(Cm, axis=0), axis=1).sum()), 1)), open("web/align.json", "w"))
print("bbox m", np.round(np.percentile(Pm, 2, 0), 1), np.round(np.percentile(Pm, 98, 0), 1), "| mặt đường lệch RMS", round(float(np.sqrt((road[:, 1] ** 2).mean())), 3), "m | camera y tv", round(float(np.median(Cm[:, 1])), 2))
