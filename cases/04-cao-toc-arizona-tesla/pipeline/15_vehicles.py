"""Xe thật trong video → toạ độ 3D theo thời gian (vehicles.json cho trang xem). Không sinh thêm xe nào.
Mỗi lần nhận dạng: điểm giữa đáy hộp là chỗ bánh chạm đường → tia từ camera cắt mặt đường (cao độ đúng chỗ đó). Xe bên kia dải phân cách bị dải bê tông che phần dưới,
nên dùng bề ngang hộp (xe con 1,8 m, xe tải/khách 2,5 m) để suy khoảng cách. Mỗi vết: khớp quãng đường theo thời gian bằng đường thẳng chống nhiễu → tốc độ thật,
dấu tốc độ cho biết cùng chiều hay ngược chiều; vị trí ngang lấy trung vị rồi gán vào làn gần nhất."""
import json, numpy as np
from scipy.spatial import cKDTree
A = json.load(open('viewer/align.json')); C = A['cam']; F = A['frames']; RJ = json.load(open('viewer/road.json')); import os; T = json.load(open(os.environ.get('TR', 'work/seg/tracks_rtdetr.json'))); FPS = A.get('fps', 6); CAMH = A.get('cam_h', 1.45)
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
# hình học ngang của tuyến: MED = mép trái lòng đường mình (chân dải phân cách giữa), lấy từ case.json hoặc trung vị đo được ở road.json; LW = bề rộng làn
VMIN, VMAX = CFG.get('vehicle_v_ms', [20.0, 36.0])   # khoảng tốc độ xe cùng chiều khi vết quá ngắn để khớp (m/s); ca 02: 72–130 km/h
VS_MIN_KMH = CFG.get('min_vehicle_kmh', 40)   # vết cùng chiều chậm hơn mức này là vật đứng yên nhận nhầm; đường đông, chạy chậm thì hạ xuống
MED = float(CFG.get('median_lat', np.median(RJ['lo']))); HI = float(np.median(RJ['hi'])); LW = float(CFG.get('lane_w', 3.75))
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F]); RT = np.cross(FW, UP)
cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, [0, 2]], axis=0), axis=1))]; u = np.arange(0, cum[-1], 0.25); Tp = np.stack([np.interp(u, cum, P[:, k]) for k in range(3)], 1)
# kéo dài quỹ đạo 300 m về hai đầu (thẳng theo hướng đầu/cuối) để xe ở xa phía trước điểm cuối vẫn có toạ độ quãng đường đúng
d0 = Tp[0] - Tp[40]; d0 /= np.linalg.norm(d0[[0, 2]]); d1 = Tp[-1] - Tp[-41]; d1 /= np.linalg.norm(d1[[0, 2]]); e = np.arange(0.25, 300, 0.25)
Tp = np.vstack([Tp[0] + d0 * e[::-1, None], Tp, Tp[-1] + d1 * e[:, None]]); u = np.r_[-e[::-1], u, u[-1] + e]
tg = np.gradient(Tp[:, [0, 2]], axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); nr = np.stack([-tg[:, 1], tg[:, 0]], 1); gy = Tp[:, 1] - CAMH; tree = cKDTree(Tp[:, [0, 2]])
def to_road(X): _, k = tree.query(X[[0, 2]]); return u[k], float((X[[0, 2]] - Tp[k, [0, 2]]) @ nr[k]), gy[k]
KDT = 0.5; obs = {}; EVI = {}; EV_OUT = {}   # EVI: bằng chứng ảnh (khung, hộp, độ tin) cho tờ kiểm tay tools/vehicle_sheet.py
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
            if lw > MED + 0.3 and 2 < zg < 120: X = Xg                                # xe cùng phía dải phân cách: đáy hộp chạm đường thật
        s, lat, _ = to_road(X); hgt = (y1 - y0) * ((X - P[i]) @ FW[i]) / C['fy']
        if CFG.get('lat_edge') and X is Xg:   # vị trí ngang theo mép ngoài của đuôi xe thay cho tâm hộp: xe lệch sang bên thì hộp gồm cả sườn xe chạy về điểm tụ, tâm hộp kéo xe về phía tim đường (xe tải bên phải đo ra 2,4 m, chạm vào xe mình)
            clip = x0 <= 3 or x1 >= C['w'] - 3; side = 1 if x0 > C['cx'] else -1 if x1 < C['cx'] else 0
            if clip and (x1 - x0) > 0.25 * C['w']: lat = np.nan   # hộp lớn bị mép khung cắt: không biết mép ngoài, bỏ số đo ngang của lần này
            elif side and not clip:
                xe = x1 if side > 0 else x0; re = FW[i] + RT[i] * (xe - C['cx']) / C['fx'] - UP[i] * (y1 - C['cy']) / C['fy']; Xe = P[i] + re * ((Xg - P[i])[1] / re[1]); lat = to_road(Xe)[1] - side * Wr / 2
        # giao của tia (qua tâm hộp, nằm ngang) với tim lòng đường chiều ngược lại (lệch −11,1 m): dùng cho xe bên kia dải phân cách
        so = None
        for zz in np.arange(5, 260, 1.0):
            Xo = P[i] + ray_w * zz; s_, l_, _ = to_road(Xo)
            if l_ < MED - 4.8: so = s_; break
        EVI.setdefault(d['id'], []).append((i, d['b'], d['s'])); obs.setdefault(d['id'], []).append((i / FPS, s, lat, d['c'], d['s'], d['rgb'], hgt, zw, (X - P[i]) @ FW[i], sw, lw, so if so is not None else np.nan))
