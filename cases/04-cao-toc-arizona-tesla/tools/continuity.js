// Soi độ liền mạch của chế độ Tự lái: đi hết tuyến theo bước thời gian đều (mặc định 1/12 s), chụp mỗi bước, để tools/continuity.py tìm chỗ hình đổi đột ngột
// (xe hiện ra hoặc biến mất, cảnh nhảy, mặt đường đổi màu). Trang giữ nguyên thời điểm (hold=1) nên không lẫn giật do máy chậm.
// Dùng: node tools/continuity.js <tên> [t0=3] [t1=25.8] [bước=0.0833] ["tham số trang"]   → work/cont/<tên>/NNNN.jpg
// Biến môi trường: RV_ROOT (thư mục trang xem khác, ví dụ bản cũ để so trước và sau), SIZE=480x270, N (số khung chờ trước khi chụp, mặc định 1), W (ms chờ lúc đầu), PASS0=0 (bỏ lượt đi trước; dùng khi trang đã nạp sẵn mọi mẫu xe dưới màn chờ)
const fs = require('fs'); const { open } = require('./browser');
(async () => { const [name = 'v', t0 = '3', t1 = '25.8', dt = String(1 / 12), q = ''] = process.argv.slice(2); const dir = 'work/cont/' + name; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const [W_, H_] = (process.env.SIZE || '480x270').split('x').map(Number), NS = +(process.env.N || 1);
  const { page, errors, close } = await open({ width: W_, height: H_, query: `pr=1&hold=1&m=drive&ui=0&gov=0&t=${t0}&${q}` });
  // chụp bằng cách đọc thẳng khung vẽ WebGL ngay sau khi trang dựng xong một khung (page.screenshot trên WebGL phần mềm chậm gấp 8 lần một khung)
  const grab = () => new Promise(r => { window.__grab = () => { const c = document.getElementById('gl'); r(c.toDataURL('image/jpeg', 0.9)); }; });
  const settle = n => page.evaluate(k => new Promise(r => { let c = 0; const f = () => (++c >= k ? r() : requestAnimationFrame(f)); requestAnimationFrame(f); }), n);
  await page.waitForTimeout(+(process.env.W || 30000));
  for (let pass = process.env.PASS0 === '0' ? 1 : 0; pass < 2; pass++) { let i = 0;   // lượt 0 chỉ để mọi mẫu xe và shader được nạp; lượt 1 mới chụp
    for (let t = +t0; t <= +t1 + 1e-6; t += +dt, i++) { await page.evaluate(v => { window.__rv.t = v; }, t); await settle(pass ? NS : 1); if (pass) fs.writeFileSync(`${dir}/${String(i).padStart(4, '0')}.jpg`, Buffer.from((await page.evaluate(grab)).split(',')[1], 'base64')); } }
  console.log(name, errors.join(' | ') || 'ok'); await close(); })();
