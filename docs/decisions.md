# Nhật ký quyết định

Mỗi mục ghi một lựa chọn có hệ quả lâu dài: bối cảnh, quyết định, vì sao, và điều gì sẽ khiến phải xem lại. Mục mới thêm ở cuối.

## Q1 · Cảnh lai: splat cho cảnh vật, lưới đo được cho mặt đường và dải phân cách

- **Bối cảnh.** Splat học từ một lượt xe chạy cho mặt đường mờ, lem, lỗ chỗ, vì camera nhìn mặt đường ở góc rất xiên và xe khác che liên tục.
- **Quyết định.** Mặt đường và dải phân cách là lưới three.js dựng theo số đo (bề rộng, chiều cao 1,3 m, mặt cắt F), vân ghép từ chính video. Splat gần mặt nhựa và trong khối dải phân cách bị lọc bỏ (bước 12).
- **Vì sao.** PSNR mặt đường tăng từ 14,3 dB (v12) lên 22,0 dB (v21). Lưới còn cho camera ảo đi sát mặt đường mà không lộ lỗ.
- **Xem lại khi.** Có nhiều lượt chạy qua cùng đoạn, đủ góc để splat tự học mặt đường sắc.

## Q2 · Tỉ lệ mét lấy từ OpenStreetMap, không từ cảm biến

- **Bối cảnh.** Video không có GPS hay IMU. SfM chỉ cho hình dạng quỹ đạo, chưa có đơn vị mét.
- **Quyết định.** Khớp hồ sơ góc quay của quỹ đạo SfM với hồ sơ góc quay của tuyến OSM, suy ra tỉ lệ, điểm đầu và hướng. Cổng `align` kiểm tốc độ suy ra (60–130 km/h) và độ lệch tuyến.
- **Vì sao.** Kết quả: tốc độ suy ra 109 km/h, lệch tuyến 2,66 m, sai số góc 0,77°. Mọi số đo sau đó (bề rộng làn, chiều cao dải phân cách, tốc độ xe khác) có đơn vị thật.
- **Xem lại khi.** Đoạn đường thẳng dài, hồ sơ góc quay không đủ đặc trưng để khớp. Khi đó cần GPS của video hoặc mốc đo khác.

## Q3 · Trang xem là một tệp HTML không cần build, tệp nhị phân mang đuôi `.wasm`

- **Bối cảnh.** Nơi đăng (artifact) phục vụ tệp tĩnh, giới hạn 15 MB mỗi tệp, chỉ cho tải thư viện từ vài CDN.
- **Quyết định.** `viewer/index.html` là bản nguồn duy nhất, thư viện đặt cạnh trong `lib/`, splat nén spz bậc SH 3 (9 MB), mô hình xe nén Draco. Đuôi `.wasm` để máy chủ trả đúng kiểu nhị phân.
- **Xem lại khi.** Cảnh dài hơn vài km: cần chia splat theo ô và tải dần.

## Q4 · Hậu kỳ đọc khung đệm 8 bit đánh dấu XR

- **Bối cảnh.** Chép khung đệm ra texture (`copyFramebufferToTexture`) kèm MSAA tốn gấp đôi trên M1 Max. Khung đệm thường của three.js đổi hệ màu, làm sai cách trộn màu splat đã hiệu chỉnh.
- **Quyết định.** Vẽ cảnh vào render target RGBA8, colorSpace sRGB, gắn cờ `isXRRenderTarget` để three.js và Spark ghi giá trị như khi vẽ thẳng lên canvas; một lượt shader làm nét, viền tối, hạt phim, quầng nắng. MSAA chỉ bật khi tỉ lệ điểm ảnh dưới 1,5.
- **Vì sao.** Khung hình 8,3 ms (p95 9,0) ở 3338×1792 trên M1 Max, màu splat không đổi so với không hậu kỳ.

## Q5 · Chế độ Trên dưới giữ cảnh dựng tương tác, video gốc chỉ đổi chỗ

- **Bối cảnh.** Bản đầu khoá camera theo video để so từng điểm ảnh. Chủ dự án chỉnh: người xem cần vẫn xoay, zoom được cảnh dựng; video chỉ để đối chiếu.
- **Quyết định.** Video gốc ở trên, cảnh dựng tương tác ở dưới, đồng bộ thời gian. Phép so từng điểm ảnh chuyển hẳn sang công cụ đo (`?cmp=`, `measure/`).

## Q6 · Điểm chính thức đo trên khung giữ lại

