"""Move a 1-pad test point to the nearest spot where a straight track from an anchor pad (same layer) is legal,
then add that track. usage: tp_place.py TP ANCHOR_REF ANCHOR_PAD F|B [radius]"""
import sys, math
from pcb_common import *
OX, OY, W, LEN = 100.0, 50.0, 61.0, 120.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
tpref, aref, apad, side = sys.argv[1:5]
RAD = float(sys.argv[5]) if len(sys.argv) > 5 else 6.0
CLR, TW = 0.3, 0.2
layer = pcbnew.F_Cu if side == 'F' else pcbnew.B_Cu
board = pcbnew.LoadBoard(PCB)
tp = board.FindFootprintByReference(tpref)
anc = [p for p in board.FindFootprintByReference(aref).Pads() if p.GetNumber() == apad][0]
netname = anc.GetNetname()
ax, ay = anc.GetPosition().x, anc.GetPosition().y
tracks = list(board.Tracks())
others = [p for f in board.GetFootprints() if f.GetReference() != tpref for p in f.Pads()]


def crt(fp, infl=0.0):
    l = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    bb = fp.GetCourtyard(l).BBox() if fp.GetCourtyard(l).OutlineCount() else fp.GetBoundingBox(False)
    return (bb.GetX() - mm(infl), bb.GetY() - mm(infl), bb.GetRight() + mm(infl), bb.GetBottom() + mm(infl))


def ov(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


occ = [crt(f) for f in board.GetFootprints() if f.GetReference() != tpref and
       (f.IsFlipped() == (side == 'B') or any(p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in f.Pads()))]
if tp.IsFlipped() != (side == 'B'):
    tp.Flip(tp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
best = None
steps = int(RAD / 0.1)
probe = pcbnew.PCB_TRACK(board); probe.SetLayer(layer); probe.SetWidth(mm(TW))
for i in range(-steps, steps + 1):
    for j in range(-steps, steps + 1):
        x, y = ax + mm(i * 0.1), ay + mm(j * 0.1)
        d = math.hypot(i * 0.1, j * 0.1)
        if d > RAD or d < 1.0 or (best and d >= best[0]):
            continue
        tp.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
        r = crt(tp, 0.2)
        if r[0] < mm(OX + 0.5) or r[1] < mm(OY + 0.5) or r[2] > mm(OX + W - 0.5) or r[3] > mm(OY + LEN - 0.5):
            continue
        if any(ov(r, o) for o in occ):
            continue
        probe.SetStart(anc.GetPosition()); probe.SetEnd(pcbnew.VECTOR2I(int(x), int(y)))
        tshape = probe.GetEffectiveShape(layer)
        tpshape = tp.Pads()[0].GetEffectiveShape(layer)
        bad = False
        for t in tracks:
            if t.GetNetname() == netname or (t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() != layer):
                continue
            ts = t.GetEffectiveShape(layer)
            if ts.Collide(tshape, mm(CLR)) or ts.Collide(tpshape, mm(CLR)):
                bad = True; break
        if not bad:
            for p in others:
                if p.GetNetname() == netname or not p.IsOnLayer(layer):
                    continue
                ps = p.GetEffectiveShape(layer)
                if ps.Collide(tshape, mm(CLR)) or ps.Collide(tpshape, mm(CLR)):
                    bad = True; break
        if not bad:
            best = (d, int(x), int(y))
if not best:
    sys.exit('no legal spot within %.1f mm' % RAD)
d, x, y = best
tp.SetPosition(pcbnew.VECTOR2I(x, y))
t = pcbnew.PCB_TRACK(board); t.SetLayer(layer); t.SetWidth(mm(TW)); t.SetNet(anc.GetNet())
t.SetStart(anc.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(x, y)); board.Add(t)
board.Save(PCB)
print('%s moved to (%.2f, %.2f) on %s, %.1f mm track to %s.%s' % (tpref, pcbnew.ToMM(x) - OX, pcbnew.ToMM(y) - OY, side, d, aref, apad))
