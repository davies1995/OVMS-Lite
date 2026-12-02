"""Compare OVMS_Lite:SIM7600G-H symbol pins with Table 3 of the SIMCom SIM7600G(-H) Hardware Design V1.08,
and check how each pad is used in the netlist against the datasheet's handling rules."""
import re, sys, os
import pymupdf
import kisym
from kisym import parse, find, find1

PDF = r'C:\home\claude\SIM7600G(-H)_SIM7600NA(-H)_Hardware_Design_V1.08.pdf'
doc = pymupdf.open(PDF)
lines = []
for pg in (15, 16):          # pages 16-17 hold Table 3
    t = doc[pg].get_text()
    t = t[t.find('Pin name') + 8:] if 'Table3' in t else t[t.find('/ 81') + 4:]
    lines += [l.strip() for l in t.split('\n') if l.strip()]
table = {}
i = 0
while i < len(lines) - 1:
    if re.fullmatch(r'\d{1,3}', lines[i]) and not re.fullmatch(r'\d{1,3}', lines[i + 1]):
        n = int(lines[i])
        if 1 <= n <= 135 and n not in table:
            table[n] = lines[i + 1]
        i += 2
    else:
        i += 1
norm = lambda s: re.sub(r'[*●\s]', '', s).upper()
print('datasheet table entries:', len(table))

sym = {int(p['number']): p for p in kisym.pins('OVMS_Lite:SIM7600G-H')}
ALIAS = {('BOOT_CFG0', 'USB_BOOT'), ('NC', 'RESERVED')}
mism = []
for n in range(1, 136):
    ds = norm(table.get(n, '?'))
    sy = norm(sym[n]['name']) if n in sym else 'MISSING'
    if ds != sy and (sy, ds) not in ALIAS:
        mism.append('pad %3d: datasheet %-12s symbol %-12s (%s)' % (n, ds, sy, sym.get(n, {}).get('type')))
print('symbol vs datasheet name mismatches: %d' % len(mism))
print('\n'.join(mism))

# ---- usage in netlist
net = parse(open(os.path.join(os.path.dirname(__file__), '..', 'OVMS-Lite.net'), encoding='utf-8').read())
pin_net = {}
node_net_all = {}
for nn in find(find1(net, 'nets'), 'net'):
    name = find1(nn, 'name')[1]
    for nd in find(nn, 'node'):
        node_net_all[(find1(nd, 'ref')[1], find1(nd, 'pin')[1])] = name
        if find1(nd, 'ref')[1] == 'U16':
            pin_net[int(find1(nd, 'pin')[1])] = name
used = lambda n: pin_net.get(n, 'unconnected')
print('\n-- pad usage summary (datasheet name -> net)')
groups = {}
for n in range(1, 136):
    ds = norm(table.get(n, '?'))
    groups.setdefault(ds, []).append((n, used(n)))
issues = []
for name, lst in sorted(groups.items()):
    nets = sorted({u if not u.startswith('unconnected') else 'NC' for _, u in lst})
    print('  %-12s pads %-40s -> %s' % (name, ','.join(str(n) for n, _ in lst)[:40], ', '.join(nets)))
    if name == 'GND' and nets != ['GND']:
        issues.append('GND pad not grounded: %s' % lst)
    if name == 'VBAT' and nets != ['VBAT_MDM']:
        issues.append('VBAT pads: %s' % lst)
    if name in ('RESERVED',) and nets != ['NC']:
        issues.append('RESERVED pad connected: %s' % lst)
    if name == 'USB_BOOT' and nets != ['NC']:
        others = [k for k, v in node_net_all.items() if v == nets[0] and k[0] != 'U16']
        if any(not r.startswith('TP') for r, _ in others):
            issues.append('USB_BOOT (85) must not be pulled up at power-on: %s' % others)
        else:
            print('    USB_BOOT net carries only test pads: %s' % others)
print('\nusage issues:', issues or 'none')
