"""Thử nghiệm: tinh chỉnh lại mô hình SfM đã có với điểm ảnh vuông (SIMPLE_RADIAL, fx = fy) và so lỗi chiếu lại với OPENCV (fx, fy riêng).
Nếu hai lỗi gần bằng nhau thì dữ liệu không quyết định được tỉ lệ fy/fx, và nên tin vào giả định vật lý (điểm ảnh vuông).
Ra: work/exp_sq (mô hình SIMPLE_RADIAL). Dùng: python3 tools/sfm_square_ba.py  (~4 phút trên 2 luồng CPU)"""
import pycolmap, numpy as np, time
for model in ('OPENCV', 'SIMPLE_RADIAL'):
    r = pycolmap.Reconstruction('work/dataset/sparse'); c = list(r.cameras.values())[0]; fx, fy, cx, cy, k1 = list(c.params[:5])
    if model == 'SIMPLE_RADIAL':
        c.model = pycolmap.CameraModelId.SIMPLE_RADIAL; c.params = [np.sqrt(fx * fy), cx, cy, k1]
    t = time.time(); pycolmap.bundle_adjustment(r, pycolmap.BundleAdjustmentOptions())
    print(f'{model:14s} lỗi chiếu lại {r.compute_mean_reprojection_error():.4f} px · tham số {np.round(list(r.cameras.values())[0].params, 4).tolist()} · {time.time() - t:.0f} s')
    if model == 'SIMPLE_RADIAL': r.write('work/exp_sq')
