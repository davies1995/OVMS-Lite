"""Connect one SMD pad to its net with a new via + straight track, searching for a legal spot.
usage: link_pad.py REF PAD [radius_mm]"""
import sys, math
from pcb_common import *
OX, OY = 100.0, 50.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
ref, padnum = sys.argv[1], sys.argv[2]
RAD = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
VIA_D, DRILL, TW, CLR = 0.45, 0.2, 0.2, 0.17

board = pcbnew.LoadBoard(PCB)
fp = board.FindFootprintByReference(ref)
pad = [p for p in fp.Pads() if p.GetNumber() == padnum][0]
net = pad.GetNet(); netname = pad.GetNetname()
layer = pad.GetLayer() if not fp.IsFlipped() else pcbnew.B_Cu
px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)

items = []   # (layer or None for all, x1,y1,x2,y2, halfwidth, net)
for t in board.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        items.append((None, pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), None, None, pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, t.GetNetname()))
    else:
        items.append((t.GetLayer(), pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y), pcbnew.ToMM(t.GetWidth()) / 2, t.GetNetname()))
pads = [p for f in board.GetFootprints() for p in f.Pads()]
rule_areas = [z for z in board.Zones() if z.GetIsRuleArea()] + [z for f in board.GetFootprints() for z in f.Zones() if z.GetIsRuleArea()]


def dseg(qx, qy, x1, y1, x2, y2):
    if x2 is None:
        return math.hypot(qx - x1, qy - y1)
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((qx - x1) * dx + (qy - y1) * dy) / L))
    return math.hypot(qx - (x1 + t * dx), qy - (y1 + t * dy))


def seg_seg(a, b, c, d):
    # min distance between segments ab and cd (sampled, adequate at this scale)
    best = 1e9
    for k in range(21):
        t = k / 20
        qx, qy = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        best = min(best, dseg(qx, qy, c[0], c[1], d[0] if d else None, d[1] if d else None))
    return best


def via_ok(x, y):
    r = VIA_D / 2
    v = pcbnew.VECTOR2I(mm(x), mm(y))
    for (ly, x1, y1, x2, y2, hw, n) in items:
        if n == netname and ly is not None:
            continue
        need = r + hw + (0.3 if (x2 is None) else CLR)
        if dseg(x, y, x1, y1, x2, y2) < need:
            return False
    for p in pads:
        if p.GetNetname() != netname and p.HitTest(v, mm(r + CLR)):
            return False
        if p.GetDrillSize().x > 0 and math.hypot(pcbnew.ToMM(p.GetPosition().x) - x, pcbnew.ToMM(p.GetPosition().y) - y) < pcbnew.ToMM(p.GetDrillSize().x) / 2 + r + 0.3:
            return False
    return not any(z.GetDoNotAllowVias() and z.Outline().Contains(v) for z in rule_areas)


def track_ok(x, y):
    for (ly, x1, y1, x2, y2, hw, n) in items:
        if n == netname or (ly is not None and ly != layer):
            continue
        if seg_seg((px, py), (x, y), (x1, y1), (x2, y2) if x2 is not None else None) < TW / 2 + hw + CLR:
            return False
    for p in pads:
        if p.GetNetname() == netname or not p.IsOnLayer(layer):
            continue
        for k in range(21):
            t = k / 20
            q = pcbnew.VECTOR2I(mm(px + t * (x - px)), mm(py + t * (y - py)))
            if p.HitTest(q, mm(TW / 2 + CLR)):
                return False
    return True


best = None
steps = int(RAD / 0.1)
for i in range(-steps, steps + 1):
    for j in range(-steps, steps + 1):
        x, y = px + i * 0.1, py + j * 0.1
        d = math.hypot(x - px, y - py)
        if d > RAD or (best and d >= best[0]):
            continue
        # keep the via out of the pad itself (no via-in-pad: solder wicking)
        if pad.HitTest(pcbnew.VECTOR2I(mm(x), mm(y)), mm(VIA_D / 2 + 0.1)):
            continue
        if via_ok(x, y) and track_ok(x, y):
            best = (d, x, y)
if not best:
    sys.exit('no legal spot found within %.1f mm' % RAD)
d, x, y = best
v = pcbnew.PCB_VIA(board); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(DRILL))
v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net); board.Add(v)
t = pcbnew.PCB_TRACK(board); t.SetStart(pad.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(mm(x), mm(y)))
t.SetWidth(mm(TW)); t.SetLayer(layer); t.SetNet(net); board.Add(t)
board.Save(PCB)
print('%s.%s (%s) linked to new via at (%.2f, %.2f), track %.2f mm on %s' % (ref, padnum, netname, x - OX, y - OY, d, board.GetLayerName(layer)))
