"""Ghép hai lượt huấn luyện splat của ca 04 theo quãng đường, rồi lọc. Ra: tệp splat đã lọc cho bước 13.

Vì sao phải ghép: Brush 0.3 huấn luyện kiểu MCMC, splat "chết" (độ đục thấp) được dời tới chỗ đang cần, và cảnh bị xén theo một khối hộp tính lại từ chính
phân bố splat sau mỗi lần tinh chỉnh. Với tuyến dài, thẳng, hộp tự co về nơi nhiều splat:
  lượt A (điểm khởi tạo: SfM + mặt đường)            giữ mét 32–488 của tuyến, nền xa bị kéo về gần thành vệt nhoè, khung cuối tuyến đen;
  lượt B (thêm vòm xa 200 nghìn điểm, bán kính 1 km)  giữ nửa sau tuyến và nền xa ở đúng chỗ (núi, cột điện, biển quảng cáo), mất đoạn đầu.
Cách ghép:
  gần tuyến (≤ DN mét):  lượt A cho quãng < S1, lượt B cho quãng ≥ S1; qua bước 12 với đủ các luật lọc chặt;
  xa tuyến (> DN mét):   chỉ lấy lượt B (nền xa), lọc riêng: bỏ splat mờ (độ đục < 0,2), sáng như trời (trời vẽ theo số đo), gai, đốm quá lớn, nằm dưới mặt đất.
Dùng: python3 pipeline/12a_merge_runs.py A.ply B.ply ra.ply   (case.json splat_merge: {"s_split": mét, "near_m": DN})"""
import sys, os, json, subprocess, numpy as np
from scipy.spatial import cKDTree
a_ply, b_ply, dst = sys.argv[1:4]; A = json.load(open('viewer/align.json')); M = np.array(A['M']); S = A['scale']; CAMH = A.get('cam_h', 1.45); TS = A.get('train_scale', 1); CFG = json.load(open('case.json'))
MG = CFG.get('splat_merge', {}); S1 = MG.get('s_split', 300.0); DN = MG.get('near_m', CFG.get('splat_max_d', 28)); SK = CFG.get('splat_sky', [3.0, 0.5, 0.14])
T = np.array([f['p'] for f in A['frames']]); cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T[:, [0, 2]], axis=0), axis=1))]; tr = cKDTree(T[:, [0, 2]])
def load(f):
    raw = open(f, 'rb').read(); he = raw.index(b'end_header\n') + 11; head = raw[:he].decode(); props = [l.split()[2] for l in head.splitlines() if l.startswith('property')]; n = int([l for l in head.splitlines() if l.startswith('element vertex')][0].split()[2])
    D = np.frombuffer(raw, np.float32, n * len(props), he).reshape(n, len(props)); ix = {p: i for i, p in enumerate(props)}; P = D[:, [ix['x'], ix['y'], ix['z']]] * TS @ M[:3, :3].T + M[:3, 3]; d, ii = tr.query(P[:, [0, 2]])
    return head, n, D, ix, d, cum[ii], P[:, 1] - (T[ii, 1] - CAMH)
