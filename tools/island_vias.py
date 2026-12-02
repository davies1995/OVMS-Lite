"""Drop small GND vias into GND zone fragments that have no via (fine grid search inside each fragment)."""
from pcb_common import *
import math
OX, OY = 100.0, 50.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
VIA_D, DRILL, CLR, STEP, PER_ISLAND = 0.45, 0.2, 0.16, 0.25, 2
board = pcbnew.LoadBoard(PCB)
gnd = board.FindNet('GND')


def collect():
    segs = []
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            segs.append((pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), None, None, pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, t.GetNetname()))
        else:
            segs.append((pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y), pcbnew.ToMM(t.GetWidth()) / 2, t.GetNetname()))
    return segs


def dseg(px, py, x1, y1, x2, y2):
    if x2 is None:
        return math.hypot(px - x1, py - y1)
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
rule_areas = [z for z in board.Zones() if z.GetIsRuleArea()] + [z for fp in board.GetFootprints() for z in fp.Zones() if z.GetIsRuleArea()]
other_zones = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() != 'GND']
segs = collect()
anchors = [pcbnew.VECTOR2I(mm(s[0]), mm(s[1])) for s in segs if s[2] is None and s[5] == 'GND']
anchors += [p.GetPosition() for p in pads if p.GetNetname() == 'GND' and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
r = VIA_D / 2
total = 0
for z in board.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != 'GND':
        continue
    for layer in z.GetLayerSet().Seq():
        fill = z.GetFilledPolysList(layer)
        for i in range(fill.OutlineCount()):
            poly = pcbnew.SHAPE_POLY_SET(); poly.AddOutline(fill.Outline(i))
            if any(poly.Contains(a) for a in anchors):
                continue
            bb = fill.Outline(i).BBox()
            placed = 0
            y = pcbnew.ToMM(bb.GetY()) + r
            while y < pcbnew.ToMM(bb.GetBottom()) - r and placed < PER_ISLAND:
                x = pcbnew.ToMM(bb.GetX()) + r
                while x < pcbnew.ToMM(bb.GetRight()) - r and placed < PER_ISLAND:
                    p = pcbnew.VECTOR2I(mm(x), mm(y))
                    # whole via disc must lie in this fragment
                    ok = all(poly.Contains(pcbnew.VECTOR2I(mm(x + r * math.cos(a)), mm(y + r * math.sin(a))))
                             for a in [k * math.pi / 4 for k in range(8)]) and poly.Contains(p)
                    if ok:
                        ok = all((dseg(x, y, s[0], s[1], s[2], s[3]) >= r + s[4] + 0.3) if s[2] is None   # any via: hole spacing
                                 else (dseg(x, y, s[0], s[1], s[2], s[3]) >= r + s[4] + CLR or s[5] == 'GND')
                                 for s in segs)
                    if ok:
                        for pd in pads:
                            if pd.GetNetname() != 'GND' and pd.HitTest(p, mm(r + CLR)):
                                ok = False; break
                            if pd.GetDrillSize().x > 0 and math.hypot(pcbnew.ToMM(pd.GetPosition().x) - x, pcbnew.ToMM(pd.GetPosition().y) - y) < pcbnew.ToMM(pd.GetDrillSize().x) / 2 + r + 0.25:
                                ok = False; break
                    if ok:
                        ok = not any(rz.GetDoNotAllowVias() and rz.Outline().Contains(p) for rz in rule_areas)
                    if ok:
                        # inner-layer copper of other nets (e.g. VBAT_MDM plane) is refilled around the via; tracks checked above
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(p); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(DRILL))
                        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(gnd)
                        board.Add(v)
                        segs.append((x, y, None, None, r, 'GND')); anchors.append(p)
                        placed += 1; total += 1
                        print('via in %s fragment at (%.2f, %.2f)' % (board.GetLayerName(layer), x - OX, y - OY))
                    x += STEP
                y += STEP
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(PCB)
print('island vias added:', total)