LS = sorted([k * LW for k in range(-6, 7) if MED + 1.6 <= k * LW <= HI - 1.6] or [0.0], key=lambda x: (abs(x), x)); LO = [round(MED - 3.0, 2), round(MED - 6.6, 2)]; out = []   # làn mình trước, rồi làn trái, làn phải
for tid, o in obs.items():
    o = np.array([[a[0], a[1], a[2], a[6], a[8], a[10]] for a in o]); cls = [a[3] for a in obs[tid]]; rgb = np.median(np.array([a[5] for a in obs[tid] if sum(a[5])]), 0) if any(sum(a[5]) for a in obs[tid]) else np.array([180, 180, 180])
    if len(o) < 4: continue
    t, s, lat = o[:, 0], o[:, 1], o[:, 2]
    # xe bên kia dải phân cách: phần dưới bị dải bê tông che nên đáy hộp không phải chỗ bánh chạm đường. Nhận ra nhờ vị trí theo bề ngang hộp: lệch trái quá dải phân cách và lao về phía xe mình
    swa = np.array([a[9] for a in obs[tid]]); lwa = np.array([a[10] for a in obs[tid]])
    if len(t) >= 4:
        kw = np.polyfit(t, swa, 1)[0]
        soa = np.array([a[11] for a in obs[tid]])
        if np.median(lwa) < MED + 0.8 and np.isfinite(soa).sum() >= 3: ok_ = np.isfinite(soa); t, s, lat = t[ok_], soa[ok_], np.full(ok_.sum(), -12.9); o = o[ok_]
    # đường thẳng chống nhiễu: lặp bỏ điểm lệch
    keep = np.ones(len(t), bool)
    for _ in range(3):
        if keep.sum() < 3: break
        k, b = np.polyfit(t[keep], s[keep], 1); res = np.abs(s - (k * t + b)); thr = max(3.0, 2.5 * np.median(res[keep])); keep = res < thr
    if keep.sum() < 3: continue
    k, b = np.polyfit(t[keep], s[keep], 1); zk = o[keep, 4]; nearm = keep & (o[:, 4] < 50); lm = float(np.nanmedian(lat[nearm] if np.isfinite(lat[nearm]).sum() >= 3 else lat[keep])) if np.isfinite(lat[keep]).any() else float(np.sign(np.nanmedian(o[keep, 5])) * LW); H = float(np.median(o[keep, 3]))   # vị trí ngang: ưu tiên các lần đo gần (chính xác hơn)
    opp = k < -2 or lm < MED - 0.2 or lm <= MED - 6.5; lanes = LO if opp else LS; ln = int(np.argmin([abs(lm - L) for L in lanes]))
    # vết ngắn hoặc tốc độ phi lý (xe nhỏ ở xa, đo theo bề ngang hộp): dùng tốc độ điển hình trên cao tốc, neo vị trí vào trung vị các lần đo
    k_raw = float(k)   # tốc độ khớp được trước khi thay bằng giá trị điển hình: dùng cho cổng vật đứng yên
    if keep.sum() < 10 or abs(k) > VMAX + 2: k = -24.0 if opp else float(np.clip(k, VMIN, VMAX)); b = float(np.median(s[keep] - k * t[keep]))
    if opp and lm > MED - 0.7 and not CFG.get('free_lat'): lm = LO[1]   # free_lat (ca 04): không có dải bê tông giữa gần xe, đáy hộp của xe ngược chiều chạm đường thật → giữ vị trí ngang đo được
    big_frac = np.mean([c_ in (5, 7) for c_ in cls]); kind = 'truck' if big_frac >= 0.4 or ((H > 2.6 or opp) and big_frac > 0) else 'car'   # đa số lần nhận dạng là xe tải/khách thì là xe tải
    lat_out = lm
    if kind == 'truck' and H > CFG.get('semi_min_h', 99): kind = 'semi'   # hộp cao trên ngưỡng (ca 04: 3,5 m): xe đầu kéo với rơ-moóc thùng, trang xem dựng mẫu dài 21,6 m
    if CFG.get('clamp_lat') and not opp and not (MED + 0.9 <= lm <= HI - 0.9): lat_out = LS[ln]   # đo ngang lệch ra ngoài lòng đường (xe xa, cầu cạn nghiêng): đặt vào làn gần nhất, giữ số đo ở lat_meas
    out.append(dict(id=int(tid), kind=kind, dir='O' if opp else 'S', lane=ln, lat=round(lat_out, 2), lat_meas=round(lm, 2), rgb=[int(v) for v in rgb], t0=round(float(t[keep].min()), 2), t1=round(float(t[keep].max()), 2), v=round(float(k), 2), b=round(float(b), 2), n=int(keep.sum()), h=round(H, 2),
                    zmin=round(float(o[keep, 4].min()), 1), zmax=round(float(o[keep, 4].max()), 1), smax=round(float(max(a[4] for a in obs[tid])), 3), k_raw=round(k_raw, 2)))
    EV_OUT[int(tid)] = EVI[tid]
    if CFG.get('veh_curve'):   # trang xem cho xe chạy tiếp trước và sau quãng nhận dạng. Chỉ đáng tin khi xe vào hoặc ra khỏi khung ở gần (vượt lên từ bên cạnh, bị mình vượt): 6 s. Xe hiện ra hay mất hút ở xa (quá nhỏ, bị che) thì chỉ 0,5 s, kẻo ngoại suy đặt nó đè lên xe mình
        zo = o[keep, 4][np.argsort(t[keep])]; out[-1].update(pre=6.0 if np.median(zo[:5]) < 25 else 0.5, post=6.0 if np.median(zo[-5:]) < 25 else 0.5)
    if CFG.get('veh_curve') and not opp and keep.sum() >= 24:   # xe tăng giảm tốc, đổi làn (ca 04: cả dòng xe tăng tốc sau chỗ nhập làn): đường thẳng lệch tới hàng chục mét giữa vết → khớp đường cong trơn theo nút 0,5 s
        tk = np.arange(t[keep].min(), t[keep].max() + KDT, KDT); sig = np.maximum(0.4, zk ** 2 / (C['fy'] * CAMH) * 1.5); w0 = 1 / sig ** 2; uu_ = (t[keep] - tk[0]) / KDT; i0 = np.clip(np.floor(uu_).astype(int), 0, len(tk) - 2); fr_ = uu_ - i0
        Aw = np.zeros((keep.sum(), len(tk))); Aw[np.arange(keep.sum()), i0] = 1 - fr_; Aw[np.arange(keep.sum()), i0 + 1] = fr_; D2 = np.diff(np.eye(len(tk)), 2, axis=0)
        def smooth(y, lam):
            w = w0.copy()
            for _ in range(4): x = np.linalg.solve(Aw.T @ (Aw * w[:, None]) + lam * D2.T @ D2 + 1e-6 * np.eye(len(tk)), Aw.T @ (w * y)); r_ = np.abs(Aw @ x - y) / sig; w = w0 / np.maximum(1, r_ / 2.0)
            return x
        ss = smooth(s[keep], 30.0); lk = lat[keep]; okl = np.isfinite(lk); w0 = np.where(okl, w0, 0.0); ls = smooth(np.where(okl, lk, 0.0), 200.0) if okl.sum() >= 6 else np.full(len(tk), lm); vk = np.diff(ss) / KDT
        if len(tk) >= 4 and vk.min() > 2.0 and vk.max() < VMAX + 12: out[-1].update(kt0=round(float(tk[0]), 2), kdt=KDT, ss=[round(float(v_), 2) for v_ in ss], ls=[round(float(v_), 2) for v_ in ls], lat=round(float(np.median(ls)), 2))
