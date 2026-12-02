"""Khớp hình học mặt đường và dải phân cách với chính ảnh video (không giả định): tìm độ cao camera h so với mặt đường, vị trí ngang vạch đứt,
vị trí chân và chiều cao dải phân cách sao cho khi chiếu vào 24 khung hình, vạch đứt rơi đúng chỗ sáng và khối dải phân cách phủ đúng vùng bê tông (xám sáng, ít bão hoà)."""
import json, os, sys, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pipeline')); from camlib import distort
USE_DIST = os.environ.get('DIST', '1') != '0'   # DIST=0: chiếu pinhole như trước v22
from scipy.ndimage import gaussian_filter1d
A = json.load(open('viewer/align.json')); C = A['cam']; C['fy'] = float(os.environ.get('FY', C['fy']));   # FY: thử tiêu cự dọc khác (giả thuyết điểm ảnh không vuông)
F = A['frames']
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F]); RT = np.cross(FW, UP)
T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1); cy_path = gaussian_filter1d(np.interp(u, c, P[:, 1]), 24)
FR = list(range(30, 390, 15)); IM = {i: cv2.imread('work/dataset/images/' + F[i]['name']) for i in FR}; MK = {i: cv2.imread('work/dataset/masks/' + F[i]['name'][:-4] + '.png', 0) for i in FR}
HSV = {i: cv2.cvtColor(IM[i], cv2.COLOR_BGR2HSV).astype(np.float32) for i in FR}; LUM = {i: cv2.GaussianBlur(cv2.cvtColor(IM[i], cv2.COLOR_BGR2GRAY).astype(np.float32), (3, 3), 0) for i in FR}
def proj(i, a, lat, h_above, h):          # điểm trên mặt đường (quãng a, lệch lat), cao h_above trên mặt đường; mặt đường = quỹ đạo camera − h
    j = np.clip((np.asarray(a) / 0.25).astype(int), 0, len(u) - 1); X = np.stack([Tp[j, 0] + nr[j, 0] * lat, cy_path[j] - h + h_above, Tp[j, 1] + nr[j, 1] * lat], -1) - P[i]; z = X @ FW[i]
    zz = np.maximum(z, 0.1); xd, yd = distort((X @ RT[i]) / zz, -(X @ UP[i]) / zz, C.get('dist') if USE_DIST else None)
    return C['fx'] * xd + C['cx'], C['fy'] * yd + C['cy'], z
def sample(img, x, y): ok = (x > 1) & (x < C['w'] - 2) & (y > 1) & (y < C['h'] - 2); xi = np.clip(x, 0, C['w'] - 1).astype(int); yi = np.clip(y, 0, C['h'] - 1).astype(int); return img[yi, xi], ok
# 1) vạch đứt và độ cao camera: điểm số = độ sáng dọc vạch (gần, 5–18 m) trừ độ sáng hai bên 0,5 m
best = (-1e9,)
for h in np.arange(float(os.environ.get('HMIN', 0.5)), 2.0, 0.05):
    for Ld in np.arange(-3.0, -0.8, 0.05):
        sc = 0; n = 0
        for i in FR:
            a = c[i] + np.arange(5, 18, 0.1); x, y, z = proj(i, a, Ld, 0, h); v, ok = sample(LUM[i], x, y); m_, _ = sample(MK[i], x, y); ok &= m_ > 127
            x2, y2, _ = proj(i, a, Ld - 0.5, 0, h); x3, y3, _ = proj(i, a, Ld + 0.5, 0, h); v2, _ = sample(LUM[i], x2, y2); v3, _ = sample(LUM[i], x3, y3)
            if ok.sum() > 20: sc += np.percentile((v - (v2 + v3) / 2)[ok], 80); n += 1
        if n and sc / n > best[0]: best = (sc / n, h, Ld)
_, H0, LD = best; print('độ cao camera trên mặt đường', round(H0, 2), 'm | vạch đứt lệch', round(LD, 2), 'm | điểm', round(best[0], 1))
# vạch liền hai mép: tìm đỉnh sáng ở bên trái và bên phải với cùng h
for side, rng in (('trái', np.arange(-8, -2.5, 0.05)), ('phải', np.arange(0.5, 8, 0.05))):
    sc_best = (-1e9, 0)
    for L in rng:
        sc = []
        for i in FR:
            a = c[i] + np.arange(5, 18, 0.1); x, y, z = proj(i, a, L, 0, H0); v, ok = sample(LUM[i], x, y); m_, _ = sample(MK[i], x, y); ok &= m_ > 127
            x2, y2, _ = proj(i, a, L - 0.4, 0, H0); x3, y3, _ = proj(i, a, L + 0.4, 0, H0); v2, _ = sample(LUM[i], x2, y2); v3, _ = sample(LUM[i], x3, y3)
            if ok.sum() > 20: sc.append(np.median((v - (v2 + v3) / 2)[ok]))
        if sc and np.mean(sc) > sc_best[0]: sc_best = (np.mean(sc), L)
    print('vạch liền', side, round(sc_best[1], 2), 'm | điểm', round(sc_best[0], 1))
# 2) dải phân cách: chân (lệch ngang) và chiều cao. Điểm số: pixel trong khối là bê tông (độ bão hoà thấp, sáng vừa), pixel ngay trên đỉnh không phải bê tông
def concrete(i, x, y): v, ok = sample(HSV[i], x, y); return ((v[..., 1] < 60) & (v[..., 2] > 90)).astype(np.float32), ok
best = (-1e9,)
for Lb in np.arange(-8.0, -4.0, 0.1):
    for Hb in np.arange(0.6, 1.8, 0.05):
        sc = []
        for i in FR:
            a = c[i] + np.arange(8, 40, 0.5)
            ins = []; outs = []
            for hb in np.linspace(0.15, Hb - 0.08, 5): x, y, _ = proj(i, a, Lb - 0.25 * hb / Hb, hb, H0); q, ok = concrete(i, x, y); ins.append(q[ok])
            for hb in (Hb + 0.12, Hb + 0.3): x, y, _ = proj(i, a, Lb - 0.3, hb, H0); q, ok = concrete(i, x, y); outs.append(q[ok])
            I_ = np.concatenate(ins); O_ = np.concatenate(outs)
            if len(I_) > 30 and len(O_) > 10: sc.append(I_.mean() - O_.mean())
        if sc and np.mean(sc) > best[0]: best = (np.mean(sc), Lb, Hb)
print('dải phân cách: chân lệch', round(best[1], 2), 'm | cao', round(best[2], 2), 'm | điểm', round(best[0], 3))
json.dump(dict(camh=round(float(H0), 3), dash=round(float(LD), 3), barrier_lat=round(float(best[1]), 3), barrier_h=round(float(best[2]), 3)), open(os.environ.get('OUT', 'work/seg/geo_fit.json'), 'w'))
