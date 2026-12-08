# Dây chuyền dựng xa lộ Loop 202, Arizona (ca 04) từ một bản ghi màn hình Tesla FSD. Cùng mã với ca 02/03; khác biệt nằm ở case.json và các bước riêng dưới đây:
#   04s (tốc độ in trên màn hình → quãng đường mét), 03o (tư thế camera từ đo đường + hình học cực tuyến, thay SfM tăng dần), 03d (điểm khởi tạo mặt đường).
# make all VIDEO=input/tesla.mp4   : từ video tới trang xem (bước train cần máy có GPU và Brush)
# make post                        : chỉ chạy lại các bước sau khi đã có splat (vài phút)
# make test · make measure V=v_moi · make serve
VIDEO ?= input/tesla.mp4
V ?= v_moi
FR ?= 30,90,150,210,270,330
PY = python3

.PHONY: all frames masks speed sfm exposure align road init sky train splat vehicles tiles video post gates test measure measure-ho holdout flicker smooth objects film ego vehicle-sheet serve calib

all: frames masks speed sfm exposure align road init sky train splat vehicles tiles gates

# video 36 khung/giây, lấy mỗi khung thứ ba (12 khung/giây), 1600×900
frames:   ; mkdir -p work/dataset/images && ffmpeg -v error -y -i $(VIDEO) -vf "select='not(mod(n\,3))',scale=1600:900:flags=lanczos" -vsync vfr -q:v 2 work/dataset/images/f_%04d.jpg
masks:    ; $(PY) pipeline/02a_static_mask.py && $(PY) pipeline/14_track.py detect && $(PY) pipeline/02_masks.py
speed:    ; $(PY) pipeline/04s_speed_ocr.py
calib:    ; $(PY) tools/lane_calib.py 1 120 && $(PY) tools/lane_calib.py 100 220 && $(PY) tools/lane_calib.py 200 320   # cần align.json của một lượt dựng thô; kết quả ghi tay vào case.json (focal_px)
sfm:      ; $(PY) pipeline/03o_odo_pose.py
exposure: ; $(PY) pipeline/03b_exposure.py --write-images && cp work/exposure.json viewer/exposure.json
align:    ; cp case.json viewer/case.json && $(PY) pipeline/04b_align.py && $(PY) pipeline/gates.py align
road:     ; $(PY) pipeline/05_road_mosaic.py && $(PY) pipeline/06_road_band.py
init:     ; $(PY) pipeline/03d_init_points.py 0.3 work/dataset_eq && $(PY) pipeline/03d_init_points.py 0.5 work/dataset_eq_b --dome
sky:      ; $(PY) pipeline/10b_sky.py
# hai lượt huấn luyện (A: SfM + mặt đường, B: thêm vòm xa), mỗi lượt một bản đủ khung và một bản giữ khung; bước splat ghép A và B theo quãng đường
train:    ; pipeline/11_train_splat.sh && RUN=b pipeline/11_train_splat.sh && HOLDOUT=10 pipeline/11_train_splat.sh && RUN=b HOLDOUT=10 pipeline/11_train_splat.sh
# vật dựng lại (bước 08: giá biển, biển, quảng cáo nướng từ video; cột đèn, cột điện) và dải chân trời (10c); cần trước bước splat để 12b bỏ splat cũ ở chỗ các vật
objects:  ; $(PY) pipeline/08_cards.py && $(PY) pipeline/10c_horizon.py
splat:    objects
	$(PY) pipeline/12a_merge_runs.py work/splat/r12k.ply work/splat/r12k_b.ply work/splat/r12kf.ply && $(PY) pipeline/12b_cut_objects.py work/splat/r12kf.ply work/splat/r12kfc.ply && node pipeline/13_to_spz.js work/splat/r12kfc.ply viewer/scene.wasm 3
vehicles: ; $(PY) pipeline/14_track.py track && $(PY) pipeline/15_vehicles.py && $(PY) tools/vehicle_sheet.py
# tờ kiểm xe: work/seg/vehicle_sheet_*.jpg. Xem từng xe, ghi xe giả (bo) hoặc quỹ đạo đo tay (sua) vào pipeline/vehicles_review.json rồi chạy lại bước 15 TRƯỚC KHI ĐĂNG
vehicle-sheet: ; $(PY) pipeline/15_vehicles.py && $(PY) tools/vehicle_sheet.py
tiles:    ; $(PY) pipeline/16_tiles.py && $(PY) pipeline/07_road_paint.py
video:    ; ffmpeg -v error -y -i $(VIDEO) -an -vf "fps=30,scale=1600:900:flags=lanczos" -c:v libx264 -preset medium -crf 30 -pix_fmt yuv420p -g 60 -movflags +faststart viewer/real.mp4 && echo '{"video": "real.mp4"}' > viewer/media.json
gates:    ; $(PY) pipeline/gates.py align && $(PY) pipeline/gates.py sizes

