"""Nhận dạng và bám theo từng xe thật trong mọi khung. Bộ nhận dạng RT-DETRv2 (PekingU/rtdetr_v2_r50vd, Apache-2.0, qua Hugging Face transformers)
và bộ bám vết viết riêng theo ý ByteTrack (hai lượt ghép: hộp tin cậy cao trước, hộp tin cậy thấp sau, dự đoán vị trí bằng vận tốc không đổi).
Thay cho YOLO11 + ByteTrack của Ultralytics (AGPL-3.0) để kho mã không phụ thuộc giấy phép copyleft.

Hai bước, tách để chỉnh bộ bám mà không phải nhận dạng lại (nhận dạng trên CPU ~10 s/khung):
  python3 pipeline/14_track.py detect  [cao=704] [rộng=1248]   → work/seg/det_rtdetr.json (mọi hộp xe ≥ 0,10 sau NMS không phân lớp)
  python3 pipeline/14_track.py track   [ra=work/seg/tracks_rtdetr.json]
Ra: mỗi khung các hộp {id vết, lớp COCO (2 xe con, 3 xe máy, 5 xe buýt, 7 xe tải), độ tin, hộp, màu trung vị phần thân xe}, cùng định dạng
bước 15 đọc (biến môi trường TR chọn tệp)."""
import glob, json, os, sys, numpy as np, cv2

DET = 'work/seg/det_rtdetr.json'
VEH = (2, 3, 5, 7)
FS = sorted(glob.glob('work/dataset/images/*.jpg'))


def ego(b, W=1600, H=900):
    """Hộp của chính xe quay: taplo/ca-pô bị nhận nhầm là xe con, phủ gần hết bề ngang và chạm mép dưới (ca 03: có khung hộp này cao tới nửa khung)."""
    return (b[2] - b[0]) > 0.8 * W and b[3] > 0.95 * H


def iou(a, b):
    """a: (n,4), b: (m,4) → (n,m)"""
    x0 = np.maximum(a[:, None, 0], b[None, :, 0]); y0 = np.maximum(a[:, None, 1], b[None, :, 1])
    x1 = np.minimum(a[:, None, 2], b[None, :, 2]); y1 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x1 - x0, 0, None) * np.clip(y1 - y0, 0, None)
    ar = lambda z: (z[:, 2] - z[:, 0]) * (z[:, 3] - z[:, 1])
    return inter / (ar(a)[:, None] + ar(b)[None] - inter + 1e-6)


def nms_agnostic(boxes, scores, labels, th=0.6):
    o = np.argsort(-scores); keep = []
    while len(o):
        i = o[0]; keep.append(i)
        if len(o) == 1: break
        o = o[1:][iou(boxes[[i]], boxes[o[1:]])[0] < th]
    return keep


