# Nhật ký thực nghiệm

Ghi mọi thay đổi đã đo, kể cả thay đổi bị bỏ. Một hướng đã thử và thất bại có giá trị ngang một hướng thành công: nó cho người sau biết đừng đi lại.

Cách đo, trừ khi ghi khác: 5 khung (40, 120, 200, 280, 360), camera ảo đặt đúng tư thế camera thật, 800×450, bỏ vùng có xe. PSNR theo dB (cao là tốt), LPIPS-VGG (thấp là tốt). Từ v22 có thêm hai thước đo: điểm trên **khung giữ lại** (không có trong dữ liệu học) và **chập chờn theo thời gian** so với sàn của video thật.

## Các vòng trước (v12–v21)

| Bản | Thay đổi | PSNR toàn ảnh | PSNR mặt đường | Kết luận |
|---|---|---|---|---|
| v12 | splat + lưới mặt đường đầu tiên | 12,97 | 14,30 | mốc |
| v13 | dải phân cách đo từ video, cắt mép cỏ, lọc splat lem | 14,66 | 15,42 | giữ |
| v14 | rừng sinh bù lùi sau rừng thật 9 m | 15,82 | 15,42 | giữ. Rừng sinh bù đặt sát mép che mất rừng thật dựng từ video |
| v16 | sửa khung ảnh cây xa, vách rừng, hệ số chiều cao 0,78 | 15,90 | 15,41 | giữ |
| v19 | sửa bẫy hệ màu của shader mặt đường | 16,77 | 20,47 | giữ. Ngưỡng màu viết theo sRGB trong khi shader nhận giá trị tuyến tính |
| v20 | chỉnh màu trời và độ sáng nhựa theo video | 16,91 | 21,99 | giữ |
| v21 | kho mã sạch, chạy lại từ đầu bằng `make post` | 16,92 | 22,01 | giữ. Trùng v20 tới từng byte ở các tệp dữ liệu |

## Hướng đã bỏ ở các vòng trước

| Hướng | Vì sao bỏ |
|---|---|
| Hậu kỳ bằng `copyFramebufferToTexture` kèm MSAA | Tốn gấp đôi thời gian khung trên M1 Max. Thay bằng render target 8 bit đánh dấu XR (decisions Q4) |
| MSAA 4× trên màn Retina | Splat tốn gấp đôi vì trộn màu trên từng mẫu, mà màn mật độ cao đã đủ mịn. Chỉ bật khi tỉ lệ điểm ảnh < 1,5 |
| Rừng sinh bù đặt sát bìa rừng thật | Che splat thật. Lùi 9 m (v14) |
| Chế độ so sánh khoá camera theo video | Chủ dự án muốn cảnh dựng vẫn xoay, zoom được. Chuyển phép so điểm ảnh sang công cụ đo (decisions Q5) |
| `python -m http.server` để xem cục bộ | Không hỗ trợ Range nên video không tua được. Thay bằng `tools/serve.js` |

## Vòng v22: nâng cấp theo bài học từ open-reality-view

Mỗi dòng đổi một thứ so với dòng trước nó, trừ khi ghi khác. Splat ở các dòng v22r…v22sky vẫn là splat cũ (học trên ảnh chưa cân phơi sáng); splat mới vào từ dòng v22.

| Bản | Thay đổi | PSNR toàn ảnh | PSNR mặt đường | PSNR trời | LPIPS toàn ảnh | Kết luận |
|---|---|---|---|---|---|---|
| v21 | mốc (đo lại kèm LPIPS) | 16,92 | 22,01 | 15,73 | 0,461 | |
| v22r | mặt đường và dải phân cách ghép từ ảnh đã cân phơi sáng, trộn theo độ sắc (SHARP=2) | 16,80 | 20,57 | 15,73 | 0,465 | xấu đi; xem hai dòng sau để tách nguyên nhân |
| v22rx | như trên, trang xem nhân lại phơi sáng từng khung | 16,80 | 21,23 | 15,63 | 0,463 | phơi sáng gỡ được 0,7 dB mặt đường |
| v22s0 | trung vị thay cho trộn theo độ sắc (SHARP=0) + toàn cảnh trời một tấm | 19,51 | 22,02 | 24,80 | 0,420 | giữ trung vị. Trời nhảy vọt nhưng mây nhoè (xem dưới) |
| v22sky | trời theo đoạn 6 s thay cho một tấm | 20,04 | 22,02 | 28,43 | 0,379 | giữ. Mây giữ hình dạng; điểm trời trên khung học còn lẫn rò dữ liệu |

