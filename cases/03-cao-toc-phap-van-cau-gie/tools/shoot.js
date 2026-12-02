// Chụp ảnh trang xem ở một trạng thái bất kỳ. Dùng: node tools/shoot.js "<tham số trang>" ra.png [chờ_ms=20000] [rộng=1600] [cao=900]
// Ví dụ: node tools/shoot.js "m=drive&hold=1&t=20" docs/drive.png   ·   "split=1&m=drive&hold=1&t=33.17"   ·   "m=drive&hold=1&t=30&view=hi"
const { open } = require('./browser');
(async () => { const [q = '', out = 'shot.png', wait = '20000', w = '1600', h = '900'] = process.argv.slice(2);
  const { page, errors, close } = await open({ width: +w, height: +h, query: 'pr=1&' + q.replace('&view=hi', '') });
  await page.waitForTimeout(+wait); if (q.includes('view=hi')) { await page.evaluate(() => document.getElementById('bh').click()); await page.waitForTimeout(12000); }
  await page.screenshot({ path: out, timeout: 240000 }); console.log(out, errors.length ? 'LỖI: ' + errors.join(' | ') : 'ok'); await close(); process.exit(errors.length ? 1 : 0); })();
