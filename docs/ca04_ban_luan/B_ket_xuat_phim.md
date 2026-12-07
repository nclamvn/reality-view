# Phương án B: kết xuất xác định (offline) thành tệp mp4

## Ý tưởng
Máy tự dựng từng khung k = 0 … 893 ở thời điểm t = k/30 (khớp đúng khung k của real.mp4, 30 khung/giây, 894 khung, 29,8 s). Chromium headless dựng xong một khung thì đọc canvas `#gl` qua `window.__grab`, rồi ffmpeg ghép thành H.264. Tệp ra không thể rơi khung hay giật vì máy chậm, và xem trên máy nào cũng giống nhau.

## Đã đo thật (container 2 nhân, SwiftShader)
Script thử để trong scratchpad (`b_offline/render_probe.js`, `prof.js`). Không sửa repo: trang được phục vụ từ một bản sao (`b_offline/vroot`), chỉ khác một dòng là bỏ lệnh quay vòng `tPath > LEN − 4`. Có thêm đồng hồ ảo qua `addInitScript`: `performance.now` và tham số của rAF đều lấy `__vt = t·1000`.

| Cấu hình (Tự lái, mỗi khung dựng 1 lần) | giây/khung | 894 khung (30/s) | 1788 khung (60/s) |
|---|---|---|---|
| 1280×720, aa=0 | **1,57** | **23 phút** | 47 phút |
| 1280×720, MSAA 4× (mặc định khi dpr=1) | 2,82 | 42 phút | 84 phút |
| 1920×1080, aa=0 (thu về 720p, giống màn Retina) | 2,66 | 40 phút | 79 phút |
| 2 tiến trình 1280×720 chạy song song | 4,07 mỗi tiến trình, tức 2,04 cho cả hai | chậm hơn chạy một | |

- Mở trang mất thêm 17–40 s mỗi phiên.
- Chạy song song không có lợi vì SwiftShader đã dùng cả 2 nhân. Thông lượng còn kém đi khoảng 30 %.
- Cách chờ khung cũ trong continuity.js (rAF, rồi gắn `__grab`) dựng 2–3 lần cho mỗi ảnh, nên mất 6–12 s/khung. Gắn `__grab` ngay lúc đặt `t` thì chỉ dựng 1 lần, còn 1,57 s.
- Giá đọc canvas: lần `toDataURL` đầu tiên phải chờ GPU phần mềm dựng xong (1,3–2,2 s). Bản thân bước mã hoá ảnh chỉ tốn 10–45 ms.
- Ảnh chụp ngay khung đầu (N=1) và ảnh chờ thêm một khung (N=2) gần như trùng nhau: sai khác trung bình 0,01–0,02 mức xám. Spark sắp xếp splat kịp, không cần khung chờ.
- Độ xác định: hai phiên độc lập dựng cùng 19 khung PNG thì 0/19 khung trùng từng bit. Chỗ lệch chỉ chiếm 0,03–0,4 % điểm ảnh và nằm gọn trên xe mình. Nguyên nhân là đèn phanh, độ nghiêng và `prevSpd` được lọc theo số khung, mà số khung lúc nạp trang (chạy theo đồng hồ thật) mỗi phiên một khác. Cách chữa: chạy đà khoảng 60 khung trên đồng hồ ảo trước khung đầu, phần dư còn 0,92⁶⁰ ≈ 0,7 %.
- Mã hoá 30 khung 1080p thu về 720p, preset slow, bằng 1 s video: CRF 20 → 480 KB, CRF 23 → 277 KB, CRF 26 → 160 KB. Ngoại suy cho 29,8 s, CRF 23 ≤ 8,3 MB, dưới 15 MB. CRF 20 gần chạm 14,3 MB nên rủi ro. ffprobe đọc đúng 30 khung, thời lượng 1,000 s.
- Độ liền mạch: chạy `continuity.py` trên 30 khung đã kết xuất (t = 12 → 13 s, bước 1/30 s) được điểm trung bình **10,5** (p95 44, 11/29 bước vượt ngưỡng). Cũng thuật toán ấy trên chính real.mp4 cùng đoạn cho **2,3** (p95 14). Vết nhảy nằm ở splat xa phía trái (cột điện, dây). Nghĩa là kết xuất offline xoá được giật do thời gian, nhưng **không xoá được chập chờn của nội dung**.

## Chọn thông số
- **30 khung/giây.** Khớp từng khung với real.mp4, dữ liệu tư thế gốc chỉ có 12 khung/giây, và chỉ tốn một nửa thời gian so với 60. 60 khung/giây (hoặc trộn 2 khung con để có nhoè chuyển động) để thành tuỳ chọn.
- **Dựng 1920×1080 aa=0 rồi thu về 1280×720 (lanczos).** Cạnh mịn tương đương MSAA, gần với ảnh trên màn Retina của MacBook. Mất khoảng 40 phút. Bản nháp dựng thẳng 1280×720 aa=0 trong 23 phút.
- **Camera: kiểu Tự lái, nhưng là hàm thuần của t.** Công cụ đặt `__rv.drive.{yaw,h,dist}` cùng giá trị đích mỗi khung (đã thử), nên bộ lọc mũ theo dt không còn tác dụng. Không dùng kịch bản Trình diễn, vì lời dẫn, số liệu, màn mở và màn kết của nó là lớp HTML, không nằm trong `#gl`. Muốn có chữ thì ghép bằng `drawtext` của ffmpeg, hoặc chụp màn hình trang, nhưng cách đó chậm gấp khoảng 8 lần.
- **Mã hoá:** libx264 preset slow, CRF 23, yuv420p, `-movflags +faststart`, GOP 60.
- **Video gốc:** bản đăng chỉ có cảnh dựng, có thể chèn video gốc nhỏ ở góc bằng `overlay`. Bản kiểm nội bộ ghép trên dưới với real.mp4 theo đúng chỉ số khung. Công bố khung hình gốc hay không là việc chủ dự án quyết.
- **Chạy:** Bash chạy nổi chỉ được 10 phút, nên chia thành đoạn 150 khung, mỗi đoạn có 60 khung chạy đà, cho chạy nền và nối tiếp được theo chỉ số khung. Ghi `frames.log` gồm k, t và sha1 của từng khung.

