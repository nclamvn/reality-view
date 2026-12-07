"""Hình học camera (SfM, pycolmap): đặc trưng SIFT có che mặt nạ, ghép cặp tuần tự, dựng tăng dần, mô hình ống kính OPENCV.
Ra work/colmap/sparse/<k> và bản lớn nhất ở work/dataset/sparse."""
import pycolmap, time, pathlib, os, glob
W = pathlib.Path('work/colmap'); W.mkdir(parents=True, exist_ok=True); db = W / 'colmap.db'; out = W / 'sparse'; out.mkdir(exist_ok=True)
IMG = 'work/dataset/images'
EXTRA = os.environ.get('EXTRA')   # thư mục khung dày thêm (vd. 18 khung/giây ở đoạn nối yếu) kèm masks/: chỉ dùng để nối SfM, bỏ ra trước khi ghi
if EXTRA:
    IMG = 'work/sfm_img'; os.makedirs(IMG, exist_ok=True)
    for f in glob.glob('work/dataset/images/*.jpg') + glob.glob(EXTRA + '/*.jpg'):
        d = IMG + '/' + os.path.basename(f)
        if not os.path.lexists(d): os.symlink(os.path.abspath(f), d)
REUSE = os.environ.get('REUSE_DB') == '1'   # REUSE_DB=1: giữ đặc trưng đã trích, đổi ống kính, ghép cặp và dựng lại (tiết kiệm ~5 phút)
if db.exists() and not REUSE: db.unlink()
os.makedirs(W / 'cmask', exist_ok=True)
for f in glob.glob('work/dataset/masks/*.png') + (glob.glob(EXTRA + '/masks/*.png') if EXTRA else []):
    d = str(W / 'cmask') + '/' + os.path.basename(f)[:-4] + '.jpg.png'
    if not os.path.exists(d): os.symlink(os.path.abspath(f), d)
t = time.time()
ro = pycolmap.ImageReaderOptions(); ro.camera_model = os.environ.get('CAM_MODEL', 'OPENCV');   # SIMPLE_RADIAL: điểm ảnh vuông (khuyên dùng từ v22, xem EXPERIMENTS)
ro.mask_path = str(W / 'cmask')
CAM_PARAMS = os.environ.get('CAM_PARAMS')   # giá trị đầu của ống kính; CAM_PRIOR=0 để COLMAP coi tiêu cự là chưa biết (ghép cặp bằng ma trận cơ bản)
eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 6000; eo.max_image_size = 1600; eo.num_threads = 2
if not REUSE:
    pycolmap.extract_features(db, IMG, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, extraction_options=eo)
    print('trích đặc trưng', round(time.time() - t), 's', flush=True); t = time.time()
if CAM_PARAMS:   # mặc định COLMAP đoán tiêu cự 1,2 × cạnh dài, quá xa với ống góc rộng: dựng đứt thành nhiều mảnh
    d = pycolmap.Database.open(str(db))
    for c in d.read_all_cameras():
        n = pycolmap.Camera.create_from_model_name(c.camera_id, ro.camera_model, 1.0, c.width, c.height)
        n.set_params_from_string(CAM_PARAMS); n.has_prior_focal_length = os.environ.get('CAM_PRIOR', '1') == '1'; d.update_camera(n)
    d.clear_two_view_geometries(); d.clear_matches(); d.close(); print('ống kính', ro.camera_model, CAM_PARAMS, flush=True)
# ghép cặp sau khi đặt ống kính: ống mắt cá không có tiêu cự ban đầu thì COLMAP coi mọi cặp là suy biến
po = pycolmap.SequentialPairingOptions(); po.overlap = 15; po.quadratic_overlap = True
pycolmap.match_sequential(db, pairing_options=po)
print('ghép cặp', round(time.time() - t), 's', flush=True); t = time.time()
op = pycolmap.IncrementalPipelineOptions(); op.num_threads = 2
op.ba_refine_principal_point = os.environ.get('REFINE_PP', '1') == '1'   # REFINE_PP=0 nếu tâm ảnh trôi
op.ba_refine_focal_length = os.environ.get('REFINE_F', '1') == '1'   # REFINE_F=0: chốt tiêu cự. Xe chỉ chạy thẳng về trước thì tiêu cự gần như không quan sát được và trôi tự do (ca 03: fx 2028, fy 897); dò tiêu cự bằng tools/focal_sweep.py
recs = pycolmap.incremental_mapping(db, IMG, out, options=op)
print('dựng', round(time.time() - t), 's', flush=True)
for k, r in recs.items(): print(k, r.summary())
if not recs: raise SystemExit('không dựng được mô hình nào: xem cảnh báo của COLMAP ở trên (thường do ống kính hoặc mặt nạ)')
# mô hình lớn nhất → work/dataset/sparse cho các bước sau (và cho Brush)
import shutil
k = max(recs, key=lambda k: recs[k].num_reg_images())
if EXTRA:   # bỏ khung dày thêm khỏi mô hình (các bước sau và Brush chỉ biết khung 6/giây), rồi chỉnh lại toàn cục
    rk = recs[k]; xs = [im.frame_id for im in rk.images.values() if im.has_pose and len(im.name) > len('f_0000.jpg')]
    for fid in xs: rk.deregister_frame(fid)
    bo = pycolmap.BundleAdjustmentOptions(); bo.refine_focal_length = op.ba_refine_focal_length; bo.refine_principal_point = op.ba_refine_principal_point
    pycolmap.bundle_adjustment(rk, bo); print('bỏ', len(xs), 'khung dày thêm, còn', rk.num_reg_images(), 'khung', flush=True)
dst = pathlib.Path('work/dataset/sparse'); shutil.rmtree(dst, ignore_errors=True); recs[k].write(str(dst.mkdir(parents=True) or dst))
print('chọn mô hình', k, recs[k].num_reg_images(), 'khung →', dst)
