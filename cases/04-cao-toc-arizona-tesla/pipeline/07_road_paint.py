#!/usr/bin/env python3
"""Bước 07: làm sạch ảnh mặt đường và tách vạch sơn thành dữ liệu vẽ lại.

Ảnh mặt đường (bước 05/06/16) lấy mẫu từ khoảng cách 21 m trở lên bằng ống kính hẹp: mỗi điểm ảnh ở 30 m phủ 0,34 m dọc đường,
nên vạch đứt bị nhoè dọc 1–2 m và nhìn từ camera đuổi theo thì mờ. Bước này:
  1. cân màu từng mét dọc tuyến (khử vạch ngang đổi màu do phơi sáng khung nguồn lệch); khử vệt bóng xe di động ở các ô chỉ định tay (case.json road_clean: [[s0, s1, lat0, lat1], …]) bằng cách nâng độ sáng về mức
     trung vị của vùng quanh đó (61 m × 8 m), giữ nguyên tương phản bên trong ô nên vạch sơn không mất;
  2. dò các vạch sơn (dải sáng hẹp theo bề ngang), nối thành vết lat(s), phân loại liền hay đứt, tìm tâm từng đoạn đứt;
  3. xoá vạch nhoè khỏi ảnh (nội suy ngang qua dải ±0,46 m, làn xa trục ±0,66 m) và ghi viewer/paint.json để trang vẽ lại vạch sắc nét trong shader.
Chạy sau bước 16. Ảnh gốc được giữ ở work/seg/road_raw_<k>.jpg (bản giữ khung: road_raw_ho_<k>.jpg) nên chạy lại bao nhiêu lần cũng cho cùng kết quả.
"""
import json, os, shutil, cv2, numpy as np
from scipy.signal import find_peaks
from scipy.ndimage import uniform_filter1d, percentile_filter

CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
J = json.load(open('viewer/road.json')); RES, L1, NT = J['res'], J['l1'], J['tiles']
RAW = 'work/seg/road_raw' + ('_ho' if os.environ.get('HOLDOUT') else '')      # bản giữ khung (make holdout) có ảnh gốc riêng
for k in range(NT):
    if not J.get('clean') or not os.path.exists(f'{RAW}_{k}.jpg'): shutil.copy(f'viewer/road_{k}.jpg', f'{RAW}_{k}.jpg')
tiles = [cv2.imread(f'{RAW}_{k}.jpg') for k in range(NT)]; tw = [t.shape[1] for t in tiles]; m = np.hstack(tiles).astype(np.float32); nl, na = m.shape[:2]
row = lambda lat: (L1 - lat) / RES - 0.5
lat_of = lambda r: L1 - (np.asarray(r) + 0.5) * RES

