"""Generate KiCad footprint for SIMCom SIM7600G(-H) LCC (135 pads, 30x30 mm).

Source: SIM7600G(-H)_SIM7600NA(-H) Hardware Design V1.08 (doc header says V1.07)
  - Fig 2 (p15) pin assignment overview (top view)
  - Fig 4 (p23) footprint recommendation. Fig 4 == Fig 2 rotated 90 deg CW (no mirror):
    the 21-pad side, the "1 PIN" mark and the chamfered centre pad all agree.
Pad positions measured from the embedded Fig 4 image (15.04 px/mm, scale from 4.00 mm centre pitch)
and snapped to the dimensioned grid:
  outer:  0.6 x 2.0 mm, centre on module edge (+-15.0), 1.0 mm pitch at -10.5..+10.5
  inner:  1.1 x 1.6 mm, ring at +-12.0, 1.8 mm pitch at +-0.9/2.7/4.5/6.3
  centre: 3.1 x 3.1 mm, 4.0 mm pitch at +-2/+-6, pad 120 chamfered 1.0 mm (top-left)
  keep-out: 2.4 x 2.4 mm copper keep-out, centre (-12.6, -9.5) in this orientation
Orientation here = Fig 2 (pin 1 on the left side, top). KiCad y axis points down.
"""
import os, uuid

OUT = os.path.join(os.path.dirname(__file__), '..', 'OVMS_Lite.pretty', 'SIM7600G-H.kicad_mod')

pads = []  # (num, x, y, w, h, kind)
P = [-10.5 + k for k in range(22)]           # 22 outer positions per side
E = 15.0                                     # outer pad centre (module edge)
OW, OL = 0.6, 2.0

# Left side, top->bottom: (missing at -10.5), 1..20, 81
left = [None] + list(range(1, 21)) + [81]
# Bottom side, left->right: 84, 21..40, 83
bottom = [84] + list(range(21, 41)) + [83]
# Right side, top->bottom: 85, 60..41, 82
right = [85] + list(range(60, 40, -1)) + [82]
# Top side, left->right: 86, 80..61, 87
top = [86] + list(range(80, 60, -1)) + [87]
assert len(left) == len(bottom) == len(right) == len(top) == 22

for p, n in zip(P, left):
    if n is not None: pads.append((n, -E, p, OL, OW, 'rect'))
for p, n in zip(P, bottom):
    pads.append((n, p, E, OW, OL, 'rect'))
for p, n in zip(P, right):
    pads.append((n, E, p, OL, OW, 'rect'))
for p, n in zip(P, top):
    pads.append((n, p, -E, OW, OL, 'rect'))

Q = [-6.3, -4.5, -2.7, -0.9, 0.9, 2.7, 4.5, 6.3]
I = 12.0
IW, IL = 1.1, 1.6
for q, n in zip(Q, range(88, 96)):              # left inner column, top->bottom
    pads.append((n, -I, q, IL, IW, 'rect'))
for q, n in zip(Q, range(96, 104)):             # bottom inner row, left->right
    pads.append((n, q, I, IW, IL, 'rect'))
for q, n in zip(Q, range(111, 103, -1)):        # right inner column, top->bottom: 111..104
    pads.append((n, I, q, IL, IW, 'rect'))
for q, n in zip(Q, range(119, 111, -1)):        # top inner row, left->right: 119..112
    pads.append((n, q, -I, IW, IL, 'rect'))

C = [-6.0, -2.0, 2.0, 6.0]
n = 120
for y in C:
    for x in C:
        pads.append((n, x, y, 3.1, 3.1, 'chamfer' if n == 120 else 'rect'))
        n += 1

nums = sorted(p[0] for p in pads)
assert nums == list(range(1, 136)), 'pad numbering error'

def u():
    return str(uuid.uuid4())

L = []
L.append('(footprint "SIM7600G-H"')
L.append('\t(version 20240108)')
L.append('\t(generator "ovms_lite_gen")')
L.append('\t(layer "F.Cu")')
L.append('\t(descr "SIMCom SIM7600G/G-H LCC-135, 30x30x2.9mm, land pattern per Hardware Design V1.08 Fig 4")')
L.append('\t(tags "SIM7600 LTE module LCC")')
L.append('\t(attr smd)')
L.append('\t(property "Reference" "U**" (at 0 -18.2 0) (layer "F.SilkS") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))' % u())
L.append('\t(property "Value" "SIM7600G-H" (at 0 18.2 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))' % u())
L.append('\t(property "Footprint" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "%s") (effects (font (size 1.27 1.27))))' % u())
L.append('\t(property "Datasheet" "" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "%s") (effects (font (size 1.27 1.27))))' % u())

def line(x1, y1, x2, y2, layer, w):
    L.append('\t(fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.3f) (type solid)) (layer "%s") (uuid "%s"))' % (x1, y1, x2, y2, w, layer, u()))

def rect(x1, y1, x2, y2, layer, w):
    for a in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        line(*a, layer, w)

# Fab: module body 30x30 with pin-1 chamfer
line(-14, -15, 15, -15, 'F.Fab', 0.1); line(15, -15, 15, 15, 'F.Fab', 0.1)
line(15, 15, -15, 15, 'F.Fab', 0.1); line(-15, 15, -15, -14, 'F.Fab', 0.1); line(-15, -14, -14, -15, 'F.Fab', 0.1)
L.append('\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))' % u())
# Courtyard: 34x34 keep-out area from Fig 4
rect(-17, -17, 17, 17, 'F.CrtYd', 0.05)
# Silk: corner marks outside the pads (pads reach +-16.0) + pin-1 dot
s = 16.3
for sx in (-1, 1):
    for sy in (-1, 1):
        line(sx * s, sy * s, sx * (s - 2.0), sy * s, 'F.SilkS', 0.12)
        line(sx * s, sy * s, sx * s, sy * (s - 2.0), 'F.SilkS', 0.12)
L.append('\t(fp_circle (center -17.0 -9.5) (end -16.7 -9.5) (stroke (width 0.3) (type solid)) (fill solid) (layer "F.SilkS") (uuid "%s"))' % u())

for num, x, y, w, h, kind in sorted(pads):
    if kind == 'chamfer':
        L.append('\t(pad "%d" smd roundrect (at %.3f %.3f) (size %.3f %.3f) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0) (chamfer_ratio 0.3226) (chamfer top_left) (solder_paste_margin_ratio -0.2) (uuid "%s"))' % (num, x, y, w, h, u()))
    else:
        extra = ' (solder_paste_margin_ratio -0.2)' if num >= 120 else ''
        L.append('\t(pad "%d" smd rect (at %.3f %.3f) (size %.3f %.3f) (layers "F.Cu" "F.Paste" "F.Mask")%s (uuid "%s"))' % (num, x, y, w, h, extra, u()))

# Copper keep-out (hatched square in Fig 4), rotated into this orientation
kx, ky, k = -12.6, -9.5, 1.2
L.append('\t(zone (net 0) (net_name "") (layers "F.Cu") (uuid "%s") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no)'
         ' (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))'
         ' (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))'
         ' (polygon (pts (xy %.2f %.2f) (xy %.2f %.2f) (xy %.2f %.2f) (xy %.2f %.2f))))'
         % (u(), kx - k, ky - k, kx + k, ky - k, kx + k, ky + k, kx - k, ky + k))
L.append(')')

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(L) + '\n')
print('wrote', os.path.abspath(OUT), len(pads), 'pads')