def body_rgb(im, b):
    x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0
    crop = im[y0 + h // 5:y1 - h // 4, x0 + w // 4:x1 - w // 4]   # giữa thân xe: bỏ nóc kính, gầm, bánh và nền hai bên
    return np.median(crop.reshape(-1, 3), 0)[::-1].astype(int).tolist() if crop.size >= 60 else [0, 0, 0]


def detect(h=704, w=1248):
    import torch
    from PIL import Image
    from transformers import RTDetrV2ForObjectDetection, RTDetrImageProcessor
    M = 'PekingU/rtdetr_v2_r50vd'
    proc = RTDetrImageProcessor.from_pretrained(M); model = RTDetrV2ForObjectDetection.from_pretrained(M).eval()
    done = json.load(open(DET)) if os.path.exists(DET) else []   # chạy tiếp được khi bị ngắt
    for i, f in enumerate(FS):
        if i < len(done): continue
        im = Image.open(f).convert('RGB')
        with torch.no_grad():
            out = model(**proc(images=im, return_tensors='pt', size={'height': h, 'width': w}))
        r = proc.post_process_object_detection(out, target_sizes=[(im.height, im.width)], threshold=0.10)[0]
        L = r['labels'].numpy(); S = r['scores'].numpy(); B = r['boxes'].numpy()
        k = np.isin(L, VEH); L, S, B = L[k], S[k], B[k]
        keep = nms_agnostic(B, S, L) if len(S) else []
        done.append(dict(name=os.path.basename(f), det=[dict(c=int(L[j]), s=round(float(S[j]), 3), b=[int(round(v)) for v in B[j]]) for j in keep]))
        if i % 10 == 0:
            json.dump(done, open(DET, 'w')); print(i, len(keep), flush=True)
    json.dump(done, open(DET, 'w')); print('nhận dạng xong', len(done), 'khung')


class Track:
    n = 0

    def __init__(self, box, s, c):
        Track.n += 1; self.id = Track.n; self.box = np.array(box, float); self.v = np.zeros(4); self.s = s; self.c = c; self.miss = 0; self.hits = 1

    def pred(self): return self.box + self.v

    def update(self, box, s, c):
        box = np.array(box, float); self.v = 0.6 * (box - self.box) + 0.4 * self.v; self.box = box; self.s = s; self.c = c; self.miss = 0; self.hits += 1


def match(tracks, boxes, th):
    from scipy.optimize import linear_sum_assignment
    if not tracks or not len(boxes): return [], list(range(len(tracks))), list(range(len(boxes)))
    M = iou(np.array([t.pred() for t in tracks]), np.array(boxes, float))
    r, c = linear_sum_assignment(-M); pairs = [(i, j) for i, j in zip(r, c) if M[i, j] >= th]
    mi = {i for i, _ in pairs}; mj = {j for _, j in pairs}
    return pairs, [i for i in range(len(tracks)) if i not in mi], [j for j in range(len(boxes)) if j not in mj]


def track(out_path='work/seg/tracks_rtdetr.json', hi=0.40, lo=0.12, th1=0.15, th2=0.25, max_miss=6):
    D = json.load(open(DET)); tracks = []; out = []
    for fr, f in zip(D, FS):
        dets = [d for d in fr['det'] if d['s'] >= lo and not ego(d['b'])]
        H = [d for d in dets if d['s'] >= hi]; Lw = [d for d in dets if d['s'] < hi]
        p1, ut, uh = match(tracks, [d['b'] for d in H], th1)          # lượt 1: hộp chắc chắn
        for i, j in p1: tracks[i].update(H[j]['b'], H[j]['s'], H[j]['c'])
        rest = [tracks[i] for i in ut]
        p2, ut2, _ = match(rest, [d['b'] for d in Lw], th2)          # lượt 2: hộp mờ chỉ nối vào vết đang có (xe xa, bị che)
        for i, j in p2: rest[i].update(Lw[j]['b'], Lw[j]['s'], Lw[j]['c'])
        for i in ut2: rest[i].miss += 1; rest[i].box = rest[i].pred()
        for j in uh: tracks.append(Track(H[j]['b'], H[j]['s'], H[j]['c']))
        tracks = [t for t in tracks if t.miss <= max_miss]
        im = cv2.imread(f); rows = []
        for t in tracks:
            if t.miss: continue
            b = [int(round(v)) for v in t.box]; rows.append(dict(id=t.id, c=t.c, s=round(t.s, 3), b=b, rgb=body_rgb(im, b)))
        out.append(dict(name=fr['name'], det=rows))
    json.dump(out, open(out_path, 'w'))
    ids = {d['id'] for f in out for d in f['det']}; lens = [sum(1 for f in out for d in f['det'] if d['id'] == k) for k in ids]
    print(f'bám vết xong: {len(ids)} vết, {sum(l >= 6 for l in lens)} vết dài ≥ 6 khung (1 s) → {out_path}')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if cmd in ('detect', 'all'): detect(*(int(x) for x in sys.argv[2:4]) if cmd == 'detect' and len(sys.argv) > 3 else ())
    if cmd in ('track', 'all'): track(*(sys.argv[2:3] if cmd == 'track' else ()))
