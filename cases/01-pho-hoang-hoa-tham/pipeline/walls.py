"""Dựng bù hai dãy mặt tiền bằng lưới three.js: từ đám mây điểm của chính video, tìm mặt phẳng mặt tiền dọc hai bên đường (mỗi 2 m một trạm),
dựng dải tường, rồi chiếu khung hình video lên làm chất liệu. Ra web/walls.json + web/wall_L.jpg, web/wall_R.jpg và ảnh soát."""
import os, json, numpy as np, cv2, pycolmap
from scipy.spatial import cKDTree
from scipy.ndimage import median_filter, gaussian_filter1d
A = json.load(open('web/align.json')); C = A['cam']; F = A['frames']; M = np.array(A['M'])
rec = pycolmap.Reconstruction('dataset/sparse'); X = np.array([p.xyz for p in rec.points3D.values()]) @ M[:3, :3].T + M[:3, 3]
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F]); RT = np.cross(FW, UP)
# tim quỹ đạo trên mặt đất, lấy mẫu mỗi 0,25 m
T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1)   # pháp tuyến bên phải (x, z)
d, ix = cKDTree(Tp).query(X[:, [0, 2]]); lat = ((X[:, [0, 2]] - Tp[ix]) * nr[ix]).sum(1); arc = u[ix]
ST = np.arange(0, c[-1] + 1e-6, 2.0); out = {}; HMAX = 20.0; RES = 0.06; K = 5; DOFF = [0, 1.5, 3.2, 5.5, 8.5]; DELTAS = [-0.6, 0.0, 0.6]; PUSH = float(os.environ.get('PUSH', 2.5)); OUT = os.environ.get('OUT', 'web/')
imgs = {}
def load(i):
    if i not in imgs:
        if len(imgs) > 60: imgs.pop(next(iter(imgs)))
        n = F[i]['name']; imgs[i] = (cv2.imread('dataset/images/' + n).astype(np.float32), cv2.erode(cv2.imread('dataset/masks/' + n[:-4] + '.png', 0), np.ones((9, 9), np.uint8)))
    return imgs[i]
