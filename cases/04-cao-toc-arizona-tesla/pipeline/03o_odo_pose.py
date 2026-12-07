"""Tư thế camera từ "đo đường trên màn hình" + hình học cực tuyến có tịnh tiến đã biết (ca 04). Thay cho SfM tăng dần khi SfM trôi.

Vì sao SfM thường hỏng ở video này: ống kính hẹp (~45°), xe chạy thẳng, mặt đường nhẵn nên đặc trưng dồn vào dải chân trời ở xa.
Khi đó góc quay ngang (yaw) và trượt ngang gần như không phân biệt được, SfM tự do cho tỉ lệ trôi 0,55 → 1,22 và hướng lệch 29° trong 5 giây
(đo độc lập bằng độ dịch của các vật rất xa giữa khung 1 và 61: dưới 0,5°).
Cái đã biết chắc:
  • camera gắn cứng trên xe và xe đi theo hướng mũi xe → trong hệ camera, hướng tịnh tiến luôn là tâm giãn nở (FOE) = điểm tụ của vạch làn (tools/lane_calib.py: đúng tâm ảnh);
  • độ dài tịnh tiến giữa hai khung = quãng đường từ tốc độ in trên màn hình (work/speed.json).
Vậy mỗi cặp khung chỉ còn 3 ẩn là phép quay R, giải bằng ràng buộc cực tuyến x2ᵀ·R·[t]×·x1 = 0 trên các cặp điểm khớp (bền với ngoại lai).
Phép quay toàn cục: bình phương tối thiểu trên các cặp cách 1, 2, 3, 4, 6 khung. Vị trí: cộng dồn quãng đường theo hướng nhìn.
Sau đó tam giác hoá điểm với tư thế này và chỉnh bó có tiên nghiệm vị trí (dọc chặt, ngang/đứng lỏng hơn) để mài lại phép quay và điểm.
Đã thử và bỏ: tiên nghiệm vị trí ngay trong SfM tăng dần của COLMAP (bước căn theo tiên nghiệm thất bại vì các vị trí gần thẳng hàng, tiên nghiệm không được dùng).
Dùng: python3 pipeline/03o_odo_pose.py [khung đầu] [khung cuối] → work/dataset/sparse   (TAG=<thư mục con của work>, REUSE_DB=1 dùng lại đặc trưng đã trích)"""
import pycolmap, numpy as np, json, os, sys, sqlite3, shutil, time
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import lsqr
CFG = json.load(open('case.json')); F = float(CFG['focal_px']); CX, CY = 800.0, 450.0; FOE = CFG.get('foe_px', [CX, CY]); SP = json.load(open('work/speed.json')); S_M = np.array(SP['s_m'])
TAG = os.environ.get('TAG', 'colmap'); W = f'work/{TAG}'; db = W + '/colmap.db'; SIG = CFG.get('prior_sigma_m', [0.08, 0.3, 0.2]); GAPS = (1, 2, 3, 4, 6)
if not os.path.exists(db) or os.environ.get('REUSE_DB') != '1':   # trích đặc trưng và ghép cặp
    import glob; os.makedirs(W + '/cmask', exist_ok=True); t0 = time.time()
    for f in glob.glob('work/dataset/masks/*.png'):
        d = W + '/cmask/' + os.path.basename(f)[:-4] + '.jpg.png'
        if not os.path.lexists(d): os.symlink(os.path.abspath(f), d)
    if os.path.exists(db): os.remove(db)
    alln = sorted(os.path.basename(f) for f in glob.glob('work/dataset/images/*.jpg'))
    if len(sys.argv) > 2: alln = [n for n in alln if int(sys.argv[1]) <= int(n[2:6]) <= int(sys.argv[2])]
    ro = pycolmap.ImageReaderOptions(); ro.camera_model = 'SIMPLE_PINHOLE'; ro.mask_path = W + '/cmask'; ro.camera_params = f'{F},{CX},{CY}'
    eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 10000; eo.sift.peak_threshold = float(CFG.get('sift_peak', 0.002)); eo.num_threads = 2; eo.max_image_size = 1600
    pycolmap.extract_features(db, 'work/dataset/images', image_names=alln, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, extraction_options=eo)
    d = pycolmap.Database.open(db)
    for cam in d.read_all_cameras(): cam.has_prior_focal_length = True; d.update_camera(cam)
    d.close(); print('trích đặc trưng', round(time.time() - t0), 's', flush=True); t0 = time.time()
    po = pycolmap.SequentialPairingOptions(); po.overlap = int(CFG.get('sfm_overlap', 12)); po.quadratic_overlap = True; pycolmap.match_sequential(db, pairing_options=po)
    print('ghép cặp', round(time.time() - t0), 's', flush=True)
