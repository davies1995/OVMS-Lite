"""Print courtyard size of every footprint in the netlist (for floor-planning)."""
from pcb_common import *
comps, pads = read_netlist()
board = pcbnew.BOARD()
seen = {}
for c in comps:
    if not c['fp'] or c['fp'] in seen:
        continue
    lib, name = c['fp'].split(':')
    fp = pcbnew.FootprintLoad(libpath(lib), name)
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False)
    seen[c['fp']] = (pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))
refs = {}
for c in comps:
    refs.setdefault(c['fp'], []).append(c['ref'])
tot = 0
for fpn, (w, h) in sorted(seen.items(), key=lambda kv: -kv[1][0] * kv[1][1]):
    n = len(refs[fpn]); tot += w * h * n
    print('%6.1f x %5.1f  x%-3d %-70s %s' % (w, h, n, fpn, ' '.join(refs[fpn][:12])))
print('total courtyard area %.0f mm2' % tot)
