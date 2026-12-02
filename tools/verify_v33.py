"""Component-level comparison with the OVMS v3.3 mainboard + modem schematics (transcribed from
Mainboard_SCH_v3.3_20211213.pdf pages 2-6 and Modem_SCH_v3.3_20211213.pdf). For every circuit kept from v3.3,
check that a part with the v3.3 value connects the same two nets (or pin)."""
import os, re
from kisym import parse, find, find1

net = parse(open(os.path.join(os.path.dirname(__file__), '..', 'OVMS-Lite.net'), encoding='utf-8').read())
val = {find1(c, 'ref')[1]: find1(c, 'value')[1] for c in find(find1(net, 'components'), 'comp')}
pinnet = {}
for n in find(find1(net, 'nets'), 'net'):
    name = re.sub(r'^/[^/]+/', '', find1(n, 'name')[1])
    for nd in find(n, 'node'):
        pinnet[(find1(nd, 'ref')[1], find1(nd, 'pin')[1])] = name


def two(ref):
    return {pinnet.get((ref, '1')), pinnet.get((ref, '2'))}


def find_part(prefix, value, a, b):
    for ref, v in val.items():
        if ref.startswith(prefix) and v.split('/')[0].split(' ')[0].upper() == value.upper() and two(ref) == {a, b}:
            return ref
    return None


def pin(ref, p):
    return pinnet.get((ref, p))


CHECKS = [
    # (v3.3 ref, description, kind, args)
    ('R26', 'EN pull-up 12K 3V3-EN', 'R', ('12K', '+3V3', 'ESP_EN')),
    ('C24', 'EN delay 1uF', 'C', ('1uF', 'ESP_EN', 'GND')),
    ('R23', 'Reset button 470R', 'R', ('470R', 'ESP_EN', 'RST_SW')),
    ('C22', 'Reset button 10pF', 'C', ('10pF', 'RST_SW', 'GND')),
    ('R?', 'Boot button 470R on IO0/IO2', 'R', ('470R', 'SD_DATA0', 'BOOT_SW')),
    ('C23', 'Boot button 10pF', 'C', ('10pF', 'BOOT_SW', 'GND')),
    ('R27', 'Auto-reset base 12K (DTR)', 'R', ('12K', 'CSL_DTR', 'Q2_B')),
    ('R28', 'Auto-reset base 12K (RTS)', 'R', ('12K', 'CSL_RTS', 'Q3_B')),
    ('R6', 'MAX7317 CS pull-up 10K', 'R', ('10K', '+3V3', 'SP_CS3')),
    ('R8', 'P0 MDM_EN pull-up 10K', 'R', ('10K', '+3V3', 'MDM_EN')),
    ('R5', 'P1 SW_CTL pull-up 10K', 'R', ('10K', '+3V3', 'SW_CTL')),
    ('R4', 'P2 EGPIO_1 pull-up 10K', 'R', ('10K', '+3V3', 'EGPIO_1')),
    ('R9', 'P3 EGPIO_2 pull-up 10K', 'R', ('10K', '+3V3', 'EGPIO_2')),
    ('C20', 'ESP32 bulk 10uF', 'C', ('10uF', '+3V3', 'GND')),
    ('R29', 'ADC top 500K', 'R', ('500K', 'OBD_12V_F', 'ADC_IN')),
    ('R30', 'ADC bottom 100K', 'R', ('100K', 'ADC_IN', 'GND')),
    ('C30', 'ADC filter 100nF', 'C', ('100nF', 'ADC_IN', 'GND')),
    ('R22', 'CP2102 TXD -> ESP RXD0 470R', 'R', ('470R', 'CP_TXD', 'CSL_TXD')),
    ('R25', 'ESP TXD0 -> CP2102 RXD 12K', 'R', ('12K', 'CSL_RXD', 'CP_RXD')),
    ('R33', 'CAN2 TXnRTS pull-up 100K', 'R', ('100K', '+3V3', 'CAN2_RTS')),
    ('R34', 'CAN3 TXnRTS pull-up 100K', 'R', ('100K', '+3V3', 'CAN3_RTS')),
    ('R10', 'CAN2 CS pull-up 10K', 'R', ('10K', '+3V3', 'SP_CS1')),
    ('R12', 'CAN3 CS pull-up 10K', 'R', ('10K', '+3V3', 'SP_CS2')),
    ('R31', 'CAN2 RESET pull-up 10K', 'R', ('10K', '+3V3', 'CAN2_RST')),
    ('R32', 'CAN3 RESET pull-up 10K', 'R', ('10K', '+3V3', 'CAN3_RST')),
    ('R11', 'CAN2 RXnBF/Rs pull-up 10K', 'R', ('10K', '+3V3', 'CAN2_RS_CTL')),
    ('R13', 'CAN3 RXnBF/Rs pull-up 10K', 'R', ('10K', '+3V3', 'CAN3_RS_CTL')),
    ('C25', 'CAN2 OSC1 22pF', 'C', ('22pF', 'CAN2_OSC1', 'GND')),
    ('C26', 'CAN2 OSC2 22pF', 'C', ('22pF', 'CAN2_OSC2', 'GND')),
    ('C27', 'CAN3 OSC1 22pF', 'C', ('22pF', 'CAN3_OSC1', 'GND')),
    ('C28', 'CAN3 OSC2 22pF', 'C', ('22pF', 'CAN3_OSC2', 'GND')),
    ('R35', 'CAN1 termination 120R (jumpered)', 'R', ('120R', 'CAN1_H', 'CAN1_TERM')),
    ('R36', 'CAN2 termination 120R (jumpered)', 'R', ('120R', 'CAN2_H', 'CAN2_TERM')),
    ('R37', 'CAN3 termination 120R (jumpered)', 'R', ('120R', 'CAN3_H', 'CAN3_TERM')),
    ('C21', 'microSD 10uF', 'C', ('10uF', '+3V3', 'GND')),
    # modem board
    ('R16', 'PWRKEY base 47K from MDM_EN', 'R', ('47K', 'MDM_EN', 'Q4_B')),
    ('R17', 'PWRKEY base-emitter 47K', 'R', ('47K', 'Q4_B', 'GND')),
    ('C20m', 'PWRKEY 100nF', 'C', ('100nF', 'MDM_PWRKEY', 'GND')),
    ('R13m', 'NETLIGHT base 4.7K', 'R', ('4.7K', 'NETLIGHT', 'Q5_B')),
    ('R15m', 'NETLIGHT base-emitter 47K', 'R', ('47K', 'Q5_B', 'GND')),
    ('R14m', 'NETLIGHT LED 2K from VBAT', 'R', ('2K', 'VBAT_MDM', 'NET_LED_A')),
    ('R18m', 'FLIGHTMODE 4.7K pull-up to VDD_1V8', 'R', ('4.7K', 'VDD_1V8', 'FLIGHTMODE')),
    ('R10m', 'SIM DATA 22R', 'R', ('22R', 'USIM_DATA', 'SIM_IO')),
    ('R11m', 'SIM RST 22R', 'R', ('22R', 'USIM_RST', 'SIM_RST')),
    ('R12m', 'SIM CLK 22R', 'R', ('22R', 'USIM_CLK', 'SIM_CLK')),
    ('C12m', 'USIM_VDD 100nF', 'C', ('100nF', 'USIM_VDD', 'GND')),
    ('C13m', 'USIM_VDD 33pF', 'C', ('33pF', 'USIM_VDD', 'GND')),
    ('R5m', 'GNSS bias 10R from VBAT', 'R', ('10R', 'VBAT_MDM', 'GNSS_BIAS')),
    ('L2m', 'GNSS bias 47nH', 'L', ('47nH', 'GNSS_BIAS', 'GNSS_RF')),
    ('C6m', 'GNSS DC block 33pF', 'C', ('33pF', 'GNSS_DC', 'GNSS_RF')),
    ('R4m', 'GNSS series 0R', 'R', ('0R', 'GNSS_ANT', 'GNSS_DC')),
    ('R6m', 'MAIN pi series 0R', 'R', ('0R', 'MAIN_ANT', 'MAIN_RF')),
    ('R8m', 'AUX pi series 0R', 'R', ('0R', 'AUX_ANT', 'AUX_RF')),
    ('C16m', 'VDD_1V8 100nF', 'C', ('100nF', 'VDD_1V8', 'GND')),
]
fails = 0
for v33, desc, kind, (value, a, b) in CHECKS:
    r = find_part(kind, value, a, b)
    print('%s  %-6s %-40s -> %s' % ('PASS' if r else 'FAIL', v33, desc, r or 'not found'))
    fails += not r
