"""Lọc cảnh splat cao tốc trước khi lên trang (toạ độ mét theo align.json). Độ cao tính TƯƠNG ĐỐI với mặt đường tại chỗ (camera − 1,45 m) vì tuyến lên xuống vài mét.
Bỏ: (1) splat gần như trong suốt; (2) thứ nằm trong khối không gian xe quay phim đã đi xuyên qua; (3) dưới mặt đất sâu hoặc quá xa tuyến;
(4) splat "không ai giám sát": phần lớn khung hình nhìn thấy nó thì nó rơi vào vùng bị che (xe đang chạy, vệt phản chiếu kính) → bóng ma; (5) gai dài dẹt sát đường.
Dùng: python3 filt_hw.py vào.ply ra.ply"""
import sys, os, json, numpy as np, cv2
from scipy.spatial import cKDTree
src, dst = sys.argv[1:3]; A = json.load(open('viewer/align.json')); M = np.array(A['M']); S = A['scale']; CAMH = A.get('cam_h', 1.45)
raw = open(src, 'rb').read(); he = raw.index(b'end_header\n') + 11; head = raw[:he].decode()
props = [l.split()[2] for l in head.splitlines() if l.startswith('property')]; n = int([l for l in head.splitlines() if l.startswith('element vertex')][0].split()[2])
D = np.frombuffer(raw, np.float32, n * len(props), he).reshape(n, len(props)); ix = {p: i for i, p in enumerate(props)}
TS = A.get('train_scale', 1); P = D[:, [ix['x'], ix['y'], ix['z']]] * TS @ M[:3, :3].T + M[:3, 3]
sc = np.exp(D[:, [ix['scale_0'], ix['scale_1'], ix['scale_2']]]) * S * TS; op = 1 / (1 + np.exp(-D[:, ix['opacity']])); smax = sc.max(1); smid = np.median(sc, 1)
T = np.array([f['p'] for f in A['frames']]); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, cum[-1], 0.25)
Tp = np.stack([np.interp(u, cum, T[:, k]) for k in range(3)], 1); d, ii = cKDTree(Tp[:, [0, 2]]).query(P[:, [0, 2]]); y = P[:, 1] - (Tp[ii, 1] - CAMH)
k1 = op < 0.03
k3 = (d < 1.15) & (y > 0.3) & (y < 2.1)
k4 = (y < -3.0) | (d > 220)
k2 = (smax > 1.5 + 0.25 * d) & (smax / np.maximum(smid, 1e-4) > 8) & (d < 30)
k9 = np.zeros(n, bool)
Cc = A['cam']; Fr = A['frames']; Pc = np.array([q['p'] for q in Fr]); Fw = np.array([q['fwd'] for q in Fr]); Up = np.array([q['up'] for q in Fr]); Rt = np.cross(Fw, Up)
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}; UR = CFG.get('unsup_range', [30, 4.0])   # tầm xét splat không được giám sát: cách tuyến dưới UR[0] m, cao dưới UR[1] m (ca 04: xe tải dài che cả một phía hàng chục giây, vệt bóng ma nằm xa và cao hơn)
c2 = np.where((y > -0.5) & (y < UR[1]) & (d < UR[0]) & ~(k1 | k3))[0]; P2 = P[c2]; nv = np.zeros(len(c2), np.int16); nm = np.zeros(len(c2), np.int16)
for i, q in enumerate(Fr):
    mk = cv2.dilate(255 - cv2.imread('work/dataset/masks/' + q['name'][:-4] + '.png', 0), np.ones((7, 7), np.uint8)); W3 = P2 - Pc[i]; z = W3 @ Fw[i]; ix_ = np.where((z > 2.0) & (z < max(40, UR[0] * 1.5)))[0]
    if not len(ix_): continue
    zz = z[ix_]; px = Cc['fx'] * (W3[ix_] @ Rt[i]) / zz + Cc['cx']; py = -Cc['fy'] * (W3[ix_] @ Up[i]) / zz + Cc['cy']; ok = (px > 1) & (px < Cc['w'] - 2) & (py > 1) & (py < Cc['h'] - 2); ix_ = ix_[ok]
    nv[ix_] += 1; nm[ix_] += mk[py[ok].astype(int), px[ok].astype(int)] > 127
