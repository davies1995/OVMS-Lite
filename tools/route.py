"""DSN export / SES import around Freerouting (run with KiCad's python.exe).
  route.py export [board]   -> OVMS-Lite.dsn
  route.py import [board]   <- OVMS-Lite.ses, refill zones, save to OVMS-Lite.kicad_pcb
"""
from pcb_common import *
import sys

PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
SRC = os.path.join(PROJ, sys.argv[2]) if len(sys.argv) > 2 else PCB
DSN = os.path.join(PROJ, 'OVMS-Lite.dsn')
SES = os.path.join(PROJ, 'OVMS-Lite.ses')

board = pcbnew.LoadBoard(SRC)
if sys.argv[1] == 'export':
    ok = pcbnew.ExportSpecctraDSN(board, DSN)
    print('DSN export', ok, 'from', os.path.basename(SRC))
elif sys.argv[1] == 'import':
    ok = pcbnew.ImportSpecctraSES(board, SES)
    print('SES import', ok, 'into', os.path.basename(SRC))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(PCB)
    tracks = [t for t in board.GetTracks()]
    vias = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T]
    print('tracks %d, vias %d -> saved %s' % (len(tracks) - len(vias), len(vias), os.path.basename(PCB)))
