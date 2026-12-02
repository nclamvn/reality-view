# Phương pháp Reality View từ một video

**Dựng lại một đoạn đường thật thành không gian 3D đi lại được trên trình duyệt, từ duy nhất một video camera hành trình, rồi chứng minh độ giống bằng số đo.**

Phiên bản 1.2 · tháng 12/2026 · đúc kết từ hai POC: phố Hoàng Hoa Thám (Hà Nội) và cao tốc Phan Thiết – Dầu Giây (đoạn Xuân Quế, Đồng Nai, 2 km).

---

## 0. Đọc nhanh

| | |
|---|---|
| **Đầu vào** | 1 video quay qua kính lái (60–90 s), không cần thông số ống kính, không cần GPS |
| **Đầu ra** | 1 trang web: cảnh 3D (Gaussian Splatting + lưới đo được), xe thật chạy lại đúng vị trí, camera ảo bám đuôi, chế độ so sánh trên dưới với video gốc |
| **Thước đo** | Đặt camera ảo đúng vị trí camera thật, chụp ảnh dựng, so với khung video **không có trong dữ liệu học**: PSNR, SSIM, SSIM thô, khớp cạnh, LPIPS, theo vùng (đường, cây, nhà, trời); thêm chỉ số chập chờn theo thời gian so với sàn của video thật |
| **Kết quả POC cao tốc** | Trên khung giữ lại (v22): PSNR 22,11 dB · SSIM 0,798 · LPIPS 0,375. Lịch sử trên khung học: 12,97 → 16,92 dB (v21). 120 khung/giây trên M1 Max ở 3338×1792 điểm ảnh |
| **Thời gian dựng hiện tại** | Vài giờ, trong đó phần lớn là huấn luyện splat và các bước còn làm tay. Mục 9 là bản nâng cấp để chạy một lèo |

### Bảy nguyên tắc

1. **Thước đo trước, chỉnh sau.** Mọi thay đổi hình ảnh phải đi qua vòng đo so với video. Cảm giác "đẹp hơn" không được tính.
2. **Đo, không bịa.** Vị trí, kích thước, tốc độ, màu đều lấy từ video hoặc bản đồ thật. Thứ gì sinh thêm phải được gọi tên là "dựng bù" và tắt được.
3. **Dữ liệu thật đứng trước, sinh bù đứng sau.** Lớp sinh bù (rừng, cây) chỉ lấp phía sau lớp dựng từ video, không bao giờ che nó.
4. **Không dựa vào giả định khi đo được.** Tỉ lệ mét lấy từ khớp hình học với OpenStreetMap, không suy từ "camera cao 1,45 m".
5. **Hình học cứng cho vật cứng.** Mặt đường, dải phân cách là lưới đo được và nướng vân từ video. Splat chỉ dùng cho thứ hữu cơ (cây, cỏ, cột, biển báo).
6. **Một thay đổi, một lần đo.** Hiệu năng cũng vậy: đo trên máy thật, phân loại chỗ nghẽn, chữa đúng loại, đo lại.
7. **Nói rõ giới hạn.** Cái gì kiểm bằng số, cái gì mới kiểm bằng mắt, máy nào chưa đo.

---

## 1. Chọn video đầu vào

Video quyết định trần chất lượng. Đây là bài học đắt nhất của POC phố cổ.

| Tiêu chí | Nên | Tránh |
|---|---|---|
| Cảnh | Cao tốc, đường vành đai, đường quê thẳng | Phố cổ đông xe máy, chợ, ngã tư đông |
| Chuyển động | Xe chạy đều, ít đổi làn, không dừng lâu | Kẹt xe, quay đầu, đỗ lâu (SfM mất tỉ lệ) |
| Vật động | Ít xe, xe ở xa | Xe che kín khung hình liên tục |
| Ánh sáng | Trời nhiều mây, sáng đều | Ngược nắng gắt, đêm, mưa to |
| Camera | Cố định trên kính, góc rộng vừa | Cầm tay, rung, zoom thay đổi |
| Độ dài | 60–90 s (1,5–3 km ở 100 km/h) | Dưới 30 s (ít góc nhìn) |
| Định dạng | Bản gốc độ phân giải cao nhất có thể | Bản nén lại nhiều lần, có chữ chồng hình |

**Quyền sử dụng.** Video của người khác chỉ dùng nội bộ để nghiên cứu. Muốn trình diễn công khai, xin file gốc từ người quay.

**Ghi màn hình thay cho tải về.** Khi chỉ xem được trên YouTube: ghi màn hình toàn màn, 120 khung/giây, rồi cắt bỏ thanh giao diện. POC cao tốc dùng bản ghi 3456×2168, cắt `crop=3456:1944:0:112`.

---

## 2. Kiến trúc tổng thể

```
 VIDEO ──► [1] Khung hình & mặt nạ ──► [2] Hình học camera (SfM) ──► [3] Neo vào thế giới thật (OSM, mét)
                                                                          │
           ┌──────────────────────────────────────────────────────────────┤
           ▼                          ▼                                   ▼
   [4] Cảnh splat (Brush)     [5] Lớp hình học đo được            [6] Đối tượng động
       + lọc theo mét             mặt đường, dải phân cách,           xe thật: nhận dạng,
                                  mép cỏ, bìa rừng                    bám vết, chiếu 3D
           │                          │                                   │
           └──────────────┬───────────┴───────────────────────────────────┘
                          ▼
              [7] Sinh bù có kiểm soát (rừng sau bìa, mô hình xe)
                          ▼
              [8] Trình xem web (Spark + three.js, hậu kỳ, điều tốc, so sánh trên dưới)
                          ▼
              [9] Vòng đo: độ giống (measure + score) · hiệu năng (phím B trên máy thật)
                          ▼
             [10] Đóng gói & đăng (artifact / repo)
```