Ghi chú:

- **Trộn theo độ sắc (SHARP=2) bị bỏ.** Ảnh ghép sắc hơn 12% (phương sai Laplace 93 → 105) nhưng PSNR mặt đường giảm 0,8 dB và LPIPS mặt đường tăng 0,410 → 0,433. Nguyên nhân hợp lý: khung gần nhất có độ phân giải cao nhất nhưng cũng nhoè chuyển động nhiều nhất dọc hướng chạy, và lệch đăng ký giữa các khung làm ảnh sắc trả giá nặng hơn ảnh mờ. Vệt kéo dài dọc tuyến đến từ chính video (xe chạy 30 m/s, mặt đường gần trôi nhanh trong khung), không phải từ cách ghép.
- **Trời một tấm làm mây nhoè.** Mây cách vài km nên lệch thị sai rõ sau 2 km đường; cộng mọi khung thì mây chồng nhiều vị trí. PSNR thích ảnh mờ nên điểm vẫn cao. Chia thành 11 đoạn 6 s, trang xem trộn hai đoạn gần nhất theo thời gian: mây giữ được hình dạng của video.
- **Rò dữ liệu.** Các dòng trên đều đo trên khung có trong dữ liệu ghép trời và mặt đường. Điểm khách quan ở mục khung giữ lại.

## Khung giữ lại

Brush học với `--eval-split-every 10`: 40 khung có chỉ số chia hết cho 10 không được học (đã kiểm bằng tên ảnh Brush xuất ra: `f_0001`, `f_0011` … `f_0391`). `make holdout` dựng thêm mặt đường, dải phân cách và trời không dùng các khung này. Năm khung đo cũ (40, 120, 200, 280, 360) đều thuộc nhóm giữ lại nên số đo so được với lịch sử.

| Bản (khung giữ lại) | Thay đổi | PSNR toàn ảnh | PSNR cây | PSNR trời | LPIPS toàn ảnh | Kết luận |
|---|---|---|---|---|---|---|
| splat thuần của Brush | ảnh Brush tự dựng ở 5 khung giữ lại, so với ảnh đã cân phơi sáng | 24,79 | 25,38 | 25,57 | 0,404 | trần tham chiếu: splat học được nhiều hơn trang xem đang thể hiện |
| v22_ho | trang xem, lọc splat lơ lửng FLOAT_N=4, đảo 74 m | 18,28 | 14,25 | 28,78 | 0,401 | lọc lơ lửng làm mất mảng cây |
| v22ho_a | như trên, bỏ lọc lơ lửng | 19,99 | 16,55 | 27,41 | 0,388 | |
| v22ho_b | tắt hẳn đảo thực tại và sương | 21,70 | 21,21 | 22,52 | 0,416 | cây +4,7 dB, nhưng trời lộ splat xa nhiễu (LPIPS trời 0,30 → 0,39) |
| v22ho_c | như b, tắt rừng sinh bù | 21,66 | 20,92 | 22,76 | 0,409 | |
| v22ho_d | đảo 150 m, tắt rừng sinh bù | 20,81 | 17,64 | 27,33 | 0,375 | |
| v22ho_e | đảo 250 m, tắt rừng sinh bù | 21,77 | 19,47 | 26,68 | 0,375 | |
| v22ho_f | đảo 250 m, có rừng sinh bù (mặc định mới) | 22,12 | 20,13 | 26,41 | 0,381 | giữ. PSNR tốt nhất; LPIPS kém bản e 0,006 |
| **v22b_ho** | **như f, sửa lỗi đo vệt sáng trên dải phân cách (xem dưới)** | **22,11** | 20,18 | 26,41 | **0,375** | **điểm chính thức v22** |

