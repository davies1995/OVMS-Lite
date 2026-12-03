"""Silkscreen tidy (idempotent):
 1. tent all vias (front+back)
 2. hide reference text of small passives/discretes (still on Fab layer via ${REFERENCE})
 3. place visible references: candidate grid around/inside the courtyard, 1.0 / 0.8 mm text; must clear exposed pads,
    other silk text and other footprints' silk drawings, and the board edge
 4. board-level labels (title, polarity, switch legend, LED functions) placed at the nearest clear spot to a target."""
import re, math
from pcb_common import *
OX, OY, W, LEN = 100.0, 50.0, 61.0, 120.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
HIDE = re.compile(r'^(R|C|L|Q|JP|TH|FB)\d+$|^D(1|2|3|4|7|10|11|12|14|15|17|18|19)$')
board = pcbnew.LoadBoard(PCB)

for t in board.Tracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        t.SetFrontTentingMode(pcbnew.TENTING_MODE_TENTED)
        t.SetBackTentingMode(pcbnew.TENTING_MODE_TENTED)

# remove our previous board-level texts (re-created below)
old = [d for d in board.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]
for d in old:
    board.Delete(d)

fps = list(board.GetFootprints())
SIDES = (pcbnew.F_SilkS, pcbnew.B_SilkS)
pads = {s: [] for s in SIDES}
art = {s: [] for s in SIDES}          # (owner ref, rect) footprint silk drawings
for f in fps:
    for p in f.Pads():
        bb = p.GetBoundingBox(); r = (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom())
        if p.IsOnLayer(pcbnew.F_Cu): pads[pcbnew.F_SilkS].append(r)
        if p.IsOnLayer(pcbnew.B_Cu): pads[pcbnew.B_SilkS].append(r)
    for g in f.GraphicalItems():
        if g.GetLayer() in SIDES and not isinstance(g, pcbnew.PCB_TEXT):
            bb = g.GetBoundingBox(); art[g.GetLayer()].append((f.GetReference(), (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom())))
texts = {s: [] for s in SIDES}


def ov(a, b, m=0):
    return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])


def clear(r, side, owner=None):
    if r[0] < mm(OX + 0.3) or r[1] < mm(OY + 0.3) or r[2] > mm(OX + W - 0.3) or r[3] > mm(OY + LEN - 0.3):
        return False
    if any(ov(r, p, mm(0.15)) for p in pads[side]):
        return False
    if any(ov(r, t, mm(0.1)) for t in texts[side]):
        return False
    # silk lines: segments' bboxes; allow a text to sit *inside* a large outline (bbox covering it fully) is still a clash,
    # so only test thin items (lines) by their bbox and big shapes by their border band
    for o, a in art[side]:
        w, h = a[2] - a[0], a[3] - a[1]
        if min(w, h) < mm(0.4):                      # thin line
            if ov(r, a, mm(0.1)):
                return False
        else:                                         # rectangle/circle outline: test the four border bands
            band = mm(0.2)
            for e in ((a[0], a[1], a[2], a[1] + band), (a[0], a[3] - band, a[2], a[3]),
                      (a[0], a[1], a[0] + band, a[3]), (a[2] - band, a[1], a[2], a[3])):
                if ov(r, e, mm(0.1)):
                    return False
    return True


def place_text(item, side, cx, cy, ring, sizes=(1.0, 0.8), owner=None, angles=(0, 90)):
    for size in sizes:
        item.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); item.SetTextThickness(mm(max(0.12, size * 0.15)))
        for rad in ring:
            n = max(1, int(2 * math.pi * rad / 0.5)) if rad else 1
            for k in range(n):
                a = 2 * math.pi * k / n
                x, y = cx + mm(rad * math.cos(a)), cy + mm(rad * math.sin(a))
                for ang in angles:
                    item.SetTextAngleDegrees(ang)
                    item.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
                    bb = item.GetBoundingBox(); r = (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom())
                    if clear(r, side, owner):
                        texts[side].append(r)
                        return True
    return False


lab_fail = []