un = (nm >= 2) & (nm >= float(os.environ.get('UNSUP', CFG.get('unsup_frac', 0.4))) * np.maximum(nv, 1)); k9[c2[un]] = True
# dải phân cách và mặt đường do lưới three.js đảm nhiệm (khối bê tông dựng theo số đo, dán ảnh nướng từ video; mặt nhựa sắc nét):
# bỏ splat nằm trong khối dải phân cách, splat sát mặt nhựa (mờ, lem), và splat màu cỏ chồm ra trên mặt nhựa từ mép đường
RJ = json.load(open('viewer/road.json')); st_ = np.array(RJ['st']); tg2 = np.gradient(Tp[:, [0, 2]], axis=0); tg2 /= np.linalg.norm(tg2, axis=1, keepdims=True) + 1e-9; nr2 = np.stack([-tg2[:, 1], tg2[:, 0]], 1)
lat2 = ((P[:, [0, 2]] - Tp[ii][:, [0, 2]]) * nr2[ii]).sum(1); a2 = u[ii]; LOb = np.interp(a2, st_, RJ['lo']); HIb = np.interp(a2, st_, RJ['hi'])
C0 = 0.2820948; rr, gg, bb = (D[:, ix['f_dc_0']] * C0 + 0.5, D[:, ix['f_dc_1']] * C0 + 0.5, D[:, ix['f_dc_2']] * C0 + 0.5); greenish = (gg > rr * 1.05) & (gg > bb * 0.95)
kB = (lat2 < LOb + 0.35) & (lat2 > LOb - 1.4) & (y > -0.3) & (y < 1.55) & (d < 60)
kR = (lat2 > LOb + 0.2) & (lat2 < HIb - 0.05) & (y < 0.55) & (d < 60)
kG = (lat2 > LOb) & (lat2 < HIb + 0.3) & (y < 2.5) & greenish & (d < 60)
kE = (lat2 > HIb - 0.3) & (lat2 < HIb + 1.2) & (y < 0.8) & (sc.max(1) > 0.35) & (d < 60)          # vệt lớn ở mép cỏ/nhựa
if (json.load(open('case.json')) if os.path.exists('case.json') else {}).get('road_band_fixed'): kB[:] = False; kG[:] = False; kE[:] = False   # ca 04: không có dải bê tông giữa và mép cỏ; chỉ bỏ splat sát mặt đường trong dải đã trải ảnh ghép
print('dải phân cách', int(kB.sum()), '| sát mặt nhựa', int(kR.sum()), '| cỏ chồm lên nhựa', int(kG.sum()), '| vệt lớn mép đường', int(kE.sum()))
# (9b) mảnh trời: splat sáng, ít bão hoà (màu trời) lơ lửng trên cao. Trời ở xa vô cực, xe chỉ chạy thẳng nên bộ huấn luyện đặt nó ở độ sâu tuỳ ý ngay trên đường;
# nhìn từ camera ảo (lùi sau, cao hơn) thành vệt loang trên nền trời. Trời đã có toàn cảnh riêng (10b) nên bỏ. case.json splat_sky: [cao tối thiểu m, độ sáng tối thiểu, bão hoà tối đa]
kS = np.zeros(n, bool); SK = CFG.get('splat_sky')
if SK: lum_ = 0.3 * rr + 0.59 * gg + 0.11 * bb; sat_ = np.maximum(np.maximum(rr, gg), bb) - np.minimum(np.minimum(rr, gg), bb); kS = (y > SK[0]) & (lum_ > SK[1]) & (sat_ < SK[2]); print('mảnh trời', int(kS.sum()))
BG = CFG.get('splat_big')   # (9c) đốm lớn: cỡ lớn nhất vượt BG[0] + BG[1] × khoảng cách tới tuyến (m). Vật thật quanh đường (cột, biển, hộ lan, bụi cây) dựng từ splat nhỏ; đốm vài mét là nền xa bị kéo về gần
kBig = (smax > BG[0] + BG[1] * d) if BG else np.zeros(n, bool)
ND = CFG.get('splat_needle')   # (9d) gai: dài gấp ND[0] lần cỡ giữa và dài hơn ND[1] m, ở mọi khoảng cách (luật gai cũ chỉ xét trong 30 m)
if ND: kBig |= (smax / np.maximum(smid, 1e-4) > ND[0]) & (smax > ND[1])
MH = CFG.get('splat_max_h')   # (9e) cao hơn MH mét so với mặt đường: camera ống hẹp không bao giờ nhìn cao tới đó ở gần, thứ nằm trên đó là nền xa đặt sai chỗ
if MH: kBig |= y > MH
MD_ = CFG.get('splat_max_d')   # (9f) xa tuyến hơn MD_ mét: ống hẹp chỉ thấy vùng đó từ rất xa, splat ở đó là vệt nhoè. Bỏ, để nền đất và trời vẽ thay
if MD_: kBig |= d > MD_
if BG: print('đốm lớn, gai, quá cao, quá xa tuyến', int(kBig.sum()))
kill = k1 | k2 | k3 | k4 | k9 | kB | kR | kG | kE | kS | kBig
# (10) splat lơ lửng cô lập: trong bán kính r (nới theo khoảng cách tới tuyến, vì splat xa thưa hơn) có ít hơn FLOAT_N splat còn giữ khác, và nằm trên mặt đất.
# Bề mặt thật (tán cây, mặt đường, vách) luôn dày đặc; một splat đứng một mình giữa không trung là bóng ma do sai khớp hoặc vật chuyển động.
FN = int(os.environ.get('FLOAT_N', 0)); kF = np.zeros(n, bool)   # mặc định tắt: với FLOAT_N=4, cây gần mất mảng lớn (PSNR vùng cây trên khung giữ lại 11,8 → 7,4 dB, xem EXPERIMENTS)
if FN > 0:
    keep_ix = np.where(~kill)[0]; tree = cKDTree(P[keep_ix]); r = 0.35 + 0.025 * d[keep_ix]
    cnt = np.array([len(x) for x in tree.query_ball_point(P[keep_ix], r, workers=-1)]) - 1
    kF[keep_ix[(cnt < FN) & (y[keep_ix] > 0.6)]] = True
