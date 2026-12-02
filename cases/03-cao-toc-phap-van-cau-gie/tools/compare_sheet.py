"""Ảnh bằng chứng độ giống: video gốc | ảnh dựng ở đúng tư thế camera thật, cho vài khung của một biến thể đã đo.
Dùng: python3 tools/compare_sheet.py <biến_thể> ra.jpg [khung…]   (sau make measure V=<biến_thể>)"""
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
var, out = sys.argv[1], sys.argv[2]; frames = [int(x) for x in sys.argv[3:]] or [120, 200, 280]
names = sorted(os.listdir('work/dataset/images')); S = json.load(open('work/cmp/scores.json')).get(var, {})
FONT = '/usr/share/fonts/opentype/inter/Inter-{}.otf'; F = ImageFont.truetype(FONT.format('SemiBold'), 22); Fs = ImageFont.truetype(FONT.format('Regular'), 17)
W, H, gap, top = 640, 360, 10, 44
cv = Image.new('RGB', (W * 2 + gap * 3, top + (H + gap) * len(frames) + gap + 30), (250, 249, 245)); d = ImageDraw.Draw(cv)
d.text((gap, 12), 'Video gốc', font=F, fill=(20, 20, 19)); d.text((W + 2 * gap, 12), 'Dựng lại 3D · camera ảo đúng tư thế camera thật', font=F, fill=(201, 100, 66))
for r, i in enumerate(frames):
    a = Image.open('work/dataset/images/' + names[i]).convert('RGB').resize((W, H), Image.LANCZOS); b = Image.open(f'work/cmp/{var}/{i:03d}.png').convert('RGB').resize((W, H), Image.LANCZOS)
    y = top + r * (H + gap); cv.paste(a, (gap, y)); cv.paste(b, (W + 2 * gap, y))
    lab = f'khung {i} · ' + f'{i / 6:.1f}'.replace('.', ',') + ' s'; x1 = d.textbbox((0, 0), lab, font=Fs)[2]
    d.rectangle([gap + 8, y + 8, gap + 24 + x1, y + 34], fill=(20, 20, 19)); d.text((gap + 16, y + 11), lab, font=Fs, fill=(255, 255, 255))
if S:
    t = S['tat_ca']; dd = S.get('duong', [0])
    vn = lambda x, n: f'{x:.{n}f}'.replace('.', ',')
    d.text((gap, cv.height - 30), f'Đo trên 5 khung: PSNR {vn(t[0], 2)} dB · SSIM {vn(t[1], 3)} · mặt đường {vn(dd[0], 2)} dB. Vùng có xe đang chạy bị loại khỏi phép đo.', font=Fs, fill=(94, 93, 89))
cv.save(out, quality=88); print(out, cv.size)
