"""Post-route fixes: remove stitching vias in rule areas, add short GND links. Board-local mm."""
from pcb_common import *
import math
OX, OY = 100.0, 50.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
board = pcbnew.LoadBoard(PCB)
gnd = board.FindNet('GND')

REMOVE_VIAS = [(49.0, 56.5), (51.5, 59.0), (34.0, 36.5)]
ADD_TRACKS = [((8.64, 43.75), (7.73, 42.68), pcbnew.F_Cu),   # J8 GND pin -> shield tab
              ((21.80, 9.92), (22.54, 10.09), pcbnew.F_Cu)]  # C23 GND pad -> stitching via

removed = 0
for t in list(board.GetTracks()):
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND':
        x, y = pcbnew.ToMM(t.GetPosition().x) - OX, pcbnew.ToMM(t.GetPosition().y) - OY
        if any(math.hypot(x - a, y - b) < 0.1 for a, b in REMOVE_VIAS):
            board.Remove(t); removed += 1
for (a, b, layer) in ADD_TRACKS:
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(mm(OX + a[0]), mm(OY + a[1])))
    t.SetEnd(pcbnew.VECTOR2I(mm(OX + b[0]), mm(OY + b[1])))
    t.SetWidth(mm(0.25)); t.SetLayer(layer); t.SetNet(gnd)
    board.Add(t)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(PCB)
print('removed vias', removed, '| added tracks', len(ADD_TRACKS))
