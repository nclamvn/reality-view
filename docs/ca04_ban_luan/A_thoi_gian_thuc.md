# Phương án A: Thời gian thực trước hết

Mục tiêu: chính trang xem (Trình diễn, Tự lái) chiếu trọn t = 0 → 29,83 s không bị phủ màn, không lộ mép thế giới, không có nguồn khựng nào do code. Độ giống ảnh (PSNR/SSIM) giữ nguyên; phương án này lo phần phủ thời gian và độ mượt.

## 1. Vì sao hiện chỉ phủ 1,6 → 28,4 s (show) và 3 → 25,8 s (drive)
- `posAt()` kẹp u vào [0, 358], còn `heading()` lấy posAt(t ± 1,6), nên ở hai đầu hướng xe thành dây cung lệch phía. Vì đoạn đầu tuyến đi thẳng nên sai số nhỏ (≈0,9° ở cuối, nơi đường cong bán kính ≈1,5 km).
- Mặt đường ảnh ghép (`road.json`, s 0 → 614,7) và vạch sơn (`paint.json`, bảng `pOn` kẹp ở biên) dừng đúng ở hai đầu. Ở t = 0, `chaseCam` lùi 6,6 m, nên mép dưới khung thấy đất từ s ≈ −3 m. Ở t = 28,4 (s = 574) mép đường chỉ còn cách camera 47 m, tức ≈26 điểm ảnh dưới đường chân trời ở 540p. Shader mặt đường không dùng `scene.fog` và R = 1300, nên mép không chìm vào sương. Trong Tự lái, người xem xoay ngược 180° hoặc kéo lên cao 17 m là thấy mép ngay, kể cả trong đoạn đang chạy.
- Xe phát lại: `tAtArc` kẹp vào [0, S_END], còn độ hiện `al` có thừa số sstep(2,14,s)·(1−sstep(S_END−14,…)), nên mọi xe phía trước xe mình mờ dần ở cuối tuyến.
- Lỗi tiềm ẩn nếu cho t < 0: `drawMini` có vòng `for (i = i0 …) P[i]` với i0 âm. Từ t < −0,09 s nó ném lỗi mỗi khung, làm treo trang. `syncVid` sẽ tua video ngoài [0, LEN] liên tục. `updRoute` kẹp ở LEN − 0,01, làm vệt dẫn bị dồn lại. Trong Tự lái, lệnh `tPath > LEN − 4 → 3` chạy cả khi hold=1, nên không thể soi t > 25,8.

## 2. Phủ trọn 0 → 29,83 s
1. **Bảng tra quỹ đạo kéo dài**: hàm mới `buildPathLUT()` thay phần lõi của `posAt/heading/groundY/arcAtT/tAtArc/speedAt`.
   - Lấy mẫu PS ở 120 Hz vào Float32Array, có thêm TB = 25 s phía sau và TF = 15 s phía trước.
   - Ngoại suy theo hệ đường: tốc độ không đổi (15,3 m/s ở đầu, 28,3 m/s ở cuối) và giữ nguyên độ lệch ngang của xe mình so với tim đường.
   - Độ dốc y giảm về 0 trong 100 m. Hướng nối đúng tiếp tuyến của `rw()`, nên mọi lớp dùng chung một hình học.
   - Kết quả: heading đối xứng ở mọi t, cung s âm hoặc vượt 615 m hợp lệ, không cấp phát bộ nhớ mỗi khung (đọc theo chỉ số). `origPose` và CMP vẫn dùng P gốc.
2. **Mặt đường kéo dài**: thêm hàm `roadExt()` với hai lưới, s ∈ [−400, 0] và [614,7, 1015].
   - Mặt nhựa lấy từ chính ảnh ghép theo kiểu "ping-pong": soi gương một đoạn sạch 40 m (s 40–80 cho phía sau, 560–600 cho phía trước), mỗi đoạn lệch u ngẫu nhiên, nên không có đường nối và không lặp rõ.
   - Vạch sơn nối tiếp theo thủ tục: lat lấy ở mẫu đầu hoặc mẫu cuối của `paint.json`; vạch đứt giữ đúng chu kỳ và pha đo từ `seg`, vạch liền thì để liền.
   - Thêm sương theo khoảng cách camera (110 → 260 m như `scene.fog`), chỉ áp cho lưới kéo dài, và nối với tile 0/4 bằng dải trộn 6 m.
   - Nới `S0/S1` của hộ lan, `opp_road` và cây bụi để cùng phủ [−400, 1015].
   - Tuỳ chọn (2 giờ): lặp cột đèn của `objects.json` theo khoảng cách đo được.
