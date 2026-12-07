#!/usr/bin/env python3
"""Bước 08: dựng lại các vật đứng lớn (giá biển long môn, biển chỉ dẫn, biển quảng cáo) thành tấm ảnh phẳng có độ trong suốt, nướng từ chính video,
thay cho đám splat nhoè. Cột đèn và cột điện dựng thành hình khối theo cụm điểm SfM.

Tấm ảnh (case.json cards: [{name, s, a, lat:[l0,l1], h:[h0,h1], cut, res, zr}]): mặt phẳng thẳng đứng s = a·lat + s, nướng bằng pipeline/bake.py.
  độ trong suốt = (khác màu trời ở khung nét nhất) × (khác trời ở ≥ 85 % số khung thấy điểm đó: vật nằm đúng trên mặt phẳng)
  dưới độ cao cut nền không còn là trời: chỉ giữ các cột đỡ (cột dò ở dải ngay trên cut, kéo thẳng xuống đất, màu lặp lại từ dải đó)
  chỉ giữ thành phần liền khối lớn nhất (bỏ mảnh vật khác lọt vào mặt phẳng)
Cột (case.json poles_auto): cụm điểm SfM cao trên 4 m, ngoài các tấm; bên phải sát đường là cột đèn có cánh tay vươn ra đường, xa hơn là cột điện có xà ngang.
Ra: viewer/objects.json, viewer/obj/<tên>.jpg (màu) và <tên>_a.png (độ trong suốt)."""
import sys, os, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__)); from bake import *
from scipy import ndimage
CFG = json.load(open('case.json')); os.makedirs('viewer/obj', exist_ok=True); out = dict(cards=[], poles=[])
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
for c in CFG.get('cards', []):
    l0, l1 = c['lat']; h0, h1 = c['h']; res = c.get('res', 0.03)
    col, al, best, cons, nv = bake(c.get('a', 0), c['s'], l0, l1, h0, h1, res=res, zr=tuple(c.get('zr', (10, 220))))
    nh, nl = al.shape; hrow = h1 - (np.arange(nh) + 0.5) * res; cut = c.get('cut', 4.0)
    cl = c.get('cons_lo', 0.2); A_ = np.minimum(sstep(0.15, 0.6, al), sstep(cl, cl + 0.5, cons)); A_[hrow < cut] = 0
    if c.get('keep'):   # chỉ giữ các ô chữ nhật này (mặt biển); phần khung đỡ dựng bằng ống thép thật (case.json pipes) để nhìn từ trên cao vẫn tròn trịa
        km = np.zeros_like(A_); LTc = l0 + (np.arange(nl) + 0.5) * res
        for k0, k1, q0, q1 in c['keep']: km[np.ix_((hrow >= q0) & (hrow <= q1), (LTc >= k0) & (LTc <= k1))] = 1
        A_ *= km
    lab, n = ndimage.label(cv2.dilate((A_ > 0.3).astype(np.uint8), np.ones((5, 5), np.uint8)))
    if n: big = 1 + int(np.argmax(ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)))); A_ *= (lab == big)
    # cột đỡ: cột ảnh có vật ở dải [cut, cut + 1 m] mà dải ấy hẹp (dưới 1,2 m)
    band = (hrow >= cut) & (hrow < cut + 1.0) & (not c.get('keep')); colv = A_[band].mean(0) > 0.5; lb, m_ = ndimage.label(colv); posts = []
    for k in range(1, m_ + 1):
        xs = np.flatnonzero(lb == k)
        if 0.12 <= len(xs) * res < 1.2: posts.append((xs[0], xs[-1]))
    r_cut = int(np.searchsorted(-hrow, -cut))
    for x0, x1 in posts:
        src = col[r_cut - int(1.0 / res):r_cut, x0:x1 + 1]; reps = int(np.ceil((nh - r_cut) / max(len(src), 1))) + 1
        col[r_cut:, x0:x1 + 1] = np.tile(src, (reps, 1, 1))[:nh - r_cut]; A_[r_cut:, x0:x1 + 1] = 1
    ys, xs = np.nonzero(A_ > 0.02)
    if not len(xs): print(c['name'], 'không có gì'); continue
    y0, y1, x0, x1 = max(ys.min() - 2, 0), min(ys.max() + 3, nh), max(xs.min() - 2, 0), min(xs.max() + 3, nl)
    colc = col[y0:y1, x0:x1].astype(np.uint8); Ac = A_[y0:y1, x0:x1]
    # màu ở chỗ trong suốt: loang màu vật ra để lọc ảnh ở mép không kéo màu trời vào
    m = (Ac > 0.5).astype(np.uint8); fill = cv2.inpaint(colc, 1 - m, 3, cv2.INPAINT_TELEA) if m.any() else colc
    colc = np.where(m[..., None] > 0, colc, fill)
    cv2.imwrite(f"viewer/obj/{c['name']}.jpg", colc, [cv2.IMWRITE_JPEG_QUALITY, 88]); cv2.imwrite(f"viewer/obj/{c['name']}_a.png", (Ac * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    out['cards'].append(dict(name=c['name'], s=c['s'], a=c.get('a', 0), lat=[round(l0 + x0 * res, 3), round(l0 + x1 * res, 3)], h=[round(h1 - y1 * res, 3), round(h1 - y0 * res, 3)], back=c.get('back', [0.42, 0.44, 0.46])))
    print('tấm', c['name'], f'{x1 - x0}×{y1 - y0} điểm ảnh', 'lat %.1f…%.1f h %.1f…%.1f' % (*out['cards'][-1]['lat'], *out['cards'][-1]['h']), 'cột đỡ', len(posts))
# ống thép dựng tay (case.json pipes): cánh tay, cột đỡ mà ảnh nướng không giữ được trọn, theo đường gấp khúc (lat, h) trên mặt phẳng của tấm
out['pipes'] = CFG.get('pipes', [])

# cột: cụm điểm SfM cao trên 4 m (sai số chiếu lại < 1,5 px), ngoài vùng các tấm
import pycolmap
from sklearn.cluster import DBSCAN
from splatroad import road_coords
rec = pycolmap.Reconstruction('work/dataset/sparse'); M = np.array(A['M']); TS = A.get('train_scale', 1)
X = np.array([q.xyz for q in rec.points3D.values()]); er = np.array([q.error for q in rec.points3D.values()]); ss, la, hh = road_coords(X * TS @ M[:3, :3].T + M[:3, 3])
PC = CFG.get('poles_auto', {}); keep = (hh > PC.get('h_min', 4)) & (hh < 26) & (er < 1.5)
for cd in out['cards']: keep &= ~((np.abs(ss - (cd['s'] + cd['a'] * la)) < (12 if 'quang' in cd['name'] else 8)) & (la > cd['lat'][0] - 3) & (la < cd['lat'][1] + 3))
for sx in PC.get('skip', []): keep &= ~((np.abs(ss - sx[0]) < 4) & (np.abs(la - sx[1]) < 4))
lab = DBSCAN(eps=2.5, min_samples=6).fit_predict(np.c_[ss[keep], la[keep]]); S_, L_, H_ = ss[keep], la[keep], hh[keep]
for k in sorted(set(lab) - {-1}):
    q = lab == k; top = float(np.percentile(H_[q], 98)); sm, lm = float(np.median(S_[q])), float(np.median(L_[q]))
    if top < PC.get('top_min', 9) or not (-60 < sm < PC.get('s_max', 900)): continue
    if 0 < lm < PC.get('light_lat', 32):       # cột đèn bên phải: điểm SfM nằm chủ yếu trên cánh tay; chân cột ở đầu xa đường của cánh tay
        lp, lt = float(np.percentile(L_[q], 95)) + 0.3, float(np.percentile(L_[q], 5))
        out['poles'].append(dict(kind='light', s=round(sm, 2), lat=round(lp, 2), h=round(top + 0.2, 2), arm=round(float(np.clip(lp - lt, 3.0, 8.0)), 2), n=int(q.sum())))
    else:
        out['poles'].append(dict(kind='power', s=round(sm, 2), lat=round(lm, 2), h=round(top + 0.3, 2), n=int(q.sum())))
# gộp các cụm của cùng một cột: điểm SfM ở xa trải dài theo hướng nhìn, một cột hay bị tách làm hai ba cụm
mg = []
for p_ in sorted(out['poles'], key=lambda p_: p_['s']):
    o = next((o for o in mg if o['kind'] == p_['kind'] and abs(o['s'] - p_['s']) < (4 if p_['kind'] == 'light' else 6) and abs(o['lat'] - p_['lat']) < (9 if p_['kind'] == 'light' else 7)), None)
    if o is None: mg.append(dict(p_)); continue
    w0, w1 = o['n'], p_['n']
    if p_['kind'] == 'light': tip = min(o['lat'] - o['arm'], p_['lat'] - p_['arm']); o['lat'] = max(o['lat'], p_['lat']); o['arm'] = round(o['lat'] - tip, 2)
    else: o['lat'] = round((o['lat'] * w0 + p_['lat'] * w1) / (w0 + w1), 2)
    o['s'] = round((o['s'] * w0 + p_['s'] * w1) / (w0 + w1), 2); o['h'] = max(o['h'], p_['h']); o['n'] = w0 + w1
for o in mg:
    if o['kind'] == 'light': o['arm'] = round(float(np.clip(o['arm'], 3.0, 8.0)), 2)
out['poles'] = mg
for p_ in CFG.get('poles_extra', []): out['poles'].append(p_)
# tinh chỉnh chân cột bằng chính video (pipeline/polefit.py): thân cột là vạch tối mảnh trên nền trời; nhận khi điểm cao gấp 3 nền, không chạm mép ô tìm
if PC.get('refine', True):
    import polefit
    for p_ in out['poles']:
        if p_['s'] > 620: continue
        r = (4, 3) if p_['kind'] == 'light' else (5, 4); s2, l2, sc2, n2, mp = polefit.refine(p_['s'], p_['lat'], np.arange(3, min(p_['h'] - 1.5, 10) + 0.01, 1.0), rad=r, step=0.25, mincnt=6)
        bg = np.median(mp[mp > 0]) if (mp > 0).any() else 1e9; edge = abs(s2 - p_['s']) > r[0] - 0.3 or abs(l2 - p_['lat']) > r[1] - 0.3
        if sc2 > max(3 * bg, 10) and not edge:
            if p_['kind'] == 'light': p_['arm'] = round(float(np.clip(p_['arm'] + (l2 - p_['lat']), 3.0, 8.0)), 2)   # giữ nguyên đầu cánh tay (điểm SfM trên đèn)
            p_.update(s=round(float(s2), 2), lat=round(float(l2), 2), fit=round(float(sc2 / bg), 1))
    mg2 = []
    for p_ in sorted(out['poles'], key=lambda p_: p_['s']):
        if any(o['kind'] == p_['kind'] and abs(o['s'] - p_['s']) < (4 if p_['kind'] == 'light' else 7) and abs(o['lat'] - p_['lat']) < (4 if p_['kind'] == 'light' else 6) for o in mg2): continue
        mg2.append(p_)
    out['poles'] = mg2
out['poles'].sort(key=lambda p_: (p_['kind'], p_['s']))
for p_ in out['poles']: print('cột', p_['kind'], 's %.1f lat %.1f cao %.1f' % (p_['s'], p_['lat'], p_['h']), ('tay %.1f' % p_['arm']) if 'arm' in p_ else '')
json.dump(out, open('viewer/objects.json', 'w'), indent=1)