Mỗi tầng có **đầu vào, đầu ra, cổng kiểm**. Không qua cổng thì không đi tiếp.

---

## 3. Các tầng chi tiết

### Tầng 1. Khung hình và mặt nạ

**Làm gì.** Tách khung, che mọi thứ không đứng yên hoặc không thuộc cảnh.

- Tách khung: 6 khung/giây, cắt khung, thu về 1600×900. Ví dụ:
  `ffmpeg -ss <bắt đầu> -i in.mov -vf "fps=6,crop=3456:1944:0:112,scale=1600:900" -q:v 2 images/f_%04d.jpg`
- **Ghi lại độ lệch thời gian** giữa video gốc và khung số 1. POC cao tốc: 3,567 s. Tìm bằng tương quan chuẩn hoá ảnh xám nửa dưới khung (NCC 0,999).
- Mặt nạ tĩnh (`static_mask.png`): phản chiếu taplo trên kính, logo kênh, mép dưới.
- Mặt nạ động (`02_masks.py`): RT-DETRv2 (Apache-2.0) che hộp mọi xe, người. Trên cao tốc, thứ gì có bánh là đang chạy. YOLO11m-seg che sát hình xe hơn nhưng theo AGPL-3.0; chỉ còn là tuỳ chọn `DET=yolo`.
- **Cân phơi sáng** (`03b_exposure.py`): camera tự chỉnh phơi sáng. Ước lượng hệ số từng khung bằng luồng quang học giữa hai khung liền nhau (trung bình cắt của log tỉ số sáng trên điểm tĩnh, 70% giữa khung), cộng dồn. Ghi bản ảnh đã cân về một mức chung để huấn luyện và ghép; trang xem nhân lại hệ số của khung đang phát. POC cao tốc: camera tối đi 24% khi ra khỏi rừng ở giây 57–63.

**Đầu ra.** `images/*.jpg`, `masks/*.png` (trắng = dùng, đen = bỏ).

**Cổng kiểm.** Xem tờ lưới 24 khung có mặt nạ phủ: không xe nào lọt, phản chiếu kính bị che hết.

### Tầng 2. Hình học camera (SfM)

**Làm gì.** Tìm vị trí, hướng camera ở từng khung và thông số ống kính.

- pycolmap 4.x, mô hình **OPENCV** (có méo ống kính), một camera chung.
- Đặc trưng: SIFT 6000 điểm/khung, ảnh tối đa 1600, dùng mặt nạ (`mask_path`, tên `<ảnh>.jpg.png`).
- Ghép cặp tuần tự: `overlap=15`, `quadratic_overlap=True`.
- Dựng tăng dần; thử thêm `ba_refine_principal_point=False` nếu tâm ảnh trôi.

**Đầu ra.** `sparse/<k>/` (cameras, images, points3D).

**Cổng kiểm.**
- ≥ 95% khung được dựng trong một mô hình duy nhất.
- Tiêu cự hợp lý với góc nhìn. Bài học: SIMPLE_RADIAL dựng từ đầu cho fx ≈ 1993, sai. OPENCV cho fx 860 / fy 1021, tỉ lệ khớp góc quay với bản đồ tốt.
- **Cảnh báo (v22):** chuyển động tiến thẳng làm tiêu cự kém xác định. Tinh chỉnh lại mô hình OPENCV với điểm ảnh vuông cho lỗi chiếu lại 0,4529 px so với 0,4536 px, nghĩa là dữ liệu không quyết định được fy/fx = 1,19. MapAnything (bản Apache) ước fx ≈ fy ≈ 1237 px trên 6 khung, rất nhất quán. Lần dựng kế tiếp nên cố định tiêu cự từ một ước lượng độc lập như vậy rồi mới chạy SfM.
- Quỹ đạo không gãy, không quay ngược.

### Tầng 3. Neo vào thế giới thật

**Làm gì.** Đưa cảnh SfM (đơn vị tuỳ ý) về **mét**, trục y hướng lên, và gắn vào bản đồ.

- **Hướng lên** = pháp tuyến mặt phẳng khớp qua các vị trí camera (SVD), không lấy trục lên của camera vì camera chúc xuống 7,6°. Bài học: lấy mặt phẳng toàn cảnh làm đường "tụt" 265 m.
- **Tỉ lệ mét**: khớp *hồ sơ góc quay* của quỹ đạo (hướng đi theo quãng đường) với tuyến đường trên OpenStreetMap. Quét điểm bắt đầu và độ dài, chọn sai số góc nhỏ nhất. POC cao tốc: 2000 m, bắt đầu 190 m sau trạm thu phí, sai số 0,77°, tốc độ suy ra 108 km/h.
  Bài học: tỉ lệ suy từ mặt phẳng đường cho tốc độ 191–308 km/h, vô lý.
- **Quy chiếu địa lý**: Procrustes 2D giữa quỹ đạo (x, z) và tuyến OSM cùng quãng đường.
- Độ cao mặt đường: camera − 1,45 m (giả định duy nhất còn lại, ghi rõ trong tệp).
- **Kiểm tỉ lệ độc lập (v22):** MapAnything, một mạng dựng nhiều khung ra hệ mét, cho quãng đường giữa khung 120 và 145 là 125,82 m; neo OSM cho 125,79 m. Lệch 0,03%.

