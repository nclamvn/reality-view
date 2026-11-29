"""Đọc map.osm (OpenStreetMap, ODbL) → osm/local.json: đường và chân nhà trong hệ mét cục bộ (x về đông, y về bắc), gốc tại LAT0, LON0."""
import xml.etree.ElementTree as ET, json, math
LAT0, LON0 = 21.043, 105.810; kx = 111320 * math.cos(math.radians(LAT0)); ky = 110574
r = ET.parse('osm/map.osm').getroot(); N = {n.get('id'): ((float(n.get('lon')) - LON0) * kx, (float(n.get('lat')) - LAT0) * ky) for n in r.iter('node')}
roads, blds = [], []
for w in r.iter('way'):
    t = {x.get('k'): x.get('v') for x in w.iter('tag')}; pts = [N[x.get('ref')] for x in w.iter('nd') if x.get('ref') in N]
    if 'highway' in t: roads.append(dict(id=w.get('id'), name=t.get('name', ''), kind=t['highway'], pts=pts))
    elif 'building' in t and len(pts) > 3: blds.append(dict(id=w.get('id'), levels=t.get('building:levels'), height=t.get('height'), name=t.get('name', ''), pts=pts))
json.dump(dict(lat0=LAT0, lon0=LON0, roads=roads, blds=blds), open('osm/local.json', 'w'))
print(len(roads), 'đường', len(blds), 'nhà; có số tầng', sum(b['levels'] is not None for b in blds), '; có chiều cao', sum(b['height'] is not None for b in blds))
for rd in roads:
    if rd['name'] in ('Phố Vĩnh Phúc', 'Đường Hoàng Hoa Thám', 'Phố Hoàng Hoa Thám', 'Hoàng Hoa Thám') or 'Hoàng Hoa Thám' in rd['name'] and 'Ngõ' not in rd['name'] and 'Ngách' not in rd['name']:
        L = sum(math.dist(a, b) for a, b in zip(rd['pts'], rd['pts'][1:])); print(rd['id'], rd['name'], rd['kind'], round(L), 'm', [tuple(round(v) for v in p) for p in (rd['pts'][0], rd['pts'][-1])])
