# Thành phần bên thứ ba và giấy phép

Kho này chưa có tệp LICENSE cho mã của chính dự án. Chủ dự án cần chọn giấy phép trước khi mở cho bên ngoài đóng góp hoặc dùng thương mại. Bảng dưới liệt kê mọi thứ không do dự án viết, kèm điều kiện dùng.

## Đi cùng trang xem (nằm trong `viewer/`, được phát lại cho người xem)

| Thành phần | Phiên bản | Giấy phép | Ghi chú |
|---|---|---|---|
| three.js (`lib/three.*`, `OrbitControls.js`, `Pass.js`, `loaders/`, `utils/`) | r180 | MIT | |
| Spark (`lib/spark.module.min.js`) | 2.4 | MIT | World Labs, dựng Gaussian splat |
| Draco decoder (`draco/`) | đi kèm three.js | Apache-2.0 | |
| Ferrari 458 Italia (`ferrari.wasm`, `ferrari_ao.png`) | mô hình ví dụ của three.js | theo ghi công trong kho three.js (vicent091036) | Kiểm lại giấy phép gốc trước khi dùng thương mại |
| Car Concept (`car.wasm`) | Khronos glTF Sample Assets | CC BY 4.0 | Eric Chadwick |
| 3D SUV Car (`ego.wasm`, xe mình ca 04 từ bản 1.4) | [Sketchfab](https://sketchfab.com/3d-models/dbde4520ae074db2985de722c494c3de), qua Objaverse | CC BY 4.0 | Asuking. Đã sửa: gộp và hàn các mảnh vỏ, sửa pháp tuyến, rút gọn lưới, đặt lại vật liệu, thay vành (`pipeline/17_ego_car.py`) |
| City Compact '95 - Low poly model (`veh/hatch.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/122a22d210234596ad23623588d0d166), qua Objaverse | CC BY 4.0 | DanielZhabotinsky |
| Generic Town Bus (`veh/bus.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/14fe03d792914d51b6c6250b393c44fd), qua Objaverse | CC BY 4.0 | own.guest |
| Generic SUV - Low poly model (`veh/suv.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/2866efdfa943484391ef8313768e074d), qua Objaverse | CC BY 4.0 | DanielZhabotinsky |
| Light Commercial Truck '07- Low poly model (`veh/boxtruck.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/3be03b6a43aa41898c9ca806b8787052), qua Objaverse | CC BY 4.0 | DanielZhabotinsky |
| Hilux-like pick-up truck (`veh/pickup.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/501c2fa5bd1a4ecd822365fa7daa8019), qua Objaverse | CC BY 4.0 | matisosanimation |
| 2015 Hyundai Tucson (`veh/suv2.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/7674a3bd168a451daf73fc0a33d39589), qua Objaverse | CC BY 4.0 | razor24 |
| Generic sedan 2010 - Low poly model (`veh/sedan.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/7fd6e15785fa4aa9bfd6e31eb7c97ba6), qua Objaverse | CC BY 4.0 | DanielZhabotinsky |
| Mazda 3 Sedan  (.fbx) (`veh/sedan2.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/87208c2766804afea1466d9253d8a2f3), qua Objaverse | CC BY 4.0 | Bandit.545 |
| 2019 Ford Ranger Raptor CIVIL (Cities Skylines) (`veh/pickup2.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/c2d4113e6acd401cb1999f81bb318325), qua Objaverse | CC BY 4.0 | TSB3DMODELS |
| Light Box Truck - Low poly model (`veh/boxtruck2.wasm`, ca 03) | [Sketchfab](https://sketchfab.com/3d-models/cbc508a5ad424d79b2f2c8a3de7e1cd3), qua Objaverse | CC BY 4.0 | DanielZhabotinsky |
| ez-tree (mã sinh cây trong `index.html`) | | MIT | Daniel Greenheck |
| Dữ liệu OpenStreetMap (`work/osm/route.json`, `align.json` neo theo tuyến) | | ODbL 1.0 | Ghi "© những người đóng góp OpenStreetMap" |

## Dùng trong dây chuyền (chạy trên máy dựng, không phát lại)

| Thành phần | Giấy phép | Dùng ở bước |
|---|---|---|
| pycolmap / COLMAP | BSD-3 | 03 SfM |
| Brush | Apache-2.0 | 11 huấn luyện splat |
| OpenCV, NumPy, SciPy, Pillow | Apache-2.0 / BSD | khắp nơi |
| PyTorch, torchvision | BSD-3 | 14 nhận dạng, đo LPIPS |
| Hugging Face transformers | Apache-2.0 | 14 nhận dạng |
| RT-DETRv2 `PekingU/rtdetr_v2_r50vd` (trọng số) | Apache-2.0 | 14 nhận dạng xe |
| lpips (lớp tuyến tính v0.1) | BSD-2 | đo LPIPS |
| VGG16 ImageNet `timm/vgg16.tv_in1k` (trọng số torchvision) | BSD-3 | thân mạng của LPIPS |
| Playwright + Chromium | Apache-2.0 / BSD | đo, kiểm thử, nén spz |

## Đã thay để tránh ràng buộc

| Trước | Giấy phép | Thay bằng | Vì sao |
|---|---|---|---|
| Ultralytics YOLO11m-seg + ByteTrack (bước 02, 14) | AGPL-3.0 | RT-DETRv2 + bộ bám vết tự viết (bước 14); bước 02 giữ đường YOLO tuỳ chọn, không còn trong `requirements.txt` | AGPL buộc mở toàn bộ mã của dịch vụ dùng nó. Bộ mặt nạ của bộ dữ liệu POC hiện tại vẫn sinh bằng YOLO11; lần dựng lại kế tiếp nên sinh lại bằng đường không AGPL |

## Đã cân nhắc nhưng không dùng mã

| Nguồn | Giấy phép | Cách dùng |
|---|---|---|
| niconielsen32/open-reality-view | PolyForm Noncommercial 1.0 | Chỉ học ý tưởng (đánh giá giữ khung, chỉ số chập chờn có sàn, cân phơi sáng, lọc splat cô lập, mặt đường chọn khung sắc nhất). Không chép dòng mã nào. Mọi mã tương ứng ở đây viết lại từ đầu |
| NVIDIA Difix3D+ | chỉ cho nghiên cứu | Không dùng |
| MapAnything | bản `facebook/map-anything-apache` là Apache-2.0; bản mặc định CC BY-NC | Nếu dùng, chỉ dùng bản Apache |

## Dữ liệu đầu vào

Video ca 02 là bản ghi màn hình một video YouTube của người khác, chỉ dùng cho nghiên cứu nội bộ. Video không có trong kho (`.gitignore` chặn `viewer/real.mp4` và `input/`). Các tờ khung hình thu nhỏ `viewer/src_*.jpg` có trong kho để so sánh; nếu công bố rộng, cần xin phép người quay hoặc thay bằng video tự quay.

## Ca 04

| Thành phần | Nguồn | Giấy phép | Ghi chú |
|---|---|---|---|
| Video đầu vào | @flightmediic trên X, bản ghi màn hình Tesla FSD v14.3 Lite | của người đăng | chỉ dùng nghiên cứu, không có trong kho |
| Tesseract OCR | tesseract-ocr | Apache-2.0 | đọc chữ số tốc độ (`04s_speed_ocr.py`) |
| Ảnh biển chỉ dẫn, biển quảng cáo, dải chân trời (`viewer/obj/`, `viewer/horizon.png`) | nướng từ khung của video đầu vào (bước 08, 10c) | như video đầu vào | sản phẩm phái sinh như ảnh mặt đường và splat; hai biển quảng cáo mang nội dung quảng cáo của bên thứ ba, chỉ để tái hiện cảnh |
| Difix3D+ (`nvidia/difix`) | NVIDIA | NVIDIA License, chỉ nghiên cứu phi thương mại | dự kiến cho bản 2; đã tải trọng số, chưa chạy; không đưa mã hay trọng số vào kho |
