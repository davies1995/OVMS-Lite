"""Build OVMS-Lite.kicad_pcb from the exported netlist with KiCad's pcbnew API.
Run with: "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" gen_pcb.py
 - 4-layer 61 x 120 mm board, F.Cu / In1 GND plane / In2 power+signal / B.Cu
 - fixed placement for connectors, modules and ICs (floorplan below)
 - passives/small parts auto-placed next to the part they share most signal nets with
Coordinates: board-local mm, origin top-left, y down; ESP32 antenna at the top edge, OBD plug at the bottom edge."""
from pcb_common import *
import math

W, LEN = 61.0, 120.0
OX, OY = 100.0, 50.0                       # board origin on the sheet
POWER = {'GND', '+3V3', 'V5', 'VSYS', 'VBAT', 'VBAT_MDM', 'VIN_PROT', 'OBD_12V', 'OBD_12V_F', 'VDD_1V8', 'USB_VBUS', 'CP_VDD'}

# ref: (x, y, rot_deg, side)   side 'F' top / 'B' bottom
FIXED = {
    'U5': (10.5, 16.4, 0, 'F'),            # ESP32-WROVER-E, antenna flush with top edge
    'U16': (43.0, 25.2, 90, 'F'),          # SIM7600G-H, rotated: MAIN/AUX pads face the top edge
    'J4': (34.5, 4.0, 0, 'F'),             # U.FL AUX
    'J3': (49.0, 4.0, 0, 'F'),             # U.FL MAIN (shifted left for H4)
    # M3 mounting holes (courtyard r ~3.25 mm)
    'H1': (4.0, 110.5, 0, 'F'), 'H2': (57.0, 110.5, 0, 'F'),   # either side of the OBD plug
    'H3': (4.0, 37.0, 0, 'F'), 'H4': (57.5, 3.8, 0, 'F'),      # upper pair (clear of the ESP32 antenna)
    'H5': (4.0, 86.3, 0, 'F'), 'H6': (57.5, 64.0, 0, 'F'),     # middle pair
    'J5': (23.0, 37.5, 0, 'F'),            # U.FL GNSS (next to modem GNSS pad, left side)
    'C42': (30.5, 17.0, 90, 'B'),          # modem bulk caps, under the module next to VBAT pads
    'C43': (55.5, 17.0, 90, 'B'),
    'U17': (30.0, 26.5, 90, 'B'),          # TXS0104E under the modem, next to its UART pads
    'SW1': (11.0, 37.0, 0, 'F'), 'SW2': (17.1, 37.0, 0, 'F'),
    'J8': (4.6, 47.0, 270, 'F'),           # USB-C, opening on left edge
    'U18': (14.0, 47.5, 0, 'F'),           # CP2102N
    'J7': (9.5, 64.0, 270, 'F'),           # microSD on left edge
    'U6': (30.0, 47.5, 0, 'F'), 'U7': (37.0, 47.5, 0, 'F'),     # MAX7317, 74AHC1G125
    'J2': (53.0, 52.5, 0, 'F'),            # nano-SIM
    'J11': (14.5, 80.5, 0, 'F'),           # optional fan, JST XH 2-pin
    'J6': (12.6, 87.0, 90, 'F'),           # modem USB header (DNP, 1.27 mm), origin = pin 1
    'U3': (46.0, 67.5, 0, 'F'), 'L2': (51.1, 67.5, 0, 'F'),     # modem 3.94 V buck
    'U4': (46.3, 74.0, 0, 'F'), 'L3': (51.3, 74.0, 0, 'F'),     # 3.3 V buck
    'SW4': (58.5, 72.5, 90, 'F'),          # modem power button
    'U12': (29.5, 59.0, 0, 'F'), 'U14': (29.5, 73.0, 0, 'F'),   # MCP2515 x2
    'Y1': (21.0, 59.0, 90, 'F'), 'Y2': (21.0, 73.0, 90, 'F'),
    'U13': (40.0, 59.0, 0, 'F'), 'U15': (40.0, 73.0, 0, 'F'), 'U11': (40.0, 82.5, 0, 'F'),  # transceivers
    'SW3': (3.6, 77.5, 270, 'F'),          # READ-ONLY switch on left edge, slider facing out
    'J1': (23.9, 87.6, 90, 'F'),           # expansion header (DNP), horizontal, origin = pin 1
    'Q1': (49.0, 80.0, 0, 'F'), 'U2': (51.0, 85.5, 0, 'F'), 'D7': (57.0, 82.0, 90, 'F'),  # load share, TP4056
    # power row
    'F1': (4.0, 92.6, 0, 'F'), 'D1': (4.9, 97.5, 0, 'F'), 'D2': (10.8, 95.0, 90, 'F'),
    'C1': (14.8, 95.0, 90, 'F'), 'C2': (18.6, 95.0, 90, 'F'), 'U1': (24.5, 95.0, 0, 'F'),
    'D3': (32.2, 95.0, 90, 'F'), 'L1': (40.5, 95.0, 0, 'F'),
    'C8': (47.6, 92.4, 90, 'F'), 'C9': (47.6, 97.5, 90, 'F'),
    'J10': (55.8, 95.0, 90, 'F'),          # battery JST-PH on the right edge
    'J9': (30.5, 110.6, 0, 'F'),           # OBD-II male (placeholder footprint)
}
KEEPOUT_ALL = [(0, 0, 21, 7.0)]            # ESP32 antenna area (board-local mm)


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def make_board():
    comps, pads = read_netlist()
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_TrackMinWidth = mm(0.127)
    ds.m_MinClearance = mm(0.127)
    ds.m_ViasMinSize = mm(0.45)
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_CopperEdgeClearance = mm(0.3)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(0.15)); nc.SetTrackWidth(mm(0.2)); nc.SetViaDiameter(mm(0.5)); nc.SetViaDrill(mm(0.25))
    pwr = pcbnew.NETCLASS('Power')
    pwr.SetClearance(mm(0.2)); pwr.SetTrackWidth(mm(0.6)); pwr.SetViaDiameter(mm(0.7)); pwr.SetViaDrill(mm(0.35))
    ds.m_NetSettings.SetNetclass('Power', pwr)
    for n in ['OBD_12V', 'OBD_12V_F', 'VIN_PROT', 'V5', 'VSYS', 'VBAT', 'VBAT_MDM', '+3V3', 'BUCK_SW', 'MDM_SW', 'V3_SW', 'USB_VBUS']:
        ds.m_NetSettings.SetNetclassPatternAssignment(n, 'Power')
    rf = pcbnew.NETCLASS('RF')
    rf.SetClearance(mm(0.3)); rf.SetTrackWidth(mm(0.35)); rf.SetViaDiameter(mm(0.5)); rf.SetViaDrill(mm(0.25))
    ds.m_NetSettings.SetNetclass('RF', rf)
    for n in ['MAIN_ANT', 'AUX_ANT', 'GNSS_ANT', 'MAIN_RF', 'AUX_RF', 'GNSS_RF', 'GNSS_DC']:
        ds.m_NetSettings.SetNetclassPatternAssignment('*' + n, 'RF')
    # nets
    netobj = {}
    for name in sorted(set(pads.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netobj[name] = ni
    # outline
    pts = [(0, 0), (W, 0), (W, LEN), (0, LEN)]
    for i in range(4):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(P(*pts[i])); seg.SetEnd(P(*pts[(i + 1) % 4]))
        seg.SetLayer(pcbnew.Edge_Cuts); seg.SetWidth(mm(0.1))
        board.Add(seg)
    # footprints
    fps = {}
    for c in comps:
        if not c['fp']:
            continue
        lib, name = c['fp'].split(':')
        fp = pcbnew.FootprintLoad(libpath(lib), name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(c['ref']); fp.SetValue(c['value'])
        fp.SetPath(pcbnew.KIID_PATH(c['sheet_tstamps'] + c['tstamp']))
        for k, v in c['fields'].items():
            if k in ('Footprint', 'Datasheet', 'Description') or not v:
                continue
            fp.SetField(k, v)
        for f in fp.GetFields():
            if f.GetName() not in ('Reference', 'Value'):
                f.SetVisible(False)
        if c['fields'].get('DNP', '') == 'yes' or c['props'].get('dnp') is not None:
            fp.SetDNP(True)
        for pad in fp.Pads():
            key = (c['ref'], pad.GetNumber())
            if key in pads:
                pad.SetNet(netobj[pads[key]])
        board.Add(fp)
        fps[c['ref']] = fp
    return board, fps, pads


def place(fp, x, y, rot, side):
    if side == 'B' and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT) if hasattr(pcbnew, 'FLIP_DIRECTION_LEFT_RIGHT') else fp.Flip(fp.GetPosition(), False)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(P(x, y))


def crt_rect(fp, inflate=0.2):
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    poly = fp.GetCourtyard(layer)
    bb = poly.BBox() if poly.OutlineCount() else fp.GetBoundingBox(False)
    return (pcbnew.ToMM(bb.GetX()) - OX - inflate, pcbnew.ToMM(bb.GetY()) - OY - inflate,
            pcbnew.ToMM(bb.GetRight()) - OX + inflate, pcbnew.ToMM(bb.GetBottom()) - OY + inflate)


def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def is_tht(fp):
    return any(p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in fp.Pads())


def main():
    board, fps, pads = make_board()
    occ = {'F': [], 'B': []}
    issues = []

    def occupy(fp):
        r = crt_rect(fp)
        sides = ['F', 'B'] if is_tht(fp) else (['B'] if fp.IsFlipped() else ['F'])
        for s in sides:
            occ[s].append((r, fp.GetReference()))
        return r

    for (x0, y0, x1, y1) in KEEPOUT_ALL:
        occ['F'].append(((x0, y0, x1, y1), 'ANT')); occ['B'].append(((x0, y0, x1, y1), 'ANT'))
    # fixed parts
    for ref, (x, y, rot, side) in FIXED.items():
        fp = fps[ref]
        place(fp, x, y, rot, side)
        r = crt_rect(fp, 0)
        if r[0] < -0.01 or r[1] < -0.01 or r[2] > W + 0.01 or r[3] > LEN + 0.01:
            issues.append('%s courtyard outside board %s' % (ref, tuple(round(v, 1) for v in r)))
        s_list = ['F', 'B'] if is_tht(fp) else [side]
        for s in s_list:
            for (o, oref) in occ[s]:
                if oref != 'ANT' and overlap(crt_rect(fp), o):
                    issues.append('%s overlaps %s on %s' % (ref, oref, s))
        occupy(fp)
    # auto parts: anchor = placed part sharing most signal nets
    def nets_of(ref):
        return {n for (r, p), n in pads.items() if r == ref}
    placed = set(FIXED)
    auto = [r for r in fps if r not in placed]
    # place parts with more pins first, then by number of signal nets
    auto.sort(key=lambda r: (-len(fps[r].Pads()), r))
    for ref in auto:
        fp = fps[ref]
        my = nets_of(ref)
        sig = my - POWER
        best, score = None, 0
        for other in placed:
            on = nets_of(other)
            s = len(sig & on) * 10 + len((my - {'GND'}) & on)
            if s > score:
                best, score = other, s
        if best is None:
            best = 'U5'
        # target point: centroid of the anchor's pads that share nets with this part, else anchor centre
        tgt = [p.GetPosition() for p in fps[best].Pads() if p.GetNetname() in (sig or my - {'GND'})]
        if tgt:
            tx = sum(pcbnew.ToMM(v.x) for v in tgt) / len(tgt) - OX
            ty = sum(pcbnew.ToMM(v.y) for v in tgt) / len(tgt) - OY
        else:
            pos = fps[best].GetPosition(); tx, ty = pcbnew.ToMM(pos.x) - OX, pcbnew.ToMM(pos.y) - OY
        done = False
        for rad in [i * 0.5 for i in range(0, 60)]:
            n = max(1, int(2 * math.pi * rad / 0.6))
            for k in range(n):
                a = 2 * math.pi * k / n
                x, y = round(tx + rad * math.cos(a), 1), round(ty + rad * math.sin(a), 1)
                for side in ('F', 'B'):
                    for rot in (0, 90):
                        place(fp, x, y, rot, 'F')
                        if side == 'B':
                            place(fp, x, y, rot, 'B')
                        r = crt_rect(fp)
                        if r[0] < 0.3 or r[1] < 0.3 or r[2] > W - 0.3 or r[3] > LEN - 0.3:
                            if fp.IsFlipped(): fp.Flip(fp.GetPosition(), False)
                            continue
                        if any(overlap(r, o) for o, _ in occ[side]):
                            if fp.IsFlipped(): fp.Flip(fp.GetPosition(), False)
                            continue
                        occupy(fp); placed.add(ref); done = True
                        break
                    if done: break
                if done: break
            if done: break
        if not done:
            issues.append('could not place ' + ref)
    # zones: GND on In1 (solid plane), F.Cu and B.Cu; In2 left for routing
    def zone(layer, net, prio, x0=0.0, y0=0.0, x1=W, y1=LEN, pts=None):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(board.FindNet(net))
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(0.25))
        z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.25))
        z.SetThermalReliefSpokeWidth(mm(0.35))
        ol = z.Outline(); ol.NewOutline()
        for (x, y) in (pts or [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]):
            ol.Append(mm(OX + x), mm(OY + y))
        board.Add(z)
    zone(pcbnew.In1_Cu, 'GND', 0)
    zone(pcbnew.F_Cu, 'GND', 0)
    zone(pcbnew.B_Cu, 'GND', 0)
    # modem supply plane on In2: under the modem and down to its buck (U3/L2); rest of In2 stays for signals
    zone(pcbnew.In2_Cu, 'VBAT_MDM', 1, pts=[(26.5, 8.5), (59.5, 8.5), (59.5, 41.8), (54.5, 41.8), (54.5, 70.5),
                                            (43.5, 70.5), (43.5, 41.8), (26.5, 41.8)])
    # antenna keep-out on all copper layers
    for (x0, y0, x1, y1) in KEEPOUT_ALL:
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowZoneFills(True)
        ls = pcbnew.LSET()
        for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
            ls.AddLayer(l)
        z.SetLayerSet(ls)
        ol = z.Outline(); ol.NewOutline()
        for (x, y) in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
            ol.Append(mm(OX + x), mm(OY + y))
        board.Add(z)
    # silkscreen notes
    for txt, x, y, layer, size in [('OVMS-Lite rev A', 30.5, 98.5, pcbnew.B_SilkS, 1.5),
                                   ('BATT + / -  (CHECK POLARITY)', 50, 101.5, pcbnew.F_SilkS, 0.8),
                                   ('R/O <-> R/W', 10.5, 77.5, pcbnew.F_SilkS, 0.8)]:
        t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetPosition(P(x, y)); t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        board.Add(t)
    out = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
    board.Save(out)
    nF = sum(1 for f in fps.values() if not f.IsFlipped()); nB = len(fps) - nF
    print('saved', out, '| footprints top %d bottom %d' % (nF, nB))
    print('\n'.join(issues) if issues else 'placement OK, no overlaps')


if __name__ == '__main__':
    main()
