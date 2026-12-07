"""Cắt lại ảnh ghép mặt đường và vân dải phân cách thành ô 125 m (≤ 4096 điểm ảnh mỗi ô).
Ô quá rộng bị trình duyệt tự thu nhỏ (mất nét) và vượt giới hạn texture của nhiều điện thoại. Chạy sau 08_road_clean.py và 09_barrier.py (bước 16)."""
from PIL import Image; import json, glob, os
TILE_M = 125.0
def retile(prefix, js):
    J = json.load(open(js)); n_old = J['tiles']; ims = [Image.open(f'{prefix}_{k}.jpg') for k in range(n_old)]
    W = sum(i.width for i in ims); H = ims[0].height; full = Image.new('RGB', (W, H)); x = 0
    for i in ims: full.paste(i, (x, 0)); x += i.width
    res = J.get('res', J.get('res_a')); px = int(round(TILE_M / res)); n = (W + px - 1) // px
    for f in glob.glob(f'{prefix}_*.jpg'): os.remove(f)
    for k in range(n): full.crop((k * px, 0, min(W, (k + 1) * px), H)).save(f'{prefix}_{k}.jpg', quality=92)
    J['tiles'] = n; J['tile_m'] = TILE_M; json.dump(J, open(js, 'w')); print(prefix, f'{W}×{H} điểm ảnh →', n, 'ô ×', px)
retile('viewer/road', 'viewer/road.json')
if os.path.exists('viewer/barrier.json'): retile('viewer/barrier', 'viewer/barrier.json')   # ca không có dải phân cách bê tông (ca 04) thì không có tệp này
