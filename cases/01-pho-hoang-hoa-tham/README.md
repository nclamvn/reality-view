# Ca 01 · Phố Hoàng Hoa Thám, Hà Nội

Dựng lại một đoạn phố Hà Nội thành 3D từ đúng một video hành trình, rồi xem bằng camera ảo bám đuôi xe trên trình duyệt.

**Vì sao:** Reality View của Tesla vẽ lại thế giới quanh xe và cho xem từ góc chưa camera nào quay. POC này hỏi: chỉ với một MacBook và một video điện thoại, ta tiến được tới đâu, và cái gì chặn lại.

**Cách làm:** 93 giây video đường Hoàng Hoa Thám → COLMAP giải tư thế 280 khung → che xe và người đang chạy → 3D Gaussian Splatting (Brush) → khớp OpenStreetMap (lệch 1,9 m) → mặt đường, nhà, giao thông bằng three.js → trình diễn 48 giây, camera trên cao xoay 360°.

**Đo độ giống video gốc** (camera ảo đặt đúng vị trí camera thật): trần của mô hình 20,6 dB; bản hiện tại 16,7 dB, SSIM 0,62.

![Video gốc, bản trước, bản hiện tại](../../docs/img/hanoi_do_giong_video.jpg)

**Kết luận:** một video đủ để dựng hành lang phố và đặt camera ảo ở góc mới. Chặn lại là dữ liệu: một camera chỉ nhìn thẳng (Tesla có tám), video nén hai lần, phía sau dãy nhà không có thông tin. Bước kế tiếp là quay lại bằng ba camera.

**Cấu trúc:** `pipeline/` dựng cảnh · `viewer/pub/` trang trình diễn · `measure/` bộ đo độ giống.

![Camera bám đuôi](../../docs/img/hanoi_bam_duoi.jpg)
![Nhìn từ trên cao](../../docs/img/hanoi_tren_cao.jpg)

**Trạng thái:** đóng băng ở bản POC đầu tiên (tháng 11/2026). Bài học từ ca này được đưa vào [phương pháp](../../docs/METHOD.md) và ca 02 cao tốc.

**Quyền dùng:** video đầu vào là bản quay màn hình video YouTube của kênh Vietnam Silent Routes; khung hình trong kho chỉ dùng nội bộ.
