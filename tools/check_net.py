"""Parse the exported KiCad netlist and print the nodes of selected nets (cross-check vs design)."""
import sys, os
from kisym import parse, find, find1

net = parse(open(os.path.join(os.path.dirname(__file__), '..', 'OVMS-Lite.net'), encoding='utf-8').read())
nets = find1(net, 'nets')
table = {}
for n in find(nets, 'net'):
    name = find1(n, 'name')[1]
    nodes = []
    for nd in find(n, 'node'):
        ref = find1(nd, 'ref')[1]; pin = find1(nd, 'pin')[1]
        pf = find1(nd, 'pinfunction')
        nodes.append('%s.%s%s' % (ref, pin, '(' + pf[1] + ')' if pf else ''))
    table[name] = nodes
print(len(table), 'nets')
want = sys.argv[1:] or ['SD_DATA0', 'CAN1_RS', 'CAN2_RS', 'CAN2_RS_CTL', 'MDM_RXD', 'MDM_TXD', 'SP_MISO', 'ADC_IN', 'VBAT', 'VSYS', 'CAN_RO', 'GND']
for w in want:
    hits = [k for k in table if k == w or k.endswith('/' + w)]
    for k in hits:
        nodes = table[k]
        print('%s (%d): %s' % (k, len(nodes), ', '.join(nodes)))
single = [k for k, v in table.items() if len(v) == 1 and not k.startswith('unconnected')]
print('single-node nets:', single)
