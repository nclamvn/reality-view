"""Đọc tốc độ in trên màn hình (ca 04: số mph của giao diện Tesla) cho từng khung dựng → work/speed.json.
Tốc độ này là thước đo mét của cả cảnh: SfM một camera chỉ cho hình dạng quỹ đạo, không cho tỉ lệ. Ca 02, 03 phải khớp với bản đồ OSM;
ở đây tích phân tốc độ theo thời gian cho quãng đường thật, không cần bản đồ.
case.json: speed_box [x0, y0, x1, y1] (toạ độ khung 1600×900), speed_unit 'mph' | 'kmh'.
Số nguyên hiển thị nhảy bậc (sai tới ±0,5 đơn vị) nên làm mượt: trung vị 5 khung bỏ lỗi đọc, rồi Gauss 0,5 s.
Dùng: python3 pipeline/04s_speed_ocr.py"""
import glob, json, os, subprocess, tempfile, cv2, numpy as np
from scipy.ndimage import median_filter, gaussian_filter1d
CFG = json.load(open('case.json')); x0, y0, x1, y1 = CFG['speed_box']; FPS = CFG.get('fps', 6); K = 0.44704 if CFG.get('speed_unit', 'kmh') == 'mph' else 1 / 3.6
fs = sorted(glob.glob('work/dataset/images/*.jpg')); raw = []; tmp = tempfile.mkdtemp()
for i, f in enumerate(fs):
    g = cv2.cvtColor(cv2.imread(f)[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY); g = cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    b = cv2.copyMakeBorder(255 - cv2.threshold(g, 215, 255, cv2.THRESH_BINARY)[1], 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255); p = f'{tmp}/d.png'; cv2.imwrite(p, b)
    t = subprocess.run(['tesseract', p, '-', '--psm', '7', '-c', 'tessedit_char_whitelist=0123456789'], capture_output=True, text=True).stdout.strip()
    raw.append(int(t) if t.isdigit() and 0 < int(t) < 200 else -1)
raw = np.array(raw, float); bad = raw < 0; print('đọc được', int((~bad).sum()), '/', len(fs), 'khung'); idx = np.arange(len(raw))
raw[bad] = np.interp(idx[bad], idx[~bad], raw[~bad]); med = median_filter(raw, 5, mode='nearest'); fix = np.abs(raw - med) > 3; print('sửa', int(fix.sum()), 'khung đọc lệch'); raw[fix] = med[fix]
v = gaussian_filter1d(raw, 0.5 * FPS, mode='nearest') * K   # m/s
s = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2 / FPS)]
json.dump(dict(fps=FPS, unit=CFG.get('speed_unit', 'kmh'), shown=raw.astype(int).tolist(), v_ms=v.round(3).tolist(), s_m=s.round(2).tolist()), open('work/speed.json', 'w'))
print(f'tốc độ {raw.min():.0f}–{raw.max():.0f} {CFG.get("speed_unit", "kmh")} · quãng đường {s[-1]:.0f} m trong {(len(fs) - 1) / FPS:.1f} s')
