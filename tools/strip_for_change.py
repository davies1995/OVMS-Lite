"""Prepare the routed board for a footprint swap / net change:
 - delete footprint(s) given with --remove REF (their tracks become dangling and are cleaned afterwards)
 - delete track segments touching a given pad: --pad REF.PAD (e.g. U3.7)
usage: strip_for_change.py --remove J9 --pad U3.7"""
import sys
from pcb_common import *
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
board = pcbnew.LoadBoard(PCB)
args = sys.argv[1:]
removed_fp, removed_tr = [], 0
i = 0
while i < len(args):
    if args[i] == '--remove':
        fp = board.FindFootprintByReference(args[i + 1])
        if fp:
            # delete tracks that touch any of its pads first
            for p in fp.Pads():
                for t in list(board.Tracks()):
                    if t.Type() != pcbnew.PCB_VIA_T and any(p.HitTest(e, 0) for e in (t.GetStart(), t.GetEnd())) and p.IsOnLayer(t.GetLayer()):
                        board.Delete(t); removed_tr += 1
                    elif t.Type() == pcbnew.PCB_VIA_T and p.HitTest(t.GetPosition(), 0):
                        board.Delete(t); removed_tr += 1
            board.Delete(fp); removed_fp.append(args[i + 1])
        i += 2
    elif args[i] == '--net':
        # remove all routing of a net (it will be re-routed)
        n = args[i + 1]
        for t in list(board.Tracks()):
            if t.GetNetname() == n or t.GetNetname().endswith('/' + n):
                board.Delete(t); removed_tr += 1
        i += 2
    elif args[i] == '--clear-fp':
        # remove any track/via of another net that collides with this footprint's pads (after placing it)
        fp = board.FindFootprintByReference(args[i + 1])
        for t in list(board.Tracks()):
            for p in fp.Pads():
                if p.GetNetname() == t.GetNetname() and p.GetNetname():
                    continue
                hit = False
                for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
                    if p.IsOnLayer(layer) and t.IsOnLayer(layer) and \
                            p.GetEffectiveShape(layer).Collide(t.GetEffectiveShape(layer), mm(0.3)):
                        hit = True; break
                if hit:
                    board.Delete(t); removed_tr += 1
                    break
        i += 2
    elif args[i] == '--pad':
        ref, num = args[i + 1].split('.')
        fp = board.FindFootprintByReference(ref)
        p = [q for q in fp.Pads() if q.GetNumber() == num][0]
        for t in list(board.Tracks()):
            if t.Type() != pcbnew.PCB_VIA_T and p.IsOnLayer(t.GetLayer()) and any(p.HitTest(e, 0) for e in (t.GetStart(), t.GetEnd())):
                board.Delete(t); removed_tr += 1
        i += 2
    else:
        i += 1
board.Save(PCB)
print('removed footprints %s, track/via items %d' % (removed_fp, removed_tr))
