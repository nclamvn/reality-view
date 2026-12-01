# Reality View

**Dựng lại thế giới quanh xe thành không gian 3D đi lại được, từ một video camera hành trình, rồi chứng minh độ giống bằng số đo.**

Nghiên cứu theo hướng tính năng Reality View trên Tesla FSD (camera ảo nhìn xe mình từ góc mà không camera thật nào quay). Mục tiêu là hiểu cơ chế, đo được khoảng cách tới sản phẩm thật, và có một dây chuyền chạy lại được.

![Chế độ Trên dưới: video gốc ở trên, cảnh dựng lại ở dưới vẫn xoay và zoom được](docs/img/cao_toc_tren_duoi.jpg)
<sub>Ảnh chụp trên MacBook Pro M1 Max, Chrome: video gốc ở trên, cảnh dựng 3D ở dưới chạy cùng thời điểm.</sub>

---

## Tóm tắt

| | Ca 02 · Cao tốc Phan Thiết – Dầu Giây |
|---|---|
| **Đầu vào** | 1 video 66 giây quay qua kính lái. Không GPS, không thông số ống kính |
| **Đầu ra** | 2 km đường dựng lại trên trình duyệt, gồm: cảnh 3D Gaussian Splatting; mặt đường và dải phân cách là lưới đo được; xe thật phát lại đúng làn, đúng lúc; camera ảo bám đuôi, nhìn từ trên cao, chế độ Trên dưới |
| **Độ giống với video** | PSNR 12,97 → **16,92 dB**, SSIM 0,686 → **0,751**, mặt đường 14,30 → **22,01 dB**. Đo ở đúng tư thế camera thật, bỏ vùng có xe |
| **Hiệu năng** | **8,3 ms/khung** (120 khung/giây, p95 9,1 ms), GPU 4,1 ms trên M1 Max, Chrome, 3338×1792 điểm ảnh |
| **Neo bản đồ** | OpenStreetMap: sai số góc 0,77°, quỹ đạo lệch tuyến 2,66 m, tốc độ suy ra 109 km/h |
| **Tái lập** | `make post` chạy lại toàn bộ phần sau SfM và huấn luyện trong ~3 phút. Kết quả trùng từng byte với bản trình diễn; độ giống đo lại 16,92 dB |

---

## Bằng chứng

### Độ giống với video gốc

Camera ảo được đặt đúng vị trí và hướng camera thật ở từng khung. Ảnh dựng được chụp lại rồi so với khung video gốc.

![Video gốc và ảnh dựng ở cùng tư thế camera, ba thời điểm](docs/img/cao_toc_do_giong.jpg)

Các con số không phải chấm bằng mắt. Mỗi thay đổi đều được đo lại và chỉ được giữ khi chỉ số tăng:

![Tiến trình PSNR qua các phiên bản](docs/img/so_do_chi_so.png)

| Phiên bản | Thay đổi chính | PSNR | SSIM | Mặt đường |
|---|---|---|---|---|
| v12 | splat + lưới mặt đường đầu tiên | 12,97 | 0,686 | 14,30 |
| v13 | dải phân cách đo từ video, cắt mép cỏ, lọc splat lem | 14,66 | 0,704 | 15,42 |
| v14 | rừng sinh bù lùi sau rừng thật 9 m | 15,82 | 0,711 | 15,42 |
| v16 | sửa khung ảnh cây xa, vách rừng, hệ số chiều cao | 15,90 | 0,717 | 15,41 |
| v19 | sửa bẫy hệ màu của shader mặt đường | 16,77 | 0,748 | 20,47 |
| v20 | hiệu chỉnh màu trời và độ sáng nhựa theo video | 16,91 | 0,750 | 21,99 |
| **v21** | **kho mã sạch, dây chuyền chạy lại bằng `make post`** | **16,92** | **0,751** | **22,01** |

Số liệu gốc: [`measure/history.json`](cases/02-cao-toc-phan-thiet-dau-giay/measure/history.json). Cách đo: [`measure/score.py`](cases/02-cao-toc-phan-thiet-dau-giay/measure/score.py) (PSNR, SSIM, SSIM thô, khớp cạnh, theo vùng đường / cây / nhà / trời).

### Hiệu năng trên máy thật

Bảng dưới do chế độ đo có sẵn trong trang tạo ra (bấm vào cảnh, nhấn phím **B**). Mỗi dòng đổi đúng một thứ, đo 120 khung sau 40 khung khởi động, kèm thời gian GPU đo bằng đồng hồ GPU của trình duyệt.

![Bảng đo hiệu năng trên MacBook Pro M1 Max](docs/img/cao_toc_hieu_nang.jpg)

| Trước tối ưu | Sau tối ưu |
|---|---|
| 11,6 ms/khung, p95 17,3 ms (hay tụt về 60 khung/giây) | 8,3 ms/khung, p95 9,1 ms (đủ 120 khung/giây) |
| GPU 7,7 ms · 4,2 triệu tam giác | GPU 4,1 ms · 2,4 triệu tam giác |

