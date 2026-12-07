"""Chiếu điểm thế giới (hệ toạ độ trang xem) vào khung video, và đổi qua lại giữa hệ thế giới và hệ đường (s dọc tuyến, lat ngang, h trên mặt đất).
Dùng chung cho bước 08 (dò cột, biển) và 09 (dán ảnh biển)."""
import json, numpy as np, cv2
A = json.load(open('viewer/align.json')); C = A['cam']; F = A['frames']; R = json.load(open('viewer/road.json'))
FX, CX, CY, W, H = C['fx'], C['cx'], C['cy'], C['w'], C['h']
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F])
FW /= np.linalg.norm(FW, axis=1, keepdims=True); RT = np.cross(FW, UP); RT /= np.linalg.norm(RT, axis=1, keepdims=True); UP = np.cross(RT, FW)
CUM = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, [0, 2]], axis=0), axis=1))]
ST = np.array(R['st']); RX, RZ, RNX, RNZ, RY = (np.array(R[k]) for k in ('x', 'z', 'nx', 'nz', 'y'))
def road2world(s, lat, h):
    """s, lat, h (mảng cùng cỡ) → điểm thế giới (n, 3). Ngoài hai đầu tuyến kéo thẳng theo tiếp tuyến."""
    s, lat, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(lat, float), np.asarray(h, float))
    x = np.interp(s, ST, RX); z = np.interp(s, ST, RZ); nx = np.interp(s, ST, RNX); nz = np.interp(s, ST, RNZ); y = np.interp(s, ST, RY)
    for side, i0, i1 in ((s < ST[0], 0, 1), (s > ST[-1], -2, -1)):
        if side.any(): tx, tz = RX[i1] - RX[i0], RZ[i1] - RZ[i0]; L = np.hypot(tx, tz); e = ST[i1] if i1 == -1 else ST[0]; x[side] = RX[i1 if i1 == -1 else 0] + tx / L * (s[side] - e); z[side] = RZ[i1 if i1 == -1 else 0] + tz / L * (s[side] - e)
    return np.stack([x + nx * lat, y + h, z + nz * lat], -1)
def project(i, Xw):
    """khung i, điểm thế giới (..., 3) → (u, v, độ sâu) theo điểm ảnh của ảnh 1600×900"""
    d = Xw - P[i]; z = d @ FW[i]; zz = np.maximum(z, 1e-3); return CX + FX * (d @ RT[i]) / zz, CY - FX * (d @ UP[i]) / zz, z
def img(i): return cv2.imread('work/dataset/images/' + F[i]['name'])
def mask(i): return cv2.imread('work/dataset/masks/' + F[i]['name'].replace('.jpg', '.png'), 0)   # 255 = điểm ảnh dùng được (không xe, không lớp phủ)
def frame_at_s(s): return int(np.clip(np.searchsorted(CUM, s), 0, len(F) - 1))
