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
SHX = CFG.get('mosaic_shadow'); DETS = {d['name']: d['det'] for d in json.load(open('work/seg/det_rtdetr.json'))} if SHX else {}   # [bề ngang bóng / bề ngang xe (dương: bóng bên trái), phần cao hộp tính từ đáy lên, phần thêm dưới đáy]
def load(i):
    if i not in imgs:
        if len(imgs) > 40: imgs.pop(next(iter(imgs)))
        n = F[i]['name']; im = cv2.imread(IMG + n); mk = cv2.imread('work/dataset/masks/' + n[:-4] + '.png', 0)
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32); sh = cv2.GaussianBlur(cv2.Laplacian(g, cv2.CV_32F, ksize=3) ** 2, (0, 0), 2.5)   # độ sắc cục bộ
        if SHX:   # bóng nắng của xe đang chạy đổ lên mặt đường (nắng thấp): che thêm một hộp bên cạnh mỗi xe, chỉ riêng cho việc lấy màu mặt đường
            for d in DETS.get(n, []):
                x0, y0, x1, y1 = d['b']; w, h = x1 - x0, y1 - y0
                if w < 24: continue
                h = min(h, w); w = min(w, SHX[3] / SHX[0])   # xe tải dài sát bên: hộp gần hết khung, giới hạn bề ngang phần che thêm (SHX[3] điểm ảnh)
                xa, xb = (x0 - SHX[0] * w, x0 + 0.2 * w) if SHX[0] > 0 else (x1 - 0.2 * w, x1 - SHX[0] * w); mk[max(0, int(y1 - SHX[1] * h)):max(0, int(y1 + SHX[2] * h)), max(0, int(xa)):max(0, int(xb))] = 0
        imgs[i] = (im, cv2.erode(mk, np.ones((9, 9), np.uint8)), sh)
    return imgs[i]