Phát hiện quan trọng nhất của vòng này: **splat không kém, trang xem đang giấu bớt nó.** Đặt cảnh splat chưa lọc vào trang xem, tắt sương và nền, màu cây khớp ảnh Brush tới từng mức xám (55/62/41 so với 57/63/42). Thứ kéo điểm xuống là "đảo thực tại": quả cầu bán kính 86 m quanh xe làm mờ dần mọi splat bên ngoài để giấu phần xa nhiễu. Quả cầu đó che gần hết hàng cây hai bên khi nhìn dọc tuyến. Nới lên 250 m lấy lại 2,1 dB trên khung giữ lại.

So khung học với khung giữ lại (cùng cấu hình mặc định mới): xem bảng tổng kết cuối tệp.

Lỗi đo phát hiện khi nhìn ảnh: bản giữ khung có một vệt sáng dọc trên dải phân cách ở cùng chỗ trong mọi khung đo. Nguyên nhân: bước 09 thay khung giữ lại bằng khung *sau* nó (xe đã tiến 5 m), nên đoạn bê tông chỉ khung giữ lại nhìn thấy không còn mẫu nào và nhận màu dự phòng. Sửa: thay bằng khung *trước* nó. Lỗi này chỉ có ở bản giữ khung và làm điểm khách quan thấp đi chứ không cao lên. Sau khi sửa (v22b_ho): PSNR gần như không đổi (22,12 → 22,11) nhưng LPIPS 0,381 → 0,375, vùng nhà/bê tông 20,80 → 21,45 dB; mặt đường giảm 21,56 → 20,98 dB vì khung thay thế ở xa hơn 5 m.

## Hình học camera

| Thử | Kết quả | Kết luận |
|---|---|---|
| Áp méo ống kính OPENCV (k1 = 0,0084, k2 = −0,029) khi chiếu vào khung | Méo tối đa ~2% ở góc ảnh. `fitgeo`: độ cao camera 0,95 → 0,90 m, điểm khớp vạch đứt 14,9 → 14,6 | Không phải nguyên nhân lệch độ cao. Vẫn giữ trong bước 05, 09, 10b cho đúng hình học |
| Tinh chỉnh lại SfM với điểm ảnh vuông (SIMPLE_RADIAL, fx = fy) thay cho OPENCV (fx = 860, fy = 1021) | Lỗi chiếu lại 0,4529 px so với 0,4536 px: dữ liệu không phân biệt được hai mô hình. `fitgeo` trên mô hình vuông: điểm khớp vạch đứt 46,2 so với 14,9 | Tỉ lệ fy/fx = 1,19 không do dữ liệu quyết định; camera thật gần như chắc chắn có điểm ảnh vuông. Lần dựng lại kế tiếp nên dùng SIMPLE_RADIAL (cần học lại splat) |
| Mở rộng lưới tìm độ cao camera của `fitgeo` xuống 0,5 m | Cực trị chuyển chỗ (0,95 → 0,70 m trên mô hình cũ, vạch đứt −1,45 → −2,95 m) | `fitgeo` có nhiều cực trị cục bộ, chưa đủ tin để kết luận độ cao camera. Cần mốc đo độc lập (bề rộng làn chuẩn 3,75 m) |

## Lọc splat lơ lửng

Ý tưởng: splat đứng một mình giữa không trung (ít hàng xóm trong bán kính nới theo khoảng cách) là bóng ma. Thử `FLOAT_N=4`, bán kính 0,35 m + 2,5% khoảng cách tới tuyến, chỉ xét splat cao hơn mặt đường 0,6 m.

| Thử | Splat bị bỏ | PSNR cây (2 khung giữ lại, chỉ splat) | Kết luận |
|---|---|---|---|
| không lọc | 0 | 11,77 | |
| FLOAT_N=4 | 55.494 (9% số còn lại) | 7,42 | **bỏ.** Splat bị bỏ có trung vị cạnh lớn 1,2 m và độ đục 0,07: đó là các vệt lớn mờ tạo nên khối tán cây khi nhìn từ xa, không phải bóng ma |

Mã vẫn giữ (`FLOAT_N`, mặc định 0) để thử với ngưỡng khác, ví dụ chỉ xét splat nhỏ.

## Nhận dạng xe không AGPL

