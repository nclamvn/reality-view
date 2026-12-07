#!/usr/bin/env bash
# Video gốc cho chế độ "Trên dưới": cùng đoạn với khung hình dựng, 1600×900, 30 khung/giây, nén để ≤ 15 MB (giới hạn tệp của artifact).
# Không đưa vào kho git: video thuộc người quay. Chạy xong, trang tự dùng nhờ viewer/media.json.
# Dùng: pipeline/16_video.sh input/recording.mov [bắt_đầu_s=3.567] [thời_lượng_s=66.6] [crop=3456:1944:0:112]
set -euo pipefail
IN=${1:?thiếu tệp video}; START=${2:-3.567}; DUR=${3:-66.6}; CROP=${4:-3456:1944:0:112}
ffmpeg -v error -y -ss "$START" -t "$DUR" -i "$IN" -an -vf "fps=30,crop=$CROP,scale=1600:900:flags=lanczos,hqdn3d=1.5:1.5:4:4" \
  -c:v libx264 -preset slow -crf 30 -tune film -pix_fmt yuv420p -g 60 -movflags +faststart viewer/real.mp4
echo '{"video": "real.mp4"}' > viewer/media.json
ls -la viewer/real.mp4
