# Bối cảnh cho vòng "video dựng dài đủ, chân thực, không giật, không mất khung"

## Yêu cầu của chủ dự án (nguyên văn, tiếng Việt)
"Huy động các agent của bạn tự lập kế hoạch bàn luận phản biện và chọn hướng tốt nhất mục tiêu độ chân thực không giật hay mất khung ảnh, kéo dài video dựng lên 60 giây hoặc bằng video gốc nếu video gốc dưới 60 giây"

Diễn giải: video gốc ca 04 dài 29,8 s (< 60 s) nên "video dựng" phải dài bằng video gốc, tức phủ trọn 0 → 29,8 s của hành trình. Mục tiêu chất lượng: chân thực, không giật (stutter), không mất khung (dropped frames).

## Dự án
Repo `/home/claude/reality-view`, ca `cases/04-cao-toc-arizona-tesla` (thư mục làm việc). Tái hiện tính năng "Reality View" của Tesla: dựng lại cảnh 3D từ một video ghi màn hình Tesla FSD (xa lộ Loop 202, Arizona, 29,8 s, lấy 12 khung/giây = 359 khung, 1600×900), rồi xem bằng camera ảo bám đuôi trong trình duyệt.
- Trang xem: `viewer/index.html` (~790 dòng, three.js r180 + Spark để vẽ Gaussian splat, một file, các dòng rất dài). Dữ liệu: `viewer/align.json` (tư thế camera 359 khung), `viewer/road.json` + `road_*.jpg` (ảnh ghép mặt đường, s = 0 → 614,7 m), `viewer/paint.json` (vạch sơn), `viewer/vehicles.json` (32 xe phát lại, mỗi xe có t0, t1, pre, post, nút đường cong), `viewer/objects.json` + `viewer/obj/` (biển, cột dựng lại), `viewer/scene.wasm` (8,3 nghìn splat, đã lọc bóng ma), `viewer/horizon.png` (dải núi xa), `viewer/real.mp4` (video gốc, không có trong git).
- Các chế độ: `m=show` ("Trình diễn", có kịch bản các cảnh SHOTS, tau chạy 0 → SHOW_LEN = min(48, LEN − 1,4 − T0) = 26,8 s, ánh xạ thời gian video t = T0 + tau với T0 = 1,6, nên chỉ phủ t = 1,6 → 28,4 s, 4,6 s cuối phủ màn và chữ kết); `m=drive` ("Tự lái", camera bám đuôi, vòng lặp t = 3 → LEN − 4 = 25,8 s rồi quay lại, phủ sương 0,7 s chỗ nối). Tham số: `hold=1` (đứng yên thời gian), `t=`, `tau=`, `ui=0`, `gov=0` (tắt bộ điều tốc chất lượng), `pr=1`.
- `window.__rv` cho phép đặt `t`, `tau`; `window.__grab` (hàm gọi ngay sau khi dựng một khung, đọc được canvas `#gl`).
- Lý do hiện cắt hai đầu: `heading(t)` dùng posAt(t ± 1,6) bị kẹp ở biên; camera bám đuôi lùi 6–7 m sau xe nên ở t ≈ 0 camera đứng trước đầu mặt đường dựng (s < 0 không có mặt đường ảnh ghép); ở cuối, camera nhìn xa 100+ m về trước nên thấy hết mặt đường ở s > 614,7; xe phát lại cũng ngoại suy ở hai đầu. Cảnh dựng bù (đất, cây bụi, hộ lan, lòng đường chiều ngược lại, dải chân trời) đã kéo dài ra ngoài 0 → 615 m; ảnh ghép mặt đường và vạch sơn thì không.
- Đã có công cụ: `tools/shoot.js` (chụp một trạng thái), `tools/continuity.js` + `tools/continuity.py` (`make smooth V=…`: đi tuyến theo bước đều ở hold=1, đọc canvas sau mỗi khung, chấm "điểm giật" — bản 1.2 trung bình ≈ 21, xem docs), `tools/smoke.js` (kiểm lỗi console mọi chế độ), `measure/measure.js` + `score.py` (độ giống ở 6 khung giữ lại).
- Máy: container đám mây 2 nhân CPU, 7 GB RAM, không GPU; Chromium headless + Playwright có sẵn, WebGL chạy SwiftShader (phần mềm): đo được ~0,7–1,2 s mỗi khung ở 480×270 khi có splat và hậu kỳ, chậm hơn nhiều ở 1280×720. ffmpeg có sẵn. Không có GPU, nên không thể đo FPS thật; máy người dùng là MacBook (không truy cập GPU được từ đây).
- Trang được đăng làm Artifact (trang web tĩnh, CSP chỉ cho script từ vài CDN; tệp lớn tới 16 MB mỗi tệp text, 15 MB nhị phân; mp4 phục vụ được nếu dưới 15 MB).
- Bối cảnh chất lượng hiện tại (bản 1.2): khung giữ lại PSNR 22,77 dB, SSIM 0,850, LPIPS 0,425; độ liền mạch: điểm giật trung bình ≈ 21 (bản 1.1, đo trên đoạn 3 → 25,8 s); đã có: đường camera làm mượt Gauss 0,25 s, xe nội suy bậc ba và hiện/ẩn dần, nạp sẵn mọi mẫu xe và biên dịch shader dưới màn chờ.

## Ràng buộc cứng
- Trả lời người dùng bằng tiếng Việt. Video đầu vào là của người khác: chỉ nghiên cứu nội bộ, không commit `viewer/real.mp4` hay `input/`; mọi sản phẩm phái sinh đã được commit như trước.
- Không dùng mã open-reality-view (PolyForm NC), không dùng Ultralytics (AGPL), không chạy Difix (chờ chủ dự án).
- Không đưa email cá nhân vào yêu cầu mạng. Mạng của container chỉ tới kho gói (pip, npm, GitHub).
- Commit kèm hai dòng ghi công (người điều phối lo phần này).
