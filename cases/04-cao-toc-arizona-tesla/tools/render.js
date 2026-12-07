// Kết xuất "phim dựng": dựng từng khung ở bước thời gian cố định trong Chromium không màn hình, nên không có khung nào bị rơi hay giật vì máy chậm.
// Mỗi khung ra là trung bình của K khung con trải đều trong nửa chu kỳ khung (màn trập 180°) → nhoè chuyển động như máy quay thật.
// Đồng hồ ảo: performance.now() và tham số của requestAnimationFrame trả về đúng thời điểm đang dựng, mọi hiệu ứng theo thời gian đều tất định.
// Dùng: node tools/render.js <thư mục ra> [t0=0] [t1=LEN] [fps=30]   biến môi trường: SIZE=1280x720 K=4 SHUTTER=0.5 FROM=0 COUNT=99999 M=drive Q="tham số trang" PORT RV_ROOT
//   ra <thư mục>/NNNNN.jpg (số thứ tự toàn cục, nên chạy được theo từng đoạn FROM/COUNT rồi ghép), và <thư mục>/frames.log (mỗi dòng: số, t, giây dựng)
// Ghép: ffmpeg -framerate 30 -i <thư mục>/%05d.jpg -c:v libx264 -crf 23 -pix_fmt yuv420p -movflags +faststart phim.mp4
const fs = require('fs'); const { chromium } = require('playwright'); const { start } = require('./serve');
(async () => {
  const [out = 'work/render/r', a0 = '0', a1 = '', a2 = '30'] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
  const [W, H] = (process.env.SIZE || '1280x720').split('x').map(Number), K = +(process.env.K || 4), SH = +(process.env.SHUTTER || 0.5), FPS = +a2, port = +(process.env.PORT || 8777);
  const FROM = +(process.env.FROM || 0), COUNT = +(process.env.COUNT || 1e9), mode = process.env.M || 'drive', q = process.env.Q || '';
  const srv = await start(port); const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 }); const errors = [];
  page.on('pageerror', e => errors.push(String(e))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.addInitScript(() => { const rp = performance.now.bind(performance), rr = window.requestAnimationFrame.bind(window); window.__vt = null;
    performance.now = () => window.__vt === null ? rp() : window.__vt; window.requestAnimationFrame = cb => rr(ts => cb(window.__vt === null ? ts : window.__vt)); });
  await page.goto(`http://localhost:${port}/index.html?pr=1&hold=1&m=${mode}&ui=0&gov=0&t=${a0}&${q}`); await page.waitForFunction('window.__ready', null, { timeout: 600000 });
  const LEN = await page.evaluate(() => window.__rv.len); const t0 = +a0, t1 = a1 === '' ? LEN : +a1, N = Math.round((t1 - t0) * FPS) + 1;
  await page.waitForTimeout(+(process.env.WAIT || 3000));
  // một khung con: đặt t và đồng hồ ảo, khung kế tiếp của vòng dựng gọi __grab ngay sau khi dựng; cộng điểm ảnh vào bộ đệm cộng dồn
  await page.evaluate(([W, H]) => { const c = document.createElement('canvas'); c.width = W; c.height = H; window.__acc = { c, x: c.getContext('2d', { willReadFrequently: true }), sum: new Float32Array(W * H * 4) }; }, [W, H]);
  const sub = (t, first, last, field) => page.evaluate(({ t, first, last, field }) => new Promise(res => { const R = window.__rv, A = window.__acc; if (field === 'tau') R.tau = t; else R.t = t; window.__vt = 100000 + t * 1000;
    window.__grab = () => { const cv = document.getElementById('gl'); A.x.drawImage(cv, 0, 0, A.c.width, A.c.height); const d = A.x.getImageData(0, 0, A.c.width, A.c.height).data; if (first) A.sum.fill(0); for (let i = 0; i < d.length; i++) A.sum[i] += d[i];
      if (!last) return res(null); const n = A.k, img = A.x.createImageData(A.c.width, A.c.height); for (let i = 0; i < d.length; i++) img.data[i] = Math.round(A.sum[i] / n); A.x.putImageData(img, 0, 0); res(A.c.toDataURL('image/jpeg', 0.93)); }; }), { t, first, last, field });
  await page.evaluate(k => { window.__acc.k = k; }, K);
  const log = fs.openSync(`${out}/frames.log`, 'a'), field = mode === 'show' ? 'tau' : 't';
  for (let i = FROM; i < Math.min(N, FROM + COUNT); i++) { const a = Date.now(), tc = t0 + i / FPS; let d = null;
    for (let j = 0; j < K; j++) { const ts = K > 1 ? tc + ((j + 0.5) / K - 0.5) * SH / FPS : tc; d = await sub(ts, j === 0, j === K - 1, field); }
    fs.writeFileSync(`${out}/${String(i).padStart(5, '0')}.jpg`, Buffer.from(d.split(',')[1], 'base64')); fs.writeSync(log, `${i} ${tc.toFixed(4)} ${((Date.now() - a) / 1000).toFixed(2)}\n`); }
  console.log(JSON.stringify({ out, frames: N, from: FROM, to: Math.min(N, FROM + COUNT) - 1, size: `${W}x${H}`, K, errors: errors.slice(0, 5) })); await browser.close(); srv.close(); process.exit(errors.length ? 1 : 0);
})();