**Đầu ra.** `web/align.json`: ma trận M, tỉ lệ, thông số camera, quỹ đạo từng khung (p, fwd, up), geo, chiều dài.

**Cổng kiểm.**
- Tốc độ suy ra nằm trong giới hạn của loại đường.
- Quỹ đạo phủ lên bản đồ trùng tuyến (RMS vài mét).
- Vạch kẻ đường chiếu lại vào ảnh rơi đúng chỗ (`tools/fitgeo.py`).

### Tầng 4. Cảnh splat và lọc

**Huấn luyện (Brush, trên Mac).**
`brush --total-steps 12000 --max-resolution 1600 --max-splats 900000 --growth-stop-iter 9000 --export-every 4000 --eval-every 4000`

Dataset gồm `images/`, `masks/` và `sparse/0` (bản OPENCV đã chọn).

**Lọc theo mét (`12_filter_splats.py`).** Độ cao luôn tính *so với mặt đường tại chỗ*, vì tuyến lên xuống vài mét. Bỏ các splat sau:

| Lớp bỏ | Điều kiện |
|---|---|
| Gần trong suốt | opacity < 0,03 |
| Trong đường xe quay phim đã đi qua | khối không gian quanh quỹ đạo |
| Quá sâu, quá xa | dưới đất > 3 m, xa tuyến > 220 m |
| Bóng ma "không ai giám sát" | ≥ 40% số khung nhìn thấy nó thì nó rơi vào vùng bị che |
| Gai dẹt sát đường | tỉ lệ trục lớn, sát mặt đất |
| Chồng lên dải phân cách | lat ∈ [lo−1,4; lo+0,35], y ∈ [−0,3; 1,55] |
| Chồng lên mặt đường | lat ∈ [lo+0,2; hi−0,05], y < 0,55 |
| Cỏ lem lên nhựa | lat ∈ [lo; hi+0,3], y < 2,5, màu xanh |
| Splat to ở mép đường | lat ∈ [hi−0,3; hi+1,2], y < 0,8, trục > 0,35 m |

Chuyển sang `.spz` (đặt đuôi `.wasm` để máy chủ artifact phục vụ được): `node pipeline/13_to_spz.js in.ply out.wasm 3`.

**Cổng kiểm.** Vòng đo độ giống không giảm. Ảnh nhìn từ trên cao không còn mảng lơ lửng giữa đường.

### Tầng 5. Lớp hình học đo được

Splat cho mặt phẳng lớn (mặt đường, tường bê tông) bị nhoè và lem. Thay bằng lưới three.js có vân nướng từ chính video.

**5a. Mặt đường (`05_road_mosaic.py` → `06_road_band.py` → `07_road_edges.py` → `08_road_clean.py` → `16_tiles.py`).**
- Ảnh ghép nhìn từ trên xuống, 4 cm/điểm ảnh, ngang từ −6 đến +10 m. Mỗi điểm lấy trung vị từ 7 khung ở các khoảng cách 0–22 m, đã che xe.
- `07_road_edges.py`: mép phải nhựa/cỏ đo theo tỉ lệ điểm ảnh màu cỏ (mỗi 2 m dọc tuyến). Chân dải phân cách đo trên đám mây điểm. Thay điểm ảnh màu cỏ lọt vào lòng đường bằng màu nhựa cùng dải ngang.
- `08_road_clean.py`: làm mượt dọc tuyến (σ 2 m) và giữ nguyên chiều ngang. Vẽ lại vạch đứt sắc đúng chỗ, đúng độ dài đo (chu kỳ ~7,7 m, nét 1,5–4 m).
- Cắt ô 125 m (≤ 4096 điểm ảnh/ô) để điện thoại không phải thu nhỏ.

**5b. Dải phân cách bê tông (`09_barrier.py`).**
- Mặt cắt chữ F chuẩn, chân đo trên đám mây điểm.
- Chiều cao 1,3 m: chiếu khối lên khung hình rồi khớp mép trên với ảnh.
- Vân: trung vị 6 khung ở 6 khoảng cách, 4 cm × 1,5 cm. Vết ố, khe co giãn là thật.

**5c. Bìa rừng (`10_forest_edge.py`).** Mỗi 4 m dọc tuyến, mỗi bên: bìa = phân vị 8% khoảng cách ngang của điểm cao 2,5–25 m; chiều cao tán = phân vị 92%.

**5d. Mép cỏ.** Lưới thảm cỏ bắt đầu đúng mép nhựa đo được, vân lát theo toạ độ thế giới. Dưới tán rừng thì tối dần.

**Cổng kiểm.** Chiếu lưới lên khung hình gốc ở 5 khoảng cách: mép khớp ảnh. Vòng đo vùng "đường" tăng.

> **Bẫy hệ màu (đã trả giá):** shader nhận màu *tuyến tính* sau khi giải mã sRGB. Mọi ngưỡng và màu viết cứng trong shader phải theo hệ tuyến tính. Một ngưỡng viết theo sRGB đã trộn 20% xám sáng vào cả mặt đường. Sửa lỗi này đưa PSNR mặt đường từ 15,4 lên 22,0 dB.

### Tầng 6. Đối tượng động: xe thật

