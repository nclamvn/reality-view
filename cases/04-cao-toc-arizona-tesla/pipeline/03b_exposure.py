"""Ước lượng phơi sáng từng khung (camera tự chỉnh phơi sáng) và ghi bản ảnh đã cân phơi sáng để huấn luyện splat.

Cách đo: với mỗi cặp khung liền nhau, nắn khung trước về khung sau bằng luồng quang học Farneback, rồi lấy trung bình cắt 25% hai đầu
của log(sáng sau / sáng trước) trên các điểm tĩnh (ngoài mặt nạ xe), không cháy sáng và không quá tối, chỉ trong 70% giữa khung để tránh
viền tối của ống kính. Cộng dồn ra đường cong log-phơi-sáng e_i. Cảnh vào bóng cây không làm đổi e_i vì hai khung liền nhau nhìn cùng một
vùng tối; chỉ khi camera đổi phơi sáng cho cả khung thì tỉ số mới lệch đều.

Ra:
  work/exposure.json        {"ref": e tham chiếu, "e": [e_i]}  (dùng bởi 05, 09 và trang xem để dựng lại phơi sáng của camera thật)
  work/dataset_eq/images/   ảnh đã chia cho exp(e_i - ref), vùng sáng nén mềm để không cháy
Trôi tích luỹ: dưới gầm cầu vượt, trần cầu chiếm giữa khung và trôi nhanh nên tỉ số bị lệch; cộng dồn giữ nguyên độ lệch đó tới hết video
(ca 03: +0,46 log sau một gầm cầu, trong khi độ sáng ảnh trước và sau gần như nhau). `exposure_hp_s` trong case.json (giây) bỏ phần trôi
chậm hơn quãng đó: e_i trừ đi bản làm mượt Gauss của chính nó. Một điểm trong cảnh chỉ được thấy vài giây nên nhất quán cục bộ vẫn giữ.
Mặc định 0 (tắt), ca 02 không đổi.
Dùng: python3 pipeline/03b_exposure.py [--write-images]
"""
import cv2, numpy as np, os, sys, json

S = 0.5
names = sorted(os.listdir('work/dataset/images'))


def load(f):
    im = cv2.imread('work/dataset/images/' + f)
    mk = cv2.imread('work/dataset/masks/' + f[:-4] + '.png', 0) > 127
    im = cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
    mk = cv2.resize(mk.astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    return g, mk


def step_gain(prev, cur):
    a, _ = prev
    b, mb = cur
    fl = cv2.calcOpticalFlowFarneback(b, a, None, 0.5, 4, 21, 3, 5, 1.1, 0)
    H, W = b.shape
    xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    wa = cv2.remap(a.astype(np.float32), xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_LINEAR)
    bf = b.astype(np.float32)
    ok = mb & (bf > 20) & (bf < 235) & (wa > 20) & (wa < 235) & (np.abs(wa - bf) < 40)
    cen = np.zeros_like(ok)
    cen[int(H * 0.15):int(H * 0.85), int(W * 0.15):int(W * 0.85)] = True
    ok &= cen
    r = np.sort(np.log(bf[ok] / wa[ok]))
    q = len(r) // 4
    return float(r[q:-q].mean()), int(ok.sum())


def main():
    prev = load(names[0])
    steps = [0.0]
    for f in names[1:]:
        cur = load(f)
        g, n = step_gain(prev, cur)
        steps.append(g if n > 2000 else 0.0)
        prev = cur
    e = np.cumsum(steps)
    CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}
    hp = float(CFG.get('exposure_hp_s', 0)) * float(CFG.get('fps', 6))
    if hp > 0:
        from scipy.ndimage import gaussian_filter1d
        e = e - gaussian_filter1d(e, hp, mode='nearest'); e -= e[0]
    ref = float(np.median(e))
    json.dump({'ref': round(ref, 4), 'e': [round(float(x), 4) for x in e]}, open('work/exposure.json', 'w'))
    print(f'phơi sáng: khoảng {e.min():.3f}…{e.max():.3f} (log), tham chiếu {ref:.3f}, bước lớn nhất {np.abs(steps).max():.3f} ở khung {int(np.abs(steps).argmax())}')
    if '--write-images' in sys.argv:
        os.makedirs('work/dataset_eq/images', exist_ok=True)
        for sub in ('masks', 'sparse'):   # Brush đọc nguyên thư mục: mặt nạ và SfM dùng chung với bản gốc
            if not os.path.lexists(f'work/dataset_eq/{sub}'): os.symlink(f'../dataset/{sub}', f'work/dataset_eq/{sub}')
        for f, ei in zip(names, e):
            im = cv2.imread('work/dataset/images/' + f).astype(np.float32)
            y = im * np.exp(ref - ei)
            knee = 215.0
            hi = y > knee
            y[hi] = knee + (255 - knee) * (1 - np.exp(-(y[hi] - knee) / (255 - knee)))   # nén mềm vùng sáng
            cv2.imwrite('work/dataset_eq/images/' + f, np.clip(y, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
        print('đã ghi', len(names), 'ảnh vào work/dataset_eq/images')


if __name__ == '__main__':
    main()
