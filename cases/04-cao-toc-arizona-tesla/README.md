# Ca 04 · Xa lộ Loop 202, Arizona (video màn hình Tesla FSD)

Đầu vào là một bản ghi màn hình Tesla FSD v14.3 Lite dài 29,8 giây, đăng trên X. Mục tiêu: từ đúng video đó dựng lại cảnh 3D và nhìn bằng camera ảo bám đuôi, tức là làm lại ý tưởng Reality View của Tesla bằng dây chuyền của kho này, cộng thêm các kỹ thuật mới cần cho loại video này.

![Tự lái: camera ảo bám đuôi, xe thật phát lại, xe đầu kéo chạy kèm bên phải](../../docs/img/arizona_tu_lai.jpg)

| | Ca 02 | Ca 03 | Ca 04 |
|---|---|---|---|
| Tuyến | Phan Thiết – Dầu Giây | Pháp Vân – Cầu Giẽ | Loop 202 hướng Tây, Arizona |
| Video dùng | 66 s, 400 khung, 6 khung/giây | 43,5 s, 261 khung | 29,8 s, 359 khung, 12 khung/giây |
| Ống kính | góc thường | góc rộng | hẹp, góc nhìn ngang ~45° (f ≈ 1900 px ở bề ngang 1600) |
| Lớp phủ trên hình | không | taplo, logo | chữ số tốc độ, biển 65, vệt đường dẫn màu lam, hai nhãn góc dưới |
| Tỉ lệ mét | khớp OpenStreetMap | khớp OpenStreetMap | tốc độ in trên màn hình |
| Tư thế camera | SfM (COLMAP) | SfM, tiêu cự chốt | đo đường từ màn hình + hình học cực tuyến, rồi chỉnh bó |
| Xe thật phát lại | 12 | 21 | 36 (một xe đầu kéo đặt theo số đo tay) |

## Kết quả (bản 1)

Đo trên 6 khung **không có trong dữ liệu học** (khung 30, 90, …, 330), ở đúng tư thế camera thật, bỏ vùng có xe và lớp phủ màn hình.

| | PSNR | SSIM | Khớp cạnh | LPIPS ↓ |
|---|---|---|---|---|
| Ca 02 (tham chiếu) | 22,11 | 0,798 | | 0,375 |
| Ca 03 | 20,63 | 0,727 | 0,691 | 0,382 |
| **Ca 04 bản 1** | **22,20** | **0,861** | **0,437** | **0,480** |

Theo vùng: trời 32,1 dB, mặt đường 22,6 dB, công trình hai bên 19,6 dB.

![Khung giữ lại: video gốc bên trái, cảnh dựng bên phải](../../docs/img/arizona_giu_lai.jpg)

Con số chung cao vì trời quang và mặt đường chiếm phần lớn khung hình. Phần yếu là cảnh vật hai bên (LPIPS và khớp cạnh kém hai ca trước), và có hai nguyên nhân đã xác định:

1. **Bộ huấn luyện splat cắt mất hai đầu tuyến.** Bản Brush đang dùng giữ mọi splat trong một khối hộp suy từ phân bố điểm khởi tạo. Điểm của ca này dồn dọc tuyến, nên hộp chỉ phủ mét 32 tới 488 của 615 mét: sau mét 488 không còn splat nào, khung giữ lại 330 do chính Brush dựng ra là ảnh đen, nền xa (núi, cột điện, biển quảng cáo) bị ép vào mặt hộp thành vệt nhoè. Cách chữa đã viết xong (`init_dome` trong `03d_init_points.py`: rải thêm điểm trên mặt cầu bán kính 1 km để hộp phủ cả tuyến, đồng thời cho trời và nền xa một chỗ đứng ở xa) nhưng **chưa huấn luyện lại**: lúc chạy thử thì máy Mac đã khoá màn hình.
2. **Ống kính hẹp.** Camera chỉ nhìn ±22° quanh hướng đi, nên thứ nằm hai bên chỉ được thấy từ rất xa. Camera ảo lùi sau và cao hơn nhìn rộng hơn camera thật; phần ngoài đó không có dữ liệu. Bản 1 chọn bỏ splat ở xa tuyến hơn 28 m và cao hơn 14 m (vệt nhoè) và vẽ nền đất, trời theo số đo.