| | YOLO11m + ByteTrack (cũ) | RT-DETRv2 + bộ bám vết tự viết (mới) |
|---|---|---|
| Giấy phép | AGPL-3.0 | Apache-2.0 + mã dự án |
| Hộp xe trung bình mỗi khung | 0,48 | 1,80 |
| Vết bám được / dài ≥ 1 s | 6 / 5 | 57 / 29 |
| Xe lên trang xem, trước cổng bằng chứng | 3 + 9 = 12 | 15 + 30 = 45 |
| Xe lên trang xem, sau cổng bằng chứng (v22.1) | | 6 + 6 = 12, cả 12 đã xem tay là xe thật |
| Xe tải trắng ngược chiều giây 54 | sót | có (xe 10044, 54,0–55,3 s) |
| Thời gian trên CPU 2 luồng | vài phút | ~10 s/khung, ~70 phút cho 400 khung |

Đã xem tay một tờ ảnh cắt 33 hộp ở 8 khung: phần lớn là xe thật (xe khách, xe tải, xe con xa, xe bán tải sau dải phân cách). Nhận nhầm thấy được: giá long môn trên cao (vết 37, 43). Bước 15 thêm cổng hợp lý: vết cùng chiều dưới 40 km/h và vết ngược chiều khớp tốc độ dưới 30 km/h bị bỏ (3 vết).

### v22.1: chủ dự án phát hiện xe không có thật trên trang

Bản v22 đăng lên phát lại 45 xe. Chủ dự án xem và thấy có xe không tồn tại trong video. Kiểm từng xe bằng tờ ảnh cắt từ chính video (`tools/vehicle_sheet.py`, mỗi xe ba ảnh đầu, giữa, cuối vết, khung đỏ là hộp nhận dạng): **33 trên 45 xe là giả hoặc trùng.**

| Loại lỗi | Số xe | Ví dụ |
|---|---|---|
| Vật đứng yên bị nhận là xe | 12 | biển báo vàng (xe 9), mặt sau biển chỉ đường (10033, 10035), đoạn lan can (10040), trụ và bóng tối dưới cầu vượt (35, 37, 10042), biển tròn trên cầu (10045), đầu khối dải phân cách (10046, 10047) |
| Một xe bị vẽ hai, ba lần | 9 | xe tải "Minh Phú" ngược chiều thành 3 xe (3, 10026, 10027); xe tải trắng giây 54 thành 2 (10043, 10044); hộp gộp hai xe (42, 55); vết đứt thành hai (38, 51) |
| Chỉ một lần nhận dạng, hoặc hộp vài điểm ảnh ở điểm tụ | 12 | 10025, 10028, 10049, 10053; cụm 10048, 10050–10053 và 54 ở cuối đoạn |

Vì sao lọt: tốc độ của vật đứng yên khi chiếu xuống mặt đường *không* gần 0 như mong đợi. Biển báo treo cao, đáy hộp không chạm đất, nên điểm chiếu trượt dần khi xe tiến tới và cho ra tốc độ giả 20–30 m/s. Bước 15 lại thay tốc độ của vết ngắn bằng tốc độ điển hình, nên cổng tốc độ không bắt được. Độ tin của bộ nhận dạng cũng không tách được: xe thật xa có độ tin 0,41–0,43, biển báo cũng 0,41–0,46.

Cổng bằng chứng mới ở bước 15, chạy theo thứ tự:

1. **Đủ bằng chứng:** ít nhất 6 lần nhận dạng, ít nhất một lần độ tin ≥ 0,5, hộp cao nhất ≥ 10 điểm ảnh. Bỏ 26 xe.
2. **Trùng:** hai xe chiếm cùng chỗ trên ảnh ở quá nửa số khung chung thì giữ xe có bằng chứng mạnh hơn. Vết cùng chiều nối tiếp thì giữ phần sau, nối liền vị trí lúc bàn giao. Bỏ 5 xe, nối 1.
3. **Duyệt tay** (`pipeline/vehicles_review.json`): xe nào hai cổng trên chưa bắt được thì người duyệt ghi mã và lý do. Bỏ 2 xe (bóng cầu vượt, vật 13 điểm ảnh ở điểm tụ).

