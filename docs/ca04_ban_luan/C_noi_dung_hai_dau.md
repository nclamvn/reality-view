# Phương án C: đủ nội dung ở hai đầu tuyến (mặt đường, vạch sơn, xe), có nhãn "đo / dựng bù"

Số đo lấy từ các script trong scratchpad: `c_measure.py`, `c_lane_res.py`, `c_mosaic_fill.py`, `c_vehicles.py`. Ảnh chụp: `c_cmp358.png`, `c_drive_t0.png`, `c_drive_t258.png`.

## 1. Hiện trạng

**Cuối tuyến.** Ở 4 làn quanh xe (|lat| ≤ 7,5 m), dọc tuyến, các khung 300–358 thấy mặt đường với độ phân giải sau:

| Độ phân giải | Tới s (m) | Cách camera cuối |
|---|---|---|
| ≤ 0,3 m/px | 641 | 27 m |
| ≤ 0,6 m/px | 653 | 38 m |
| ≤ 1,0 m/px | 666 | 51 m |
| ≤ 2,0 m/px | 686 | 71 m |

- Xa hơn, phần còn thấy được giảm dần: 0,65 ở s = 690 và 0,48 ở s = 720, vì xe phía trước bị che theo mặt nạ.
- Theo bề ngang thì sắc: ở 70 m còn 0,04 m/px.
- Camera bám đuôi đứng sau camera gốc 6,2 m và cao hơn nó. Vì vậy dữ liệu từ khung cuối luôn mịn hơn mức màn hình 1080p cần (z²/2664 so với d²/2235). Hiện nay dữ liệu này bị bỏ: ảnh ghép dừng ở s = 614,7.
- Ở t = 29,8 (`c_cmp358.png`), đứng đúng tư thế camera gốc, cả lòng đường trước mặt là **đất trống**, kèm vệt splat đen. Video thật ở khung này có mặt nhựa, vạch sơn, 7 xe và tường chắn bên phải.
- Mép cuối ảnh ghép lọt vào tầm nhìn camera bám đuôi theo thời gian: cách 110 m từ t = 26,1 s, 50 m từ t = 28,3 s, 15 m từ t = 29,5 s.
- Đường cong đều 0,045°/m (bán kính ≈ 1,3 km), dốc −0,2 %. Hàm `road2world` kéo thẳng theo tiếp tuyến, nên lệch ngang 1,9 m ở 70 m và 3,9 m ở 100 m. Lệch như vậy là sai cả làn.

**Đầu tuyến.** Khung 0 chỉ thấy mặt đường từ s = 8,5 m, vì ống kính hẹp (nửa góc ngang 22,8°) và vệt lam che. Theo đúng quy tắc lấy mẫu của bước 05, tỉ lệ điểm **lấp** (0 mẫu, chép cột) trong lòng đường là:

| Đoạn s (m) | Tỉ lệ lấp |
|---|---|
| 0–10 | 97 % |
| 10–20 | 68 % |
| 20–30 | 44 % |
| 30–40 | 19 % |

- Vạch sơn chỉ bắt đầu từ s = 0,5–18,5 tuỳ vạch.
- Phần s < 0 chỉ lộ trong khoảng 0,4 s đầu (`c_drive_t0.png`: dải đất chiếm 38 % chiều cao khung, có mép ngang cứng). Vấn đề lớn hơn là 30 m đầu, nơi camera nhìn gần suốt 0–2 s.
- Giữa tuyến: phía phải, lat +8…+14, bị lấp liên tục 300–346 m (s 236–582) vì xe đầu kéo 68 che. Tính toàn tuyến, 21 % lòng đường là màu lấp.

**Xe.** Điều kiện `1 − sstep(S_END−14, S_END−2, s)` cộng với `tAtArc` kẹp ở 614,7 xoá mọi xe đi tới s ≈ 601–613. Đây là lỗi do mặt đường hết, không phải do dữ liệu:

