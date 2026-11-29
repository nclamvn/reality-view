"""Lọc cảnh splat trước khi đưa lên trang (toạ độ mét theo align.json):
1) bỏ splat gần như trong suốt; 2) bỏ "gai": splat rất dài và dẹt nằm gần đường; 3) bỏ mọi thứ nằm trong khối không gian mà xe quay phim đã đi xuyên qua
(chắc chắn là khoảng trống); 4) bỏ splat nằm dưới mặt đường quá sâu. Dùng: python3 filt.py vào.ply ra.ply"""
import sys, os, json, numpy as np
from scipy.spatial import cKDTree
src, dst = sys.argv[1:3]; A = json.load(open('web/align.json')); M = np.array(A['M']); S = A['scale']
raw = open(src, 'rb').read(); he = raw.index(b'end_header\n') + 11; head = raw[:he].decode()
props = [l.split()[2] for l in head.splitlines() if l.startswith('property')]; n = int([l for l in head.splitlines() if l.startswith('element vertex')][0].split()[2])
assert all(l.split()[1] == 'float' for l in head.splitlines() if l.startswith('property')), 'chỉ đọc ply toàn float'
D = np.frombuffer(raw, np.float32, n * len(props), he).reshape(n, len(props)); ix = {p: i for i, p in enumerate(props)}
P = D[:, [ix['x'], ix['y'], ix['z']]] @ M[:3, :3].T + M[:3, 3]
sc = np.exp(D[:, [ix['scale_0'], ix['scale_1'], ix['scale_2']]]) * S; op = 1 / (1 + np.exp(-D[:, ix['opacity']])); smax = sc.max(1); smid = np.median(sc, 1)
# đường đi của camera: nội suy dày 0,25 m
T = np.array([f['p'] for f in A['frames']]); seg = np.linalg.norm(np.diff(T, axis=0), axis=1); cum = np.r_[0, np.cumsum(seg)]; u = np.arange(0, cum[-1], 0.25)
Tp = np.stack([np.interp(u, cum, T[:, k]) for k in range(3)], 1); d, _ = cKDTree(Tp[:, [0, 2]]).query(P[:, [0, 2]]); y = P[:, 1]
k1 = op < 0.03
k2 = (smax > 1.0 + 0.25 * d) & (smax / np.maximum(smid, 1e-4) > 6) & (d < 40)
k3 = (d < 1.15) & (y > 0.3) & (y < 2.1)
k4 = (y < -1.5) | (d > 120)
k5 = (smax > 4 + 0.5 * d)            # khối mờ khổng lồ gần đường
# bỏ splat nằm sau dải tường dựng bù (nếu có walls.json và WALL=1): phần đó do tường thay
k6 = np.zeros(n, bool)
if os.environ.get('WALL') == '1' and os.path.exists('web/walls.json'):
    WJ = json.load(open('web/walls.json')); tg = np.gradient(Tp[:, [0, 2]], axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9; nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
    _, ii = cKDTree(Tp[:, [0, 2]]).query(P[:, [0, 2]]); lat = ((P[:, [0, 2]] - Tp[ii][:, [0, 2]]) * nr[ii]).sum(1); st = np.array(WJ['st']); a = u[ii]
    oR = np.interp(a, st, WJ['R']['off']); oL = np.interp(a, st, WJ['L']['off']); k6 = (lat > oR - float(os.environ.get('WIN', 0.3))) | (-lat > oL - float(os.environ.get('WIN', 0.3)))
    # giữ tán cây: splat màu lá (xanh lục trội) và mọi thứ cao trên 9 m không bị cắt theo mặt tường, để cây không xơ xác
    C0 = 0.2820948; rr, gg, bb = (D[:, ix['f_dc_0']] * C0 + 0.5, D[:, ix['f_dc_1']] * C0 + 0.5, D[:, ix['f_dc_2']] * C0 + 0.5); green = (gg > rr * 1.04) & (gg > bb * 1.04); k6 &= ~(green | (y > 9.0))
# mặt đường do lưới three.js đảm nhiệm (ROAD=1): bỏ mọi splat thấp hơn 2,3 m nằm trên vùng mặt đường trống; bóng ma xe và người đi qua nằm cả ở đây
k7 = np.zeros(n, bool)
if os.environ.get('ROAD') == '1':
    RJ = json.load(open('web/road.json')); KM = np.load('seg/road_kill.npy'); GY = np.load('seg/road_gy.npy'); tg2 = np.gradient(Tp[:, [0, 2]], axis=0); tg2 /= np.linalg.norm(tg2, axis=1, keepdims=True) + 1e-9; nr2 = np.stack([-tg2[:, 1], tg2[:, 0]], 1)
    _, i2 = cKDTree(Tp[:, [0, 2]]).query(P[:, [0, 2]]); lat2 = ((P[:, [0, 2]] - Tp[i2][:, [0, 2]]) * nr2[i2]).sum(1); a2 = u[i2]; g2 = np.interp(a2, GY[0], GY[1])
    ri = ((lat2 - RJ['l0']) / RJ['res']).astype(int); ci = (a2 / RJ['res']).astype(int); ok = (ri >= 0) & (ri < KM.shape[0]) & (ci >= 0) & (ci < KM.shape[1]) & (d < 9)
    k7[ok] = KM[ri[ok], ci[ok]] & (y[ok] < g2[ok] + 2.3)
    # mở rộng ra 0,9 m ngoài mép lòng đường: giữ mặt đất, bỏ mọi thứ nhô lên 0,15–2,2 m (bóng ma xe và người đi sát lề)
    st_, lo_, hi_ = np.load('seg/road_band.npy'); EX = float(os.environ.get('EDGE', 0)); k7 |= (EX > 0) & (lat2 > np.interp(a2, st_, lo_) - EX) & (lat2 < np.interp(a2, st_, hi_) + EX) & (y > g2 + 0.15) & (y < g2 + 2.2) & (d < 12)
k8 = np.zeros(n, bool)
if os.environ.get('PEOPLE') == '1':
    import pickle; det = pickle.load(open('seg/det.pkl', 'rb')); Cc = A['cam']; Fr = A['frames']; Pc = np.array([q['p'] for q in Fr]); Fw = np.array([q['fwd'] for q in Fr]); Up = np.array([q['up'] for q in Fr]); Rt = np.cross(Fw, Up); cells = {}
    for i, q in enumerate(Fr):
        for dd in det.get(q['name'], []):
            if dd['c'] not in (0, 1, 3) or dd['s'] < 0.35: continue
            x0, y0, x1, y1 = dd['b']; dv = Fw[i] + Rt[i] * ((x0 + x1) / 2 - Cc['cx']) / Cc['fx'] - Up[i] * (y1 - Cc['cy']) / Cc['fy']
            if dv[1] > -1e-3 or y1 > Cc['h'] - 4: continue
            t = -1.3 / dv[1]; g = Pc[i] + t * dv                                      # mặt đất tại chỗ: thấp hơn camera 1,3 m
            if 3 < t * (dv @ Fw[i]) < 14: cells.setdefault((int(np.floor(g[0] / 0.6)), int(np.floor(g[2] / 0.6)), dd['c'] == 0), set()).add(i)
    st = np.array([(cx + 0.5, cz + 0.5) for (cx, cz, per), fr in cells.items() if (len(fr) >= 2 if per else 2 <= len(fr) <= 6)]) * 0.6   # người: mọi chỗ thấy từ 2 khung; xe hai bánh: chỉ chỗ thấy 2–6 khung (xe đỗ thật được thấy lâu hơn nên giữ)
    if len(st):
        GY = np.load('seg/road_gy.npy'); dd2, _ = cKDTree(st).query(P[:, [0, 2]]); _, i3 = cKDTree(Tp[:, [0, 2]]).query(P[:, [0, 2]]); g3 = np.interp(u[i3], GY[0], GY[1]); k8 = (dd2 < 0.75) & (y > g3 + 0.12) & (y < g3 + 2.0)
    print('chỗ có người đứng yên:', len(st), 'ô')
# bóng ma theo từng lần nhận dạng: với mỗi người (và xe hai bánh đang chạy) trong mỗi khung hình, splat nào chiếu vào đúng hộp của vật đó và ở đúng độ sâu của nó
# (sai khác dưới 1 m so với độ sâu chân vật) thì nhận một phiếu; đủ 2 phiếu từ 2 khung khác nhau là bị loại. Tường phía sau không bị ảnh hưởng vì khác độ sâu.
k9 = np.zeros(n, bool)
if os.environ.get('GHOST') == '1':
    import pickle, cv2; det = pickle.load(open('seg/det.pkl', 'rb')); Cc = A['cam']; Fr = A['frames']; Pc = np.array([q['p'] for q in Fr]); Fw = np.array([q['fwd'] for q in Fr]); Up = np.array([q['up'] for q in Fr]); Rt = np.cross(Fw, Up)
    GY = np.load('seg/road_gy.npy'); _, i4 = cKDTree(Tp[:, [0, 2]]).query(P[:, [0, 2]]); g4 = np.interp(u[i4], GY[0], GY[1]); cand = np.where((y > g4 + 0.1) & (y < g4 + 2.1) & (d < 11) & ~(k1 | k7 | k8))[0]; Pcand = P[cand]; votes = np.zeros(len(cand), np.int16)
    for i, q in enumerate(Fr):
        DT = [dd for dd in det.get(q['name'], []) if dd['c'] in (0, 1, 3) and dd['s'] >= 0.25]
        if not DT: continue
        mk = cv2.imread('dataset/masks/' + q['name'][:-4] + '.png', 0); W3 = Pcand - Pc[i]; z = W3 @ Fw[i]; near = (z > 2.0) & (z < 16); ix_ = np.where(near)[0]
        if not len(ix_): continue
        zz = z[ix_]; px = Cc['fx'] * (W3[ix_] @ Rt[i]) / zz + Cc['cx']; py = -Cc['fy'] * (W3[ix_] @ Up[i]) / zz + Cc['cy']; hit = np.zeros(len(ix_), bool)
        for dd in DT:
            x0, y0, x1, y1 = dd['b']
            if dd['c'] != 0 and mk[int(min(max((y0 + y1) / 2, 0), Cc['h'] - 1)), int(min(max((x0 + x1) / 2, 0), Cc['w'] - 1))] > 127: continue      # xe hai bánh đứng yên (đỗ thật): giữ
            dv = Fw[i] + Rt[i] * ((x0 + x1) / 2 - Cc['cx']) / Cc['fx'] - Up[i] * (y1 - Cc['cy']) / Cc['fy']
            if dv[1] > -1e-3 or y1 > Cc['h'] - 4: continue
            zp = (-1.3 / dv[1]) * (dv @ Fw[i])
            if not 2.5 < zp < 15: continue
            hit |= (px > x0) & (px < x1) & (py > y0) & (py < y1) & (np.abs(zz - zp) < 1.6)
        votes[ix_[hit]] += 1
    k9[cand[votes >= 2]] = True
    # splat "không ai giám sát": phần lớn các khung hình nhìn thấy nó thì nó lại rơi vào vùng bị che lúc huấn luyện (vật đang chuyển động) → hình dạng của nó không dựa trên dữ liệu nào, là bóng ma
    c2 = np.where((y > g4 + 0.1) & (y < g4 + 3.0) & (d < 14) & ~(k1 | k7 | k8 | k9))[0]; P2 = P[c2]; nv = np.zeros(len(c2), np.int16); nm = np.zeros(len(c2), np.int16)
    for i, q in enumerate(Fr):
        mk = cv2.dilate(255 - cv2.imread('dataset/masks/' + q['name'][:-4] + '.png', 0), np.ones((7, 7), np.uint8)); W3 = P2 - Pc[i]; z = W3 @ Fw[i]; ix_ = np.where((z > 2.0) & (z < 18))[0]
        if not len(ix_): continue
        zz = z[ix_]; px = Cc['fx'] * (W3[ix_] @ Rt[i]) / zz + Cc['cx']; py = -Cc['fy'] * (W3[ix_] @ Up[i]) / zz + Cc['cy']; ok = (px > 1) & (px < Cc['w'] - 2) & (py > 1) & (py < Cc['h'] - 2); ix_ = ix_[ok]
        nv[ix_] += 1; nm[ix_] += mk[py[ok].astype(int), px[ok].astype(int)] > 127
    un = (nm >= 2) & (nm >= float(os.environ.get('UNSUP', 0.35)) * np.maximum(nv, 1)); k9[c2[un]] = True; print('không được giám sát:', int(un.sum()), '/', len(c2))
kill = k1 | k2 | k3 | k4 | k5 | k6 | k7 | k8 | k9
if os.environ.get('LIGHT') == '1': kill = k1 | k3 | k4 | k9   # bản giữ tối đa độ giống video: chỉ bỏ splat vô hình, thứ nằm trong đường xe đã đi qua, thứ quá xa, và bóng ma
print(f'{n} splat; trong suốt {k1.sum()}, gai {k2.sum()}, trong lòng đường xe đã đi qua {k3.sum()}, dưới đất hoặc quá xa {k4.sum()}, khối mờ lớn {k5.sum()}, sau tường {k6.sum()}, trên mặt đường {k7.sum()}, vệt người đứng {k8.sum()}, bóng ma theo nhận dạng {k9.sum()}; giữ {n - kill.sum()}')
# hãm độ dẹt: video chỉ tiến thẳng nên nhiều splat bị kéo dài dọc tia nhìn; ép trục dài nhất không quá R lần trục giữa (R lấy từ biến môi trường)
import os
R = float(os.environ.get('ANISO', 0))
if R > 0:
    D = D.copy(); cols = [ix['scale_0'], ix['scale_1'], ix['scale_2']]; ls = D[:, cols]; mid = np.median(ls, 1, keepdims=True); cap = mid + np.log(R); near = (d < 60)[:, None]
    n_c = int(((ls > cap) & near).any(1).sum()); D[:, cols] = np.where(near, np.minimum(ls, cap), ls); print('ép độ dẹt', n_c, 'splat về tỉ lệ', R)
h2 = head.replace(f'element vertex {n}', f'element vertex {n - kill.sum()}'); open(dst, 'wb').write(h2.encode() + D[~kill].tobytes())
