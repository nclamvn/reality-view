# Ca 04 · Xa lộ Loop 202, Arizona (video màn hình Tesla FSD)

Đầu vào là một bản ghi màn hình Tesla FSD v14.3 Lite dài 29,8 giây, đăng trên X. Mục tiêu: từ đúng video đó dựng lại cảnh 3D và nhìn bằng camera ảo bám đuôi, tức là làm lại ý tưởng Reality View của Tesla bằng dây chuyền của kho này, cộng thêm các kỹ thuật mới cần cho loại video này.

![Tự lái: camera ảo bám đuôi, xe thật phát lại, xe đầu kéo chạy kèm bên phải](../../docs/img/arizona_tu_lai.jpg)

| | Ca 02 | Ca 03 | Ca 04 |
|---|---|---|---|
| Tuyến | Phan Thiết – Dầu Giây | Pháp Vân – Cầu Giẽ | Loop 202 hướng Tây, Arizona |
| Video dùng | 66 s, 400 khung, 6 khung/giây | 43,5 s, 261 khung | 29,8 s, 359 khung, 12 khung/giây |
| Ống kính | góc thường | góc rộng | hẹp, góc nhìn ngang ~45° (f ≈ 1900 px ở bề ngang 1600) |
| Lớp phủ trên hình | không | taplo, logo | chữ số tốc độ, biển 65, vệt đường dẫn màu lam, hai nhãn góc dưới |
| Tỉ lệ mét | khớp OpenStreetMap | khớp OpenStreetMap | tốc độ in trên màn hình |
| Tư thế camera | SfM (COLMAP) | SfM, tiêu cự chốt | đo đường từ màn hình + hình học cực tuyến, rồi chỉnh bó |
| Xe thật phát lại | 12 | 21 | 32 (36 vết, bốn cặp gộp; một xe đầu kéo đặt theo số đo tay) |
| Xe mình | | | crossover điện không thương hiệu (CC BY 4.0, từ bản 1.4) |
| Vật dựng lại | | | 5 tấm biển nướng từ video, 8 cột đèn, 15 cột điện, hộ lan, chiều ngược lại, cây bụi, dải chân trời |

## Kết quả (bản 1 tới 1.4)

Đo trên 6 khung **không có trong dữ liệu học** (khung 30, 90, …, 330), ở đúng tư thế camera thật, bỏ vùng có xe và lớp phủ màn hình.

| | PSNR | SSIM | Khớp cạnh | LPIPS ↓ |
|---|---|---|---|---|
| Ca 02 (tham chiếu) | 22,11 | 0,798 | | 0,375 |
| Ca 03 | 20,63 | 0,727 | 0,691 | 0,382 |
| Ca 04, lượt huấn luyện A một mình | 22,20 | 0,861 | 0,437 | 0,480 |
| Ca 04 bản 1 (ghép lượt A và lượt B) | 23,37 | 0,873 | 0,627 | 0,455 |
| Ca 04 bản 1.1 (mặt đường làm sạch, vạch sơn vẽ lại) | 23,47 | 0,875 | 0,603 | 0,419 |
| **Ca 04 bản 1.2** (bỏ bóng ma, dựng lại biển, cột, hộ lan; thêm phần dựng bù) | **22,77** | **0,850** | **0,536** | **0,425** |

Theo vùng (bản 1): trời 30,1 dB, mặt đường 22,6 dB, công trình hai bên 21,2 dB, cây bụi 23,1 dB.

![Khung giữ lại: video gốc bên trái, cảnh dựng bên phải](../../docs/img/arizona_giu_lai.jpg)

Con số chung cao một phần vì trời quang và mặt đường chiếm phần lớn khung hình; LPIPS vẫn kém hai ca trước, tức là ảnh còn mờ hơn video. Hai giới hạn chính:

1. **Bộ huấn luyện splat xén cảnh theo một khối hộp tự co.** Brush 0.3 huấn luyện kiểu MCMC: splat có độ đục thấp bị dời tới chỗ đang cần, và cảnh bị xén theo một hộp tính lại từ chính phân bố splat. Với tuyến dài và thẳng, hộp co về nơi nhiều splat. Lượt A (điểm khởi tạo là điểm SfM và điểm mặt đường) chỉ giữ mét 32 tới 488 của 615 mét: sau mét 488 không còn splat nào, khung giữ lại 330 do chính Brush dựng ra là ảnh đen, nền xa bị kéo về gần thành vệt nhoè. Thu nhỏ toạ độ 20 lần không đổi gì (giới hạn theo phân bố, không theo đơn vị). Lượt B thêm 200 nghìn điểm trên mặt cầu bán kính 1 km (`init_dome`): nền xa (cột điện, biển quảng cáo, giá biển báo cuối tuyến) về đúng chỗ, nhưng hộp trượt về phía trước và mất 200 mét đầu. Bản 1 **ghép hai lượt theo quãng đường** (`12a_merge_runs.py`): gần tuyến lấy A trước mét 270 và B sau đó, nền xa lấy B. Cách này chữa được triệu chứng; nguyên nhân nằm trong bộ huấn luyện.
2. **Ống kính hẹp.** Camera chỉ nhìn ±22° quanh hướng đi, nên thứ nằm hai bên chỉ được thấy từ rất xa. Camera ảo lùi sau và cao hơn nhìn rộng hơn camera thật; phần ngoài đó không có dữ liệu, trang xem vẽ nền đất và trời theo số đo.

Bản 2 dự kiến (sửa ảnh góc mới bằng mô hình khuếch tán Difix3D+ rồi huấn luyện lại) **chưa chạy**, xem cuối trang.

## Bản 1.1: liền mạch và chân thật hơn

Vòng này không huấn luyện lại splat. Nó sửa những chỗ hình đổi đột ngột khi xem chế độ Tự lái và những chỗ trông giả.

**Đo độ liền mạch** (`tools/continuity.js` + `tools/continuity.py`, `make smooth V=<tên>`). Đi hết tuyến từ giây 3 tới 25,8 theo bước 1/8 giây, đọc thẳng khung vẽ sau mỗi bước, so từng cặp ảnh liền nhau theo ô 10×10 điểm ảnh. Một bước bị tính là giật khi một nhóm ô đổi vọt so với trung vị của chính nó trong ±6 bước và so với cả hai bước kề. Xe vượt sát qua làm hình đổi nhiều nhưng đều, nên không bị tính.

| | Điểm giật trung bình | p95 | Bước nặng nhất |
|---|---|---|---|
| Bản 1 | 50,2 | 141 | 2081 |
| Bản 1.1 | 21,1 | 119 | 207 |

Bước nặng nhất của bản 1 là một vạch ngang màu lam xám chắn cả mặt đường ở mét 390–407: các khung nguồn đoạn đó lệch cân trắng, ảnh ghép giữ nguyên độ lệch, xe chạy qua thì cả mặt đường đổi màu trong nửa giây. Những bước còn lại của bản 1.1 chủ yếu là vạch đứt lướt qua giữa hai bước 1,9 m (lấy mẫu thưa, không phải giật thật) và xe vượt từ mép khung vào.

![Trước và sau ở cùng bước: trên là mét 409, dưới là lúc bán tải đỏ vượt lên](../../docs/img/arizona_truoc_sau.jpg)

