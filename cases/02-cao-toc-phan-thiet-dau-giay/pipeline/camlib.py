"""Chiếu điểm 3D (hệ mét của align.json) vào điểm ảnh của khung video, có méo ống kính OPENCV (k1, k2, p1, p2) nếu align.json ghi `cam.dist`.
Ảnh video là ảnh còn méo, nên muốn lấy màu đúng chỗ phải áp méo vào toạ độ chuẩn hoá trước khi nhân tiêu cự."""
import numpy as np


def distort(xn, yn, dist):
    if not dist: return xn, yn
    k1, k2, p1, p2 = dist; r2 = xn * xn + yn * yn; rad = 1 + k1 * r2 + k2 * r2 * r2
    return xn * rad + 2 * p1 * xn * yn + p2 * (r2 + 2 * xn * xn), yn * rad + p1 * (r2 + 2 * yn * yn) + 2 * p2 * xn * yn


def project(C, W3, fw, rt, up, use_dist=True):
    """W3: (n,3) điểm trừ vị trí camera. Trả về (px, py, z). y ảnh hướng xuống (up của camera hướng lên)."""
    z = W3 @ fw; zz = np.maximum(z, 0.1); xn = (W3 @ rt) / zz; yn = -(W3 @ up) / zz
    xd, yd = distort(xn, yn, C.get('dist') if use_dist else None)
    return C['fx'] * xd + C['cx'], C['fy'] * yd + C['cy'], z


def undistort_image(img, C):
    """Ảnh video → ảnh pinhole cùng K, để so với ảnh dựng (trang xem dựng bằng camera pinhole)."""
    import cv2
    if not C.get('dist'): return img
    K = np.array([[C['fx'], 0, C['cx']], [0, C['fy'], C['cy']], [0, 0, 1]], float)
    s = img.shape[1] / C['w']; Ks = K.copy(); Ks[:2] *= s
    return cv2.undistort(img, Ks, np.array(C['dist'], float))