Đã thử cổng "vật đứng yên" so chuyển động của hộp với luồng quang học của nền quanh hộp: bắt nhầm xe tải ngược chiều thật (xe 3) mà không bắt được bóng cầu vượt. Bỏ.

Kết quả: **12 xe, xem tay trên tờ ảnh cả 12 đều là xe thật**, loại xe khớp video (xe container, xe SUV trắng, xe tải "Minh Phú", xe tải trắng giây 54, xe tải thùng trắng phía trước, các xe con ngược chiều). Đánh đổi: mất khoảng 6 xe thật nhưng bằng chứng yếu (xe xa, chỉ vài lần thấy). Nguyên tắc: thà thiếu một xe thật còn hơn vẽ một xe không có.

![Tờ kiểm 12 xe còn lại: mỗi xe ba ảnh cắt từ video](img/cao_toc_to_kiem_xe.jpg)

## Chập chờn theo thời gian

16 khung liền nhau (120–135, 2,7 s), 15 cặp. Phần trăm điểm ảnh lệch > 10/255 sau khi nắn khung trước theo luồng quang học; "vượt sàn" là phần chênh so với chính video thật.

| Bản | Xa: dựng / thật / vượt sàn | Gần: dựng / thật / vượt sàn |
|---|---|---|
| v21 | 4,86 / 5,28 / −0,42 | 12,47 / 15,42 / −2,95 |
| v22 | 4,48 / 5,28 / −0,80 | 11,25 / 15,42 / −4,17 |

Cả hai bản đều "êm" hơn video thật: ảnh dựng mịn hơn, không có nhiễu cảm biến và nhoè chuyển động thay đổi theo khung. Chỉ số chưa bắt được hiện tượng splat bật tắt khi sắp xếp, vì trình duyệt không màn hình chờ 3,5 s mỗi khung cho splat sắp xếp xong. Muốn đo cái đó cần quay màn hình khi phát thời gian thực trên máy thật.

## Kiểm tỉ lệ mét độc lập bằng MapAnything

MapAnything bản Apache-2.0 (`facebook/map-anything-apache`), chạy CPU, 6 khung (120, 125 … 145) ở 518×294, 64 s.

| Đại lượng | MapAnything | Dự án | Kết luận |
|---|---|---|---|
| Quãng đường khung 120 → 145 | 125,82 m | 125,79 m (neo OSM) | **khớp tới 0,03%.** Tỉ lệ mét từ hồ sơ góc quay OSM đúng |
| fx / fy | 0,997 | 0,842 (OPENCV) | điểm ảnh vuông |
| Tiêu cự quy về 1600 px | ~1237 | 860 (fx) | lệch 44%. Ứng viên số một cho lỗi lệch ngang; cần dựng lại SfM với tiêu cự cố định để kiểm |
| Độ cao camera trên mặt đường | không tin được | | vùng dưới khung là phản chiếu taplo; cần chọn vùng mặt đường theo mặt nạ |

Đã thử tinh chỉnh lại mô hình hiện có với tiêu cự cố định 1237: bó điều chỉnh phân kỳ vì cấu trúc 3D đang khớp với tiêu cự cũ. Phải dựng lại SfM từ đầu với tiêu cự cố định.

## Bảng tổng kết v22

| Thước đo | v21 | v22 |
|---|---|---|
| PSNR khung học | 16,92 | 22,80 |
| LPIPS khung học | 0,461 | 0,366 |
| PSNR khung giữ lại | chưa đo | 22,11 |
| LPIPS khung giữ lại | chưa đo | 0,375 |
| Khung hình trên M1 Max, 3338×1792 | 8,3 ms, GPU 4,1 ms | 8,3 ms, GPU 5,4 ms |
| Chập chờn gần, vượt sàn video | −2,95 | −4,17 |
| Xe phát lại | 12 | 12 (v22 đăng lần đầu 45, trong đó 33 giả hoặc trùng; xem mục v22.1) |

## Ca 03 · Pháp Vân – Cầu Giẽ: chạy cùng mã trên video thứ hai (12/2026)

Khung giữ lại 40, 80, …, 240 (Brush `--eval-split-every 10`), đo ở tư thế camera thật, bỏ vùng xe và taplo.

