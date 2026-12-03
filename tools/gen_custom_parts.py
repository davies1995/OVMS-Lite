"""Custom footprints + symbols for OVMS-Lite.

ESP32-WROVER-E land pattern: Espressif ESP32-WROVER-E/IE datasheet v2.4, Fig 15 (p44):
  module 18 x 31.4 mm; 19 pads per side, 1.27 pitch, pad 1.5 x 0.9, pad column centres 17.5 apart
  (pads overhang module edge by 0.5); pin 1 centre 7.44 below top edge (antenna end), pin 19 centre 1.1
  above bottom; pins 1-19 left side top->bottom, 20-38 right side bottom->top.
  Pin 39 = GND thermal pad: 3x3 array 0.9 mm squares, 3.7 overall, centre 7.5 from left edge, 16.16 above bottom.
  Antenna area: top 6.22 mm -> copper keep-out on all layers.
OBD2 male: PLACEHOLDER only (no verified connector drawing yet).
MAX7317AEE symbol: pinout from OVMS v3.3 mainboard schematic (U9, QSOP-16).
"""
import os, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
PRETTY = os.path.join(HERE, '..', 'OVMS_Lite.pretty')
SYMLIB = os.path.join(HERE, '..', 'OVMS_Lite.kicad_sym')

def u(): return str(uuid.uuid4())

def fp_header(name, descr, attr='smd'):
    return ['(footprint "%s"' % name, '\t(version 20240108)', '\t(generator "ovms_lite_gen")', '\t(layer "F.Cu")',
            '\t(descr "%s")' % descr, '\t(attr %s)' % attr]

def prop(L, k, v, x, y, layer, hide=False):
    L.append('\t(property "%s" "%s" (at %.3f %.3f 0) (layer "%s")%s (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))'
             % (k, v, x, y, layer, ' (hide yes)' if hide else '', u()))

def line(L, x1, y1, x2, y2, layer, w):
    L.append('\t(fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %.3f) (type solid)) (layer "%s") (uuid "%s"))' % (x1, y1, x2, y2, w, layer, u()))

def rect(L, x1, y1, x2, y2, layer, w):
    for a in ((x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)):
        line(L, *a, layer, w)

def text(L, s, x, y, layer, size=1.0):
    L.append('\t(fp_text user "%s" (at %.3f %.3f 0) (layer "%s") (uuid "%s") (effects (font (size %.2f %.2f) (thickness 0.15))))' % (s, x, y, layer, u(), size, size))

def keepout(L, x1, y1, x2, y2, layers='"F.Cu" "B.Cu" "In1.Cu" "In2.Cu"'):
    L.append('\t(zone (net 0) (net_name "") (layers %s) (uuid "%s") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no)'
             ' (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))'
             ' (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))'
             ' (polygon (pts (xy %.2f %.2f) (xy %.2f %.2f) (xy %.2f %.2f) (xy %.2f %.2f))))' % (layers, u(), x1, y1, x2, y1, x2, y2, x1, y2))