Những gì đã sửa:
- **Mặt đường** (`07_road_paint.py`, chạy sau bước 16). Cân màu theo từng dải 1 m × 1 m so với trung vị trượt ±40 m, chỉ nhân bù chỗ lệch quá 4 %. Khử vệt bóng xe di động ở hai ô chỉ định tay (`road_clean`). Dò vạch sơn, nối thành 10 vạch theo tuyến, phân loại liền hay đứt, tìm tâm từng đoạn đứt (3,05 m); xoá vạch nhoè khỏi ảnh ghép và ghi `paint.json` để shader vẽ lại vạch có mép sắc ở mọi khoảng cách. Vết sáng nhạt hơn sơn (mép vệt bóng) bị loại.
- **Đường đi của camera** làm mượt Gauss 0,25 s (`path_smooth`). Rung dọc tuyến đo được trước đó là 2,8 cm mỗi khung, đủ thấy khi camera ảo bám theo. Chế độ đo vẫn dùng tư thế gốc.
- **Xe giao thông**. Nội suy bậc ba qua các nút 0,5 s nên tốc độ không còn gãy mỗi nửa giây. Mũi xe quay theo vectơ vận tốc khi chuyển làn, không trượt ngang. Xe hiện và ẩn dần (0,8 s, xe đầu kéo 1,6 s) ở cả năm biên: đầu và cuối khoảng thời gian có mặt, mép tầm nhìn 240 m, đầu và cuối tuyến, vùng chồng lên xe mình. Bản 1 bật tắt tức thì. Bốn cặp vết bị đổi mã giữa chừng được gộp thành một xe liền mạch, cùng mẫu và màu (36 vết còn 32 xe).
- **Nạp trước**. Mọi mẫu xe, shader và ảnh mặt đường được nạp và đẩy lên GPU dưới màn chờ, nên không còn khựng lúc một xe lần đầu vào khung hình.
- **Vòng lặp Tự lái**. Hết tuyến thì phủ sương 0,7 s qua chỗ nối thay cho nhảy cảnh.

Chân thật hơn:
- **Bóng nắng có hướng**. Video quay chiều muộn, nắng thấp từ bên phải: hướng đặt là 90° bên phải hướng đi, cao 38° (`sun_rel`). Mọi xe, kể cả xe mình, đổ bóng dài sang trái với độ dài bằng chiều cao xe × cot(độ cao mặt trời). Đèn chiếu sáng xe và quầng nắng hậu kỳ theo cùng hướng.
- **Mặt nhựa**. Hạt nhựa ba tầng tắt dần theo cỡ điểm ảnh trên mặt đường nên phần xa không nhấp nháy. Phần nhìn chếch xuống tối và lạnh hơn phần nhìn sát mặt đường, theo đo màu các hàng ảnh của video (`road_near_tint`).
- **Nền đất ngoài đường** có vân sáng tối và đám bụi thấp (`ground_tex`), nhạt dần về màu chân trời ở xa. Đây là phần dựng bù, không phải số đo.

Trên khung giữ lại: LPIPS 0,455 → 0,419, PSNR 23,37 → 23,47 dB (mặt đường 22,6 → 22,8 dB), khớp cạnh 0,627 → 0,603. Khớp cạnh giảm vì vạch sơn vẽ lại hẹp và sắc hơn vạch trong video, lệch vài cm thì mất điểm cạnh.

Chưa sửa được: cây và biển báo nổi lơ lửng ở hai bên (splat thưa ngoài ống kính hẹp), mẫu xe đầu kéo vẫn là khối dựng tay.

## Bản 1.2: bỏ bóng ma, vật thể nguyên vẹn

Ảnh chụp từ camera ảo của bản 1.1 còn đầy vệt mờ lơ lửng: splat chỉ đúng khi nhìn từ đúng chỗ camera thật đã đứng, lệch góc là thành vệt. Vòng này thay hẳn các vật đứng lớn bằng vật dựng sạch và bỏ phần splat còn lại không đáng tin.

![Cùng thời điểm, cùng góc máy: bản 1.1 bên trái, bản 1.2 bên phải](../../docs/img/arizona_vat_the.jpg)

