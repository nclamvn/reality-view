"""Nướng ảnh cho một tấm phẳng thẳng đứng (biển báo, giá biển, biển quảng cáo) từ chính các khung video.
Tấm phẳng: s = a·lat + b, lat trong [l0, l1], h trong [h0, h1]. Mỗi điểm ảnh của tấm lấy màu từ khung nhìn nó với độ phân giải cao nhất
(gần nhất), bỏ chỗ bị xe hay lớp phủ che. Độ trong suốt: so màu với màu trời của chính khung đó ở cùng hàng ảnh (trời quang, đổi màu theo độ cao),
khác trời thì là vật."""
import os, numpy as np, cv2
from camproj import *
SM = cv2.imread('pipeline/static_mask.png', 0) > 127
_SKY = {}
def sky_of(i):
    if not _SKY:
        import os
        f = 'work/seg/sky_rows.npy'
        if os.path.exists(f): _SKY.update(enumerate(np.load(f)))
        else:
            arr = np.stack([sky_rows(img(k)) for k in range(len(F))]).astype(np.float32); np.save(f, arr); _SKY.update(enumerate(arr))
    return _SKY[i]
def sky_rows(im):
    """màu trời theo từng hàng ảnh: trung vị các điểm sáng, ít bão hoà của hàng đó; hàng thiếu thì nội suy"""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); ok = (hsv[..., 1] < 60) & (hsv[..., 2] > 140) & SM; out = np.full((H, 3), np.nan)
    for r in range(0, H // 2 + 60):
        q = ok[r]
        if q.sum() > 80: out[r] = np.median(im[r][q], 0)
    for c in range(3):
        y = out[:, c]; g = ~np.isnan(y)
        if g.sum() > 5: out[:, c] = np.interp(np.arange(H), np.flatnonzero(g), y[g])
    return out
def bake(a, b, l0, l1, h0, h1, res=0.02, frames=None, zr=(10, 220), key=(16, 42)):
    nl, nh = int((l1 - l0) / res), int((h1 - h0) / res); LT, HT = np.meshgrid(l0 + (np.arange(nl) + 0.5) * res, h1 - (np.arange(nh) + 0.5) * res)
    Xw = road2world(a * LT + b, LT, HT).reshape(-1, 3); best = np.zeros(nl * nh); col = np.zeros((nl * nh, 3), np.float32); alp = np.zeros(nl * nh, np.float32)
    nv = np.zeros(nl * nh, np.float32); no = np.zeros(nl * nh, np.float32)     # số khung nhìn thấy điểm trên nền trời, và số khung thấy nó khác trời
    c0 = road2world([a * (l0 + l1) / 2 + b], [(l0 + l1) / 2], [(h0 + h1) / 2])[0]
    HO = int(os.environ.get('HOLDOUT', 0)); frames = [i for i in (range(len(F)) if frames is None else frames) if not (HO and i % HO == 0)]   # bản giữ khung: không nướng từ khung dùng để chấm
    for i in frames:
        zc = (c0 - P[i]) @ FW[i]
        if not (zr[0] < zc < zr[1]): continue
        u, v, z = project(i, Xw); sc = FX * res / np.maximum(z, 1e-3); ok = (z > 3) & (u > 2) & (u < W - 3) & (v > 2) & (v < H - 3)
        if not ok.any(): continue
        ui, vi = u.astype(int), v.astype(int); mk = mask(i); ok[ok] &= (mk[vi[ok], ui[ok]] > 127) & SM[vi[ok], ui[ok]]
        upd = ok & (sc > best)
        im = img(i); sk = sky_of(i); px = cv2.remap(im, u.astype(np.float32).reshape(nh, nl), v.astype(np.float32).reshape(nh, nl), cv2.INTER_LINEAR).reshape(-1, 3).astype(np.float32)
        d = np.linalg.norm(px - sk[np.clip(vi, 0, H - 1)], axis=1); al = np.clip((d - key[0]) / (key[1] - key[0]), 0, 1)
        hz = CY - FX * FW[i][1] / np.hypot(FW[i][0], FW[i][2]); al[v > hz - 3] = 1      # dưới chân trời không tách được khỏi nền: coi là vật
        sky_ok = ok & (v < hz - 3) & (sc > 0.25); nv[sky_ok] += 1; no[sky_ok] += al[sky_ok]
        best[upd] = sc[upd]; col[upd] = px[upd]; alp[upd] = al[upd]
    ratio = no / np.maximum(nv, 1)   # vật nằm đúng trên tấm: khác trời ở mọi khung; vật ở xa phía sau trượt đi theo thị sai nên chỉ khác trời ở vài khung
    cons = np.clip((ratio - 0.55) / 0.3, 0, 1) * (nv >= 4)
    return col.reshape(nh, nl, 3), alp.reshape(nh, nl), best.reshape(nh, nl), cons.reshape(nh, nl), nv.reshape(nh, nl)