kill |= kF
# (11) trần số splat (case.json max_splats hoặc MAX_SPLATS): tệp đăng ≤ 15 MB. Bỏ splat đóng góp ít nhất = độ đục × diện tích chiếu (bình phương cỡ trung vị).
# Ca 03: lượt 24000 bước ra 939 nghìn splat (22 MB); lượt 16000 bước có 634 nghìn mà điểm giữ lại gần như ngang (20,54 so với 20,64 dB).
MAXN = int(os.environ.get('MAX_SPLATS', (json.load(open('case.json')) if os.path.exists('case.json') else {}).get('max_splats', 0))); kN = np.zeros(n, bool)
if MAXN and (~kill).sum() > MAXN:
    keep_ix = np.where(~kill)[0]; imp = op[keep_ix] * smid[keep_ix] ** 2; kN[keep_ix[np.argsort(imp)[:len(keep_ix) - MAXN]]] = True; kill |= kN
    print(f'trần {MAXN} splat: bỏ thêm {kN.sum()} splat đóng góp ít nhất')
print(f'{n} splat; trong suốt {k1.sum()}, gai {k2.sum()}, trong đường xe đi qua {k3.sum()}, dưới đất/quá xa {k4.sum()}, không được giám sát {k9.sum()}, lơ lửng cô lập {kF.sum()} → giữ {n - kill.sum()}')
h2 = head.replace(f'element vertex {n}', f'element vertex {n - kill.sum()}'); open(dst, 'wb').write(h2.encode() + D[~kill].tobytes())
if os.environ.get('FLOAT_DIAG'):
    for nm, mk in (('lơ lửng', kF), ('giữ', ~kill)): print(nm, 'd p10/50/90', np.percentile(d[mk], [10, 50, 90]).round(1), 'y', np.percentile(y[mk], [10, 50, 90]).round(1), 'op', np.percentile(op[mk], [10, 50, 90]).round(2), 'smax', np.percentile(smax[mk], [10, 50, 90]).round(2))
