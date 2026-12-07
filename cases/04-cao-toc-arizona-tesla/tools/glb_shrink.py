"""Thu nhỏ ảnh dán trong tệp .glb (ảnh lớn nhất ≤ MAX điểm ảnh, JPEG nếu không có kênh trong suốt) để trang tải nhẹ. Hình học giữ nguyên.
Dùng: python3 tools/glb_shrink.py vào.glb ra.glb [MAX=512]"""
import json, struct, sys, cv2, numpy as np

src, dst = sys.argv[1], sys.argv[2]; MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 512
b = open(src, 'rb').read(); assert b[:4] == b'glTF'
off = 12; J = None; BIN = b''
while off < len(b):
    ln, ty = struct.unpack('<I4s', b[off:off + 8]); ch = b[off + 8:off + 8 + ln]; off += 8 + ln
    if ty == b'JSON': J = json.loads(ch)
    elif ty == b'BIN\x00': BIN = ch
views = [BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']] for v in J['bufferViews']]
for im in J.get('images', []):
    if 'bufferView' not in im: continue
    k = im['bufferView']; a = cv2.imdecode(np.frombuffer(views[k], np.uint8), cv2.IMREAD_UNCHANGED)
    if a is None: continue
    h, w = a.shape[:2]; s = min(1.0, MAX / max(h, w))
    if s < 1: a = cv2.resize(a, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
    alpha = a.ndim == 3 and a.shape[2] == 4 and (a[..., 3] < 250).any()
    if alpha: ok, enc = cv2.imencode('.png', a); im['mimeType'] = 'image/png'
    else: ok, enc = cv2.imencode('.jpg', a[..., :3] if a.ndim == 3 else a, [cv2.IMWRITE_JPEG_QUALITY, 85]); im['mimeType'] = 'image/jpeg'
    views[k] = enc.tobytes()
out = b''
for v, d in zip(J['bufferViews'], views):
    out += b'\0' * ((-len(out)) % 4); v['byteOffset'] = len(out); v['byteLength'] = len(d); v['buffer'] = 0; out += d
out += b'\0' * ((-len(out)) % 4); J['buffers'] = [{'byteLength': len(out)}]
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
glb = struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\x00') + out
open(dst, 'wb').write(glb); print(f'{src} {len(b) / 1e6:.2f} MB → {dst} {len(glb) / 1e6:.2f} MB')
