"""Remove a footprint from the routed board plus any track stubs left dangling on its pads; refill; save.
usage: remove_part.py REF [--dry]"""
import sys
from pcb_common import *
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
board = pcbnew.LoadBoard(PCB)
fp = board.FindFootprintByReference(sys.argv[1])
pads = [(p.GetPosition(), p.GetNetname()) for p in fp.Pads()]
board.Remove(fp)
# iteratively delete track segments with a free end (no other track/via/pad touching it)
removed = 0
while True:
    tracks = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
    others = list(board.GetTracks())
    allpads = [p for f in board.GetFootprints() for p in f.Pads()]
    dangling = []
    for t in tracks:
        for end in (t.GetStart(), t.GetEnd()):
            touch = any(o is not t and ((o.Type() == pcbnew.PCB_VIA_T and o.HitTest(end, 0)) or
                                        (o.Type() == pcbnew.PCB_TRACE_T and o.IsOnLayer(t.GetLayer()) and (o.GetStart() == end or o.GetEnd() == end or o.HitTest(end, 0))))
                        for o in others)
            touch = touch or any(p.IsOnLayer(t.GetLayer()) and p.HitTest(end, 0) for p in allpads)
            if not touch:
                dangling.append(t); break
    if not dangling:
        break
    for t in dangling:
        board.Remove(t); removed += 1
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
if '--dry' not in sys.argv:
    board.Save(PCB)
print('removed %s and %d dangling track segments%s' % (sys.argv[1], removed, ' (dry run)' if '--dry' in sys.argv else ''))