Bản 2 dự kiến (sửa ảnh góc mới bằng mô hình khuếch tán Difix3D+ rồi huấn luyện lại) **chưa chạy**, xem cuối trang.

## Những gì video này buộc phải làm khác

**Thước đo lấy từ chính màn hình**
- **Tốc độ in trên màn hình là thước mét** (`04s_speed_ocr.py`): đọc chữ số mỗi khung bằng Tesseract (353/359 khung đọc được, 2 khung sửa bằng trung vị), cộng dồn ra 615 m trong 29,8 s, tốc độ 34 → 64 dặm/giờ. Không cần bản đồ.
- **Tiêu cự và cao độ camera từ vạch làn** (`tools/lane_calib.py`): điểm tụ của vạch làn nằm đúng tâm ảnh; bề rộng làn 3,66 m cho cao độ camera 1,30–1,40 m; quãng đường thật giữa hai khung so với quãng đo trên ảnh nhìn từ trên xuống cho tiêu cự 1780–2030 px; chu kỳ vạch đứt 12,19 m cho 1830–1960 px. Chọn 1900 px, không méo. Sau khi dựng, bước làm sạch vạch của ca 03 chạy thử trên ảnh ghép đo lại chu kỳ vạch đứt ra 12,2 m.
- **Che lớp phủ màn hình** (`02a_static_mask.py`): ô chữ số, biển tốc độ, hai nhãn, và vùng lam xuất hiện ở hơn nửa số khung (vệt đường dẫn). Cùng với xe, mặt nạ bỏ 52 % diện tích trung bình.

**Tư thế camera không qua SfM tăng dần** (`03o_odo_pose.py`)
- SfM thường với tiêu cự đúng chỉ khớp 2/61 khung. Nới ngưỡng góc tam giác thì khớp đủ nhưng tỉ lệ trôi 0,55 → 1,22 trong 5 giây và hướng lệch 29°, trong khi vật ở rất xa cho thấy xe quay chưa tới 0,5°. Lý do: mặt đường nhẵn, đặc trưng dồn ở dải chân trời, ống hẹp, xe chạy thẳng.
- Cái đã biết chắc: camera gắn cứng trên xe nên hướng tịnh tiến luôn là tâm giãn nở (= tâm ảnh), độ dài tịnh tiến là quãng đường từ tốc độ. Mỗi cặp khung chỉ còn ba ẩn là phép quay, giải bằng ràng buộc cực tuyến trên các cặp điểm khớp (1069 cặp khung, sai số trung vị 0,29 px). Phép quay toàn cục bằng bình phương tối thiểu, vị trí bằng cộng dồn quãng đường theo hướng nhìn, rồi tam giác hoá và chỉnh bó có tiên nghiệm vị trí (dọc 8 cm, ngang 30 cm, đứng 20 cm).
- Kết quả: 359/359 khung, 19 nghìn điểm, lỗi chiếu lại 0,67 px, tỉ lệ dọc tuyến lệch dưới 1 %, quỹ đạo không bậc (0,01 m). Đã thử và bỏ: đưa tiên nghiệm vị trí vào SfM tăng dần của COLMAP (bước căn theo tiên nghiệm thất bại vì các vị trí gần thẳng hàng).

**Mặt đường cho ống hẹp** (`05_road_mosaic.py`)
- Ống hẹp và lớp phủ che phần gần, nên mỗi điểm mặt đường phải lấy màu từ camera cách nó ít nhất 21 m, điểm càng lệch ngang càng phải lấy từ xa hơn (`mosaic_dist`).
- Trộn mềm theo khoảng cách (`mosaic_feather`, cửa sổ Hann 12 m) thay cho trung vị: nắng thấp làm bóng xe chạy cùng chiều đổ dài lên mặt đường, lấy trung vị từng dải thì thành răng cưa.
- Chỗ không khung nào thấy (dải giữa làn dưới vệt đường dẫn, lề phải sau xe đầu kéo) được tô bằng màu điển hình của chính vệt ngang đó trên cả tuyến. Đây là phần **dựng bù**, không phải số đo.
- Mặt cắt nhiều làn, có chỗ nhập làn và lề đất phẳng: trải ảnh ghép trên cả dải ±15,8 m (`road_band_fixed`), không tìm mép lòng đường, không có dải phân cách bê tông.

