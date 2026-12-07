"""Mặt đường sắc nét cho lớp three.js: ghép ảnh mặt đường nhìn từ trên xuống từ chính các khung hình video.
Mỗi điểm trên mặt đường lấy màu từ 5 khung hình khác nhau (camera cách điểm đó 3,5–10 m), che vật chuyển động rồi lấy trung vị: xe và người đi qua bị loại,
bóng cây và vạch sơn (đứng yên) thì giữ. Chỗ nào 5 khung không nhất trí (có vật nhô khỏi mặt đất) thì đánh dấu "không phải mặt đường".
Ra: viewer/road_<k>.jpg (ảnh ghép, 2 cm/điểm ảnh), viewer/road_mask.png, viewer/road.json (trạm dọc tuyến, bề rộng lòng đường), seg/road_mask.npy cho filt.py."""
from camlib import project; import json, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d, median_filter
A = json.load(open('viewer/align.json')); C = A['cam']; F = A['frames']
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F]); RT = np.cross(FW, UP)
T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
import os; CAMH = float(os.environ.get('CAMH', A.get('cam_h', 1.45))); gy = gaussian_filter1d(np.interp(u, c, P[:, 1]) - CAMH, 24)             # cao độ mặt đường dọc tuyến: ngay dưới camera, làm mượt 6 m
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
RES = 0.04; L0, L1 = CFG.get('road_lat', [-6.0, 10.0]);   # dải ngang dựng mặt đường (m, trái âm), ca 02: -6…10
arcs = np.arange(0, c[-1], RES); lats = np.arange(L0, L1, RES); na, nl = len(arcs), len(lats)
cx = np.interp(arcs, u, Tp[:, 0]); cz = np.interp(arcs, u, Tp[:, 1]); nx = np.interp(arcs, u, nr[:, 0]); nz = np.interp(arcs, u, nr[:, 1]); cyy = np.interp(arcs, u, gy)
imgs = {}
IMG = os.environ.get('IMG', 'work/dataset_eq/images/' if os.path.isdir('work/dataset_eq/images') else 'work/dataset/images/')   # ảnh đã cân phơi sáng (03b)
HO = int(os.environ.get('HOLDOUT', 0)); USE_DIST = os.environ.get('DIST', '1') != '0'   # áp méo ống kính khi lấy màu (camlib)   # >0: không dùng khung i % HO == 0 (khung giữ lại để chấm điểm khách quan)
def avoid(fi): return np.where(fi % HO == 0, np.maximum(fi - 1, 0), fi) if HO else fi   # thay khung giữ lại bằng khung ngay trước (lùi 5 m: điểm cần lấy màu vẫn còn trong khung nhìn)
SHARP = float(os.environ.get('SHARP', 0))   # 0: trung vị (mặc định); >0: trộn có trọng số theo độ sắc^SHARP. Đã thử SHARP=2: ảnh sắc hơn 12% nhưng PSNR mặt đường giảm 0,8 dB (xem EXPERIMENTS)
def load(i):
    if i not in imgs:
        if len(imgs) > 40: imgs.pop(next(iter(imgs)))
        n = F[i]['name']; im = cv2.imread(IMG + n); mk = cv2.imread('work/dataset/masks/' + n[:-4] + '.png', 0)
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32); sh = cv2.GaussianBlur(cv2.Laplacian(g, cv2.CV_32F, ksize=3) ** 2, (0, 0), 2.5)   # độ sắc cục bộ
        imgs[i] = (im, cv2.erode(mk, np.ones((9, 9), np.uint8)), sh)
    return imgs[i]
