"""Xe thật trong video → toạ độ 3D theo thời gian (vehicles.json cho trang xem). Không sinh thêm xe nào.
Mỗi lần nhận dạng: điểm giữa đáy hộp là chỗ bánh chạm đường → tia từ camera cắt mặt đường (cao độ đúng chỗ đó). Xe bên kia dải phân cách bị dải bê tông che phần dưới,
nên dùng bề ngang hộp (xe con 1,8 m, xe tải/khách 2,5 m) để suy khoảng cách. Mỗi vết: khớp quãng đường theo thời gian bằng đường thẳng chống nhiễu → tốc độ thật,
dấu tốc độ cho biết cùng chiều hay ngược chiều; vị trí ngang lấy trung vị rồi gán vào làn gần nhất."""
import json, numpy as np
from scipy.spatial import cKDTree
A = json.load(open('viewer/align.json')); C = A['cam']; F = A['frames']; RJ = json.load(open('viewer/road.json')); import os; T = json.load(open(os.environ.get('TR', 'work/seg/tracks_rtdetr.json'))); FPS = 6; CAMH = 1.45
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F]); RT = np.cross(FW, UP)
cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, [0, 2]], axis=0), axis=1))]; u = np.arange(0, cum[-1], 0.25); Tp = np.stack([np.interp(u, cum, P[:, k]) for k in range(3)], 1)
# kéo dài quỹ đạo 300 m về hai đầu (thẳng theo hướng đầu/cuối) để xe ở xa phía trước điểm cuối vẫn có toạ độ quãng đường đúng
d0 = Tp[0] - Tp[40]; d0 /= np.linalg.norm(d0[[0, 2]]); d1 = Tp[-1] - Tp[-41]; d1 /= np.linalg.norm(d1[[0, 2]]); e = np.arange(0.25, 300, 0.25)
Tp = np.vstack([Tp[0] + d0 * e[::-1, None], Tp, Tp[-1] + d1 * e[:, None]]); u = np.r_[-e[::-1], u, u[-1] + e]
tg = np.gradient(Tp[:, [0, 2]], axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1); gy = Tp[:, 1] - CAMH; tree = cKDTree(Tp[:, [0, 2]])
def to_road(X): _, k = tree.query(X[[0, 2]]); return u[k], float((X[[0, 2]] - Tp[k, [0, 2]]) @ nr[k]), gy[k]
obs = {}
for i, fr in enumerate(T):
    for d in fr['det']:
        if d['id'] < 0 or d['s'] < 0.3: continue
        x0, y0, x1, y1 = d['b']; uu = (x0 + x1) / 2; ray = FW[i] + RT[i] * (uu - C['cx']) / C['fx'] - UP[i] * (y1 - C['cy']) / C['fy']
        big = d['c'] in (5, 7); Wr = 2.5 if big else 1.8
        zw = C['fx'] * Wr / max(x1 - x0, 1)                                   # khoảng cách theo bề ngang hộp
        ray_w = FW[i] + RT[i] * (uu - C['cx']) / C['fx']; Xw = P[i] + ray_w * zw
        Xg = None
        if ray[1] < -1e-3 and y1 < C['h'] - 6:
            g = P[i][1] - CAMH
            for _ in range(3): t = (g - P[i][1]) / ray[1]; Xg = P[i] + ray * t; _, _, g = to_road(Xg)
        sw, lw, _ = to_road(Xw); X = Xw
        if Xg is not None:
            sg_, lg, _ = to_road(Xg); zg = (Xg - P[i]) @ FW[i]
            if lw > -6.0 and 2 < zg < 120: X = Xg                                # xe cùng phía dải phân cách: đáy hộp chạm đường thật
        s, lat, _ = to_road(X); hgt = (y1 - y0) * ((X - P[i]) @ FW[i]) / C['fy']
        # giao của tia (qua tâm hộp, nằm ngang) với tim lòng đường chiều ngược lại (lệch −11,1 m): dùng cho xe bên kia dải phân cách
        so = None
        for zz in np.arange(5, 260, 1.0):
            Xo = P[i] + ray_w * zz; s_, l_, _ = to_road(Xo)
            if l_ < -11.1: so = s_; break
        obs.setdefault(d['id'], []).append((i / FPS, s, lat, d['c'], d['s'], d['rgb'], hgt, zw, (X - P[i]) @ FW[i], sw, lw, so if so is not None else np.nan))
