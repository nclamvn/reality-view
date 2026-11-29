const { chromium } = require('playwright'); const fs = require('fs');
(async () => { const b = await chromium.launch(); const p = await b.newPage(); p.on('pageerror', e => console.log(String(e)));
  await p.goto('http://localhost:8765/conv.html'); await p.waitForFunction('window.ok');
  const s = await p.evaluate(([u, m]) => window.conv(u, m), [process.argv[2], +process.argv[4]]);
  fs.writeFileSync(process.argv[3], Buffer.from(s, 'base64')); console.log(process.argv[3], fs.statSync(process.argv[3]).size); await b.close(); })();