## Hai đầu video (đã dựng và xem ảnh)
- **t = 0:** camera lùi 6,2 m, đứng ở s ≈ −6, nên khoảng 40 % đáy khung là cát. Đến t = 0,5 thì đã ổn. Lỗi chỉ kéo dài khoảng 0,3–0,4 s đầu.
- **Cuối:** từ t ≈ 28,5 đã thấy đường cắt ngang chỗ mặt đường hết. Đến t = 29,8 thì phía trước xe là cát. Lỗi kéo dài khoảng 1,3 s.
- Đã thử xoay camera 150° sang phải: camera xuyên qua thùng xe tải ở t = 28,6. Thử cẩu lên và xoay sang trái: dưới chân xe vẫn lộ cát, xe tải đang mờ dần thì trông như bóng ma. **Chỉ chọn góc máy thì không chữa được đầu cuối**, vì ảnh ghép mặt đường dừng đúng tại vị trí xe.
- Đề xuất trong phạm vi kết xuất:
  - Đầu: mờ dần từ đen trong 0,5 s, nội dung vẫn tính từ t = 0.
  - Cuối: kéo sương lại gần (cần một tham số trang, ví dụ `fogEnd=1`) từ t = 28,3, rồi mờ ra trắng trong 0,6 s cuối. Ở bản ghép với video gốc thì chỉ nửa dựng mờ đi.
  - Chữa tận gốc là kéo dài ảnh ghép mặt đường và vạch sơn thêm khoảng 120 m ở cuối và 15 m ở đầu. Việc đó thuộc dây chuyền dựng, không phải phương án này.

## Kiểm chất lượng khách quan
1. Chạy `ffprobe -count_frames`: số khung phải là 894, `r_frame_rate=30/1`, thời lượng 29,80 ± 0,04 s.
2. Chạy `ffmpeg -f framemd5`: đủ 894 mã băm khác nhau, không khung lặp. Đối chiếu `frames.log` để biết t của khung k đúng bằng k/30.
3. Chạy `continuity.py` trên toàn bộ khung kết xuất và trên khung real.mp4 cùng đoạn (làm sàn), báo tỉ số giữa hai bên theo từng giây.
4. Dựng lại 30 khung ngẫu nhiên ở phiên mới: sai khác tối đa phải ≤ 2 mức xám.
5. Bản ghép trên dưới với real.mp4 để mắt người duyệt. Chạy `measure` để xác nhận độ giống không đổi (cùng một trình dựng).

## Tự phản biện
- **Không tương tác được.** Đây là phim, không phải Reality View. Trang xem trên MacBook vẫn giật hay không như cũ: "không giật" chỉ đúng cho tệp mp4.
- **Không chữa nội dung.** Splat chập chờn (10,5 so với sàn 2,3), xe hiện ra đột ngột, xe tải trông như hộp, đầu cuối hết mặt đường, tất cả vẫn nằm nguyên trong phim. Thậm chí lộ hơn, vì người xem tua lại được từng khung.
- **Tốn thời gian máy.** Mỗi lượt sửa mất 23–40 phút, gấp đôi nếu dựng 60 khung/giây, nên vòng phản hồi chậm.
- **Phụ thuộc SwiftShader.** Đúng chuẩn nhưng chậm. Ảnh khác GPU thật ở khử răng cưa và độ chính xác số, ngoài ra không có gì.
- **Mất lớp giao diện.** Không có lời dẫn, bản đồ nhỏ hay tốc độ, trừ khi dựng lại bằng ffmpeg.
- **30 khung/giây không có nhoè chuyển động** nên có thể thấy lắc rung nhẹ khi camera xoay.
- **Xác định chưa tuyệt đối.** Cần bước chạy đà, và phải kiểm lại sau mỗi lần sửa trang.

## Công sức và tiêu chí nghiệm thu
- **Công sức khoảng 1–1,5 ngày.**
  - `tools/render.js` (khoảng 100 dòng: đồng hồ ảo, camera theo kịch bản, chia đoạn, ghi log): 0,5 ngày.
  - Tham số trang `loop=0` và `fogEnd` (vài dòng), mục `make film` và `make film-check`: 0,25 ngày.
  - Hai lượt chạy (nháp 23 phút, bản đăng 40 phút) cộng thời gian kiểm: 0,5 ngày.
- **Nghiệm thu, đo được:**
  - Đúng 894 khung, 30/1, thời lượng 29,80 s.
  - 894 mã băm khác nhau.
  - Tệp đăng ≤ 12 MB.
  - Không có lỗi console.
  - Sai khác khi dựng lại ≤ 2 mức xám.
  - Điểm giật trung bình ≤ 2 lần sàn của real.mp4 trên từng giây. Hiện chưa đạt (khoảng 4,5 lần), nên tiêu chí này phải đi cùng phương án sửa nội dung.