# Xe chiều ngược lại: bị dải bê tông che gần hết, máy nhận dạng chỉ thấy phần trên trong vài khung với độ tin thấp nên không bám vết được.
# Gom lại bằng tay: mọi lần nhận dạng (kể cả chưa có mã vết) nằm phía sau dải phân cách, nối các lần ở khung liền nhau có vị trí khớp chuyển động ngược chiều.
OD = []
if not CFG.get('opposite_group', True): T_OD = []   # ca không có dải bê tông che xe ngược chiều: bỏ bước gom tay (nó sẽ bắt nhầm xe cùng chiều phía trước khi đường cong)
else: T_OD = T
def iou(a, b): ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); I = ix * iy; return I / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - I + 1e-9)
for i, fr in enumerate(T_OD):
    dets = sorted(fr['det'], key=lambda d: -d['s']); uniq = []
    for d in dets:
        if all(iou(d['b'], e['b']) < 0.5 for e in uniq): uniq.append(d)            # một xe bị gán nhiều lớp (xe con/xe tải/xe khách) cùng một hộp: giữ hộp tin cậy nhất
    for d in uniq:
        x0, y0, x1, y1 = d['b']; uu = (x0 + x1) / 2; ray_w = FW[i] + RT[i] * (uu - C['cx']) / C['fx']; ray = FW[i] + RT[i] * (uu - C['cx']) / C['fx'] - UP[i] * (y1 - C['cy']) / C['fy']
        Wr = 2.5 if d['c'] in (5, 7) else 1.8; zw = C['fx'] * Wr / max(x1 - x0, 1); _, lw, _ = to_road(P[i] + ray_w * zw); lg = 0
        if ray[1] < -1e-3:
            g = P[i][1] - CAMH
            for _ in range(3): tt_ = (g - P[i][1]) / ray[1]; Xg = P[i] + ray * tt_; _, lg, g = to_road(Xg)
        if not (lg < MED + 1.0 or lw < MED + 1.3) or uu > C['cx'] + 60: continue
        so = None
        for zz in np.arange(5, 300, 1.0):
            s_, l_, _ = to_road(P[i] + ray_w * zz)
            if l_ < MED - 4.8: so = s_; break
        if so is not None: OD.append((i / FPS, so, d['c'], d['s'], d['rgb'], i, 0.3 if x0 <= 2 else (y1 - y0) / max(x1 - x0, 1), d['b']))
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
    k_raw = float(np.polyfit(t_, s_, 1)[0]) if len(g) >= 3 and np.ptp(t_) > 0 else float('nan')
    if not -40 < k < -12: k = -24.0
    b = float(np.median(s_ - k * t_)); cls = [q[2] for q in g]; rgbs = [q[4] for q in g if sum(q[4])]; rgb = np.median(np.array(rgbs), 0).astype(int).tolist() if rgbs else [200, 200, 200]
    kind = 'truck' if np.median([q[6] for q in g]) > 0.45 else 'car'   # phần nhô trên dải phân cách: xe tải cao (hộp gần vuông), xe con thấp (hộp dẹt)
    out.append(dict(id=10000 + len(out), kind=kind, dir='O', lane=1 if kind == 'truck' else 0, lat=LO[1] if kind == 'truck' else LO[0], lat_meas=None, rgb=rgb, t0=round(float(t_.min()), 2), t1=round(float(t_.max()), 2), v=round(float(k), 2), b=round(b, 2), n=len(g), h=0, zmin=0, zmax=0, frames=[q[5] for q in g], k_raw=round(k_raw, 2) if k_raw == k_raw else None, smax=round(float(max(q[3] for q in g)), 3)))
    EV_OUT[out[-1]['id']] = [(q[5], q[7], q[3]) for q in g]
