#!/usr/bin/env bash
# Huấn luyện Gaussian Splatting bằng Brush (https://github.com/ArthurBrussee/brush, Apache-2.0), chạy trên máy có GPU (đã dùng: MacBook Pro M1 Max, ~1 giờ mỗi lượt).
# Đầu vào: work/dataset_eq/{images (đã cân phơi sáng, bước 03b), masks, sparse}. Đầu ra: work/splat/r12k.ply → bước 12 lọc thành r12kf.ply.
# HOLDOUT=10: giữ lại mỗi khung thứ 10 (khung 0, 10, 20 …) khỏi huấn luyện để chấm điểm khách quan → work/splat/r12k_ho.ply (dùng cho `make holdout`).
# Dùng: [HOLDOUT=10] pipeline/11_train_splat.sh [đường_dẫn_brush=brush]
set -euo pipefail
BRUSH=${1:-brush}; RUN=${RUN:-}; DS=work/dataset_eq${RUN:+_$RUN}; [ -d "$DS/images" ] || DS=work/dataset   # RUN=b: lượt B (điểm khởi tạo có vòm xa), ra r12k_b*.ply
if [ -n "${HOLDOUT:-}" ]; then OUT=work/splat/ho$RUN; EXTRA="--eval-split-every $HOLDOUT --eval-every 24000 --eval-save-to-disk"; NAME=r12k${RUN:+_$RUN}_ho.ply
else OUT=work/splat/full$RUN; EXTRA=""; NAME=r12k${RUN:+_$RUN}.ply; fi
mkdir -p "$OUT"
"$BRUSH" "$DS" --total-steps 24000 --max-resolution 1600 --max-splats 1500000 --growth-stop-iter 18000 --export-every 24000 --export-path "$OUT" $EXTRA
cp "$OUT/export_24000.ply" "work/splat/$NAME"