LS, LO = [0.0, -4.0], [-9.3, -12.9]; out = []
for tid, o in obs.items():
    o = np.array([[a[0], a[1], a[2], a[6], a[8]] for a in o]); cls = [a[3] for a in obs[tid]]; rgb = np.median(np.array([a[5] for a in obs[tid] if sum(a[5])]), 0) if any(sum(a[5]) for a in obs[tid]) else np.array([180, 180, 180])
    if len(o) < 4: continue
    t, s, lat = o[:, 0], o[:, 1], o[:, 2]
    # xe bên kia dải phân cách: phần dưới bị dải bê tông che nên đáy hộp không phải chỗ bánh chạm đường. Nhận ra nhờ vị trí theo bề ngang hộp: lệch trái quá dải phân cách và lao về phía xe mình
    swa = np.array([a[9] for a in obs[tid]]); lwa = np.array([a[10] for a in obs[tid]])
    if len(t) >= 4:
        kw = np.polyfit(t, swa, 1)[0]
        soa = np.array([a[11] for a in obs[tid]])
        if np.median(lwa) < -5.5 and np.isfinite(soa).sum() >= 3: ok_ = np.isfinite(soa); t, s, lat = t[ok_], soa[ok_], np.full(ok_.sum(), -12.9); o = o[ok_]
    # đường thẳng chống nhiễu: lặp bỏ điểm lệch
    keep = np.ones(len(t), bool)
    for _ in range(3):
        if keep.sum() < 3: break
        k, b = np.polyfit(t[keep], s[keep], 1); res = np.abs(s - (k * t + b)); thr = max(3.0, 2.5 * np.median(res[keep])); keep = res < thr
    if keep.sum() < 3: continue
    k, b = np.polyfit(t[keep], s[keep], 1); zk = o[keep, 4]; nearm = keep & (o[:, 4] < 50); lm = float(np.median(lat[nearm] if nearm.sum() >= 3 else lat[keep])); H = float(np.median(o[keep, 3]))   # vị trí ngang: ưu tiên các lần đo gần (chính xác hơn)
    opp = k < -2 or lm < -6.5 or lm <= -12.8; lanes = LO if opp else LS; ln = int(np.argmin([abs(lm - L) for L in lanes]))
    # vết ngắn hoặc tốc độ phi lý (xe nhỏ ở xa, đo theo bề ngang hộp): dùng tốc độ điển hình trên cao tốc, neo vị trí vào trung vị các lần đo
    if keep.sum() < 10 or abs(k) > 38: k = -24.0 if opp else float(np.clip(k, 20, 36)); b = float(np.median(s[keep] - k * t[keep]))
    if opp and lm > -7: lm = -12.9
    kind = 'truck' if (H > 2.6 or opp) and (7 in cls or 5 in cls) else 'car'
    out.append(dict(id=int(tid), kind=kind, dir='O' if opp else 'S', lane=ln, lat=round(lm, 2), lat_meas=round(lm, 2), rgb=[int(v) for v in rgb], t0=round(float(t[keep].min()), 2), t1=round(float(t[keep].max()), 2), v=round(float(k), 2), b=round(float(b), 2), n=int(keep.sum()), h=round(H, 2),
                    zmin=round(float(o[keep, 4].min()), 1), zmax=round(float(o[keep, 4].max()), 1)))
# Xe chiều ngược lại: bị dải bê tông che gần hết, máy nhận dạng chỉ thấy phần trên trong vài khung với độ tin thấp nên không bám vết được.
# Gom lại bằng tay: mọi lần nhận dạng (kể cả chưa có mã vết) nằm phía sau dải phân cách, nối các lần ở khung liền nhau có vị trí khớp chuyển động ngược chiều.
OD = []
def iou(a, b): ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); I = ix * iy; return I / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - I + 1e-9)
for i, fr in enumerate(T):
    dets = sorted(fr['det'], key=lambda d: -d['s']); uniq = []
    for d in dets:
        if all(iou(d['b'], e['b']) < 0.5 for e in uniq): uniq.append(d)            # một xe bị gán nhiều lớp (xe con/xe tải/xe khách) cùng một hộp: giữ hộp tin cậy nhất
    for d in uniq:
        x0, y0, x1, y1 = d['b']; uu = (x0 + x1) / 2; ray_w = FW[i] + RT[i] * (uu - C['cx']) / C['fx']; ray = FW[i] + RT[i] * (uu - C['cx']) / C['fx'] - UP[i] * (y1 - C['cy']) / C['fy']
        Wr = 2.5 if d['c'] in (5, 7) else 1.8; zw = C['fx'] * Wr / max(x1 - x0, 1); _, lw, _ = to_road(P[i] + ray_w * zw); lg = 0
        if ray[1] < -1e-3:
            g = P[i][1] - CAMH
            for _ in range(3): tt_ = (g - P[i][1]) / ray[1]; Xg = P[i] + ray * tt_; _, lg, g = to_road(Xg)
        if not (lg < -5.3 or lw < -5.0) or uu > C['cx'] + 60: continue
        so = None
        for zz in np.arange(5, 300, 1.0):
            s_, l_, _ = to_road(P[i] + ray_w * zz)
            if l_ < -11.1: so = s_; break
        if so is not None: OD.append((i / FPS, so, d['c'], d['s'], d['rgb'], i, 0.3 if x0 <= 2 else (y1 - y0) / max(x1 - x0, 1)))
