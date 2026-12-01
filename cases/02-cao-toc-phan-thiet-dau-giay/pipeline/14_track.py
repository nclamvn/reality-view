"""Nhận dạng và bám theo từng xe thật trong mọi khung (YOLO11m + ByteTrack), ngưỡng tin cậy thấp (0,12) và ảnh 1600 để bắt cả xe xa, xe bị dải phân cách che.
Dùng: python3 pipeline/14_track.py [conf=0.12] [imgsz=1600] [ra=work/seg/tracks_c12.json]. Ra: mỗi khung các hộp (mã vết, lớp, độ tin, hộp, màu trung vị phần thân xe)."""
import glob, json, sys, numpy as np, cv2
CONF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.12; IMGSZ = int(sys.argv[2]) if len(sys.argv) > 2 else 1600; OUT = sys.argv[3] if len(sys.argv) > 3 else 'work/seg/tracks_c12.json'
from ultralytics import YOLO
m = YOLO('yolo11m-seg.pt'); fs = sorted(glob.glob('work/dataset/images/*.jpg')); out = []
for i, f in enumerate(fs):
    r = m.track(f, imgsz=IMGSZ, conf=CONF, classes=[2, 3, 5, 7], persist=True, tracker='bytetrack.yaml', verbose=False)[0]; im = cv2.imread(f); D = []
    if r.boxes is not None and len(r.boxes):
        ids = r.boxes.id.numpy().astype(int) if r.boxes.id is not None else -np.ones(len(r.boxes), int)
        for k, (b, c, s, tid) in enumerate(zip(r.boxes.xyxy.numpy(), r.boxes.cls.numpy(), r.boxes.conf.numpy(), ids)):
            x0, y0, x1, y1 = b.astype(int); col = [0, 0, 0]
            if r.masks is not None:
                mk = cv2.resize((r.masks.data[k].numpy() > 0.5).astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST)
                mk[: y0 + (y1 - y0) // 5] = 0; mk[y1 - (y1 - y0) // 4:] = 0          # bỏ nóc kính và gầm/bánh, lấy phần thân
                px = im[mk > 0]
                if len(px) > 20: col = np.median(px, 0)[::-1].astype(int).tolist()   # RGB
            D.append(dict(id=int(tid), c=int(c), s=round(float(s), 3), b=[int(x0), int(y0), int(x1), int(y1)], rgb=col))
    out.append(dict(name=f.split('/')[-1], det=D))
    if i % 50 == 0: print(i, len(D), flush=True)
json.dump(out, open(OUT, 'w')); print('xong')
