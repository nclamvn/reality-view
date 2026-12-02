"""Toàn cảnh bầu trời ghép từ chính video, cho vòm trời của trang xem.

Trời ở xa vô cực nên màu của nó chỉ phụ thuộc hướng nhìn, không phụ thuộc vị trí xe. Với mỗi khung, lấy các điểm ảnh là trời (sáng và ít
bão hoà, hoặc sắc lam; ở nửa trên khung; ngoài mặt nạ), đổi thành hướng trong hệ mét (align.json, có méo ống kính), rồi cộng vào ảnh trải
phương vị × độ cao. Ảnh lấy từ bản đã cân phơi sáng (03b) nên các khung ghép không lệch sáng; trang xem nhân lại phơi sáng của khung đang phát.
Ngoài vùng video từng nhìn thấy, trang xem dùng trời vẽ bằng shader như trước (kênh alpha cho biết độ tin, mép làm mềm).

Ra: viewer/sky.png (RGBA, mọi khung), viewer/sky_<k>.png (theo đoạn thời gian), viewer/sky.json {az0, az1, el0, el1 (độ), w, h, seg: khung tâm từng đoạn}
Dùng: python3 pipeline/10b_sky.py [bước khung=2]"""
import json, os, sys, numpy as np, cv2
from scipy.ndimage import gaussian_filter

A = json.load(open('viewer/align.json')); C = A['cam']; F = A['frames']
IMG = 'work/dataset_eq/images/' if os.path.isdir('work/dataset_eq/images') else 'work/dataset/images/'
STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 2
RES = 0.1                      # độ mỗi điểm ảnh của toàn cảnh
EL0, EL1 = -2.0, float((json.load(open('case.json')) if os.path.exists('case.json') else {}).get('sky_el1', 50.0))   # dải độ cao lưu (dưới chân trời một chút để mép hoà vào sương); camera ngửa lên (ca 03, 24°) thì cần tới 85°
S = 0.5                        # xử lý ở nửa độ phân giải khung
HO = int(os.environ.get('HOLDOUT', 0)); SEG = int(os.environ.get('SKY_SEG', 36))   # SEG: số khung mỗi đoạn trời (36 = 6 s, ~180 m)   # >0: bỏ khung i % HO == 0 (khung giữ lại để chấm điểm)


