"""Place the 'R/W' legend just past SW3's pin-3 end (the gap above mounting hole H5), at a fixed DRC-checked spot.
Run after silk_tidy.py. usage: sw3_rw_label.py [x y size]  (board-local mm)."""
import sys
from pcb_common import *
OX, OY = 100.0, 50.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
x, y, size = (float(v) for v in sys.argv[1:4]) if len(sys.argv) > 3 else (3.12, 82.45, 0.7)
board = pcbnew.LoadBoard(PCB)
for d in [d for d in board.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'R/W']:
    board.Delete(d)
sw = board.FindFootprintByReference('SW3')
pads = {p.GetNumber(): p.GetPosition() for p in sw.Pads() if p.GetNumber()}
assert pads['3'].y > pads['1'].y and y * 1e6 + OY * 1e6 > pads['3'].y, 'R/W must be past the pin-3 (GND, read/write) end'
t = pcbnew.PCB_TEXT(board); t.SetText('R/W'); t.SetLayer(pcbnew.F_SilkS)
t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(0.12))
t.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
board.Add(t)
board.Save(PCB)
print('R/W placed at (%.2f, %.2f) size %.2f' % (x, y, size))