- **Nhận dạng và bám vết**: RT-DETRv2 `PekingU/rtdetr_v2_r50vd` (Apache-2.0) ở 1248×704, NMS không phân lớp, rồi bộ bám vết hai lượt theo ý ByteTrack (hộp ≥ 0,40 ghép trước, hộp 0,12–0,40 chỉ nối vào vết đang có), dự đoán vị trí bằng vận tốc không đổi. Lưu hộp thô vào `det_rtdetr.json` để chỉnh bộ bám vết mà không nhận dạng lại.
- **Cổng bằng chứng** (v22.1): ít nhất 6 lần nhận dạng, một lần độ tin ≥ 0,5, hộp cao ≥ 10 điểm ảnh; bỏ xe trùng chỗ trên ảnh; cuối cùng người duyệt xem tờ ảnh cắt (`tools/vehicle_sheet.py`) và ghi xe giả vào `pipeline/vehicles_review.json`. Tốc độ không dùng được để loại vật đứng yên: biển treo cao chiếu xuống đường cho tốc độ giả 20–30 m/s.
- **Vị trí 3D**:
  - Xe cùng phía: điểm giữa đáy hộp là chỗ bánh chạm đường; tia từ camera cắt mặt đường.
  - Xe bên kia dải phân cách: bề ngang hộp (xe con 1,8 m, xe tải 2,5 m) cho khoảng cách, rồi cắt với làn bên kia.
- **Chuyển động**: khớp chống nhiễu quãng đường theo thời gian `s = b + v·t`. Dấu của v cho biết cùng chiều hay ngược chiều. Vị trí ngang gán vào làn gần nhất.
- **Nguyên tắc cứng: không sinh thêm xe.** Bài học: hai vòng góp ý của người dùng đều vì xe "bịa" và xe ngược chiều sai.

**Đầu ra.** `web/vehicles.json` (mỗi vết: b, v, lat, t0, t1, loại, màu).

**Cổng kiểm.** Chế độ Trên dưới: xe trong cảnh dựng xuất hiện đúng lúc, đúng làn như video.

### Tầng 7. Sinh bù có kiểm soát

- **Rừng phía sau bìa**: ez-tree (MIT), 4 mẫu cây cao su.
  - Cây 3D đầy đủ chỉ ở hàng đầu, quãng gần xe; khi camera thấp, quãng còn ngắn hơn. Còn lại là ảnh phẳng chéo nhau.
  - **Lùi 9 m sau bìa đo được** để rừng thật dựng từ video luôn đứng trước.
  - Thêm vách tối cuối rừng để không lọt khe ra nền trời.
  - Hệ số chiều cao 0,78, chỉnh bằng vòng đo.
- **Ảnh phẳng của cây**: khung chụp phải phủ đủ chiều cao cây. Bài học: khung vuông cắt mất ngọn, rừng xa thành hàng cột.
- **Xe**: Ferrari 458 (ví dụ three.js) cho xe mình; Car Concept (Khronos, CC BY 4.0) cho xe khác, đổi màu theo màu đo được. Ghi nguồn trên trang.

**Cổng kiểm.** Mỗi lớp sinh bù tắt được bằng một nút. Bật lên thì vòng đo không được giảm.

### Tầng 8. Trình xem web

**Ngăn xếp.** three.js 0.180, Spark 2.4 (`SparkRenderer`, `SplatMesh`, `SplatEdit` làm "quả cầu thực tại" mờ dần vào sương), GLTF/Draco. Tất cả tự chứa, không gọi máy chủ ngoài.

**Quả cầu thực tại: bán kính là tham số chất lượng, không chỉ là phong cách.** Bản đầu đặt 86 m để giấu phần xa nhiễu. Đo trên khung giữ lại: splat chưa lọc đặt vào trang xem, tắt sương, khớp màu ảnh của Brush tới từng mức xám; thứ kéo điểm xuống chính là quả cầu, vì nó xoá hàng cây hai bên khi nhìn dọc tuyến. 250 m cho 22,1 dB so với 20,0 dB ở 86 m.

**Trời ghép từ video** (`10b_sky.py`): trời ở xa nên màu chỉ phụ thuộc hướng nhìn. Điểm ảnh trời của mọi khung chiếu vào ảnh trải phương vị × độ cao. Mây cách vài km nên lệch thị sai sau vài trăm mét: chia 11 đoạn 6 s, trang xem trộn hai đoạn gần nhất theo thời gian. Ngoài vùng video từng thấy, trời vẽ bằng shader.

**Chế độ.**
- *Trình diễn*: 6 chương tự kể, số liệu đếm lên.
- *Tự lái*: kéo xoay 360°, cuộn hoặc chụm để zoom.
- *Trên cao*: camera cao nhìn xuống.
- *Trên dưới*: video gốc ở trên, đồng bộ thời gian bằng nhích tốc độ phát; lệch > 0,35 s thì tua thẳng. Cảnh dưới vẫn tương tác.

**Hậu kỳ trong WebGL (một lượt).**
- Cảnh vẽ vào khung đệm 8 bit, đánh dấu như khung đệm XR, để three.js và Spark ghi màu sRGB y như vẽ thẳng lên canvas. Cách trộn màu splat không đổi; đã kiểm, sai khác 0,49/255.
- Làm nét thích ứng kiểu CAS, viền tối nhẹ, hạt phim 2%, quầng nắng.
- Không dùng bộ lọc CSS hay SVG trên canvas, không dùng lớp phủ `mix-blend-mode` toàn màn: đo được tốn ~1,5 ms/khung.

