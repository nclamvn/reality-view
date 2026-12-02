# Ca 03 · Cao tốc Pháp Vân – Cầu Giẽ

Ca kiểm chứng phương pháp: một video khác, đường khác, đông xe hơn, chạy **cùng mã** với ca 02. Mọi khác biệt giữa hai ca nằm trong `case.json` và vài biến đầu `Makefile`.

![Tự lái: camera ảo bám đuôi, xe giao thông thật phát lại đúng làn](../../docs/img/phap_van_tu_lai.jpg)

| | Ca 02 | Ca 03 |
|---|---|---|
| Tuyến | Phan Thiết – Dầu Giây, Đồng Nai | Pháp Vân – Cầu Giẽ, Hà Nội (đường dẫn vào cao tốc) |
| Bối cảnh | rừng cao su, ít xe | đô thị, nhà cao tầng, cầu vượt, cầu cạn, nhiều xe |
| Video dùng | 66 s, 400 khung | 43,5 s, 261 khung (video gốc có chỗ cắt dựng ở khung 262) |
| Ống kính | góc thường | góc rộng, camera ngửa lên ~24° so với hướng đi |
| Che khung | không có taplo | taplo, logo kênh góc dưới |
| Rừng sinh bù | bật | tắt (hai bên là nhà và cây thật) |
| Xe thật phát lại | 12 | 21 (sau cổng bằng chứng và duyệt tay) |

## Kết quả

Đo trên 6 khung **không có trong dữ liệu học** (khung 40, 80, …, 240; Brush giữ lại mỗi khung thứ 10), ở đúng tư thế camera thật, bỏ vùng có xe và taplo.

| | PSNR | SSIM | Khớp cạnh | LPIPS ↓ |
|---|---|---|---|---|
| Ca 02 (tham chiếu, 5 khung giữ lại) | 22,11 | 0,798 | | 0,375 |
| Ca 03 lần đo đầu (trời và nền đất còn của ca 02) | 16,49 | 0,696 | 0,582 | 0,451 |
| Ca 03 sau khi trời, nền đất theo `case.json` | 20,63 | 0,722 | 0,645 | 0,410 |
| **Ca 03 bản đăng** (quỹ đạo nối lại, 24000 bước, trần 620 nghìn splat) | **20,63** | **0,727** | **0,691** | **0,382** |

Theo vùng (bản đăng): trời 23,4 dB, mặt đường 24,8 dB, nhà 19,3 dB, cây 19,7 dB. Hàng thứ ba đo khi các bước dựng giữ lại còn chạy với dải ngang mặt đường của ca 02 (lỗi `make holdout` không thấy `case.json`, đã sửa); hàng cuối đo đúng.

![Khung giữ lại: video gốc bên trái, cảnh dựng bên phải](../../docs/img/phap_van_giu_lai.jpg)

Kém ca 02 khoảng 1,5 dB. Lý do nằm ở dữ liệu nhiều hơn ở mã: camera ngửa nên mặt đường chỉ chiếm dải hẹp phía dưới (và bị taplo che một phần), cây sát đường lướt qua nhanh ở tốc độ thấp, xe tải che nửa khung trong vài giây.

## Những gì phải làm thêm để chạy được video mới

Ghi lại đúng chỗ phương pháp còn phụ thuộc vào video đầu tiên. Mỗi mục là một tham số trong `case.json` hoặc một bước tự động mới; mặc định giữ nguyên ca 02 (đã kiểm: vết xe, neo bản đồ của ca 02 không đổi).

**Hình học camera**
- **Hộp của chính xe quay.** RT-DETR nhận taplo là xe con, hộp phủ hết bề ngang và dưới gầm cầu cao tới nửa khung: mặt nạ che mất nửa ảnh, SfM đứt ở đó. Bước 02 và 14 bỏ hộp rộng hơn 80% khung chạm mép dưới.
- **Chỗ cắt dựng trong video.** Khung 262 nhảy sang đoạn đường khác. Dùng đoạn liền trước chỗ cắt.
- **Tiêu cự không quan sát được.** Xe chỉ chạy thẳng về trước nên SfM để tự do thì tiêu cự trôi (fx 2028, fy 897 mà vẫn khớp đủ khung). `tools/focal_sweep.py` dựng một đoạn ngắn với từng tiêu cự chốt cứng; chọn 550 điểm ảnh, ống RADIAL, `REFINE_F=0`. Thử OPENCV_FISHEYE thì hỏng (COLMAP coi mọi cặp mắt cá không có tiêu cự ban đầu là suy biến; đã sửa thứ tự trong `03_sfm.py` nhưng ống mắt cá vẫn không dựng được).
- **Đoạn nối yếu.** Xe tải đi sát bên phải che gần nửa khung ở khung 140–148: quỹ đạo nhảy 4,4 m theo chiều đứng, xe ảo chui xuống mặt đường. `03_sfm.py EXTRA=` thêm 36 khung 18/giây ở đoạn đó chỉ để nối, bỏ ra trước khi ghi. Còn lắc ±1,2 m (cổng `jump_max_m` 1,5 m của ca này; ca 02 lắc 0,06 m). Cổng liền mạch quỹ đạo mới trong `gates.py align` bắt được lỗi này.