# sau khi đã có work/dataset (khung, mặt nạ, sparse), work/splat/r12k.ply và work/seg/tracks_c12.json
post: align road sky splat
	$(PY) pipeline/15_vehicles.py && $(PY) pipeline/16_tiles.py && $(PY) pipeline/07_road_paint.py && $(MAKE) gates

test:     ; node tests/governor.test.mjs && node tools/smoke.js
measure:  ; FR=$(FR) node measure/measure.js $(V) "" && $(PY) measure/score.py $(V) && $(PY) pipeline/gates.py scores $(V)

# Chấm điểm khách quan: dựng lại mặt đường, dải phân cách và splat KHÔNG dùng khung i % 10 == 0 (Brush --eval-split-every 10 giữ đúng các khung này),
# vào work/ho/viewer, rồi đo trên 5 khung đó. Cần work/splat/r12k_ho.ply (lượt huấn luyện giữ khung). Sau đó chạy lại `make post` cho bản đăng.
holdout:
	rm -rf work/ho && mkdir -p work/ho && cp -r viewer work/ho/viewer && ln -s .. work/ho/work && ln -s ../../pipeline work/ho/pipeline && ln -s ../../case.json work/ho/case.json
	cd work/ho && HOLDOUT=10 $(PY) pipeline/05_road_mosaic.py && $(PY) pipeline/06_road_band.py && HOLDOUT=10 $(PY) pipeline/10b_sky.py
	cd work/ho && $(PY) pipeline/16_tiles.py && HOLDOUT=10 $(PY) pipeline/07_road_paint.py && HOLDOUT=10 $(PY) pipeline/08_cards.py && HOLDOUT=10 $(PY) pipeline/10c_horizon.py
	$(PY) pipeline/12a_merge_runs.py work/splat/r12k_ho.ply work/splat/r12k_b_ho.ply work/splat/r12kf_ho.ply
	cd work/ho && $(PY) pipeline/12b_cut_objects.py work/splat/r12kf_ho.ply work/splat/r12kfc_ho.ply
	node pipeline/13_to_spz.js work/splat/r12kfc_ho.ply work/ho/viewer/scene.wasm 3
measure-ho: ; RV_ROOT=work/ho/viewer FR=$(FR) node measure/measure.js $(V)_ho "" && $(PY) measure/score.py $(V)_ho
# chập chờn theo thời gian: 40 khung liền nhau, so với sàn của chính video thật
flicker:  ; FR=$$(seq -s, 150 189) node measure/measure.js $(V)_seq "" && $(PY) measure/flicker.py $(V)_seq
# độ liền mạch của chế độ Tự lái: đi hết tuyến theo bước thời gian đều, tìm chỗ hình đổi đột ngột (xe hiện ra, cảnh nhảy)
ST0 ?= 0
ST1 ?= 29.8
SFPS ?= 12
# đi trọn video bằng tools/render.js (một lần dựng cho mỗi ảnh, đồng hồ ảo), ảnh 480×270, rồi chấm điểm giật theo từng giây
smooth:   ; rm -rf work/cont/$(V) && SIZE=480x270 K=1 node tools/render.js work/cont/$(V) $(ST0) $(ST1) $(SFPS) && DT=$$(python3 -c 'print(1/$(SFPS))') T0=$(ST0) $(PY) tools/continuity.py $(V)
# phim dựng: trọn video, 30 khung/giây, 1280×720, 4 khung con mỗi khung (nhoè chuyển động)
# xe mình: tải mẫu gốc (Objaverse uid dbde4520ae074db2985de722c494c3de, CC BY 4.0) vào EGO_SRC rồi chuẩn bị bằng Python có bpy (BPY)
BPY ?= python3
EGO_SRC ?= work/ego_src.glb
ego:      ; [ -f $(EGO_SRC) ] || $(PY) -c "import objaverse, shutil; u = 'dbde4520ae074db2985de722c494c3de'; shutil.copy(objaverse.load_objects([u])[u], '$(EGO_SRC)')"; $(BPY) pipeline/17_ego_car.py -- $(EGO_SRC) viewer/ego.wasm
film:     ; SIZE=1280x720 K=4 node tools/render.js work/film 0 "" 30 && ffmpeg -y -loglevel error -framerate 30 -i work/film/%05d.jpg -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -movflags +faststart viewer/film.mp4
serve:    ; node tools/serve.js 8767