**Tấm ảnh nướng từ video** (`08_cards.py`, `bake.py`). Giá biển long môn ở mét 320, biển "Gateway / Exit 34B" ở mét 580, biển báo nhập làn màu vàng và hai biển quảng cáo là các mặt phẳng thẳng đứng. Mặt phẳng lấy từ điểm SfM nằm trên mặt biển. Mỗi điểm ảnh của tấm lấy màu từ khung nhìn nó nét nhất mà không bị xe hay lớp phủ che. Độ trong suốt phải qua hai phép thử cùng lúc. Một là khác màu trời ở chính khung nét nhất. Hai là khác trời ở ít nhất 85 % số khung thấy điểm đó: vật nằm đúng trên mặt phẳng thì khung nào cũng thấy, vật ở xa phía sau trượt đi theo thị sai. Phép thử thứ hai loại được cột đèn, cột điện và biển phía sau lọt vào mặt phẳng. Khung đỡ cong của giá long môn và cánh tay biển Gateway dựng bằng ống thép thật, đặt theo đường viền đo trên ảnh nướng, nên nhìn từ trên cao vẫn tròn.

**Cột đèn và cột điện.** Vị trí lấy từ cụm điểm SfM cao trên 4 m. Với cột đèn, điểm SfM nằm chủ yếu trên cánh tay: chân cột ở đầu xa đường, cánh tay vươn về phía đường. Chân cột còn được tinh chỉnh bằng chính video (`polefit.py`): thân cột là vạch tối mảnh trên nền trời, chỗ đúng là nơi đoạn thẳng đứng chiếu vào mọi khung đều trùng vạch tối. Chỉ nhận khi điểm cao gấp ba nền và không chạm mép ô tìm, được 5 trên 8 cột đèn. Cột điện bên trái theo một hàng cách nhau khoảng 100 m, có xà ngang, sứ và dây võng nối các cột cùng hàng.

**Bỏ splat bóng ma** (`12b_cut_objects.py`). Bỏ splat ở chỗ đã có vật dựng lại, trên các làn xe (vệt xe chạy qua), trên lề phải và nhánh ra từ 1,3 m tới 4,5 m (vệt xe trên nhánh ra, nóc thùng xe đầu kéo), vệt xanh sẫm (màu cabin xe đầu kéo và vệt đường dẫn lọt qua mặt nạ), sương mờ đục dưới 12 %, đốm mờ hay to ở nền xa, và cụm quá thưa ngoài đường (dưới 25 splat trong bán kính 2,5 m). Còn 8,3 nghìn trên 37,5 nghìn splat. Phần giữ lại chủ yếu là mặt đất ven đường và cây bụi đủ dày.

**Phần dựng bù** (không phải số đo, chỉ cho cảnh đủ đầy khi nhìn từ góc khác):
- hộ lan thép bên trái (lat −15,85 m, cao 0,82 m) và lòng đường chiều ngược lại bên kia hộ lan. Vị trí ngang của chiều ngược lại đo từ chân hộp nhận dạng của xe ngược chiều: −17 tới −30 m;
- cây bụi sa mạc thưa, khối đa diện thấp màu xanh xám và nâu khô, dày ở gần đường, thưa dần ra xa;
- dải chân trời (`10c_horizon.py`): núi và khu nhà rất xa ghép từ video theo hướng nhìn, lấy trung vị qua mọi khung nên vật gần bị gạt bỏ, vẽ trên dải cầu đi theo camera;
- đầu kéo màu trắng bạc như video, thêm váy chắn gió hai bên rơ-moóc.

![Góc Trên cao, gần giá long môn](../../docs/img/arizona_tren_cao.jpg)

**Đổi lại trên khung giữ lại**: PSNR 23,47 → 22,77 dB, SSIM 0,875 → 0,850, khớp cạnh 0,603 → 0,536, LPIPS 0,419 → 0,425. Đo tách từng phần cho thấy vì sao:

| Biến thể (khung giữ lại) | PSNR | Khớp cạnh | Trời (dB) |
|---|---|---|---|
| Chỉ lọc bóng ma, không vật dựng lại | 21,77 | 0,319 | 31,3 |
| + tấm biển và cột (không dây, không bụi, không dải chân trời) | 22,75 | 0,534 | 28,8 |
| + dải chân trời | 22,96 | 0,555 | 28,7 |
| + dây điện và cây bụi (bản đăng) | 22,77 | 0,536 | 29,1 |

Lọc bóng ma làm trời sạch hơn (30,1 → 31,3 dB) nhưng mất cả vật thật ở xa. Tấm biển và cột lấy lại 1 dB. Cột và cánh tay đèn lệch vài điểm ảnh so với video nên trên nền trời vẫn tốn điểm. Cây bụi và dây điện là phần bịa thêm, khớp video kém hơn nên tốn 0,2 dB. Bản này đổi một ít độ khớp ở đúng góc camera thật lấy cảnh sạch ở mọi góc camera ảo, đúng yêu cầu của vòng này.

Chưa làm: cột điện ở xa chỉ có những cột SfM bắt được (video thấy nhiều hơn); cây bụi đặt ngẫu nhiên chứ không theo vị trí thật; xe chiều ngược lại chưa phát lại.

## Bản 1.3: trọn độ dài video, phim dựng không giật

Yêu cầu của vòng này: video dựng dài bằng video gốc (29,8 s, dưới 60 s), chân thực, không giật, không mất khung. Bốn hướng được đề xuất và phản biện trước khi làm, xem [docs/ca04_ban_luan](../../docs/ca04_ban_luan/). Hướng chọn là làm cả hai: trang xem phủ trọn 0 → 29,8 s, và thêm một phim dựng từng khung để không phụ thuộc tốc độ máy người xem.

![Phim dựng ở giây 0, 14,9 và 29,8](../../docs/img/arizona_phim.jpg)

**Phủ trọn hai đầu.** Bản 1.2 chỉ chiếu giây 1,6 → 28,4 (Trình diễn) và 3 → 25,8 (Tự lái), vì camera bám đuôi lùi sau xe và nhìn xa về trước, ra khỏi phần mặt đường đã ghép. Đã sửa:
- đường tâm tuyến và đường đi camera kéo dài thêm 80 m trước mét 0 (thẳng theo hướng đầu tuyến) và 320 m sau mét 615 (theo cung có độ cong đo ở cuối tuyến, khoảng 0,045° mỗi mét), thêm 4 s mỗi đầu theo tốc độ đo;
- mặt đường ngoài phần ghép là phần dựng bù: màu theo trung vị từng hàng ngang của 55 m mặt đường thật sát biên, vạch sơn theo đúng làn, chu kỳ và pha đo ở đó (`07_road_paint.py`, `road_ext.json`), nhạt dần vào sương ở xa;
- phanh, nghiêng, lắc và bánh xe của xe mình tính thẳng từ thời gian, không cộng dồn theo khung, nên mọi lần dựng cùng một thời điểm ra cùng một ảnh;
- xe chạm biên thời gian được ngoại suy thêm 3 s, dừng sớm nếu sắp đè xe khác; vết bị đổi mã gối nhau được nối có trộn; hai xe chồng nhau thì xe sau mờ đi (31 xe);
- Trình diễn chiếu t = 0 → 29,8 cộng 2 s mở và 4,6 s kết; Tự lái lặp −0,9 → 30,7 s, phủ sương ngoài khoảng có số đo.

**Phim dựng** (`tools/render.js`, `make film`). Chromium không màn hình dựng từng khung ở thời điểm cố định, đồng hồ của trang là đồng hồ ảo, nên không có khung nào bị rơi hay trễ dù máy dựng chậm (khoảng 9 s mỗi khung trên máy không GPU). 30 khung/giây, 1280×720, mỗi khung trung bình 4 khung con trải trong nửa chu kỳ khung (màn trập 180°), nên vạch đứt lướt qua có nhoè như máy quay thật. Trang có nút **Phim** mở lớp phủ phát phim, cảnh 3D tạm dừng trong lúc đó.

