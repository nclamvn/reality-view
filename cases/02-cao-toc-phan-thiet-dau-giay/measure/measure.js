// Đo độ giống: mở trang không màn hình, đặt camera ảo đúng từng vị trí camera thật (?cmp=<khung>), chụp ảnh dựng vào work/cmp/<biến thể>/.
// Sau đó: python3 measure/score.py <biến thể> [biến thể khác…] so với khung video gốc.
// Dùng: FR=40,120,200,280,360 node measure/measure.js <tên biến thể> "<tham số trang, ví dụ foff=9&ths=0.78>"
const fs = require('fs'); const { open } = require('../tools/browser');
(async () => { const [name, q] = process.argv.slice(2); const FR = (process.env.FR || '40,120,200,280,360').split(',').map(Number); fs.mkdirSync('work/cmp/' + name, { recursive: true });
  const { page, errors, close } = await open({ width: 800, height: 450, query: `pr=1&hold=1&m=drive&cmp=${FR[0]}&${q || ''}` });
  await page.waitForTimeout(+(process.env.W || 20000));   // chờ splat tải và sắp xếp xong (trình duyệt không màn hình chậm)
  for (const i of FR) { await page.evaluate(v => { window.__rv.cmp = v; }, i); await page.waitForTimeout(3500); await page.screenshot({ path: `work/cmp/${name}/${String(i).padStart(3, '0')}.png`, timeout: 180000 }); }
  console.log(name, errors.join(' | ') || 'ok'); await close(); })();