3. **Xe phát lại** (`updTraffic`): đổi giới hạn s sang [S_MIN + 14, S_MAX − 14] và dùng `tAtArc` mở rộng. Xe sẽ chạy tiếp với tốc độ ở nút cuối, như `vehS` đã làm sẵn.
4. **Kịch bản Trình diễn mới** (`SHOTS`, `T0`, `SHOW_LEN`): t = tau − 1,1.
   - Tấm tên chạy ở t ∈ [−1,1; 0], dưới màn phủ, khi camera đã lăn bánh trên phần đường kéo dài.
   - Nội dung rõ ràng ở t ∈ [0; 29,83].
   - Màn kết chạy ở t ∈ [29,83; 34,4] trên phần đường kéo dài phía trước. Tổng vòng là 35,5 s.
   - Các cảnh tính theo t: 0 Đầu vào (đúng góc camera gốc), 3,5 Dựng lại (lùi ra trong 3,6 s), 9,5 Camera ảo, 15 Áp sát, 20,5 Hai bên, 25,5 Tầm nhìn.
   - Cảnh cuối dùng góc 3/4 **ngoái lại** (look < 0, lệch ngang +3 m), để khung hình từ 25,5 s chủ yếu là đường đã dựng thật chứ không phải phần bịa phía trước.
   - Nếu buộc tổng đúng 29,8 s thì tấm tên và màn kết thành lớp chữ bán trong suốt đè lên cảnh đang chạy.
5. **Vòng Tự lái**: tPath chạy từ −0,7 đến LEN + 0,7. Màn sương phủ dần trên [LEN; LEN + 0,7] rồi tan dần trên [−0,7; 0], tức là chỗ nối nằm trọn trong phần kéo dài. Không reset khi hold=1.
6. **Chốt chặn**: kẹp i0 trong `drawMini`; `syncVid` dừng video và ẩn ô video ngoài [0, LEN]; `updRoute` kẹp theo LUT.

## 3. Không giật, không rơi khung
- **Mọi thứ là hàm thuần của t**, nên không cần bước thời gian cố định kèm nội suy. Cần bỏ trạng thái phụ thuộc tốc độ khung:
  - `prevSpd/brake/roll` đang trộn 0,2/0,08/0,05 mỗi khung, nên chạy khác nhau ở 60 Hz và 120 Hz. Đổi sang tính giải tích: gia tốc lấy từ speedAt(t ± 0,25), độ nghiêng lấy từ đạo hàm heading.
  - `sway` đang lấy theo `now`, đổi sang lấy theo tau.
  - Khi đó ảnh chụp ở hold=1 trùng với những gì người xem thấy ở thời gian thực.
- **Nhịp khung trên ProMotion 120 Hz** (máy Mac của người xem): nếu mỗi khung mất ~9–12 ms, rAF sẽ xen kẽ 8,3/16,7 ms và chuyển động bị rung dù số khung/giây vẫn cao. Thêm `pacer`: ước lượng chu kỳ quét từ trung vị các khoảng cách khung; khi trung vị công việc > 0,8 chu kỳ thì khoá đều 60 Hz (bỏ mỗi rAF thứ hai). dt làm tròn về bội số chu kỳ quét (lệch < 1,5 ms) để triệt nhiễu dấu thời gian.
- **Đường nóng không cấp phát bộ nhớ**: dùng vectơ nháp thay cho clone/new trong `updTraffic`, `chaseCam`, `updRoute`. Vòng `gnd` 17×groundY chuyển sang đọc LUT.
- **DOM và 2D chỉ ghi khi thay đổi**:
  - `#chap b` cache phần tử, `spd/nx` chỉ ghi khi chữ đổi.
  - `drawPip` chỉ vẽ khi chỉ số khung 12 Hz đổi.
  - `drawMini` chạy ở 30 Hz.
- **Nạp sẵn**: lưới và ảnh của phần kéo dài phải nằm trong `compileAsync` và `initTexture` dưới màn chờ.
- **Bộ điều tốc**: hiện `setPixelRatio`, `resize` và tạo lại RT MSAA gây khựng một khung mỗi lần đổi nấc. Phương án là độ phân giải động bằng viewport trong RT cấp sẵn ở mức tối đa, rồi post-pass phóng lên; nấc chỉ đổi khi đang phủ màn hoặc chuyển cảnh. `governor.js` giữ nguyên logic và thêm test cho `pacer`.

