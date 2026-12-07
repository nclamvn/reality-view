"""Điểm khởi tạo cho huấn luyện splat: điểm thưa của SfM + điểm mặt đường lấy từ ảnh ghép (bước 05), ghi vào work/dataset_eq/sparse.
Vì sao: ở video ống hẹp, mặt nhựa nhẵn không có điểm SfM nào; splat chỉ sinh ra từ điểm sẵn có nên mặt đường sẽ được "giải thích" bằng các đốm lơ lửng.
Mặt đường thì đã biết hình học (dưới camera CAMH mét, dọc theo quỹ đạo) và màu (ảnh ghép) → rải điểm lưới STEP mét trên vùng ảnh ghép nhất trí.
Dùng: python3 pipeline/03d_init_points.py [STEP=0.3]"""
import pycolmap, json, numpy as np, cv2, sys, os, shutil
from scipy.ndimage import gaussian_filter1d
STEP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.3
A = json.load(open('viewer/align.json')); M = np.array(A['M']); Mi = np.linalg.inv(M); F = A['frames']; P = np.array([f['p'] for f in F]); CFG = json.load(open('case.json'))
T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1); gy = np.load('work/seg/road_gy.npy')[1]
RES = 0.04; L0, L1 = CFG.get('road_lat', [-6.0, 10.0]); k = 0; tiles = []
while os.path.exists(f'viewer/road_{k}.jpg'): tiles.append(cv2.imread(f'viewer/road_{k}.jpg')); k += 1
img = np.hstack(tiles); mk = np.load('work/seg/road_mask.npy'); st = int(round(STEP / RES)); ii, jj = np.mgrid[st // 2:img.shape[0]:st, st // 2:img.shape[1]:st]; ok = mk[ii, jj] > 127; ii, jj = ii[ok], jj[ok]
arc = jj * RES; lat = L0 + ii * RES; X = np.interp(arc, u, Tp[:, 0]) + np.interp(arc, u, nr[:, 0]) * lat; Z = np.interp(arc, u, Tp[:, 1]) + np.interp(arc, u, nr[:, 1]) * lat; Y = np.interp(arc, u, gy)
W = np.c_[X, Y, Z, np.ones(len(X))] @ Mi.T; col = img[ii, jj][:, ::-1]
rec = pycolmap.Reconstruction('work/dataset/sparse'); n0 = rec.num_points3D()
for p, cl in zip(W[:, :3], col): rec.add_point3D(p, pycolmap.Track(), cl.astype(np.uint8))
if os.path.islink('work/dataset_eq/sparse'): os.unlink('work/dataset_eq/sparse')
shutil.rmtree('work/dataset_eq/sparse', ignore_errors=True); os.makedirs('work/dataset_eq/sparse/0'); rec.write('work/dataset_eq/sparse/0')
print(f'{n0} điểm SfM + {len(W)} điểm mặt đường (lưới {STEP} m) → work/dataset_eq/sparse/0')