c = sqlite3.connect(f'file:{db}?mode=ro', uri=True); ID = {n: i for i, n in c.execute('select image_id, name from images')}; names = sorted(ID); N = len(names); fi = np.array([int(n[2:6]) - 1 for n in names])
def kps(i):
    r, k, b = c.execute('select rows, cols, data from keypoints where image_id=?', (i,)).fetchone(); return np.frombuffer(b, np.float32).reshape(r, k)[:, :2]
KP = {n: kps(ID[n]) for n in names}; MAXID = 2147483647
def matches(a, b):   # cặp điểm khớp đã qua kiểm hình học của COLMAP, theo thứ tự (a, b)
    ia, ib = ID[a], ID[b]; lo, hi = min(ia, ib), max(ia, ib); row = c.execute('select rows, cols, data from two_view_geometries where pair_id=?', (lo * MAXID + hi,)).fetchone()
    if row is None or row[2] is None or row[0] < 12: return None
    m = np.frombuffer(row[2], np.uint32).reshape(row[0], row[1]); m = m if ia < ib else m[:, ::-1]; return KP[a][m[:, 0]], KP[b][m[:, 1]]
tdir = np.array([(FOE[0] - CX) / F, (FOE[1] - CY) / F, 1.0]); tdir /= np.linalg.norm(tdir); Tx = np.array([[0, -tdir[2], tdir[1]], [tdir[2], 0, -tdir[0]], [-tdir[1], tdir[0], 0]])
def rel_rot(pa, pb):   # R: toạ độ camera a → camera b
    x1 = np.c_[(pa[:, 0] - CX) / F, (pa[:, 1] - CY) / F, np.ones(len(pa))]; x2 = np.c_[(pb[:, 0] - CX) / F, (pb[:, 1] - CY) / F, np.ones(len(pb))]; l1 = x1 @ Tx.T   # [t]× x1
    def res(w):
        R = Rot.from_rotvec(w).as_matrix(); l = l1 @ R.T; return F * (x2 * l).sum(1) / np.maximum(np.hypot(l[:, 0], l[:, 1]), 1e-9)   # khoảng cách điểm tới đường cực tuyến (điểm ảnh)
    s = least_squares(res, np.zeros(3), loss='soft_l1', f_scale=1.0, x_scale=1e-3); r = np.abs(res(s.x)); return s.x, float(np.median(r)), int((r < 2).sum())
t0 = time.time(); rows = []; 
for i in range(N):
    for g in GAPS:
        if i + g >= N: continue
        m = matches(names[i], names[i + g])
        if m is None: continue
        w, med, ninl = rel_rot(*m)
        if ninl >= 30: rows.append((i, i + g, w, med, ninl))
print(f'{len(rows)} cặp khung, sai số cực tuyến trung vị {np.median([r[3] for r in rows]):.2f} px, {time.time() - t0:.0f} s', flush=True)
# phép quay toàn cục (góc nhỏ: cộng véc-tơ quay; yaw cả đoạn chỉ vài độ)
A = lil_matrix((3 * len(rows) + 3, 3 * N)); b = np.zeros(3 * len(rows) + 3)
for k, (i, j, w, med, ninl) in enumerate(rows):
    wt = np.sqrt(ninl) / max(med, 0.3) / (j - i)
    for d in range(3): A[3 * k + d, 3 * j + d] = wt; A[3 * k + d, 3 * i + d] = -wt; b[3 * k + d] = wt * w[d]
for d in range(3): A[3 * len(rows) + d, d] = 1e3
th = lsqr(A.tocsr(), b, atol=1e-12, btol=1e-12, iter_lim=20000)[0].reshape(N, 3)   # θ_i: véc-tơ quay tích luỹ, camera 0 → camera i
Rc = [Rot.from_rotvec(t).as_matrix() for t in th]   # R_i: thế giới (= camera 0) → camera i
print('góc quay tích luỹ cuối đoạn (độ): ngửa/chúc %.2f, yaw %.2f, nghiêng %.2f' % tuple(np.degrees(th[-1])), flush=True)
# thế giới: x phải, y xuống, z tới (hệ camera 0). Vị trí = cộng dồn quãng đường theo hướng nhìn trung bình của hai khung
C = np.zeros((N, 3))
for i in range(1, N):
    h = Rc[i - 1].T @ tdir + Rc[i].T @ tdir; h /= np.linalg.norm(h); C[i] = C[i - 1] + h * (S_M[fi[i]] - S_M[fi[i - 1]])
