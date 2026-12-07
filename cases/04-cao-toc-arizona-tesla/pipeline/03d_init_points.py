"""Điểm khởi tạo cho huấn luyện splat: điểm thưa của SfM + điểm mặt đường lấy từ ảnh ghép (bước 05), ghi vào work/dataset_eq/sparse.
Vì sao: ở video ống hẹp, mặt nhựa nhẵn không có điểm SfM nào; splat chỉ sinh ra từ điểm sẵn có nên mặt đường sẽ được "giải thích" bằng các đốm lơ lửng.
Mặt đường thì đã biết hình học (dưới camera CAMH mét, dọc theo quỹ đạo) và màu (ảnh ghép) → rải điểm lưới STEP mét trên vùng ảnh ghép nhất trí.
Dùng: python3 pipeline/03d_init_points.py [STEP=0.3] [thư mục ra=work/dataset_eq] [--dome]
  lượt A: 03d_init_points.py 0.3 work/dataset_eq           (SfM + mặt đường)
  lượt B: 03d_init_points.py 0.5 work/dataset_eq_b --dome  (thêm vòm xa; ảnh và mặt nạ liên kết sang dataset_eq)"""
import pycolmap, json, numpy as np, cv2, sys, os, shutil
from scipy.ndimage import gaussian_filter1d
args = [a for a in sys.argv[1:] if not a.startswith('--')]; STEP = float(args[0]) if args else 0.3; OUT = args[1] if len(args) > 1 else 'work/dataset_eq'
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
# Vòm xa: Brush (bản đang dùng) giữ mọi splat trong một khối hộp suy từ phân bố điểm khởi tạo. Điểm của ca này dồn dọc tuyến nên hộp chỉ dài ~75 % tuyến:
# hai đầu tuyến và toàn bộ nền xa bị ép vào mặt hộp, khung cuối dựng ra ảnh đen (đo: không còn splat nào sau mét 488 của 615). Rải thêm điểm trên một mặt cầu
# bán kính DOME[0] quanh giữa tuyến (màu trời theo độ cao, dưới chân trời màu đất), nhiều hơn hẳn số điểm gần, để hộp phủ cả tuyến; đồng thời cho trời và nền xa một chỗ đứng ở xa thay vì lơ lửng trên đường.
DOME = CFG.get('init_dome') if '--dome' in sys.argv else None
if DOME:
    R, ND = DOME; mid = T[len(T) // 2]; ctr = np.array([mid[0], np.interp(c[-1] / 2, u, gy), mid[1]]); rng = np.random.default_rng(0); el = np.arcsin(rng.uniform(np.sin(np.radians(-15)), np.sin(np.radians(70)), ND)); az = rng.uniform(0, 2 * np.pi, ND)
    Dm = ctr + R * np.c_[np.cos(el) * np.sin(az), np.sin(el), -np.cos(el) * np.cos(az)]; SG = np.array(CFG.get('sky_grad', [[0, .7, .72, .72], [45, .4, .52, .7]])); eld = np.degrees(el)
    colD = np.stack([np.interp(eld, SG[:, 0], SG[:, k]) for k in (1, 2, 3)], 1) * 255; colD[eld < 0] = np.array(CFG.get('ground_rgb', [0.5, 0.5, 0.5])) * 255
    for p, cl in zip((np.c_[Dm, np.ones(ND)] @ Mi.T)[:, :3], colD): rec.add_point3D(p, pycolmap.Track(), cl.astype(np.uint8))
    far = [pid for pid, p in rec.points3D.items() if p.track.length() > 0 and np.linalg.norm((M @ np.r_[p.xyz, 1])[:3] - ctr) > R]   # điểm SfM xa hơn vòm: kéo về mặt vòm theo tia từ tâm
    for pid in far: q = (M @ np.r_[rec.points3D[pid].xyz, 1])[:3]; q = ctr + (q - ctr) * R / np.linalg.norm(q - ctr); rec.points3D[pid].xyz = (Mi @ np.r_[q, 1])[:3]
    print(f'vòm xa: {ND} điểm bán kính {R} m, kéo {len(far)} điểm SfM xa về mặt vòm')
TS = float(CFG.get('train_scale', 1))   # thu nhỏ toạ độ trước khi huấn luyện (xem README: Brush cắt splat ngoài một khối quanh tâm cảnh); trang xem và bước 12 nhân lại theo align.json train_scale
if TS != 1: rec.transform(pycolmap.Sim3d(1 / TS, pycolmap.Rotation3d(), np.zeros(3)))
A['train_scale'] = TS; json.dump(A, open('viewer/align.json', 'w'))
os.makedirs(OUT, exist_ok=True)
for sub in ('images', 'masks'):
    if not os.path.lexists(f'{OUT}/{sub}'): os.symlink(os.path.abspath(f'work/dataset_eq/{sub}'), f'{OUT}/{sub}')
if os.path.islink(f'{OUT}/sparse'): os.unlink(f'{OUT}/sparse')
shutil.rmtree(f'{OUT}/sparse', ignore_errors=True); os.makedirs(f'{OUT}/sparse'); rec.write(f'{OUT}/sparse')
print(f'{n0} điểm SfM + {len(W)} điểm mặt đường (lưới {STEP} m)' + (f' + {DOME[1]} điểm vòm xa' if DOME else '') + f' → {OUT}/sparse')
