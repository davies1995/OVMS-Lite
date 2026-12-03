"""Small-signal loop check for the TPS54360 12 V -> 5 V stage (peak-current-mode, type-II comp).
Constants from TPS54360 datasheet SLVSBB4G sec 6.5 / 8.2.2.11: gm_ea = 350 uS, A_ea = 10000 V/V, gm_ps = 12 A/V,
Vref = 0.8 V. Plant: gm_ps * Zout(s) with Zout = Rload || (Cout + ESR), plus the current-loop sampling
double pole at fsw/2 (Ridley) with Q depending on the (unpublished) internal slope compensation -> swept.
Reports crossover and phase margin over load, output-cap derating and Q."""
import numpy as np

VOUT, VREF, FSW = 5.0, 0.8, 600e3
GMEA, AEA, GMPS = 350e-6, 10000.0, 12.0
RO = AEA / GMEA


def loop(f, comp, iout, cout, esr, q):
    s = 2j * np.pi * f
    rc, cc, cp = comp
    rl = VOUT / iout
    zcap = esr + 1 / (s * cout)
    zout = rl * zcap / (rl + zcap)
    wn = np.pi * FSW
    he = 1 / (1 + s / (wn * q) + (s / wn) ** 2)
    zc = rc + 1 / (s * cc)
    zcomp = 1 / (1 / zc + s * cp + 1 / RO)
    return (VREF / VOUT) * GMEA * zcomp * GMPS * zout * he


def margins(comp, iout, cout, esr, q):
    f = np.logspace(1, np.log10(FSW / 2), 20000)
    t = loop(f, comp, iout, cout, esr, q)
    mag = 20 * np.log10(np.abs(t))
    i = np.where(np.diff(np.sign(mag)) < 0)[0]
    if not len(i):
        return None, None, None
    fc = f[i[0]]
    pm = 180 + np.degrees(np.angle(t[i[0]]))
    ph = np.degrees(np.unwrap(np.angle(t)))
    j = np.where(ph <= -180)[0]
    gm = -mag[j[0]] if len(j) else float('inf')
    return fc, pm, gm


DESIGNS = {
    'rev A as drawn (31.6k / 4.7nF / 47pF)': (31.6e3, 4.7e-9, 47e-12),
    'TI SLVSBB4G example (13.0k / 6.8nF / 39pF)': (13.0e3, 6.8e-9, 39e-12),
}
# Cout: 2x47uF 10V X5R/X7R derated (TI: 58.3uF) + V5 extras on this board (10uF charger input C11 ~6uF eff, 100nF)
COUTS = {'derated 58 uF (TI)': 58.3e-6 + 6e-6, 'heavily derated 40 uF': 40e-6, 'nominal 100 uF': 100e-6}
LOADS = [0.1, 0.5, 1.5, 3.0]
QS = [0.5, 0.64, 1.0, 2.0]
for name, comp in DESIGNS.items():
    print('\n==', name)
    worst = (1e9, None)
    for cn, co in COUTS.items():
        for q in QS:
            row = []
            for il in LOADS:
                fc, pm, gm = margins(comp, il, co, 2.5e-3, q)
                row.append('%5.1fk %4.0f deg' % (fc / 1e3, pm))
                if pm < worst[0]:
                    worst = (pm, (cn, q, il, fc))
            print('  Cout %-22s Q=%-4s  %s' % (cn, q, ' | '.join(row)))
    print('  worst phase margin %.0f deg at %s' % worst)
print('\nLoads (A):', LOADS, '  each cell = crossover frequency, phase margin')
