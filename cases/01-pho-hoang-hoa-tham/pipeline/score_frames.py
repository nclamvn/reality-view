import cv2, numpy as np, glob, json
fs = sorted(glob.glob("frames/*.jpg")); sift = cv2.SIFT_create(2000); bf = cv2.BFMatcher()
def load(f): im = cv2.imread(f, 0); return cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA)
sharp, par, inl = [], [], []
prev = None
for f in fs:
    g = load(f); sharp.append(cv2.Laplacian(g, cv2.CV_64F).var()); kp = sift.detectAndCompute(g, None)
    if prev is not None and prev[1] is not None and kp[1] is not None:
        m = [p for p, q in bf.knnMatch(prev[1], kp[1], k=2) if p.distance < 0.75 * q.distance]
        if len(m) >= 30:
            p1 = np.float32([prev[0][x.queryIdx].pt for x in m]); p2 = np.float32([kp[0][x.trainIdx].pt for x in m])
            F, mk = cv2.findFundamentalMat(p1, p2, cv2.FM_RANSAC, 1.0, 0.999); mk = mk.ravel().astype(bool); inl.append(mk.mean())
            H, _ = cv2.findHomography(p1[mk], p2[mk], cv2.RANSAC, 3.0)
            par.append(float(np.median(np.linalg.norm(cv2.perspectiveTransform(p1[mk][None], H)[0] - p2[mk], axis=1))) if H is not None else 0)
        else: par.append(0); inl.append(0)
    prev = kp
sharp = np.array(sharp); par = np.array(par); inl = np.array(inl)
print("khung", len(fs), "thị sai trung vị px", round(float(np.median(par)), 2), "cặp >1.5px", int((par > 1.5).sum()), "/", len(par), "điểm tĩnh", round(float(np.median(inl)), 2), "độ nét trung vị", round(float(np.median(sharp))), "khung nhoè (<40% trung vị)", int((sharp < 0.4 * np.median(sharp)).sum()))
for a, b in [(0, 70), (70, 140), (140, 210), (210, 280)]:
    print(f"  {a/3:.0f}-{b/3:.0f}s thị sai {np.median(par[a:b-1]):.2f} tĩnh {np.median(inl[a:b-1]):.2f} nét {np.median(sharp[a:b]):.0f}")
json.dump(dict(sharp=sharp.tolist(), par=par.tolist(), inl=inl.tolist()), open("frame_scores.json", "w"))
