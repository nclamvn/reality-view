"""Dò tiêu cự cho ống kính chưa biết, trên một đoạn khung ngắn.

Xe chạy thẳng về trước nên SfM gần như không quan sát được tiêu cự: để tự do thì nó trôi (ca 03: fx 2028, fy 897, vẫn khớp đủ khung).
Cách làm: trích đặc trưng và ghép cặp một lần (ma trận cơ bản, không cần tiêu cự), rồi dựng lại đoạn đó với mỗi tiêu cự chốt cứng,
chỉ cho méo ống kính (RADIAL k1, k2) tự chỉnh. Chọn tiêu cự cho lỗi chiếu lại nhỏ nhất mà vẫn khớp đủ khung.
Cực tiểu thường nông; kiểm lại bằng bề rộng làn sau khi neo bản đồ (bước 05).
Dùng: python3 tools/focal_sweep.py [khung_đầu=140] [khung_cuối=200] [tiêu_cự ...=450 550 650 800 1000 1300]
Sau đó: REUSE_DB=1 CAM_MODEL=RADIAL CAM_PARAMS=<f>,800,450,0,0 CAM_PRIOR=0 REFINE_PP=0 REFINE_F=0 python3 pipeline/03_sfm.py"""
import pycolmap, sys, os, shutil, time

a = int(sys.argv[1]) if len(sys.argv) > 1 else 140
b = int(sys.argv[2]) if len(sys.argv) > 2 else 200
FS = [float(x) for x in sys.argv[3:]] or [450, 550, 650, 800, 1000, 1300]
S = 'work/focal_sweep'
db0 = f'{S}/db0_{a}_{b}.db'
if not os.path.exists(db0):
    os.makedirs(S, exist_ok=True)
    ro = pycolmap.ImageReaderOptions(); ro.camera_model = 'RADIAL'; ro.mask_path = 'work/colmap/cmask'
    eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 6000; eo.num_threads = 2
    pycolmap.extract_features(db0, 'work/dataset/images', image_names=[f'f_{i:04d}.jpg' for i in range(a, b + 1)],
                              camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, extraction_options=eo)
    po = pycolmap.SequentialPairingOptions(); po.overlap = 15; po.quadratic_overlap = True
    pycolmap.match_sequential(db0, pairing_options=po)
rows = []
for f in FS:
    db = f'{S}/db_{int(f)}.db'; shutil.copy(db0, db)
    d = pycolmap.Database.open(db)
    for c in d.read_all_cameras(): c.params = [f, 800, 450, 0, 0]; c.has_prior_focal_length = True; d.update_camera(c)
    d.close()
    op = pycolmap.IncrementalPipelineOptions(); op.num_threads = 2; op.ba_refine_principal_point = False; op.ba_refine_focal_length = False
    out = f'{S}/sp_{int(f)}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    t = time.time(); recs = pycolmap.incremental_mapping(db, 'work/dataset/images', out, options=op)
    r = max(recs.values(), key=lambda r: r.num_reg_images())
    k = list(r.cameras.values())[0].params[3:]
    rows.append((f, r.num_reg_images(), r.compute_mean_reprojection_error()))
    print(f'f={f:.0f}  khung {r.num_reg_images()}/{b - a + 1}  điểm {r.num_points3D()}  lỗi {r.compute_mean_reprojection_error():.3f} px  '
          f'k1 {k[0]:.4f} k2 {k[1]:.4f}  {time.time() - t:.0f} s', flush=True)
full = max(n for _, n, _ in rows)
best = min((e, f) for f, n, e in rows if n == full)[1]
print('chọn tiêu cự', best)
