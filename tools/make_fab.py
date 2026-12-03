"""Build the PCBWay assembly/fab package in fab/ (run with KiCad's python after DRC is clean):
  fab/OVMS-Lite_BOM.csv   grouped BOM: Item, Qty, Designators, Value, Package, Type, Manufacturer, MPN, LCSC, Notes
  fab/OVMS-Lite_CPL.csv   placement: Designator, Mid X, Mid Y, Layer, Rotation (mm, origin = board lower-left, +Y up)
  fab/OVMS-Lite_gerbers.zip  Gerber X2 + Excellon drill (PTH/NPTH) + drill map
Parts that are board features (solder jumpers JP*, test pads TP*, mounting holes H*) and DNP / BOM-excluded parts are
left out of both BOM and CPL. Manufacturer/MPN/LCSC come from tools/design.py (fields MPN, LCSC, MFR, Note)."""
import csv, glob, os, shutil, subprocess, sys, zipfile
from collections import OrderedDict
from pcb_common import *
import design

PCB = os.path.join(PROJ, 'OVMS-Lite.kicad_pcb')
OUT = os.path.join(PROJ, 'fab')
CLI = r'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'
FEATURE = ('TP', 'H')            # JP* are 2.54 mm pin headers since 2026-12-03 -> real BOM parts

os.makedirs(OUT, exist_ok=True)
board = pcbnew.LoadBoard(PCB)
bb = board.GetBoardEdgesBoundingBox()
x0, y1 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetBottom())          # lower-left corner of the outline
src = {c['ref']: c for c in design.COMPONENTS}


def is_feature(ref):
    return any(ref.startswith(p) and ref[len(p):].isdigit() for p in FEATURE)


def pkg(fpname):
    for k in ('0402', '0603', '0805', '1206', '1210', '1812'):
        if '_%s_' % k in fpname:
            return k
    return fpname


fitted, skipped = [], []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref.startswith('#'):
        continue
    if is_feature(ref) or fp.IsDNP() or fp.IsExcludedFromBOM() or ref not in src:
        skipped.append(ref)
        continue
    fitted.append(fp)
fitted.sort(key=lambda f: (''.join(ch for ch in f.GetReference() if ch.isalpha()), int(''.join(ch for ch in f.GetReference() if ch.isdigit()) or 0)))

# ---- CPL
with open(os.path.join(OUT, 'OVMS-Lite_CPL.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for fp in fitted:
        p = fp.GetPosition()
        w.writerow([fp.GetReference(), '%.3fmm' % (pcbnew.ToMM(p.x) - x0), '%.3fmm' % (y1 - pcbnew.ToMM(p.y)),
                    'Bottom' if fp.IsFlipped() else 'Top', '%g' % (fp.GetOrientationDegrees() % 360)])

# ---- BOM
lines = OrderedDict()
for fp in fitted:
    ref = fp.GetReference(); c = src[ref]; f = c['fields']
    fpname = c['fp'].split(':')[1]
    tht = bool(fp.GetAttributes() & pcbnew.FP_THROUGH_HOLE)
    value = 'Jumper header 2.54 mm 1x2 (JP1-JP10)' if fpname.startswith('PinHeader_1x02_P2.54mm') else c['value']
    key = (value, fpname, f.get('MPN', ''), f.get('LCSC', ''))
    if key not in lines:
        lines[key] = dict(refs=[], value=value, package=pkg(fpname), type='THT' if tht else 'SMD',
                          mfr=f.get('MFR', ''), mpn=f.get('MPN', ''), lcsc=f.get('LCSC', ''), note=f.get('Note', ''),
                          side=set())
    lines[key]['refs'].append(ref)
    lines[key]['side'].add('Bottom' if fp.IsFlipped() else 'Top')
with open(os.path.join(OUT, 'OVMS-Lite_BOM.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['Item', 'Qty', 'Designator', 'Value / Description', 'Package', 'Type', 'Side', 'Manufacturer', 'Mfr Part #', 'LCSC #', 'Notes'])
    for i, L in enumerate(lines.values(), 1):
        w.writerow([i, len(L['refs']), ','.join(L['refs']), L['value'], L['package'], L['type'], '/'.join(sorted(L['side'])),
                    L['mfr'], L['mpn'], L['lcsc'], L['note']])

# loose items (no designator / no placement) go in a separate file: PCBWay's uploader rejects BOM rows whose
# designators are not in the CPL. Add them to the order as a remark / extra purchase.
import bom_sources
with open(os.path.join(OUT, 'OVMS-Lite_loose_items.csv'), 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh)
    w.writerow(['Qty per board', 'Description', 'Manufacturer', 'Mfr Part #', 'LCSC #', 'Notes'])
    for X in bom_sources.EXTRA:
        w.writerow([X['qty'], X['value'], X['mfr'], X['mpn'], X['lcsc'], X['note']])

# ---- Gerbers + drill
gdir = os.path.join(OUT, 'gerbers')
shutil.rmtree(gdir, ignore_errors=True); os.makedirs(gdir)
layers = 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'
subprocess.run([CLI, 'pcb', 'export', 'gerbers', '-l', layers, '--subtract-soldermask', '-o', gdir + os.sep, PCB], check=True, capture_output=True)
subprocess.run([CLI, 'pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map',
                '--map-format', 'gerberx2', '-o', gdir + os.sep, PCB], check=True, capture_output=True)
zp = os.path.join(OUT, 'OVMS-Lite_gerbers.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for fn in sorted(glob.glob(os.path.join(gdir, '*'))):
        z.write(fn, os.path.basename(fn))
nolcsc = [L for L in lines.values() if not L['lcsc']]
print('fitted %d parts in %d BOM lines (%d top / %d bottom); skipped %d (features/DNP): %s'
      % (len(fitted), len(lines), sum(not f.IsFlipped() for f in fitted), sum(f.IsFlipped() for f in fitted), len(skipped), ' '.join(sorted(skipped))))
print('gerber files: %d -> %s' % (len(glob.glob(os.path.join(gdir, '*'))), zp))
print('BOM lines without LCSC #: %d' % len(nolcsc))