# 1. khử vệt bóng xe di động trong các ô chỉ định
small = cv2.resize(m, (na // 30, nl // 4), interpolation=cv2.INTER_AREA).clip(0, 255).astype(np.uint8)
E = cv2.resize(np.dstack([cv2.medianBlur(np.ascontiguousarray(small[..., c]), 51) for c in range(3)]), (na, nl), interpolation=cv2.INTER_CUBIC).astype(np.float32)
S = cv2.blur(m, (75, 21))
w = np.zeros((nl, na), np.float32)
for s0, s1, a, b in CFG.get('road_clean', []): w[int(row(b)):int(row(a)), int(s0 / RES):int(s1 / RES)] = 1
w = cv2.GaussianBlur(w, (0, 0), 12)
m = np.clip(m * (1 + w[..., None] * (np.clip(E / np.maximum(S, 1), 0.8, 1.6) - 1)), 0, 255)

# 1b. cân màu theo từng mét dọc tuyến: chỗ ảnh ghép lấy từ khung có phơi sáng hay cân trắng lệch (ví dụ quanh mét 390–405, cả bề ngang ngả lam)
#     thành một vạch ngang đổi màu khi xe chạy qua. Màu trung vị của dải lòng đường ở mỗi cột so với trung vị trượt ±40 m; lệch quá 3 % thì nhân bù
sm = cv2.resize(m, (na // 5, nl // 25), interpolation=cv2.INTER_AREA); sm = cv2.blur(sm, (5, 1))                   # ô 1 m ngang × 0,2 m dọc… gộp 1 m dọc
ref = np.stack([percentile_filter(sm[..., c], 50, size=(1, 401), mode='nearest') for c in range(3)], 2)               # trung vị trượt ±40 m theo từng dải ngang 1 m
g2 = np.clip(ref / np.maximum(sm, 1), 0.7, 1.45); dv = np.abs(np.log(g2)).max(2); g2 = 1 + (g2 - 1) * np.clip((dv[..., None] - 0.04) / 0.04, 0, 1)
gain = cv2.resize(cv2.blur(g2.astype(np.float32), (11, 3)), (na, nl), interpolation=cv2.INTER_LINEAR); m = np.clip(m * gain, 0, 255)
dev = np.percentile(dv, 75, 0).repeat(5)[:na]
bad = dev > 0.06; e = np.flatnonzero(np.diff(np.concatenate([[0], bad.view(np.int8), [0]])))
for a_, b_ in zip(e[::2], e[1::2]):
    if (b_ - a_) * RES > 1: print('cân màu mét %.0f–%.0f (lệch tới %.0f %%)' % (a_ * RES, b_ * RES, 100 * dev[a_:b_].max()))

# 2. dò vạch sơn
g = cv2.cvtColor(m.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
th = cv2.GaussianBlur(g - cv2.blur(g, (1, 41)), (0, 0), 1.5); pos = np.maximum(th, 0)
rA = cv2.blur(pos, (51, 1)); rB = cv2.blur(pos, (305, 1))      # gộp dọc 2 m (vạch liền, kể cả vạch chéo) và 12,2 m (một chu kỳ vạch đứt)
STEP = 25; tracks, live = [], []
for c in range(STEP // 2, na - STEP // 2, STEP):
    pB, _ = find_peaks(rB[:, c], height=3.0, prominence=2.0, distance=10); pA, _ = find_peaks(rA[:, c], height=9.0, prominence=6.0, distance=10)
    p = list(pB) + [q for q in pA if not len(pB) or np.abs(pB - q).min() > 8]; used = set()
    for t in live:
        pred = t['r'][-1] + t['v']; d = [abs(q - pred) for q in p]; j = int(np.argmin(d)) if p else -1
        if j >= 0 and d[j] < 8 and j not in used:
            used.add(j); t['v'] = 0.7 * t['v'] + 0.3 * (p[j] - t['r'][-1]) / (1 + t['miss']); t['c'].append(c); t['r'].append(float(p[j])); t['hA'].append(float(rA[p[j], c])); t['hB'].append(float(rB[p[j], c])); t['miss'] = 0
        else: t['miss'] += 1; t['r'][-1] += t['v']
    tracks += [t for t in live if t['miss'] >= 8]; live = [t for t in live if t['miss'] < 8]
    live += [dict(c=[c], r=[float(q)], hA=[float(rA[q, c])], hB=[float(rB[q, c])], v=0.0, miss=0) for j, q in enumerate(p) if j not in used]
tracks += live
MINLEN, HB, HA, PMIN = CFG.get('paint_min', [40.0, 5.5, 12.0, 0.57])      # dài tối thiểu (m), độ nổi tối thiểu (gộp 12 m, gộp 2 m), độ sáng sơn tối thiểu
tracks = [t for t in tracks if (t['c'][-1] - t['c'][0]) * RES >= MINLEN and (np.median(t['hB']) >= HB or np.median(t['hA']) >= HA)]
tracks.sort(key=lambda t: -(t['c'][-1] - t['c'][0]))
keep = []
for t in tracks:      # bỏ vết trùng: cùng đoạn s và cách nhau dưới 0,3 m thì giữ vết dài hơn
    dup = False
    for u in keep:
        a, b = max(t['c'][0], u['c'][0]), min(t['c'][-1], u['c'][-1])
        if b - a > 0.5 * (t['c'][-1] - t['c'][0]):
            xs = np.arange(a, b, STEP)
            if np.median(np.abs(np.interp(xs, t['c'], t['r']) - np.interp(xs, u['c'], u['r']))) < 8: dup = True
    if not dup: keep.append(t)
tracks = sorted(keep, key=lambda t: -np.mean(t['r']))

# 3. từng vết: làm mượt, phân loại liền/đứt, tìm đoạn sơn
lines = []; xs_all = np.arange(na); chk = m.copy()
for t in tracks:
    c = np.array(t['c'], float); r = np.array(t['r'])
    rs = uniform_filter1d(r, 9, mode='nearest') if len(r) > 9 else r      # mượt 9 m
    x = np.arange(int(c[0]), int(c[-1]) + 1); rx = np.interp(x, c, rs); ri = np.round(rx).astype(int)
    prof = np.max(np.stack([th[np.clip(ri + d, 0, nl - 1), x] for d in range(-4, 5)]), 0)
    I = uniform_filter1d(prof, 25, mode='nearest'); p90 = np.maximum(percentile_filter(I, 90, size=751, mode='nearest'), 2.0); on = I > 0.4 * p90
    frac = uniform_filter1d(on.astype(np.float32), 375, mode='nearest'); solid = frac > 0.8
    segs = []; e = np.flatnonzero(np.diff(np.concatenate([[0], solid.view(np.int8), [0]])))
    for a, b in zip(e[::2], e[1::2]):
        if (b - a) * RES > 6: segs.append([float((x[0] + a) * RES), float((x[0] + b) * RES)])
    I2 = uniform_filter1d(prof, 37, mode='nearest'); pk, _ = find_peaks(np.where(solid, 0, I2), height=0.3 * np.median(p90), distance=55, prominence=0.15 * np.median(p90))
    nd = 0
    for i, q in enumerate(pk):
        nb = [abs(pk[j] - q) for j in (i - 1, i + 1) if 0 <= j < len(pk)]; per = min(nb) * RES if nb else 12.2
        L = 3.05 if per > 7.5 else 0.91; sc = (x[0] + q) * RES; segs.append([float(sc - L / 2), float(sc + L / 2)]); nd += 1
    segs.sort()
    # bề rộng vạch: bề ngang ở nửa chiều cao của mặt cắt ngang trung bình tại những chỗ có sơn
    cols = x[on][::20]; rr = np.interp(cols, x, rx).round().astype(int); cut = np.mean([th[np.clip(rr + d, 0, nl - 1), cols] for d in range(-14, 15)], 1) if len(cols) else np.zeros(29)
    hw = float(np.clip((cut > cut.max() / 2).sum() * RES / 2 * 0.75, 0.06, 0.12))      # bề ngang ở nửa chiều cao còn lẫn độ nhoè của ảnh ghép: lấy 75 %
    px = m[np.clip(ri, 0, nl - 1), x][on & (I > 0.8 * p90)]; rgb = [round(float(v) / 255, 3) for v in np.percentile(px, 85, 0)[::-1]] if len(px) else [0.7, 0.7, 0.68]
    if max(rgb) < PMIN: print('  bỏ vết tối lat %+.2f s %.0f–%.0f (màu %s): mép vệt bóng, không phải sơn' % (lat_of(rx[0]), x[0] * RES, x[-1] * RES, rgb)); continue
    st = np.arange(0, np.ceil(na * RES) + 1); lat = np.where((st >= x[0] * RES - 1) & (st <= x[-1] * RES + 1), lat_of(np.interp(st / RES, x, rx)), 99.0)
    lines.append(dict(s0=float(x[0] * RES), s1=float(x[-1] * RES), lat=lat.round(3).tolist(), hw=round(hw, 3), rgb=rgb, seg=[[round(a, 2), round(b, 2)] for a, b in segs]))
    print('vạch lat %+.2f…%+.2f  s %.0f–%.0f m  %s  rộng %.2f m  màu %s  hB %.1f hA %.1f' % (lat_of(rx[0]), lat_of(rx[-1]), x[0] * RES, x[-1] * RES, f'{nd} đoạn đứt' + (f' + {len(segs) - nd} đoạn liền' if len(segs) > nd else ''), 2 * hw, rgb, np.median(t['hB']), np.median(t['hA'])))
    # xoá vạch nhoè: nội suy ngang giữa hai mép dải
    B = 12 if abs(lat_of(rx).mean()) < 8 else 17      # làn xa trục (lấy mẫu từ xa hơn) nhoè ngang rộng hơn: xoá dải ±0,66 m thay cho ±0,46 m
    lo = np.mean([m[np.clip(ri - B - e, 0, nl - 1), x] for e in range(3)], 0); hi = np.mean([m[np.clip(ri + B + e, 0, nl - 1), x] for e in range(3)], 0)
    for d in range(-B + 1, B): k = (d + B) / (2 * B); wgt = np.clip((B - 0.5 - abs(d)) / 3, 0, 1); rr2 = np.clip(ri + d, 0, nl - 1); m[rr2, x] = m[rr2, x] * (1 - wgt) + (lo * (1 - k) + hi * k) * wgt
    for a, b in segs: cv2.line(chk, (int(a / RES), int(np.interp(a / RES, x, rx))), (int(b / RES), int(np.interp(b / RES, x, rx))), (0, 0, 255), 3)

m = m * (1 - w[..., None]) + cv2.blur(m, (115, 1)) * w[..., None]      # trong ô đã khử bóng: làm mượt dọc 4,6 m (hai bước khung hình) để hết vân răng lược
o = 0
for k in range(NT): cv2.imwrite(f'viewer/road_{k}.jpg', m[:, o:o + tw[k]].astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 84]); o += tw[k]
J['clean'] = True; json.dump(J, open('viewer/road.json', 'w'))
json.dump(dict(n=len(lines), ds=1.0, lines=lines), open('viewer/paint.json', 'w'))
cv2.imwrite('work/seg/paint_chk.jpg', np.vstack([cv2.resize(chk, (2400, 800), interpolation=cv2.INTER_AREA), cv2.resize(m, (2400, 800), interpolation=cv2.INTER_AREA)]).astype(np.uint8))
print(len(lines), 'vạch →', 'viewer/paint.json', os.path.getsize('viewer/paint.json') // 1024, 'kB')

# 4. dữ liệu cho phần mặt đường DỰNG BÙ ngoài hai đầu tuyến (trang xem kéo dài tim đường ra trước mét 0 và sau mét cuối):
#    màu trung vị theo từng dải ngang 0,2 m của 55 m sát mỗi đầu (ảnh đã bỏ vạch), và các vạch sơn đi tới sát mỗi đầu (vị trí ngang, liền hay đứt, pha của vạch đứt)
EXT = CFG.get('road_ext', {}); ext = dict(res=0.2, l0=float(J['l0']), sides={})
for side, (a_, b_) in dict(start=EXT.get('start_win', [8, 63]), end=EXT.get('end_win', [-60, -5])).items():
    a0, b0 = (a_, b_) if side == 'start' else (J['len'] + a_, J['len'] + b_)
    blk = m[:, int(a0 / RES):int(b0 / RES)]; prof = np.median(blk.reshape(nl // 5, 5, -1, 3), axis=(1, 2))[::-1]   # hàng 0 = lat nhỏ nhất
    lines_ = []
    for L in lines:
        lat = np.array(L['lat']); v = np.flatnonzero(lat < 90)
        if not len(v) or L['s1'] - L['s0'] < EXT.get('min_len', 150): continue
        if side == 'start' and L['s0'] > 25: continue
        if side == 'end' and L['s1'] < J['len'] - 25: continue
        sg = [q for q in L['seg'] if (q[0] < a0 + 120 if side == 'start' else q[1] > b0 - 120)]
        dash = [q for q in sg if q[1] - q[0] < 4.5]; solid = sum(q[1] - q[0] for q in sg if q[1] - q[0] >= 4.5)
        la = float(lat[v[0]] if side == 'start' else lat[v[-1]])
        if len(dash) >= 3 and solid < 40:
            cs = [(q[0] + q[1]) / 2 for q in dash]; per = float(np.median(np.diff(sorted(cs)))) if len(cs) > 2 else 12.19; per = per if 9 < per < 15 else 12.19
            ref = cs[0] if side == 'start' else cs[-1]; lines_.append(dict(lat=round(la, 3), dash=1, phase=round(ref % per, 3), per=round(per, 3), len=3.05, hw=L['hw'], rgb=L['rgb']))
        else: lines_.append(dict(lat=round(la, 3), dash=0, hw=L['hw'], rgb=L['rgb']))
    for lt0, lt1 in EXT.get(side + '_flat', []):   # dải ngang mà 55 m sát đầu tuyến bị xe che hay tô lấp (màu lạ): thay bằng màu nhựa trung vị của các làn, sáng hơn 8 %
        lr = J['l0'] + (np.arange(len(prof)) + 0.5) * 0.2; ref = np.median(prof[(lr > -12) & (lr < 8)], 0) * 1.08; prof[(lr > lt0) & (lr < lt1)] = ref
    for x in EXT.get(side + '_extra', []): lines_.append(dict(dash=0, hw=0.1, rgb=[0.7, 0.68, 0.64], **x))
    ext['sides'][side] = dict(prof=(prof[..., ::-1] / 255).round(4).tolist(), lines=lines_)
    print('đầu' if side == 'start' else 'cuối', 'tuyến:', len(lines_), 'vạch', [(q['lat'], 'đứt' if q['dash'] else 'liền') for q in lines_])
json.dump(ext, open('viewer/road_ext.json', 'w'))
