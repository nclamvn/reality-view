"""Mép thật của mặt đường cao tốc và làm sạch ảnh ghép mặt nhựa:
(1) mép phải nhựa đường/cỏ: mỗi 2 m dọc tuyến, chỗ đầu tiên ngoài +6,5 m mà tỉ lệ điểm ảnh màu cỏ vượt 35 %; (2) chân dải phân cách bê tông (mép trái) đo trên đám mây điểm;
(3) mọi điểm ảnh màu cỏ lọt vào trong lòng đường (do lấy mẫu từ khung xa) bị thay bằng màu nhựa lân cận cùng dải ngang, rồi mới làm mượt dọc tuyến; (4) vẽ lại vạch đứt sắc nét (road3)."""
import cv2, numpy as np, json, pycolmap, os
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
ML = CFG.get('median_lat', -6.3); BW0, BW1 = ML - 1.5, ML + 1.1   # cửa sổ tìm chân dải phân cách quanh vị trí trong case.json (ca 02: -7,8…-5,2)
GF = CFG.get('grass_from', 6.5)   # mép phải: tìm cỏ từ đây ra; case.json grass_edge=false thì lấy mép lòng đường của bước 06 (tường chống ồn, không có cỏ)
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.spatial import cKDTree
J = json.load(open('work/seg/road_backup.json')); RES, L0, NT = J['res'], J['l0'], J['tiles']
im = np.hstack([cv2.imread(f'work/seg/road_raw_{k}.jpg') for k in range(NT)])[::-1].astype(np.float32); nl, na, _ = im.shape; lats = L0 + np.arange(nl) * RES
b, g, r = im[..., 0], im[..., 1], im[..., 2]; green = (g > r * 1.06) & (g > b * 0.93) & (g > 55) & (g - np.maximum(r, b) > 10) & (im.mean(2) < 150)   # cỏ: xanh lục rõ, không quá sáng (vạch sơn trắng hơi ám xanh không bị tính)
st = np.array(J['st']); hi = np.zeros(len(st))
for k, s0 in enumerate(st):
    c0 = int(max(0, s0 - 3) / RES); c1 = int(min(na - 1, s0 + 3) / RES) + 1; f = gaussian_filter1d(green[:, c0:c1].mean(1), 3); i0 = int((GF - L0) / RES)
    w = np.where(f[i0:] > 0.35)[0]; hi[k] = lats[i0 + w[0]] if len(w) else lats[-1]
hi = gaussian_filter1d(median_filter(hi, 15, mode='nearest'), 4)
if not CFG.get('grass_edge', True): hi = np.array(J['hi'], float)
# chân dải phân cách từ đám mây điểm
A = json.load(open('viewer/align.json')); M = np.array(A['M']); F = A['frames']; rec = pycolmap.Reconstruction('work/dataset/sparse'); X = np.array([p.xyz for p in rec.points3D.values()]) @ M[:3, :3].T + M[:3, 3]
P = np.array([f['p'] for f in F]); T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1); gy = gaussian_filter1d(np.interp(u, c, P[:, 1]) - A.get('cam_h', 1.45), 24)
_, ix = cKDTree(Tp).query(X[:, [0, 2]]); lat = ((X[:, [0, 2]] - Tp[ix]) * nr[ix]).sum(1); hh = X[:, 1] - gy[ix]; arc = u[ix]
bm = (lat > BW0) & (lat < BW1) & (hh > 0.12) & (hh < 1.0); lo = np.full(len(st), np.nan); top = np.full(len(st), np.nan)
for k, s0 in enumerate(st):
    m = bm & (np.abs(arc - s0) < 10)
    if m.sum() >= 12: lo[k] = np.percentile(lat[m], 85); top[k] = np.percentile(hh[(np.abs(arc - s0) < 10) & (lat > BW0) & (lat < BW1) & (hh > 0.1) & (hh < 1.6)], 95)
ok = ~np.isnan(lo); print('trạm đo được dải phân cách', ok.sum(), '/', len(st), '| chân dải trung vị', np.nanmedian(lo).round(2), 'm | cao trung vị', np.nanmedian(top).round(2), 'm')
lo = gaussian_filter1d(median_filter(np.interp(st, st[ok], lo[ok]), 21, mode='nearest'), 6); top = float(np.clip(np.nanmedian(top), 0.85, 1.15))
if CFG.get('grass_left'):   # mép trái cũng có thể là cỏ (ca 03: đoạn cầu cạn, xe chạy làn trái, không có dải bê tông): quét từ -1 m ra trái, chỗ đầu tiên cỏ > 35 %
    gl = np.full(len(st), -1e9); i1 = int((-1.0 - L0) / RES)
    for k, s0 in enumerate(st):
        c0 = int(max(0, s0 - 3) / RES); c1 = int(min(na - 1, s0 + 3) / RES) + 1; f = gaussian_filter1d(green[:, c0:c1].mean(1), 3)
        w = np.where(f[:i1][::-1] > 0.35)[0]
        if len(w): gl[k] = lats[i1 - 1 - w[0]] + 0.15
    gl = gaussian_filter1d(median_filter(gl, 15, mode='nearest'), 4); print('mép trái là cỏ ở', int((gl > lo).sum()), '/', len(st), 'trạm'); lo = np.maximum(lo, gl)
print('mép phải nhựa đường trung vị', np.median(hi).round(2), 'p10-90', np.percentile(hi, [10, 90]).round(2))
# thay điểm màu cỏ trong lòng đường bằng màu nhựa: nội suy theo chuẩn hoá (chỉ lấy điểm không phải cỏ), làm mượt dọc tuyến
HI = np.interp(np.arange(na) * RES, st, hi); LO = np.interp(np.arange(na) * RES, st, lo); inroad = (lats[:, None] < HI[None] - 0.15) & (lats[:, None] > LO[None] + 0.05)
bad = green & inroad; wgt = (~bad).astype(np.float32); num = gaussian_filter1d(im * wgt[..., None], 40, axis=1); den = gaussian_filter1d(wgt, 40, axis=1)[..., None]
fill = num / np.maximum(den, 1e-3); few = den[..., 0] < 0.15
num2 = gaussian_filter1d(im * wgt[..., None], 12, axis=0); den2 = gaussian_filter1d(wgt, 12, axis=0)[..., None]; fill = np.where(few[..., None], num2 / np.maximum(den2, 1e-3), fill)   # chỗ dọc tuyến toàn cỏ: lấy theo chiều ngang
im2 = np.where(bad[..., None], fill, im); print('điểm ảnh cỏ lọt vào lòng đường đã thay', int(bad.sum()), f'({bad.mean() * 100:.2f} % ảnh)')
# ngoài mép nhựa: phủ màu cỏ trung vị (lớp cỏ dựng bù sẽ thay), để mép đường sắc gọn
tw = int(np.ceil(na / NT))
for k in range(NT): cv2.imwrite(f'viewer/road_{k}.jpg', np.clip(im2[:, k * tw:(k + 1) * tw], 0, 255).astype(np.uint8)[::-1], [cv2.IMWRITE_JPEG_QUALITY, 90])
J['lo'] = lo.round(3).tolist(); J['hi'] = hi.round(3).tolist(); J['barrier_h'] = round(top, 2); json.dump(J, open('viewer/road.json', 'w'))
np.save('work/seg/road_band.npy', np.stack([st, lo, hi]))
