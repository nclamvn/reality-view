// Máy chủ tĩnh cho trang xem khi chạy cục bộ.
// - Bọc viewer/index.html bằng khung <!doctype html>… như trình xem artifact làm lúc đăng (tệp nguồn cố ý không có khung).
// - Hỗ trợ yêu cầu Range để video real.mp4 tua được (python -m http.server không làm việc này).
// Dùng: node tools/serve.js [cổng=8767]  ·  hoặc require('./serve').start(cổng)
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.resolve(process.env.RV_ROOT || path.join(__dirname, '..', 'viewer'));   // RV_ROOT: trang xem khác, ví dụ bản giữ khung work/ho/viewer
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp4': 'video/mp4', '.wasm': 'application/octet-stream', '.css': 'text/css' };
const SKELETON = b => `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"></head><body>${b}</body></html>`;
function start(port = 8767) {
  const srv = http.createServer((q, r) => {
    let rel = decodeURIComponent(q.url.split('?')[0]); if (rel === '/') rel = '/index.html';
    const f = path.normalize(path.join(ROOT, rel)); if (!f.startsWith(ROOT)) { r.writeHead(403); return r.end(); }
    fs.stat(f, (e, st) => {
      if (e || !st.isFile()) { r.writeHead(404); return r.end('không có ' + rel); }
      const type = TYPES[path.extname(f)] || 'application/octet-stream';
      if (rel === '/index.html') { const body = SKELETON(fs.readFileSync(f, 'utf8')); r.writeHead(200, { 'Content-Type': type, 'Cache-Control': 'no-store' }); return r.end(body); }
      const range = q.headers.range;
      if (range) { const [a, b] = range.replace('bytes=', '').split('-'); const s = +a, en = b ? Math.min(+b, st.size - 1) : st.size - 1;
        r.writeHead(206, { 'Content-Type': type, 'Content-Range': `bytes ${s}-${en}/${st.size}`, 'Accept-Ranges': 'bytes', 'Content-Length': en - s + 1 }); return fs.createReadStream(f, { start: s, end: en }).pipe(r); }
      r.writeHead(200, { 'Content-Type': type, 'Content-Length': st.size, 'Accept-Ranges': 'bytes' }); fs.createReadStream(f).pipe(r);
    });
  });
  return new Promise(res => srv.listen(port, () => res(srv)));
}
module.exports = { start };
if (require.main === module) { const port = +(process.argv[2] || 8767); start(port).then(() => console.log(`trang xem: http://localhost:${port}/`)); }
