# Ca 02 · Cao tốc Phan Thiết – Dầu Giây

2 km cao tốc (đoạn Xuân Quế, Đồng Nai) dựng lại từ **một video 66 giây** quay qua kính lái. Kết quả là một trang web chạy trên trình duyệt, gồm:
- cảnh 3D Gaussian Splatting;
- mặt đường và dải phân cách là lưới đo được, vân lấy từ video;
- xe thật phát lại đúng làn, đúng lúc;
- trời ghép từ chính video, đổi theo từng quãng đường;
- phơi sáng thay đổi theo đúng camera thật;
- camera ảo bám đuôi, xoay và zoom được;
- chế độ **Trên dưới**: video gốc ở trên để so sánh.

| Chỉ số | Giá trị |
|---|---|
| Độ giống trên khung **không có trong dữ liệu học** (5 khung) | PSNR 22,11 dB, SSIM 0,798, LPIPS 0,375 |
| Độ giống trên khung học (để so với lịch sử) | xem `measure/history.json` |
| Khung hình | 8,3 ms (p95 8,8; GPU 5,4 ms) trên M1 Max, Chrome, 3338×1792 điểm ảnh |
| Splat sau lọc | 467.624 (spz 9,2 MB), học trên ảnh đã cân phơi sáng |
| Neo bản đồ | OpenStreetMap, sai số góc 0,77°, quỹ đạo lệch tuyến 2,66 m, tốc độ suy ra 109 km/h. Kiểm độc lập bằng MapAnything: quãng 125,8 m, lệch 0,03% |

## Chạy trang xem

```bash
npm install            # playwright, chỉ cần cho đo và kiểm thử
make serve             # http://localhost:8767/
```

`viewer/` là trang sẵn sàng đăng: không cần build. `tools/serve.js` bọc khung HTML và hỗ trợ tua video.

Tham số trang:

| Tham số | Tác dụng |
|---|---|
| `?m=drive&hold=1&t=20` | Tự lái, dừng ở giây 20 |
| `?split=1` | Bật bố cục Trên dưới |
| `?cmp=200` | Camera đúng tư thế camera thật ở khung 200 |
| `?foff=9&ths=0.78` | Khoảng lùi và chiều cao rừng sinh bù |
| `?br=250` | Bán kính đảo thực tại (m); 74 là kiểu cũ |
| `?w=0` | Tắt rừng sinh bù |
| `?ex=0` | Tắt phơi sáng theo camera thật |
| `?sang=1.5` | Độ sáng hiển thị của cảnh (1 là như ảnh dựng gốc); không áp lên xe, không ảnh hưởng chế độ đo |
| `?xect=1.18` | Độ tương phản của xe (xe mình và xe thật) |
| `?xemask=0` | Tắt mặt nạ xe: nâng sáng áp lên cả xe như bản trước |
| `?skypano=0` | Dùng trời vẽ bằng shader thay cho trời ghép từ video |
| `?aa=1` | Bật MSAA |
| `?pr=1` | Khoá tỉ lệ điểm ảnh |
| `?gov=0` | Tắt bộ điều tốc |
| `?post=0` | Tắt hậu kỳ |
| `?nosplat=1` | Ẩn cảnh splat |

Bấm vào cảnh rồi nhấn phím **B** để ra bảng hiệu năng trên máy đang mở.

## Chạy dây chuyền

```bash
pip install -r requirements.txt
make frames VIDEO=input/recording.mov    # 01 tách khung
make masks sfm exposure align            # 02–04 mặt nạ, SfM, cân phơi sáng, neo OSM (+ cổng tốc độ)
make train                               # 11 Brush, cần GPU (~35 phút trên M1 Max); HOLDOUT=10 cho lượt giữ khung
make vehicles                            # 14–15 xe thật (RT-DETRv2, ~70 phút trên CPU 2 luồng) + tờ kiểm xe
#   → xem work/seg/vehicle_sheet_*.jpg, ghi xe giả vào pipeline/vehicles_review.json, chạy make vehicle-sheet lại
make post                                # 04–16 mọi bước còn lại (~4 phút), chạy lại bao nhiêu lần cũng được
make test                                # bộ điều tốc (9 máy giả lập) + đi qua mọi chế độ của trang
make measure V=v_moi                     # đo trên khung học + cổng PSNR
make holdout && make measure-ho V=v_moi  # dựng bản không dùng khung giữ lại, đo khách quan
make flicker V=v_moi                     # chập chờn theo thời gian so với video thật
```

