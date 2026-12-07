"""Mặt nạ tĩnh tự động: taplo, nắp ca-pô, logo kênh, chữ đè cố định. Không vẽ tay.

Khi xe chạy, cảnh bên ngoài trôi nên đường nét của cảnh đổi chỗ từng khung; mép taplo và nét chữ logo dính vào khung nên luôn ở đúng chỗ.
Dùng *đường nét* thay cho màu: trời u ám phẳng màu cũng gần như không đổi theo thời gian nhưng không có nét nào, nên không bị bắt nhầm.
  1. Mỗi khung (thu nhỏ 4 lần): bản đồ nét Sobel, nhị phân hoá theo phân vị 85 của chính khung đó.
  2. Độ bền của nét = tỉ lệ khung có nét tại điểm ảnh. Nét bền (> 60%) là vật dính khung.
  3. Taplo: hàng thấp nhất trong nửa dưới mà nét bền phủ quá 25% bề ngang → bỏ từ hàng đó trở xuống (cộng lề).
  4. Logo, chữ đè: cụm nét bền còn lại, nới rộng để phủ cả nền chữ.
Ra pipeline/static_mask.png (1600×900, trắng = dùng, đen = bỏ). Dùng: python3 pipeline/02a_static_mask.py"""
import glob, os, json, numpy as np, cv2
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}

S = 4
W, H = 1600 // S, 900 // S
fs = sorted(glob.glob('work/dataset/images/*.jpg'))[::2]
acc = np.zeros((H, W), np.float32)
for f in fs:
    g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(cv2.imread(f), (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32), (3, 3), 0)
    e = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    acc += e > np.percentile(e, 85)
pers = acc / len(fs)
stat = (pers > 0.6).astype(np.uint8)
mk = np.zeros((H, W), np.uint8)
cov = stat.mean(1); cand = [y for y in range(H // 2, H) if cov[y] > 0.25] if CFG.get('dash_detect', True) else []   # dash_detect=false: video không có taplo (ca 04: màn hình Tesla, chữ đè ở đáy khung dễ bị nhận nhầm là taplo)
dash = min(cand) if cand else None
if dash is not None: mk[max(0, dash - 3):] = 1                                 # taplo / ca-pô và mọi thứ bên dưới
rest = stat.copy(); rest[mk > 0] = 0
if not CFG.get('persist_detect', True): rest[:] = 0   # đường thẳng, chân trời đứng yên trong khung thì nét của cảnh xa cũng 'bền' và bị che nhầm (ca 04): tắt, dùng ô khai tay
n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(rest, np.ones((5, 5), np.uint8)))
for k in range(1, n):
    x, y, w, h, a = st[k]
    if a >= 25: mk[max(0, y - 3):y + h + 3, max(0, x - 3):x + w + 3] = 1   # logo, chữ đè, đồng hồ góc khung
out = cv2.resize(255 - mk * 255, (1600, 900), interpolation=cv2.INTER_NEAREST)
# Chữ đè của giao diện (case.json): ô chữ nhật khai tay cho phần đổi theo thời gian (số tốc độ), và lớp phủ màu thuần đứng yên (vệt đường đi màu lam của Tesla)
for x0, y0, x1, y1 in CFG.get('mask_rects', []): out[y0:y1, x0:x1] = 0
if CFG.get('mask_overlay_blue'):
    accb = np.zeros((900, 1600), np.float32); fb = sorted(glob.glob('work/dataset/images/*.jpg'))[::3]
    for f in fb:
        im = cv2.imread(f).astype(np.int16); accb += ((im[..., 0] > 150) & (im[..., 2] < 110) & (im[..., 0] - im[..., 2] > 90))
    ov = cv2.dilate((accb / len(fb) > 0.5).astype(np.uint8), np.ones((71, 31), np.uint8)); out[ov > 0] = 0; print('lớp phủ lam đứng yên:', round(100 * float(ov.mean()), 1), '% khung')
b = CFG.get('mask_border', [0, 0, 0, 0])   # trái, trên, phải, dưới (điểm ảnh): viền mờ dần của giao diện
if b[0]: out[:, :b[0]] = 0
if b[1]: out[:b[1]] = 0
if b[2]: out[:, -b[2]:] = 0
if b[3]: out[-b[3]:] = 0
cv2.imwrite('pipeline/static_mask.png', out)
print(f'mặt nạ tĩnh: bỏ {100 * (out == 0).mean():.1f}% khung; taplo từ hàng {dash * S if dash is not None else "—"} / 900; {n - 1} cụm nét bền khác')
