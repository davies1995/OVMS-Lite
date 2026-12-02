"""Remove the via (and zero-length tracks) at a board-local point: remove_via_at.py x,y"""
import sys, math
from pcb_common import *
OX, OY = 100.0, 50.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
board = pcbnew.LoadBoard(PCB)
x, y = map(float, sys.argv[1].split(','))
n = 0
for t in list(board.Tracks()):
    px, py = pcbnew.ToMM(t.GetPosition().x) - OX, pcbnew.ToMM(t.GetPosition().y) - OY
    if t.Type() == pcbnew.PCB_VIA_T and math.hypot(px - x, py - y) < 0.05:
        board.Remove(t); n += 1
    elif t.Type() == pcbnew.PCB_TRACE_T and t.GetLength() < mm(0.01) and math.hypot(px - x, py - y) < 0.05:
        board.Remove(t); n += 1
board.Save(PCB)
print('removed %d items at (%.2f, %.2f)' % (n, x, y))
