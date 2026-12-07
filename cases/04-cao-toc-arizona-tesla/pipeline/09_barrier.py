"""Dải phân cách bê tông giữa: hình học + chất liệu nướng từ video.
Hình học: chân mặt đứng phía đường mình đo trên đám mây điểm (road4.py → road.json 'lo'), cao 'barrier_h' (đo), mặt cắt chữ F chuẩn (chân xiên, thân gần đứng, mặt trên 0,24 m).
Chất liệu: mỗi điểm trên mặt phía đường (dọc tuyến mỗi 4 cm, theo chiều cao mỗi 1,5 cm) lấy màu từ 6 khung hình đứng ở 6 khoảng cách khác nhau rồi lấy trung vị:
vết ố, khe co giãn, vệt nước mưa là thật và nhất quán giữa các khung; xe chạy qua và phản chiếu kính thì không (đã che bằng mặt nạ). Ra viewer/barrier_k.jpg + viewer/barrier.json."""
from camlib import project; import json, os, numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
A = json.load(open('viewer/align.json')); C = A['cam']; F = A['frames']; J = json.load(open('viewer/road.json')); CAMH = A.get('cam_h', 1.45)
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F]); RT = np.cross(FW, UP)
T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1); gy = gaussian_filter1d(np.interp(u, c, P[:, 1]) - CAMH, 24)
st = np.array(J['st']); LO = np.array(J['lo']); H = float((json.load(open('case.json')) if os.path.exists('case.json') else {}).get('barrier_h', 1.3))   # chiều cao chọn sao cho đỉnh khối chiếu trùng mép trên dải bê tông trong 4 khung kiểm (60, 150, 250, 350); đám mây điểm thưa ở mép trên nên đo thấp hơn
PROF = [(0.0, 0.0), (-0.06, 0.075), (-0.20, 0.25), (-0.30, H)]          # (lệch ngang so với chân, cao) mặt phía đường mình
def lat_of(h): xs = [p[0] for p in PROF]; hs = [p[1] for p in PROF]; return np.interp(h, hs, xs)
RA, RH = 0.04, 0.015; arcs = np.arange(0, c[-1], RA); hs = np.arange(0, H, RH) + RH / 2; na, nh = len(arcs), len(hs)
ax = np.interp(arcs, u, Tp[:, 0]); az = np.interp(arcs, u, Tp[:, 1]); anx = np.interp(arcs, u, nr[:, 0]); anz = np.interp(arcs, u, nr[:, 1]); agy = np.interp(arcs, u, gy); alo = np.interp(arcs, st, LO)
imgs = {}
IMG = os.environ.get('IMG', 'work/dataset_eq/images/' if os.path.isdir('work/dataset_eq/images') else 'work/dataset/images/')
HO = int(os.environ.get('HOLDOUT', 0)); USE_DIST = os.environ.get('DIST', '1') != '0'   # áp méo ống kính khi lấy màu (camlib)
def avoid(fi): return np.where(fi % HO == 0, np.maximum(fi - 1, 0), fi) if HO else fi   # thay khung giữ lại bằng khung ngay trước (lùi 5 m: điểm cần lấy màu vẫn còn trong khung nhìn)
def load(i):
    if i not in imgs:
        if len(imgs) > 40: imgs.pop(next(iter(imgs)))
        n = F[i]['name']; imgs[i] = (cv2.imread(IMG + n).astype(np.float32), cv2.erode(cv2.imread('work/dataset/masks/' + n[:-4] + '.png', 0), np.ones((7, 7), np.uint8)))
    return imgs[i]
DOFF = [5, 8, 11, 15, 20, 26]; out = np.zeros((nh, na, 3), np.uint8); CH = 4000; good = 0
for a0 in range(0, na, CH):
    a1 = min(na, a0 + CH); w = a1 - a0; L = alo[a0:a1][None] + lat_of(hs)[:, None]
    X = ax[a0:a1][None] + anx[a0:a1][None] * L; Z = az[a0:a1][None] + anz[a0:a1][None] * L; Y = agy[a0:a1][None] + hs[:, None]
    samp = np.zeros((len(DOFF), nh, w, 3), np.float32); val = np.zeros((len(DOFF), nh, w), bool)
    for k, D in enumerate(DOFF):
        fi = avoid(np.clip(np.searchsorted(c, arcs[a0:a1] - D), 0, len(F) - 1))
        for i in np.unique(fi):
            m = np.broadcast_to(fi[None] == i, X.shape); im, mk = load(int(i)); W3 = np.stack([X[m], Y[m], Z[m]], -1) - P[i]; z = W3 @ FW[i]; ok = z > 1.5; zz = np.maximum(z, 0.1)
            px, py, _ = project(C, W3, FW[i], RT[i], UP[i], USE_DIST); ok &= (px > 2) & (px < C['w'] - 3) & (py > 2) & (py < C['h'] - 3)
            x0 = np.clip(px, 0, C['w'] - 2).astype(int); y0 = np.clip(py, 0, C['h'] - 2).astype(int); fx_ = (np.clip(px, 0, C['w'] - 2) - x0)[:, None]; fy_ = (np.clip(py, 0, C['h'] - 2) - y0)[:, None]
            col = im[y0, x0] * (1 - fx_) * (1 - fy_) + im[y0, x0 + 1] * fx_ * (1 - fy_) + im[y0 + 1, x0] * (1 - fx_) * fy_ + im[y0 + 1, x0 + 1] * fx_ * fy_; ok &= mk[y0, x0] > 127
            sk = samp[k]; sk[m] = col; vk = val[k]; vk[m] = ok
    S = np.where(val[..., None], samp, np.nan)
    with np.errstate(all='ignore'):
        import warnings; warnings.simplefilter('ignore'); med = np.nanmedian(S, 0)
    cnt = val.sum(0); good += int((cnt >= 3).sum())
    fb = np.nanmedian(med.reshape(-1, 3), 0); med = np.where(np.isnan(med), fb, med); out[:, a0:a1] = np.clip(med, 0, 255).astype(np.uint8)
    print(a0, 'đủ ≥3 mẫu', round(float((cnt >= 3).mean()), 2), flush=True)
NT = int(np.ceil(na / 12500)); tw = int(np.ceil(na / NT))
for k in range(NT): cv2.imwrite(f'viewer/barrier_{k}.jpg', out[::-1, k * tw:(k + 1) * tw], [cv2.IMWRITE_JPEG_QUALITY, 88])
topc = np.median(out[-3:].reshape(-1, 3), 0)[::-1].round().tolist()
json.dump(dict(res_a=RA, len=float(arcs[-1] + RA), tiles=NT, tile_m=tw * RA, h=H, prof=PROF, top_rgb=topc), open('viewer/barrier.json', 'w'))
cv2.imwrite('work/seg/barrier_chk.jpg', cv2.resize(out[::-1, 10000:16000], (3000, 60)))
print('tỉ lệ điểm đủ mẫu', round(good / (na * nh), 2), '| tờ', NT, '| màu mặt trên', topc)
