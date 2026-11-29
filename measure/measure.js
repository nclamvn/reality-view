// Tự mở trình duyệt, đặt camera ảo vào đúng từng vị trí camera thật, chụp ảnh dựng. Dùng: node measure.js <tên biến thể> "<tham số trang>"
const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const [name, q] = process.argv.slice(2); const FR = (process.env.FR || '20,40,60,80,100,120,140,160,180,200,220,240,260').split(',').map(Number); fs.mkdirSync('cmp/' + name, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const p = await b.newPage({ viewport: { width: 800, height: 428 } }); const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://localhost:8765/index.html?pr=1&hold=1&m=drive&cmp=' + FR[0] + '&' + (q || '')); await p.waitForFunction('window.__ready', null, { timeout: 120000 }); await p.waitForTimeout(4000);
  for (const i of FR) { await p.evaluate(v => { window.__rv.cmp = v; }, i); await p.waitForTimeout(3500); await p.screenshot({ path: `cmp/${name}/${String(i).padStart(3, '0')}.png`, timeout: 180000 }); }
  console.log(name, errs.join('|') || 'ok'); await b.close(); })();