# cổng hợp lý: vết cùng chiều chạy dưới 40 km/h trên cao tốc gần như chắc là vật đứng yên bị nhận nhầm (giá long môn, biển báo trên cao);
# vết ngược chiều có mã mà tốc độ khớp được dưới 30 km/h là khớp hỏng (xe bị dải phân cách che), để nhóm gom tay bên dưới đảm nhận
bad = [r for r in out if r['id'] < 10000 and ((r['dir'] == 'S' and r['v'] * 3.6 < VS_MIN_KMH) or (r['dir'] == 'O' and abs(r['v']) * 3.6 < 30))]
VLR = CFG.get('veh_lat_range')   # ca 04: chỉ phát lại xe trên phần đường đã dựng mặt (dải ảnh ghép), cùng chiều, tốc độ khớp được nằm trong khoảng hợp lý và đủ veh_min_n lần nhận dạng. Bên trái sau hộ lan là đường khác (xe chạy ngang, ngược chiều), không dựng mặt đường nên không đặt xe lên đó
if VLR: bad += [r for r in out if r not in bad and (r['dir'] == 'O' or not VLR[0] <= r['lat'] <= VLR[1] or not VMIN - 2 <= r['k_raw'] <= VMAX + 2 or r['n'] < CFG.get('veh_min_n', 6))]
if bad: print('bỏ vết phi lý:', ', '.join(f"{r['id']} ({r['dir']}, {r['v'] * 3.6:.0f} km/h)" for r in bad))
out = [r for r in out if r not in bad]
# bỏ vết chiều ngược trùng với nhóm vừa gom (vết có mã nhưng cùng thời điểm)
O_new = [r for r in out if r['id'] >= 10000]
out = [r for r in out if r['id'] >= 10000 or not (r['dir'] == 'O' and any(abs(r['t0'] - q['t0']) < 1.5 for q in O_new))]

