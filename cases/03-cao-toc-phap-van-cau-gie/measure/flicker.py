"""Chỉ số chập chờn (popping/flicker) theo thời gian, có sàn tham chiếu là chính video thật.

Với mỗi cặp khung liền nhau (1/6 s), tính luồng quang học Farneback từ khung sau về khung trước, nắn khung trước sang, rồi đếm tỉ lệ điểm ảnh
có sai khác độ sáng > 10/255 sau khi nắn. Bỏ vùng che khuất (luồng đi-về lệch > 1,5 điểm ảnh) và vùng có xe (mặt nạ của khung thật).
Làm y hệt cho khung video thật: luồng quang học không hoàn hảo nên video thật cũng có phần dư (sàn). Phần vượt sàn của ảnh dựng là
chập chờn do cảnh dựng gây ra: splat bật tắt khi sắp xếp, vân nhảy khi đổi khung nguồn, mép lưới đổi mức chi tiết.
Tách xa (trên đường chân trời) và gần (dưới).
Dùng: FR=$(seq -s, 120 159) node measure/measure.js <biến_thể>_seq  rồi  python3 measure/flicker.py <biến_thể>_seq"""
import sys, os, glob, json, numpy as np, cv2

W, H = 800, 450
A = json.load(open('viewer/align.json')); C = A['cam']; HZ = int(C['cy'] / C['h'] * H)
names = sorted(os.listdir('work/dataset/images'))


def gray(im): return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)


def residual(a, b, keep):
    ga, gb = gray(a), gray(b)
    f = cv2.calcOpticalFlowFarneback(gb, ga, None, 0.5, 4, 21, 3, 5, 1.1, 0)   # b → a
    g = cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 4, 21, 3, 5, 1.1, 0)   # a → b
    xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    mx, my = xx + f[..., 0], yy + f[..., 1]
    wa = cv2.remap(ga.astype(np.float32), mx, my, cv2.INTER_LINEAR)
    back = cv2.remap(g, mx, my, cv2.INTER_LINEAR)
    occ = np.hypot(f[..., 0] + back[..., 0], f[..., 1] + back[..., 1]) > 1.5
    inside = (mx > 1) & (mx < W - 2) & (my > 1) & (my < H - 2)
    ok = keep & ~occ & inside
    bad = np.abs(wa - gb.astype(np.float32)) > 10
    return bad, ok


def load_real(i): return cv2.resize(cv2.imread('work/dataset/images/' + names[i]), (W, H), interpolation=cv2.INTER_AREA)
def load_mask(i): return cv2.resize(cv2.imread('work/dataset/masks/' + names[i][:-4] + '.png', 0), (W, H), interpolation=cv2.INTER_NEAREST) > 127


def run(var):
    fs = {int(os.path.basename(f)[:-4]): f for f in glob.glob(f'work/cmp/{var}/*.png')}
    idx = sorted(fs)
    acc = {'dung': {'xa': [], 'gan': []}, 'that': {'xa': [], 'gan': []}}
    for i in idx:
        if i + 1 not in fs: continue
        keep = load_mask(i) & load_mask(i + 1)
        for src, (a, b) in (('dung', (cv2.resize(cv2.imread(fs[i]), (W, H)), cv2.resize(cv2.imread(fs[i + 1]), (W, H)))), ('that', (load_real(i), load_real(i + 1)))):
            bad, ok = residual(a, b, keep)
            for part, rows in (('xa', slice(0, HZ)), ('gan', slice(HZ, H))):
                o = ok[rows]
                if o.sum() > 500: acc[src][part].append(bad[rows][o].mean())
    res = {s: {p: round(float(np.mean(v)) * 100, 2) for p, v in d.items() if v} for s, d in acc.items()}
    res['vuot_san'] = {p: round(res['dung'][p] - res['that'][p], 2) for p in res['dung']}
    res['so_cap'] = len(acc['dung']['xa'])
    print(f'{var}: % điểm ảnh nhảy sau khi nắn theo luồng (> 10/255), {res["so_cap"]} cặp khung')
    for p, nm in (('xa', 'xa (trên chân trời)'), ('gan', 'gần (dưới chân trời)')):
        print(f'  {nm:22s} dựng {res["dung"][p]:5.2f}   video thật {res["that"][p]:5.2f}   vượt sàn {res["vuot_san"][p]:+5.2f}')
    old = json.load(open('work/cmp/flicker.json')) if os.path.exists('work/cmp/flicker.json') else {}
    old[var] = res; json.dump(old, open('work/cmp/flicker.json', 'w'), indent=1)


if __name__ == '__main__':
    for v in sys.argv[1:]: run(v)
