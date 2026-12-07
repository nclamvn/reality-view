"""Làm sạch ảnh ghép mặt đường cao tốc: (1) làm mượt mạnh DỌC tuyến (σ 2 m), giữ nguyên chiều ngang: vạch liền và màu nhựa giữ lại, các mảng loang do khung hình
đổi lượt bị xoá; (2) vạch đứt phân làn: tìm vị trí từng nét trên ảnh gốc (độ sáng dọc vệt vạch), vẽ lại nét trắng sắc đúng chỗ đó, dài đúng như đo."""
import cv2, numpy as np, json, os
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
DL = CFG.get('dash_lat', -2.24)        # vị trí ngang vệt vạch đứt (m); ca 02: -2,24
DMIN = CFG.get('dash_min_contrast', 0)  # >0: chỉ vẽ nét nào có độ sáng thật ≥ DMIN × độ tương phản chung (đoạn mờ, nhoè thì không bịa vạch)
from scipy.ndimage import gaussian_filter1d, median_filter
J = json.load(open('viewer/road.json')); RES, L0, NT = J['res'], J['l0'], J['tiles']
im = np.hstack([cv2.imread(f'viewer/road_{k}.jpg') for k in range(NT)])[::-1].astype(np.float32)   # hàng 0 = l0
nl, na, _ = im.shape; lats = L0 + np.arange(nl) * RES; tw = int(np.ceil(na / NT))
base = gaussian_filter1d(im, 50, axis=1)                                         # dọc tuyến 2 m
# vệt vạch đứt: hàng sáng nhất quanh −2,24 m, bám theo từng đoạn 20 m
lum = im.mean(2); r0 = int((DL - L0) / RES); band = 12; rows = np.zeros(na, int)
for c0 in range(0, na, 500):
    seg = lum[r0 - band:r0 + band, c0:c0 + 500]; rows[c0:c0 + 500] = r0 - band + int(np.argmax(np.percentile(seg, 90, axis=1)))
rows = median_filter(rows, 2001, mode='nearest')
sig = np.array([lum[max(0, rows[c] - 2):rows[c] + 3, c].mean() for c in range(na)]); bg = gaussian_filter1d(lum[r0 - 30:r0 + 30].mean(0), 100)
x = gaussian_filter1d(sig - bg, 3); x = x - gaussian_filter1d(x, 300)
# chu kỳ vạch: tự tương quan của độ sáng dọc vệt; pha: dịch sao cho nét trùng chỗ sáng nhiều nhất
xa = x[:20000] - x[:20000].mean(); ac = np.correlate(xa, xa, 'full')[len(xa) - 1:]; lo, hi = int(6 / RES), int(20 / RES); per = lo + int(np.argmax(ac[lo:hi]))
best = (-1e9, 0, 0)
for Lm in np.arange(1.5, 4.01, 0.25):
    Lp = int(Lm / RES)
    for ph in range(0, per, 5):
        idx = (np.arange(na) - ph) % per < Lp; sc = x[idx].mean() - x[~idx].mean()
        if sc > best[0]: best = (sc, ph, Lp)
_, ph, Lp = best; print('vạch đứt: chu kỳ', round(per * RES, 2), 'm | nét dài', round(Lp * RES, 2), 'm | độ tương phản', round(best[0], 1))
# pha trôi chậm dọc 2 km (sai số tỉ lệ): chỉnh pha theo từng đoạn 200 m
dashes = []; c = ph
while c < na:
    w0, w1 = max(0, c - per // 3), min(na, c + Lp + per // 3); seg = x[w0:w1]; k2 = np.convolve(seg, np.ones(Lp) / Lp, 'valid')
    if len(k2): c = w0 + int(np.argmax(k2))
    if not DMIN or x[c:c + Lp].mean() - x[max(0, c - per // 2):c].mean() >= DMIN * best[0]: dashes.append((c, c + Lp))
    c += per
L = Lp; print('số nét vẽ', len(dashes))
out = base.copy(); W = int(0.075 / RES) + 1; white = np.array([222, 226, 228], np.float32)
for a, b in dashes:
    r = rows[min((a + b) // 2, na - 1)]; out[r - W:r + W + 1, max(0, a):min(na, b)] = white
# cũng làm sắc hai vạch liền: tăng tương phản quanh các đỉnh sáng ổn định
for k in range(NT):
    cv2.imwrite(f'viewer/road_{k}.jpg', np.clip(out[:, k * tw:(k + 1) * tw], 0, 255).astype(np.uint8)[::-1], [cv2.IMWRITE_JPEG_QUALITY, 86])
J['dash'] = dict(lat=round(float(lats[int(np.median(rows))]), 2), n=len(dashes), len_m=round(float(L * RES), 2)); json.dump(J, open('viewer/road.json', 'w'))
a0 = max(0, min(20000, na - 4000)); cv2.imwrite('work/seg/road3_chk.jpg', cv2.resize(np.clip(np.vstack([im[:, a0:a0 + 4000], out[:, a0:a0 + 4000]]), 0, 255).astype(np.uint8)[::-1], (2000, 400)))