def write(name, L):
    L.append(')')
    os.makedirs(PRETTY, exist_ok=True)
    with open(os.path.join(PRETTY, name + '.kicad_mod'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    print('footprint', name)

# ---------------- ESP32-WROVER-E ----------------
def wrover():
    W, H = 18.0, 31.4
    top = -H / 2
    L = fp_header('ESP32-WROVER-E', 'Espressif ESP32-WROVER-E 18x31.4mm, land pattern per datasheet v2.4 Fig 15')
    prop(L, 'Reference', 'U**', 0, top - 1.5, 'F.SilkS')
    prop(L, 'Value', 'ESP32-WROVER-E', 0, -top + 1.5, 'F.Fab')
    prop(L, 'Footprint', '', 0, 0, 'F.Fab', True)
    prop(L, 'Datasheet', '', 0, 0, 'F.Fab', True)
    rect(L, -W/2, top, W/2, -top, 'F.Fab', 0.1)
    line(L, -W/2, top + 6.22, W/2, top + 6.22, 'F.Fab', 0.1)
    text(L, 'ANTENNA', 0, top + 3.1, 'F.Fab')
    text(L, '${REFERENCE}', 0, 4, 'F.Fab')
    rect(L, -W/2 - 0.75, top - 0.25, W/2 + 0.75, -top + 0.25, 'F.CrtYd', 0.05)
    # silk: outline beside the pad rows, leaving pad area clear
    s = 0.15
    line(L, -W/2 - s, top - s, W/2 + s, top - s, 'F.SilkS', 0.12)
    line(L, -W/2 - s, top - s, -W/2 - s, top + 6.6, 'F.SilkS', 0.12)
    line(L, W/2 + s, top - s, W/2 + s, top + 6.6, 'F.SilkS', 0.12)
    line(L, -W/2 - s, -top + s, W/2 + s, -top + s, 'F.SilkS', 0.12)
    L.append('\t(fp_circle (center %.3f %.3f) (end %.3f %.3f) (stroke (width 0.3) (type solid)) (fill solid) (layer "F.SilkS") (uuid "%s"))' % (-W/2 - 1.0, top + 7.44, -W/2 - 0.75, top + 7.44, u()))
    xc = 17.5 / 2
    y1 = top + 7.44
    for n in range(1, 39):
        if n <= 19:
            x, y = -xc, y1 + (n - 1) * 1.27
        else:
            x, y = xc, y1 + 18 * 1.27 - (n - 20) * 1.27
        L.append('\t(pad "%d" smd rect (at %.3f %.3f) (size 1.5 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "%s"))' % (n, x, y, u()))
    cx, cy = -W/2 + 7.5, -top - 16.16 if False else (H/2 - 16.16)
    for dx in (-1.4, 0, 1.4):
        for dy in (-1.4, 0, 1.4):
            L.append('\t(pad "39" smd rect (at %.3f %.3f) (size 0.9 0.9) (layers "F.Cu" "F.Paste" "F.Mask") (uuid "%s"))' % (cx + dx, cy + dy, u()))
    for dx in (-0.7, 0.7):
        for dy in (-1.4, -0.7, 0, 0.7, 1.4):
            if abs(dy) in (0.7,) or dy in (-1.4, 0, 1.4) and False:
                pass
    # thermal vias between pads (datasheet shows vias in the 0.5 gaps)
    for dx in (-0.7, 0.7):
        for dy in (-0.7, 0.7):
            L.append('\t(pad "39" thru_hole circle (at %.3f %.3f) (size 0.45 0.45) (drill 0.25) (layers "*.Cu") (uuid "%s"))' % (cx + dx, cy + dy, u()))
    keepout(L, -W/2, top, W/2, top + 6.22)
    write('ESP32-WROVER-E', L)

# ---------------- OBD-II male placeholder ----------------
def obd():
    L = fp_header('OBD2_Male_J1962_PLACEHOLDER', 'PLACEHOLDER OBD-II (SAE J1962) male 16 pin. NOT a verified land pattern: replace with the purchased connector drawing', 'through_hole')
    prop(L, 'Reference', 'J**', 0, -12, 'F.SilkS')
    prop(L, 'Value', 'OBD2_Male', 0, 12, 'F.Fab')
    prop(L, 'Footprint', '', 0, 0, 'F.Fab', True)
    prop(L, 'Datasheet', '', 0, 0, 'F.Fab', True)
    # pin rows: 1-8 top row, 9-16 bottom row (J1962 numbering), 3.0 mm pitch placeholder
    p = 3.0
    for i in range(8):
        x = (i - 3.5) * p
        L.append('\t(pad "%d" thru_hole %s (at %.3f %.3f) (size 1.8 1.8) (drill 1.1) (layers "*.Cu" "*.Mask") (uuid "%s"))' % (i + 1, 'rect' if i == 0 else 'circle', x, -2.0, u()))
        L.append('\t(pad "%d" thru_hole circle (at %.3f %.3f) (size 1.8 1.8) (drill 1.1) (layers "*.Cu" "*.Mask") (uuid "%s"))' % (i + 9, x, 2.0, u()))
    rect(L, -20, -9, 20, 9, 'F.Fab', 0.1)
    rect(L, -20.25, -9.25, 20.25, 9.25, 'F.CrtYd', 0.05)
    rect(L, -20.1, -9.1, 20.1, 9.1, 'F.SilkS', 0.12)
    text(L, 'OBD2 PLACEHOLDER', 0, -6, 'F.SilkS', 1.2)
    text(L, 'VERIFY vs CONNECTOR', 0, 6, 'F.SilkS', 1.0)
    write('OBD2_Male_J1962_PLACEHOLDER', L)

# ---------------- OBD-II male, right angle: Jiatel CR-PG001 (rev C, 'OBDII 90 deg') ----------------
def obd_jiatel():
    """Shenzhen Jiatel Hardware Electronics CR-PG001 rev C drawing ('Add PCB info' 2020-05-26):
    2 rows x 8 tails, 4.00 pitch (28.00 over 8), rows 3.00 apart, hole D1.35 +0.1/-0, tails 3.50 and 6.50(+-0.3)
    behind the housing rear face (A-A section: 3.00 + 6.50), housing 37.60 wide x 20.00 deep x 13.50 high,
    D-shroud 40.26 tall. Pin map (rear view labels 9-16 on the outer tails; front view 1-8 on the wide side of
    the D, consistent with SAE J1962 mirrored for a male plug): pins 1-8 = inner row (3.5 mm), pins 9-16 =
    outer row (6.5 mm), pin n directly behind pin n+8.
    Origin = centre of the housing rear face; +y = toward the mating face (off the board edge).
    Board edge goes at y = +2.0 so the D-shroud overhangs and can enter the vehicle socket.
    Seen from the top with the mating face toward +y: pin 1 / 9 at -x, pin 8 / 16 at +x.
    VERIFY on the real part: pin 16 (+12 V) = outer row, +x end."""
    L = fp_header('OBD2_Male_J1962_RA_Jiatel_CR-PG001', 'OBD-II SAE J1962 male 16 pin, right angle PCB mount, Jiatel CR-PG001 rev C; board edge 2.0 mm in front of the housing rear face', 'through_hole')
    prop(L, 'Reference', 'J**', 0, -9.5, 'F.SilkS')
    prop(L, 'Value', 'OBD2_Male_RA', 0, 10, 'F.Fab')
    prop(L, 'Footprint', '', 0, 0, 'F.Fab', True)
    prop(L, 'Datasheet', 'https://www.jiatelcn.com/wp-content/uploads/2025/05/OBDII-Male-90-RA-Model.pdf', 0, 0, 'F.Fab', True)
    for i in range(8):
        x = -14.0 + 4.0 * i
        L.append('\t(pad "%d" thru_hole %s (at %.3f %.3f) (size 2.3 2.3) (drill 1.4) (layers "*.Cu" "*.Mask") (uuid "%s"))'
                 % (i + 1, 'rect' if i == 0 else 'circle', x, -3.5, u()))
        L.append('\t(pad "%d" thru_hole circle (at %.3f %.3f) (size 2.3 2.3) (drill 1.4) (layers "*.Cu" "*.Mask") (uuid "%s"))'
                 % (i + 9, x, -6.5, u()))
    # fab: housing 37.6 x 20.0 from the rear face, D-shroud 40.26 at the front, board edge line
    rect(L, -18.8, 0.0, 18.8, 20.0, 'F.Fab', 0.1)
    rect(L, -20.13, 6.0, 20.13, 20.0, 'F.Fab', 0.1)
    line(L, -21.0, 2.0, 21.0, 2.0, 'Dwgs.User', 0.1)
    text(L, 'BOARD EDGE', 0, 1.2, 'Dwgs.User', 0.8)
    text(L, 'shroud overhangs edge', 0, 12.0, 'F.Fab', 1.0)
    # courtyard: tails + housing (+0.25), the shroud part lies past the board edge
    rect(L, -20.4, -8.1, 20.4, 20.3, 'F.CrtYd', 0.05)
    # silk only on the board part: outline of the rear of the housing + pin labels
    line(L, -18.95, -8.0, -18.95, 1.7, 'F.SilkS', 0.12)
    line(L, 18.95, -8.0, 18.95, 1.7, 'F.SilkS', 0.12)
    line(L, -18.95, -8.0, 18.95, -8.0, 'F.SilkS', 0.12)
    text(L, '1', -16.2, -3.5, 'F.SilkS', 0.8)
    text(L, '9', -16.2, -6.5, 'F.SilkS', 0.8)
    text(L, '8', 16.2, -3.5, 'F.SilkS', 0.8)
    text(L, '16', 16.6, -6.5, 'F.SilkS', 0.8)
    write('OBD2_Male_J1962_RA_Jiatel_CR-PG001', L)


# ---------------- MAX7317 symbol ----------------
MAX_PINS = [  # num, name, type, side, slot
    ('16', 'V+', 'power_in', 'L', 0), ('2', '~{CS}', 'input', 'L', 2), ('1', 'SCLK', 'input', 'L', 3),
    ('15', 'DIN', 'input', 'L', 4), ('14', 'DOUT', 'output', 'L', 5), ('8', 'GND', 'power_in', 'L', 8),
    ('3', 'P0', 'bidirectional', 'R', 0), ('4', 'P1', 'bidirectional', 'R', 1), ('5', 'P2', 'bidirectional', 'R', 2),
    ('6', 'P3', 'bidirectional', 'R', 3), ('7', 'P4', 'bidirectional', 'R', 4), ('9', 'P5', 'bidirectional', 'R', 5),
    ('10', 'P6', 'bidirectional', 'R', 6), ('11', 'P7', 'bidirectional', 'R', 7), ('12', 'P8', 'bidirectional', 'R', 8),
    ('13', 'P9', 'bidirectional', 'R', 9)]

def max7317_sym():
    txt = open(SYMLIB, encoding='utf-8').read()
    if '(symbol "MAX7317AEE"' in txt:
        print('symbol MAX7317AEE exists'); return
    w, top = 7.62, 12.7
    S = ['\t(symbol "MAX7317AEE"', '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)',
         '\t\t(property "Reference" "U" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))' % (top + 2.54),
         '\t\t(property "Value" "MAX7317AEE" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))' % (-top - 2.54),
         '\t\t(property "Footprint" "Package_SO:QSOP-16_3.9x4.9mm_P0.635mm" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
         '\t\t(property "Datasheet" "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX7317.pdf" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
         '\t\t(property "Description" "10-port SPI I/O expander, open-drain outputs" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))',
         '\t\t(symbol "MAX7317AEE_0_1" (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background))))' % (-w, top, w, -top),
         '\t\t(symbol "MAX7317AEE_1_1"']
    for num, name, typ, side, slot in MAX_PINS:
        y = top - 2.54 - slot * 2.54
        x, ang = (-w - 2.54, 0) if side == 'L' else (w + 2.54, 180)
        S.append('\t\t\t(pin %s line (at %.2f %.2f %d) (length 2.54) (name "%s" (effects (font (size 1.27 1.27)))) (number "%s" (effects (font (size 1.27 1.27)))))' % (typ, x, y, ang, name, num))
    S += ['\t\t)', '\t)']
    i = txt.rstrip().rfind(')')
    txt = txt[:i].rstrip() + '\n' + '\n'.join(S) + '\n)\n'
    open(SYMLIB, 'w', encoding='utf-8', newline='\n').write(txt)
    print('symbol MAX7317AEE added')

if __name__ == '__main__':
    import sys
    if 'obd_jiatel' in sys.argv:
        obd_jiatel()
    else:
        wrover(); obd(); obd_jiatel(); max7317_sym()