Những gì đã làm:
- Hậu kỳ chuyển từ bộ lọc CSS/SVG vào một lượt WebGL.
- MSAA chỉ bật trên màn thường, vì splat trộn màu trên từng mẫu nên MSAA làm chậm gấp đôi.
- Cây 3D chỉ giữ ở quãng gần xe khi camera thấp.
- Ô ảnh ≤ 4096 điểm ảnh, tải song song.
- Thêm bộ điều tốc độ phân giải, đạt 9/9 kịch bản máy giả lập.

### Các chế độ xem

| Tự lái: kéo xoay 360°, zoom | Trên cao |
|---|---|
| ![Tự lái](docs/img/cao_toc_tu_lai_m1max.jpg) | ![Trên cao](docs/img/cao_toc_tren_cao.jpg) |
| **Trình diễn: 6 chương tự kể** | **Điện thoại: Trên dưới** |
| ![Trình diễn](docs/img/cao_toc_trinh_dien.jpg) | <img src="docs/img/cao_toc_dien_thoai.jpg" alt="Trên dưới trên điện thoại" width="210"> |

<sub>Ảnh Tự lái và Trên dưới chụp trên M1 Max qua Chrome. Các ảnh còn lại dựng bằng trình duyệt không màn hình (SwiftShader): cùng hình ảnh, khác tốc độ.</sub>

---

## Phương pháp

![Sơ đồ khối mười tầng và vòng đo](docs/img/so_do_khoi.png)

Phương pháp có mười tầng và một vòng đo:

1. **Khung hình và mặt nạ.** Tách 6 khung/giây; che taplo, logo và mọi xe đang chạy (YOLO11m-seg).
2. **Hình học camera.** SfM bằng pycolmap, mô hình ống kính OPENCV.
3. **Neo vào thế giới thật.** Tỉ lệ mét lấy bằng cách khớp đường cong quỹ đạo với tuyến đường trên OpenStreetMap, không giả định từ chiều cao camera.
4. **Cảnh splat.** Gaussian Splatting (Brush), rồi lọc theo mét qua 9 lớp loại bỏ.
5. **Hình học đo được.**
   - Mặt đường ghép từ chính video.
   - Dải phân cách mặt cắt chữ F, vân nướng từ video.
   - Mép nhựa/cỏ và bìa rừng đo trên dữ liệu.
6. **Xe thật.** Nhận dạng, bám vết, chiếu tia xuống mặt đường. Không sinh thêm xe nào.
7. **Sinh bù có kiểm soát.** Rừng chỉ lấp phía sau rừng thật dựng từ video, và tắt được.
8. **Trình xem.** three.js + Spark, hậu kỳ một lượt, bộ điều tốc.
9. **Vòng đo.** Ảnh dựng ở đúng tư thế camera thật so với khung gốc; tham số được quét và chỉ giữ khi chỉ số tăng.
10. **Đóng gói và cổng kiểm.** Tốc độ suy ra hợp lý, PSNR không dưới ngưỡng, mỗi tệp ≤ 15 MB.

Tài liệu:
- [`docs/METHOD.md`](docs/METHOD.md): phương pháp đầy đủ, gồm thông số, cổng kiểm, 16 bài học, danh sách kiểm và lộ trình chạy một lèo.
- [`docs/method.html`](docs/method.html): bản sơ đồ tương tác.

![Mặt cắt ngang: ai đứng trước ai](docs/img/mat_cat_ngang.png)

### Vì sao Tesla nhanh hơn

![So sánh với Tesla](docs/img/so_sanh_tesla.png)

Cả hai đều vẽ thời gian thực. Khác biệt nằm ở bước dựng cảnh:
- Tesla chạy một mạng nơ-ron đã học sẵn, với 8 camera đã cân chỉnh.
- Ở đây, mỗi cảnh được tối ưu riêng từ một video, và còn phải dò vị trí camera.

Thời gian máy chạy đo được cho ca cao tốc:

| Bước | Thời gian | Máy |
|---|---|---|
| SfM | ~28 phút | máy chủ 2 luồng CPU |
| Huấn luyện splat | ~35 phút | M1 Max |
| Các bước còn lại | ~3 phút | |

---

## Hai ca thực nghiệm

| | [Ca 01 · Phố Hoàng Hoa Thám, Hà Nội](cases/01-pho-hoang-hoa-tham/) | [Ca 02 · Cao tốc Phan Thiết – Dầu Giây](cases/02-cao-toc-phan-thiet-dau-giay/) |
|---|---|---|
| Video | 93 s, phố đông xe máy | 66 s, cao tốc |
| Độ giống | 16,7 dB, SSIM 0,62 | 16,92 dB, SSIM 0,751 |
| Bài học | Trần chất lượng do dữ liệu quyết định: một camera, video nén hai lần, phía sau nhà không có thông tin | Đo, không bịa: lưới đo được cho vật cứng, chỉ phát lại xe thật, mọi thay đổi qua vòng đo |
| Trạng thái | Đóng băng (POC đầu) | Bản tham chiếu, dây chuyền chạy lại được |

