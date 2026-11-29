import pycolmap, time, pathlib, sys
root = pathlib.Path("."); db = root / "colmap.db"; out = root / "sparse"; out.mkdir(exist_ok=True)
if db.exists(): db.unlink()
t = time.time()
ro = pycolmap.ImageReaderOptions(); ro.camera_model = "OPENCV"
eo = pycolmap.FeatureExtractionOptions(); eo.sift.max_num_features = 4096; eo.max_image_size = 1600; eo.num_threads = 2
pycolmap.extract_features(db, "frames", camera_mode=pycolmap.CameraMode.SINGLE, reader_options=ro, extraction_options=eo)
print("trích đặc trưng", round(time.time() - t), "s", flush=True); t = time.time()
po = pycolmap.SequentialPairingOptions(); po.overlap = 12; po.quadratic_overlap = True
pycolmap.match_sequential(db, pairing_options=po)
print("ghép cặp", round(time.time() - t), "s", flush=True); t = time.time()
recs = pycolmap.incremental_mapping(db, "frames", out)
print("dựng", round(time.time() - t), "s", flush=True)
for k, r in recs.items(): print(k, r.summary())