groups = []
for o_ in sorted(OD, key=lambda q: q[0]):
    best = None
    for g in groups:
        tl, sl = g[-1][0], g[-1][1]; dt_ = o_[0] - tl
        if 0 < dt_ <= 0.51 and abs(o_[1] - (sl - 25 * dt_)) < 30: best = g
    (best.append(o_) if best else groups.append([o_]))
used_ids = set()
for g in groups:
    t_ = np.array([q[0] for q in g]); s_ = np.array([q[1] for q in g]); k = np.polyfit(t_, s_, 1)[0] if len(g) >= 4 else -24.0
    if not -40 < k < -12: k = -24.0
    b = float(np.median(s_ - k * t_)); cls = [q[2] for q in g]; rgbs = [q[4] for q in g if sum(q[4])]; rgb = np.median(np.array(rgbs), 0).astype(int).tolist() if rgbs else [200, 200, 200]
    kind = 'truck' if np.median([q[6] for q in g]) > 0.45 else 'car'   # phần nhô trên dải phân cách: xe tải cao (hộp gần vuông), xe con thấp (hộp dẹt)
    out.append(dict(id=10000 + len(out), kind=kind, dir='O', lane=1 if kind == 'truck' else 0, lat=-12.9 if kind == 'truck' else -9.3, lat_meas=None, rgb=rgb, t0=round(float(t_.min()), 2), t1=round(float(t_.max()), 2), v=round(float(k), 2), b=round(b, 2), n=len(g), h=0, zmin=0, zmax=0, frames=[q[5] for q in g]))
# cổng hợp lý: vết cùng chiều chạy dưới 40 km/h trên cao tốc gần như chắc là vật đứng yên bị nhận nhầm (giá long môn, biển báo trên cao);
# vết ngược chiều có mã mà tốc độ khớp được dưới 30 km/h là khớp hỏng (xe bị dải phân cách che), để nhóm gom tay bên dưới đảm nhận
bad = [r for r in out if r['id'] < 10000 and ((r['dir'] == 'S' and r['v'] * 3.6 < 40) or (r['dir'] == 'O' and abs(r['v']) * 3.6 < 30))]
if bad: print('bỏ vết phi lý:', ', '.join(f"{r['id']} ({r['dir']}, {r['v'] * 3.6:.0f} km/h)" for r in bad))
out = [r for r in out if r not in bad]
# bỏ vết chiều ngược trùng với nhóm vừa gom (vết có mã nhưng cùng thời điểm)
O_new = [r for r in out if r['id'] >= 10000]
out = [r for r in out if r['id'] >= 10000 or not (r['dir'] == 'O' and any(abs(r['t0'] - q['t0']) < 1.5 for q in O_new))]
# màu sơn: video gốc nhuốm xanh lơ và thân xe hay nằm trong bóng. Màu ít bão hoà (dưới 0,35) coi là trắng/xám/đen theo độ sáng; màu rõ thì giữ sắc, nâng sáng
import colorsys
for r in out:
    rr, gg, bb = [v / 255 for v in r['rgb']]; h_, s_, v_ = colorsys.rgb_to_hsv(rr, gg, bb)
    if s_ < 0.35: g_ = min(1.0, v_ * 1.6); r['rgb'] = [int(g_ * 255)] * 3
    else: r['rgb'] = [int(min(1, x * 1.4) * 255) for x in (rr, gg, bb)]

out.sort(key=lambda r: r['t0']); json.dump(dict(fps=FPS, tracks=out), open('viewer/vehicles.json', 'w'), indent=0)
ego_v = np.median(np.diff(cum)) * FPS
print('vết hợp lệ', len(out), '| tốc độ xe mình tv', round(ego_v * 3.6), 'km/h')
for r in out: print(r['id'], r['kind'], r['dir'], 'làn', r['lane'], 'lat', r['lat'], r.get('frames', ''), 'v', round(r['v'] * 3.6), 'km/h', 't', r['t0'], '→', r['t1'], 'n', r['n'], 'z', r['zmin'], '→', r['zmax'], 'cao', r['h'], 'màu', r['rgb'])