- **Bối cảnh.** Đến v21, năm khung đo (40, 120, 200, 280, 360) đều nằm trong dữ liệu huấn luyện splat và trong ảnh ghép mặt đường. Điểm đó đo độ nhớ, không đo khả năng dựng lại góc nhìn mới.
- **Quyết định.** Brush huấn luyện với `--eval-split-every 10`: khung 0, 10, 20 … không được học. Bước 05 và 09 có `HOLDOUT=10` để ảnh ghép mặt đường và vân dải phân cách cũng không dùng các khung này. `make holdout` dựng một trang xem riêng như vậy vào `work/ho/viewer`; `make measure-ho` đo trên đúng năm khung cũ. Bản đăng vẫn học từ mọi khung.
- **Vì sao.** Đây là cách chấm của các bài Gaussian Splatting chuẩn. Năm khung cũ chia hết cho 10 nên lịch sử số đo vẫn so được.

## Q7 · Cân phơi sáng trước khi học, dựng lại phơi sáng khi xem

- **Bối cảnh.** Camera tự chỉnh phơi sáng: đo được tối đi khoảng 24% (log −0,27) khi ra khỏi đoạn rừng ở giây 57–63. Splat và ảnh ghép mặt đường học từ khung lệch sáng thì vết ghép lộ, splat lấy hệ số cầu (SH) để bù độ sáng.
- **Quyết định.** Bước 03b ước lượng phơi sáng từng khung bằng luồng quang học giữa hai khung liền nhau, ghi ảnh đã cân về một mức chung để huấn luyện và ghép. Trang xem đọc `exposure.json` và nhân lại hệ số của khung đang phát, nên cảnh dựng sáng tối theo đúng camera thật.
- **Xem lại khi.** Camera có phơi sáng cố định, hoặc nhiều lượt chạy khác giờ: khi đó cần mô hình ánh sáng theo lượt chứ không chỉ một hệ số.

## Q8 · Bỏ Ultralytics khỏi đường mặc định

- **Bối cảnh.** YOLO11 và ByteTrack của Ultralytics theo AGPL-3.0. Dự án định xin tài trợ và có thể thành sản phẩm.
- **Quyết định.** Bước 14 dùng RT-DETRv2 (Apache-2.0) qua transformers và một bộ bám vết tự viết theo ý ByteTrack. Bước 02 mặc định che theo hộp RT-DETR; YOLO còn là tuỳ chọn `DET=yolo`, không có trong `requirements.txt`.
- **Đánh đổi.** Trên CPU, RT-DETR chậm hơn YOLO nhiều (khoảng 10 s/khung ở 1248×704). Mặt nạ theo hộp thô hơn theo hình xe.

## Q9 · Học ý tưởng từ open-reality-view, không chép mã

- **Bối cảnh.** Kho niconielsen32/open-reality-view có nhiều kỹ thuật hữu ích nhưng theo PolyForm Noncommercial.
- **Quyết định.** Chỉ lấy ý tưởng. Mọi mã tương ứng (đo chập chờn, cân phơi sáng, lọc splat cô lập, ghép mặt đường theo độ sắc) viết lại từ đầu, theo cấu trúc dữ liệu của dự án này.

## Q10 · Xe phát lại phải qua cổng bằng chứng và duyệt tay

- **Bối cảnh.** Bản v22 đăng lần đầu phát lại 45 xe; chủ dự án thấy có xe không tồn tại. Kiểm từng xe: 33 xe là biển báo, lan can, bóng cầu vượt, hoặc một xe thật bị vẽ nhiều lần. Không chỉ số tự động nào (độ tin, tốc độ, chuyển động so với nền) tách sạch được xe thật khỏi vật đứng yên trên một video.
- **Quyết định.** Bước 15 chỉ giữ xe có ít nhất 6 lần nhận dạng, một lần độ tin ≥ 0,5, hộp cao ≥ 10 điểm ảnh, và không trùng chỗ với xe khác. Trước khi đăng, người duyệt xem tờ ảnh cắt `tools/vehicle_sheet.py` và ghi xe giả còn sót vào `pipeline/vehicles_review.json`.
- **Vì sao.** Một xe bịa phá niềm tin vào cả cảnh nhanh hơn mười xe thật bị thiếu. Nguyên tắc "không sinh thêm xe" (METHOD, tầng 6) phải có cổng kiểm thật, không chỉ là lời hứa.
- **Xem lại khi.** Có video nhiều camera hoặc nhiều lượt chạy để xác nhận chéo một xe, hoặc bộ nhận dạng có phân đoạn theo thời gian đủ tốt để bỏ bước duyệt tay.
