"""Route one low-current connection through a crowded board with a grid A* search (run with KiCad's python).
Used where Freerouting gives up because the net class forces wide tracks (e.g. a <1 mA feed on a Power net).
usage: astar_route.py NET FROM TO [width_mm]   (TO may be ANY[:x0,y0,x1,y1] = any own-net copper >10 mm away)
  FROM / TO = REF.PAD (pad centre, on the pad's copper layer) or x,y,LAYER in board-local mm (LAYER = F|B|In2)
Routes on F.Cu, In2.Cu and B.Cu (In1 = GND plane, vias pass through it). Obstacles: other nets' tracks, vias, pads,
foreign zone fills on In2 (e.g. VBAT_MDM), keepouts, board edge. Own-net copper is free. Run DRC afterwards."""
import sys, math, heapq
from pcb_common import *
OX, OY, W, LEN = 100.0, 50.0, 61.0, 120.0
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
G = 0.1                                   # grid (mm)
CLR, CLR_RF, EDGE = 0.2, 0.3, 0.35
VIA_D, VIA_DR, VIA_COST = 0.5, 0.25, 3.0  # via cost in mm of track
net_name, a_spec, b_spec = sys.argv[1], sys.argv[2], sys.argv[3]
TW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25

board = pcbnew.LoadBoard(PCB)
net = board.FindNet(net_name)
assert net, net_name
LAYERS = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
LNAME = {'F': pcbnew.F_Cu, 'In2': pcbnew.In2_Cu, 'B': pcbnew.B_Cu}


def endpoint(spec):
    if '.' in spec and ',' not in spec:
        ref, num = spec.split('.')
        fp = board.FindFootprintByReference(ref)
        p = [q for q in fp.Pads() if q.GetNumber() == num][0]
        assert p.GetNetname() == net_name, (spec, p.GetNetname())
        pos = p.GetPosition()
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            lays = LAYERS
        else:
            lays = [pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu]
        return pcbnew.ToMM(pos.x) - OX, pcbnew.ToMM(pos.y) - OY, lays
    x, y, l = spec.split(',')
    return float(x), float(y), [LNAME[l]]


ax, ay, alay = endpoint(a_spec)
ANY = b_spec.upper().startswith('ANY')          # ANY[:x0,y0,x1,y1] = any own-net copper > 10 mm from FROM
if ANY:
    box = [float(v) for v in b_spec.split(':')[1].split(',')] if ':' in b_spec else [0, 0, W, LEN]
    bx, by, blay = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, LAYERS
else:
    bx, by, blay = endpoint(b_spec)
if ANY:
    X0, Y0, X1, Y1 = max(0.0, min(ax, box[0]) - 3), max(0.0, min(ay, box[1]) - 3), min(W, max(ax, box[2]) + 3), min(LEN, max(ay, box[3]) + 3)
else:
    X0, Y0 = max(0.0, min(ax, bx) - 8), max(0.0, min(ay, by) - 8)
    X1, Y1 = min(W, max(ax, bx) + 8), min(LEN, max(ay, by) + 8)
NX, NY = int((X1 - X0) / G) + 1, int((Y1 - Y0) / G) + 1
print('grid %d x %d x %d, net %s, %s -> %s' % (NX, NY, len(LAYERS), net_name, a_spec, b_spec))

# blocked[k] for track centre, vblock for via centre (bytearrays, 1 = blocked)
tblk = [bytearray(NX * NY) for _ in LAYERS]
vblk = bytearray(NX * NY)


def seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def block_seg(arrs, x1, y1, x2, y2, half, r):
    """block cells within (half + r) of segment, on every array in arrs."""
    R = half + r
    i0, i1 = int((min(x1, x2) - R - X0) / G) - 1, int((max(x1, x2) + R - X0) / G) + 2
    j0, j1 = int((min(y1, y2) - R - Y0) / G) - 1, int((max(y1, y2) + R - Y0) / G) + 2
    for j in range(max(0, j0), min(NY, j1)):
        py = Y0 + j * G
        for i in range(max(0, i0), min(NX, i1)):
            px = X0 + i * G
            if seg_dist(px, py, x1, y1, x2, y2) < R:
                for a in arrs:
                    a[j * NX + i] = 1


def block_rect(arrs, xa, ya, xb, yb, r):
    for j in range(max(0, int((ya - r - Y0) / G)), min(NY, int((yb + r - Y0) / G) + 2)):
        for i in range(max(0, int((xa - r - X0) / G)), min(NX, int((xb + r - X0) / G) + 2)):
            for a in arrs:
                a[j * NX + i] = 1


def clr_of(n):
    return CLR_RF if any(k in n for k in ('ANT', '_RF', 'GNSS_DC')) else CLR


