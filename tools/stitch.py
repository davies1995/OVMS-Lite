"""Add GND stitching vias on a grid wherever there is room (all layers), then refill zones and save.
Run with KiCad's python after importing the routed SES."""
from pcb_common import *
import math

PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
OX, OY, W, LEN = 100.0, 50.0, 61.0, 120.0
GRID, VIA_D, VIA_DRILL, CLR, EDGE = 2.5, 0.5, 0.25, 0.25, 1.0
KEEPOUT = [(0, 0, 21, 7.5)]          # ESP32 antenna

board = pcbnew.LoadBoard(PCB)
gnd = board.FindNet('GND')
tracks = list(board.GetTracks())
pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
segs = []
for t in tracks:
    if t.Type() == pcbnew.PCB_VIA_T:
        segs.append((pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), None, None, pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2))
    else:
        segs.append((pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y), pcbnew.ToMM(t.GetWidth()) / 2))


def dseg(px, py, x1, y1, x2, y2):
    if x2 is None:
        return math.hypot(px - x1, py - y1)
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


# rule areas from footprints (e.g. SIM7600 keep-out square) block vias too
rule_areas = [z for z in board.Zones() if z.GetIsRuleArea()]
for fp in board.GetFootprints():
    rule_areas += [z for z in fp.Zones() if z.GetIsRuleArea()]

added = 0
r = VIA_D / 2
y = OY + EDGE + 0.5
while y < OY + LEN - EDGE:
    x = OX + EDGE + 0.5
    while x < OX + W - EDGE:
        lx, ly = x - OX, y - OY
        ok = not any(a <= lx <= c and b <= ly <= d for a, b, c, d in KEEPOUT)
        p = pcbnew.VECTOR2I(mm(x), mm(y))
        if ok:
            for (x1, y1, x2, y2, hw) in segs:
                if dseg(x, y, x1, y1, x2, y2) < r + hw + CLR:
                    ok = False; break
        if ok:
            for pd in pads:
                if pd.HitTest(p, mm(r + CLR)):
                    ok = False; break
                if pd.GetDrillSize().x > 0 and math.hypot(pcbnew.ToMM(pd.GetPosition().x) - x, pcbnew.ToMM(pd.GetPosition().y) - y) < pcbnew.ToMM(pd.GetDrillSize().x) / 2 + r + 0.3:
                    ok = False; break
        if ok:
            for z in rule_areas:
                if z.GetDoNotAllowVias() and z.Outline().Contains(p):
                    ok = False; break
        if ok:
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(p); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(gnd)
            board.Add(v)
            segs.append((x, y, None, None, r))
            added += 1
        x += GRID
    y += GRID
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(PCB)
print('stitching vias added:', added)