---

## Chạy thử

```bash
git clone https://github.com/nclamvn/reality-view && cd reality-view/cases/02-cao-toc-phan-thiet-dau-giay
npm install                 # playwright: chỉ cần cho đo và kiểm thử
make serve                  # trang xem: http://localhost:8767/
make test                   # bộ điều tốc (9 máy giả lập) + đi qua mọi chế độ, bắt lỗi console
```

Dựng lại từ video: xem [README của ca 02](cases/02-cao-toc-phan-thiet-dau-giay/README.md). Lệnh chính là `make all VIDEO=…`; bước huấn luyện cần máy có GPU và Brush.

```
reality-view/
├── docs/                     METHOD.md (phương pháp), method.html (sơ đồ), img/ (ảnh bằng chứng)
└── cases/
    ├── 01-pho-hoang-hoa-tham/       POC đầu: pipeline/, viewer/pub/, measure/
    └── 02-cao-toc-phan-thiet-dau-giay/
        ├── Makefile                 make all · post · test · measure · serve
        ├── pipeline/                01_frames.sh … 17_video.sh, gates.py
        ├── viewer/                  trang sẵn sàng đăng + dữ liệu dựng
        ├── measure/                 measure.js, score.py, history.json
        ├── tools/  tests/           serve, shoot, smoke, compare_sheet, fitgeo · governor.test
        └── work/                    dữ liệu trung gian (không vào git)
```

---

## Giới hạn hiện tại

- **Khoảng cách ngang lệch.** Nghi do méo ống kính chưa khử: phép khớp ảnh cho camera cao 0,95 m so với giả định 1,45 m. Ở vài góc, dải phân cách trông hơi cao.
- **Rừng sau bìa là sinh bù**, không phải đo. Nó tắt được bằng nút Rừng dựng bù.
- **Xe ngược chiều.** Tốc độ dùng giá trị mặc định −86 km/h, vì dải phân cách che phần dưới xe. Một xe tải trắng ngược chiều ở giây 54 bị sót.
- **Ánh sáng đóng băng** theo lúc quay; xe là mô hình có sẵn, đổi màu theo màu đo được.
- **Hiệu năng mới đo trên một máy thật** (M1 Max). Bộ điều tốc mới kiểm trên máy giả lập.
- **Dựng cảnh chưa thời gian thực.** Phần xem thì đã thời gian thực.

## Lộ trình đề xuất

| Giai đoạn | Nội dung | Kết quả kiểm được |
|---|---|---|
| 1 · Chạy một lèo | Tự động hoá các bước còn chỉnh tay (vùng cắt, độ lệch thời gian, chọn mô hình camera, quét tham số); báo cáo tự sinh sau mỗi lần chạy | Từ video tới trang đã đăng không cần người canh; thời gian máy dưới 1 giờ |
| 2 · Chất lượng | Khử méo ống kính; ước độ cao camera từ ảnh; dữ liệu độ sâu khi huấn luyện; nhiều lượt chạy, nhiều làn trên cùng tuyến | PSNR > 20 dB toàn ảnh trên cùng bộ đo |
| 3 · Gần thời gian thực | Tách cảnh tĩnh (dựng trước từ nhiều lượt) khỏi vật động (định vị camera trong bản đồ + nhận dạng xe mỗi khung); thử mạng Gaussian dựng một lượt trên GPU rời | Ước tính 30–50 ms/khung, độ trễ 0,1–0,2 s trên máy có GPU mạnh (cần đo) |

Ước tính với máy Apple mạnh nhất hiện nay (Mac Studio M5 Ultra): dựng lại đoạn này mất khoảng 15–25 phút máy chạy. Con số này chưa đo.

---

## Nguồn và quyền dùng

- **Video đầu vào** là bản ghi màn hình video YouTube của người quay:
  - ca 01: kênh Vietnam Silent Routes;
  - ca 02: một video quay cao tốc Phan Thiết – Dầu Giây.
  
  Chỉ dùng cho nghiên cứu. Video ca 02 không có trong kho; khung hình thu nhỏ trong `viewer/` chỉ để so sánh.
- **Tài sản:** Ferrari 458 Italia (vicent091036, ví dụ của three.js), Car Concept (Eric Chadwick / Khronos, CC BY 4.0), ez-tree (Daniel Greenheck, MIT), Spark (World Labs, MIT), three.js r180 (MIT), Brush (Apache-2.0), OpenStreetMap (© những người đóng góp OpenStreetMap, ODbL).
- **Thực hiện:** Nguyễn Cảnh Lâm ([@nclamvn](https://github.com/nclamvn)) cùng Claude (Anthropic).