def mmx(v): return pcbnew.ToMM(v) - OX
def mmy(v): return pcbnew.ToMM(v) - OY


inroi = lambda x, y, m=3: X0 - m <= x <= X1 + m and Y0 - m <= y <= Y1 + m
# tracks + vias
for t in board.GetTracks():
    n = t.GetNetname()
    if n == net_name:
        continue
    c = clr_of(n)
    if t.Type() == pcbnew.PCB_VIA_T:
        x, y = mmx(t.GetPosition().x), mmy(t.GetPosition().y)
        if not inroi(x, y):
            continue
        h = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2
        block_seg(tblk, x, y, x, y, h, c + TW / 2 + 0.03)
        block_seg([vblk], x, y, x, y, h, c + VIA_D / 2 + 0.03)
    else:
        x1, y1, x2, y2 = mmx(t.GetStart().x), mmy(t.GetStart().y), mmx(t.GetEnd().x), mmy(t.GetEnd().y)
        if not (inroi(x1, y1, 20) or inroi(x2, y2, 20)):
            continue
        L = t.GetLayer()
        if L not in LAYERS and L != pcbnew.In1_Cu:
            continue
        h = pcbnew.ToMM(t.GetWidth()) / 2
        if L in LAYERS:
            block_seg([tblk[LAYERS.index(L)]], x1, y1, x2, y2, h, c + TW / 2 + 0.03)
        block_seg([vblk], x1, y1, x2, y2, h, c + VIA_D / 2 + 0.03)
# pads (bounding box of the pad shape, conservative)
for fp in board.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        xa, ya, xb, yb = mmx(bb.GetX()), mmy(bb.GetY()), mmx(bb.GetRight()), mmy(bb.GetBottom())
        if not (inroi(xa, ya, 5) or inroi(xb, yb, 5)):
            continue
        own = p.GetNetname() == net_name and p.GetNetname() != ''
        drilled = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if own and not drilled:
            continue
        c = clr_of(p.GetNetname())
        if own:                                # own THT pad: tracks may touch it, vias must keep hole clearance
            block_rect([vblk], xa, ya, xb, yb, 0.25 + VIA_D / 2)
            continue
        lays = [i for i, L in enumerate(LAYERS) if p.IsOnLayer(L)]
        if drilled:
            lays = [0, 1, 2]
        block_rect([tblk[i] for i in lays], xa, ya, xb, yb, c + TW / 2 + 0.03)
        block_rect([vblk], xa, ya, xb, yb, max(c, 0.25) + VIA_D / 2 + 0.03)
# zones: foreign fills on In2 (copper pours other than GND) and keepouts on every layer
for z in board.Zones():
    if z.GetIsRuleArea():
        bb = z.GetBoundingBox()
        block_rect(tblk + [vblk], mmx(bb.GetX()), mmy(bb.GetY()), mmx(bb.GetRight()), mmy(bb.GetBottom()), TW)
        continue
    if z.GetNetname() in ('GND', net_name) or not z.IsOnLayer(pcbnew.In2_Cu):
        continue
    poly = z.GetFilledPolysList(pcbnew.In2_Cu)
    r = CLR + TW / 2 + 0.05
    for j in range(NY):
        for i in range(NX):
            x, y = X0 + i * G, Y0 + j * G
            v = pcbnew.VECTOR2I(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))
            if poly.Contains(v, -1, pcbnew.FromMM(r)):
                tblk[1][j * NX + i] = 1
                vblk[j * NX + i] = 1
# board edge
for j in range(NY):
    for i in range(NX):
        x, y = X0 + i * G, Y0 + j * G
        if x < EDGE + TW / 2 or y < EDGE + TW / 2 or x > W - EDGE - TW / 2 or y > LEN - EDGE - TW / 2:
            for a in tblk:
                a[j * NX + i] = 1
        if x < EDGE + VIA_D / 2 or y < EDGE + VIA_D / 2 or x > W - EDGE - VIA_D / 2 or y > LEN - EDGE - VIA_D / 2:
            vblk[j * NX + i] = 1

cell = lambda x, y: (int(round((x - X0) / G)), int(round((y - Y0) / G)))
si, sj = cell(ax, ay); gi, gj = cell(bx, by)
starts = [(si, sj, LAYERS.index(L)) for L in alay]
goals = {(gi, gj, LAYERS.index(L)) for L in blay}
if ANY:
    goals = set()
    for t in board.GetTracks():
        if t.GetNetname() != net_name:
            continue
        x1, y1 = mmx(t.GetStart().x), mmy(t.GetStart().y)
        x2, y2 = mmx(t.GetEnd().x), mmy(t.GetEnd().y)
        if min(math.hypot(x1 - ax, y1 - ay), math.hypot(x2 - ax, y2 - ay)) < 10:
            continue
        lays = range(3) if t.Type() == pcbnew.PCB_VIA_T else ([LAYERS.index(t.GetLayer())] if t.GetLayer() in LAYERS else [])
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / G))
        for q in range(n + 1):
            x, y = x1 + (x2 - x1) * q / n, y1 + (y2 - y1) * q / n
            if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                i, j = cell(x, y)
                if 0 <= i < NX and 0 <= j < NY:
                    for k in lays:
                        goals.add((i, j, k))
    for (i, j, k) in goals:
        tblk[k][j * NX + i] = 0
    gi, gj = cell(bx, by)
    print('goal cells', len(goals))
