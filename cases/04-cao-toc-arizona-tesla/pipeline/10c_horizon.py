#!/usr/bin/env python3
"""Bước 10c: dải chân trời (núi xa, khu nhà rất xa) ghép từ video, vẽ trên một hình trụ đi theo camera như bầu trời.
Với mỗi hướng (góc phương vị so với hướng tuyến trung bình, góc ngẩng), lấy trung vị màu qua mọi khung thấy hướng đó: vật ở xa vài km đứng yên theo hướng
nên giữ nguyên, vật gần (cột, cây, xe) trượt đi theo thị sai nên bị trung vị gạt bỏ. Độ trong suốt: khác màu trời của chính hàng đó thì là núi.
Ra: viewer/horizon.png (RGBA) và trường horizon trong viewer/objects.json."""
import sys, os, json, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__)); from camproj import *
SM = cv2.imread('pipeline/static_mask.png', 0) > 127
CFG = json.load(open('case.json')).get('horizon', {}); AZ = CFG.get('az', 26.0); E0, E1 = CFG.get('el', [-1.2, 5.0]); RES = CFG.get('res', 0.035)
h0 = FW[:, [0, 2]].mean(0); h0 /= np.linalg.norm(h0); fwd = np.array([h0[0], 0, h0[1]]); rgt = np.array([-h0[1], 0, h0[0]])
naz, nel = int(2 * AZ / RES), int((E1 - E0) / RES); az = np.radians(-AZ + (np.arange(naz) + 0.5) * RES); el = np.radians(E1 - (np.arange(nel) + 0.5) * RES)
AZG, ELG = np.meshgrid(az, el); D = (np.cos(ELG)[..., None] * (np.cos(AZG)[..., None] * fwd + np.sin(AZG)[..., None] * rgt) + np.sin(ELG)[..., None] * np.array([0, 1, 0])).reshape(-1, 3)
stack = []
HO = int(os.environ.get('HOLDOUT', 0))
for i in range(0, len(F), 2):
    if HO and i % HO == 0: continue
    z = D @ FW[i]; u = CX + FX * (D @ RT[i]) / np.maximum(z, 1e-3); v = CY - FX * (D @ UP[i]) / np.maximum(z, 1e-3); ok = (z > 0.1) & (u > 1) & (u < W - 2) & (v > 1) & (v < H - 2)
    im = img(i); sm = cv2.remap(im, u.astype(np.float32).reshape(nel, naz), v.astype(np.float32).reshape(nel, naz), cv2.INTER_LINEAR).astype(np.float16)
    ui, vi = np.clip(u.astype(int), 0, W - 1), np.clip(v.astype(int), 0, H - 1); ok &= (mask(i)[vi, ui] > 127) & SM[vi, ui]
    sm = sm.reshape(-1, 3); sm[~ok] = np.nan; stack.append(sm)
st = np.stack(stack); n = np.isfinite(st[..., 0]).sum(0); med = np.nanmedian(st.astype(np.float32), 0); med[n < 6] = np.nan; med = med.reshape(nel, naz, 3)
# màu trời tham chiếu theo từng cột: trung vị dải ngay trên đỉnh núi (góc ngẩng TOP…TOP+0,8°); trời đổi màu theo phương vị (phía mặt trời sáng và ấm hơn)
TOP = CFG.get('top', 1.9); elr = np.degrees(el); lum = np.nanmean(med, 2); ref_rows = (elr > TOP) & (elr < TOP + 0.8)
sky = np.nanmedian(med[ref_rows], 0); sky = np.where(np.isfinite(sky), sky, np.nanmedian(sky, 0)); sky = cv2.GaussianBlur(sky[None].astype(np.float32), (0, 0), 6)[0]
d = np.linalg.norm(np.nan_to_num(med) - sky[None], axis=2); thr = 9 + 12 * np.clip(elr / 1.4, 0, 1)[:, None]; al = np.clip((d - thr) / 10, 0, 1);   # càng cao càng phải khác trời rõ mới tính là núi: bớt vệt mờ của cột, biển còn sót sau trung vị
al[~np.isfinite(lum)] = 0; al[elr > TOP] = 0
al = np.maximum(al, (elr < 0.15)[:, None] * 1.0) * np.clip((elr - E0) / 0.6, 0, 1)[:, None]   # dưới chân trời là đất xa: đục, mờ dần về mép dưới để hoà vào nền đất của cảnh
al *= np.clip((np.degrees(az) + AZ - 1) / 5.0, 0, 1)[None] * np.clip((AZ - 1 - np.degrees(az)) / 5.0, 0, 1)[None] * np.isfinite(lum)        # mờ dần ở hai mép phương vị
al = cv2.GaussianBlur(al.astype(np.float32), (0, 0), 0.8)
col = np.nan_to_num(med, nan=0).astype(np.uint8); m = (al > 0.02).astype(np.uint8); col = np.where(m[..., None] > 0, col, cv2.inpaint(col, 1 - m, 5, cv2.INPAINT_TELEA))
cv2.imwrite('viewer/horizon.png', np.dstack([col, (al * 255).astype(np.uint8)]), [cv2.IMWRITE_PNG_COMPRESSION, 9])
O = json.load(open('viewer/objects.json')); O['horizon'] = dict(az=AZ, el=[E0, E1], h0=[float(h0[0]), float(h0[1])]); json.dump(O, open('viewer/objects.json', 'w'), indent=1)
print('dải chân trời', naz, '×', nel, 'điểm ảnh, phủ', round(float((n > 5).mean()), 2), '→ viewer/horizon.png', os.path.getsize('viewer/horizon.png') // 1024, 'kB')