# ── Cổng bằng chứng: chỉ phát lại xe có bằng chứng chắc. Thà thiếu một xe thật còn hơn vẽ một xe không có (người xem nhận ra ngay).
# (1) đủ số lần nhận dạng và có ít nhất một lần nhận dạng tin cậy
MIN_N, MIN_S = int(os.environ.get('VEH_MIN_N', 6)), float(os.environ.get('VEH_MIN_S', 0.5))
MIN_H = int(os.environ.get('VEH_MIN_H', 10))   # (1b) hộp cao nhất phải ≥ 10 điểm ảnh: nhỏ hơn thì mắt người cũng không xác nhận được là xe
weak = [r for r in out if len(EV_OUT.get(r['id'], [])) < MIN_N or r.get('smax', 0) < MIN_S or max((b_[3] - b_[1] for _, b_, _ in EV_OUT.get(r['id'], [])), default=0) < MIN_H]
# (2) trùng: hai "xe" cùng chiếm một chỗ trên ảnh ở cùng khung (một xe bị tách thành vết bám và nhóm gom tay, hoặc hộp gộp hai xe) → giữ xe có bằng chứng mạnh hơn
DSR = CFG.get('dup_size_ratio')   # đường đông, nhiều xe nối đuôi cùng làn (ca 04): hai hộp thẳng hàng nhưng cỡ khác hẳn là hai xe, xe gần và xe xa; chỉ coi là trùng khi bề ngang hộp lệch dưới DSR lần
def ev_map(r): return {i_: b_ for i_, b_, _ in EV_OUT.get(r['id'], [])}
def box_iou(a, b): ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); I = ix * iy; return I / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - I + 1e-9)
cand = sorted([r for r in out if r not in weak], key=lambda r: -len(EV_OUT.get(r['id'], [])) * r.get('smax', 0)); dup = []; kept_ = []
for r in cand:
    m = ev_map(r)
    for q in kept_:
        mq = ev_map(q); sh = [f_ for f_ in m if f_ in mq]
        if sh and np.mean([box_iou(m[f_], mq[f_]) > 0.2 or (abs((m[f_][0] + m[f_][2]) / 2 - (mq[f_][0] + mq[f_][2]) / 2) < 0.5 * (m[f_][2] - m[f_][0]) and (not DSR or 1 / DSR < (m[f_][2] - m[f_][0]) / max(mq[f_][2] - mq[f_][0], 1) < DSR)) for f_ in sh]) > 0.5: dup.append((r, q['id'])); break
    else: kept_.append(r)
