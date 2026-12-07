"""Ghép hai lượt huấn luyện splat của ca 04 theo quãng đường, rồi lọc. Ra: tệp splat đã lọc cho bước 13.

Vì sao phải ghép: Brush 0.3 huấn luyện kiểu MCMC, splat "chết" (độ đục thấp) được dời tới chỗ đang cần, và cảnh bị xén theo một khối hộp tính lại từ chính
phân bố splat sau mỗi lần tinh chỉnh. Với tuyến dài, thẳng, hộp tự co về nơi nhiều splat:
  lượt A (điểm khởi tạo: SfM + mặt đường)            giữ mét 32–488 của tuyến, nền xa bị kéo về gần thành vệt nhoè, khung cuối tuyến đen;
  lượt B (thêm vòm xa 200 nghìn điểm, bán kính 1 km)  giữ nửa sau tuyến và nền xa ở đúng chỗ (núi, cột điện, biển quảng cáo), mất đoạn đầu.
Cách ghép:
  gần tuyến (≤ DN mét):  lượt A cho quãng < S1, lượt B cho quãng ≥ S1; qua bước 12 với đủ các luật lọc chặt;
  xa tuyến (> DN mét):   chỉ lấy lượt B (nền xa), lọc nhẹ: bỏ splat gần trong suốt, màu trời (trời vẽ theo số đo), gai, nằm dưới mặt đất.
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
kT = op < 0.05; kS = (yB > SK[0]) & (lum > SK[1]) & (sat < SK[2]); kN = (smax / np.maximum(smid, 1e-4) > 10) & (smax > 0.5 + 0.01 * dB); kU = yB < -6; kB = smax > 4 + 0.08 * dB
keep = far & ~(kT | kS | kN | kU | kB); print(f'nền xa (lượt B, > {DN} m): {far.sum()} splat; bỏ trong suốt {(far & kT).sum()}, màu trời {(far & kS).sum()}, gai {(far & kN).sum()}, dưới đất {(far & kU).sum()}, đốm quá lớn {(far & kB).sum()} → giữ {keep.sum()}')
out = np.vstack([DN_, DB[keep]]); save(dst, hA, nA, out); os.remove(tmp); os.remove(tmp + '.f.ply'); print(f'ghép: gần tuyến {len(DN_)} (A trước mét {S1:.0f}, B sau đó) + nền xa {keep.sum()} = {len(out)} splat → {dst}')
