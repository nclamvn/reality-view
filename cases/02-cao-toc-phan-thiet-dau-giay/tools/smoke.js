// Kiểm nhanh: mở trang, đi qua mọi chế độ (Trình diễn, Tự lái, Trên cao, Trên dưới, rừng, xe), đọc lỗi console. Thoát mã 1 nếu có lỗi.
// Dùng: node tools/smoke.js
const { open } = require('./browser');
(async () => { const { page, errors, close } = await open({ width: 1280, height: 720, query: 'pr=1' }); const step = async (name, fn, ms = 4000) => { await page.evaluate(fn); await page.waitForTimeout(ms); console.log((errors.length ? 'LỖI ' : 'ok   ') + name); };
  await page.waitForTimeout(5000); console.log('ok   tải xong');
  await step('Tự lái', () => window.__rv.setMode('drive'));
  await step('Trên cao', () => document.getElementById('bh').click());
  await step('Trên cao tắt', () => document.getElementById('bh').click());
  await step('Rừng dựng bù tắt/bật', () => { document.getElementById('bw').click(); document.getElementById('bw').click(); });
  await step('Xe thật tắt/bật', () => { document.getElementById('bt2').click(); document.getElementById('bt2').click(); });
  await step('Trên dưới bật', () => document.getElementById('bsp').click(), 6000);
  await step('Trình diễn', () => window.__rv.setMode('show'), 6000);
  await step('Trên dưới tắt', () => document.getElementById('bsp').click());
  await step('Camera đo (cmp=200)', () => { window.__rv.cmp = 200; });
  console.log(errors.length ? 'TRƯỢT: ' + errors.join(' | ') : 'TẤT CẢ ĐẠT'); await close(); process.exit(errors.length ? 1 : 0); })();