- Các xe bị xoá: 206 (t = 22,1 s), 250 (23,4), 243 và 251 (25,9, cách 96 m), 213 (26,5, cách 82 m), 259 (27,4, cách 57 m), 265 (28,5–28,9, cách 25 m). Xe 265 là chiếc SUV đỏ nổi nhất trong khung cuối.
- Số xe hiện rõ trong khung nhìn theo giây: 10 (t = 22), 7 (25), 3 (27), 2 (28), 1 (29). Video gốc có 7 xe được bám tới t ≥ 29,5.
- Ở đầu tuyến, xe 6, 9 và 10 có mặt ngay trong khung 1 nhưng ở t = 0 mới hiện 54–68 % (pre = 0,5). Xe 17, ở làn bên, cách 3 m, chỉ hiện 2 % ở t = 0 rồi hiện dần trong 0,38 s.
- Giữa tuyến:
  - Xe vượt hiện ra ngay trước mặt: 105 (cách 19 m), 177 (17 m), 259 (21 m), đầu kéo 68 (23 m, hiện dần trong 1,1 s).
  - Xe tắt dần ở 64–80 m phía trước: 105, 150, 273, 133.
  - Xe 213 và 251 chồng lên nhau trong 1,2 s (23,25–24,42 s).

## 2. Đề xuất

**A. Kéo dài hình học bằng số đo.**
- Nối tim tuyến sau s = 614,7 bằng cung độ cong không đổi κ ≈ 7,8·10⁻⁴ rad/m, dốc −0,2 %.
- Chỉnh κ bằng cách khớp vị trí ảnh của vạch sơn ở 30–80 m trong các khung 340–358. Sai 1 m ngang ở 70 m bằng khoảng 27 px, nên đo được.
- Phía sau s = 0, đường gần thẳng (0,0002°/m): kéo tới −60 m, giữ dốc 2,7 %.
- Ghi vào `road.json`: `st` từ −60 tới 900, và `meas: [8.5, 686]`.

**B. Phần đuôi đo được, s = 614,7 → 686.**
- Chạy bước 05 ở chế độ "đuôi" trên dải s mới. Các ứng viên DOFF tự lùi về khung cuối, nên độ phân giải giảm dần một cách tự nhiên.
- Bước 07 dò vạch:
  - vị trí ngang đo được tới khoảng 690;
  - pha vạch đứt đo được tới khoảng 675, chỗ vạch dài 3,05 m còn phủ ít nhất 2 px;
  - xa hơn, vẽ tiếp theo chu kỳ 12,2 m, khoá pha theo 100 m cuối.

**C. Dựng bù theo thống kê, ở s > 686, ở s < 30 chỗ có 0 mẫu, và ở −60…0.**
- Màu: trung vị của từng hàng ngang (giữ vệt bánh xe và lề sáng), cộng hạt nhựa chép theo khối từ vùng đo cạnh đó (s 560–640 và 30–90), xếp thẳng hàng theo lat.
- Thay hẳn kiểu "chép cột", vốn tạo vệt sọc.
- Vạch sơn theo quy cách: lat đo được, chu kỳ 12,2 m, rộng như đo.
- Trộn sang vùng đo trong 20 m theo trọng số tin cậy. Nhân hệ số màu từng hàng để khớp với 20 m đo liền kề.

**D. Nhãn nguồn.**
- Thêm ảnh `road_src` (0 = lấp, 1 = 1–2 mẫu, 2 = ≥ 3 mẫu) và cờ trên từng vạch (`seg_src`).
- Tham số `src=1` tô màu nguồn: lam là số đo, hổ phách là dựng bù.
- Xe: trong khoảng [t0, t1] là đo, ngoài khoảng đó là ngoại suy.

