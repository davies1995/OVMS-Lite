"""Find GND zone fill fragments (per copper layer) that contain no GND via / through-hole GND pad."""
from pcb_common import *
OX, OY = 100.0, 50.0
board = pcbnew.LoadBoard(os.path.join(PROJ, 'OVMS-Lite.kicad_pcb'))
anchors = [t.GetPosition() for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND']
anchors += [p.GetPosition() for fp in board.GetFootprints() for p in fp.Pads()
            if p.GetNetname() == 'GND' and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
for z in board.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != 'GND':
        continue
    for layer in z.GetLayerSet().Seq():
        fill = z.GetFilledPolysList(layer)
        for i in range(fill.OutlineCount()):
            ol = fill.Outline(i)
            poly = pcbnew.SHAPE_POLY_SET(); poly.AddOutline(ol)
            if not any(poly.Contains(a) for a in anchors):
                bb = ol.BBox()
                print('%s island %d: x %.1f..%.1f y %.1f..%.1f area %.2f mm2' % (board.GetLayerName(layer), i,
                      pcbnew.ToMM(bb.GetX()) - OX, pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetY()) - OY,
                      pcbnew.ToMM(bb.GetBottom()) - OY, ol.Area() / 1e12))