| Độ liền mạch, 0 → 29,8 s | Bước | Điểm giật trung bình | p95 | Bước nặng nhất |
|---|---|---|---|---|
| Bản 1.2, trang xem, 12 bước/giây | 357 | 32,6 | 85,7 | 2006 |
| Bản 1.3, trang xem, 12 bước/giây | 357 | 26,0 | 85,0 | 417 |
| Video gốc, 30 khung/giây (sàn tham chiếu) | 893 | 10,0 | 58,4 | 615 |
| **Phim dựng, 30 khung/giây** | **893** | **9,2** | **38,8** | **223** |

Giây đầu tiên của bản 1.2 có điểm 250 (đất trống dưới gầm xe, xe bán tải đỏ bật ra), bản 1.3 còn 13. Phim dựng giật ít hơn chính video gốc vì video gốc là bản ghi màn hình nén, có khung lặp và khung nhảy. Phim đủ 894 khung, 29,80 s, không khung nào trùng nhau (kiểm bằng framemd5), 6,9 MB.

Bước nặng nhất còn lại của phim (giây 26,1) là bóng xe đầu kéo trên mặt đường tắt khi xe ra khỏi vùng bóng đổ; các bước trên 50 khác là xe vượt sát từ mép khung. Độ giống ở khung giữ lại không đổi so với bản 1.2 vì chế độ đo dùng tư thế gốc.

## Bản 1.4: xe mình mới

Xe mình đổi từ mẫu xe ý tưởng "Car Concept" sang một crossover điện kiểu coupe, sơn trắng, dải đèn hậu liền một vệt ngang. Mẫu Tesla hay VinFast không dùng: đó là thiết kế sản phẩm của hãng. Thay vào đó là một thiết kế không mang thương hiệu, giấy phép mở.

Cách chọn: lọc toàn bộ siêu dữ liệu Objaverse (khoảng 800 nghìn mẫu) lấy 7 nghìn mẫu xe CC BY hoặc CC0; bỏ tên hãng, xe đua, xe cổ, đồ chơi, xe hư; tải 24 mẫu đứng đầu và dựng ảnh bốn phía bằng Blender để so. Chọn "3D SUV Car" của Asuking (CC BY 4.0). Mẫu gốc bị cắt vụn thành nhiều mảnh vỏ hở mối nên có vệt sọc trên nóc; `pipeline/17_ego_car.py` gộp và hàn các mảnh, sửa pháp tuyến, rút còn 57 nghìn mặt, đặt lại vật liệu (sơn, kính, đèn hậu phát sáng, đèn pha trắng), thay vành trắng phẳng bằng vành sẫm 10 chấu, gom mỗi bánh thành một nút quay quanh trục. Bán kính bánh đo trên mẫu nên bánh lăn khớp quãng đường. Phim dựng được dựng lại với xe mới: 894 khung, 29,80 s, 7,0 MB, điểm giật 9,1 (bản 1.3: 9,2).

## Những gì video này buộc phải làm khác

**Thước đo lấy từ chính màn hình**
- **Tốc độ in trên màn hình là thước mét** (`04s_speed_ocr.py`): đọc chữ số mỗi khung bằng Tesseract (353/359 khung đọc được, 2 khung sửa bằng trung vị), cộng dồn ra 615 m trong 29,8 s, tốc độ 34 → 64 dặm/giờ. Không cần bản đồ.
- **Tiêu cự và cao độ camera từ vạch làn** (`tools/lane_calib.py`): điểm tụ của vạch làn nằm đúng tâm ảnh; bề rộng làn 3,66 m cho cao độ camera 1,30–1,40 m; quãng đường thật giữa hai khung so với quãng đo trên ảnh nhìn từ trên xuống cho tiêu cự 1780–2030 px; chu kỳ vạch đứt 12,19 m cho 1830–1960 px. Chọn 1900 px, không méo. Sau khi dựng, bước làm sạch vạch của ca 03 chạy thử trên ảnh ghép đo lại chu kỳ vạch đứt ra 12,2 m.
- **Che lớp phủ màn hình** (`02a_static_mask.py`): ô chữ số, biển tốc độ, hai nhãn, và vùng lam xuất hiện ở hơn nửa số khung (vệt đường dẫn). Cùng với xe, mặt nạ bỏ 52 % diện tích trung bình.