**E. Xe.**
- Bỏ cổng S_END. Đặt xe theo tim tuyến kéo dài; cổng đầu tuyến đổi thành `sstep(−60, −50, s)`.
- Xe có t0 ≤ 0,1 hoặc t1 ≥ LEN − 0,1 phải hiện 100 % ở biên, tức đặt pre/post ≥ 1.
- Xe vượt (v > v_ego) nhận pre đủ để đi ra từ phía sau camera bám đuôi.
- Rà lại lat của xe 213: lat = 2,05 nhưng lat_meas = −4,31.

## 3. Tự phản biện

- **Thứ tự bắt buộc.** A phải đúng thì B và E mới có giá trị. Nếu κ sai, vạch gãy ở 614,7 và xe ở 100 m lệch tới 4 m.
- **Phần đuôi dễ bám bóng xe.** Xe phía trước chạy gần cùng tốc độ nên đứng yên trong ảnh và che theo mặt nạ. Vì vậy phần thấy được chỉ còn 0,84 ở s = 680 và 0,65 ở 690. Số mẫu ít khiến trung vị khó loại vật động.
- **Chạm thời gian phát lại.** Phương án này không làm mượt khung hình mà chỉ lấp nội dung, nên phải ghép với phương án lo độ mượt. Ngoài ra `heading()` bị kẹp ±1,6 s ở hai đầu, nên tốc độ quay giảm khoảng một nửa từ t > 28,2.
- **Phần ít người thấy.** Đoạn s < 0 chỉ lộ 0,4 s và đoạn > 700 nằm trong sương (fog.near = 110). Chi phí chính nên dồn vào 30 m đầu, đoạn 614–686 và phần xe.
- **Rủi ro giả tạo.** Hạt nhựa chép theo khối có thể lặp hoặc quá sạch so với video. Phải đo, không tự khen.

## 4. Công sức và tiêu chí nghiệm thu

**Công sức ước 3–4 ngày agent:**

| Hạng mục | Thời gian |
|---|---|
| Hình học và khớp κ | 0,5 ngày |
| Bước 05/07 đuôi và ảnh nguồn | 1 ngày |
| Dựng bù thống kê | 0,5 ngày |
| Trang xem (lưới −60…900, `pOn` có độ lệch s, ARC kéo dài, cổng xe) | 1 ngày |
| Công cụ đo | 0,5 ngày |

**Tiêu chí nghiệm thu:**

1. **Không còn đất trống.** Ở mọi t trong 0 → 29,8 s (bước 1/12 s, camera bám đuôi 960×540), không có điểm ảnh "đất" trong dải lòng đường ±15,8 m, trong tầm 250 m.
2. **Mối nối không lộ.** Ở s = 0, 614,7, 686 và mép mỗi vùng lấp: bước độ sáng dọc tuyến ≤ 3 % và ΔE ≤ 3, trên cửa sổ ±2 m từng dải ngang 1 m. Vạch nhảy ngang ≤ 0,1 m.
3. **Chế độ đo (CMP).** Ở khung 340, 350 và 358, PSNR vùng lòng đường không thấp hơn trung vị của toàn tuyến quá 1 dB. Đo mức gốc trước khi sửa.
4. **Xe.**
   - Trong 28,4–29,8 s: ít nhất 6 xe có α > 0,5 trong khung nhìn, hiện nay là 1.
   - Ở t = 0: mọi xe có t0 ≤ 0,1 có α = 1.
   - Không xe nào trong tầm 40 m đổi α quá 0,3 trong 0,5 s.
   - Không còn cặp xe chồng nhau, hiện nay có 4 cặp.
5. **Nhãn nguồn.** `road.json` và `vehicles.json` khai báo phạm vi số đo. Ảnh `src=1` ở t = 0, 15 và 29,8 được lưu vào docs.
6. **Độ mượt.** Điểm giật đo bằng `make smooth` trên 0 → 29,8 s không vượt 21 trung bình. Các đoạn 0–1,6 s và 28,4–29,8 s không vượt trung vị của đoạn giữa quá 20 %.
