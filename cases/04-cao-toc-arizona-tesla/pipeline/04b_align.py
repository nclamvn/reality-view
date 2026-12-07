"""Căn cảnh COLMAP về hệ mét cho cao tốc. Tỉ lệ mét KHÔNG giả định từ độ cao camera mà ĐO bằng cách khớp hồ sơ góc quay của quỹ đạo (hướng camera theo quãng đường)
với hình học tuyến đường trên OpenStreetMap. Quét tự động độ dài quãng L (theo dải tốc độ hợp lý của loại đường) và điểm bắt đầu A0 trên tuyến,
chọn cặp có sai số góc nhỏ nhất. Đặt L_M, A0 trong case.json để bỏ quét. Lưu ý: ở ca 02 quét cho 2164 m / 220 m (sai số góc 0,95°),
khác cặp chốt tay 2000 m / 190 m tới 8% tỉ lệ; cặp chốt tay khớp kiểm độc lập MapAnything (125,82 m so với 125,79 m) nên ca 02 giữ cặp chốt tay.
Đoạn đường ít cong thì tỉ lệ suy từ hồ sơ góc kém chắc: luôn kiểm bằng cổng tốc độ và, nếu được, MapAnything.
Trục: y lên (trung bình hướng lên của camera), -z = hướng đi ban đầu, gốc dưới chân camera đầu (camera cao 1,45 m, giả định cho cao độ mặt đường)."""
import pycolmap, numpy as np, json, os
CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
L_M, A0 = CFG.get('L_M'), CFG.get('A0'); CAM_H = CFG.get('cam_h', 1.45); FPS = CFG.get('fps', 6); SPEED = CFG.get('scale_from') == 'speed'
r = pycolmap.Reconstruction('work/dataset/sparse'); ims = sorted(r.images.values(), key=lambda i: i.name)
C = np.array([i.projection_center() for i in ims]); Rs = [i.cam_from_world().rotation.matrix() for i in ims]; P = np.array([p.xyz for p in r.points3D.values()])
n0 = np.mean([-R[1] for R in Rs], 0); n0 /= np.linalg.norm(n0)
# hướng lên = pháp tuyến mặt phẳng khớp qua các vị trí camera (quỹ đạo cong 26° nên mặt phẳng xác định rõ); KHÔNG lấy trục lên của camera vì camera chúc xuống vài độ
n = np.linalg.svd(C - C.mean(0))[2][2]; n = n if n @ n0 > 0 else -n;
if CFG.get('up_mode') == 'plane_noroll':   # đường lên cầu cạn trong lúc cong (ca 03: cao 7,7 m trên 511 m) làm mặt phẳng quỹ đạo nghiêng ngang ~10°; camera gắn taplo không nghiêng ngang, nên bỏ thành phần dọc trục ngang của camera
    rx = np.mean([R[0] for R in Rs], 0); rx /= np.linalg.norm(rx); print('bỏ nghiêng ngang', round(float(np.degrees(np.arcsin(np.clip(n @ rx, -1, 1)))), 1), 'độ'); n = n - (n @ rx) * rx; n /= np.linalg.norm(n)
CAM_H_MEAS = None
if CFG.get('up_mode') == 'ground':
    # Hướng lên và chiều cao camera đo từ mặt đường (ca 04: đường gần thẳng nên mặt phẳng qua quỹ đạo không xác định được góc nghiêng ngang).
    # Với mỗi điểm 3D lấy camera gần nhất; hiệu (điểm − camera) của các điểm mặt đường nằm trên một mặt phẳng cách camera đúng bằng chiều cao camera.
    from scipy.spatial import cKDTree
    s0 = (json.load(open('work/speed.json'))['s_m'][-1] if SPEED else CFG.get('L_M', 1000.0)) / np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
    dd, ii = cKDTree(C).query(P); D = (P - C[ii]) * s0; down = -(D @ n0); lat = np.linalg.norm(D + np.outer(down, n0), axis=1); sel = (down > 0.7) & (down < 2.6) & (lat < 9)
    ng, h = n0.copy(), float(np.median(down[sel]))
    for it in range(8):
        r_ = D[sel] @ ng + h; ok = np.abs(r_) < (0.35 if it < 3 else 0.15); Q = D[sel][ok]; A_ = np.c_[Q, np.ones(len(Q))]; w = np.linalg.svd(A_ - 0 * A_.mean(0), full_matrices=False)[2][-1]; nn = w[:3] / np.linalg.norm(w[:3]); hh = w[3] / np.linalg.norm(w[:3])
        if nn @ n0 < 0: nn, hh = -nn, -hh
        ng, h = nn, float(hh); sel = (-(D @ ng) > 0.5) & (-(D @ ng) < 2.8) & (np.linalg.norm(D + np.outer(-(D @ ng), ng), axis=1) < 9)
    print(f'hướng lên theo mặt đường: {int(ok.sum())} điểm, lệch {np.degrees(np.arccos(np.clip(ng @ n, -1, 1))):.1f}° so với mặt phẳng quỹ đạo; camera cao {h:.2f} m (đo)')
    n = ng; CAM_H_MEAS = round(h, 3)
    if CFG.get('cam_h') is None: CAM_H = CAM_H_MEAS
