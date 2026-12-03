"""Reassign the grouped jumper headers so the silkscreen reads JP1..JP6 left to right (same footprint, unrouted)."""
from pcb_common import *
PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
b = pcbnew.LoadBoard(PCB)
refs = ['JP1', 'JP2', 'JP3', 'JP4', 'JP5', 'JP6']
fps = [b.FindFootprintByReference(r) for r in refs]
slots = sorted([(f.GetPosition(), f.GetOrientationDegrees()) for f in fps], key=lambda s: s[0].x)
for f, (p, rot) in zip(fps, slots):
    f.SetOrientationDegrees(rot); f.SetPosition(p)
    print(f.GetReference(), '%.2f %.2f rot %g' % (pcbnew.ToMM(p.x) - 100, pcbnew.ToMM(p.y) - 50, rot))
b.Save(PCB)
