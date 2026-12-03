"""Delete board items named in a kicad-cli DRC JSON for the given violation types (by UUID), repeatable.
usage: purge_drc.py drc.json type[,type...]   e.g. track_dangling,via_dangling,copper_edge_clearance
For copper_edge_clearance only the copper item (not the Edge.Cuts segment) is deleted."""
import sys, json
from pcb_common import *
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
d = json.load(open(os.path.join(PROJ, sys.argv[1]), encoding='utf-8'))
types = set(sys.argv[2].split(','))
uuids = set()
for v in d['violations']:
    if v['type'] in types:
        for it in v['items']:
            if 'Edge.Cuts' not in it['description'] and ('Track' in it['description'] or 'Via' in it['description']):
                uuids.add(it['uuid'])
b = pcbnew.LoadBoard(PCB)
n = 0
for t in list(b.Tracks()):
    if t.m_Uuid.AsString() in uuids:
        b.Delete(t); n += 1
b.Save(PCB)
print('deleted %d items (%s)' % (n, ','.join(sorted(types))))
