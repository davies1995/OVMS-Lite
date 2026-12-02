"""List copper items near given board-local points: inspect_at.py x,y [x,y ...]"""
import sys
from pcb_common import *
import math
OX, OY = 100.0, 50.0
board = pcbnew.LoadBoard(os.path.join(PROJ, 'OVMS-Lite.kicad_pcb'))
R = 2.0
for arg in sys.argv[1:]:
    x, y = map(float, arg.split(','))
    print('== near (%.1f, %.1f)' % (x, y))
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            px, py = pcbnew.ToMM(t.GetPosition().x) - OX, pcbnew.ToMM(t.GetPosition().y) - OY
            if math.hypot(px - x, py - y) < R:
                print('  via  %-14s (%.2f,%.2f)' % (t.GetNetname(), px, py))
        else:
            sx, sy = pcbnew.ToMM(t.GetStart().x) - OX, pcbnew.ToMM(t.GetStart().y) - OY
            ex, ey = pcbnew.ToMM(t.GetEnd().x) - OX, pcbnew.ToMM(t.GetEnd().y) - OY
            if min(math.hypot(sx - x, sy - y), math.hypot(ex - x, ey - y)) < R:
                print('  trk  %-14s %s (%.2f,%.2f)->(%.2f,%.2f) w%.2f' % (t.GetNetname(), board.GetLayerName(t.GetLayer()), sx, sy, ex, ey, pcbnew.ToMM(t.GetWidth())))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            px, py = pcbnew.ToMM(p.GetPosition().x) - OX, pcbnew.ToMM(p.GetPosition().y) - OY
            if math.hypot(px - x, py - y) < R:
                print('  pad  %s.%s %-14s (%.2f,%.2f) %s' % (fp.GetReference(), p.GetNumber(), p.GetNetname(), px, py, 'B' if fp.IsFlipped() else 'F'))