# endpoints sit on own pads: clear a small disc around them so the path can leave the pad
for (i, j, k) in starts + list(goals):
    for dj in range(-4, 5):
        for di in range(-4, 5):
            ii, jj = i + di, j + dj
            if 0 <= ii < NX and 0 <= jj < NY and di * di + dj * dj <= 16:
                tblk[k][jj * NX + ii] = 0

H = lambda i, j: G * math.hypot(i - gi, j - gj)
MOVES = [(1, 0, G), (-1, 0, G), (0, 1, G), (0, -1, G), (1, 1, G * 1.4142), (1, -1, G * 1.4142), (-1, 1, G * 1.4142), (-1, -1, G * 1.4142)]
dist = {}
prev = {}
pq = []
for s in starts:
    dist[s] = 0.0
    heapq.heappush(pq, (H(s[0], s[1]), 0.0, s))
found = None
while pq:
    f, d, s = heapq.heappop(pq)
    if d > dist.get(s, 1e9):
        continue
    if s in goals:
        found = s
        break
    i, j, k = s
    nb = []
    for di, dj, c in MOVES:
        ii, jj = i + di, j + dj
        if 0 <= ii < NX and 0 <= jj < NY and not tblk[k][jj * NX + ii]:
            if di and dj and (tblk[k][j * NX + ii] or tblk[k][jj * NX + i]):
                continue                       # no corner cutting
            nb.append(((ii, jj, k), c))
    if not vblk[j * NX + i]:
        for kk in range(len(LAYERS)):
            if kk != k and not tblk[kk][j * NX + i]:
                nb.append(((i, j, kk), VIA_COST))
    for t, c in nb:
        nd = d + c
        if nd < dist.get(t, 1e9):
            dist[t] = nd
            prev[t] = s
            heapq.heappush(pq, (nd + H(t[0], t[1]), nd, t))
if not found:
    print('NO PATH; expanded %d nodes; start blocked F/In2/B: %s, via-blocked %s' % (len(dist),
          [tblk[k][sj * NX + si] for k in range(3)], vblk[sj * NX + si]))
    sys.exit(1)
path = [found]
while path[-1] in prev:
    path.append(prev[path[-1]])
path.reverse()
# compress into straight runs per layer, vias at layer changes
pts = lambda s: pcbnew.VECTOR2I(pcbnew.FromMM(X0 + s[0] * G + OX), pcbnew.FromMM(Y0 + s[1] * G + OY))
segs, vias = [], []
run = [path[0]]
for a, b in zip(path, path[1:]):
    if b[2] != a[2]:
        segs.append(run); vias.append(a); run = [b]
        continue
    if len(run) >= 2:
        d1 = (run[-1][0] - run[-2][0], run[-1][1] - run[-2][1])
        d2 = (b[0] - a[0], b[1] - a[1])
        if d1 != d2:
            segs.append(run); run = [a]
    run.append(b)
segs.append(run)
n_tr = 0
for r in segs:
    if len(r) < 2:
        continue
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pts(r[0])); t.SetEnd(pts(r[-1])); t.SetWidth(pcbnew.FromMM(TW)); t.SetLayer(LAYERS[r[0][2]]); t.SetNet(net)
    board.Add(t); n_tr += 1
# first/last leg: join grid point to exact pad centre
for (gx, gy, lays), s in [((ax, ay, alay), path[0])] + ([] if ANY else [((bx, by, blay), path[-1])]):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(gx + OX), pcbnew.FromMM(gy + OY))); t.SetEnd(pts(s))
    t.SetWidth(pcbnew.FromMM(TW)); t.SetLayer(LAYERS[s[2]]); t.SetNet(net)
    if t.GetLength() > 0:
        board.Add(t); n_tr += 1
for v in vias:
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(pts(v)); via.SetWidth(pcbnew.FromMM(VIA_D)); via.SetDrill(pcbnew.FromMM(VIA_DR)); via.SetNet(net)
    via.SetViaType(pcbnew.VIATYPE_THROUGH)
    board.Add(via)
board.Save(PCB)
print('routed %s: %.1f mm, %d tracks, %d vias' % (net_name, dist[found], n_tr, len(vias)))
