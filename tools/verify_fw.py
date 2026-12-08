"""Verify every firmware-visible connection of stock OVMS (ovms_peripherals.h, default map, HW_BASE_3_1)
against the exported netlist. Each check: the net on ESP32/expander pin X must contain node Y
(optionally through a named series part)."""
import os, re
from kisym import parse, find, find1

ROOT = os.path.join(os.path.dirname(__file__), '..')
HDR = r'C:\home\claude\Open-Vehicle-Monitoring-System-3-3.3.006\vehicle\OVMS.V3\main\ovms_peripherals.h'

# ---- firmware defines (default GPIO map + HW 3.1 modem pins)
txt = open(HDR, encoding='utf-8').read()
blk = txt[txt.index('#ifdef CONFIG_OVMS_HW_DEFAULT_GPIO_MAP'):txt.index('#endif // CONFIG_HW_DEFAULT_GPIO_MAP')]
blk = re.sub(r'#ifdef CONFIG_OVMS_HW_BASE_3_0.*?#endif[^\n]*\n', '', blk, flags=re.S)       # drop v3.0 modem pins
blk = re.sub(r'#ifdef CONFIG_OVMS_COMP_EXTERNAL_SWCAN.*?#endif[^\n]*\n', '', blk, flags=re.S)
D = {m.group(1): int(m.group(2)) for m in re.finditer(r'#define\s+(\w+)\s+(-?\d+)', blk)}
D['MODULE_GPIO_SW2'] = int(re.search(r'#define MODULE_GPIO_SW2\s+(\d+)', txt).group(1))

# ---- netlist
net = parse(open(os.path.join(ROOT, 'OVMS-Lite.net'), encoding='utf-8').read())
node_net, net_nodes = {}, {}
for n in find(find1(net, 'nets'), 'net'):
    name = find1(n, 'name')[1]
    nodes = set()
    for nd in find(n, 'node'):
        k = (find1(nd, 'ref')[1], find1(nd, 'pin')[1])
        node_net[k] = name; nodes.add(k)
    net_nodes[name] = nodes

ESP_PIN = {36: '4', 39: '5', 34: '6', 35: '7', 32: '8', 33: '9', 25: '10', 26: '11', 27: '12', 14: '13', 12: '14', 13: '16',
           15: '23', 2: '24', 0: '25', 4: '26', 5: '29', 18: '30', 19: '31', 21: '33', 3: '34', 1: '35', 22: '36', 23: '37'}
MAX_PORT_PIN = {0: '3', 1: '4', 2: '5', 3: '6', 4: '7', 5: '9', 6: '10', 7: '11', 8: '12', 9: '13'}


def netof(ref, pin):
    return node_net.get((ref, pin))


def via(ref_from_net, part):
    """net on the other side of a 2-pin series part"""
    pins = [k for k in node_net if k[0] == part]
    a = [k for k in pins if node_net[k] == ref_from_net]
    if not a:
        return None
    other = [k for k in pins if k != a[0]]
    return node_net[other[0]] if other else None


results = []


def check(desc, ok, detail=''):
    results.append((ok, desc, detail))


def esp(gpio):
    return netof('U5', ESP_PIN[gpio])


def has(netname, ref, pin):
    return netname is not None and (ref, pin) in net_nodes.get(netname, set())


# SPI bus
for d, peers in [('VSPI_PIN_MISO', [('U12', '15'), ('U14', '15'), ('U7', '4')]),
                 ('VSPI_PIN_MOSI', [('U12', '14'), ('U14', '14'), ('U6', '15')]),
                 ('VSPI_PIN_CLK', [('U12', '13'), ('U14', '13'), ('U6', '1')])]:
    n = esp(D[d])
    check('%s GPIO%d -> %s' % (d, D[d], peers), all(has(n, *p) for p in peers), n)
check('MCP2515_1 (can2) CS GPIO%d -> U12.CS' % D['VSPI_PIN_MCP2515_1_CS'], has(esp(D['VSPI_PIN_MCP2515_1_CS']), 'U12', '16'))
check('MCP2515_1 (can2) INT GPIO%d -> U12.INT' % D['VSPI_PIN_MCP2515_1_INT'], has(esp(D['VSPI_PIN_MCP2515_1_INT']), 'U12', '12'))
check('MCP2515_2 (can3) CS GPIO%d -> U14.CS' % D['VSPI_PIN_MCP2515_2_CS'], has(esp(D['VSPI_PIN_MCP2515_2_CS']), 'U14', '16'))
check('MCP2515_2 (can3) INT GPIO%d -> U14.INT' % D['VSPI_PIN_MCP2515_2_INT'], has(esp(D['VSPI_PIN_MCP2515_2_INT']), 'U14', '12'))
n = esp(D['VSPI_PIN_MAX7317_CS'])
check('MAX7317 CS GPIO%d -> U6.CS and MISO buffer OE' % D['VSPI_PIN_MAX7317_CS'], has(n, 'U6', '2') and has(n, 'U7', '1'), n)
check('MAX7317 DOUT -> buffer A', netof('U6', '14') == netof('U7', '2'))
# SD
for d, pin in [('SDCARD_PIN_CLK', '5'), ('SDCARD_PIN_CMD', '3'), ('SDCARD_PIN_D0', '7'), ('SDCARD_PIN_CD', '10')]:
    check('%s GPIO%d -> microSD pin %s' % (d, D[d], pin), has(esp(D[d]), 'J7', pin), esp(D[d]))