| Biến thể | PSNR | SSIM | Khớp cạnh | LPIPS | Ghi chú |
|---|---|---|---|---|---|
| v1 | 16,49 | 0,696 | 0,582 | 0,451 | trời xanh vẽ sẵn và nền cỏ của ca 02 lọt vào (camera ngửa 24°) |
| v2 | 19,91 | 0,715 | 0,634 | 0,426 | toàn cảnh trời tới 85°, trời u ám đo từ video |
| v3 | 20,38 | 0,722 | 0,649 | 0,419 | bỏ thảm cỏ của rừng sinh bù khi `forest=false` |
| v4 | 20,63 | 0,722 | 0,645 | 0,410 | màu trời theo dải trên cùng của toàn cảnh (v1–v4: mặt đường giữ lại dựng sai dải ngang, xem dưới) |
| v5a | 20,54 | 0,727 | 0,680 | 0,388 | quỹ đạo nối lại bằng khung dày, 16000 bước, 634 nghìn splat |
| v5 | 20,64 | 0,728 | 0,696 | 0,378 | 24000 bước, 939 nghìn splat (22 MB, quá giới hạn đăng) |
| **v5c** | **20,63** | **0,727** | **0,691** | **0,382** | trần 620 nghìn splat theo độ đục × diện tích, 14,7 MB: bản đăng |

Lỗi tìm ra nhờ ca này, đều đã sửa trong mã chung:
- `make holdout` không liên kết `case.json` vào `work/ho`, nên các bước dựng giữ lại chạy với hằng số của ca 02.
- Quỹ đạo nhảy 4,4 m mà SfM vẫn báo đủ khung: thêm cổng liền mạch (lệch khỏi trung vị trượt 11 khung ≤ 1 m; ca 02: 0,06 m).
- RT-DETR nhận taplo của chính xe quay là xe con, hộp cao tới nửa khung.
- Tiêu cự trôi tự do khi xe chỉ chạy thẳng: dò bằng `tools/focal_sweep.py` (sai số chiếu lại: 450 px 0,721, 550 px 0,712, 650 px 0,741, 800 px 0,750, 1000 px 0,772, 1300 px 0,782; mọi giá trị đều khớp đủ 61/61 khung, cực tiểu nông).

## Ca 04 · Loop 202, Arizona: video màn hình Tesla FSD, ống hẹp (12/2026)

Khung giữ lại 30, 90, …, 330.

| Biến thể | PSNR | SSIM | Khớp cạnh | LPIPS | Ghi chú |
|---|---|---|---|---|---|
| v1 | 22,20 | 0,861 | 0,437 | 0,480 | lượt A một mình (SfM + điểm mặt đường); cảnh hai bên mất ở nửa sau tuyến |
| v2 | 23,45 | 0,875 | 0,649 | 0,452 | ghép lượt A (trước mét 270) và lượt B (vòm xa); nền xa lọc theo độ đục, màu, cỡ, độ cao |
| v3 | 23,37 | 0,873 | 0,627 | 0,455 | thêm luật bỏ splat nền xa nằm trong vùng bị che ở ≥ 88 % số khung: mất 0,08 dB trên khung giữ lại nhưng hết vệt tối lơ lửng ở chân trời khi nhìn từ camera ảo. Bản 1 |
| v4 | 23,47 | 0,875 | 0,603 | 0,419 | splat như v3; mặt đường cân màu từng mét, khử vệt bóng, vạch sơn tách ra và vẽ lại trong shader; hạt nhựa lọc theo khoảng cách; nền đất có vân. Bản 1.1 |
| **v5** | **22,77** | **0,850** | **0,536** | **0,425** | bỏ bóng ma splat (còn 8,3/37,5 nghìn); giá long môn, biển, quảng cáo nướng từ video thành tấm phẳng; cột đèn, cột điện, ống thép dựng hình; hộ lan, chiều ngược lại, cây bụi, dải chân trời dựng bù. Bản 1.2 |

Theo vùng (v3): trời 30,1 dB, mặt đường 22,6 dB, công trình 21,2 dB, cây bụi 23,1 dB. Trời giảm 2 dB so với v1 vì splat nền xa che một phần trời vẽ.

