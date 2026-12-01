#!/usr/bin/env bash
# Tách khung hình từ bản ghi video: 6 khung/giây, cắt bỏ giao diện trình phát, thu về 1600×900.
# Dùng: pipeline/01_frames.sh input/recording.mov [bắt_đầu_s=3.567] [thời_lượng_s=66.6] [crop=3456:1944:0:112]
set -euo pipefail
IN=${1:?thiếu tệp video}; START=${2:-3.567}; DUR=${3:-66.6}; CROP=${4:-3456:1944:0:112}
mkdir -p work/dataset/images
ffmpeg -v error -y -ss "$START" -t "$DUR" -i "$IN" -vf "fps=6,crop=$CROP,scale=1600:900:flags=lanczos" -q:v 2 work/dataset/images/f_%04d.jpg
echo "khung: $(ls work/dataset/images | wc -l)"
