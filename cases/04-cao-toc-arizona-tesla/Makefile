# Dây chuyền dựng cao tốc Pháp Vân – Cầu Giẽ (ca 03, cùng mã với ca 02; khác biệt nằm ở case.json và các biến dưới). Chạy từ thư mục này.
# make all VIDEO=input/recording.mov   : từ video tới trang xem (bước 11 cần máy có GPU và Brush)
# make post                            : chỉ chạy lại các bước sau SfM và huấn luyện (vài phút)
# make test · make measure V=v_moi · make serve
VIDEO ?= input/recording.mov
START ?= 10
DUR   ?= 43.5
CROP  ?= 3456:1944:0:112
OSM_NAME ?= Đường cao tốc Pháp Vân - Cầu Giẽ
LAT0 ?= 20.96552
LON0 ?= 105.84918
V ?= v_moi
FR ?= 40,80,120,160,200,240
PY = python3

.PHONY: all frames masks sfm exposure osm align road barrier forest train splat vehicles tiles video post gates test measure measure-ho holdout flicker vehicle-sheet serve clean-work

all: frames masks sfm exposure align road barrier forest train splat vehicles tiles gates

frames:   ; pipeline/01_frames.sh $(VIDEO) $(START) $(DUR) $(CROP)
masks:    ; $(PY) pipeline/02a_static_mask.py && $(PY) pipeline/14_track.py detect && $(PY) pipeline/02_masks.py
sfm:      ; $(PY) pipeline/03_sfm.py
exposure: ; $(PY) pipeline/03b_exposure.py --write-images && cp work/exposure.json viewer/exposure.json
osm:      ; $(PY) pipeline/04a_osm_route.py work/osm/map.osm "$(OSM_NAME)" $(LAT0) $(LON0) 8000 work/osm/route.json
align:    ; $(PY) pipeline/04b_align.py && $(PY) pipeline/gates.py align
road:     ; $(PY) pipeline/05_road_mosaic.py && $(PY) pipeline/06_road_band.py && $(PY) pipeline/07_road_edges.py && $(PY) pipeline/08_road_clean.py
barrier:  ; $(PY) pipeline/09_barrier.py
forest:   ; $(PY) pipeline/10_forest_edge.py && $(PY) pipeline/10b_sky.py
train:    ; pipeline/11_train_splat.sh
splat:    ; $(PY) pipeline/12_filter_splats.py work/splat/r12k.ply work/splat/r12kf.ply && node pipeline/13_to_spz.js work/splat/r12kf.ply viewer/scene.wasm 3
vehicles: ; $(PY) pipeline/14_track.py all && $(PY) pipeline/15_vehicles.py && $(PY) tools/vehicle_sheet.py
# tờ kiểm xe: work/seg/vehicle_sheet_*.jpg. Xem từng xe, ghi xe giả vào pipeline/vehicles_review.json rồi chạy lại bước 15 TRƯỚC KHI ĐĂNG
vehicle-sheet: ; $(PY) pipeline/15_vehicles.py && $(PY) tools/vehicle_sheet.py
tiles:    ; $(PY) pipeline/16_tiles.py
video:    ; pipeline/17_video.sh $(VIDEO) $(START) $(DUR) $(CROP)
gates:    ; $(PY) pipeline/gates.py align && $(PY) pipeline/gates.py sizes

# sau khi đã có work/dataset (khung, mặt nạ, sparse), work/splat/r12k.ply và work/seg/tracks_c12.json
post: align road barrier forest splat
	$(PY) pipeline/15_vehicles.py && $(PY) pipeline/16_tiles.py && $(MAKE) gates

test:     ; node tests/governor.test.mjs && node tools/smoke.js
measure:  ; FR=$(FR) node measure/measure.js $(V) "" && $(PY) measure/score.py $(V) && $(PY) pipeline/gates.py scores $(V)

# Chấm điểm khách quan: dựng lại mặt đường, dải phân cách và splat KHÔNG dùng khung i % 10 == 0 (Brush --eval-split-every 10 giữ đúng các khung này),
# vào work/ho/viewer, rồi đo trên 5 khung đó. Cần work/splat/r12k_ho.ply (lượt huấn luyện giữ khung). Sau đó chạy lại `make post` cho bản đăng.
holdout:
	rm -rf work/ho && mkdir -p work/ho && cp -r viewer work/ho/viewer && ln -s .. work/ho/work && ln -s ../../pipeline work/ho/pipeline && ln -s ../../case.json work/ho/case.json
	cd work/ho && HOLDOUT=10 $(PY) pipeline/05_road_mosaic.py && $(PY) pipeline/06_road_band.py && $(PY) pipeline/07_road_edges.py && $(PY) pipeline/08_road_clean.py && HOLDOUT=10 $(PY) pipeline/09_barrier.py && HOLDOUT=10 $(PY) pipeline/10b_sky.py
	$(PY) pipeline/12_filter_splats.py work/splat/r12k_ho.ply work/splat/r12kf_ho.ply && node pipeline/13_to_spz.js work/splat/r12kf_ho.ply work/ho/viewer/scene.wasm 3
	cd work/ho && $(PY) pipeline/16_tiles.py
measure-ho: ; RV_ROOT=work/ho/viewer FR=$(FR) node measure/measure.js $(V)_ho "" && $(PY) measure/score.py $(V)_ho
# chập chờn theo thời gian: 40 khung liền nhau, so với sàn của chính video thật
flicker:  ; FR=$$(seq -s, 120 159) node measure/measure.js $(V)_seq "" && $(PY) measure/flicker.py $(V)_seq
serve:    ; node tools/serve.js 8767
