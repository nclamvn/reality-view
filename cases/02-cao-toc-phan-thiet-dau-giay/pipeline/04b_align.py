"""Căn cảnh COLMAP về hệ mét cho cao tốc. Tỉ lệ mét KHÔNG giả định từ độ cao camera mà ĐO bằng cách khớp hồ sơ góc quay của quỹ đạo (hướng camera theo quãng đường)
với hình học tuyến đường cao tốc Phan Thiết – Dầu Giây trên OpenStreetMap: khớp tốt nhất 2000 m, bắt đầu 190 m sau trạm thu phí, sai số góc 0,77°.
Trục: y lên (trung bình hướng lên của camera), -z = hướng đi ban đầu, gốc dưới chân camera đầu (camera cao 1,45 m, giả định cho cao độ mặt đường)."""
import pycolmap, numpy as np, json
L_M, A0 = 2000.0, 190.0; CAM_H = 1.45
r = pycolmap.Reconstruction('work/dataset/sparse'); ims = sorted(r.images.values(), key=lambda i: i.name)
C = np.array([i.projection_center() for i in ims]); Rs = [i.cam_from_world().rotation.matrix() for i in ims]; P = np.array([p.xyz for p in r.points3D.values()])
n0 = np.mean([-R[1] for R in Rs], 0); n0 /= np.linalg.norm(n0)
# hướng lên = pháp tuyến mặt phẳng khớp qua các vị trí camera (quỹ đạo cong 26° nên mặt phẳng xác định rõ); KHÔNG lấy trục lên của camera vì camera chúc xuống vài độ
n = np.linalg.svd(C - C.mean(0))[2][2]; n = n if n @ n0 > 0 else -n; print('camera chúc xuống', round(float(np.degrees(np.arccos(np.clip(n @ n0, -1, 1)))), 1), 'độ so với pháp tuyến quỹ đạo')
Ph = C - np.outer(C @ n, n); s = L_M / np.linalg.norm(np.diff(Ph, axis=0), axis=1).sum()
f = C[20] - C[0]; f -= (f @ n) * n; f /= np.linalg.norm(f); x = np.cross(f, n); Rw = np.stack([x, n, -f])
o = C[0] - CAM_H / s * n
M = np.eye(4); M[:3, :3] = s * Rw; M[:3, 3] = -s * Rw @ o; T = lambda p: (np.c_[p, np.ones(len(p))] @ M.T)[:, :3]
cams = []
for i, R in zip(ims, Rs):
    Rc2w = Rw @ R.T; cams.append(dict(name=i.name, p=[round(float(v), 4) for v in T(np.array([i.projection_center()]))[0]], fwd=[round(float(v), 4) for v in Rc2w[:, 2]], up=[round(float(v), 4) for v in -Rc2w[:, 1]]))
cam = list(r.cameras.values())[0]
def cam_dict(c):   # tham số ống kính theo từng mô hình COLMAP → fx, fy, cx, cy và méo OPENCV (k1, k2, p1, p2)
    p = [float(v) for v in c.params]; m = c.model.name
    if m == 'OPENCV': fx, fy, cx, cy, d = p[0], p[1], p[2], p[3], p[4:8]
    elif m == 'PINHOLE': fx, fy, cx, cy, d = p[0], p[1], p[2], p[3], []
    elif m == 'SIMPLE_RADIAL': fx = fy = p[0]; cx, cy, d = p[1], p[2], [p[3], 0, 0, 0]
    elif m == 'RADIAL': fx = fy = p[0]; cx, cy, d = p[1], p[2], [p[3], p[4], 0, 0]
    elif m == 'SIMPLE_PINHOLE': fx = fy = p[0]; cx, cy, d = p[1], p[2], []
    else: raise SystemExit(f'chưa hỗ trợ mô hình camera {m}')
    return dict(w=c.width, h=c.height, fx=fx, fy=fy, cx=cx, cy=cy, model=m, dist=[round(v, 6) for v in d])
Cm = T(C); Pm = T(P)
# quy chiếu địa lý: khớp quỹ đạo (x, z) với tuyến OSM tại cùng quãng đường (phép quay + tịnh tiến 2D)
R2 = json.load(open('work/osm/route.json')); xy = np.array(R2['xy']); arc = np.array(R2['arc']); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Cm[:, [0, 2]], axis=0), axis=1))]
G = np.stack([np.interp(A0 + a, arc, xy[:, 0]), np.interp(A0 + a, arc, xy[:, 1])], 1); Lq = np.stack([Cm[:, 0], -Cm[:, 2]], 1)
mu1, mu2 = Lq.mean(0), G.mean(0); U, S, Vt = np.linalg.svd((Lq - mu1).T @ (G - mu2)); Rg = (U @ Vt).T; rms = np.sqrt(((Lq - mu1) @ Rg.T + mu2 - G) ** 2).sum(1).mean()
json.dump(dict(gia_dinh=f'tỉ lệ mét đo bằng khớp góc quay quỹ đạo với OpenStreetMap (quãng {L_M:.0f} m); cao độ mặt đường suy từ camera cao {CAM_H} m', M=[[round(float(v), 6) for v in row] for row in M], scale=float(s),
               cam=cam_dict(cam), frames=cams, points_k=round(len(P) / 1000),
               geo=dict(R=Rg.round(6).tolist(), mu_local=mu1.round(3).tolist(), mu_osm=mu2.round(3).tolist(), rms_m=round(float(rms), 2), osm_start_m=A0, lat0=10.839051, lon0=107.1480506),
               bbox=[[round(float(v), 2) for v in np.percentile(Pm, 2, 0)], [round(float(v), 2) for v in np.percentile(Pm, 98, 0)]], length_m=round(float(a[-1]), 1)), open('viewer/align.json', 'w'))
sp = np.linalg.norm(np.diff(Cm, axis=0), axis=1) * 6 * 3.6
print('tỉ lệ', round(s, 2), 'm/đv | quãng', round(a[-1]), 'm | tốc độ km/h tv', np.median(sp).round(0), 'p10-90', np.percentile(sp, [10, 90]).round(0), '| lệch quỹ đạo so với OSM RMS', round(float(rms), 1), 'm | camera y min/max', Cm[:, 1].min().round(1), Cm[:, 1].max().round(1))
