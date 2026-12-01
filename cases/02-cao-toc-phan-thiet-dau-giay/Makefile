# Dây chuyền dựng cao tốc Phan Thiết – Dầu Giây. Chạy từ thư mục này.
# make all VIDEO=input/recording.mov   : từ video tới trang xem (bước 11 cần máy có GPU và Brush)
# make post                            : chỉ chạy lại các bước sau SfM và huấn luyện (vài phút)
# make test · make measure V=v_moi · make serve
VIDEO ?= input/recording.mov
START ?= 3.567
DUR   ?= 66.6
CROP  ?= 3456:1944:0:112
OSM_NAME ?= Đường cao tốc Phan Thiết - Dầu Giây
LAT0 ?= 10.839051
LON0 ?= 107.1480506
V ?= v_moi
PY = python3

.PHONY: all frames masks sfm osm align road barrier forest train splat vehicles tiles video post gates test measure serve clean-work

all: frames masks sfm align road barrier forest train splat vehicles tiles gates

frames:   ; pipeline/01_frames.sh $(VIDEO) $(START) $(DUR) $(CROP)
masks:    ; $(PY) pipeline/02_masks.py
sfm:      ; $(PY) pipeline/03_sfm.py
osm:      ; $(PY) pipeline/04a_osm_route.py work/osm/map.osm "$(OSM_NAME)" $(LAT0) $(LON0) 8000 work/osm/route.json
align:    ; $(PY) pipeline/04b_align.py && $(PY) pipeline/gates.py align
road:     ; $(PY) pipeline/05_road_mosaic.py && $(PY) pipeline/06_road_band.py && $(PY) pipeline/07_road_edges.py && $(PY) pipeline/08_road_clean.py
barrier:  ; $(PY) pipeline/09_barrier.py
forest:   ; $(PY) pipeline/10_forest_edge.py
train:    ; pipeline/11_train_splat.sh
splat:    ; $(PY) pipeline/12_filter_splats.py work/splat/r12k.ply work/splat/r12kf.ply && node pipeline/13_to_spz.js work/splat/r12kf.ply viewer/scene.wasm 3
vehicles: ; $(PY) pipeline/14_track.py && $(PY) pipeline/15_vehicles.py
tiles:    ; $(PY) pipeline/16_tiles.py
video:    ; pipeline/17_video.sh $(VIDEO) $(START) $(DUR) $(CROP)
gates:    ; $(PY) pipeline/gates.py align && $(PY) pipeline/gates.py sizes

# sau khi đã có work/dataset (khung, mặt nạ, sparse), work/splat/r12k.ply và work/seg/tracks_c12.json
post: align road barrier forest splat
	$(PY) pipeline/15_vehicles.py && $(PY) pipeline/16_tiles.py && $(MAKE) gates

test:     ; node tests/governor.test.mjs && node tools/smoke.js
measure:  ; FR=40,120,200,280,360 node measure/measure.js $(V) "" && $(PY) measure/score.py $(V) && $(PY) pipeline/gates.py scores $(V)
serve:    ; node tools/serve.js 8767
