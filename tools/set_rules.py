"""Write PCBWay 4-layer design rules and net classes into OVMS-Lite.kicad_pro (KiCad keeps them there)."""
import json, os, copy
PRO = os.path.join(os.path.dirname(__file__), '..', 'OVMS-Lite.kicad_pro')
pro = json.load(open(PRO, encoding='utf-8'))
r = pro['board']['design_settings']['rules']
r.update({'min_clearance': 0.127, 'min_copper_edge_clearance': 0.3, 'min_hole_clearance': 0.2, 'min_hole_to_hole': 0.25,
          'min_through_hole_diameter': 0.2, 'min_track_width': 0.127, 'min_via_annular_width': 0.1, 'min_via_diameter': 0.45,
          'min_silk_clearance': 0.0, 'min_text_height': 0.7, 'min_resolved_spokes': 1})
ns = pro['net_settings']
default = next(c for c in ns['classes'] if c['name'] == 'Default')
default.update({'clearance': 0.15, 'track_width': 0.2, 'via_diameter': 0.5, 'via_drill': 0.25})


def cls(name, clr, tw, vd, vdrill):
    c = copy.deepcopy(default)
    c.update({'name': name, 'clearance': clr, 'track_width': tw, 'via_diameter': vd, 'via_drill': vdrill, 'priority': 0})
    return c


ns['classes'] = [default, cls('Power', 0.2, 0.6, 0.7, 0.35), cls('Rail3V3', 0.15, 0.35, 0.6, 0.3), cls('RF', 0.3, 0.35, 0.5, 0.25)]
power = ['*OBD_12V', '*OBD_12V_F', '*VIN_PROT', 'V5', 'VSYS', 'VBAT', 'VBAT_MDM', '/Power/BUCK_SW', '/Power/MDM_SW', '/Power/V3_SW', 'USB_VBUS']
ns.pop('netclass_patterns_3v3', None)
rf = ['*MAIN_ANT', '*AUX_ANT', '*GNSS_ANT', '*MAIN_RF', '*AUX_RF', '*GNSS_RF', '*GNSS_DC']
ns['netclass_patterns'] = ([{'netclass': 'Power', 'pattern': p} for p in power] + [{'netclass': 'RF', 'pattern': p} for p in rf]
                           + [{'netclass': 'Rail3V3', 'pattern': p} for p in ('+3V3', '*FAN_PWR')])
json.dump(pro, open(PRO, 'w', encoding='utf-8'), indent=2)
print('rules + %d net classes written' % len(ns['classes']))