# mô hình COLMAP dạng văn bản với tư thế đã biết → tam giác hoá
txt = W + '/odo_txt'; shutil.rmtree(txt, ignore_errors=True); os.makedirs(txt)
open(txt + '/cameras.txt', 'w').write(f'1 SIMPLE_PINHOLE 1600 900 {F} {CX} {CY}\n'); open(txt + '/points3D.txt', 'w').write('')
with open(txt + '/images.txt', 'w') as f:
    for i, n in enumerate(names):
        q = Rot.from_matrix(Rc[i]).as_quat(); t = -Rc[i] @ C[i]; f.write(f'{ID[n]} {q[3]} {q[0]} {q[1]} {q[2]} {t[0]} {t[1]} {t[2]} 1 {n}\n\n')
rec = pycolmap.Reconstruction(); rec.read_text(txt)
op = pycolmap.IncrementalPipelineOptions(); op.num_threads = 2; op.mapper.filter_min_tri_angle = 0.3; op.triangulation.min_angle = 0.5
tri = W + '/odo_tri'; shutil.rmtree(tri, ignore_errors=True); os.makedirs(tri); rec = pycolmap.triangulate_points(rec, db, 'work/dataset/images', tri, clear_points=True, options=op)
def stat(rec, tag):
    ims = sorted([i for i in rec.images.values() if i.has_pose], key=lambda i: i.name); obs = np.mean([sum(1 for q in i.points2D if q.has_point3D()) for i in ims]); Cc = np.array([i.projection_center() for i in ims])
    print(f'{tag}: {rec.num_points3D()} điểm · {obs:.0f} quan sát/khung · vết {rec.compute_mean_track_length():.2f} · lỗi chiếu lại {rec.compute_mean_reprojection_error():.3f} px', flush=True); return Cc
stat(rec, 'tam giác hoá với tư thế đo đường')
# chỉnh bó có tiên nghiệm vị trí
def prior_ba(rec, sig, rounds=1):
    ims = {i.name: i for i in rec.images.values()}; pri = []
    for k, n in enumerate(names):
        a = Rc[k].T @ tdir; up = np.array([0, -1.0, 0]); lat = np.cross(up, a); lat /= np.linalg.norm(lat); B = np.stack([a, lat, np.cross(a, lat)], 1)
        p = pycolmap.PosePrior(); p.corr_data_id = ims[n].data_id; p.position = C[k].reshape(3, 1); p.position_covariance = B @ np.diag(np.square(sig)) @ B.T; p.coordinate_system = pycolmap.PosePriorCoordinateSystem.CARTESIAN; pri.append(p)
    bo = pycolmap.BundleAdjustmentOptions(); bo.refine_focal_length = False; bo.refine_principal_point = False; bo.refine_extra_params = False; bo.print_summary = False
    bo.ceres.loss_function_type = pycolmap.LossFunctionType.SOFT_L1; bo.ceres.loss_function_scale = 1.0
    po = pycolmap.PosePriorBundleAdjustmentOptions(); po.alignment_ransac.max_error = 3.0
    cfg = pycolmap.BundleAdjustmentConfig()
    for i in rec.images.values():
        if i.has_pose: cfg.add_image(i.image_id)
    ba = pycolmap.create_pose_prior_bundle_adjuster(bo, po, cfg, pri, rec); ba.solve()
Cb = None
for rnd in range(3):
    prior_ba(rec, SIG); om = pycolmap.ObservationManager(rec); nf = om.filter_all_points3D(4.0 if rnd == 0 else 2.5, 0.3); rec.write(tri)
    rec = pycolmap.triangulate_points(rec, db, 'work/dataset/images', tri, clear_points=(rnd < 2), options=op); prior_ba(rec, SIG)
    Cb = stat(rec, f'chỉnh bó vòng {rnd + 1} (lọc {nf} quan sát)')
ims = sorted([i for i in rec.images.values() if i.has_pose], key=lambda i: i.name); d = Cb - C
print(f'vị trí sau chỉnh bó lệch so với đo đường: trung vị {np.median(np.linalg.norm(d, axis=1)):.3f} m, lớn nhất {np.linalg.norm(d, axis=1).max():.3f} m')
fw = np.array([i.cam_from_world().rotation.matrix()[2] for i in ims]); print('hướng nhìn đổi tổng cộng %.2f° (ngang), cao độ camera đổi %.2f m' % (np.degrees(np.arctan2(fw[-1, 0], fw[-1, 2]) - np.arctan2(fw[0, 0], fw[0, 2])), -(Cb[-1, 1] - Cb[0, 1])))
dst = 'work/dataset/sparse'; shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst); rec.write(dst); print('ghi', dst, f'({time.time() - t0:.0f} s)')
