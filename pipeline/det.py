"""Phân vùng người và xe trên 280 khung (YOLO11 seg, CPU). Ra: seg/det.pkl (mỗi khung: lớp, độ tin, hộp, mặt nạ nhị phân nén)."""
import sys, glob, pickle, numpy as np, cv2
from ultralytics import YOLO
m = YOLO(sys.argv[2] if len(sys.argv) > 2 else "yolo11m-seg.pt"); out = {}
KEEP = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
fs = sorted(glob.glob(sys.argv[1] + "/*.jpg"))
for i, f in enumerate(fs):
    r = m.predict(f, imgsz=960, conf=0.2, classes=list(KEEP), verbose=False)[0]; d = []
    if r.masks is not None:
        for c, s, b, mk in zip(r.boxes.cls.numpy(), r.boxes.conf.numpy(), r.boxes.xyxy.numpy(), r.masks.data.numpy()):
            d.append(dict(c=int(c), s=float(s), b=b, m=np.packbits(mk > 0.5), sh=mk.shape))
    out[f.split("/")[-1]] = d
    if i % 40 == 0: print(i, len(d), flush=True)
pickle.dump(out, open("det.pkl", "wb"))
