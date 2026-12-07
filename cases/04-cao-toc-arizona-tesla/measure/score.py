"""Đo độ giống giữa ảnh dựng (camera ảo đặt đúng vị trí camera thật) và khung video gốc. Theo vùng: mặt đường, cây, nhà/vỉa hè, trời. Bỏ qua vùng có xe và người đang chuyển động.
Chỉ số: PSNR (màu từng điểm), SSIM (cấu trúc mịn), SSIM thô (ảnh thu nhỏ 4 lần: bố cục không gian, hình khối lớn), khớp cạnh (hình dáng: đường viền thân cây, mép nhà, mép đường),
LPIPS-VGG (khoảng cách cảm nhận, thấp là tốt; tắt bằng LPIPS=0).
Điểm chỉ khách quan khi khung đo không có trong dữ liệu huấn luyện: xem measure/holdout.md."""
import sys, json, glob, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); USE_LP = os.environ.get('LPIPS', '1') != '0'
if USE_LP: from lpips_vgg import lpips_map
from scipy.spatial import cKDTree
A = json.load(open('viewer/align.json')); C = A['cam']; F = A['frames']; RJ = json.load(open('viewer/road.json')); W, H = 800, 450
st = np.array(RJ['st']); tr = cKDTree(np.c_[RJ['x'], RJ['z']]); NX, NZ, LO, HI, GY = map(np.array, (RJ['nx'], RJ['nz'], RJ['lo'], RJ['hi'], RJ['y']))
def ssim_map(a, b):
    a = a.astype(np.float32); b = b.astype(np.float32); g = lambda x: cv2.GaussianBlur(x, (11, 11), 1.5); ma, mb = g(a), g(b); va = g(a * a) - ma * ma; vb = g(b * b) - mb * mb; vab = g(a * b) - ma * mb
    return ((2 * ma * mb + 6.5) * (2 * vab + 58.5)) / ((ma * ma + mb * mb + 6.5) * (va + vb + 58.5))
def edges(x): g = cv2.GaussianBlur(x, (0, 0), 1.2); return np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
def classes(i, gt):
    f = F[i]; P = np.array(f['p']); fw = np.array(f['fwd']); up = np.array(f['up']); rt = np.cross(fw, up); sx, sy = C['w'] / W, C['h'] / H; u, v = np.meshgrid((np.arange(W) + 0.5) * sx, (np.arange(H) + 0.5) * sy)
    d = fw[None, None] + rt[None, None] * ((u - C['cx']) / C['fx'])[..., None] - up[None, None] * ((v - C['cy']) / C['fy'])[..., None]; road = np.zeros((H, W), bool); dn = d[..., 1] < -0.02
    t = np.where(dn, -A.get('cam_h', 1.45) / np.minimum(d[..., 1], -1e-3), 0); G = P[None, None] + t[..., None] * d; dist, k = tr.query(G[..., [0, 2]].reshape(-1, 2)); k = k.reshape(H, W); lat = (G[..., 0] - np.array(RJ['x'])[k]) * NX[k] + (G[..., 2] - np.array(RJ['z'])[k]) * NZ[k]
    road = dn & (t < 45) & (lat > LO[k]) & (lat < HI[k]); hsv = cv2.cvtColor(gt, cv2.COLOR_BGR2HSV); veg = (hsv[..., 0] > 24) & (hsv[..., 0] < 96) & (hsv[..., 1] > 45) & ~road
    sky = (((hsv[..., 2] > 200) & (hsv[..., 1] < 45)) | ((hsv[..., 0] > 92) & (hsv[..., 0] < 128) & (hsv[..., 2] > 170))) & (v < C['h'] * 0.5) & ~road & ~veg
    return dict(duong=road, cay=veg, troi=sky, nha=~(road | veg | sky))
names = sorted(os.listdir('work/dataset/images')); out = {}
for var in sys.argv[1:]:
    acc = {}
    for f in sorted(glob.glob(f'work/cmp/{var}/*.png')):
        i = int(os.path.basename(f)[:-4]); r = cv2.imread(f); r = cv2.resize(r, (W, H), interpolation=cv2.INTER_AREA) if r.shape[:2] != (H, W) else r; gt = cv2.resize(cv2.imread(os.environ.get('GT', 'work/dataset/images') + '/' + names[i]), (W, H), interpolation=cv2.INTER_AREA)
        ok = cv2.resize(cv2.imread('work/dataset/masks/' + names[i][:-4] + '.png', 0), (W, H), interpolation=cv2.INTER_NEAREST) > 127; cl = classes(i, gt); cl['tat_ca'] = np.ones((H, W), bool)
        gr, gg = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY), cv2.cvtColor(gt, cv2.COLOR_BGR2GRAY); sm = ssim_map(gr, gg); r4, g4 = [cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA) for x in (gr, gg)]; sm4 = cv2.resize(ssim_map(r4, g4), (W, H))
        er, eg = edges(gr.astype(np.float32)), edges(gg.astype(np.float32)); se = ((r.astype(np.float32) - gt.astype(np.float32)) ** 2).mean(2); lp = lpips_map(r, gt) if USE_LP else np.full((H, W), np.nan)
        for k, m in cl.items():
            m = m & ok
            if m.sum() < 800: continue
            a, b = er[m], eg[m]; ec = float(np.corrcoef(a, b)[0, 1]) if a.std() > 1e-3 and b.std() > 1e-3 else 0.0
            acc.setdefault(k, []).append((-10 * np.log10(se[m].mean() / 65025 + 1e-9), sm[m].mean(), sm4[m].mean(), ec, m.mean(), lp[m].mean()))
    out[var] = {k: np.mean(v, 0).round(3).tolist() for k, v in acc.items()}
    print(f'\n== {var} ==   (PSNR dB | SSIM | SSIM thô | khớp cạnh | tỉ lệ diện tích | LPIPS)')
    for k in ('tat_ca', 'duong', 'cay', 'nha', 'troi'):
        if k in out[var]: p, s, s4, e, ar, lq = out[var][k]; print(f'  {k:7s} {p:6.2f}  {s:5.3f}  {s4:5.3f}  {e:5.3f}  {ar:5.2f}  {lq:5.3f}')
old = json.load(open('work/cmp/scores.json')) if os.path.exists('work/cmp/scores.json') else {}; old.update(out)   # gộp với các lần đo trước
json.dump(old, open('work/cmp/scores.json', 'w'), indent=1)