for r, qid in dup:   # bản trùng nhận ra xe tải thì bản giữ lại cũng là xe tải (xe tải ngược chiều thường bị nhóm gom tay coi là xe con khi chỉ thấy nóc; xe tải cùng chiều có vết đứt)
    q = next(x for x in kept_ if x['id'] == qid)
    same_vehicle = (r['dir'] == 'O' and q['dir'] == 'O') or (r['dir'] == 'S' and q['dir'] == 'S' and r['t1'] > q['t1'] + 1.0)   # trùng ngược chiều, hoặc vết cùng chiều nối tiếp
    if same_vehicle and r['kind'] == 'truck' and q['kind'] == 'car':
        q['kind'] = 'truck'
        if q['dir'] == 'O': q['lane'] = 1; q['lat'] = LO[1]
dup_ids = {r['id'] for r, _ in dup}
# hai vết cùng chiều của một xe (bộ bám vết đứt rồi nối lại): giữ phần không chồng lấn của vết yếu hơn để xe không biến mất giữa chừng
for r, qid in dup:
    q = next(x for x in kept_ if x['id'] == qid)
    if r['dir'] == 'S' and q['dir'] == 'S' and r['t1'] > q['t1'] + 1.0:
        r['t0'] = q['t1']; r['b'] = round(q['b'] + q['v'] * q['t1'] - r['v'] * r['t0'], 2); r['lat'] = q['lat']   # nối liền vị trí lúc bàn giao, không nhảy
        kept_.append(r); dup_ids.discard(r['id'])
print('cổng bằng chứng: yếu', [r['id'] for r in weak], '| trùng', [(r['id'], q) for r, q in dup if r['id'] in dup_ids], '| nối tiếp', [r['id'] for r, _ in dup if r['id'] not in dup_ids])
# (4) duyệt tay: pipeline/vehicles_review.json {"bo": {"<mã>": "lý do"}} cho trường hợp ba cổng trên chưa bắt được (xem tools/vehicle_sheet.py)
REV = json.load(open('pipeline/vehicles_review.json')) if os.path.exists('pipeline/vehicles_review.json') else {'bo': {}}
rev = [r['id'] for r in kept_ if str(r['id']) in REV.get('bo', {})]
if rev: print('bỏ theo duyệt tay:', rev)
out = [r for r in kept_ if str(r['id']) not in REV.get('bo', {})]
# "sua": đặt lại quỹ đạo một xe theo số đo tay trên khung hình, khi hộp nhận dạng không cho biết xe nằm đâu (xe dài chạy kèm bên, hộp bị mép khung cắt).
# Mỗi mốc [giây, tâm xe trước camera bao nhiêu mét, lệch ngang tâm xe]; nội suy thành nút 0,5 s. cref=1: toạ độ là TÂM xe (trang xem không cộng nửa chiều dài)
for tid, e in REV.get('sua', {}).items():
    r = next((x for x in out if str(x['id']) == tid), None)
    if r is None: continue
    K = np.array(e['moc'], float); tk = np.arange(K[0, 0], K[-1, 0] + 1e-6, KDT); se = np.interp(tk * FPS, np.arange(len(cum)), cum)
    r.update(kt0=float(tk[0]), kdt=KDT, ss=[round(float(v_), 2) for v_ in se + np.interp(tk, K[:, 0], K[:, 1])], ls=[round(float(v_), 2) for v_ in np.interp(tk, K[:, 0], K[:, 2])], t0=float(tk[0]), t1=float(tk[-1]), cref=1, kind=e.get('kind', r['kind'])); r['lat'] = float(np.median(r['ls']))
    print('sửa theo duyệt tay: xe', tid, '·', e.get('ly_do', ''))