MD = CFG.get('mosaic_dist', [9.0, 0.9, 4.0])   # camera cách điểm lấy màu ít nhất MD[0] m và |lệch ngang| / MD[1] + MD[2] m (MD[1] ≈ tan nửa góc nhìn ngang còn dùng được; ống hẹp của ca 04: 18, 0.36, 3)
DOFF = CFG.get('mosaic_doff', [0, 3, 6, 9, 13, 17, 22]); K = len(DOFF); FK = CFG.get('mosaic_first_k', 0); FEA = CFG.get('mosaic_feather'); DESH = CFG.get('mosaic_deshadow', False); out = np.zeros((nl, na, 3), np.uint8); mask = np.zeros((nl, na), np.uint8); CH = 1500 * 7 // K; lumF = np.zeros((nl, na), np.float32)   # FK > 0: mỗi điểm chỉ dùng FK mẫu hợp lệ gần nhất trong K ứng viên (xe trước che lâu, ca 04)
A_LIM = int(os.environ.get('ALIM', na)); madl = []
for a0 in range(0, min(na, A_LIM), CH):
    a1 = min(na, a0 + CH); w = a1 - a0; X = cx[a0:a1][None] + nx[a0:a1][None] * lats[:, None]; Z = cz[a0:a1][None] + nz[a0:a1][None] * lats[:, None]; Y = np.broadcast_to(cyy[a0:a1][None], X.shape)
    D0 = np.maximum(MD[0], np.abs(lats)[:, None] / MD[1] + MD[2]); samp = np.zeros((K, nl, w, 3), np.float32); val = np.zeros((K, nl, w), bool); shp = np.zeros((K, nl, w), np.float32)
    fprev = None; dcam = np.zeros((K, nl, w), np.float32)
    for k in range(K):
        fi = avoid(np.clip(np.searchsorted(c, arcs[a0:a1][None] - (D0 + DOFF[k])), 0, len(F) - 1)); fi = np.broadcast_to(fi, X.shape); dcam[k] = arcs[a0:a1][None] - c[fi] - D0; dup_k = (fi == fprev) if fprev is not None else np.zeros(fi.shape, bool); fprev = fi
        for i in np.unique(fi):
            m = fi == i; im, mk, sh = load(int(i)); W3 = np.stack([X[m], Y[m], Z[m]], -1) - P[i]; z = W3 @ FW[i]; ok = z > 1.5; zz = np.maximum(z, 0.1)
            px, py, _ = project(C, W3, FW[i], RT[i], UP[i], USE_DIST); ok &= (px > 2) & (px < C['w'] - 3) & (py > 2) & (py < C['h'] - 3)
            x0 = np.clip(px, 0, C['w'] - 2).astype(int); y0 = np.clip(py, 0, C['h'] - 2).astype(int); ax = (np.clip(px, 0, C['w'] - 2) - x0)[:, None]; ay = (np.clip(py, 0, C['h'] - 2) - y0)[:, None]; I = im
            col = I[y0, x0] * (1 - ax) * (1 - ay) + I[y0, x0 + 1] * ax * (1 - ay) + I[y0 + 1, x0] * (1 - ax) * ay + I[y0 + 1, x0 + 1] * ax * ay; ok &= mk[y0, x0] > 127
            s = samp[k]; s[m] = col; v = val[k]; v[m] = ok; q = shp[k]; q[m] = sh[y0, x0]
        if FEA: val[k] &= ~dup_k   # trộn mềm: mỗi khung chỉ góp một lần
    if DESH:   # màu "không bóng": phân vị 70 theo từng kênh trên mọi ứng viên hợp lệ (bóng của xe chạy cùng chiều chỉ phủ một phần số mẫu; bóng đứng yên thì mẫu nào cũng có nên giữ nguyên)
        Sa = np.sort(np.where(val[..., None], samp, np.nan), 0); ca = val.sum(0); ix = np.clip(np.floor(0.7 * (ca - 1)).astype(int), 0, K - 1); ref = np.take_along_axis(Sa, ix[None, ..., None], 0)[0]; del Sa
    if FK:
        cs = np.cumsum(val, 0); far = val & (cs > FK); val &= cs <= FK
        if DESH: lf = np.where(far, samp @ np.array([0.11, 0.59, 0.3], np.float32), np.nan); lumF[:, a0:a1] = np.where(far.sum(0) >= 2, np.nanmedian(lf, 0), 0); del lf
    S = np.where(val[..., None], samp, np.nan); med = np.nanmedian(S, 0)
    if FEA:   # trộn mềm theo khoảng cách camera–điểm: trọng số cửa sổ Hann rộng FEA[0] m sau khoảng tối thiểu. Khi xe tiến, phần góp của từng khung đổi dần nên không còn ranh giới giữa các dải (răng cưa của bóng xe đang chạy thành vùng tối mềm). Vật chuyển động đã che nên không sinh bóng ma
        wg = np.where(val & (dcam > 0) & (dcam < FEA[0]), 0.5 - 0.5 * np.cos(2 * np.pi * dcam / FEA[0]), 0).astype(np.float32)   # cửa sổ Hann trên [0, FEA[0]] m tính từ khoảng tối thiểu: bằng 0 ở hai mép nên khung vào và ra khỏi cửa sổ không gây bậc; wsum = wg.sum(0); avg = (wg[..., None] * samp).sum(0) / np.maximum(wsum, 1e-6)[..., None]; med = np.where((wsum > 1e-4)[..., None], avg, med)
    lum = S @ np.array([0.11, 0.59, 0.3], np.float32); lum = S @ np.array([0.11, 0.59, 0.3], np.float32); lm = np.nanmedian(lum, 0); mad = np.nanmedian(np.abs(lum - lm[None]), 0); cnt = val.sum(0)
    if SHARP > 0:   # trộn: bỏ mẫu lệch đồng thuận (xe, bóng di động), mẫu còn lại nặng theo độ sắc^SHARP
        cons = val & (np.abs(lum - lm[None]) <= 2.5 * mad[None] + 8); wgt = np.where(cons, (shp / (np.nanmax(np.where(cons, shp, 0), 0)[None] + 1e-3)) ** SHARP + 1e-3, 0)
        ws = wgt.sum(0); bl = (wgt[..., None] * np.nan_to_num(samp)).sum(0) / np.maximum(ws, 1e-6)[..., None]; med = np.where((ws > 0)[..., None], bl, med)
    if DESH:   # chỗ nào màu không bóng sáng hơn hẳn mẫu gần (tần số thấp 0,3 m, quá 8–20 %) thì đó là bóng của xe đang chạy: lấy màu không bóng (mờ hơn vì từ khung xa hơn, nhựa đường ít chi tiết nên không thấy)
        ok2 = np.isfinite(med[..., 0]) & np.isfinite(ref[..., 0]); lw = np.array([0.11, 0.59, 0.3], np.float32); bl = lambda a: cv2.GaussianBlur(np.where(ok2, a, 0).astype(np.float32), (0, 0), 7.5)
        g = bl(ref @ lw) / np.maximum(bl(med @ lw), 1.0); wsh = np.where(ok2, np.clip((g - 1.08) / 0.12, 0, 1), 0)[..., None]; med = np.where(ok2[..., None], med * (1 - wsh) + np.nan_to_num(ref) * wsh, med)
    out[:, a0:a1] = np.clip(np.nan_to_num(med), 0, 255).astype(np.uint8); mask[:, a0:a1] = ((cnt >= 3) & (mad < 16)).astype(np.uint8) * 255
    madl.append(np.nanmedian(np.where(cnt >= 3, mad, np.nan)[int((-2 - L0) / RES):int((5 - L0) / RES)]))
    print(a0, 'MAD lòng đường', round(float(madl[-1]), 1), 'đủ mẫu', round(float((cnt >= 3).mean()), 2), 'nhất trí', round(float(mask[:, a0:a1].mean() / 255), 2), flush=True)
