"""Tuyến đường từ OpenStreetMap cho bước neo bản đồ: nối các đoạn đường một chiều cùng tên theo đúng chiều đi,
bắt đầu từ điểm gần toạ độ gốc nhất, chiếu về mét (x đông, y bắc) quanh toạ độ gốc. Ra work/osm/route.json {xy, arc}.
Dùng: python3 pipeline/04a_osm_route.py work/osm/map.osm "Đường cao tốc Phan Thiết - Dầu Giây" 10.839051 107.1480506 [độ dài tối đa m]"""
import sys, json, math, xml.etree.ElementTree as ET
src, name, lat0, lon0 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); LMAX = float(sys.argv[5]) if len(sys.argv) > 5 else 8000
root = ET.parse(src).getroot(); nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in root.iter('node')}
ways = []
others = []   # đoạn cùng loại đường nhưng khác tên (cầu, đoạn chưa đặt tên): chỉ dùng để nối khi tuyến bị đứt
for w in root.iter('way'):
    tg = {t.get('k'): t.get('v') for t in w.iter('tag')}
    if tg.get('highway') in ('motorway', 'trunk', 'primary'):
        nd = [n.get('ref') for n in w.iter('nd')]; nd = nd[::-1] if tg.get('oneway') == '-1' else nd
        (ways if tg.get('name') == name else others).append(nd)
R = 6371000.0; kx = math.cos(math.radians(lat0)) * math.pi / 180 * R; ky = math.pi / 180 * R
P = lambda i: ((nodes[i][1] - lon0) * kx, (nodes[i][0] - lat0) * ky)
# bắt đầu: điểm (trên mọi đoạn) gần gốc nhất, đi theo chiều của đoạn chứa nó
best = min(((math.hypot(*P(n)), wi, k) for wi, w in enumerate(ways) for k, n in enumerate(w)), key=lambda x: x[0])
_, wi, k = best; path = ways[wi][k:]; used = {wi}
starts = {}
for i, w in enumerate(ways): starts.setdefault(w[0], []).append(i)
ostarts = {}
for i, w in enumerate(others): ostarts.setdefault(w[0], []).append(i)
oused = set(); bridged = 0
while True:
    nxt = [i for i in starts.get(path[-1], []) if i not in used]
    if nxt: i = nxt[0]; used.add(i); path += ways[i][1:]; continue
    # tuyến đứt: nối qua tối đa 3 đoạn khác tên liên tiếp nếu sau đó gặp lại đoạn đúng tên; hoặc nhảy sang đầu đoạn đúng tên trong vòng 40 m
    hop = None
    for j in ostarts.get(path[-1], []):
        if j in oused: continue
        tail = others[j]
        if starts.get(tail[-1]) and any(k not in used for k in starts[tail[-1]]): hop = j; break
    if hop is not None: oused.add(hop); path += others[hop][1:]; bridged += 1; continue
    near = [(math.hypot(P(w[0])[0] - P(path[-1])[0], P(w[0])[1] - P(path[-1])[1]), i) for i, w in enumerate(ways) if i not in used and w[0] in nodes]
    near = [x for x in near if x[0] < 40]
    if near: i = min(near)[1]; used.add(i); path += ways[i]; bridged += 1; continue
    break
xy = [(0.0, 0.0)]; arc = [0.0]
for n in path:
    p = P(n)
    if math.hypot(p[0] - xy[-1][0], p[1] - xy[-1][1]) < 0.5: continue
    if len(xy) == 1 and arc[-1] == 0 and math.hypot(*p) < 0.5: continue
    arc.append(arc[-1] + math.hypot(p[0] - xy[-1][0], p[1] - xy[-1][1])); xy.append(p)
    if arc[-1] > LMAX: break
json.dump(dict(xy=[[round(a, 3), round(b, 3)] for a, b in xy], arc=[round(a, 3) for a in arc]), open(sys.argv[6] if len(sys.argv) > 6 else 'work/osm/route.json', 'w'))
print('tuyến', len(xy), 'điểm,', round(arc[-1]), 'm, đoạn đã nối', len(used), '| chỗ đứt đã bắc cầu', bridged)