# màu sơn: video gốc nhuốm xanh lơ và thân xe hay nằm trong bóng. Màu ít bão hoà (dưới 0,35) coi là trắng/xám/đen theo độ sáng; màu rõ thì giữ sắc, nâng sáng
import colorsys
for r in out:
    rr, gg, bb = [v / 255 for v in r['rgb']]; h_, s_, v_ = colorsys.rgb_to_hsv(rr, gg, bb)
    if s_ < 0.35: g_ = min(1.0, v_ * 1.6); r['rgb'] = [int(g_ * 255)] * 3
    else: r['rgb'] = [int(min(1, x * 1.4) * 255) for x in (rr, gg, bb)]

out.sort(key=lambda r: r['t0'])
json.dump({str(r['id']): EV_OUT.get(r['id'], []) for r in out}, open('work/seg/vehicle_evidence.json', 'w'))   # cho tools/vehicle_sheet.py
ego_v = np.median(np.diff(cum)) * FPS
print('vết hợp lệ', len(out), '| tốc độ xe mình tv', round(ego_v * 3.6), 'km/h')
def s_at(r, tt):   # vị trí dọc tuyến của vết r tại giây tt (cùng công thức với trang xem)
    if 'ss' not in r: return r['b'] + r['v'] * tt
    n_ = len(r['ss']) - 1; u_ = (tt - r['kt0']) / r['kdt']; i_ = int(min(max(u_, 0), n_ - 1)); return r['ss'][i_] + (r['ss'][i_ + 1] - r['ss'][i_]) * (u_ - i_)
def lat_at(r, tt):
    if 'ls' not in r: return r['lat']
    n_ = len(r['ls']) - 1; u_ = min(max((tt - r['kt0']) / r['kdt'], 0), n_ - 1e-4); i_ = int(u_); return r['ls'][i_] + (r['ls'][i_ + 1] - r['ls'][i_]) * (u_ - i_)
if CFG.get('veh_curve'):   # một xe bị đổi mã vết giữa chừng (vết này dứt, vết kia bắt đầu trong vòng 1,5 s ở cùng chỗ): gộp hai vết thành MỘT xe với một đường cong liền, cùng mẫu xe và màu của vết dài hơn
    gone = set()
    for r in out:
        while id(r) not in gone:
            q = next((q for q in out if q is not r and id(q) not in gone and r['t0'] < q['t0'] and -1.5 <= q['t0'] - r['t1'] <= 1.5 and abs(s_at(r, max(r['t1'], q['t0'])) - s_at(q, max(r['t1'], q['t0']))) < 8 and abs(lat_at(r, min(r['t1'], q['t0'])) - lat_at(q, min(r['t1'], q['t0']) + 0.01)) < 1.8), None)   # cả hai vết chồng nhau tới 1,5 s (máy bám vết cấp mã mới trước khi bỏ mã cũ)
            if q is None: break
            kt0 = r.get('kt0', r['t0']); ts = kt0 + 0.5 * np.arange(int(np.ceil((q['t1'] - kt0) / 0.5)) + 1); ta, tb = r['t1'], q['t0']
            def bl(f, t):
                if tb < ta:   # chồng nhau: trộn tuyến tính hai vết trong khoảng chồng
                    w = min(max((t - tb) / (ta - tb), 0), 1); return f(r, t) * (1 - w) + f(q, t) * w if tb <= t <= ta else (f(r, t) if t < tb else f(q, t))
                return f(r, t) if t <= ta else f(q, t) if t >= tb else f(r, ta) + (f(q, tb) - f(r, ta)) * (t - ta) / max(tb - ta, 1e-6)
            ss, ls = [round(float(bl(s_at, t)), 2) for t in ts], [round(float(bl(lat_at, t)), 2) for t in ts]; big = r if r['n'] >= q['n'] else q
            print('nối vết', r['id'], '→', q['id'], '(gộp thành một xe, mẫu và màu theo vết', big['id'], ')')
            r.update(kt0=float(kt0), kdt=0.5, ss=ss, ls=ls, t1=q['t1'], post=q.get('post', 6), n=r['n'] + q['n'], kind=big['kind'], rgb=big['rgb'], h=big['h'], zmax=max(r['zmax'], q['zmax']), zmin=min(r['zmin'], q['zmin'])); gone.add(id(q))
    out = [r for r in out if id(r) not in gone]
