"""Remove tracks reported as 'track_dangling' in a kicad-cli DRC JSON (by uuid); save. Re-run DRC after."""
import json, sys
from pcb_common import *
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
d = json.load(open(os.path.join(PROJ, sys.argv[1] if len(sys.argv) > 1 else 'drc_routed.json'), encoding='utf-8'))
ids = {i['uuid'] for v in d['violations'] if v['type'] == 'track_dangling' for i in v['items']}
board = pcbnew.LoadBoard(PCB)
n = 0
for t in list(board.Tracks()):
    if t.m_Uuid.AsString() in ids:
        board.Remove(t); n += 1
board.Save(PCB)
print('removed %d dangling tracks' % n)