**Hiệu năng.**
- MSAA 4× chỉ bật trên màn thường. Trên Retina nó làm splat tốn gấp đôi.
- Bộ điều tốc độ phân giải 100 → 50%, nấc đầu cũng tắt MSAA. Chống "khoá 30 khung" và chống dao động bằng thời gian chờ nhân đôi. Đạt 9/9 kịch bản máy giả lập.
- Tải ô ảnh song song.

**Chế độ đo trong trang.**
- `?cmp=<khung>`: camera đúng vị trí camera thật, tắt mọi thứ không thuộc cảnh.
- Phím **B**: bảng hiệu năng trên máy đang mở. Gồm ms/khung, p95, max, thời gian JavaScript, thời gian GPU (đồng hồ GPU), số tam giác; đổi từng thứ một; kèm thời gian từng giai đoạn tải.

### Tầng 9. Vòng đo

**Độ giống (`measure/measure.js` + `measure/score.py`).**
- Mở trang không màn hình, đặt camera ảo vào 5 khung (40, 120, 200, 280, 360), chụp, so với khung gốc.
- Chỉ số theo vùng, bỏ vùng có xe: PSNR, SSIM, SSIM thô (thu 4 lần), khớp cạnh (tương quan biên Sobel).
- Mỗi biến thể là một tham số trên URL, ví dụ `?foff=9&ths=0.78`, nên quét tham số không cần sửa mã.

**Hiệu năng.**
- Phím B trên máy thật, qua Chrome của người dùng.
- Phân loại chỗ nghẽn theo bảng: CPU / điểm ảnh / đỉnh / một nhóm vật.

**Khung giữ lại (từ v22).** Brush học với `--eval-split-every 10` (khung 0, 10, 20 … không được học); ảnh ghép mặt đường, dải phân cách và trời dựng lại với `HOLDOUT=10`. Năm khung đo đều chia hết cho 10, nên lịch sử vẫn so được. Lệnh: `make holdout && make measure-ho`.

**LPIPS-VGG** (`measure/lpips_vgg.py`): khoảng cách cảm nhận, bổ sung cho PSNR vốn ưa ảnh mờ.

**Chập chờn** (`measure/flicker.py`): tỉ lệ điểm ảnh nhảy > 10/255 sau khi nắn khung trước sang khung sau theo luồng quang học, tách xa/gần, trừ đi phần dư của chính video thật.

**Tiến trình POC cao tốc (cùng 5 khung):**

| Phiên bản | Thay đổi chính | PSNR | SSIM | Mặt đường |
|---|---|---|---|---|
| v12 | splat + lưới đường đầu tiên | 12,97 | 0,686 | 14,30 |
| v13 | dải phân cách đo, cắt mép cỏ, lọc splat lem | 14,66 | 0,704 | 15,42 |
| v14 | rừng sinh bù lùi sau rừng thật | 15,82 | 0,711 | 15,42 |
| v16 | sửa khung ảnh cây, vách rừng, hệ số chiều cao | 15,90 | 0,717 | 15,41 |
| v19 | sửa bẫy hệ màu mặt đường | 16,77 | 0,748 | 20,47 |
| v20 | hiệu chỉnh màu trời, độ sáng nhựa theo video | 16,91 | 0,750 | 21,99 |
| v21 | kho mã sạch, chạy lại bằng `make post` | 16,92 | 0,751 | 22,01 |
| v22 | cân phơi sáng, trời ghép từ video, đảo thực tại 250 m, xe RT-DETR | xem bảng dưới | | |

Từ v22, điểm chính thức đo trên khung giữ lại: **PSNR 22,11 dB, SSIM 0,798, LPIPS 0,375** (mặt đường 21,56; cây 20,13; trời 26,41). Chi tiết từng thử nghiệm ở `docs/EXPERIMENTS.md`.

**Hiệu năng (M1 Max, Chrome, 3338×1792):** 11,6 ms (p95 17,3) → 8,3 ms (p95 9,0); GPU 7,7 → 5,5 ms; 4,2 → 2,5 triệu tam giác.

### Tầng 10. Đóng gói và đăng

- Trang nguồn `viewer/index.html` đã ở dạng sẵn sàng đăng (không còn bản dev riêng); `tools/serve.js` bọc khung HTML khi chạy cục bộ.
- Giới hạn artifact: mỗi tệp nhị phân ≤ 15 MB. Video so sánh nén `crf 30 + hqdn3d` còn 14,5 MB ở 900p.
- Máy chủ thử cục bộ phải hỗ trợ `Range` để video tua được (`python -m http.server` không đủ).

---

## 4. Thông số đã chốt (POC cao tốc)

| Nhóm | Thông số |
|---|---|
| Khung hình | 6 khung/giây, 400 khung, 1600×900, lệch 3,567 s so với bản ghi |
| Camera | OPENCV, fx 859,66, fy 1021,04, chúc xuống 7,6°, cao 1,45 m (giả định) |
| Neo bản đồ | OSM Phan Thiết – Dầu Giây, bắt đầu 190 m sau trạm, 2000 m, sai số góc 0,77° |
| Splat | Brush 12k bước, tối đa 900k; sau lọc 460.814 splat, spz 9 MB |
| Đường | 4 cm/điểm ảnh, 16 ô × 125 m, vạch đứt tại lat −2,28 |
| Dải phân cách | mặt cắt F, cao 1,3 m, chân lat ≈ −6,3 m, 16 ô vân |
| Rừng | 10 hàng × 6 m, cây cách 3 m, lùi 9 m, hệ số cao 0,78 |
| Trình xem | blurAmount 0,3, maxStdDev √8, CAS 0,19, MSAA theo màn, điều tốc 100/85/72/60/50% |

