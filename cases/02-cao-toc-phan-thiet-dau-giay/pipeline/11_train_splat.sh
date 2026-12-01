#!/usr/bin/env bash
# Huấn luyện Gaussian Splatting bằng Brush (https://github.com/ArthurBrussee/brush), chạy trên máy có GPU (đã dùng: MacBook Pro M1 Max, ~35 phút).
# Đầu vào: work/dataset/{images,masks,sparse}. Đầu ra: work/splat/export_12000.ply → bước 12 lọc thành r12kf.ply.
# Dùng: pipeline/11_train_splat.sh [đường_dẫn_brush=brush]
set -euo pipefail
BRUSH=${1:-brush}; mkdir -p work/splat
"$BRUSH" work/dataset --total-steps 12000 --max-resolution 1600 --max-splats 900000 --growth-stop-iter 9000 \
  --export-every 4000 --export-path work/splat --eval-every 4000 --eval-save-to-disk
cp work/splat/export_12000.ply work/splat/r12k.ply