# Cửa sổ ngoại suy ở hai đầu (case.json veh_edges): video dài LEN giây, trang chiếu trọn 0 → LEN nên
#  - xe đã có mặt từ khung đầu (t0 ≤ 0,2 s) hay còn tới khung cuối (t1 ≥ LEN − 0,2 s) thì chạy tiếp ngoài khoảng đo, không mờ dần giữa màn hình;
#  - xe vượt lên từ phía sau (nhanh hơn xe mình lúc xuất hiện) thì đã chạy sau lưng từ trước: kéo dài phía trước để nó đi vào từ sau camera thay vì hiện ra cách 20 m;
#    xe tụt lại phía sau (chậm hơn lúc biến mất) cũng vậy ở phía sau.
#  - hai xe chồng lên nhau trong phần ngoại suy: rút ngắn phần ngoại suy của xe đó tới trước chỗ chồng.
VE = CFG.get('veh_edges')
if VE:
    LEN_ = (len(F) - 1) / FPS; ego_s = lambda tt: np.interp(tt * FPS, np.arange(len(cum)), cum)
    ego_vat = lambda tt: (ego_s(tt + 0.5) - ego_s(tt - 0.5))
    for r in out:
        v0 = s_at(r, r['t0'] + 0.25) - s_at(r, r['t0'] - 0.25); v1 = s_at(r, r['t1'] + 0.25) - s_at(r, r['t1'] - 0.25)
        if r['t0'] <= 0.2: r['pre'] = max(r.get('pre', 6), VE[0])
        elif v0 * 2 > ego_vat(r['t0']) + 1.0 and s_at(r, r['t0']) - ego_s(r['t0']) < 60: r['pre'] = max(r.get('pre', 6), VE[1])
        if r['t1'] >= LEN_ - 0.2: r['post'] = max(r.get('post', 6), VE[0])
        elif v1 * 2 < ego_vat(r['t1']) - 1.0 and s_at(r, r['t1']) - ego_s(r['t1']) < 60: r['post'] = max(r.get('post', 6), VE[1])
    def occ(r, tt): return s_at(r, tt), lat_at(r, min(max(tt, r['t0']), r['t1']))
    for r in out:
        for q in out:
            if q is r: continue
            for side in ('pre', 'post'):
                ts = np.arange(r['t0'] - r.get('pre', 6), r['t0'], 0.1) if side == 'pre' else np.arange(r['t1'], r['t1'] + r.get('post', 6), 0.1)
                for tt in (ts[::-1] if side == 'pre' else ts):
                    if not (q['t0'] - q.get('pre', 6) <= tt <= q['t1'] + q.get('post', 6)): continue
                    (s1, l1), (s2, l2) = occ(r, tt), occ(q, tt)
                    if abs(s1 - s2) < 6.0 and abs(l1 - l2) < 2.2:
                        new = max(0.3, (r['t0'] - tt - 0.5) if side == 'pre' else (tt - r['t1'] - 0.5)); print('xe', r['id'], 'chồng xe', q['id'], 'ở', round(float(tt), 1), 's → rút', side, round(r.get(side, 6), 1), '→', round(float(new), 1)); r[side] = float(new); break
json.dump(dict(fps=FPS, tracks=out), open('viewer/vehicles.json', 'w'), indent=0)
for r in out: print(r['id'], r['kind'], r['dir'], 'làn', r['lane'], 'lat', r['lat'], r.get('frames', ''), 'v', round(r['v'] * 3.6), 'km/h', 't', r['t0'], '→', r['t1'], 'n', r['n'], 'z', r['zmin'], '→', r['zmax'], 'cao', r['h'], 'màu', r['rgb'])