---

## 5. Bài học xương máu

| # | Triệu chứng | Nguyên nhân | Cách đúng |
|---|---|---|---|
| 1 | Tốc độ suy ra 191–308 km/h | Tỉ lệ từ mặt phẳng đường | Khớp góc quay với OSM |
| 2 | Cảnh "tụt" 265 m | Trục lên lấy từ mặt phẳng toàn cảnh | Pháp tuyến mặt phẳng quỹ đạo |
| 3 | Tiêu cự 1993 sai | Mô hình SIMPLE_RADIAL | OPENCV, kiểm bằng OSM |
| 4 | Cỏ lem lên nhựa | Splat cỏ trôi; ảnh ghép lấy mẫu khung xa | Lưới mặt đường + mép đo + lọc splat |
| 5 | Dải phân cách nhoè | Splat cho mặt phẳng lớn | Lưới mặt cắt F + vân nướng từ video |
| 6 | Người dùng chê xe bịa | Mô phỏng giao thông tự sinh | Chỉ phát lại xe thật đo từ video |
| 7 | Rừng sinh bù che rừng thật | Đặt ngay bìa | Lùi 9 m, đo lại |
| 8 | Rừng xa thành hàng cột | Khung ảnh phẳng cắt ngọn | Khung theo đủ chiều cao |
| 9 | Đường sáng, bạc màu | Ngưỡng sRGB trong shader tuyến tính | Viết mọi hằng số theo hệ tuyến tính |
| 10 | Khung hình không đều | Bộ lọc SVG/CSS trên canvas | Hậu kỳ trong WebGL |
| 11 | MSAA làm chậm gấp đôi | Splat trộn màu trên từng mẫu | Chỉ bật trên màn thường |
| 12 | Lá cây 3D tốn 3 ms dù bị che | Splat không ghi độ sâu, cây sau vẫn tô | Thu quãng cây 3D khi camera thấp |
| 13 | Ảnh đường bị thu nhỏ trên máy | Ô ảnh 7143–12500 điểm ảnh | Ô ≤ 4096 |
| 14 | Video không tua được khi thử | Máy chủ không có `Range` | Máy chủ có `Range` |
| 15 | Chỉnh màu "điện ảnh" làm xa video | Tương phản/bão hoà tăng | Chỉnh màu theo số đo, giữ trung tính |
| 16 | Kết quả đo dao động | Splat chưa tải xong trong trình duyệt ngầm | Chờ đủ lâu, đo nhiều khung, chỉ tin khác biệt lớn |
| 17 | Điểm đẹp nhưng không nói gì về góc nhìn mới | Khung đo nằm trong dữ liệu học | Giữ lại mỗi khung thứ 10 khỏi mọi bước học và ghép |
| 18 | Cây trong trang xem kém ảnh Brush 8 dB | Quả cầu thực tại 86 m xoá hàng cây xa | Đo splat thuần trong trang xem trước khi đổ lỗi cho splat; nới 250 m |
| 19 | Lọc splat "lơ lửng" làm thủng tán cây | Vệt lớn mờ là thân tán cây khi nhìn xa, không phải bóng ma | Đo trên khung giữ lại trước khi giữ một bộ lọc |
| 20 | Trời ghép một tấm mờ, PSNR vẫn tăng | Mây lệch thị sai; PSNR thưởng ảnh mờ | Ghép theo đoạn thời gian; luôn nhìn ảnh và đo cả LPIPS |
| 21 | Ảnh ghép sắc hơn mà điểm giảm | Khung gần nhất nhoè chuyển động nhất | Giữ trung vị; sắc nét phải đến từ dữ liệu, không từ cách chọn khung |
| 22 | YOLO bỏ sót xe tải trắng | Bộ nhận dạng yếu với xe bị dải phân cách che | RT-DETRv2 tìm thấy nhiều xe hơn |
| 23 | Trang vẽ xe không có thật (33/45) | Biển báo, lan can, bóng cầu vượt bị nhận là xe; một xe bị vẽ nhiều lần; tốc độ giả từ điểm chiếu trượt | Cổng bằng chứng (≥ 6 lần thấy, độ tin ≥ 0,5, không trùng) và **duyệt tay trên tờ ảnh cắt từ video trước khi đăng** |

---

## 6. Cấu trúc thư mục (ca cao tốc)

```
cases/02-cao-toc-phan-thiet-dau-giay/
├── Makefile                 # make all · make post · make test · make measure · make serve
├── pipeline/                # 01_frames.sh … 17_video.sh theo đúng thứ tự chạy, gates.py (cổng kiểm)
├── viewer/                  # trang xem sẵn sàng đăng: index.html, governor.js, lib/, dữ liệu dựng (align, road_*, barrier_*, forest, vehicles, scene.wasm)
├── measure/                 # measure.js (chụp ở đúng tư thế camera) · score.py (chỉ số theo vùng) · history.json
├── tools/                   # serve.js (máy chủ có Range) · shoot.js · smoke.js · fitgeo.py (chẩn đoán)
├── tests/                   # governor.test.mjs (9 máy giả lập)
└── work/                    # dữ liệu trung gian, không vào git: dataset/, colmap/, seg/, splat/, cmp/ (giữ osm/route.json)
```

