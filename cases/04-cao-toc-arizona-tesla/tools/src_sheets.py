"""Tờ khung hình nhỏ cho ô "Video gốc" khi không có real.mp4 (media.json {"video": null}), và ảnh đại diện của trang.
  viewer/src_<k>.jpg : mỗi tờ 56 khung (8 × 7), mỗi khung 320×180, theo đúng thứ tự khung dựng
  viewer/src_hi.jpg  : 18 khung 960×540 (6 × 3) cho đoạn mở đầu, khung HI0 + HS·j, 3 khung/giây từ giây 1,33
  viewer/thumb.jpg   : 960×533, khung THUMB (mặc định giữa video)
Dùng: python3 tools/src_sheets.py [THUMB]"""
import os, sys, cv2, numpy as np

import json
FPS = json.load(open('viewer/align.json')).get('fps', 6); HS = round(2 * FPS / 6); HI0 = 4 * HS   # 3 khung/giây từ giây 1,33, khớp với trang xem
names = sorted(os.listdir('work/dataset/images')); n = len(names)
im = lambda i, w, h: cv2.resize(cv2.imread('work/dataset/images/' + names[min(i, n - 1)]), (w, h), interpolation=cv2.INTER_AREA)
for s in range((n + 55) // 56):
    sheet = np.zeros((7 * 180, 8 * 320, 3), np.uint8)
    for k in range(56):
        i = s * 56 + k
        if i < n: sheet[(k // 8) * 180:(k // 8 + 1) * 180, (k % 8) * 320:(k % 8 + 1) * 320] = im(i, 320, 180)
    cv2.imwrite(f'viewer/src_{s}.jpg', sheet, [cv2.IMWRITE_JPEG_QUALITY, 72])
hi = np.zeros((3 * 540, 6 * 960, 3), np.uint8)
for j in range(18): hi[(j // 6) * 540:(j // 6 + 1) * 540, (j % 6) * 960:(j % 6 + 1) * 960] = im(HI0 + HS * j, 960, 540)
cv2.imwrite('viewer/src_hi.jpg', hi, [cv2.IMWRITE_JPEG_QUALITY, 70])
t = int(sys.argv[1]) if len(sys.argv) > 1 else n // 2
cv2.imwrite('viewer/thumb.jpg', im(t, 960, 533), [cv2.IMWRITE_JPEG_QUALITY, 82])
print(f'{(n + 55) // 56} tờ khung nhỏ, src_hi, thumb (khung {t})')
