"""Tìm chỗ hình đổi đột ngột trong chuỗi ảnh của tools/continuity.js.
Mỗi bước: sai khác trung bình giữa hai ảnh liền nhau (xám, 320×180) theo ô 8×8 của lưới; chuyển động đều cho sai khác đổi chậm theo thời gian, còn một vật hiện ra hay biến mất làm
một nhóm ô nhảy vọt so với trung vị của chính nó trong ±6 bước và so với cả hai bước kề. Điểm giật của một bước = tổng phần vượt (trên 3 lần trung vị + 2 mức xám) của các ô.
In: điểm giật trung bình, phân vị 95, số bước vượt ngưỡng, và danh sách bước nặng nhất kèm vùng ảnh; lưu ảnh ghép hai khung trước và sau của các bước ấy.
Dùng: python3 tools/continuity.py <tên> [tên khác …]"""
import sys, glob, os, json, numpy as np, cv2
from scipy.ndimage import median_filter
TH = 6.0; out = {}
for name in sys.argv[1:]:
    fs = sorted(glob.glob(f'work/cont/{name}/*.jpg')); g = [cv2.resize(cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2GRAY), (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32) for f in fs]
    d = np.array([np.abs(g[i] - g[i - 1]).reshape(18, 10, 32, 10).mean((1, 3)) for i in range(1, len(g))])   # (bước, 18, 32) ô 10×10 điểm ảnh
    med = median_filter(d, size=(13, 1, 1), mode='nearest'); nb = np.maximum(np.concatenate([d[:1], d[:-1]]), np.concatenate([d[1:], d[-1:]]))   # nb: sai khác lớn hơn của hai bước kề
    ex = np.clip(np.minimum(d - (3 * med + 2), d - (1.8 * nb + 3)), 0, None); sc = ex.sum((1, 2)); bad = np.where(sc > TH)[0]   # bước giật: vọt so với trung vị ±6 bước VÀ so với cả hai bước kề (xe vượt sát qua thì sai khác lớn nhưng đều, không tính)
    DT = float(os.environ.get('DT', 0) or 0); T0 = float(os.environ.get('T0', 0) or 0)
    if DT > 0:   # điểm giật theo từng giây của thời gian video (DT: bước giữa hai ảnh, T0: thời điểm ảnh đầu)
        sec = np.floor(T0 + DT * (np.arange(len(sc)) + 1)).astype(int); per = {int(k): round(float(sc[sec == k].mean()), 2) for k in np.unique(sec)}
        print('  theo giây:', ' '.join(f'{k}:{v}' for k, v in per.items()))
    else: per = {}
    out[name] = dict(per_sec=per, mean=round(float(sc.mean()), 3), p95=round(float(np.percentile(sc, 95)), 2), max=round(float(sc.max()), 1), n_bad=int(len(bad)), n=int(len(sc)))
    print(f'\n== {name} ==  {len(sc)} bước · điểm giật trung bình {sc.mean():.2f} · p95 {np.percentile(sc, 95):.1f} · lớn nhất {sc.max():.1f} · số bước vượt {TH:g}: {len(bad)}')
    top = np.argsort(-sc)[:12]; rows = []
    for i in sorted(top[sc[top] > TH]):
        yy, xx = np.nonzero(ex[i] > 0); a, b = cv2.imread(fs[i]), cv2.imread(fs[i + 1]); cw, ch = b.shape[1] / 32, b.shape[0] / 18   # cỡ ô theo đúng cỡ ảnh (trước đây cố định 20 điểm ảnh, chỉ đúng với ảnh 640×360)
        print(f'  bước {i + 1:4d} (ảnh {os.path.basename(fs[i + 1])}): điểm {sc[i]:6.1f} · vùng x {int(xx.min() * cw)}–{int((xx.max() + 1) * cw)}, y {int(yy.min() * ch)}–{int((yy.max() + 1) * ch)} (trên ảnh {b.shape[1]}×{b.shape[0]})')
        cv2.rectangle(b, (int(xx.min() * cw), int(yy.min() * ch)), (int((xx.max() + 1) * cw), int((yy.max() + 1) * ch)), (0, 0, 255), 2); cv2.putText(b, f'{i + 1}', (8, 24), 0, 0.8, (0, 255, 255), 2); rows.append(np.hstack([a, b]))
    if rows: cv2.imwrite(f'work/cont/{name}_top.jpg', np.vstack(rows[:8]))
old = json.load(open('work/cont/scores.json')) if os.path.exists('work/cont/scores.json') else {}; old.update(out); json.dump(old, open('work/cont/scores.json', 'w'), indent=1)   # cộng dồn, không ghi đè kết quả cũ
