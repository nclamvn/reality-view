// Kiểm bộ điều tốc bằng máy giả lập: mỗi máy là một hàm chi phí theo mức độ phân giải, làm tròn lên theo nhịp quét.
// Chạy: node tests/governor.test.mjs
import { govInit, govDecide } from '../viewer/governor.js';
const SC = [1, 0.85, 0.72, 0.6, 0.5];
// máy giả: chi phí khung = cố định + phần tỉ lệ số điểm ảnh; làm tròn lên theo nhịp quét
const machine = (fixed, perPx, hz = 60, extra = () => 0) => (lv, i) => { const v = 1000 / hz, c = fixed + perPx * SC[lv] ** 2 + extra(i); return Math.ceil(c / v - 1e-9) * v; };
function run(name, m, wins = 120, expect) { const S = govInit(5); const hist = []; for (let i = 0; i < wins; i++) { const ms = m(S.lv, i); const lv = govDecide(S, { med: ms, p90: ms }); hist.push(lv); }
  const tail = hist.slice(-20), ok = expect(tail, hist); console.log((ok ? 'ĐẠT ' : 'TRƯỢT') + ' ' + name.padEnd(28) + ' cuối: ' + tail.join('') + '  đổi mức: ' + hist.reduce((a, v, i) => a + (i && v !== hist[i - 1]), 0)); return ok; }
const all = [
  run('mạnh', machine(2, 4), 120, t => t.every(v => v === 0)),
  run('mạnh 120 Hz nghẽn nhẹ', machine(3, 12, 120), 200, t => t.every(v => v === 0)),
  run('nghẽn GPU vừa', machine(3, 22), 200, t => Math.max(...t) - Math.min(...t) <= 1 && t[19] >= 1),
  run('chậm tạm thời rồi hết', machine(2, 5, 60, i => i > 20 && i < 30 ? 30 : 0), 200, t => t.every(v => v === 0)),
  run('yếu', machine(6, 40), 200, t => t[19] >= 3),
  run('khoá 30 khung', machine(2, 5, 30), 120, t => t.every(v => v === 0)),
  run('quá yếu', machine(30, 90), 120, t => t.every(v => v === 4)),
  run('lệch nhịp ở đáy', machine(4, 13.5), 300, (t, h) => h.slice(-60).reduce((a, v, i, x) => a + (i && v !== x[i - 1]), 0) <= 4),
  run('màn 120 Hz', machine(3, 8, 120), 200, t => Math.max(...t) <= 2),
];
console.log(all.every(Boolean) ? 'TẤT CẢ ĐẠT' : 'CÓ KỊCH BẢN TRƯỢT');
process.exit(all.every(Boolean) ? 0 : 1);