for side, sg in (('R', 1), ('L', -1)):
    off = np.full(len(ST), np.nan); hgt = np.full(len(ST), np.nan)
    for k, s0 in enumerate(ST):
        m = (np.abs(arc - s0) < 4) & (lat * sg > 3.0) & (lat * sg < 22) & (X[:, 1] > 2.5) & (X[:, 1] < 15)
        if m.sum() < 25: continue
        h, e = np.histogram(lat[m] * sg, bins=np.arange(3, 22.5, 0.5)); h = gaussian_filter1d(h.astype(float), 1)
        # mặt tiền: đỉnh gần nhất đủ mạnh (ít nhất 60 % đỉnh cao nhất); tán cây phía trước thường loãng hơn
        pk = np.where(h >= 0.6 * h.max())[0][0]; off[k] = e[pk] + 0.25
        mm = m & (np.abs(lat * sg - off[k]) < 1.5); hgt[k] = np.percentile(X[mm, 1], 95) if mm.sum() > 8 else np.nan
    ok = ~np.isnan(off); print(side, 'trạm có đủ điểm', ok.sum(), '/', len(ST), 'khoảng lùi trung vị', np.nanmedian(off).round(1), 'm; cao trung vị', np.nanmedian(hgt).round(1), 'm')
    hraw = hgt.copy(); off = np.interp(ST, ST[ok], off[ok]); okh = ~np.isnan(hgt); hgt = np.interp(ST, ST[okh], hgt[okh])
    off = gaussian_filter1d(median_filter(off, 7, mode='nearest'), 1.5); hgt = np.clip(gaussian_filter1d(median_filter(hgt, 9, mode='nearest'), 2), 5, HMAX) + 1.0
    off = off + PUSH                                    # tường lùi sau mặt tiền PUSH m: chỉ làm nền lấp lỗ hổng, không thay phần cảnh dựng từ video
    ci = np.searchsorted(u, ST).clip(0, len(u) - 1); base = Tp[ci] + nr[ci] * (off * sg)[:, None]          # chân tường (x, z) tại từng trạm
    # nướng chất liệu: cột = dọc tường mỗi RES m, hàng = cao mỗi RES m. Mỗi điểm trên tường lấy màu từ K khung hình đứng ở K khoảng cách khác nhau rồi lấy trung vị:
    # thứ nằm đúng trên mặt tường (cửa, biển, ban công) thì các khung nhất trí; thứ chắn phía trước (cây, dây điện, xe) thì mỗi khung một khác và bị loại.
    # Độ lệch giữa các khung (MAD) cho biết điểm đó đáng tin tới đâu. Nướng ở ba vị trí mặt phẳng (lệch -0,6 / 0 / +0,6 m) để houses.py chọn theo từng căn.
    ws = np.r_[0, np.cumsum(np.linalg.norm(np.diff(base, axis=0), axis=1))]; ncol = int(ws[-1] / RES); nrow = int(HMAX / RES); sc = np.arange(ncol) * RES; ys = (np.arange(nrow) + 0.5) * RES
    sarc = np.interp(sc, ws, ST); so = np.interp(sc, ws, off); ci2 = np.searchsorted(u, sarc).clip(0, len(u) - 1); YS = np.broadcast_to(ys[:, None], (nrow, ncol))
    for dl in DELTAS:
        bx = Tp[ci2, 0] + nr[ci2, 0] * (so + dl) * sg; bz = Tp[ci2, 1] + nr[ci2, 1] * (so + dl) * sg; BX = np.broadcast_to(bx, (nrow, ncol)); BZ = np.broadcast_to(bz, (nrow, ncol)); od = (so + dl)[None, :]
        D0 = np.maximum(od * 1.1 + 1.5, (ys[:, None] - 1.3) / 0.42 + 1.0); samp = np.zeros((K, nrow, ncol, 3), np.float32); val = np.zeros((K, nrow, ncol), bool)
        for k in range(K):
            D = D0 + DOFF[k]; along = np.sqrt(np.maximum(D ** 2 - od ** 2, 1.0)); fi = np.clip(np.searchsorted(c, sarc[None, :] - along), 0, len(F) - 1)
            for i in np.unique(fi):
                m = fi == i; img, mk = load(int(i)); W3 = np.stack([BX[m], YS[m], BZ[m]], -1) - P[i]; z = W3 @ FW[i]; ok = z > 1.5; zz = np.maximum(z, 0.1)
                px = C['fx'] * (W3 @ RT[i]) / zz + C['cx']; py = -C['fy'] * (W3 @ UP[i]) / zz + C['cy']; ok &= (px > 2) & (px < C['w'] - 3) & (py > 2) & (py < C['h'] - 3)
                x0 = np.clip(px, 0, C['w'] - 2).astype(int); y0 = np.clip(py, 0, C['h'] - 2).astype(int); ax = (np.clip(px, 0, C['w'] - 2) - x0)[:, None]; ay = (np.clip(py, 0, C['h'] - 2) - y0)[:, None]
                col = img[y0, x0] * (1 - ax) * (1 - ay) + img[y0, x0 + 1] * ax * (1 - ay) + img[y0 + 1, x0] * (1 - ax) * ay + img[y0 + 1, x0 + 1] * ax * ay; ok &= mk[y0, x0] > 127
                sk = samp[k]; sk[m] = col; vk = val[k]; vk[m] = ok
        S = np.where(val[..., None], samp, np.nan)
        with np.errstate(all='ignore'):
            import warnings; warnings.simplefilter('ignore'); med = np.nanmedian(S, 0); lum = S @ np.array([0.11, 0.59, 0.3], np.float32); mad = np.nanmedian(np.abs(lum - np.nanmedian(lum, 0)[None]), 0)
        cnt = val.sum(0); first = np.argmax(val, 0); fb = np.take_along_axis(samp, first[None, ..., None], 0)[0]; med = np.where(np.isnan(med), fb, med); mad = np.where((cnt >= 3) & ~np.isnan(mad), mad, 60.0)
        np.save(f'{OUT}bake_{side}_{dl:+.1f}.npy', np.concatenate([med[::-1], mad[::-1, :, None]], -1).astype(np.float32))
        if dl == 0: tex = med[::-1].astype(np.uint8)
        print(side, 'lệch', dl, 'đủ 3 mẫu', round(float((cnt >= 3).mean()), 2), 'MAD trung vị dải 2–7 m', round(float(np.median(mad[int(2 / RES):int(7 / RES)])), 1), flush=True)
    cv2.imwrite(f'{OUT}wall_{side}.jpg', tex, [cv2.IMWRITE_JPEG_QUALITY, 84])
    out[side] = dict(x=base[:, 0].round(3).tolist(), z=base[:, 1].round(3).tolist(), h=hgt.round(2).tolist(), u=(ws / (ncol * RES)).round(5).tolist(), off=off.round(2).tolist(), hmax=HMAX, hraw=[None if np.isnan(v) else round(float(v), 2) for v in hraw])
    print(side, 'chất liệu', tex.shape)
out['st'] = ST.tolist(); json.dump(out, open(OUT + 'walls.json', 'w'))
