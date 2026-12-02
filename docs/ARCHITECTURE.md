# Kiến trúc

Tài liệu cho người sắp sửa mã: dữ liệu đi qua những đâu, tệp nào sinh ra tệp nào, chỗ nào dễ vỡ. Phương pháp và lý do nằm ở [METHOD.md](METHOD.md), quyết định ở [decisions.md](decisions.md).

## Ba khối

```
video ──► DÂY CHUYỀN (Python + Brush, chạy một lần, vài chục phút) ──► viewer/ (tệp tĩnh) ──► TRANG XEM (trình duyệt, thời gian thực)
                                         │
                                         └──► ĐO (Playwright + Python): ảnh dựng ở đúng tư thế camera thật so với khung video
```

## Dây chuyền: tệp vào, tệp ra

Mọi bước chạy từ thư mục ca (`cases/02-…`), đọc và ghi đường dẫn tương đối. `work/` là dữ liệu trung gian (không vào git, trừ `work/osm/route.json`), `viewer/` là kết quả đăng.

| Bước | Đọc | Ghi |
|---|---|---|
| 01 `01_frames.sh` | video | `work/dataset/images/f_0001.jpg …` (6 khung/giây, 1600×900) |
| 02 `02_masks.py` | images, `pipeline/static_mask.png` | `work/dataset/masks/*.png` (trắng = dùng) |
| 03 `03_sfm.py` | images, masks | `work/colmap/`, `work/dataset/sparse/` |
| 03b `03b_exposure.py` | images, masks | `work/exposure.json`, `work/dataset_eq/images` (+ liên kết masks, sparse) |
| 04a `04a_osm_route.py` | `work/osm/map.osm` | `work/osm/route.json` |
| 04b `04b_align.py` | sparse, route | `viewer/align.json` (ma trận M, tỉ lệ, camera, tư thế từng khung theo mét) |
| 05 `05_road_mosaic.py` | align, dataset_eq, masks | ảnh ghép thô, `work/seg/road_mask.npy`, `viewer/road.json` |
| 06–08 | ảnh ghép, road.json | `viewer/road_*.jpg` sạch, vạch sơn sắc, mép nhựa/cỏ |
| 09 `09_barrier.py` | align, road.json, dataset_eq | `viewer/barrier.json`, `viewer/barrier_*.jpg` |
| 10 `10_forest_edge.py` | sparse, align | `viewer/forest.json` |
| 11 `11_train_splat.sh` | `work/dataset_eq` | `work/splat/r12k.ply` (hoặc `r12k_ho.ply` khi `HOLDOUT=10`) |
| 12 `12_filter_splats.py` | ply, align, masks, road.json | ply đã lọc |
| 13 `13_to_spz.js` | ply đã lọc | `viewer/scene.wasm` (spz) |
| 14 `14_track.py` | images | `work/seg/det_rtdetr.json`, `work/seg/tracks_rtdetr.json` |
| 15 `15_vehicles.py` | tracks, align, road.json | `viewer/vehicles.json` |
| 16 `16_tiles.py` | `road_*.jpg`, `barrier_*.jpg` | cắt lại thành ô 125 m |
| 17 `17_video.sh` | video | `viewer/real.mp4`, `viewer/media.json` (không vào git) |
| cổng `gates.py` | align, scores, viewer/ | dừng với mã 1 khi số vô lý |

Thứ tự phụ thuộc quan trọng: 12 đọc `road_mask.npy` và `road.json` của 05–08, nên đổi mặt đường thì phải lọc splat lại. `make post` chạy đúng thứ tự.

## Trang xem

`viewer/index.html` là một mô-đun ES duy nhất (~100 KB), không build. Các phần chính, theo thứ tự trong tệp:

1. **Nạp dữ liệu.** `align.json` (tư thế khung, camera), `exposure.json` (tuỳ chọn), `road.json`, `barrier.json`, `forest.json`, `vehicles.json`, `media.json`.
2. **Cảnh.** Trời (shader), đất nền, splat (Spark), mặt đường và dải phân cách (ShaderMaterial đọc ô ảnh), rừng sinh bù (ez-tree + ảnh giả), xe thật phát lại theo `s = b + v·t`, xe của người xem (Ferrari).
3. **Camera.** Bốn chế độ: trình diễn, tự lái bám đuôi, trên cao, tự do. Chế độ đo `?cmp=<khung>` đặt camera đúng tư thế và ống kính của camera thật, tắt mọi thứ không thuộc cảnh.
4. **Hậu kỳ.** Một lượt shader trên render target RGBA8 đánh dấu XR (xem decisions Q4). Hệ số phơi sáng của khung đang phát nhân vào đầu lượt này.
5. **Bộ điều tốc** (`governor.js`). Hàm quyết định thuần `govDecide`, có bộ kiểm 9 máy giả lập (`tests/governor.test.mjs`).
6. **Đo hiệu năng.** Phím B: đo nhiều cấu hình, đồng hồ GPU nếu trình duyệt cho.

`window.__rv` mở một số điều khiển cho công cụ đo và kiểm thử (`cmp`, `post`, `setMode` …). `window.__ready` bật khi cảnh đã nạp xong.

## Đo

| Công cụ | Việc |
|---|---|
| `tools/serve.js` | Máy chủ tĩnh bọc khung HTML như nơi đăng, hỗ trợ Range. `RV_ROOT` đổi thư mục trang xem (dùng cho `work/ho/viewer`) |
| `tools/browser.js` | Mở Chromium không màn hình (SwiftShader) |
| `measure/measure.js` | Chụp ảnh dựng ở các khung `FR` vào `work/cmp/<biến thể>/` |
| `measure/score.py` | PSNR, SSIM, SSIM thô, khớp cạnh, LPIPS-VGG theo vùng (mặt đường, cây, nhà, trời), bỏ vùng có xe |
| `measure/flicker.py` | Chập chờn theo thời gian so với sàn của video thật |
| `measure/lpips_vgg.py` | LPIPS-VGG nạp trọng số từ Hugging Face |
| `measure/history.json` | Lịch sử số đo qua các phiên bản |

## Chỗ dễ vỡ

- **Đường dẫn tương đối.** Mọi bước giả định thư mục làm việc là thư mục ca. `make holdout` dựa vào điều này: nó tạo `work/ho/` với `viewer/` riêng và liên kết `work`, `pipeline` về chỗ cũ.
- **Thứ tự khung.** Chỉ số khung là thứ tự tên tệp đã sắp xếp. Brush chọn khung giữ lại theo thứ tự ảnh trong mô hình SfM; hai thứ tự này trùng nhau vì tên tệp đánh số liên tục. Đổi cách đặt tên thì phải kiểm lại.
- **Hệ màu.** Shader mặt đường làm việc trên giá trị tuyến tính sau khi texture sRGB được giải mã. Ngưỡng màu viết theo sRGB sẽ sai (lỗi đã gặp ở v18).
- **Giới hạn 15 MB mỗi tệp** của nơi đăng. Cổng `sizes` kiểm.