## 7. Danh sách kiểm một lần chạy

- [ ] Video đạt tiêu chí mục 1; ghi rõ nguồn và quyền dùng
- [ ] Mặt nạ tĩnh và động phủ đúng (tờ lưới 24 khung)
- [ ] SfM: ≥ 95% khung, một mô hình, OPENCV, tiêu cự hợp lý
- [ ] Neo OSM: tốc độ hợp lý, quỹ đạo trùng tuyến, sai số góc < 1,5°
- [ ] Splat huấn luyện xong, đã lọc theo mét
- [ ] Lưới đường, dải phân cách, mép cỏ khớp khi chiếu lên khung gốc
- [ ] Xe thật: không xe nào sinh thêm; đúng làn, đúng chiều, đúng lúc
- [ ] Lớp sinh bù tắt được và không làm giảm vòng đo
- [ ] Vòng đo độ giống ghi lại so với lần trước
- [ ] Phím B trên ít nhất một máy thật; biết chỗ nghẽn thuộc loại nào
- [ ] Console sạch ở mọi chế độ, cả trên màn điện thoại
- [ ] Đóng gói: mỗi tệp ≤ 15 MB, ghi nguồn tài sản trên trang

---

## 8. Giới hạn hiện tại

- **Khoảng cách ngang lệch.** fitgeo cho camera cao 0,7–0,95 m so với giả định 1,45 m. Đã khử méo ống kính: không đổi (0,95 → 0,90 m). Nghi phạm mới là tiêu cự: SfM cho 860 px, MapAnything cho 1237 px.
- **Tốc độ xe ngược chiều** mặc định −86 km/h khi không khớp được (bị dải phân cách che).
- **Rừng sau bìa là sinh bù**, không phải đo.
- **Thời gian dựng** tính bằng giờ, nhiều bước còn làm tay.
- **Mới đo hiệu năng trên một máy** (M1 Max); bộ điều tốc mới kiểm trên máy giả lập và trình duyệt ngầm.

---

## 9. Nâng cấp để chạy một lèo

**Đã làm trong phiên bản 1.1 của kho mã:**
- `Makefile` nối mọi bước theo đúng thứ tự; `make post` chạy lại toàn bộ phần sau SfM và huấn luyện trong ~3 phút.
- Chạy lại cho kết quả **trùng từng byte** với bản đã đăng (scene, align, forest, vehicles, road, barrier).
- `pipeline/gates.py`: cổng tốc độ và độ lệch tuyến sau bước neo; cổng PSNR sau vòng đo; cổng kích thước tệp trước khi đăng.
- `04a_osm_route.py` dựng tuyến từ OpenStreetMap theo tên đường và toạ độ gốc (lệch ≤ 0,2% so với tuyến đã dùng).
- `06 → 07` không còn bước sao lưu làm tay; `16_tiles.py` thay bước cắt ô làm tay.
- Trang xem chỉ còn một bản nguồn; bộ điều tốc tách thành module có kiểm thử; `tools/smoke.js` đi qua mọi chế độ và bắt lỗi console.

**Còn lại** là các mục dưới đây.

Mục tiêu: `rv run input/video.mov` → trang đã đăng kèm báo cáo đo, **không ai phải ngồi canh**. Mỗi bước có cổng kiểm tự động, hỏng thì dừng và nói rõ vì sao (fail-loud), không lặng lẽ đi tiếp.

### 9.1. Tự động hoá các bước đang làm tay

| Bước đang làm tay | Tự động hoá |
|---|---|
| Chọn vùng cắt, mặt nạ taplo | Phát hiện vùng tĩnh qua phương sai thời gian; thanh giao diện là hàng/cột đồng màu |
| Tìm độ lệch thời gian | NCC giữa bản ghi gốc và khung số 1 (như đã làm), ghi vào `config.yaml` |
| Chọn mô hình camera | Chạy SIMPLE_RADIAL và OPENCV song song, chọn bản có sai số góc với OSM nhỏ hơn |
| Tìm tuyến trên OSM | Đầu vào là một điểm gần đúng hoặc tên đường; tải Overpass; quét điểm bắt đầu và độ dài; cổng sai số góc |
| Khởi chạy Brush trên Mac | Dùng CLI không giao diện qua `device_bash`/ssh, không mở Finder; theo dõi tệp export |
| Chọn kill-zone lọc splat | Sinh từ `road.json` (lo, hi) như hiện tại, không sửa tay |
| Nhóm xe ngược chiều | Gom cụm theo thời gian và kích thước hộp; tốc độ ước từ tốc độ dòng hộp thay cho mặc định |
| Chỉnh tham số (FOFF, THS, màu) | Quét tự động bằng measure + score, giữ tổ hợp tốt nhất, ghi lý do vào báo cáo |
| Chỉnh màu | Khớp thống kê màu từng vùng (đường, trời, cây) với video, có ràng buộc để không lệch màu đèn xe |
| Đăng | kiểm kích thước tệp (`gates.py sizes`) + publish thư mục `viewer/` |

### 9.2. Tệp cấu hình một lần chạy

