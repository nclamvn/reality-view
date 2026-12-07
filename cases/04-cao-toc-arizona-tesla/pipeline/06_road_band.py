"""Xác định lòng đường theo từng trạm: mỗi 1 m dọc tuyến, xét cửa sổ 10 m, tính tỉ lệ "là mặt đường" theo từng dải ngang 0,25 m; lòng đường là khoảng liên tục
quanh vị trí camera có tỉ lệ trên 45 %. Lỗ nhỏ giữa đường (mép bóng, xe che) không làm đứt khoảng. Ghi road.json, mặt nạ dải đường và vá các điểm không có mẫu."""
import json, os, numpy as np, cv2
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
from scipy.ndimage import gaussian_filter1d, median_filter
J = json.load(open('viewer/road.json')); RES, L0, L1 = J['res'], J['l0'], J['l1']; mk = np.load('work/seg/road_mask.npy'); nl, na = mk.shape; lats = np.arange(L0, L1, RES)
st = np.array(J['st']); lo = np.zeros(len(st)); hi = np.zeros(len(st)); B = max(1, int(0.24 / RES)); nb = nl // B; i0 = int(-L0 / RES) // B
for k, s0 in enumerate(st):
    a0 = max(0, int((s0 - 5) / RES)); a1 = min(na, int((s0 + 5) / RES)); f = mk[:nb * B, a0:a1].reshape(nb, B, -1).mean((1, 2)) / 255; f = gaussian_filter1d(f, 1) > 0.45; a = b = i0
    while a > 0 and f[a - 1]: a -= 1
    while b < nb - 1 and f[b + 1]: b += 1
    lo[k] = L0 + a * B * RES; hi[k] = L0 + (b + 1) * B * RES
# không cho hẹp hơn bề rộng điển hình quá 1 m (chỗ hẹp thường là xe đỗ lấn chứ không phải mép đường), làm mượt dài 12 m
lo = np.minimum(median_filter(lo, 21, mode='nearest'), np.median(lo) + 1.0); hi = np.maximum(median_filter(hi, 21, mode='nearest'), np.median(hi) - 1.0); lo = gaussian_filter1d(lo, 12); hi = gaussian_filter1d(hi, 12)
if CFG.get('road_band_fixed'): lo[:] = CFG['road_band_fixed'][0]; hi[:] = CFG['road_band_fixed'][1]   # ca 04: mặt cắt nhiều làn, chỗ nhập làn, lề đất phẳng; trải ảnh ghép trên cả dải thay vì tìm mép lòng đường
print('lòng đường: trái', np.percentile(lo, [5, 50, 95]).round(1), 'phải', np.percentile(hi, [5, 50, 95]).round(1), 'rộng trung vị', np.median(hi - lo).round(1), 'm')
J['lo'] = lo.round(2).tolist(); J['hi'] = hi.round(2).tolist(); json.dump(J, open('viewer/road.json', 'w'))
arc = np.arange(na) * RES; LO = np.interp(arc, st, lo); HI = np.interp(arc, st, hi); band = (lats[:, None] >= LO[None]) & (lats[:, None] <= HI[None]); np.save('work/seg/road_band.npy', np.stack([st, lo, hi]))
# vùng xoá splat: chỗ chắc chắn là mặt đường trống (mặt nạ nhất trí đã lấp lỗ dưới 1,8 m) trong lòng đường, cộng lõi 1,8 m quanh quỹ đạo
mc = cv2.morphologyEx(mk, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))); inner = (lats[:, None] >= LO[None] + 0.5) & (lats[:, None] <= HI[None] - 0.5); kill = ((mc > 0) & band) | inner | (np.abs(lats)[:, None] < 1.8); np.save('work/seg/road_kill.npy', kill); print('vùng xoá splat chiếm', round(float(kill.mean()), 2), 'dải 14 m')
# vá điểm đen (không có mẫu hợp lệ) trong lòng đường bằng màu lân cận
tw = int(np.ceil(na / J['tiles']))
for k in range(J['tiles']):
    im = cv2.imread(f'viewer/road_{k}.jpg')[::-1]; bd = band[:, k * tw:k * tw + im.shape[1]]; hole = ((im.max(2) < 6) & bd).astype(np.uint8)
    if hole.sum(): im = cv2.inpaint(np.ascontiguousarray(im), cv2.dilate(hole, np.ones((5, 5), np.uint8)), 6, cv2.INPAINT_TELEA)
    cv2.imwrite(f'viewer/road_{k}.jpg', im[::-1], [cv2.IMWRITE_JPEG_QUALITY, 82]); print(k, 'vá', int(hole.sum()), 'điểm')
im = np.hstack([cv2.imread(f'viewer/road_{k}.jpg') for k in range(J['tiles'])])[::-1][:, :na]; ov = im.copy(); ov[~band] = ov[~band] // 3
hw = (ov.shape[1] + 1) // 2; ov2 = np.zeros((ov.shape[0], 2 * hw, 3), ov.dtype); ov2[:, :ov.shape[1]] = ov   # ảnh kiểm: hai nửa quãng xếp chồng, mọi độ dài
cv2.imwrite('work/seg/road_chk.jpg', cv2.resize(np.vstack([ov2[::-1, :hw], ov2[::-1, hw:]]), None, fx=0.25, fy=0.5))
# bản thô sau bước này là đầu vào cố định của 07_road_edges.py: chạy lại 07/08 bao nhiêu lần cũng ra cùng kết quả
import shutil
for k in range(J['tiles']): shutil.copy(f'viewer/road_{k}.jpg', f'work/seg/road_raw_{k}.jpg')
shutil.copy('viewer/road.json', 'work/seg/road_backup.json'); print('đã lưu bản thô cho 07_road_edges.py')