## 4. Đo khách quan
Đo được trong container:
- (a) `__rv.footprint(t, cam)` chiếu 4 góc khung và các tia dọc xuống mặt đất tới 300 m, trả về [s_min, s_max]; quét mọi t bước 1/12 s, mọi cảnh show, 36 cấu hình drive (yaw × độ cao × cự ly).
- (b) `edge=1` tô phần kéo dài màu tím và phần ngoài thế giới màu đỏ, rồi đếm điểm đỏ trong ảnh.
- (c) `continuity.js` thêm chế độ show (bước theo tau) và khoảng −0,7 → 30,5.
- (d) Tính tất định: chụp hai lần cùng t phải ra ảnh trùng nhau.
- (e) `renderer.info.programs` và số texture/geometry không tăng sau `__ready`.
- (f) Qua CDP `Performance.getMetrics`: ScriptDuration, độ tăng JSHeap và số lần GC trong 2 vòng; thời gian JS của frame() ở p99.

Không đo được ở đây: thời gian GPU thật, nhịp vsync, khung rơi thật, Safari, nhiệt độ máy. Để bù, thêm `?perf=1`: chạy 1 vòng show và 1 vòng drive trên máy thật, xuất JSON (khoảng cách khung p50/p95/p99/max, số khung > 1,5 chu kỳ quét, long task, dòng thời gian nấc điều tốc) cho người dùng dán lại.

## 5. Tự phản biện
- "Không rơi khung" không thể hứa tuyệt đối. Trình duyệt, tác vụ nền, GC hay nhiệt độ máy đều có thể làm rơi khung. Chỉ hứa được: code không tự sinh ra khựng, và tỉ lệ khung rơi đo trên chính máy người dùng.
- Phần kéo dài là dữ liệu bịa: mặt nhựa soi gương, xe ngoại suy, không có splat, biển hay cột. Từ trên cao nhìn xuống có thể nhận ra hoạ tiết lặp. Phải ghi rõ trên trang và trong README. Kịch bản show được dàn cảnh để ít nhìn vào phần này, nhưng Tự lái thì không kiểm soát được góc nhìn.
- Khoá 60 Hz trên màn 120 Hz là đánh đổi: đều hơn nhưng giảm độ mượt cực đại.
- Đo bằng SwiftShader không dự báo được nút thắt GPU (splat, MSAA, Retina). Toàn bộ phần độ mượt thực tế vẫn dựa vào số liệu người dùng gửi về.
- Phương án không làm ảnh giống video hơn. Cần đi kèm một phương án về độ chân thực.

## 6. Công sức (≈22 giờ, cộng 6 giờ tuỳ chọn)
| Việc | Giờ |
|---|---|
| LUT kéo dài | 3 |
| Mặt đường và vạch kéo dài | 4 |
| Lớp phủ và xe | 2 |
| Kịch bản show | 2,5 |
| Vòng drive và chốt chặn | 1 |
| Hàm thuần, không cấp phát, DOM | 3 |
| Công cụ đo (footprint, edge, continuity show, perf) | 4 |
| Chạy kiểm | 2 |
| Tuỳ chọn: độ phân giải động không cấp lại bộ nhớ | 4 |
| Tuỳ chọn: lặp cột | 2 |

## 7. Tiêu chí nghiệm thu
1. Ở mọi t ∈ [0; 29,83] bước 1/12 s, cả hai chế độ: `#fade` có opacity 0 và lớp chữ không che.
2. footprint: 0 vi phạm, s_min ≥ −380 và s_max ≤ 995; điểm đỏ ở `edge=1` = 0.
3. Điểm giật trung bình trên −0,7 → 30,5 ≤ 23 (mốc 21 + 10%); không bước nào vượt ngưỡng ở chỗ s = 0, s = 614,7 hay chỗ nối vòng.
4. Chụp lặp cùng t: sai khác tối đa ≤ 2 mức xám.
5. Số program, texture và geometry không đổi sau `__ready`; JSHeap tăng < 5 MB trong 2 vòng; JS frame() p99 ≤ 4 ms trong container (2 nhân).
6. Trên MacBook (`?perf=1`, Chrome và Safari, cửa sổ mặc định): sau 2 s đầu, ≤ 0,5% khung > 1,5 chu kỳ quét, không khung nào > 50 ms, nấc điều tốc ≤ 1.
