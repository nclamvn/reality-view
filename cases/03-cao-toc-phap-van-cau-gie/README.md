# Ca 03 · Cao tốc Pháp Vân – Cầu Giẽ

Ca kiểm chứng phương pháp: một video khác, đường khác, đông xe hơn, chạy **cùng mã** với ca 02. Mọi khác biệt giữa hai ca nằm trong `case.json` và vài biến đầu `Makefile`.

| | Ca 02 | Ca 03 |
|---|---|---|
| Tuyến | Phan Thiết – Dầu Giây, Đồng Nai | Pháp Vân – Cầu Giẽ, Hà Nội |
| Bối cảnh | rừng cao su, ít xe | đô thị, nhà cao tầng, cầu vượt, nhiều xe |
| Ống kính | góc thường | góc rất rộng, cột đèn cong rõ |
| Che khung | không có taplo | taplo, logo kênh góc dưới |
| Rừng sinh bù | bật | tắt (hai bên là nhà và cây thật) |

## Những gì phải làm thêm để chạy được video mới

Ghi lại đúng chỗ phương pháp còn phụ thuộc vào video đầu tiên, để lần sau không phải sửa nữa:

- **Mặt nạ tĩnh tự động** (`pipeline/02a_static_mask.py`): taplo và logo tìm bằng đường nét đứng yên giữa các khung, không vẽ tay. Bản đầu dùng màu đứng yên thì bắt nhầm cả bầu trời u ám; chuyển sang nét thì đúng.
- **Nhận dạng một lần, dùng hai nơi**: bước 02 dùng lại hộp xe của bước 14 (`work/seg/det_rtdetr.json`).
- **Neo bản đồ tự quét** (`pipeline/04b_align.py`): quét độ dài quãng và điểm bắt đầu trên tuyến OSM theo dải tốc độ trong `case.json`, thay cho cặp 2000 m / 190 m chốt tay ở ca 02.
- **Tuyến OSM đứt đoạn** (`pipeline/04a_osm_route.py`): nối qua đoạn khác tên (cầu) hoặc nhảy sang đoạn đúng tên trong 40 m.
- **Hình học ngang theo ca** (`pipeline/15_vehicles.py`): vị trí làn và dải phân cách lấy từ `road.json` hoặc `case.json`, không còn hằng số của ca 02.
- **Trang xem đọc `case.json`**: tên tuyến, nơi, hướng đi, có rừng sinh bù hay không.
- **Bản đồ OSM tải theo ô** qua API chính của OpenStreetMap (Overpass không với tới được từ máy dựng).

## Nguồn

- **Đầu vào:** bản ghi màn hình video YouTube "Cách đi cao tốc Pháp Vân – Cầu Giẽ – Ninh Bình" của kênh Lê Huy Vlog (3/2025), đoạn từ phút 4:58, 62,5 giây. Chỉ dùng cho nghiên cứu; video không có trong kho.
- **Bản đồ:** © những người đóng góp OpenStreetMap (ODbL).
