"""Emit a hierarchical KiCad 10 schematic for OVMS-Lite from design.py.
Connectivity is by net labels placed exactly on pin connection points:
global labels for nets used on more than one sheet, local labels otherwise.
Unused visible pins get no-connect flags."""
import os, uuid, math, collections
import kisym
from kisym import Sym, dump, find, find1
import design

PROJ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NAME = 'OVMS-Lite'
ROOT_UUID = 'ab01f2d9-1fb8-4f2e-9c58-1a060c70f442'   # keep existing root uuid
U = lambda: str(uuid.uuid4())
G = 2.54


def snap(v):
    return round(v / 1.27) * 1.27


# ------------------------------------------------------------------ net classification
net_sheets = collections.defaultdict(set)
for c in design.COMPONENTS:
    for n in c['nets'].values():
        if n:
            net_sheets[n].add(c['sheet'])
GLOBAL = {n for n, s in net_sheets.items() if len(s) > 1}
# power-ish nets always global for readability
GLOBAL |= {n for n in net_sheets if n in ('GND', '+3V3', 'V5', 'VSYS', 'VBAT', 'VBAT_MDM')}

# ------------------------------------------------------------------ symbol info
SYMS = {}
PINS = {}
# Electrical-type corrections in the embedded symbol copies (library is not modified):
#  MCP2515 SO is tri-stated when CS is high (shared MISO); RX0BF/RX1BF are tied and always
#  written to the same level by the firmware (BFPCTRL), as on OVMS v3.3.
PIN_TYPE_OVERRIDE = {('Interface_CAN_LIN:MCP2515-xSO', n): 'tri_state' for n in ('10', '11', '15')}


def _override(lid, s):
    for sub in find(s, 'symbol'):
        for p in find(sub, 'pin'):
            num = find1(p, 'number')[1]
            if (lid, num) in PIN_TYPE_OVERRIDE:
                p[1] = Sym(PIN_TYPE_OVERRIDE[(lid, num)])
    return s


for c in design.COMPONENTS:
    lid = c['lib']
    if lid not in SYMS:
        SYMS[lid] = _override(lid, kisym.get_symbol(lid))
        PINS[lid] = kisym.pins(lid)


def bbox(lid):
    ps = PINS[lid]
    xs = [p['x'] for p in ps] + [0]
    ys = [p['y'] for p in ps] + [0]
    return min(xs), max(xs), min(ys), max(ys)


# ------------------------------------------------------------------ validation
errors = []
for c in design.COMPONENTS:
    nums = collections.Counter(p['number'] for p in PINS[c['lib']])
    for k in c['nets']:
        if k not in nums:
            errors.append('%s: pin %s not in %s' % (c['ref'], k, c['lib']))
    fp = c['fp']
    if fp:
        lib, name = fp.split(':')
        base = os.path.join(PROJ, 'OVMS_Lite.pretty') if lib == 'OVMS_Lite' else os.path.join(r'C:\Program Files\KiCad\10.0\share\kicad\footprints', lib + '.pretty')
        if not os.path.exists(os.path.join(base, name + '.kicad_mod')):
            errors.append('%s: footprint missing %s' % (c['ref'], fp))
refs = collections.Counter(c['ref'] for c in design.COMPONENTS)
errors += ['duplicate ref %s' % r for r, k in refs.items() if k > 1]
if errors:
    raise SystemExit('\n'.join(errors))

# ------------------------------------------------------------------ emit helpers
def eff(size=1.27, hide=False, justify=None):
    e = [Sym('effects'), [Sym('font'), [Sym('size'), size, size]]]
    if justify:
        e.append([Sym('justify')] + [Sym(j) for j in justify.split()])
    if hide:
        e.append([Sym('hide'), Sym('yes')])
    return e


def prop(k, v, x, y, hide=False, ang=0, justify=None):
    return [Sym('property'), k, v, [Sym('at'), x, y, ang], eff(hide=hide, justify=justify)]


