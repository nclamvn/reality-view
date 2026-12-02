// governor.js · Bộ điều tốc độ phân giải cho trang xem.
// Quyết định thuần, không đụng trình duyệt: trang gọi govDecide mỗi cửa sổ ~1,2 s; tests/governor.test.mjs kiểm bằng 9 máy giả lập.
// Bộ điều tốc độ phân giải: quyết định thuần (không đụng trình duyệt), kiểm bằng máy giả lập.
// Mục tiêu: giữ ≥ ~57 khung/giây. Chỉ dựa vào khoảng cách khung hình gom theo cửa sổ ~1,2 s.
export const GOV_T = 17.6;                      // ms: chậm hơn mức này coi như rớt khỏi 60 khung/giây
export function govInit(n) { return { lv: 0, n, skip: 2, good: 0, need: 6, probe: false, everFast: false, locked: false, top: 0 }; }
export function govDecide(S, w) {               // w = { med, p90 } ms; trả về mức (0 = nét nhất)
  if (S.locked) return S.lv;
  if (w.med < 25) S.everFast = true;
  if (S.skip > 0) { S.skip--; return S.lv; }
  const bad = w.med > GOV_T;
  if (S.lv === 0 && bad) S.top = Math.max(S.top, w.med);
  if (bad) { S.good = 0;
    if (S.probe) { S.need = Math.min(S.need * 2, 96); S.probe = false; }
    if (S.lv < S.n - 1) { S.lv++; S.skip = 2; }
    else if (!S.everFast && w.med > S.top * 0.8) { S.lv = 0; S.locked = true; }   // hạ hết mà khung hình không nhanh lên (máy bị khoá 30 khung/giây): hạ cũng vô ích, trả lại độ nét
    return S.lv; }
  S.probe = false;
  if (w.p90 < GOV_T && ++S.good >= S.need && S.lv > 0) { S.lv--; S.good = 0; S.skip = 1; S.probe = true; }   // chạy đúng nhịp một quãng thì thử nâng một nấc
  return S.lv;
}
