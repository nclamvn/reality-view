"""Tách dãy mặt tiền thành từng căn nhà từ chính video (không dùng dữ liệu ngoài).
Vào: dải mặt tiền đã nướng ở đúng mặt phẳng mặt tiền (seg/an/, PUSH=0) + đám mây điểm. Dấu hiệu ranh giữa hai nhà: một vạch dọc chạy suốt
nhiều tầng (đổi màu tường, mép tường chung) và chỗ chiều cao đổi bậc. Ra web/houses.json (mỗi căn: bề ngang, chiều cao, bốn góc chân, khoảng u trên
chất liệu web/wall_*.jpg) và ảnh soát seg/houses_L.jpg, seg/houses_R.jpg."""
import json, numpy as np, cv2, pycolmap
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import find_peaks
A = json.load(open('web/align.json')); F = A['frames']; M = np.array(A['M']); AN = json.load(open('seg/an/walls.json')); WJ = json.load(open('web/walls.json'))
rec = pycolmap.Reconstruction('dataset/sparse'); PTS = list(rec.points3D.values()); X = np.array([p.xyz for p in PTS]) @ M[:3, :3].T + M[:3, 3]; RGB = np.array([p.color for p in PTS], np.float32)
LEAF = (RGB[:, 1] > RGB[:, 0] * 1.06) & (RGB[:, 1] > RGB[:, 2] * 1.06)            # điểm màu lá cây: không dùng để đo chiều cao nhà
P = np.array([f['p'] for f in F]); T = P[:, [0, 2]]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]; u = np.arange(0, c[-1], 0.25); Tp = np.stack([np.interp(u, c, T[:, k]) for k in (0, 1)], 1)
tg = np.gradient(gaussian_filter1d(Tp, 20, axis=0), axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1)
_, ix = cKDTree(Tp).query(X[:, [0, 2]]); lat = ((X[:, [0, 2]] - Tp[ix]) * nr[ix]).sum(1); arc = u[ix]
ST = np.array(AN['st']); HMAX = AN['R']['hmax']; RES = 0.06; DELTAS = [-0.6, 0.0, 0.6]; MINW, MAXW, DEPTH, PUSH, DMIN, FLH = 2.8, 9.0, 12.0, 0.8, 4.0, 3.4; out = dict(hmax=HMAX, houses=[])
for side, sg in (('R', 1), ('L', -1)):
    a = AN[side]; BK = [np.load(f'seg/an/bake_{side}_{dl:+.1f}.npy') for dl in DELTAS]; tex = BK[1][..., :3].astype(np.uint8); nrow, ncol = tex.shape[:2]; fin = BK[1][..., :3].copy(); fmad = BK[1][..., 3].copy(); col_arc = np.interp(np.arange(ncol) / ncol, a['u'], ST); off = np.array(a['off'])
    g = cv2.cvtColor(tex, cv2.COLOR_BGR2LAB).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), 1.5)
    r0, r1 = nrow - int(6.0 / RES), nrow - int(2.8 / RES); band = g[r0:r1]                    # dải 2,8–6 m: trên tầm xe cộ và mái hiên, dưới tầm tán cây che
    sx = np.abs(cv2.Sobel(band, cv2.CV_32F, 1, 0, ksize=5)).sum(2)                                # cạnh dọc trên cả ba kênh màu
    persist = (sx > np.percentile(sx, 80)).mean(0)                                                # vạch dọc chạy suốt bao nhiêu phần chiều cao dải
    colm = gaussian_filter1d(np.median(band, 0), 4, axis=0); dcol = np.linalg.norm(colm[12:] - colm[:-12], axis=1); dcol = np.r_[np.zeros(6), dcol, np.zeros(6)]   # màu tường đổi qua 1 m
    hr = np.array([np.nan if v is None else v for v in a['hraw']]); okh = ~np.isnan(hr); hcol = np.interp(col_arc, ST[okh], hr[okh]); dh = np.abs(np.gradient(gaussian_filter1d(hcol, 6))) * 12
    score = gaussian_filter1d(persist / (persist.max() + 1e-6) + 0.6 * dcol / (dcol.max() + 1e-6) + 0.5 * np.clip(dh / 2.0, 0, 1), 2)
    pk, _ = find_peaks(score, distance=int(MINW / RES), prominence=0.12)
    cuts = [0] + list(pk) + [ncol - 1]; cuts2 = [cuts[0]]
    for q in cuts[1:]:                                                                             # khoảng quá rộng mà không thấy vạch: chia đều (nhà bị cây hoặc xe che)
        w = (q - cuts2[-1]) * RES
        if w > MAXW: k = int(np.ceil(w / 5.0)); cuts2 += [int(cuts2[-1] + (q - cuts2[-1]) * j / k) for j in range(1, k)]
        cuts2.append(q)
    # gộp các mảnh hẹp dưới 1,8 m vào căn bên cạnh
    c3 = [cuts2[0]]
    for q in cuts2[1:]:
        if (q - c3[-1]) * RES < 1.8 and len(c3) > 1 and q != cuts2[-1]: continue
        c3.append(q)
    # phân loại điểm ảnh mặt tiền: lá cây (xanh, đậm màu) và trời (sáng, nhạt màu) không phải tường nhà
    hsv = cv2.cvtColor(tex, cv2.COLOR_BGR2HSV); Hh_, S_, V_ = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    leaf = (Hh_ > 24) & (Hh_ < 96) & (S_ > 28); sky = ((V_ > 205) & (S_ < 50)) | ((Hh_ > 92) & (Hh_ < 128) & (V_ > 170) & (S_ < 140)); wallpx = ~(leaf | sky); lab = cv2.cvtColor(tex, cv2.COLOR_BGR2LAB)
    row = lambda y: int(np.clip(nrow - y / RES, 0, nrow - 1)); vis = tex.copy(); nh = 0; recs = []
    for q0, q1 in zip(c3[:-1], c3[1:]):
        a0, a1 = col_arc[q0], col_arc[q1]; o = float(np.median(np.interp(np.linspace(a0, a1, 9), ST, off)))
        m = (arc > a0) & (arc < a1) & (np.abs(lat * sg - o) < 1.5) & (X[:, 1] > 2.5) & ~LEAF; found = m.sum() >= 8
        h = float(np.percentile(X[m, 1], 96) + 0.6) if found else np.nan; dens = float(((X[m, 1] > 3.0) & (X[m, 1] < 9.0)).sum() / max((q1 - q0) * RES, 0.5))
        # tỉ lệ "là tường" ở dải 2,5–6 m: thấp nghĩa là chỗ này không có nhà sát đường (tường rào, vườn, ngõ)
        wf = float(wallpx[row(6.0):row(2.5), q0:q1].mean()); kind = 'nha' if (dens >= DMIN and found and h > 3.8) else 'rao'
        # độ cao mà chất liệu còn đáng tin: từ 3 m lên, tới hàng đầu tiên mà cửa sổ 1 m quanh nó có dưới 40 % là tường
        frac = wallpx[:, q0:q1].mean(1); cut = 3.0
        for y in np.arange(3.0, HMAX - 0.5, 0.25):
            if frac[row(y + 0.5):row(y - 0.5) + 1].mean() < 0.4: break
            cut = y
        # màu thật của căn nhà: trung vị các điểm ảnh tường trong dải 2,5 m tới độ cao đáng tin (không quá 8 m), tính trong không gian Lab
        sel = wallpx[row(min(cut, 8.0)):row(2.5), q0:q1]; px = lab[row(min(cut, 8.0)):row(2.5), q0:q1][sel]
        # lấy phần tường sáng (bỏ ô cửa tối, bóng râm): độ sáng ở phân vị 70, sắc màu là trung vị của nửa sáng hơn
        if len(px) > 200: Lq = np.percentile(px[:, 0], 55); br = px[px[:, 0] >= Lq]; a_ = np.median(br[:, 1]); a_ = 128 + (a_ - 128) * (0.3 if a_ < 126 else 1.0); col = cv2.cvtColor(np.array([np.percentile(px[:, 0], 72), a_, np.median(br[:, 2])]).astype(np.uint8)[None, None], cv2.COLOR_LAB2RGB)[0, 0]   # ánh xanh do nắng lọc qua tán cây: kéo về trung tính
        else: col = None
        # mỗi căn có độ lùi riêng: chọn mặt phẳng (lệch -0,6 / 0 / +0,6 m) mà các khung hình nhất trí nhất ở dải 2–7 m, rồi lấy chất liệu nướng ở mặt phẳng đó
        md = [float(np.median(B[row(7.0):row(2.0), q0:q1, 3])) for B in BK]; bi = int(np.argmin(md)); dl = DELTAS[bi] if md[bi] < md[1] - 1.0 else 0.0; bi = DELTAS.index(dl)
        fin[:, q0:q1] = BK[bi][:, q0:q1, :3]; fmad[:, q0:q1] = BK[bi][:, q0:q1, 3]
        # màu thật của căn: các điểm ảnh đáng tin (khung hình nhất trí) và là tường, nửa sáng hơn
        okp = (fmad[row(8.0):row(2.2), q0:q1] < 16) & wallpx[row(8.0):row(2.2), q0:q1]; px2 = cv2.cvtColor(fin[row(8.0):row(2.2), q0:q1].astype(np.uint8), cv2.COLOR_BGR2LAB)[okp]
        if len(px2) > 300: br = px2[px2[:, 0] >= np.percentile(px2[:, 0], 50)]; col = cv2.cvtColor(np.array([np.percentile(px2[:, 0], 70), np.median(br[:, 1]), np.median(br[:, 2])]).astype(np.uint8)[None, None], cv2.COLOR_LAB2RGB)[0, 0]
        recs.append(dict(q0=q0, q1=q1, a0=a0, a1=a1, o=o + dl, h=h, found=found, kind=kind, cut=min(cut, 7.0), col=col, dens=dens, dl=dl, mad=md[bi]))
    # căn không đo được chiều cao hoặc không lấy được màu: mượn trung vị của 4 căn gần nhất cùng dãy
    hs = np.array([r['h'] for r in recs]); kn = np.array([r['kind'] == 'nha' for r in recs])
    for i, r in enumerate(recs):
        nb = [recs[j] for j in sorted(range(len(recs)), key=lambda j: abs(j - i))[1:9] if recs[j]['kind'] == 'nha']
        if r['kind'] == 'nha':
            if not r['found']: vv = [n2['h'] for n2 in nb if n2['found']][:4]; r['h'] = float(np.median(vv)) if vv else 9.0
            r['h'] = float(np.clip(r['h'], 6.5, HMAX)); r['cut'] = min(r['cut'], r['h'])
            if r['col'] is None: cc = [n2['col'] for n2 in nb if n2['col'] is not None][:4]; r['col'] = np.median(cc, 0) if cc else np.array([190, 182, 170])
        else:
            r['h'] = 2.4; r['cut'] = 2.4; px = lab[row(2.2):row(0.6), r['q0']:r['q1']].reshape(-1, 3); r['col'] = cv2.cvtColor(np.median(px, 0).astype(np.uint8)[None, None], cv2.COLOR_LAB2RGB)[0, 0]
    print(side, 'mật độ điểm mặt tiền (điểm/m) phân vị 10/25/50/75:', np.percentile([r['dens'] for r in recs], [10, 25, 50, 75]).round(1))
    og = np.array([r['o'] for r in recs]); og = median_filter(og, 5, mode='nearest'); og = gaussian_filter1d(og, 1.2)
    for j in range(1, len(og)): og[j] = np.clip(og[j], og[j - 1] - 0.2, og[j - 1] + 0.2)
    for r, o2 in zip(recs, og): r['og'] = float(o2)
    for r in recs:
        q0, q1, a0, a1, o, h = r['q0'], r['q1'], r['a0'], r['a1'], r['o'], r['h']; i0, i1 = np.searchsorted(u, [a0, a1]).clip(0, len(u) - 1); po = r['og'] + PUSH
        f0 = Tp[i0] + nr[i0] * po * sg; f1 = Tp[i1] + nr[i1] * po * sg; dp = DEPTH if r['kind'] == 'nha' else 0.3; b0 = Tp[i0] + nr[i0] * (po + dp) * sg; b1 = Tp[i1] + nr[i1] * (po + dp) * sg
        u0, u1 = q0 / ncol, q1 / ncol
        # chiều sâu thật theo từng tầng: mỗi tầng 3,4 m, độ lùi (+) hay đua ra (-) của mặt tầng đó so với mặt chung, đo bằng trung vị các điểm 3D của video nằm trong tầng (bỏ điểm lá cây)
        m0 = (arc > a0) & (arc < a1) & ~LEAF & (np.abs(lat * sg - o) < 2.2); fl = []; prev = 0.0
        for kf in range(int(np.ceil(h / FLH))):
            mkf = m0 & (X[:, 1] >= kf * FLH + (0.6 if kf == 0 else 0)) & (X[:, 1] < (kf + 1) * FLH)
            if mkf.sum() >= 10:
                rl = float(np.clip(np.median(lat[mkf] * sg) - r['og'], -0.6, 0.9)); prev = rl if abs(rl - prev) >= 0.25 else prev
            fl.append(round(prev, 2))
        if r['kind'] != 'nha': fl = [0.0]
        out['houses'].append(dict(fl=fl, side=side, kind=r['kind'], a0=round(float(a0), 2), a1=round(float(a1), 2), w=round(float((q1 - q0) * RES), 2), h=round(float(h), 2), cut=round(float(min(r['cut'], h)), 2), measured=bool(r['found']),
                                  f0=f0.round(3).tolist(), f1=f1.round(3).tolist(), b0=b0.round(3).tolist(), b1=b1.round(3).tolist(), u0=round(float(u0), 5), u1=round(float(u1), 5), col=[int(v) for v in r['col']]))
        cv2.line(vis, (q0, 0), (q0, nrow), (0, 255, 255), 2); cv2.line(vis, (q0, row(h)), (q1, row(h)), (0, 0, 255), 2); cv2.line(vis, (q0, row(r['cut'])), (q1, row(r['cut'])), (255, 120, 0), 1)
        cv2.rectangle(vis, (q0 + 4, nrow - 16), (q1 - 4, nrow - 3), tuple(int(v) for v in r['col'][::-1]), -1); nh += 1
    # bản đồ "cấu trúc thật" cho từng điểm ảnh (1 = giữ nguyên ảnh nét, 0 = làm mềm):
    #  - vệt nhoè do vật chắn chạy chéo theo hướng camera tiến; cấu trúc nhà (cửa, biển, ban công, gờ tường) thì ngang bằng sổ thẳng → đo tỉ lệ cạnh ngang/dọc so với cạnh chéo quanh mỗi điểm;
    #  - lá cây và trời không phải mặt tiền.
    f8 = fin.astype(np.uint8); gl = cv2.GaussianBlur(cv2.cvtColor(f8, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2); gx = cv2.Sobel(gl, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(gl, cv2.CV_32F, 0, 1, ksize=3)
    mg = np.hypot(gx, gy); wa = np.cos(2 * np.arctan2(gy, gx)) ** 2; Aa = cv2.blur(mg * wa, (15, 15)); Dd = cv2.blur(mg * (1 - wa), (15, 15)); stru = Aa / (Aa + Dd + 1e-3); ener = cv2.blur(mg, (15, 15))
    hsv2 = cv2.cvtColor(f8, cv2.COLOR_BGR2HSV); lf = ((hsv2[..., 0] > 24) & (hsv2[..., 0] < 96) & (hsv2[..., 1] > 40)).astype(np.float32); sk = (((hsv2[..., 2] > 205) & (hsv2[..., 1] < 50)) | ((hsv2[..., 0] > 92) & (hsv2[..., 0] < 128) & (hsv2[..., 2] > 170) & (hsv2[..., 1] < 140))).astype(np.float32)
    bad = cv2.blur(np.maximum(lf, sk), (13, 13))
    conf = np.clip((stru - 0.5) / 0.14, 0, 1); conf = np.where(ener < 2.5, 0.6, conf) * np.clip(1.4 - 2.2 * bad, 0, 1)
    conf = cv2.GaussianBlur(cv2.dilate((np.clip(conf, 0, 1) * 255).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))), (0, 0), 6.0)   # nghiêng về phía giữ ảnh thật, chuyển tiếp rộng khoảng 0,7 m
    cv2.imwrite(f'web/wall_{side}.jpg', cv2.GaussianBlur(fin.astype(np.uint8), (0, 0), sigmaX=1.3, sigmaY=0.6), [cv2.IMWRITE_JPEG_QUALITY, 85])   # làm dịu nhẹ theo chiều ngang: bớt bậc thang do ảnh chụp xiên, không mất cấu trúc; cv2.imwrite(f'web/conf_{side}.jpg', conf, [cv2.IMWRITE_JPEG_QUALITY, 80])
    print(side, 'độ tin trung bình: dải 0–4 m', round(float(conf[row(4):].mean() / 255), 2), '| 4–8 m', round(float(conf[row(8):row(4)].mean() / 255), 2), '| trên 8 m', round(float(conf[:row(8)].mean() / 255), 2), '; căn đổi mặt phẳng', sum(r['dl'] != 0 for r in recs), '/', len(recs))
    v2 = fin.astype(np.uint8).copy(); v2[conf < 90] = v2[conf < 90] // 3; cv2.imwrite(f'seg/conf_{side}_chk.jpg', v2)
    cv2.imwrite(f'seg/houses_{side}.jpg', vis)
    W = np.array([hh['w'] for hh in out['houses'] if hh['side'] == side]); Hh = np.array([hh['h'] for hh in out['houses'] if hh['side'] == side])
    print(side, nh, 'căn; vạch tìm được', len(pk), '; bề ngang trung vị', np.median(W).round(1), 'm (', W.min().round(1), '–', W.max().round(1), '); cao trung vị', np.median(Hh).round(1), 'm; đo được chiều cao', sum(hh['measured'] for hh in out['houses'] if hh['side'] == side), '; nhà', sum(hh['kind'] == 'nha' for hh in out['houses'] if hh['side'] == side), 'tường rào', sum(hh['kind'] == 'rao' for hh in out['houses'] if hh['side'] == side))
FL = [v for x in out['houses'] if x['kind'] == 'nha' for v in x['fl']]; print('độ lùi theo tầng (m): phân vị 5/25/50/75/95', np.percentile(FL, [5, 25, 50, 75, 95]).round(2), '; số căn có tầng lệch nhau từ 0,25 m:', sum(len(set(x['fl'])) > 1 for x in out['houses']))
json.dump(out, open('web/houses.json', 'w')); print('tổng', len(out['houses']))