print('camera chúc xuống', round(float(np.degrees(np.arccos(np.clip(n @ n0, -1, 1)))), 1), 'độ so với pháp tuyến quỹ đạo')
Ph = C - np.outer(C @ n, n); seg = np.linalg.norm(np.diff(Ph, axis=0), axis=1); ua = np.r_[0, np.cumsum(seg)] / seg.sum()
if not SPEED: R2 = json.load(open('work/osm/route.json')); xy = np.array(R2['xy']); arc = np.array(R2['arc'])
def heading_profile_err(L, A):   # sai số góc (độ) giữa hướng đi của quỹ đạo SfM và hướng tuyến OSM, sau khi bỏ độ lệch quay chung
    q = np.stack([np.interp(A + ua * L, arc, xy[:, k]) for k in (0, 1)], 1); dq = np.gradient(q, axis=0); to = np.unwrap(np.arctan2(dq[:, 1], dq[:, 0]))
    e1 = np.cross(n, np.array([1.0, 0, 0])) if abs(n[0]) < 0.9 else np.cross(n, np.array([0, 1.0, 0])); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    dp = np.gradient(Ph, axis=0); tt = np.unwrap(np.arctan2(dp @ e2, dp @ e1))
    best = 1e9
    for sg in (1, -1):   # chiều quay của hệ SfM so với bản đồ chưa biết
        d = sg * tt - to; d -= np.median(d); w = slice(5, -5); best = min(best, float(np.degrees(np.sqrt(np.mean(d[w] ** 2)))))
    return best
if SPEED:   # tỉ lệ mét từ tốc độ in trên màn hình (04s_speed_ocr.py): quãng đường thật = tích phân tốc độ
    SP = json.load(open('work/speed.json')); L_M = float(SP['s_m'][-1]); A0 = 0.0
elif L_M is None or A0 is None:
    T_s = (len(C) - 1) / FPS; vlo, vhi = CFG.get('v_kmh', [50, 130]); Ls = np.arange(T_s * vlo / 3.6, T_s * vhi / 3.6, 10.0); best = (1e9, None, None)
    for L in Ls:
        for A in np.arange(0, max(1.0, arc[-1] - L), 5.0):
            e = heading_profile_err(L, A)
            if e < best[0]: best = (e, float(L), float(A))
    err, L_M, A0 = best; turn = np.degrees(np.ptp(np.unwrap(np.arctan2(*np.gradient(np.stack([np.interp(A0 + ua * L_M, arc, xy[:, k]) for k in (1, 0)], 1), axis=0).T))))
    print(f'quét neo OSM: quãng {L_M:.0f} m, bắt đầu {A0:.0f} m trên tuyến, sai số góc {err:.2f}°, tuyến đổi hướng {turn:.0f}° trong quãng (càng cong càng chắc)')
s = L_M / seg.sum()
f = C[20] - C[0]; f -= (f @ n) * n; f /= np.linalg.norm(f); x = np.cross(f, n); Rw = np.stack([x, n, -f])
o = C[0] - CAM_H / s * n
M = np.eye(4); M[:3, :3] = s * Rw; M[:3, 3] = -s * Rw @ o; T = lambda p: (np.c_[p, np.ones(len(p))] @ M.T)[:, :3]
cams = []
for i, R in zip(ims, Rs):
    Rc2w = Rw @ R.T; cams.append(dict(name=i.name, p=[round(float(v), 4) for v in T(np.array([i.projection_center()]))[0]], fwd=[round(float(v), 4) for v in Rc2w[:, 2]], up=[round(float(v), 4) for v in -Rc2w[:, 1]]))
cam = list(r.cameras.values())[0]
def cam_dict(c):   # tham số ống kính theo từng mô hình COLMAP → fx, fy, cx, cy và méo OPENCV (k1, k2, p1, p2)
    p = [float(v) for v in c.params]; m = c.model.name
    if m == 'OPENCV': fx, fy, cx, cy, d = p[0], p[1], p[2], p[3], p[4:8]
    elif m == 'PINHOLE': fx, fy, cx, cy, d = p[0], p[1], p[2], p[3], []
    elif m == 'SIMPLE_RADIAL': fx = fy = p[0]; cx, cy, d = p[1], p[2], [p[3], 0, 0, 0]
    elif m == 'RADIAL': fx = fy = p[0]; cx, cy, d = p[1], p[2], [p[3], p[4], 0, 0]
    elif m == 'SIMPLE_PINHOLE': fx = fy = p[0]; cx, cy, d = p[1], p[2], []
    else: raise SystemExit(f'chưa hỗ trợ mô hình camera {m}')
    return dict(w=c.width, h=c.height, fx=fx, fy=fy, cx=cx, cy=cy, model=m, dist=[round(v, 6) for v in d])
