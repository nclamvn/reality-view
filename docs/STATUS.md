# Trạng thái

Cập nhật: 2 tháng 12 năm 2026, bản v22.

## Đã chạy được

| Phần | Trạng thái | Bằng chứng |
|---|---|---|
| Dây chuyền ca 02 từ khung hình tới trang xem | chạy lại được bằng `make post` | `work/post_v22.log`, cổng `align` và `sizes` đạt |
| Huấn luyện splat trên ảnh đã cân phơi sáng | xong, hai lượt (giữ khung và đủ khung), M1 Max | `work/splat/r12k.ply`, `r12k_ho.ply` |
| Chấm điểm trên khung giữ lại | có (`make holdout`, `make measure-ho`): 22,11 dB, LPIPS 0,375 | EXPERIMENTS, mục Khung giữ lại |
| Kiểm tỉ lệ mét độc lập | MapAnything (Apache) khớp neo OSM tới 0,03% | EXPERIMENTS |
| Đo hiệu năng v22 trên máy thật | 8,3 ms/khung, p95 8,8, GPU 5,4 ms, M1 Max, 3338×1792 | `docs/img/cao_toc_hieu_nang.jpg` |
| Kiểm thử | bộ điều tốc 9/9, đi qua mọi chế độ của trang: đạt | `make test` |
| LPIPS-VGG | có, trọng số lấy từ Hugging Face | `measure/lpips_vgg.py` |
| Chỉ số chập chờn có sàn video thật | có (`make flicker`) | `measure/flicker.py` |
| Trời ghép từ video theo đoạn 6 s | có | `pipeline/10b_sky.py` |
| Nhận dạng xe không AGPL | có, RT-DETRv2 + bộ bám vết tự viết + cổng bằng chứng | 12 xe, cả 12 xem tay là thật (`tools/vehicle_sheet.py`); xe tải trắng giây 54 đã có. Bản đăng đầu của v22 có 33 xe giả hoặc trùng, đã sửa ở v22.1 |
| Trang xem: phơi sáng theo camera thật, trời toàn cảnh, đảo thực tại 250 m | có | `viewer/index.html` |

## Chưa làm hoặc làm dở

| Việc | Vì sao chưa | Bước kế |
|---|---|---|
| Tiêu cự camera | SfM cho 860 px (fy/fx = 1,19, dữ liệu không quyết định được); MapAnything cho ~1237 px, điểm ảnh vuông. Dựng SIMPLE_RADIAL tự do từng cho 1993 px (sai) | Chạy lại bước 03 với điểm ảnh vuông và tiêu cự cố định ~1237 px, căn chỉnh, học lại splat; so trên khung giữ lại |
| Độ cao camera thật | `fitgeo` nhiều cực trị; thử độ sâu MapAnything chưa được vì vùng dưới khung là phản chiếu taplo | Đo bề rộng làn (chuẩn 3,75 m) trên ảnh ghép mặt đường, hoặc lấy độ sâu MapAnything theo mặt nạ mặt đường |
| Mặt nạ không AGPL cho bộ dữ liệu POC | Mặt nạ hiện có sinh bằng YOLO11; đổi mặt nạ thì phải học lại splat | Sinh lại mặt nạ bằng `DET=rtdetr` ở lần dựng lại kế tiếp |
| Đoạn cao tốc thứ hai, không chỉnh tay | Chưa có video | Cần một bản ghi mới (tự quay thì không vướng quyền) |
| Đo hiệu năng trên máy thứ hai | Chỉ có M1 Max | Mở trang trên một máy Windows có GPU rời và một điện thoại, bấm B |
| Giấy phép cho mã dự án | Chủ dự án quyết | Thêm tệp LICENSE |

## Rủi ro đã biết

- **Bán kính đảo thực tại 250 m** làm lộ nhiều splat xa hơn. Điểm đo tăng, nhưng nhìn từ trên cao sẽ thấy mép cảnh nhiễu hơn bản 74 m. Đặt `?br=74` để xem lại kiểu cũ.
- **Danh sách duyệt tay xe** (`pipeline/vehicles_review.json`) gắn với mã xe của lần nhận dạng hiện tại. Nhận dạng lại thì mã đổi: phải in tờ kiểm và duyệt lại trước khi đăng.
- **Splat của hai lượt huấn luyện** có thể đã chạy song song trên Mac (nhật ký có hai dòng XONG cho lượt đủ khung). Cả hai đều là lượt hợp lệ cùng cấu hình; chỉ ảnh hưởng thời gian huấn luyện đo được.
