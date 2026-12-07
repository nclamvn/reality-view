"""Tìm tiêu cự và chiều cao camera từ hai thước đo có sẵn trong cảnh: bề rộng làn (ngang) và tốc độ (dọc). Chỉ dùng ảnh, không cần SfM.

Vì sao cần: xe chạy thẳng thì SfM không quan sát được tiêu cự (tools/focal_sweep.py: mọi tiêu cự 450–1400 đều khớp đủ khung, sai số gần như nhau),
và mặt đường nhẵn nên SfM gần như không có điểm 3D trên đường để đo chiều cao camera.
Hình học (camera gần song song mặt đường, (xv, yv) là điểm tụ của các vạch làn = hướng chạy):
    điểm mặt đường ở ảnh (x, y):   ngang X = h·(x − xv)/(y − yv)        dọc Z = f·h/(y − yv)
  • Ngang không phụ thuộc f: mỗi vạch làn là một đường thẳng qua điểm tụ với độ dốc m = X/h. Hai vạch liền nhau cách đúng một làn
    (xa lộ liên bang Mỹ: 12 ft = 3,66 m, case.json lane_w_m) → h = 3,66 / Δm.
  • Dọc tỉ lệ với f: vạch đứt trôi về phía camera đúng bằng quãng xe đi giữa hai khung (work/speed.json, từ tốc độ in trên màn hình).
    Đo độ trôi với tiêu cự thử f0 rồi f = f0 × (quãng thật) / (độ trôi đo).
Méo ống kính bỏ trước bằng một hệ số xuyên tâm theo điểm ảnh (K1_PX, lấy từ SfM thử; ảnh hưởng vài phần trăm).
Dùng: python3 tools/lane_calib.py [khung đầu=1] [khung cuối=120] [f0=800]"""
import sys, json, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
CFG = json.load(open('case.json')); LW = CFG.get('lane_w_m', 3.66); SP = json.load(open('work/speed.json')); S_M = np.array(SP['s_m'])
a = int(sys.argv[1]) if len(sys.argv) > 1 else 1; b = int(sys.argv[2]) if len(sys.argv) > 2 else 120; f0 = float(sys.argv[3]) if len(sys.argv) > 3 else 800.0
K1_PX = float(CFG.get('k1_px', -1.8e-7)); W, H = 1600, 900; K = np.array([[f0, 0, W / 2], [0, f0, H / 2], [0, 0, 1.0]]); dist = np.array([K1_PX * f0 * f0, 0, 0, 0])
mp = cv2.initUndistortRectifyMap(K, dist, None, K, (W, H), cv2.CV_32FC1)
def marks(i):
    im = cv2.remap(cv2.imread(f'work/dataset/images/f_{i:04d}.jpg'), *mp, cv2.INTER_LINEAR); m = cv2.remap(cv2.imread(f'work/dataset/masks/f_{i:04d}.png', 0), *mp, cv2.INTER_NEAREST)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32); w = (g - cv2.blur(g, (61, 61)) > 20) & (g > 115) & (cv2.erode(m, np.ones((9, 9), np.uint8)) > 127); w[:H // 2 + 60] = False; return w
# 1. điểm tụ: giao của các đoạn thẳng Hough trên vạch sơn, gộp nhiều khung (đường thẳng, camera cố định trên xe nên điểm tụ gần như đứng yên)
segs = []; MK = {}
for i in range(a, b + 1, 2):
    w = marks(i); MK[i] = w; L = cv2.HoughLinesP(w.astype(np.uint8) * 255, 1, np.pi / 360, 40, minLineLength=45, maxLineGap=12)
    if L is None: continue
    for x1, y1, x2, y2 in np.asarray(L).reshape(-1, 4):
        if abs(y2 - y1) > 18: segs.append((x1, y1, x2, y2))
segs = np.array(segs, float); A_ = np.stack([segs[:, 3] - segs[:, 1], segs[:, 0] - segs[:, 2]], 1); A_ /= np.linalg.norm(A_, axis=1, keepdims=True); c_ = (A_ * segs[:, :2]).sum(1)
vp = np.array([W / 2, H / 2 + 20.0]); 
for it in range(12):
    res = A_ @ vp - c_; ok = np.abs(res) < (40 if it < 4 else 6); vp = np.linalg.lstsq(A_[ok], c_[ok], rcond=None)[0]
xv, yv = vp; print(f'điểm tụ ({xv:.0f}, {yv:.0f}) từ {int(ok.sum())}/{len(segs)} đoạn vạch · camera ngửa {np.degrees(np.arctan((H / 2 - yv) / f0)):.1f}° (với f0)')
# 2. độ dốc các vạch → chiều cao camera
ms = []
for i, w in MK.items():
    ys, xs = np.where(w); k = ys - yv > 25; ms.append((xs[k] - xv) / (ys[k] - yv))
ms = np.concatenate(ms); hist, e = np.histogram(ms, bins=np.arange(-9, 9.001, 0.02)); hs = gaussian_filter1d(hist.astype(float), 2.5); c = (e[:-1] + e[1:]) / 2
pk = [j for j in range(6, len(hs) - 6) if hs[j] == hs[j - 6:j + 7].max() and hs[j] > 0.06 * hs.max()]; pm = np.array([c[j] for j in pk]); print('độ dốc các vạch:', pm.round(2).tolist(), '· độ lớn', [int(hs[j]) for j in pk])
d = np.diff(pm); d = d[(d > 1.5) & (d < 6)]; dm = float(np.median(d)); h = LW / dm; print(f'cách nhau {np.round(np.diff(pm), 2).tolist()} → Δm = {dm:.2f} → camera cao {h:.2f} m')
# 3. vạch đứt trôi dọc → tiêu cự
Zg = np.arange(6.0, 70.0, 0.1); best = None; DASH = CFG.get('dash_period_m', 12.19)   # vạch đứt chuẩn Mỹ: nét 10 ft, hở 30 ft
for mline in pm:
    sh = []; 
    def prof(i):
        w = MK[i]; yy = yv + f0 * h / Zg; xx = xv + mline * (yy - yv); p = np.zeros(len(Zg))
        for j, (x, y) in enumerate(zip(xx, yy)):
            hw = max(3, int(0.25 * (y - yv) / h)); x0, x1, y0 = int(x - hw), int(x + hw + 1), int(round(y))
            if 0 <= x0 and x1 < W and y0 < H: p[j] = w[y0, x0:x1].mean()
        return gaussian_filter1d(p, 3)
    P_ = {i: prof(i) for i in MK}
    for i in sorted(MK):
        j = i + 2
        if j not in MK: continue
        p0, p1 = P_[i], P_[j]; true = S_M[j - 1] - S_M[i - 1]
        if p0.std() < 0.05 or p1.std() < 0.05: continue
        lags = np.arange(max(3, int(0.3 * true / 0.1)), int(2.5 * true / 0.1)); cc = [np.corrcoef(p0[l:], p1[:len(p1) - l])[0, 1] for l in lags]; k = int(np.argmax(cc))
        if cc[k] > 0.6: sh.append((true, lags[k] * 0.1, cc[k]))
    pers = []
    for i in sorted(MK):   # kiểm chéo độc lập với tốc độ: chu kỳ vạch đứt đo được so với chuẩn
        q = P_[i] - P_[i].mean()
        if q.std() < 0.05: continue
        ac = np.correlate(q, q, 'full')[len(q) - 1:]; ac /= ac[0]; lo_, hi_ = int(0.3 * DASH / 0.1), int(2.5 * DASH / 0.1); k = lo_ + int(np.argmax(ac[lo_:hi_]))
        if ac[k] > 0.35: pers.append(k * 0.1)
    if len(pers) >= 8: print(f'  vạch m={mline:+.2f}: chu kỳ vạch đứt đo {np.median(pers):.1f} m (chuẩn {DASH}) → f = {f0 * DASH / np.median(pers):.0f} ({len(pers)} khung)')
    if len(sh) >= 8:
        sh = np.array(sh); ratio = sh[:, 0] / sh[:, 1]; var = float(P_[sorted(MK)[len(MK) // 2]].std()); print(f'  vạch m={mline:+.2f}: {len(sh)} cặp khung, f = {f0 * np.median(ratio):.0f} (p25–p75 {f0 * np.percentile(ratio, 25):.0f}–{f0 * np.percentile(ratio, 75):.0f})')
        if best is None or len(sh) > best[0]: best = (len(sh), f0 * float(np.median(ratio)), mline)
if best: print(f'KẾT QUẢ: tiêu cự {best[1]:.0f} điểm ảnh (vạch m={best[2]:+.2f}, {best[0]} cặp) · camera cao {h:.2f} m · k1 = {K1_PX * best[1] ** 2:.4f} cho mô hình RADIAL')
