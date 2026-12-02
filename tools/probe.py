"""Print placed courtyard rects (board-local mm) for given refs, plus pad centres for connectors (to check opening side)."""
import sys
from gen_pcb import *
board, fps, pads = make_board()
for r in sys.argv[1:]:
    x, y, rot, s = FIXED[r]
    fp = fps[r]
    place(fp, x, y, rot, s)
    print(r, [round(v, 2) for v in crt_rect(fp, 0)])
    if r.startswith('J'):
        for p in fp.Pads():
            pos = p.GetPosition()
            print('    pad %-4s (%.2f, %.2f) %s' % (p.GetNumber(), pcbnew.ToMM(pos.x) - OX, pcbnew.ToMM(pos.y) - OY, p.GetNetname()))