# --- READ-ONLY switch legend first (highest priority for space) ---------------------------------------------------
# C&K PCM12SMTR datasheet (Littelfuse, rev 03/14/25): POS.1 = slider toward terminal 1 -> 1-2 closed;
# POS.2 = slider toward terminal 3 -> 2-3 closed. Here pin1 = +3V3, pin2 = CAN_RO, pin3 = GND, so the slider at the
# pin-1 end = READ-ONLY and at the pin-3 end = READ/WRITE. Each legend must sit at its own end of the switch.
sw = board.FindFootprintByReference('SW3')
sp = {p.GetNumber(): p.GetPosition() for p in sw.Pads() if p.GetNumber()}
sw_side = pcbnew.B_SilkS if sw.IsFlipped() else pcbnew.F_SilkS
cb = sw.GetCourtyard(pcbnew.F_CrtYd).BBox()
cx = cb.GetCenter().x
for text, pin in (('R/O', '1'), ('R/W', '3')):
    py = sp[pin].y
    sgn = -1 if py < sp['2'].y else 1                       # which way along the slide axis this end lies
    end_y = cb.GetY() - mm(0.7) if sgn < 0 else cb.GetBottom() + mm(0.7)
    t = pcbnew.PCB_TEXT(board); t.SetText(text); t.SetLayer(sw_side); t.SetMirrored(sw_side == pcbnew.B_SilkS); board.Add(t)
    cands = [(cx, end_y), (cb.GetX() + mm(1.2), end_y), (cb.GetRight() - mm(1.2), end_y)]
    cands += [(cb.GetRight() + mm(dx), py + sgn * mm(dy)) for dx in (1.2, 1.6, 2.2) for dy in (0.5, 1.0, 1.5, 2.0)]
    ok = False
    for (x, y) in cands:
        if place_text(t, sw_side, x, y, [0, 0.2], sizes=(1.0, 0.8, 0.7), angles=(0, 90)):
            ty = t.GetPosition().y
            other = sp['3' if pin == '1' else '1'].y
            if abs(ty - py) < abs(ty - other):
                ok = True; break
            texts[sw_side].pop()
    if not ok:
        board.Delete(t); lab_fail.append(text)

# --- reference designators ---------------------------------------------------------------------------------------
hidden = placed = 0
fails = []
order = sorted(fps, key=lambda f: -f.GetBoundingBox(False).GetArea())
for f in order:
    ref = f.GetReference(); rf = f.Reference()
    if HIDE.match(ref) or ref.startswith('H') or ref.startswith('#'):
        rf.SetVisible(False); hidden += 1; continue
    rf.SetVisible(True)
    side = pcbnew.B_SilkS if f.IsFlipped() else pcbnew.F_SilkS
    rf.SetLayer(side); rf.SetMirrored(f.IsFlipped())
    cl = pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd
    cbb = f.GetCourtyard(cl).BBox() if f.GetCourtyard(cl).OutlineCount() else f.GetBoundingBox(False)
    half = max(cbb.GetWidth(), cbb.GetHeight()) / 2e6
    ring = [0] + [half * k / 4 for k in range(1, 5)] + [half + 0.6 + 0.4 * k for k in range(0, 8)]
    if place_text(rf, side, cbb.GetCenter().x, cbb.GetCenter().y, ring, owner=ref):
        placed += 1
    else:
        rf.SetVisible(False); fails.append(ref)

# --- other board-level labels --------------------------------------------------------------------------------------
LABELS = [('PWR', 'D8', None), ('CHG', 'D5', None), ('FULL', 'D6', None), ('R/O ON', 'D9', None), ('NET', 'D13', None),
          ('+', 'J10', '1'), ('+', 'J11', '1'), ('RST', 'SW1', None),
          ('BOOT', 'SW2', None), ('MDM PWR', 'SW4', None), ('FAN 3.7V', 'J11', None), ('BATT 1S', 'J10', None),
          ('OVMS-Lite rev A', None, None)]
for text, tref, tpad in LABELS:
    t = pcbnew.PCB_TEXT(board); t.SetText(text)
    if tref:
        f = board.FindFootprintByReference(tref)
        side = pcbnew.B_SilkS if f.IsFlipped() else pcbnew.F_SilkS
        pos = [p for p in f.Pads() if p.GetNumber() == tpad][0].GetPosition() if tpad else f.GetPosition()
    else:
        side, pos = pcbnew.B_SilkS, pcbnew.VECTOR2I(mm(OX + W / 2), mm(OY + 96))
    t.SetLayer(side); t.SetMirrored(side == pcbnew.B_SilkS)
    board.Add(t)
    sizes = (1.2, 1.0) if text == 'OVMS-Lite rev A' else (0.9, 0.8)
    ring = [0.8 + 0.3 * k for k in range(0, 40)] if tref else [0.4 * k for k in range(0, 60)]
    if not place_text(t, side, pos.x, pos.y, ring, sizes=sizes):
        board.Delete(t); lab_fail.append(text)
board.Save(PCB)
print('refs: hidden %d passives, placed %d, no clean spot %s' % (hidden, placed, fails))
print('labels not placed:', lab_fail or 'none')
