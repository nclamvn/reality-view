"""Đo bìa rừng cao su hai bên cao tốc từ đám mây điểm COLMAP (đã căn về mét): mỗi 4 m dọc tuyến, mỗi bên, lấy các điểm cao 2,5–25 m trên mặt đường
trong dải ngang 3–45 m; bìa rừng = phân vị 8 % khoảng cách ngang (hàng cây ngoài cùng), chiều cao tán = phân vị 92 % độ cao. Trạm thiếu điểm để trống (null),
trang xem tự nội suy. Ra viewer/forest.json; rừng phía sau bìa do trang xem SINH RA theo quy luật trồng (không đo)."""
import json, numpy as np, pycolmap
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.spatial import cKDTree
A = json.load(open('viewer/align.json')); M = np.array(A['M']); F = A['frames']
rec = pycolmap.Reconstruction('work/dataset/sparse'); X = np.array([p.xyz for p in rec.points3D.values()]) @ M[:3, :3].T + M[:3, 3]
P = np.array([f['p'] for f in F]); T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]
u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
CAMH = A.get('cam_h', 1.45); gy = gaussian_filter1d(np.interp(u, c, P[:, 1]) - CAMH, 24)
d, ix = cKDTree(Tp).query(X[:, [0, 2]]); lat = ((X[:, [0, 2]] - Tp[ix]) * nr[ix]).sum(1); arc = u[ix]; hh = X[:, 1] - gy[ix]
ST = np.arange(0, c[-1], 4.0); si = np.searchsorted(u, ST).clip(0, len(u) - 1); out = dict(rows=10, st=ST.tolist())
tot = 0
for sd, sg in (('R', 1), ('L', -1)):
    e = np.full(len(ST), np.nan); h = np.full(len(ST), np.nan)
    for k, s0 in enumerate(ST):
        m = (np.abs(arc - s0) < 6) & (lat * sg > 3) & (lat * sg < 45) & (hh > 2.5) & (hh < 25)
        if m.sum() < 15: continue
        e[k] = np.percentile(lat[m] * sg, 8); h[k] = np.percentile(hh[m], 92)
    ok = ~np.isnan(e); print(sd, 'trạm đủ điểm', ok.sum(), '/', len(ST), '| bìa rừng trung vị', np.nanmedian(e).round(1), 'm, phân vị 10–90', np.nanpercentile(e, [10, 90]).round(1), '| tán cao trung vị', np.nanmedian(h).round(1), 'm')
    tot += ok.sum() * 4.0
    ef = np.interp(ST, ST[ok], e[ok]); hf = np.interp(ST, ST[ok], h[ok]); ef = gaussian_filter1d(median_filter(ef, 5, mode='nearest'), 1.5); hf = np.clip(gaussian_filter1d(median_filter(hf, 7, mode='nearest'), 2), 8, 22)
    out[sd] = dict(a=ST.round(2).tolist(), x=Tp[si, 0].round(3).tolist(), z=Tp[si, 1].round(3).tolist(), nx=nr[si, 0].round(4).tolist(), nz=nr[si, 1].round(4).tolist(), y=gy[si].round(3).tolist(), e=ef.round(2).tolist(), h=hf.round(2).tolist(), measured=ok.tolist())
out['edge_m'] = tot; json.dump(out, open('viewer/forest.json', 'w')); print('mét bìa rừng đo được (hai bên cộng lại)', tot)
