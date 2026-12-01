const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const [w, h] = (process.env.VP || '1280x720').split('x').map(Number);
  const p = await b.newPage({ viewport: { width: w, height: h } });
  const errs = []; p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', e => errs.push(String(e)));
  for (const a of process.argv.slice(2)) { const [q, out] = a.split('='.repeat(2));
    await p.goto('http://localhost:' + (process.env.PORT || 8765) + '/index.html?pr=1&hold=1&' + q); await p.waitForFunction('window.__ready', null, { timeout: 120000 }).catch(e => errs.push('timeout ' + e));
    await p.waitForTimeout(7000); await p.screenshot({ path: out, timeout: 180000 }); }
  console.log(errs.filter(e => !/fonts\.g|ERR_|Failed to load resource/.test(e)).slice(0, 8).join('\n') || 'ok'); await b.close();
})();