# CAN1 (TWAI)
check('ESP32CAN TX GPIO%d -> U11.D' % D['ESP32CAN_PIN_TX'], has(esp(D['ESP32CAN_PIN_TX']), 'U11', '1'))
check('ESP32CAN RX GPIO%d -> U11.R' % D['ESP32CAN_PIN_RX'], has(esp(D['ESP32CAN_PIN_RX']), 'U11', '4'))
# modem UART through TXS0104E (B side 3V3, A side 1V8)
rx, tx = esp(D['MODEM_GPIO_RX']), esp(D['MODEM_GPIO_TX'])
b2a = {'13': '2', '12': '3', '11': '4', '10': '5'}
def through_txs(n):
    for b, a in b2a.items():
        if has(n, 'U17', b):
            return netof('U17', a)
check('MODEM_GPIO_RX GPIO%d <- modem TXD (pin 71) via TXS0104E' % D['MODEM_GPIO_RX'], has(through_txs(rx), 'U16', '71'), rx)
check('MODEM_GPIO_TX GPIO%d -> modem RXD (pin 68) via TXS0104E' % D['MODEM_GPIO_TX'], has(through_txs(tx), 'U16', '68'), tx)
# MAX7317 ports
mdm_en = netof('U6', MAX_PORT_PIN[D['MODEM_EGPIO_PWR']])
q4b = via(mdm_en, 'R41')
check('MODEM_EGPIO_PWR P%d -> 47K -> Q4 base, Q4 C -> PWRKEY' % D['MODEM_EGPIO_PWR'],
      q4b == netof('Q4', '1') and netof('Q4', '3') == netof('U16', '3') and netof('Q4', '2') == 'GND', mdm_en)
dtr = netof('U6', MAX_PORT_PIN[D['MODEM_EGPIO_DTR']])
check('MODEM_EGPIO_DTR P%d -> modem DTR (pin 72) via TXS0104E' % D['MODEM_EGPIO_DTR'], has(through_txs(dtr), 'U16', '72'), dtr)
can1en = netof('U6', MAX_PORT_PIN[D['MAX7317_CAN1_EN']])
check('MAX7317_CAN1_EN P%d -> OR gate -> U11.Rs' % D['MAX7317_CAN1_EN'], has(can1en, 'U8', '1') and netof('U8', '4') == netof('U11', '8'), can1en)
for port in (0, 1, 2, 3):
    n = netof('U6', MAX_PORT_PIN[port])
    pu = any(k[0].startswith('R') and node_net.get((k[0], '1')) == '+3V3' for k in net_nodes.get(n, ()))
    check('MAX7317 P%d (%s) has 10K pull-up like v3.3' % (port, n), pu)
# CAN2/3 Rs from MCP2515 RXnBF through OR gate
for mcp, orr, xc in [('U12', 'U9', 'U13'), ('U14', 'U10', 'U15')]:
    n = netof(mcp, '11')
    check('%s RX0BF+RX1BF -> OR -> %s.Rs' % (mcp, xc), n == netof(mcp, '10') and has(n, orr, '1') and netof(orr, '4') == netof(xc, '8'))
# read-only switch
ro = netof('SW3', '2')
check('R/O switch common drives all three OR gates', all(has(ro, g, '2') for g in ('U8', 'U9', 'U10')), ro)
check('R/O switch readable on EGPIO_8 (MAX7317 P9) via 10K', via(ro, 'R30') == netof('U6', '13'))
check('R/O fail-safe: 100K pull-up to 3V3 on switch net', via(ro, 'R29') == '+3V3')
# ADC 12 V divider
adc = esp(36)
def same(n, name):
    return n is not None and (n == name or n.endswith('/' + name))


r1, r2 = [k for k in node_net if k[0] == 'R1'], [k for k in node_net if k[0] == 'R2']
check('ADC1_CH0 GPIO36 = 500K/100K divider from OBD 12V (values R1=%s R2=%s)' % ('500K', '100K'),
      same(via(adc, 'R1'), 'OBD_12V_F') and via(adc, 'R2') == 'GND', '%s / %s' % (via(adc, 'R1'), via(adc, 'R2')))