Theo vùng (v4): trời 30,1 dB, mặt đường 22,8 dB, công trình 21,1 dB, cây bụi 23,0 dB.

Theo vùng (v5): trời 29,1 dB, mặt đường 22,7 dB, công trình 20,1 dB, cây bụi 18,1 dB. Tách phần (khung giữ lại, PSNR / khớp cạnh): chỉ lọc bóng ma 21,77 / 0,319; thêm tấm biển và cột 22,75 / 0,534; thêm dải chân trời 22,96 / 0,555; thêm dây điện và cây bụi 22,77 / 0,536. Nới luật lọc nền xa (độ đục 0,18, cỡ 1,5 m, cụm 15 splat) chỉ được thêm 0,05 dB nên giữ luật chặt.

Độ liền mạch chế độ Tự lái (`make smooth`, bước 1/8 s, giây 3–25,8): điểm giật trung bình 50,2 → 21,1, bước nặng nhất 2081 → 207. Chỗ nặng nhất của v3 là vạch màu lam xám chắn ngang mặt đường ở mét 390–407 (khung nguồn lệch cân trắng); các chỗ khác là xe bật tắt tức thì và mẫu xe nạp trễ.

Bản 1.3 (trọn 0 → 29,8 s, `make smooth`, 12 bước/giây): bản 1.2 điểm giật trung bình 32,6, giây đầu 250, bước nặng nhất 2006; bản 1.3 26,0, giây đầu 13, bước nặng nhất 417. Phim dựng (`make film`, 30 khung/giây, 4 khung con màn trập 180°) 9,2, p95 38,8, nặng nhất 223, thấp hơn sàn đo trên chính video gốc ở 30 khung/giây (10,0, p95 58,4). Thử trước khi chọn: cùng đoạn, K = 1 → K = 4 hạ điểm 11,0 → 4,7. Phần lớn "giật" còn lại của trang xem là vạch đứt lướt qua giữa hai bước lấy mẫu, không phải splat.

| Phép thử | Kết quả |
|---|---|
| SfM thường, tiêu cự đúng (1900 px), khung 1–61 | khớp 2/61 khung |
| SfM nới ngưỡng góc tam giác | 61/61 khung nhưng tỉ lệ trôi 0,55 → 1,22, hướng lệch 29° (thật: dưới 0,5°) |
| Tiên nghiệm vị trí trong SfM tăng dần của COLMAP | bước căn theo tiên nghiệm thất bại (vị trí gần thẳng hàng), tiên nghiệm không được dùng |
| Đo đường + cực tuyến + chỉnh bó có tiên nghiệm (`03o`) | 359/359 khung, 0,67 px, tỉ lệ dọc tuyến 0,992–1,006 |
| Hiệu chuẩn từ vạch làn (`tools/lane_calib.py`), ba đoạn | cao 1,32 / 1,30 / 1,40 m; f 1954 / 2026 / 1782 px theo quãng đường, 1959 / 1959 / 1828 px theo vạch đứt |
| Ảnh ghép mặt đường: trung vị 5 mẫu gần | răng cưa ở mọi chỗ có bóng xe đang chạy |
| Ảnh ghép: che thêm hộp bóng cạnh mỗi xe | hỏng: xe đầu kéo che gần hết, ảnh ghép thành vệt |
| Ảnh ghép: trộn mềm cửa sổ Hann 12 m | hết răng cưa, vạch đứt vẫn rõ: dùng |
| Brush, điểm khởi tạo = SfM + điểm mặt đường | splat chỉ còn trong mét 32–488 của 615; khung giữ lại 330 là ảnh đen |
| Brush, dữ liệu thu nhỏ 20 lần, 3000 bước | vẫn cắt (mét 69–474): giới hạn theo phân bố điểm, không theo đơn vị |
| Brush, thêm vòm xa 200 nghìn điểm bán kính 1 km (lượt B) | 3000 bước: giữ mét 220–840; 24000 bước: giữ từ mét 200 tới sau cuối tuyến, nền xa tới 1,2 km. Khung giữ lại 330 có đủ giá biển báo, hộ lan, biển quảng cáo |

Số đo trục xe đầu kéo để đặt quỹ đạo tay: xem `pipeline/vehicles_review.json`.
