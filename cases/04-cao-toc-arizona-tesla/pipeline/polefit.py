"""Tinh chỉnh vị trí một cột đứng (cột đèn, cột điện) bằng chính các khung video: cột là một vạch tối mảnh, thẳng đứng trên nền trời.
Với mỗi ứng viên (s, lat) trong một ô quanh vị trí thô, chiếu đoạn thẳng đứng của cột vào mọi khung thấy nó và lấy trung bình độ "vạch tối" ở đó;
chỗ đúng là nơi các tia nhìn từ nhiều khung cắt nhau nên điểm cao nhất."""
import numpy as np, cv2
from camproj import *
SM = cv2.imread('pipeline/static_mask.png', 0) > 127
_cache = {}
def resp(i):
    """độ "vạch tối mảnh" (uint8) của khung i, lấy lớn nhất qua bốn bề ngang 2–8 điểm ảnh; 255 ở dưới chân trời, trên lớp phủ, trên xe"""
    if i not in _cache:
        g = cv2.blur(cv2.cvtColor(img(i), cv2.COLOR_BGR2GRAY).astype(np.float32), (1, 7)); val = SM & (mask(i) > 127)
        hz = int(CY - FX * FW[i][1] / np.hypot(FW[i][0], FW[i][2])) - 4; val[hz:] = False
        r = np.max([np.maximum(np.minimum(np.roll(g, w, 1), np.roll(g, -w, 1)) - g, 0) for w in (2, 3, 5, 8)], 0); r = np.clip(r, 0, 254); r[~val] = 255; _cache[i] = r.astype(np.uint8)   # 255 = không dùng được
    return _cache[i]
def score(S, L, hs, frames, zr=(15, 220)):
    """S, L: mảng ứng viên; hs: các độ cao lấy mẫu; trả về (điểm trung bình, số khung)"""
    S = np.asarray(S, float); L = np.asarray(L, float); acc = np.zeros(len(S)); cnt = np.zeros(len(S))
    base = road2world(S, L, 0 * S)
    for i in frames:
        d = base - P[i]; z = d @ FW[i]; ok = (z > zr[0]) & (z < zr[1])
        if not ok.any(): continue
        sc = np.zeros(len(S)); nv = np.zeros(len(S)); r = resp(i)
        for h in hs:
            dd = d + np.array([0, h, 0]); zh = np.maximum(dd @ FW[i], 1e-3); u = np.round(CX + FX * (dd @ RT[i]) / zh).astype(int); v = np.round(CY - FX * (dd @ UP[i]) / zh).astype(int)
            m = ok & (u > 9) & (u < W - 9) & (v >= 0) & (v < H); x = r[v[m], u[m]].astype(float); ok2 = x < 255; mi = np.flatnonzero(m)[ok2]; sc[mi] += x[ok2]; nv[mi] += 1
        g = nv >= 2; acc[g] += sc[g] / nv[g]; cnt[g] += 1
    return acc / np.maximum(cnt, 1), cnt
def refine(s0, l0, hs, rad=(6, 6), step=0.25, frames=None, mincnt=8):
    frames = range(len(F)) if frames is None else frames
    gs = np.arange(s0 - rad[0], s0 + rad[0] + 1e-6, step); gl = np.arange(l0 - rad[1], l0 + rad[1] + 1e-6, step); SS, LL = np.meshgrid(gs, gl, indexing='ij')
    sc, cnt = score(SS.ravel(), LL.ravel(), hs, frames); sc[cnt < mincnt] = 0; k = int(np.argmax(sc)); return SS.ravel()[k], LL.ravel()[k], sc[k], int(cnt[k]), sc.reshape(SS.shape)
