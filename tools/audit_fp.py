"""Audit: for every symbol used, compare chosen footprint with the library's default footprint / fp filters,
and check every symbol pin number exists as a pad in the chosen footprint (and vice versa)."""
import os, re, fnmatch
import kisym
from kisym import find, find1
import design

FPDIR = r'C:\Program Files\KiCad\10.0\share\kicad\footprints'
PROJ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def fp_pads(fp):
    lib, name = fp.split(':')
    base = os.path.join(PROJ, 'OVMS_Lite.pretty') if lib == 'OVMS_Lite' else os.path.join(FPDIR, lib + '.pretty')
    txt = open(os.path.join(base, name + '.kicad_mod'), encoding='utf-8').read()
    return set(re.findall(r'\(pad "([^"]*)"', txt)) - {''}


def expand(num):
    m = re.fullmatch(r'\[(.*)\]', num)
    if not m:
        return [num]
    out = []
    for part in m.group(1).split(','):
        if '-' in part:
            a, b = part.split('-'); out += [str(i) for i in range(int(a), int(b) + 1)]
        else:
            out.append(part)
    return out


seen = set()
for c in design.COMPONENTS:
    key = (c['lib'], c['fp'])
    if key in seen or not c['fp']:
        continue
    seen.add(key)
    s = kisym.get_symbol(c['lib'])
    props = {p[1]: p[2] for p in find(s, 'property')}
    deffp = props.get('Footprint', '')
    filt = props.get('ki_fp_filters', '')
    name = c['fp'].split(':')[1]
    ok_filter = (not filt) or any(fnmatch.fnmatch(name, f) for f in filt.split())
    pins = set()
    for p in kisym.pins(c['lib']):
        pins.update(expand(p['number']))
    pads = fp_pads(c['fp'])
    missing = sorted(pins - pads)
    extra = sorted(pads - pins)
    flag = []
    if deffp and deffp != c['fp']:
        flag.append('DEFAULT-FP %s' % deffp)
    if not ok_filter:
        flag.append('FILTER-MISMATCH [%s]' % filt)
    if missing:
        flag.append('PINS-WITHOUT-PAD %s' % missing)
    if extra:
        flag.append('PADS-WITHOUT-PIN %s' % extra)
    if flag:
        print('%-6s %-40s %-55s %s' % (c['ref'], c['lib'], c['fp'], ' | '.join(flag)))
