"""Add footprints that exist in the netlist but not on the routed board, placing each in the nearest free spot
(courtyard clear of all parts on that side, inside board) around a target pad. Also sync values/fields + paths."""
from pcb_common import *
import math
OX, OY, W, LEN = 100.0, 50.0, 61.0, 120.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
# ref: (anchor ref, anchor pad, preferred sides)
TARGET = {'C6': ('R8', '2', 'BF'), 'C64': ('U16', '62', 'BF'), 'D19': ('U16', '38', 'BF'), 'TP1': ('U16', '85', 'FB'), 'TP2': ('U16', '15', 'BF'),
          'R95': ('J1', '2', 'BF'), 'R96': ('J1', '2', 'BF'), 'C65': ('J1', '2', 'BF'), 'JP9': ('J1', '2', 'FB'),
          'Q7': ('U1', '3', 'FB'), 'R103': ('U1', '3', 'FB'), 'R104': ('U1', '3', 'FB'), 'JP10': ('U1', '3', 'FB'), 'U20': ('U1', '3', 'FB'), 'C69': ('U1', '3', 'FB'), 'R100': ('U1', '3', 'FB'), 'R99': ('U1', '3', 'FB'), 'R101': ('U1', '3', 'FB'), 'R102': ('U1', '3', 'FB'), 'C68': ('U1', '3', 'FB'), 'U19': ('U1', '3', 'FB'), 'C66': ('U1', '3', 'FB'), 'C67': ('U1', '3', 'FB'), 'R97': ('U1', '3', 'FB'), 'R98': ('U1', '3', 'FB'), 'RV1': ('U1', '3', 'F'), 'TP3': ('U1', '3', 'F'),
          'U21': ('U4', '1', 'BF'), 'C70': ('U4', '1', 'BF'), 'R105': ('U4', '1', 'BF'), 'R106': ('U4', '1', 'BF'), 'R107': ('U4', '1', 'BF'), 'C71': ('U4', '1', 'BF')}
# 2.54 mm jumper headers (since 2026-12-03): re-placed on top, near where each solder jumper used to be
import json as _json
_jp = os.path.join(PROJ, 'tools', 'jp_positions.json')
if os.path.exists(_jp):
    for _r, (_x, _y, _s) in _json.load(open(_jp)).items():
        TARGET[_r] = ('XY', (_x, _y), 'F')
# jumpers that found no copper-free spot: group them just above the OBD plug (ALLOW_CLASH=1, then strip + re-route)
if os.environ.get('JP_GROUP'):
    for _r in os.environ['JP_GROUP'].split(','):
        TARGET[_r] = ('XY', (OX + 44.0, OY + 104.0), 'F')
# exact placements (board-local mm, rot, side) for parts that must sit at a defined spot
FIXEDPOS = {'J9': (30.5, 118.0, 0, 'F')}     # OBD rear face 2.0 mm inside the bottom edge; shroud overhangs

comps, pads = read_netlist()
board = pcbnew.LoadBoard(PCB)
fps = {f.GetReference(): f for f in board.GetFootprints()}
netobj = {}


def getnet(name):
    n = board.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n)
    return n


def crt(fp, inflate=0.25):
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    poly = fp.GetCourtyard(layer)
    bb = poly.BBox() if poly.OutlineCount() else fp.GetBoundingBox(False)
    return (pcbnew.ToMM(bb.GetX()) - inflate, pcbnew.ToMM(bb.GetY()) - inflate, pcbnew.ToMM(bb.GetRight()) + inflate, pcbnew.ToMM(bb.GetBottom()) + inflate)


def is_tht(fp):
    return any(p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in fp.Pads())


def occupied(side, me=None, both=False):
    out = []
    for f in board.GetFootprints():
        if me is not None and f.GetReference() == me:
            continue
        if f.GetReference() in PENDING:          # not yet placed (still at the origin)
            continue
        if both or is_tht(f) or (f.IsFlipped() == (side == 'B')):
            out.append(crt(f, 0.0))
    return out


PENDING = set()


def ov(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


TRACKS = list(board.Tracks())


def copper_clash(fp, clr=0.25):
    """any existing track/via of another net within clr of one of fp's pads (on the pad's copper layers)"""
    for p in fp.Pads():
        for layer in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):   # In1 = GND plane (zone only)
            if not p.IsOnLayer(layer):
                continue
            ps = p.GetEffectiveShape(layer)
            for t in TRACKS:
                if t.GetNetname() == pads.get((fp.GetReference(), p.GetNumber())):
                    continue
                if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() != layer:
                    continue
                if ps.Collide(t.GetEffectiveShape(layer), mm(clr)):
                    return True
    return False


for c in comps:
    ref = c['ref']
    if ref in fps:
        f = fps[ref]
        if f.GetValue() != c['value']:
            print('value %s: %s -> %s' % (ref, f.GetValue(), c['value'])); f.SetValue(c['value'])
        continue
    if not c['fp']:
        continue
    lib, name = c['fp'].split(':')
    fp = pcbnew.FootprintLoad(libpath(lib), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name)); fp.SetReference(ref); fp.SetValue(c['value'])
    fp.SetPath(pcbnew.KIID_PATH(c['sheet_tstamps'] + c['tstamp']))
    for p in fp.Pads():
        n = pads.get((ref, p.GetNumber()))
        if n:
            p.SetNet(getnet(n))
    board.Add(fp)
    PENDING.add(ref)
    if ref in FIXEDPOS:
        PENDING.discard(ref)
        x, y, rot, side = FIXEDPOS[ref]
        if side == 'B':
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot); fp.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
        print('placed %s at fixed (%.2f, %.2f) rot %d side %s' % (ref, x, y, rot, side))
        continue
    aref, apad, sides = TARGET[ref]
    if aref == 'XY':                       # anchor = absolute board coordinates (mm), e.g. a removed part's old spot
        tx, ty = apad
    else:
        ap = [p for p in fps[aref].Pads() if p.GetNumber() == apad][0].GetPosition()
        tx, ty = pcbnew.ToMM(ap.x), pcbnew.ToMM(ap.y)
    done = False
    for rad in [i * 0.25 for i in range(0, 80)]:
        n = max(1, int(2 * math.pi * rad / 0.3))
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = tx + rad * math.cos(a), ty + rad * math.sin(a)
            for side in sides:
                for rot in (0, 90):
                    if fp.IsFlipped() != (side == 'B'):
                        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
                    fp.SetOrientationDegrees(rot); fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
                    r = crt(fp, 0.25)
                    if r[0] < OX + 0.5 or r[1] < OY + 0.5 or r[2] > OX + W - 0.5 or r[3] > OY + LEN - 0.5:
                        continue
                    if any(ov(r, o) for o in occupied(side, me=ref, both=is_tht(fp))):
                        continue
                    if not os.environ.get('ALLOW_CLASH') and copper_clash(fp):
                        continue
                    done = True
                    print('placed %s on %s at (%.2f, %.2f) rot %d, %.1f mm from %s.%s' % (ref, side, x - OX, y - OY, rot, rad, aref, apad))
                    break
                if done: break
            if done: break
        if done: break
    PENDING.discard(ref)
    if not done:
        print('COULD NOT PLACE', ref)
board.Save(PCB)
