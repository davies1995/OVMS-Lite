"""Re-link routed-board footprints to the (regenerated) schematic: set each footprint's KIID path from the netlist,
and report any parity problems (missing/extra refs, pad-net mismatches)."""
from pcb_common import *
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
comps, pads = read_netlist()
board = pcbnew.LoadBoard(PCB)
bymap = {c['ref']: c for c in comps if c['fp']}
fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
problems = []
for ref in sorted(set(bymap) - set(fps)):
    problems.append('in schematic, not on board: ' + ref)
for ref in sorted(set(fps) - set(bymap)):
    problems.append('on board, not in schematic: ' + ref)
for ref, fp in fps.items():
    c = bymap.get(ref)
    if not c:
        continue
    fp.SetPath(pcbnew.KIID_PATH(c['sheet_tstamps'] + c['tstamp']))
    if fp.GetFPIDAsString() != c['fp']:
        problems.append('%s footprint %s != %s' % (ref, fp.GetFPIDAsString(), c['fp']))
    for p in fp.Pads():
        want = pads.get((ref, p.GetNumber()))
        have = p.GetNetname()
        if want and want != have:
            n = board.FindNet(want)
            if n is None:
                n = pcbnew.NETINFO_ITEM(board, want); board.Add(n)
            p.SetNet(n)
            print('fixed %s.%s net %s -> %s' % (ref, p.GetNumber(), have, want))
# attributes + fields from the design source (DNP, BOM exclusion from the library symbol, MPN/Note fields)
import design, kisym
from kisym import find1
for c in design.COMPONENTS:
    fp = fps.get(c['ref'])
    if not fp:
        continue
    sym = kisym.get_symbol(c['lib'])
    ib = find1(sym, 'in_bom')
    in_bom = not (ib and str(ib[1]) == 'no')
    fp.SetDNP(c['fields'].get('DNP') == 'yes')
    fp.SetExcludedFromBOM(not in_bom)
    fp.SetField('MPN', c['fields'].get('MPN', c['value']))
    for k in ('LCSC', 'MFR', 'Note'):              # sourcing fields: mirror the schematic exactly (add / update / drop)
        if c['fields'].get(k):
            fp.SetField(k, c['fields'][k])
        elif fp.HasField(k):
            fp.RemoveField(k)
    for f in fp.GetFields():
        if f.GetName() not in ('Reference', 'Value'):
            f.SetVisible(False)
board.Save(PCB)
print('relinked %d footprints' % len(fps))
print('\n'.join(problems) if problems else 'parity OK: refs, footprints and pad nets match the schematic')
