"""Delete every via within R mm of any pad centre of the given footprint. usage: clear_vias_near.py REF [R]"""
import sys, math
from pcb_common import *
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
board = pcbnew.LoadBoard(PCB)
fp = board.FindFootprintByReference(sys.argv[1])
R = float(sys.argv[2]) if len(sys.argv) > 2 else 1.6
centres = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in fp.Pads()]
n = 0
for t in list(board.Tracks()):
    if t.Type() == pcbnew.PCB_VIA_T:
        x, y = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
        if any(math.hypot(x - a, y - b) < R for a, b in centres):
            board.Delete(t); n += 1
board.Save(PCB)
print('removed %d vias near %s pads' % (n, sys.argv[1]))