**Tư thế camera không qua SfM tăng dần** (`03o_odo_pose.py`)
- SfM thường với tiêu cự đúng chỉ khớp 2/61 khung. Nới ngưỡng góc tam giác thì khớp đủ nhưng tỉ lệ trôi 0,55 → 1,22 trong 5 giây và hướng lệch 29°, trong khi vật ở rất xa cho thấy xe quay chưa tới 0,5°. Lý do: mặt đường nhẵn, đặc trưng dồn ở dải chân trời, ống hẹp, xe chạy thẳng.
- Cái đã biết chắc: camera gắn cứng trên xe nên hướng tịnh tiến luôn là tâm giãn nở (= tâm ảnh), độ dài tịnh tiến là quãng đường từ tốc độ. Mỗi cặp khung chỉ còn ba ẩn là phép quay, giải bằng ràng buộc cực tuyến trên các cặp điểm khớp (1069 cặp khung, sai số trung vị 0,29 px). Phép quay toàn cục bằng bình phương tối thiểu, vị trí bằng cộng dồn quãng đường theo hướng nhìn, rồi tam giác hoá và chỉnh bó có tiên nghiệm vị trí (dọc 8 cm, ngang 30 cm, đứng 20 cm).
- Kết quả: 359/359 khung, 19 nghìn điểm, lỗi chiếu lại 0,67 px, tỉ lệ dọc tuyến lệch dưới 1 %, quỹ đạo không bậc (0,01 m). Đã thử và bỏ: đưa tiên nghiệm vị trí vào SfM tăng dần của COLMAP (bước căn theo tiên nghiệm thất bại vì các vị trí gần thẳng hàng).

**Mặt đường cho ống hẹp** (`05_road_mosaic.py`)
- Ống hẹp và lớp phủ che phần gần, nên mỗi điểm mặt đường phải lấy màu từ camera cách nó ít nhất 21 m, điểm càng lệch ngang càng phải lấy từ xa hơn (`mosaic_dist`).
- Trộn mềm theo khoảng cách (`mosaic_feather`, cửa sổ Hann 12 m) thay cho trung vị: nắng thấp làm bóng xe chạy cùng chiều đổ dài lên mặt đường, lấy trung vị từng dải thì thành răng cưa.
- Chỗ không khung nào thấy (dải giữa làn dưới vệt đường dẫn, lề phải sau xe đầu kéo) được tô bằng màu điển hình của chính vệt ngang đó trên cả tuyến. Đây là phần **dựng bù**, không phải số đo.
- Mặt cắt nhiều làn, có chỗ nhập làn và lề đất phẳng: trải ảnh ghép trên cả dải ±15,8 m (`road_band_fixed`), không tìm mép lòng đường, không có dải phân cách bê tông.