def sky_mask(im):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    m = ((v > 175) & (s < 55)) | ((h > 92) & (h < 128) & (v > 150) & (s < 170))
    m[int(m.shape[0] * 0.55):] = False
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)          # giữ mảng trời chạm mép trên hoặc đủ lớn: loại mảng sáng lẻ trên thân xe, biển báo
    keep = np.zeros(n, bool); keep[1:] = (st[1:, cv2.CC_STAT_TOP] < 4) | (st[1:, cv2.CC_STAT_AREA] > m.size * 0.01)
    return cv2.erode(keep[lab].astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


def splat_pano(samples, weights, w, h):
    """samples: list (y, x, rgb) theo khung; weights: trọng số từng khung. Trả về màu và độ tin (alpha) trên lưới toàn cảnh."""
    acc = np.zeros((h, w, 3), np.float32); cnt = np.zeros((h, w), np.float32)
    for (y, x, c), wt in zip(samples, weights):
        if wt < 1e-3: continue
        np.add.at(acc, (y, x), c.astype(np.float32) * wt); np.add.at(cnt, (y, x), wt)
    sig = 3.0   # làm mịn có trọng số: lấp lỗ giữa các điểm ảnh rải
    cs = gaussian_filter(cnt, sig); col = np.stack([gaussian_filter(acc[..., k], sig) for k in range(3)], -1) / np.maximum(cs, 1e-6)[..., None]
    return col, gaussian_filter(np.clip(cs / 2.0, 0, 1), 6)   # độ tin: đủ mẫu thì 1, mép mềm


def main():
    w = int(round(360 / RES)); h = int(round((EL1 - EL0) / RES))
    Hh, Ww = int(C['h'] * S), int(C['w'] * S)
    v, u = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
    K = np.array([[C['fx'] * S, 0, C['cx'] * S], [0, C['fy'] * S, C['cy'] * S], [0, 0, 1]])
    pts = cv2.undistortPoints(np.stack([u.ravel(), v.ravel()], -1)[:, None], K, np.array(C.get('dist') or [0, 0, 0, 0], float))[:, 0]
    xn, yn = pts[:, 0].reshape(Hh, Ww), pts[:, 1].reshape(Hh, Ww)
    samples, fids = [], []
    for i in range(0, len(F), STEP):
        if HO and i % HO == 0: continue
        f = F[i]; im = cv2.resize(cv2.imread(IMG + f['name']), (Ww, Hh), interpolation=cv2.INTER_AREA)
        mk = cv2.resize(cv2.imread('work/dataset/masks/' + f['name'][:-4] + '.png', 0), (Ww, Hh), interpolation=cv2.INTER_NEAREST) > 127
        m = sky_mask(im) & mk
        if m.sum() < 50: continue
        fw, up = np.array(f['fwd']), np.array(f['up']); rt = np.cross(fw, up)
        d = fw[None] + rt[None] * xn[m][:, None] - up[None] * yn[m][:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True)
        az = np.degrees(np.arctan2(d[:, 0], -d[:, 2])); el = np.degrees(np.arcsin(np.clip(d[:, 1], -1, 1)))
        ok = (el > EL0) & (el < EL1)
        samples.append((((EL1 - el[ok]) / RES).astype(np.int32).clip(0, h - 1), ((az[ok] + 180) / RES).astype(np.int32) % w, im[m][ok])); fids.append(i)
    fids = np.array(fids)
    # toàn cảnh chung (mọi khung): nền khi xe ở bất cứ đâu
    col, alpha = splat_pano(samples, np.ones(len(fids)), w, h)
    cols = np.where(alpha.max(0) > 0.05)[0]; rows = np.where(alpha.max(1) > 0.05)[0]
    if not len(cols): raise SystemExit('không tìm được điểm ảnh trời nào')
    x0, x1 = max(0, cols.min() - 20), min(w, cols.max() + 20); y0, y1 = max(0, rows.min() - 20), min(h, rows.max() + 20)
    crop = lambda c, a: np.dstack([np.clip(c[y0:y1, x0:x1], 0, 255), a[y0:y1, x0:x1, None] * 255]).astype(np.uint8)
    cv2.imwrite('viewer/sky.png', crop(col, alpha), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    # toàn cảnh theo đoạn: mây ở cách vài km nên lệch thị sai rõ sau vài trăm mét; trộn mọi khung thì mây nhoè.
    # Mỗi đoạn chỉ lấy khung quanh tâm đoạn (trọng số Gauss theo thời gian); trang xem trộn hai đoạn gần nhất theo khung đang phát.
    segs = list(range(SEG // 2, len(F), SEG))
    for k, c0 in enumerate(segs):
        wt = np.exp(-0.5 * ((fids - c0) / (SEG / 3)) ** 2) * (np.abs(fids - c0) <= SEG)
        cs_, as_ = splat_pano(samples, wt, w, h)
        cv2.imwrite(f'viewer/sky_{k}.png', crop(cs_, as_), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    meta = dict(az0=round(-180 + x0 * RES, 3), az1=round(-180 + x1 * RES, 3), el0=round(EL1 - y1 * RES, 3), el1=round(EL1 - y0 * RES, 3), w=int(x1 - x0), h=int(y1 - y0), seg=segs)
    json.dump(meta, open('viewer/sky.json', 'w'))
    print(f'toàn cảnh trời: phương vị {meta["az0"]:.1f}…{meta["az1"]:.1f}°, độ cao {meta["el0"]:.1f}…{meta["el1"]:.1f}°, {meta["w"]}×{meta["h"]} điểm ảnh, '
          f'phủ {float((alpha > 0.5).mean()) * 100:.1f}% khung lưu; {len(segs)} đoạn, mỗi đoạn {SEG} khung')


if __name__ == '__main__':
    main()