# pin-level checks
P = [
    ('TXS0104E OE tied to VCCA (VDD_1V8)', pin('U17', '8') == pin('U17', '1') == 'VDD_1V8'),
    ('TXS0104E VCCB = +3V3', pin('U17', '14') == '+3V3'),
    ('SN65HVD233 LBK (pin 5) open on all three', all(pin(u, '5') is None or pin(u, '5').startswith('unconnected') for u in ('U11', 'U13', 'U15'))),
    ('MCP2515 CLKOUT open', all((pin(u, '3') or 'unconnected').startswith('unconnected') for u in ('U12', 'U14'))),
    ('MCP2515 RX0BF = RX1BF (tied)', pin('U12', '10') == pin('U12', '11') and pin('U14', '10') == pin('U14', '11')),
    ('Q4 (PWRKEY) emitter GND, collector PWRKEY', pin('Q4', '2') == 'GND' and pin('Q4', '3') == 'MDM_PWRKEY'),
    ('Q5 (NETLIGHT) emitter GND, collector LED', pin('Q5', '2') == 'GND' and pin('Q5', '3') == 'NET_LED_K'),
    ('Auto-reset Q2: E=RTS C=EN', pin('Q2', '2') == 'CSL_RTS' and pin('Q2', '3') == 'ESP_EN'),
    ('Auto-reset Q3: E=DTR C=IO0', pin('Q3', '2') == 'CSL_DTR' and pin('Q3', '3') == 'SD_DATA0'),
    ('microSD DET switch to GND, DET_A = SD_DET', pin('J7', '9') == 'GND' and pin('J7', '10') == 'SD_DET'),
]
for d, ok in P:
    print('%s  %s' % ('PASS' if ok else 'FAIL', d)); fails += not ok
print('\n%d checks, %d failed' % (len(CHECKS) + len(P), fails))
