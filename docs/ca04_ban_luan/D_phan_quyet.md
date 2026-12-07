# D. Phán quyết của người phản biện độc lập

## 1. Kiểm chứng khẳng định then chốt
| # | Khẳng định | Kết quả |
|---|---|---|
| 1 | B: điểm giật của khung kết xuất là 10,5, của real.mp4 là 2,3 | **Đúng.** Chạy lại `continuity.py` ra 10,46 và 2,31. Tự dựng lại 121 khung ở 1280×720 aa=0 được 1,63 s/khung, khớp số 1,57 của B. |
| 2 | B: nguồn chập chờn là "splat xa phía trái (cột điện, dây)" | **Sai.** `continuity.py` vẽ khung đỏ theo `ô×20`, tức mặc định ảnh 640×360. Với ảnh 1920×1080, khung đỏ bị lệch đi 3 lần. Định vị lại đúng thì **95 % điểm giật (288/303)** nằm ở góc dưới trái, chính là vạch đứt gần camera đang quét qua (`D/r1080_top_fixed.jpg`). Nửa trên khung ảnh có điểm 0. real.mp4 cũng dồn 97 % vào cùng vùng này. |
| 3 | (thử mới) Nhoè chuyển động có chữa được không | **Có, nhưng chỉ một phần.** Cùng đoạn 12–13 s: ảnh sắc 11,0; trộn 2 khung con (dựng 60 Hz, trộn từng cặp) còn 5,8; trộn 4 khung con (dựng 120 Hz) còn 4,7; real.mp4 là 2,4. Phần còn lại vẫn là vạch đứt, vì camera bám đuôi thấy vạch to hơn camera gốc. |
| 4 | C: cổng `1−sstep(S_END−14, S_END−2, s)` xoá xe ở cuối tuyến | **Đúng**, nhưng còn thiếu một chỗ. Dòng 569 có cổng trên. Dòng 562 có thêm điều kiện `near … s < S_END − 2`, phải sửa cả hai. `vehicles.json` có 7 vết xe kéo tới t ≥ 29,5. `road.json` kết thúc ở s = 614 đúng lúc t = 29,81. |
| 5 | C: kéo thẳng theo tiếp tuyến thì lệch 1,9 m ở 70 m | **Đúng.** Đo độ cong trên đoạn 540–614 m được 0,0448°/m, và κs²/2 = 1,92 m. |
| 6 | C: 30 m đầu có 97/68/44 % điểm lấp | **Đúng nhưng phóng đại.** Đó là số trên toàn bề ngang. Trong 4 làn (`fill_lane`) chỉ còn 93/34/15 %. Đường nối cứng ở t = 1,6–3 s vẫn thấy rõ trong `ends_sheet.jpg`. |
| 7 | A: `drawMini` ném lỗi khi t < −0,09 | **Đúng.** `i0 = floor(t·12) ≤ −2` thì đọc `P[−1].x`. |
| 8 | A: hold=1 vẫn quay vòng ở t > 25,8 | **Đúng** (dòng 663). Vì vậy mọi số đo độ mượt trước nay chưa từng phủ 25,8–29,8 s. |
| 9 | A: shader mặt đường không có sương | Chưa kiểm được. |

Thêm một lưu ý về số đo. Mốc "≈21" lấy từ `make smooth` (bước 0,125 s, ảnh 640×360), còn 10,5 lấy với bước 1/30 s. Hai số không so được với nhau, nên cần thống nhất một quy trình đo.

## 2. Chấm điểm (1–5)
| | Chân thực | Không giật: trang / mp4 | Phủ trọn 29,8 s | Kiểm được không GPU | Rủi ro, công sức |
|---|---|---|---|---|---|
| A thời gian thực | 2 (soi gương 400 m là bịa) | 4 / 1 | 4 | 3 | 2 (22–28 giờ) |
| B offline | 2 | 1 / 4 (chưa có nhoè, đọc sai nguồn) | 2 (chỉ che bằng mờ dần) | 5 | 4 (thời gian đo đã xác nhận) |
| C nội dung | 4 | 2 / 2 | 4 | 4 | 2 (3–4 ngày, đuôi bước 05 rủi ro) |

## 3. Mâu thuẫn và bổ sung
- **Kéo dài mặt đường.** A soi gương tới −400 và 1015 m. C dùng số đo tới 686 m, rồi dựng bù thống kê tới 900 m. **Chọn C**, thêm sương cho phần kéo dài như A đề xuất. Quá 700 m đã nằm trong sương (110 → 260 m), nên không cần đi xa như A.
- **Độ xác định.** B chạy đà 60 khung, A tính giải tích `prevSpd/brake/roll/sway`. **Chọn A**: rẻ, một lần sửa giúp cả trang lẫn phim, và bỏ được bước chạy đà.
- **Đo "không lộ mép".** A có `edge=1` và footprint, C có tiêu chí "0 điểm đất". **Ghép hai cái:** dùng `edge=1` để đo tiêu chí của C.
- **Góc máy.** B đã chứng minh chỉ chọn góc máy thì không chữa được hai đầu, đúng như C nói. Vì vậy phương án mờ dần hoặc sương che của B chỉ là dự phòng.

**Cả ba bỏ sót:**
1. Lỗi vẽ khung đỏ trong `continuity.py`, dẫn tới chẩn đoán sai nguồn chập chờn.
2. Nhoè chuyển động là đòn bẩy lớn nhất cho phim: giảm điểm giật 2,3 lần.
3. Điều kiện `near` ở dòng 562.
4. Hai mốc độ mượt không cùng thước đo.
5. Không ai đo vùng vạch gần camera, trong khi đây là nơi gây giật chính và là đặc thù của camera bám đuôi, không phải lỗi splat.

