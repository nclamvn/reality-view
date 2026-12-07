// Mở trình duyệt không màn hình (WebGL qua SwiftShader) với máy chủ cục bộ. Dùng chung cho shoot/smoke/measure.
const { chromium } = require('playwright'); const { start } = require('./serve');
async function open({ port = +(process.env.PORT || 8767), width = 1280, height = 720, scale = 1, query = '', log = false } = {}) {
  const srv = await start(port);
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
  const errors = []; page.on('pageerror', e => errors.push(String(e))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); if (log) console.log(m.type(), m.text().slice(0, 300)); });
  await page.goto(`http://localhost:${port}/index.html?${query}`); await page.waitForFunction('window.__ready', null, { timeout: 300000 });
  const close = async () => { await browser.close(); srv.close(); };
  return { page, errors, close };
}
module.exports = { open };