Cm = T(C); Pm = T(P)
# quy chiếu địa lý: khớp quỹ đạo (x, z) với tuyến OSM tại cùng quãng đường (phép quay + tịnh tiến 2D)
a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Cm[:, [0, 2]], axis=0), axis=1))]
if SPEED:   # không có bản đồ: bỏ quy chiếu địa lý; kiểm trôi tỉ lệ dọc quỹ đạo bằng chính tốc độ màn hình
    vs = np.linalg.norm(np.diff(Cm, axis=0), axis=1) * FPS; vo = (np.array(SP['v_ms'])[1:] + np.array(SP['v_ms'])[:-1]) / 2; from scipy.ndimage import gaussian_filter1d as _g; rt = _g(vs, FPS) / _g(vo, FPS)
    print(f'trôi tỉ lệ dọc quỹ đạo (tốc độ SfM / tốc độ màn hình, làm mượt 1 s): {rt.min():.3f}–{rt.max():.3f}, lệch chuẩn {rt.std():.3f}')
    json.dump(dict(gia_dinh=f'tỉ lệ mét từ tốc độ in trên màn hình (quãng {L_M:.0f} m); camera cao {CAM_H} m' + (' (đo từ mặt đường)' if CAM_H_MEAS else ''), M=[[round(float(v), 6) for v in row] for row in M], scale=float(s), fps=FPS, cam_h=CAM_H,
                   cam=cam_dict(cam), frames=cams, points_k=round(len(P) / 1000), geo=dict(rms_m=0.0, scale_drift=[round(float(rt.min()), 3), round(float(rt.max()), 3)]),
                   bbox=[[round(float(v), 2) for v in np.percentile(Pm, 2, 0)], [round(float(v), 2) for v in np.percentile(Pm, 98, 0)]], length_m=round(float(a[-1]), 1)), open('viewer/align.json', 'w'))
    sp = vs * 3.6; print('tỉ lệ', round(s, 2), 'm/đv | quãng', round(a[-1]), 'm | tốc độ km/h tv', np.median(sp).round(0), 'p10-90', np.percentile(sp, [10, 90]).round(0), '| camera y min/max', Cm[:, 1].min().round(1), Cm[:, 1].max().round(1)); raise SystemExit
G = np.stack([np.interp(A0 + a, arc, xy[:, 0]), np.interp(A0 + a, arc, xy[:, 1])], 1); Lq = np.stack([Cm[:, 0], -Cm[:, 2]], 1)
mu1, mu2 = Lq.mean(0), G.mean(0); U, S, Vt = np.linalg.svd((Lq - mu1).T @ (G - mu2)); Rg = (U @ Vt).T; rms = np.sqrt(((Lq - mu1) @ Rg.T + mu2 - G) ** 2).sum(1).mean()
json.dump(dict(gia_dinh=f'tỉ lệ mét đo bằng khớp góc quay quỹ đạo với OpenStreetMap (quãng {L_M:.0f} m); cao độ mặt đường suy từ camera cao {CAM_H} m', M=[[round(float(v), 6) for v in row] for row in M], scale=float(s),
               cam=cam_dict(cam), frames=cams, points_k=round(len(P) / 1000), fps=FPS, cam_h=CAM_H,
               geo=dict(R=Rg.round(6).tolist(), mu_local=mu1.round(3).tolist(), mu_osm=mu2.round(3).tolist(), rms_m=round(float(rms), 2), osm_start_m=A0, lat0=CFG.get('lat0', 10.839051), lon0=CFG.get('lon0', 107.1480506)),
               bbox=[[round(float(v), 2) for v in np.percentile(Pm, 2, 0)], [round(float(v), 2) for v in np.percentile(Pm, 98, 0)]], length_m=round(float(a[-1]), 1)), open('viewer/align.json', 'w'))
sp = np.linalg.norm(np.diff(Cm, axis=0), axis=1) * FPS * 3.6
print('tỉ lệ', round(s, 2), 'm/đv | quãng', round(a[-1]), 'm | tốc độ km/h tv', np.median(sp).round(0), 'p10-90', np.percentile(sp, [10, 90]).round(0), '| lệch quỹ đạo so với OSM RMS', round(float(rms), 1), 'm | camera y min/max', Cm[:, 1].min().round(1), Cm[:, 1].max().round(1))
