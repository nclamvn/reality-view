"""Khớp có neo: tỉ lệ lấy từ kích thước người và ô tô đo trong cảnh (s = 0,95), vị trí dọc đường neo vào ngã ba Phố Vĩnh Phúc.
Ra osm/georef.json (ma trận G: hệ cảnh mét (x, y lên, z) → hệ bản đồ (đông, cao, bắc→-z)) và ảnh soát osm/top.png."""
import json, numpy as np, cv2, pycolmap
A = json.load(open('web/align.json')); L = json.load(open('osm/local.json')); R = {r['id']: r for r in L['roads']}; S = 0.95
road = np.array(R['175975104']['pts'] + R['1264085501']['pts'][1:]); T = np.array([[f['p'][0], -f['p'][2]] for f in A['frames']]) * S
c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(road, axis=0), axis=1))]; uu = np.arange(0, c[-1], 1.0); Rd = np.stack([np.interp(uu, c, road[:, k]) for k in (0, 1)], 1); jx = 579
ct = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; n = int(ct[-1]); Ts = np.stack([np.interp(np.arange(n), ct, T[:, k]) for k in (0, 1)], 1); best = None
for k0 in range(186, 216):
    u = int(round(jx - ct[k0])); Q = Rd[u:u + n]; a = Ts - Ts.mean(0); b = Q - Q.mean(0); U, _, Vt = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(Vt.T @ U.T)); Rm = Vt.T @ np.diag([1, d]) @ U.T
    e = np.sqrt(((a @ Rm.T - b) ** 2).sum(1).mean())
    if best is None or e < best[0]: best = (e, k0, u, Rm, Q.mean(0) - Rm @ Ts.mean(0))
e, k0, u, Rm, t = best; print(f'neo khung {k0} vào ngã ba; lệch RMS so với tim đường {e:.2f} m; đoạn đường {u}–{u + n} m; dài {n} m')
M = np.array(A['M']); rec = pycolmap.Reconstruction('dataset/sparse'); X = np.array([p.xyz for p in rec.points3D.values()]); Xm = (X @ M[:3, :3].T + M[:3, 3]) * S
E = np.stack([Xm[:, 0], -Xm[:, 2]], 1) @ Rm.T + t; Te = T @ Rm.T + t
json.dump(dict(s=S, R=Rm.tolist(), t=t.tolist(), rms=float(e), anchor_frame=int(k0), lat0=L['lat0'], lon0=L['lon0']), open('osm/georef.json', 'w'))
np.save('osm/pts_enu.npy', np.c_[E, Xm[:, 1]].astype(np.float32))
# ảnh soát nhìn từ trên: 4 px/m
lo = Te.min(0) - 60; hi = Te.max(0) + 60; k = 4; W, H = ((hi - lo) * k).astype(int); im = np.full((H, W, 3), 255, np.uint8); px = lambda p: np.round((np.asarray(p) - lo) * k * [1, -1] + [0, H]).astype(np.int32)
near = 0
for b in L['blds']:
    p = np.array(b['pts'])
    if (p.min(0) > hi).any() or (p.max(0) < lo).any(): continue
    cv2.fillPoly(im, [px(p)], (225, 225, 225)); cv2.polylines(im, [px(p)], True, (150, 150, 150), 1); near += 1
for r in L['roads']: cv2.polylines(im, [px(r['pts'])], False, (200, 170, 120), 2)
for q in px(E[(Xm[:, 1] > 1) & (Xm[:, 1] < 25)]):
    if 0 <= q[0] < W and 0 <= q[1] < H: im[q[1], q[0]] = (40, 140, 40)
cv2.polylines(im, [px(Te)], False, (0, 0, 255), 2); cv2.circle(im, tuple(px([137, 322])), 8, (255, 0, 0), 2); cv2.imwrite('osm/top.png', im); print('chân nhà trong khung', near, im.shape)
