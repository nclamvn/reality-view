"""Tách vật đang chuyển động khỏi vật đứng yên rồi viết mặt nạ cho Brush (dataset/masks/<tên>.png: 255 = dùng, 0 = bỏ qua).
Phép thử đứng yên: chân vật (giữa đáy hộp) chiếu xuống mặt đường y = 0 cho một điểm trên mặt đất. Vật đứng yên sẽ được thấy lại ở đúng điểm đó
trong các khung cách 2 đến 8 khung; vật chuyển động thì không. Người và xe hai bánh có người ngồi: coi là động nếu không chứng minh được đứng yên."""
import pickle, json, numpy as np, cv2, os
A = json.load(open('web/align.json')); C = A['cam']; F = A['frames']; W, H = C['w'], C['h']
det = pickle.load(open('seg/det.pkl', 'rb')); names = [f['name'] for f in F]
P = np.array([f['p'] for f in F]); FW = np.array([f['fwd'] for f in F]); UP = np.array([f['up'] for f in F]); RT = np.cross(FW, UP)
cx, cy = C.get('cx', W / 2), C.get('cy', H / 2)
def ground(i, u, v):
    d = FW[i] + RT[i] * (u - cx) / C['fx'] - UP[i] * (v - cy) / C['fy']
    if d[1] > -1e-3: return None
    t = -P[i][1] / d[1]; return P[i] + t * d if t < 80 else None
def proj(i, X):
    r = X - P[i]; z = r @ FW[i]
    if z < 1.0: return None
    return C['fx'] * (r @ RT[i]) / z + cx, -C['fy'] * (r @ UP[i]) / z + cy, z
G = {}                                   # điểm chân trên mặt đất của từng vật
for i, n in enumerate(names):
    G[i] = [ground(i, (d['b'][0] + d['b'][2]) / 2, d['b'][3]) for d in det.get(n, [])]
os.makedirs('dataset/masks', exist_ok=True); stat = dict(dong=0, tinh=0, khong_ro=0); frac = []
grp = lambda c: 'nguoi' if c == 0 else ('2banh' if c in (1, 3) else 'oto')
for i, n in enumerate(names):
    D = det.get(n, []); mask = np.full((H, W), 255, np.uint8); moving = []
    for j, d in enumerate(D):
        g = G[i][j]; verdict = None
        if g is not None:
            dist = np.linalg.norm(g - P[i]); ok = bad = 0
            for k in (-8, -6, -4, -3, -2, 2, 3, 4, 6, 8):
                q = i + k
                if not 0 <= q < len(names): continue
                pr = proj(q, g)
                if pr is None or not (40 < pr[0] < W - 40 and 0 < pr[1] < H - 10) or pr[2] > 45: continue
                tol = max(1.0, 0.12 * max(dist, pr[2]))
                hit = any(gg is not None and grp(dd['c']) == grp(d['c']) and np.linalg.norm(gg - g) < tol for dd, gg in zip(det.get(names[q], []), G[q]))
                ok += hit; bad += not hit
            if ok + bad >= 2: verdict = 'dong' if bad > ok else 'tinh'
        if verdict is None: verdict = 'khong_ro'
        stat[verdict] += 1; moving.append(verdict == 'dong' or (verdict == 'khong_ro' and d['c'] == 0))
    # xe hai bánh chồng lên một người đang chuyển động thì cũng chuyển động
    ms = [cv2.resize(np.unpackbits(d['m'])[:d['sh'][0] * d['sh'][1]].reshape(d['sh']), (W, H), interpolation=cv2.INTER_NEAREST) for d in D]
    for j, d in enumerate(D):
        if not moving[j] and d['c'] in (1, 3):
            for k2, d2 in enumerate(D):
                if moving[k2] and d2['c'] == 0 and (ms[j] & cv2.dilate(ms[k2], np.ones((9, 9), np.uint8))).sum() > 30: moving[j] = True
    for j in range(len(D)):
        if moving[j]: mask[cv2.dilate(ms[j], np.ones((15, 15), np.uint8)) > 0] = 0
    frac.append((mask == 0).mean()); cv2.imwrite('dataset/masks/' + n[:-4] + '.png', mask)
    if i in (30, 97, 135, 186, 240):
        im = cv2.imread('dataset/images/' + n); ov = im.copy(); ov[mask == 0] = (0, 0, 255); im = cv2.addWeighted(im, 0.5, ov, 0.5, 0)
        for j, d in enumerate(D): cv2.rectangle(im, tuple(map(int, d['b'][:2])), tuple(map(int, d['b'][2:])), (0, 0, 255) if moving[j] else (0, 255, 0), 2)
        cv2.imwrite(f'seg/chk_{i:03d}.jpg', cv2.resize(im, (1000, 534)))
print(stat, 'tỉ lệ điểm ảnh bị che: tb', round(float(np.mean(frac)) * 100, 1), '% cao nhất', round(float(np.max(frac)) * 100, 1), '%')