**Xe thật** (`15_vehicles.py`)
- Cả dòng xe tăng tốc sau chỗ nhập làn, nên mỗi vết khớp bằng đường cong trơn theo nút 0,5 s thay cho đường thẳng (`veh_curve`); đường thẳng lệch tới hàng chục mét ở giữa vết.
- Đáy hộp nhận dạng là đuôi xe, nên tâm mẫu xe lùi ra xa nửa chiều dài (`veh_rear_ref`). Vị trí ngang lấy theo mép ngoài của đuôi xe (`lat_edge`).
- Đường đông, xe nối đuôi cùng làn: hai hộp thẳng hàng nhưng cỡ khác hẳn là hai xe (`dup_size_ratio`). Trước khi sửa, xe chạy ngay trước bị coi là bản trùng của một xe ở xa.
- Chỉ phát lại xe trên phần đường đã dựng mặt, cùng chiều, tốc độ khớp được hợp lý, đủ 12 lần nhận dạng: 36 xe. Xe ngược chiều và xe trên đường bên kia hộ lan (khoảng 50 vết) bỏ.
- **Xe đầu kéo chạy kèm bên phải 15 giây**: đuôi rơ-moóc nằm ngoài khung nên đáy hộp không cho biết xe ở đâu. Quỹ đạo của riêng xe này đặt theo số đo tay trên 8 khung (`vehicles_review.json`, mục `sua`), mẫu xe dựng bằng khối dài 21,6 m. Sai số ước lượng ±3 m dọc tuyến.

**Trời và splat**
- Trời quang: vẽ theo màu đo ở 5 độ cao (`sky_grad`), không dùng toàn cảnh trời ghép (ống hẹp chỉ phủ một ô nhỏ, lộ mép).
- Lọc splat thêm cho camera ảo: mảnh trời lơ lửng (`splat_sky`), đốm lớn và gai (`splat_big`, `splat_needle`), quá cao, quá xa tuyến. Từ 188 nghìn splat còn 17 nghìn (0,4 MB); mặt đường do lưới ảnh ghép đảm nhiệm.

## Bản 2: chưa chạy, cần quyết định của chủ dự án

Kế hoạch là quy trình Difix3D+ (NVIDIA, CVPR 2025): dựng ảnh ở các tư thế gần camera ảo, sửa bằng mô hình khuếch tán một bước, đưa ảnh đã sửa vào huấn luyện lại. Trọng số `nvidia/difix` đã tải (4,9 GB) nhưng **chưa chạy lần nào**: việc chạy mã pipeline của bên thứ ba cần chủ dự án đồng ý. Mã và trọng số theo NVIDIA License, chỉ dùng nghiên cứu phi thương mại, không đưa vào kho.

## Tái lập

```bash
make frames masks speed                  # khung 12/giây, mặt nạ, tốc độ → quãng đường
make sfm exposure align road init sky    # tư thế, phơi sáng, neo mét, mặt đường, điểm khởi tạo
make train                               # Brush, 24000 bước, máy có GPU (M1 Max: khoảng 30 phút mỗi lượt)
make splat vehicles tiles gates
make holdout && make measure-ho V=v1     # điểm khách quan
```

Bản đăng dùng lượt huấn luyện đầu (điểm mặt đường lưới 0,3 m, chưa có vòm xa). `case.json` hiện đã bật `init_dome` cho lượt kế tiếp.

## Nguồn

- **Đầu vào:** video của @flightmediic trên X, bản ghi màn hình Tesla FSD v14.3 Lite. Chỉ dùng cho nghiên cứu; video không có trong kho.
- **Mẫu xe:** xem `viewer/veh/credits.json` và [THIRD_PARTY](../../docs/THIRD_PARTY.md). Xe chính: Car Concept (Khronos glTF Sample Assets, Eric Chadwick, CC BY 4.0).
