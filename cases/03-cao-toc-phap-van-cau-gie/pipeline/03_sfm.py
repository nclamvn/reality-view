"""Hình học camera (SfM, pycolmap): đặc trưng SIFT có che mặt nạ, ghép cặp tuần tự, dựng tăng dần, mô hình ống kính OPENCV.
Ra work/colmap/sparse/<k> và bản lớn nhất ở work/dataset/sparse."""
import pycolmap, time, pathlib, os, glob
W = pathlib.Path('work/colmap'); W.mkdir(parents=True, exist_ok=True); db = W / 'colmap.db'; out = W / 'sparse'; out.mkdir(exist_ok=True)
IMG = 'work/dataset/images'
if db.exists(): db.unlink()
os.makedirs(W / 'cmask', exist_ok=True)
for f in glob.glob('work/dataset/masks/*.png'):
    d = str(W / 'cmask') + '/' + os.path.basename(f)[:-4] + '.jpg.png'
    if not os.path.exists(d): os.symlink(os.path.abspath(f), d)
t = time.time()
ro = pycolmap.ImageReaderOptions(); ro.camera_model = os.environ.get('CAM_MODEL', 'OPENCV');   # SIMPLE_RADIAL: điểm ảnh vuông (khuyên dùng từ v22, xem EXPERIMENTS)
ro.mask_path = str(W / 'cmask')
eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 6000; eo.max_image_size = 1600; eo.num_threads = 2
pycolmap.extract_features(db, IMG, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, extraction_options=eo)
print('trích đặc trưng', round(time.time() - t), 's', flush=True); t = time.time()
po = pycolmap.SequentialPairingOptions(); po.overlap = 15; po.quadratic_overlap = True
pycolmap.match_sequential(db, pairing_options=po)
print('ghép cặp', round(time.time() - t), 's', flush=True); t = time.time()
op = pycolmap.IncrementalPipelineOptions(); op.num_threads = 2
op.ba_refine_principal_point = os.environ.get('REFINE_PP', '1') == '1'   # REFINE_PP=0 nếu tâm ảnh trôi
recs = pycolmap.incremental_mapping(db, IMG, out, options=op)
print('dựng', round(time.time() - t), 's', flush=True)
for k, r in recs.items(): print(k, r.summary())
# mô hình lớn nhất → work/dataset/sparse cho các bước sau (và cho Brush)
import shutil
k = max(recs, key=lambda k: recs[k].num_reg_images()); dst = pathlib.Path('work/dataset/sparse'); shutil.rmtree(dst, ignore_errors=True); recs[k].write(str(dst.mkdir(parents=True) or dst))
print('chọn mô hình', k, recs[k].num_reg_images(), 'khung →', dst)
