"""Kiểm tỉ lệ mét độc lập bằng MapAnything (bản Apache-2.0, facebook/map-anything-apache) trên vài khung: so quãng đi được và tiêu cự với dự án.
Cài: git clone https://github.com/facebookresearch/map-anything && pip install -e map-anything (trọng số 4,9 GB tự tải từ Hugging Face).
Máy không gọi được API GitHub thì clone sẵn facebookresearch/dinov2 vào ~/.cache/torch/hub/facebookresearch_dinov2_main.
Dùng (từ thư mục ca): python3 tools/check_scale_mapanything.py 120,125,130,135,140,145  (~90 s trên CPU 2 luồng, cần ~6 GB RAM)
Phần độ cao camera chưa tin được: vùng dưới khung là phản chiếu taplo."""
import torch, json, numpy as np, os, sys, time
import torch.hub as _h; _h._parse_repo_info = lambda github: (*github.split(':')[0].split('/'), 'main')   # máy không gọi được API GitHub: dùng bản dinov2 đã clone sẵn trong bộ đệm torch hub
from mapanything.models import MapAnything
from mapanything.utils.image import load_images
R = '.'
FR = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else [120, 125, 130, 135, 140, 145]
names = sorted(os.listdir(R + '/work/dataset/images')); paths = [R + '/work/dataset/images/' + names[i] for i in FR]
torch.set_num_threads(2); t = time.time()
model = MapAnything.from_pretrained('facebook/map-anything-apache').eval(); print('nạp', round(time.time() - t), 's', flush=True)
views = load_images(paths); t = time.time()
with torch.no_grad():
    pred = model.infer(views, memory_efficient_inference=True, minibatch_size=1, use_amp=False, apply_mask=False, mask_edges=False)
print('suy luận', round(time.time() - t), 's', flush=True)
A = json.load(open(R + '/viewer/align.json')); P = np.array([A['frames'][i]['p'] for i in FR])
T = np.array([p['cam_trans'][0].numpy() for p in pred]); K = [p['intrinsics'][0].numpy() for p in pred]
d_ma = np.linalg.norm(T[-1] - T[0]); d_us = np.linalg.norm(P[-1] - P[0])
print(f'quãng khung {FR[0]}→{FR[-1]}: MapAnything {d_ma:.2f} m, dự án (neo OSM) {d_us:.2f} m, tỉ số {d_ma / d_us:.3f}')
H, W = pred[0]['depth_z'].shape[1:3]
print('ảnh vào', W, 'x', H, '| tiêu cự MapAnything (theo cỡ ảnh vào) fx', [round(float(k[0, 0]), 1) for k in K], 'fy', [round(float(k[1, 1]), 1) for k in K], '| fx/fy', round(float(np.mean([k[0, 0] / k[1, 1] for k in K])), 3))
print('quy về 1600 px: fx ≈', round(float(np.mean([k[0, 0] for k in K])) * 1600 / W, 1), '(dự án: fx 859.7, fy 1021.0; điểm ảnh vuông: 853.6)')
# độ cao camera: điểm 3D trong hệ camera ở vùng mặt đường (giữa, phần dưới ảnh), khớp mặt phẳng, khoảng cách gốc → mặt phẳng
hs = []
for p in pred:
    X = p['pts3d_cam'][0].numpy(); m = None
    sub = X[int(H * 0.72):int(H * 0.95), int(W * 0.35):int(W * 0.65)].reshape(-1, 3); mm = np.ones(len(sub), bool)
    sub = sub[mm & (sub[:, 2] > 3) & (sub[:, 2] < 30)]
    print('  điểm vùng đường', len(sub), 'z trung vị', round(float(np.median(X[int(H * 0.72):int(H * 0.95), int(W * 0.35):int(W * 0.65), 2])), 2)); 
    if len(sub) < 200: continue
    c = sub.mean(0); n = np.linalg.svd(sub - c)[2][2]; hs.append(abs(c @ n))
print('độ cao camera trên mặt phẳng đường (m):', [round(h, 2) for h in hs], 'trung vị', round(float(np.median(hs)), 2) if hs else None, '(dự án giả định 1,45; fitgeo 0,7–0,95)')