def label_item(net, x, y, pin_angle, is_global):
    # label text must run away from the symbol body
    ang = {0: 180, 180: 0, 90: 270, 270: 90}[int(pin_angle) % 360]
    just = 'right' if ang in (180, 270) else 'left'
    if is_global:
        return [Sym('global_label'), net, [Sym('shape'), Sym('bidirectional')], [Sym('at'), x, y, ang],
                [Sym('fields_autoplaced'), Sym('yes')], eff(justify=just), [Sym('uuid'), U()],
                prop('Intersheetrefs', '${INTERSHEET_REFS}', x, y, hide=True)]
    return [Sym('label'), net, [Sym('at'), x, y, ang], [Sym('fields_autoplaced'), Sym('yes')],
            eff(justify=just + ' bottom'), [Sym('uuid'), U()]]


PAPERS = [('A4', 297, 210), ('A3', 420, 297), ('A2', 594, 420), ('A1', 841, 594), ('A0', 1189, 841)]


def build_sheet(sname, sheet_uuid, page):
    comps = [c for c in design.COMPONENTS if c['sheet'] == sname]
    items = []
    used_libs = []
    # layout: row-major grid, cell size from symbol bbox + label allowance
    cells = []
    for c in comps:
        x0, x1, y0, y1 = bbox(c['lib'])
        lab = max([len(n) for n in c['nets'].values() if n] + [4]) * 1.0 + 6
        w = (x1 - x0) + 2 * lab + 8
        h = (y1 - y0) + 12
        cells.append((c, w, h, x0, x1, y0, y1))
    # choose paper: try widths
    total_area = sum(w * h for _, w, h, *_ in cells) * 1.25
    paper = next(p for p in PAPERS if p[1] * p[2] * 0.8 > total_area or p[0] == 'A0')
    maxw = paper[1] - 40
    x, y, rowh = 20.0, 25.0, 0.0
    for c, w, h, x0, x1, y0, y1 in cells:
        if x + w > maxw + 20 and x > 20:
            x, y, rowh = 20.0, y + rowh, 0.0
        # symbol origin so that bbox sits inside the cell
        ox = snap(x + (w - (x1 - x0)) / 2 - x0)
        oy = snap(y + 6 + y1)          # symbol y-up -> sheet y-down
        c['_pos'] = (ox, oy)
        x += w
        rowh = max(rowh, h)
    height_needed = y + rowh + 20
    while height_needed > paper[2] and paper != PAPERS[-1]:
        paper = PAPERS[PAPERS.index(paper) + 1]
    for c in comps:
        lid = c['lib']
        if lid not in used_libs:
            used_libs.append(lid)
        ox, oy = c['_pos']
        x0, x1, y0, y1 = bbox(lid)
        f = c['fields']
        dnp = 'yes' if f.get('DNP') == 'yes' else 'no'
        is_power = lid.startswith('power:')
        ib = find1(SYMS[lid], 'in_bom')
        in_bom = not is_power and not (ib and str(ib[1]) == 'no')
        sym = [Sym('symbol'), [Sym('lib_id'), lid], [Sym('at'), ox, oy, 0], [Sym('unit'), 1],
               [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes') if in_bom else Sym('no')],
               [Sym('on_board'), Sym('no') if is_power else Sym('yes')], [Sym('dnp'), Sym(dnp)],
               [Sym('fields_autoplaced'), Sym('yes')], [Sym('uuid'), str(uuid.uuid5(uuid.NAMESPACE_URL, 'ovms-lite/sym/' + c['ref']))],
               prop('Reference', c['ref'], ox, snap(oy - y1 - 2.54), hide=is_power),
               prop('Value', c['value'], ox, snap(oy - y0 + 2.54)),
               prop('Footprint', c['fp'], ox, oy, hide=True),
               prop('Datasheet', '', ox, oy, hide=True)]
        for k in ('MPN', 'Note'):
            if f.get(k):
                sym.append(prop(k, f[k], ox, oy, hide=True))
        if not is_power:
            sym.append(prop('MPN', f.get('MPN', c['value']), ox, oy, hide=True)) if not f.get('MPN') else None
        seen_pins = set()
        for p in PINS[lid]:
            if p['number'] in seen_pins:
                continue
            seen_pins.add(p['number'])
            sym.append([Sym('pin'), p['number'], [Sym('uuid'), U()]])
        sym.append([Sym('instances'), [Sym('project'), NAME, [Sym('path'), '/%s/%s' % (ROOT_UUID, sheet_uuid),
                                                              [Sym('reference'), c['ref']], [Sym('unit'), 1]]]])
        items.append(sym)
        # labels / no-connects at pin points (dedupe stacked pins)
        placed = set()
        for p in PINS[lid]:
            px, py = round(ox + p['x'], 2), round(oy - p['y'], 2)
            key = (px, py)
            net = c['nets'].get(p['number'])
            if net:
                if key in placed:
                    continue
                placed.add(key)
                items.append(label_item(net, px, py, p['angle'], net in GLOBAL))
            elif not p['hidden'] and p['type'] != 'no_connect':
                # only flag if no other pin on this point carries a net
                if any(c['nets'].get(q['number']) for q in PINS[lid] if round(ox + q['x'], 2) == px and round(oy - q['y'], 2) == py):
                    continue
                if key in placed:
                    continue
                placed.add(key)
                items.append([Sym('no_connect'), [Sym('at'), px, py], [Sym('uuid'), U()]])
    lib_symbols = [Sym('lib_symbols')] + [SYMS[l] for l in used_libs]
    doc = [Sym('kicad_sch'), [Sym('version'), 20260101], [Sym('generator'), 'ovms_lite_gen'], [Sym('generator_version'), '10.0'],
           [Sym('uuid'), sheet_uuid], [Sym('paper'), paper[0]],
           [Sym('title_block'), [Sym('title'), 'OVMS-Lite - ' + sname], [Sym('rev'), 'A'],
            [Sym('comment'), 1, 'Generated by tools/gen_sch.py from tools/design.py - edit design.py, not this file']],
           lib_symbols] + items
    with open(os.path.join(PROJ, sname + '.kicad_sch'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(dump(doc) + '\n')
    return paper[0], len(comps)


def main():
    sheets = []
    for i, s in enumerate(design.SHEETS):
        su = str(uuid.uuid5(uuid.NAMESPACE_URL, 'ovms-lite/' + s))
        paper, n = build_sheet(s, su, i + 2)
        sheets.append((s, su, i + 2))
        print('%-12s %3d parts  paper %s' % (s, n, paper))
    items = []
    for i, (s, su, page) in enumerate(sheets):
        x, y = 30 + (i % 3) * 70, 40 + (i // 3) * 50
        items.append([Sym('sheet'), [Sym('at'), x, y], [Sym('size'), 50, 30], [Sym('exclude_from_sim'), Sym('no')],
                      [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')], [Sym('dnp'), Sym('no')],
                      [Sym('fields_autoplaced'), Sym('yes')],
                      [Sym('stroke'), [Sym('width'), 0.1524], [Sym('type'), Sym('solid')]],
                      [Sym('fill'), [Sym('color'), 0, 0, 0, 0.0]], [Sym('uuid'), su],
                      [Sym('property'), 'Sheetname', s, [Sym('at'), x, y - 0.7, 0], eff(justify='left bottom')],
                      [Sym('property'), 'Sheetfile', s + '.kicad_sch', [Sym('at'), x, y + 30.6, 0], eff(justify='left top')],
                      [Sym('instances'), [Sym('project'), NAME, [Sym('path'), '/' + ROOT_UUID, [Sym('page'), str(page)]]]]])
    items.append([Sym('text'), 'OVMS-Lite: OVMS v3.3-compatible OBD-II module (stock firmware). 12V OBD -> 5V buck; 1S LiPo backup via load-sharing; '
                  'modem 3.94V buck; 3.3V buck. Hardware read-only switch forces all CAN transceivers to listen-only.',
                  [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), 30, 150, 0], eff(justify='left bottom'), [Sym('uuid'), U()]])
    doc = [Sym('kicad_sch'), [Sym('version'), 20260101], [Sym('generator'), 'ovms_lite_gen'], [Sym('generator_version'), '10.0'],
           [Sym('uuid'), ROOT_UUID], [Sym('paper'), 'A4'],
           [Sym('title_block'), [Sym('title'), 'OVMS-Lite'], [Sym('rev'), 'A']],
           [Sym('lib_symbols')]] + items + [[Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]]]
    with open(os.path.join(PROJ, NAME + '.kicad_sch'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(dump(doc) + '\n')
    print('root written;', len(design.COMPONENTS), 'components,', len(GLOBAL), 'global nets,', len(net_sheets), 'nets')


if __name__ == '__main__':
    main()
