"""Mặt nạ cho từng khung: tĩnh (phản chiếu taplo trên kính, logo kênh, mép dưới) + mọi xe/người (trên cao tốc thứ gì có bánh đều đang chạy). Trắng = dùng, đen = bỏ."""
import glob, os, numpy as np, cv2
from ultralytics import YOLO
m = YOLO('yolo11m-seg.pt'); st = cv2.imread('pipeline/static_mask.png', 0) > 127
os.makedirs('work/dataset/masks', exist_ok=True); fs = sorted(glob.glob('work/dataset/images/*.jpg')); n = 0
for i, f in enumerate(fs):
    r = m.predict(f, imgsz=960, conf=0.15, classes=[0, 1, 2, 3, 5, 7], verbose=False)[0]; mk = st.copy()
    if r.masks is not None:
        dyn = (r.masks.data.numpy() > 0.5).any(0).astype(np.uint8); dyn = cv2.resize(dyn, (1600, 900), interpolation=cv2.INTER_NEAREST)
        dyn = cv2.dilate(dyn, np.ones((21, 21), np.uint8)); mk &= dyn == 0
        for b in r.boxes.xyxy.numpy():                                       # bóng đổ dưới gầm xe
            x0, y0, x1, y1 = (b * [1600 / r.orig_shape[1], 900 / r.orig_shape[0]] * 2).astype(int)[[0, 1, 2, 3]] // 2 if False else b.astype(int)
            mk[max(0, int(y1 - (y1 - y0) * 0.1)):min(900, int(y1 + (y1 - y0) * 0.15)), max(0, x0 - 8):x1 + 8] = False
        n += 1
    cv2.imwrite('work/dataset/masks/' + os.path.basename(f)[:-4] + '.png', mk.astype(np.uint8) * 255)
    if i % 50 == 0: print(i, 'khung có xe', n, flush=True)
print('xong; khung có xe', n, '/', len(fs))