**Xe thật** (`15_vehicles.py`)
- Cả dòng xe tăng tốc sau chỗ nhập làn, nên mỗi vết khớp bằng đường cong trơn theo nút 0,5 s thay cho đường thẳng (`veh_curve`); đường thẳng lệch tới hàng chục mét ở giữa vết.
- Đáy hộp nhận dạng là đuôi xe, nên tâm mẫu xe lùi ra xa nửa chiều dài (`veh_rear_ref`). Vị trí ngang lấy theo mép ngoài của đuôi xe (`lat_edge`).
- Đường đông, xe nối đuôi cùng làn: hai hộp thẳng hàng nhưng cỡ khác hẳn là hai xe (`dup_size_ratio`). Trước khi sửa, xe chạy ngay trước bị coi là bản trùng của một xe ở xa.
- Chỉ phát lại xe trên phần đường đã dựng mặt, cùng chiều, tốc độ khớp được hợp lý, đủ 12 lần nhận dạng: 36 vết, gộp các cặp bị đổi mã giữa chừng còn 32 xe. Xe ngược chiều và xe trên đường bên kia hộ lan (khoảng 50 vết) bỏ.
- **Xe đầu kéo chạy kèm bên phải 15 giây**: đuôi rơ-moóc nằm ngoài khung nên đáy hộp không cho biết xe ở đâu. Quỹ đạo của riêng xe này đặt theo số đo tay trên 8 khung (`vehicles_review.json`, mục `sua`), mẫu xe dựng bằng khối dài 21,6 m. Sai số ước lượng ±3 m dọc tuyến.

**Trời và splat**
- Trời quang: vẽ theo màu đo ở 5 độ cao (`sky_grad`), không dùng toàn cảnh trời ghép (ống hẹp chỉ phủ một ô nhỏ, lộ mép).
- Lọc splat thêm cho camera ảo. Gần tuyến (trong 28 m): bỏ mảnh trời lơ lửng (`splat_sky`), đốm lớn và gai (`splat_big`, `splat_needle`), thứ cao quá 14 m. Nền xa (lượt B): chỉ giữ splat đủ đặc, không sáng như trời, không quá to, không cao bất thường so với khoảng cách, và không nằm trong vùng bị che ở hầu hết các khung; bỏ phần màu đổi theo hướng nhìn. Còn 37 nghìn splat (0,8 MB); mặt đường do lưới ảnh ghép đảm nhiệm.

## Bản 2: chưa chạy, cần quyết định của chủ dự án

Kế hoạch là quy trình Difix3D+ (NVIDIA, CVPR 2025): dựng ảnh ở các tư thế gần camera ảo, sửa bằng mô hình khuếch tán một bước, đưa ảnh đã sửa vào huấn luyện lại. Trọng số `nvidia/difix` đã tải (4,9 GB) nhưng **chưa chạy lần nào**: việc chạy mã pipeline của bên thứ ba cần chủ dự án đồng ý. Mã và trọng số theo NVIDIA License, chỉ dùng nghiên cứu phi thương mại, không đưa vào kho.

## Tái lập

```bash
make frames masks speed                  # khung 12/giây, mặt nạ, tốc độ → quãng đường
make sfm exposure align road init sky    # tư thế, phơi sáng, neo mét, mặt đường, điểm khởi tạo
make train                               # Brush, 24000 bước, bốn lượt (A, B, mỗi loại một bản đủ khung và một bản giữ khung); M1 Max: khoảng 30 phút mỗi lượt
make splat vehicles tiles gates
make holdout && make measure-ho V=v1     # điểm khách quan
make smooth V=a1                         # độ liền mạch trang xem, 0 → 29,8 s
make film                                # phim dựng 30 khung/giây (khoảng 2 giờ trên máy không GPU)
```

Lượt A của bản đăng được huấn luyện với ảnh ghép mặt đường của một bước trung gian (144 nghìn điểm mặt đường); chạy lại `make init` hôm nay ra 136 nghìn điểm.

## Nguồn

- **Đầu vào:** video của @flightmediic trên X, bản ghi màn hình Tesla FSD v14.3 Lite. Chỉ dùng cho nghiên cứu; video không có trong kho.
- **Mẫu xe:** xem `viewer/veh/credits.json` và [THIRD_PARTY](../../docs/THIRD_PARTY.md). Xe chính: Car Concept (Khronos glTF Sample Assets, Eric Chadwick, CC BY 4.0).