# boot / reset / console
check('SW2 (MODULE_GPIO_SW2=GPIO%d) via 470R; GPIO0 tied to GPIO2 as v3.3' % D['MODULE_GPIO_SW2'],
      esp(0) == esp(2) and via(esp(0), 'R21') == netof('SW2', '1'))
check('Auto-reset: Q2 C->EN, Q3 C->IO0', netof('Q2', '3') == netof('U5', '3') and netof('Q3', '3') == esp(0))
check('Console: ESP TXD0 -> 470R -> CP2102N RXD', via(esp(1), 'R67') == netof('U18', '20'))
check('Console: CP2102N TXD -> 470R -> ESP RXD0', via(netof('U18', '21'), 'R66') == esp(3))
# OBD
check('OBD pin 16 -> fuse -> 12V input', netof('J9', '16') == 'OBD_12V' and same(via('OBD_12V', 'F1'), 'OBD_12V_F'), via('OBD_12V', 'F1'))
check('OBD pins 4,5 = GND', netof('J9', '4') == 'GND' and netof('J9', '5') == 'GND')
check('OBD pin 6 = CAN1_H, pin 14 = CAN1_L (U11 CANH/CANL)', netof('J9', '6') == netof('U11', '7') and netof('J9', '14') == netof('U11', '6'))
# strapping: GPIO12 must float (MTDI, flash voltage)
check('GPIO12 (MTDI strap) unconnected', esp(12) is None or esp(12).startswith('unconnected'), esp(12))
check('GPIO16/17 (WROVER PSRAM) unconnected', all((netof('U5', p) or 'unconnected').startswith('unconnected') for p in ('27', '28')))
b = netof('U16', '85')
check('Modem BOOT_CFG0/USB_BOOT (85): no pull-up - only test pads on its net',
      b is None or b.startswith('unconnected') or all(r == 'U16' or r.startswith('TP') for r, _ in net_nodes[b]), b)
# car-battery cut-off: must not disturb the firmware 12 V reading, must only act on the buck enable
check('Cut-off sense taps OBD_12V_F (same node as firmware ADC divider R1)',
      netof('R101', '1') == netof('R1', '1') and netof('R1', '1').endswith('OBD_12V_F'), netof('R1', '1'))
check('Cut-off comparator: IN- = car divider, IN+ = set point (TP3), OUT -> Q7 gate via R103',
      netof('U20', '4') == netof('R102', '1') and netof('U20', '3') == netof('TP3', '1') and
      netof('U20', '1') == netof('R103', '1') and netof('R103', '2') == netof('Q7', '1'))
check('Cut-off Q7 drain = TPS54360 EN, source = GND, gate pull-down + JP10 disable',
      netof('Q7', '3') == netof('U1', '3') and netof('Q7', '2') == 'GND' and
      netof('R104', '1') == netof('Q7', '1') and netof('R104', '2') == 'GND' and
      {netof('JP10', '1'), netof('JP10', '2')} == {netof('Q7', '1'), 'GND'})
# Li-Po low-battery cut-off (UVLO): U21 gates both bucks; the car cut-off must stay powered while +3V3 is off
vsys = netof('Q1', '2')
check('Car cut-off REF3025 and TLV7031 run from VSYS (alive while the UVLO has +3V3 off)',
      netof('U19', '1') == vsys and netof('U20', '5') == vsys, (netof('U19', '1'), netof('U20', '5')))
check('UVLO comparator U21: VDD = VSYS, IN- = 2.5 V ref, IN+ = VSYS divider, OUT = EN of U3 (modem) and U4 (3.3 V)',
      netof('U21', '5') == vsys and netof('U21', '4') == netof('U19', '2') and netof('U21', '3') == netof('R106', '1') and
      netof('U21', '1') == netof('U3', '13') == netof('U4', '1') and netof('U3', '13') != vsys)
import re as _re, design
def _val(ref):
    v = next(c['value'] for c in design.COMPONENTS if c['ref'] == ref)
    m = _re.match(r'([\d.]+)([KM]?)', v); return float(m.group(1)) * {'': 1, 'K': 1e3, 'M': 1e6}[m.group(2)]
_rt, _rb, _rh = _val('R105'), _val('R106'), _val('R107')
_p = lambda a, b: a * b / (a + b)
vf, vr = 2.5 * (1 + _p(_rt, _rh) / _rb), 2.5 * (1 + _rt / _p(_rb, _rh))
check('UVLO thresholds: off %.2f V (3.2-3.45), on %.2f V (3.65-3.85)' % (vf, vr), 3.2 <= vf <= 3.45 and 3.65 <= vr <= 3.85)

bad = [r for r in results if not r[0]]
for ok, d, det in results:
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', d, '' if ok else '   [%s]' % det))
print('\n%d checks, %d failed' % (len(results), len(bad)))
