#!/usr/bin/env python3
"""Bỏ splat ở chỗ đã có vật dựng lại (bước 08), rồi bỏ bóng ma chung (vệt xe trên làn, sương mờ, đốm nhoè ở nền xa): quanh các tấm ảnh (giá biển, biển, quảng cáo), quanh thân và cánh tay cột đèn, quanh cột điện.
Đám splat cũ ở đó là bản nhoè của chính vật ấy; để lại thì thành bóng ma chồng lên vật sạch.
Dùng: python3 pipeline/12b_cut_objects.py vào.ply ra.ply"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from splatroad import load, world, road_coords, attrs
src, dst = sys.argv[1:3]; O = json.load(open('viewer/objects.json')); head, n, D, ix = load(src); P = world(D, ix); s, lat, h = road_coords(P); op, sc, rgb = attrs(D, ix)
kill = np.zeros(n, bool); why = {}
def add(m, k): global kill; why[k] = why.get(k, 0) + int((m & ~kill).sum()); kill |= m
for c in O['cards']:
    d = s - (c['s'] + c['a'] * lat); far = 'quang' in c['name']
    add((np.abs(d) < (4.0 if far else 2.5)) & (lat > c['lat'][0] - 1.5) & (lat < c['lat'][1] + 1.5) & (h > max(c['h'][0], 0) + (1.0 if c['h'][0] < 0.5 else -1.0)) & (h < c['h'][1] + 1.5), 'tấm ' + c['name'])
from scipy.spatial import cKDTree as _T
for p in O.get('pipes', []):   # ống thép (khung giá biển, cánh tay biển): bỏ splat trong 1,2 m quanh trục ống
    c = next(k for k in O['cards'] if k['name'] == p['card']); pts = np.array(p['pts'], float); smp = []
    for (l0_, h0_), (l1_, h1_) in zip(pts[:-1], pts[1:]):
        for t in np.linspace(0, 1, 20): lt = l0_ + (l1_ - l0_) * t; smp.append((c['s'] + c['a'] * lt, lt, h0_ + (h1_ - h0_) * t))
    smp = np.array(smp); d, _ = _T(smp).query(np.c_[s, lat, h]); add(d < 1.2 + p['r'], 'ống thép')
for p in O['poles']:
    r = 1.6 if p['kind'] == 'light' else (2.5 if abs(p['lat']) < 80 else 4.0)
    add((np.hypot(s - p['s'], lat - p['lat']) < r) & (h > 0.8) & (h < p['h'] + 1.5), 'cột')
    if p['kind'] == 'light': add((np.abs(s - p['s']) < 1.6) & (lat > p['lat'] - p['arm'] - 1.5) & (lat < p['lat']) & (h > p['h'] - 2.5) & (h < p['h'] + 1.5), 'cánh tay đèn')
# bóng ma chung (case.json ghost):
G = json.load(open('case.json')).get('ghost', {}); smax = sc.max(1)
if 'lanes' in G:   # trên các làn xe chỉ có xe (đã dựng bằng mẫu 3D) và vật đã dựng lại: mọi splat cao hơn mặt đường ở đây là vệt xe chạy qua hay bóng xe
    l0, l1, hm = G['lanes']; add((lat > l0) & (lat < l1) & (h > hm) & (s > -5) & (s < 625), 'trên làn xe')
if 'lanes_far' in G:   # sau cuối tuyến: chỉ bỏ phần thấp (xe phía trước), giữ giá biển và cột cao
    l0, l1, hm, hx = G['lanes_far']; add((lat > l0) & (lat < l1) & (h > hm) & (h < hx) & (s >= 625), 'trên làn sau cuối tuyến')
if 'ramp' in G:    # lề phải và nhánh ra: vệt xe trên nhánh ra và nóc thùng xe đầu kéo; giữ phần thấp dưới 1,3 m (tường bê tông, bụi thấp)
    l0, l1, hm, hx = G['ramp']; add((lat > l0) & (lat < l1) & (h > hm) & (h < hx), 'lề phải, nhánh ra')
if G.get('navy'):  # vệt xanh sẫm: màu cabin xe đầu kéo và vệt đường dẫn lam của màn hình lọt qua mặt nạ; vật thật màu này hiếm
    bl = (rgb[:, 2] > rgb[:, 0] + 0.06) & (rgb @ [0.3, 0.59, 0.11] < 0.4); add(bl & (np.abs(lat) < 40) & (h > 1), 'vệt xanh sẫm')
if 'opp' in G:     # lòng đường chiều ngược lại (dựng bù): splat cao hơn mặt đường ở đó là vệt xe ngược chiều
    l0, l1, hm = G['opp']; add((lat > l0) & (lat < l1) & (h > hm), 'chiều ngược lại')
if 'ahead' in G:   # quá cuối tuyến (camera gốc chỉ thấy từ xa, splat là vệt đen lơ lửng): bỏ mọi thứ cao hơn mặt đất gần tim đường
    s_, l_, h_ = G['ahead']; add((s > s_) & (np.abs(lat) < l_) & (h > h_), 'phía trước cuối tuyến')
if 'haze' in G:    # sương mờ lơ lửng: đục dưới ngưỡng mà to
    o_, r_, h_ = G['haze']; add((op < o_) & (smax > r_) & (h > h_), 'sương mờ')
if 'far' in G:     # nền xa: chỉ giữ splat đặc và gọn; đốm mờ hay to là vệt nhoè khi nhìn từ góc khác
    d_, o_, r_ = G['far']; add(((np.abs(lat) > d_) | (s > G.get('far_s', 1e9))) & ((op < o_) | (smax > r_)), 'nền xa nhoè')   # far_s: sau cuối tuyến mọi thứ đều là nền xa
if 'sparse' in G:   # ngoài đường, cao hơn mặt đất: cụm quá ít splat (dưới N trong bán kính r) không đủ dựng thành vật, nhìn từ góc khác chỉ là vệt mờ
    from scipy.spatial import cKDTree
    l_, h_, r_, n_ = G['sparse']; live = ~kill; tr = cKDTree(P[live]); cnt = np.zeros(n, int); cnt[live] = [len(x) for x in tr.query_ball_point(P[live], r_)]
    add((np.abs(lat) > l_) & (h > h_) & (cnt < n_), 'cụm thưa ngoài đường')
D = D[~kill]; open(dst, 'wb').write(head.replace(f'element vertex {n}', f'element vertex {len(D)}').encode() + np.ascontiguousarray(D).tobytes())
print(n, '→', len(D), 'splat;', ', '.join(f'{k}: {v}' for k, v in why.items() if v))