## 4. Quyết định
**C (nội dung) → phần lõi của A (LUT, hàm thuần của t, phủ thời gian) → B (phim) có nhoè chuyển động.** Chủ dự án nhận **cả hai**:
- **Trang xem**: Trình diễn và Tự lái chiếu trọn 0 → 29,83 s, không phủ màn, không lộ đất.
- **Tệp `film_29s8.mp4`**: 894 khung, 30 khung/giây, 1280×720, ≤ 12 MB, đăng kèm trang. Đây là nơi duy nhất chứng minh được "không giật, không mất khung". Trên trang, ta chỉ hứa code không tự gây khựng, và đo bằng `?perf=1` trên MacBook.

**Cắt hoặc hoãn:**
- `pacer` khoá 60 Hz, độ phân giải động không cấp lại bộ nhớ, đường nóng không cấp phát, giảm ghi DOM: không đo được ở đây và lợi chưa chứng minh. Hoãn cho tới khi `?perf=1` có số liệu xấu.
- Soi gương 400 m và lặp cột (A).
- Khớp κ bằng ảnh (C): dùng κ hình học từ road.json.
- Phim 60 khung/giây, chữ chèn vào phim, bản ghép với real.mp4: chỉ giữ nội bộ, vì video đầu vào không được công bố.

## 5. Các mốc (tuần tự, ≈ 9,5 giờ máy)
**M0 (0,75 giờ): thước đo và chốt chặn**
- Bỏ quay vòng khi hold=1; kẹp `i0` trong `drawMini`.
- Sửa toạ độ khung đỏ trong `continuity.py`, và cho tham số hoá bước đo.
- Thêm `make smooth V= T0=0 T1=29.8 STEP=0.0333` cùng một mục tương ứng trên real.mp4.
- Nghiệm thu: `make smooth` chạy hết 0 → 29,8 không bị reset; ghi mốc gốc theo từng giây; `node tools/smoke.js` không lỗi.

**M1 (2 giờ): hình học và thời gian**
- Kéo dài tim tuyến: cung κ = 7,8·10⁻⁴ từ 614,7 tới 900 m; đoạn thẳng có dốc từ 0 lùi về −60 m.
- Dựng LUT `posAt/heading/arcAtT/tAtArc` cho t ∈ [−4; LEN + 4].
- Tính `prevSpd/brake/roll/sway` giải tích.
- Nghiệm thu:
  - Ở t = 29,8, heading lệch tiếp tuyến < 0,2°.
  - Hai phiên độc lập, 19 khung, không chạy đà, sai khác ≤ 2 mức xám (`render_probe.js` + so ảnh).

**M2 (2,5 giờ): mặt đường hai đầu**
- Dựng bù thống kê cho [−60; 0] ∪ [614,7; 900], thay kiểu chép cột ở 0–30 m.
- Vạch sơn theo quy cách, khoá pha.
- Sương cho phần kéo dài.
- Đuôi đo được tới 686 m: giới hạn 1 giờ, không xong thì bỏ.
- Bổ sung `edge=1` và `src=1`.
- Nghiệm thu:
  - Điểm đỏ ở `edge=1` = 0 với mọi t, bước 1/12 s, ở camera Tự lái mặc định và mọi cảnh show.
  - Bước độ sáng tại s = 0 và s = 614,7 ≤ 3 %.
  - PSNR CMP vùng đường ở khung 340/350/358 ≥ mốc gốc (`make measure`).

**M3 (1 giờ): xe**
- Nới cả hai cổng S_END; xe ở biên đặt pre/post ≥ 1; xe vượt có pre đủ dài; sửa lat của xe 213.
- Nghiệm thu (chạy lại `c_vehicles.py`):
  - Trong 28,4–29,8 s có ≥ 6 xe với α > 0,5.
  - Ở t = 0, mọi xe có t0 ≤ 0,1 có α = 1.
  - 0 cặp xe chồng nhau.

**M4 (1 giờ): kịch bản phủ trọn**
- Show: t = tau − 1,1. Tự lái: vòng −0,7 → LEN + 0,7, chỗ nối trong phần kéo dài.
- Nghiệm thu:
  - `#fade` = 0 với mọi t ∈ [0; 29,83], bước 1/12 s, ở cả hai chế độ.
  - `smooth` trên 0 → 29,8: các giây 0–1,6 và 28,4–29,8 không vượt trung vị đoạn giữa quá 20 %.

**M5 (2 giờ, phần lớn chạy nền): phim**
- `tools/render.js`: đồng hồ ảo, `__grab` gắn ngay khi đặt t, đoạn 150 khung, `frames.log`.
- Trộn 4 khung con ở 120 Hz cho mỗi khung ra, 1280×720 aa=0 (≈ 100 phút). Trước đó dựng bản nháp 640×360 không nhoè (≈ 10 phút) để duyệt.
- Mã hoá x264, CRF 23.
- Nghiệm thu:
  - `ffprobe -count_frames` = 894, 30/1, 29,80 ± 0,04 s.
  - `framemd5`: 894 mã băm khác nhau.
  - Tệp ≤ 12 MB.
  - Điểm giật mỗi giây ≤ 2,5 lần sàn real.mp4 (đo hôm nay là 2,0 lần).
  - Dựng lại 30 khung ngẫu nhiên: sai khác ≤ 2 mức xám.

**M6 (0,5 giờ): đăng**
- Trang có liên kết "Phim dựng 29,8 s", thêm `?perf=1` tối giản.
- README ghi rõ phần đo và phần dựng bù.
- Smoke sạch, rồi commit.

Nếu thiếu giờ, bỏ theo thứ tự: đuôi đo được ở M2 → nhoè 4 khung con, hạ xuống 2 khung con (5,8 điểm, ≈ 50 phút) → `?perf=1`.