if A_LIM < na: print('CAMH', CAMH, 'MAD tv', round(float(np.nanmedian(madl)), 2)); raise SystemExit
if DESH and FK:   # răng cưa của bóng xe đang chạy (mỗi dải ~2 m lấy từ một thời điểm khác): ở chỗ mẫu gần và mẫu xa (lệch 1–2 s) khác độ sáng, làm phẳng độ sáng tần số thấp dọc tuyến (trung vị 4 m). Bóng đứng yên và vạch sơn không đổi
    L = out @ np.array([0.11, 0.59, 0.3], np.float32); seen = out.any(2); mark = L > cv2.blur(L, (1, 41)) * 1.0 + 18; okp = (seen & ~mark).astype(np.float32)
    lp = lambda a, w: cv2.resize(cv2.GaussianBlur(a * w, (0, 0), 8) / np.maximum(cv2.GaussianBlur(w, (0, 0), 8), 1e-3), None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    Ln = lp(L, okp); Lf = lp(lumF, (lumF > 0).astype(np.float32)); hasf = cv2.resize((lumF > 0).astype(np.float32), None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA) > 0.5
    dyn = cv2.GaussianBlur(np.where(hasf, np.abs(Ln - Lf) / np.maximum(Ln, 1), 0), (0, 0), 6); wgt = np.maximum(np.clip((dyn - 0.04) / 0.08, 0, 1), CFG.get('mosaic_decomb', 0))   # mosaic_decomb = 1: làm phẳng ở mọi nơi (bóng của xe chạy ngay trước luôn nằm đúng tầm lấy màu nên mẫu gần và xa không khác nhau); bóng cột mảnh đứng yên cũng mờ đi
    Ls = median_filter(Ln, size=(1, 25), mode='nearest'); g = 1 + wgt * (Ls / np.maximum(Ln, 1) - 1); g = cv2.resize(np.clip(g, 0.6, 1.7), (na, nl), interpolation=cv2.INTER_LINEAR)
    out = np.clip(out * g[..., None], 0, 255).astype(np.uint8); print('làm phẳng bóng động: %.1f%% diện tích' % (100 * (wgt > 0.5).mean())); del L, Ln, Lf, g
if CFG.get('mosaic_fill_m', 0):   # chỗ không khung nào thấy (xe trước che suốt, lớp phủ màn hình): lấy màu điểm gần nhất dọc tuyến trên cùng vệt ngang, trong tầm mosaic_fill_m
    LF = CFG.get('mosaic_fill_lat_m', 0)   # trước hết lấp theo chiều ngang: dải giữa làn mình bị lớp phủ màn hình và xe trước che (rộng ~2 m) nhưng hai bên nó thấy rõ, cùng một mặt nhựa → nội suy màu giữa hai mép thấy được gần nhất, trong tầm LF mét
    if LF:
        seen = out.any(2); ir = np.arange(nl)[:, None].repeat(na, 1); up_ = np.maximum.accumulate(np.where(seen, ir, -10 ** 9), 0); dn_ = np.minimum.accumulate(np.where(seen, ir, 10 ** 9)[::-1], 0)[::-1]
        okl = ~seen & (ir - up_ <= LF / RES) & (dn_ - ir <= LF / RES) & (dn_ - up_ <= LF / RES); rr = np.nonzero(okl); a_ = up_[rr]; b_ = dn_[rr]; w_ = ((rr[0] - a_) / np.maximum(b_ - a_, 1))[:, None]
        sm_ = cv2.blur(out, (1, 9)); out[rr] = np.clip(sm_[np.maximum(a_ - 4, 0), rr[1]] * (1 - w_) + sm_[np.minimum(b_ + 4, nl - 1), rr[1]] * w_, 0, 255).astype(np.uint8); mask[rr] = np.minimum(mask[a_, rr[1]], mask[b_, rr[1]]); print('lấp ngang', int(okl.sum()), 'điểm')
    seen = out.any(2); idx = np.arange(na)[None].repeat(nl, 0); fwd = np.maximum.accumulate(np.where(seen, idx, -10 ** 9), 1); bwd = np.minimum.accumulate(np.where(seen, idx, 10 ** 9)[:, ::-1], 1)[:, ::-1]
    src = np.where(idx - fwd <= bwd - idx, fwd, bwd); dist = np.abs(src - idx); okf = ~seen & (dist <= CFG['mosaic_fill_m'] / RES); rr = np.nonzero(okf); cp = out[rr[0], src[rr]].astype(np.float32); mask[rr] = mask[rr[0], src[rr]]
    # khoảng trống dài (xe tải che cả lề phải hơn 150 m): chép một cột duy nhất sẽ thành vệt màu sai kéo dài. Xa hơn 6 m thì dùng màu trung vị của chính vệt ngang đó trên cả tuyến (lề nhựa, vạch liền chạy tiếp; vạch đứt không vẽ tiếp), chuyển dần trong 6–12 m
    sub = out[:, ::5].astype(np.float32); good = seen[:, ::5] & (mask[:, ::5] > 0); med_r = np.nan_to_num(np.nanmedian(np.where(good[..., None], sub, np.nan), 1)); med_r = np.where(med_r.sum(1, keepdims=True) > 0, med_r, np.nanmedian(med_r[med_r.sum(1) > 0], 0)[None]).astype(np.float32)   # màu điển hình của từng vệt ngang trên cả tuyến, chỉ tính điểm các khung nhất trí
    mb = med_r[rr[0]]; wl = np.clip((dist[rr] * RES - 6) / 6, 0, 1)[:, None] * (mb.sum(1, keepdims=True) > 0); out[rr] = np.clip(cp * (1 - wl) + mb * wl, 0, 255).astype(np.uint8); print('lấp', int(okf.sum()), 'điểm không được thấy')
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