Kiểm chứng tái lập: ở v21, chạy `make post` trên dữ liệu trung gian của POC cho ra mọi tệp dữ liệu **trùng từng byte** với bản đã đăng. Bản v22 được dựng bằng chính `make post`.

| Bước | Tệp | Việc |
|---|---|---|
| 01 | `01_frames.sh` | 6 khung/giây, cắt giao diện trình phát, 1600×900 |
| 02 | `02_masks.py` | Mặt nạ tĩnh (taplo, logo) và động (RT-DETRv2 che mọi xe; `DET=yolo` tuỳ chọn) |
| 03 | `03_sfm.py` | pycolmap, OPENCV (`CAM_MODEL=SIMPLE_RADIAL` cho điểm ảnh vuông), ghép cặp tuần tự; chọn mô hình lớn nhất |
| 03b | `03b_exposure.py` | Phơi sáng từng khung bằng luồng quang học; ảnh đã cân cho huấn luyện và ghép |
| 04 | `04a_osm_route.py`, `04b_align.py` | Tuyến OSM; tỉ lệ mét từ khớp hồ sơ góc quay; trục lên từ mặt phẳng quỹ đạo |
| 05–08 | `05_road_mosaic.py` … `08_road_clean.py` | Ảnh ghép mặt đường (có méo ống kính), lòng đường, mép nhựa/cỏ, xoá cỏ lem, vạch đứt sắc |
| 09 | `09_barrier.py` | Dải phân cách mặt cắt F, cao 1,3 m, vân nướng từ 6 khung |
| 10 | `10_forest_edge.py` | Bìa rừng và chiều cao tán từ đám mây điểm |
| 10b | `10b_sky.py` | Trời ghép từ video: một tấm chung và 11 tấm theo đoạn 6 s |
| 11 | `11_train_splat.sh` | Brush 12.000 bước |
| 12–13 | `12_filter_splats.py`, `13_to_spz.js` | Lọc splat theo mét (9 lớp bỏ; lớp 10 lọc lơ lửng có sẵn nhưng tắt), nén spz |
| 14–15 | `14_track.py`, `15_vehicles.py` | RT-DETRv2 + bộ bám vết hai lượt; chiếu tia xuống mặt đường; `s = b + v·t`; cổng bằng chứng (≥ 6 lần thấy, độ tin ≥ 0,5, không trùng) |
| duyệt | `tools/vehicle_sheet.py`, `pipeline/vehicles_review.json` | Tờ ảnh cắt từng xe từ video; người duyệt ghi xe giả trước khi đăng (`make vehicle-sheet`) |
| 16 | `16_tiles.py` | Ô ảnh 125 m (≤ 4096 điểm ảnh) |
| 17 | `17_video.sh` | Video gốc cho Trên dưới (≤ 15 MB, không vào git) |
| cổng | `gates.py` | `align`, `scores`, `sizes` |

## Video so sánh

Video gốc thuộc người quay, nên không có trong kho. Khi có tệp ghi màn hình, chạy `make video VIDEO=…`. Lệnh này ghi `viewer/real.mp4` và đặt `viewer/media.json` thành `{"video": "real.mp4"}`.

Khi chưa có video, chế độ Trên dưới dùng các tờ khung hình nhỏ có sẵn (`src_*.jpg`, 6 khung/giây).

## Nguồn

- **Đầu vào:** bản ghi màn hình một video YouTube quay cao tốc Phan Thiết – Dầu Giây. Chỉ dùng cho nghiên cứu.
- **Giấy phép thành phần:** xem [`docs/THIRD_PARTY.md`](../../docs/THIRD_PARTY.md).
- **Tài sản:** Ferrari 458 Italia (vicent091036, ví dụ three.js), Car Concept (Eric Chadwick / Khronos, CC BY 4.0), ez-tree (Daniel Greenheck, MIT), Spark (World Labs, MIT), three.js r180 (MIT), OpenStreetMap (ODbL).
