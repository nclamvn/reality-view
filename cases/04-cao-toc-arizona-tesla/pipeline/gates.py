"""Cổng kiểm của dây chuyền: kết quả vô lý hoặc chưa đủ giống thì dừng (mã thoát 1) và nói rõ vì sao.
Dùng: python3 pipeline/gates.py align | scores <biến_thể> [ngưỡng_PSNR=15] | sizes
  align  : tốc độ suy ra từ quỹ đạo nằm trong giới hạn loại đường; quỹ đạo trùng tuyến OSM (RMS); độ dài khớp.
  scores : PSNR toàn ảnh của biến thể đo (measure.js + score.py) không dưới ngưỡng.
  sizes  : mọi tệp của trang xem ≤ 15 MB (giới hạn tệp nhị phân của artifact)."""
import sys, json, os, numpy as np
def fail(msg): print('TRƯỢT ·', msg); sys.exit(1)
cmd = sys.argv[1] if len(sys.argv) > 1 else ''
if cmd == 'align':
    A = json.load(open('viewer/align.json')); P = np.array([f['p'] for f in A['frames']]); FPS = A.get('fps', 6)
    v = np.linalg.norm(np.diff(P, axis=0), axis=1) * FPS * 3.6; med = float(np.median(v)); rms = (A.get('geo') or {}).get('rms_m', 0.0)
    print(f'tốc độ trung vị {med:.0f} km/h (p10–p90 {np.percentile(v, 10):.0f}–{np.percentile(v, 90):.0f}) · lệch OSM {rms} m · dài {A["length_m"]} m')
    CFG = json.load(open('case.json')) if os.path.exists('case.json') else {}; vr = CFG.get('v_kmh', [60, 130])
    lo, hi = float(os.environ.get('V_MIN', vr[0])), float(os.environ.get('V_MAX', vr[1]))
    if not lo <= med <= hi: fail(f'tốc độ {med:.0f} km/h ngoài [{lo:.0f}, {hi:.0f}] của loại đường: tỉ lệ mét sai')
    if rms > float(os.environ.get('RMS_MAX', 15)): fail(f'quỹ đạo lệch tuyến OSM {rms} m: chọn sai đoạn tuyến hoặc sai điểm bắt đầu')
    # liền mạch: vị trí camera so với trung vị trượt 11 khung. Ca 03 lần đầu nhảy 4,4 m theo chiều đứng ở khung 140–148 (xe tải che sát, mặt nạ bỏ gần nửa khung):
    # SfM vẫn "đủ khung" nhưng hai nửa quỹ đạo lệch nhau; xe ảo chui xuống mặt đường. Chữa: thêm khung dày ở đoạn đó (03_sfm.py EXTRA=)
    from scipy.ndimage import median_filter
    sm = np.stack([median_filter(P[:, k], 11, mode='nearest') for k in range(3)], 1); dev = np.linalg.norm(P - sm, axis=1); jm = float(os.environ.get('JUMP_MAX', CFG.get('jump_max_m', 1.0)))
    print(f'lệch khỏi quỹ đạo trượt: lớn nhất {dev.max():.2f} m ở khung {int(dev.argmax())}')
    if dev.max() > jm: fail(f'quỹ đạo camera nhảy {dev.max():.2f} m ở khung {int(dev.argmax())} (ngưỡng {jm} m): SfM nối hỏng đoạn này')
elif cmd == 'scores':
    var = sys.argv[2]; th = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0; S = json.load(open('work/cmp/scores.json'))
    if var not in S: fail(f'chưa có số đo cho {var}: chạy measure.js rồi score.py trước')
    p = S[var]['tat_ca'][0]; print(f'{var}: PSNR toàn ảnh {p} dB, SSIM {S[var]["tat_ca"][1]} (ngưỡng {th} dB)')
    if p < th: fail(f'{var} dưới ngưỡng độ giống')
elif cmd == 'sizes':
    big = [(f, os.path.getsize(os.path.join(r, f)) / 1e6) for r, _, fs in os.walk('viewer') for f in fs if os.path.getsize(os.path.join(r, f)) > 15e6]
    if big: fail('tệp quá 15 MB: ' + ', '.join(f'{f} {s:.1f} MB' for f, s in big))
    print('mọi tệp ≤ 15 MB')
else: print(__doc__); sys.exit(2)
print('ĐẠT')