**Neo bản đồ và phơi sáng**
- **Neo bản đồ tự quét** theo dải tốc độ `v_kmh` (`04b_align.py`). Một phần ba đầu đoạn là đường dẫn chưa vào tuyến cao tốc trên OSM, nên khớp yếu hơn ca 02 (sai số góc 6°, tỉ lệ có thể lệch tới ~10%). Cổng tốc độ và lệch tuyến vẫn đạt.
- **Nghiêng ngang** (`up_mode: plane_noroll`): đường lên cầu cạn trong lúc cong làm mặt phẳng quỹ đạo nghiêng 4,1°; camera gắn taplo không nghiêng ngang nên bỏ thành phần đó.
- **Phơi sáng trôi sau gầm cầu** (`exposure_hp_s`): bỏ phần trôi chậm hơn 8 s.
- **Tuyến OSM đứt đoạn, bản đồ tải theo ô** qua API chính của OpenStreetMap.

**Mặt đường, trời, xe**
- **Mặt cắt ngang theo ca**: dải dựng mặt đường `road_lat`, vị trí dải phân cách `median_lat`, mép phải là tường chống ồn không phải cỏ (`grass_edge`), mép trái có thể là cỏ (`grass_left`), vạch đứt `dash_lat` và chỉ vẽ nét có bằng chứng (`dash_min_contrast`), cao dải `barrier_h`.
- **Trời và nền đất**: camera ngửa nên toàn cảnh trời cần tới 85° (`sky_el1`); trời u ám đo từ video (`sky_rgb`) thay trời xanh vẽ sẵn; nền ngoài mặt đường màu xám (`ground_rgb`). Riêng thay đổi này nâng điểm giữ lại từ 16,5 lên 20,6 dB.
- **Xe**: tốc độ khi vết ngắn (`vehicle_v_ms`), ngưỡng vết chậm (`min_vehicle_kmh`, đường đông chạy 25–55 km/h), tắt gom tay xe ngược chiều (`opposite_group`, nó bắt nhầm xe phía trước khi đường cong), đặt xe đo lệch ra ngoài lòng đường vào làn gần nhất (`clamp_lat`). Duyệt tay trên tờ kiểm: bỏ 7 xe (ở nhánh đường khác, sau hộ lan, xe máy, đốm sáng trên đuôi xe tải), ghi lý do trong `pipeline/vehicles_review.json`.
- **Mẫu xe giao thông**: xe phổ thông thật (sedan, SUV, hatchback, bán tải, xe tải thùng) thay cho mẫu xe ý tưởng giống xe chính; chọn theo loại xe và mã vết, dài đúng cỡ, sơn theo màu đo trong video. Mẫu CC BY 4.0 từ Sketchfab qua Objaverse, ghi công trong `viewer/veh/credits.json`.
- **Trần số splat** (`max_splats`): lượt 24000 bước ra 939 nghìn splat, 22 MB; giữ 620 nghìn splat đóng góp nhiều nhất thì 14,7 MB, điểm giữ lại gần như không đổi (20,64 → 20,63 dB).

## Tái lập

```bash
make frames VIDEO=… && make masks && \
  CAM_MODEL=RADIAL CAM_PARAMS=550,800,450,0,0 CAM_PRIOR=0 REFINE_PP=0 REFINE_F=0 EXTRA=work/extra python3 pipeline/03_sfm.py
make exposure osm align road barrier forest      # huấn luyện trên máy có GPU (Brush, 24000 bước), rồi:
make splat vehicles tiles gates
make holdout && make measure-ho V=…              # điểm khách quan
```

`work/extra` là khung 18/giây của giây 32,2–35,2 trong bản ghi (khung 134–152), kèm mặt nạ (chạy `14_track.py detect` và `02_masks.py` trên riêng các khung đó).

## Nguồn

- **Đầu vào:** bản ghi màn hình video YouTube "Cách đi cao tốc Pháp Vân – Cầu Giẽ – Ninh Bình" của kênh Lê Huy Vlog (3/2025), đoạn từ phút 4:58, 43,5 giây. Chỉ dùng cho nghiên cứu; video không có trong kho.
- **Bản đồ:** © những người đóng góp OpenStreetMap (ODbL).
- **Mẫu xe:** xem `viewer/veh/credits.json` và [THIRD_PARTY](../../docs/THIRD_PARTY.md).