def save(f, head, n, D): open(f, 'wb').write(head.replace(f'element vertex {n}', f'element vertex {len(D)}').encode() + np.ascontiguousarray(D).tobytes())
hA, nA, DA, ixA, dA, sA, yA = load(a_ply); hB, nB, DB, ix, dB, sB, yB = load(b_ply); assert list(ixA) == list(ix), 'hai tệp phải cùng bố cục thuộc tính'
near = np.vstack([DA[(sA < S1) & (dA <= DN)], DB[(sB >= S1) & (dB <= DN)]]); tmp = dst + '.near.ply'; save(tmp, hA, nA, near)
subprocess.run([sys.executable, 'pipeline/12_filter_splats.py', tmp, tmp + '.f.ply'], check=True); _, nN, DN_, *_ = load(tmp + '.f.ply')
far = dB > DN; op = 1 / (1 + np.exp(-DB[:, ix['opacity']])); sc = np.exp(DB[:, [ix['scale_0'], ix['scale_1'], ix['scale_2']]]) * S * TS; smax = sc.max(1); smid = np.median(sc, 1)
C0 = 0.2820948; rgb = DB[:, [ix['f_dc_0'], ix['f_dc_1'], ix['f_dc_2']]] * C0 + 0.5; lum = rgb @ [0.3, 0.59, 0.11]; sat = rgb.max(1) - rgb.min(1)
FO, FB = MG.get('far_min_op', 0.2), MG.get('far_big', [1.5, 0.03])   # nền xa chỉ giữ splat đủ đặc và không quá lớn: đốm mờ, to là sương màu lơ lửng
kT = op < FO; kS = (yB > SK[0]) & (((lum > SK[1]) & (sat < MG.get('far_sky_sat', 0.25))) | ((lum > 0.42) & (smax > 0.5 + 0.012 * dB))); kN = (smax / np.maximum(smid, 1e-4) > MG.get('far_needle', 6)) & (smax > 0.5 + 0.01 * dB); FH = MG.get('far_max_h', [6, 0.12]); kU = (yB < -6) | (yB > FH[0] + FH[1] * dB); kB = smax > FB[0] + FB[1] * dB
# kS: sáng như trời, hoặc sáng mà to (quầng màu trên nền trời)
keep = far & ~(kT | kS | kN | kU | kB)
# không được giám sát: phần lớn khung nhìn thấy splat thì nó rơi vào vùng bị che (xe đang chạy, lớp phủ màn hình) → vệt tối lơ lửng ở chân trời. Cùng phép thử với bước 12, áp cho nền xa
import cv2
Cc = A['cam']; Fr = A['frames']; Pc = np.array([q['p'] for q in Fr]); Fw = np.array([q['fwd'] for q in Fr]); Up = np.array([q['up'] for q in Fr]); Rt = np.cross(Fw, Up); ci = np.where(keep)[0]
PB = DB[ci][:, [ix['x'], ix['y'], ix['z']]] * TS @ M[:3, :3].T + M[:3, 3]; nv = np.zeros(len(ci), np.int32); nm = np.zeros(len(ci), np.int32); HO = int(os.environ.get('HOLDOUT', 0))
for i, q in enumerate(Fr):
    if HO and i % HO == 0: continue
    mk = cv2.dilate(255 - cv2.imread('work/dataset/masks/' + q['name'][:-4] + '.png', 0), np.ones((7, 7), np.uint8)); W3 = PB - Pc[i]; z = W3 @ Fw[i]; j = np.where(z > 5.0)[0]
    if not len(j): continue
    px = Cc['fx'] * (W3[j] @ Rt[i]) / z[j] + Cc['cx']; py = -Cc['fy'] * (W3[j] @ Up[i]) / z[j] + Cc['cy']; ok = (px > 1) & (px < Cc['w'] - 2) & (py > 1) & (py < Cc['h'] - 2); j = j[ok]; nv[j] += 1; nm[j] += mk[py[ok].astype(int), px[ok].astype(int)] > 127
print('  tỉ lệ khung bị che, phân vị 10/25/50/75/90:', np.percentile(nm / np.maximum(nv, 1), [10, 25, 50, 75, 90]).round(2), '| số khung thấy tv', int(np.median(nv)))
un = (nv < 4) | (nm >= MG.get('far_unsup', 0.5) * np.maximum(nv, 1)); keep[ci[un]] = False; print(f'nền xa không được giám sát hoặc gần như không khung nào thấy: bỏ {un.sum()}')
print(f'nền xa (lượt B, > {DN} m): {far.sum()} splat; bỏ mờ {(far & kT).sum()}, sáng như trời {(far & kS).sum()}, gai {(far & kN).sum()}, dưới đất hoặc quá cao so với khoảng cách {(far & kU).sum()}, đốm quá lớn {(far & kB).sum()} → giữ {keep.sum()}')
FAR = DB[keep].copy(); FAR[:, [i_ for p_, i_ in ix.items() if p_.startswith('f_rest_')]] = 0   # nền xa chỉ giữ màu gốc, bỏ phần màu đổi theo hướng nhìn: các hệ số ấy chỉ được học trong một chùm hướng rất hẹp, nhìn lệch đi thì ra đốm màu sặc sỡ
out = np.vstack([DN_, FAR]); save(dst, hA, nA, out); os.remove(tmp); os.remove(tmp + '.f.ply'); print(f'ghép: gần tuyến {len(DN_)} (A trước mét {S1:.0f}, B sau đó) + nền xa {keep.sum()} = {len(out)} splat → {dst}')
