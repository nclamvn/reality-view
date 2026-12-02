"""Tờ kiểm tay xe thật: mỗi xe trong viewer/vehicles.json một hàng, ba ảnh cắt (đầu, giữa, cuối vết) từ chính khung video, khung đỏ là hộp nhận dạng.
Người duyệt nhìn tờ này để quyết xe nào là thật; xe giả ghi vào pipeline/vehicles_review.json ("bo": [mã xe]) để bước 15 loại.
Dùng: python3 tools/vehicle_sheet.py [ra=work/seg/vehicle_sheet] (mỗi tờ 12 xe)"""
import json, sys, os, cv2, numpy as np
OUT = sys.argv[1] if len(sys.argv) > 1 else 'work/seg/vehicle_sheet'
V = json.load(open('viewer/vehicles.json'))['tracks']; E = json.load(open('work/seg/vehicle_evidence.json'))
names = sorted(os.listdir('work/dataset/images')); CW, CH = 300, 170


def crop(i, b, s):
    im = cv2.imread('work/dataset/images/' + names[i]); x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; half = max(w, h * CW / CH, 60) * 1.6 / 2; hh = half * CH / CW
    X0, Y0 = int(max(0, cx - half)), int(max(0, cy - hh)); X1, Y1 = int(min(im.shape[1], cx + half)), int(min(im.shape[0], cy + hh))
    cv2.rectangle(im, (x0, y0), (x1, y1), (0, 0, 255), 2)
    c = cv2.resize(im[Y0:Y1, X0:X1], (CW, CH)); cv2.putText(c, f'khung {i} tin {s:.2f}', (4, CH - 6), 0, 0.45, (0, 255, 255), 1); return c


rows = []
for r in V:
    ev = E.get(str(r['id']), [])
    if not ev: continue
    pick = [ev[0], ev[len(ev) // 2], ev[-1]] if len(ev) >= 3 else (ev + ev + ev)[:3]
    lab = np.full((CH, 230, 3), 30, np.uint8)
    for k, t in enumerate([f"xe {r['id']}", f"{r['kind']} {'cung chieu' if r['dir'] == 'S' else 'nguoc chieu'}", f"{r['t0']}-{r['t1']} s, {len(ev)} lan", f"tin max {r.get('smax', 0):.2f}", f"{r['v'] * 3.6:.0f} km/h"]):
        cv2.putText(lab, t, (8, 26 + k * 28), 0, 0.55, (255, 255, 255), 1)
    rows.append(np.hstack([lab] + [crop(i, b, s) for i, b, s in pick]))
for k in range(0, len(rows), 12):
    cv2.imwrite(f'{OUT}_{k // 12}.jpg', np.vstack(rows[k:k + 12]), [cv2.IMWRITE_JPEG_QUALITY, 85])
print(len(rows), 'xe →', (len(rows) + 11) // 12, 'tờ')
