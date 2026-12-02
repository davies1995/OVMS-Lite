"""Summarise a kicad-cli DRC JSON: counts by type, non-cosmetic violations, and unconnected items with positions."""
import json, sys, collections
d = json.load(open(sys.argv[1], encoding='utf-8'))
OX, OY = 100.0, 50.0
COSMETIC = {'silk_overlap', 'silk_over_copper', 'silk_edge_clearance', 'lib_footprint_mismatch', 'lib_footprint_issues', 'text_height', 'text_thickness'}
c = collections.Counter((v['severity'], v['type']) for v in d['violations'])
for k, n in c.most_common():
    print('%4d %s' % (n, k))
print('-- non-cosmetic violations')
for v in d['violations']:
    if v['type'] in COSMETIC:
        continue
    it = v['items'][0]
    p = it.get('pos', {})
    print('  %-22s (%5.1f,%5.1f) %s' % (v['type'], p.get('x', 0) - OX, p.get('y', 0) - OY, ' / '.join(i['description'] for i in v['items'])[:140]))
print('-- unconnected (%d)' % len(d.get('unconnected_items', [])))
for v in d.get('unconnected_items', []):
    a = v['items'][0]; b = v['items'][1] if len(v['items']) > 1 else a
    print('  (%5.1f,%5.1f)->(%5.1f,%5.1f) %s' % (a['pos']['x'] - OX, a['pos']['y'] - OY, b['pos']['x'] - OX, b['pos']['y'] - OY,
                                               ' / '.join(i['description'] for i in v['items'])[:150]))
