"""Mặt nạ cho từng khung: tĩnh (phản chiếu taplo trên kính, logo kênh, mép dưới) + mọi xe/người (trên cao tốc thứ gì có bánh đều đang chạy). Trắng = dùng, đen = bỏ.

Mặc định dùng RT-DETRv2 (Apache-2.0): che cả hộp của xe, nới 12 điểm ảnh, thêm dải bóng đổ dưới gầm. Che theo hộp rộng hơn che theo hình xe,
nghĩa là bỏ thêm chút mặt đường quanh xe; với cao tốc, phần bỏ thêm này có ở các khung khác nên không thiếu dữ liệu.
Nếu đã có work/seg/det_rtdetr.json (bước 14 detect) thì dùng lại hộp trong đó.
DET=yolo dùng YOLO11m-seg (cần tự cài `ultralytics`, giấy phép AGPL-3.0) để che theo đúng hình xe; đó là cách đã sinh mặt nạ cho bộ dữ liệu POC."""
import glob, os, json, numpy as np, cv2

st = cv2.imread('pipeline/static_mask.png', 0) > 127
os.makedirs('work/dataset/masks', exist_ok=True)
fs = sorted(glob.glob('work/dataset/images/*.jpg'))
DET = os.environ.get('DET', 'rtdetr')
CLASSES = (0, 1, 2, 3, 5, 7)   # người, xe đạp, xe con, xe máy, xe buýt, xe tải (mã COCO, cả hai bộ nhận dạng dùng chung)


def ego(b, W=1600, H=900):   # taplo của chính xe quay bị nhận là xe con: phủ gần hết bề ngang, chạm mép dưới. Bỏ qua, mặt nạ tĩnh đã lo phần taplo
    return (b[2] - b[0]) > 0.8 * W and b[3] > 0.95 * H


def shadow(mk, x0, y0, x1, y1):   # bóng đổ dưới gầm xe
    H, W = mk.shape
    mk[max(0, int(y1 - (y1 - y0) * 0.1)):min(H, int(y1 + (y1 - y0) * 0.15)), max(0, int(x0) - 8):min(W, int(x1) + 8)] = False


if DET == 'yolo':
    from ultralytics import YOLO
    m = YOLO('yolo11m-seg.pt')

    def dyn_boxes(f, mk):
        r = m.predict(f, imgsz=960, conf=0.15, classes=list(CLASSES), verbose=False)[0]
        if r.masks is None: return 0
        dyn = cv2.resize((r.masks.data.numpy() > 0.5).any(0).astype(np.uint8), (mk.shape[1], mk.shape[0]), interpolation=cv2.INTER_NEAREST)
        mk &= cv2.dilate(dyn, np.ones((21, 21), np.uint8)) == 0
        for b in r.boxes.xyxy.numpy(): shadow(mk, *b)
        return 1
elif os.path.exists('work/seg/det_rtdetr.json'):   # đã nhận dạng ở bước 14 (detect): dùng lại, khỏi chạy mạng lần hai
    _D = {d['name']: d['det'] for d in json.load(open('work/seg/det_rtdetr.json'))}

    def dyn_boxes(f, mk):
        n = 0
        for d in _D.get(os.path.basename(f), []):
            if d['s'] < 0.15 or d['c'] not in CLASSES or ego(d['b']): continue
            x0, y0, x1, y1 = d['b']; p = 12
            mk[max(0, int(y0) - p):int(y1) + p, max(0, int(x0) - p):int(x1) + p] = False; shadow(mk, x0, y0, x1, y1); n = 1
        return n
else:
    import torch
    from PIL import Image
    from transformers import RTDetrV2ForObjectDetection, RTDetrImageProcessor
    M = 'PekingU/rtdetr_v2_r50vd'
    proc = RTDetrImageProcessor.from_pretrained(M); model = RTDetrV2ForObjectDetection.from_pretrained(M).eval()

    def dyn_boxes(f, mk):
        im = Image.open(f).convert('RGB')
        with torch.no_grad():
            out = model(**proc(images=im, return_tensors='pt', size={'height': 704, 'width': 1248}))
        r = proc.post_process_object_detection(out, target_sizes=[(im.height, im.width)], threshold=0.15)[0]
        n = 0
        for l, b in zip(r['labels'].numpy(), r['boxes'].numpy()):
            if int(l) not in CLASSES or ego(b): continue
            x0, y0, x1, y1 = b; p = 12
            mk[max(0, int(y0) - p):int(y1) + p, max(0, int(x0) - p):int(x1) + p] = False; shadow(mk, x0, y0, x1, y1); n = 1
        return n

n = 0
for i, f in enumerate(fs):
    mk = st.copy(); n += dyn_boxes(f, mk)
    cv2.imwrite('work/dataset/masks/' + os.path.basename(f)[:-4] + '.png', mk.astype(np.uint8) * 255)
    if i % 50 == 0: print(i, 'khung có xe', n, flush=True)
print('xong; khung có xe', n, '/', len(fs))
