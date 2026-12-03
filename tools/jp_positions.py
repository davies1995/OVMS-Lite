"""Write the current board position of every JP* footprint to jp_positions.json (anchors for re-placement)."""
import json
from pcb_common import *
b = pcbnew.LoadBoard(os.path.join(PROJ, 'OVMS-Lite.kicad_pcb'))
pos = {f.GetReference(): [pcbnew.ToMM(f.GetPosition().x), pcbnew.ToMM(f.GetPosition().y), 'B' if f.IsFlipped() else 'F']
       for f in b.GetFootprints() if f.GetReference().startswith('JP')}
json.dump(pos, open(os.path.join(PROJ, 'tools', 'jp_positions.json'), 'w'), indent=1)
print(pos)