K = 7; DOFF = [0, 3, 6, 9, 13, 17, 22]; out = np.zeros((nl, na, 3), np.uint8); mask = np.zeros((nl, na), np.uint8); CH = 1500
A_LIM = int(os.environ.get('ALIM', na)); madl = []
for a0 in range(0, min(na, A_LIM), CH):
    a1 = min(na, a0 + CH); w = a1 - a0; X = cx[a0:a1][None] + nx[a0:a1][None] * lats[:, None]; Z = cz[a0:a1][None] + nz[a0:a1][None] * lats[:, None]; Y = np.broadcast_to(cyy[a0:a1][None], X.shape)
    D0 = np.maximum(9.0, np.abs(lats)[:, None] / 0.9 + 4.0); samp = np.zeros((K, nl, w, 3), np.float32); val = np.zeros((K, nl, w), bool); shp = np.zeros((K, nl, w), np.float32)
    for k in range(K):
        fi = avoid(np.clip(np.searchsorted(c, arcs[a0:a1][None] - (D0 + DOFF[k])), 0, len(F) - 1)); fi = np.broadcast_to(fi, X.shape)
        for i in np.unique(fi):
            m = fi == i; im, mk, sh = load(int(i)); W3 = np.stack([X[m], Y[m], Z[m]], -1) - P[i]; z = W3 @ FW[i]; ok = z > 1.5; zz = np.maximum(z, 0.1)
            px, py, _ = project(C, W3, FW[i], RT[i], UP[i], USE_DIST); ok &= (px > 2) & (px < C['w'] - 3) & (py > 2) & (py < C['h'] - 3)
            x0 = np.clip(px, 0, C['w'] - 2).astype(int); y0 = np.clip(py, 0, C['h'] - 2).astype(int); ax = (np.clip(px, 0, C['w'] - 2) - x0)[:, None]; ay = (np.clip(py, 0, C['h'] - 2) - y0)[:, None]; I = im
            col = I[y0, x0] * (1 - ax) * (1 - ay) + I[y0, x0 + 1] * ax * (1 - ay) + I[y0 + 1, x0] * (1 - ax) * ay + I[y0 + 1, x0 + 1] * ax * ay; ok &= mk[y0, x0] > 127
            s = samp[k]; s[m] = col; v = val[k]; v[m] = ok; q = shp[k]; q[m] = sh[y0, x0]
    S = np.where(val[..., None], samp, np.nan); med = np.nanmedian(S, 0); lum = S @ np.array([0.11, 0.59, 0.3], np.float32); lm = np.nanmedian(lum, 0); mad = np.nanmedian(np.abs(lum - lm[None]), 0); cnt = val.sum(0)
    if SHARP > 0:   # trộn: bỏ mẫu lệch đồng thuận (xe, bóng di động), mẫu còn lại nặng theo độ sắc^SHARP
        cons = val & (np.abs(lum - lm[None]) <= 2.5 * mad[None] + 8); wgt = np.where(cons, (shp / (np.nanmax(np.where(cons, shp, 0), 0)[None] + 1e-3)) ** SHARP + 1e-3, 0)
        ws = wgt.sum(0); bl = (wgt[..., None] * np.nan_to_num(samp)).sum(0) / np.maximum(ws, 1e-6)[..., None]; med = np.where((ws > 0)[..., None], bl, med)
    out[:, a0:a1] = np.clip(np.nan_to_num(med), 0, 255).astype(np.uint8); mask[:, a0:a1] = ((cnt >= 3) & (mad < 16)).astype(np.uint8) * 255
    madl.append(np.nanmedian(np.where(cnt >= 3, mad, np.nan)[int((-2 - L0) / RES):int((5 - L0) / RES)]))
    print(a0, 'MAD lòng đường', round(float(madl[-1]), 1), 'đủ mẫu', round(float((cnt >= 3).mean()), 2), 'nhất trí', round(float(mask[:, a0:a1].mean() / 255), 2), flush=True)
if A_LIM < na: print('CAMH', CAMH, 'MAD tv', round(float(np.nanmedian(madl)), 2)); raise SystemExit
# làm sạch mặt nạ: bỏ đốm lẻ, lấp lỗ nhỏ
mk2 = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)); mk2 = cv2.morphologyEx(mk2, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8)); mk2 = cv2.morphologyEx(mk2, cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))
np.save('work/seg/road_mask.npy', mk2); np.save('work/seg/road_gy.npy', np.stack([u, gy]))
# lòng đường thông suốt quanh tim quỹ đạo: mỗi 1 m một trạm, tìm khoảng liên tục "là mặt đường" chứa vị trí camera
st = np.arange(0, c[-1], 1.0); lo = np.zeros(len(st)); hi = np.zeros(len(st)); i0 = int(-L0 / RES)
for k, s0 in enumerate(st):
    col = mk2[:, int(s0 / RES):int(s0 / RES) + 50].mean(1) > 127
    a = i0; b = i0
    while a > 0 and col[a - 1]: a -= 1
    while b < nl - 1 and col[b + 1]: b += 1
    lo[k] = lats[a]; hi[k] = lats[b]
lo = gaussian_filter1d(median_filter(lo, 9, mode='nearest'), 2); hi = gaussian_filter1d(median_filter(hi, 9, mode='nearest'), 2)
print('lòng đường thông suốt: trái', np.percentile(lo, [10, 50, 90]).round(1), 'phải', np.percentile(hi, [10, 50, 90]).round(1), 'rộng trung vị', np.median(hi - lo).round(1), 'm')
NT = int(np.ceil(na / 8000)); tw = int(np.ceil(na / NT))
for k in range(NT): cv2.imwrite(f'viewer/road_{k}.jpg', out[::-1, k * tw:(k + 1) * tw], [cv2.IMWRITE_JPEG_QUALITY, 80])
cv2.imwrite('viewer/road_mask.png', cv2.resize(mk2[::-1], (na // 8, nl // 4), interpolation=cv2.INTER_AREA))
si = np.searchsorted(u, st).clip(0, len(u) - 1)
json.dump(dict(res=RES, l0=L0, l1=L1, len=float(arcs[-1] + RES), tiles=NT, tile_m=tw * RES, camh=CAMH, st=st.tolist(), x=Tp[si, 0].round(3).tolist(), z=Tp[si, 1].round(3).tolist(), nx=nr[si, 0].round(4).tolist(), nz=nr[si, 1].round(4).tolist(),
               y=gy[si].round(3).tolist(), lo=lo.round(2).tolist(), hi=hi.round(2).tolist(), t=np.interp(st, c, np.arange(len(F)) / A.get('fps', 6)).round(3).tolist()), open('viewer/road.json', 'w'))
ov = out.copy(); ov[mk2 == 0] = ov[mk2 == 0] // 3; cv2.imwrite('work/seg/road_chk.jpg', np.vstack([out[::-1, 2000:5000], ov[::-1, 2000:5000]])[:, ::2][::1])
print(out.shape)