```yaml
input:
  video: input/recording.mov
  crop: auto            # hoặc 3456:1944:0:112
  fps: 6
  start: auto           # độ lệch thời gian, tự tìm
road:
  osm_hint: "Cao tốc Phan Thiết - Dầu Giây"
  osm_point: [10.839051, 107.1480506]
  type: expressway      # giới hạn tốc độ cho cổng kiểm
camera:
  models: [OPENCV, SIMPLE_RADIAL]
  height_m: auto        # fitgeo; mặc định 1.45
splat:
  steps: 12000
  max_splats: 900000
  host: mac             # mac | cuda
layers: [road, barrier, grass, forest_measure]
synth: { forest: true, foff: [6, 9, 12], ths: [0.7, 0.78, 0.9] }
vehicles: { conf: [0.25, 0.12], invent: false }
measure: { frames: [40, 120, 200, 280, 360], gate_min_psnr: 15.0 }
publish: { target: artifact, max_file_mb: 15 }
```

### 9.3. Đồ thị việc (chạy song song khi được)

```
extract ─► mask ─┬─► sfm ─► align(osm) ─┬─► splat(train) ─► filt ─────────┐
                 │                      ├─► road ─► road4 ─► road3 ───────┤
                 └─► track ─────────────┼─► vehicles ─────────────────────┤
                                        ├─► barrier ──────────────────────┤
                                        └─► forest ───────────────────────┤
                                                                          ▼
                                     viewer ─► measure+score (quét tham số) ─► gate ─► publish ─► report
```

- Bộ nhớ đệm theo băm đầu vào: đổi một tham số chỉ chạy lại các nhánh phụ thuộc.
- Huấn luyện splat chạy song song với road / barrier / track. Đây là đường găng, chiếm phần lớn thời gian.

### 9.4. Báo cáo tự sinh sau mỗi lần chạy

- Bảng chỉ số theo vùng so với lần trước, ảnh so sánh 5 khung (video | dựng | sai khác).
- Thời gian từng bước, cổng nào qua, cổng nào trượt.
- Danh sách giả định còn lại: chiều cao camera, tốc độ xe ngược chiều.

### 9.5. Nâng cấp chất lượng (theo thứ tự lợi ích / công sức)

1. ~~Khử méo ống kính~~ (làm ở v22, không phải nguyên nhân lệch ngang).
2. **Cố định tiêu cự từ ước lượng độc lập** (MapAnything: ~1237 px, điểm ảnh vuông) rồi chạy lại SfM, căn chỉnh, học splat; so trên khung giữ lại.
3. **Ước độ cao camera từ mốc đo** (bề rộng làn chuẩn 3,75 m trên ảnh ghép mặt đường) thay cho giả định 1,45 m.
3. **Splat có độ sâu**: thêm prior độ sâu đơn ảnh (Depth Anything) vào huấn luyện, bớt splat lơ lửng.
4. **Vân mặt đường độ phân giải cao hơn gần camera** (2 cm) và giữ chi tiết ngang. Vết bánh, ổ gà là thật.
5. **Bóng đổ của xe và cột** lên mặt đường theo hướng nắng đo từ video.
6. **Nhiều video cùng tuyến** (nhiều lượt chạy, nhiều làn), ghép chung một cảnh. Đây là con đường tự nhiên tới chất lượng Tesla.

### 9.6. Rút thời gian dựng từ giờ xuống phút (nghiên cứu)

Khác biệt cốt lõi với Tesla: Tesla dùng **mạng dựng một lượt** (mạng đã huấn luyện trên dữ liệu khổng lồ, chạy một lượt ra cảnh 3D, camera đã cân chỉnh, nhiều camera cùng lúc). Mình đang **tối ưu từng cảnh** (hàng nghìn bước).

Hướng thử:
- Mạng Gaussian dựng một lượt (họ pixelSplat, MVSplat, DepthSplat) cho khung nhìn gần: vài giây mỗi đoạn, cần GPU rời, chất lượng thấp hơn.
- Dùng kết quả dựng một lượt làm điểm khởi đầu, rồi tối ưu thêm vài trăm bước.
- Chuyển huấn luyện sang máy CUDA thuê theo giờ khi cần nhanh.

---

## 10. Phụ lục: lệnh mẫu

```bash
cd cases/02-cao-toc-phan-thiet-dau-giay
pip install -r requirements.txt && npm install
make frames VIDEO=input/recording.mov        # 01 · tách khung (6/giây, cắt khung, 1600×900)
make masks sfm align                         # 02–04 · mặt nạ, SfM, neo OSM + cổng tốc độ
make train                                   # 11 · Brush trên máy có GPU (~35 phút trên M1 Max)
make post                                    # 04–16 · mọi bước còn lại, chạy lại được bất cứ lúc nào (~3 phút)
make vehicles                                # 14–15 · nhận dạng, bám và chiếu xe thật
make video VIDEO=input/recording.mov         # 17 · video gốc cho chế độ Trên dưới (không vào git)
make test                                    # bộ điều tốc + kiểm mọi chế độ của trang
make measure V=v_moi                         # đo độ giống + cổng PSNR
make serve                                   # http://localhost:8767/
```

Tham số trang hữu ích: `?m=drive&hold=1&t=20` · `?cmp=200` · `?split=1` · `?foff=9&ths=0.78` · `?gct=1&gst=1` · `?aa=1` · `?pr=1` · `?gov=0` · `?nosplat=1` · phím **B**.

---

*Nguồn tài sản dùng trong POC: Ferrari 458 Italia (vicent091036, ví dụ three.js), Car Concept (Eric Chadwick / Khronos, CC BY 4.0), ez-tree (Daniel Greenheck, MIT), Spark (World Labs, MIT), three.js (MIT), OpenStreetMap (ODbL). Video đầu vào thuộc người quay, chỉ dùng nội bộ.*
