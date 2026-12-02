"""Shared helpers for building OVMS-Lite.kicad_pcb with KiCad's pcbnew API (run with KiCad's python.exe)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from kisym import parse, find, find1

PROJ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FPDIR = r'C:\Program Files\KiCad\10.0\share\kicad\footprints'


def libpath(lib):
    return os.path.join(PROJ, 'OVMS_Lite.pretty') if lib == 'OVMS_Lite' else os.path.join(FPDIR, lib + '.pretty')


def read_netlist():
    net = parse(open(os.path.join(PROJ, 'OVMS-Lite.net'), encoding='utf-8').read())
    comps = []
    for c in find(find1(net, 'components'), 'comp'):
        fields = {}
        fl = find1(c, 'fields')
        if fl:
            for f in find(fl, 'field'):
                fields[find1(f, 'name')[1]] = f[2] if len(f) > 2 else ''
        props = {find1(p, 'name')[1]: find1(p, 'value')[1] for p in find(c, 'property') if find1(p, 'value')}
        sp = find1(c, 'sheetpath')
        comps.append(dict(ref=find1(c, 'ref')[1], value=find1(c, 'value')[1], fp=find1(c, 'footprint')[1] if find1(c, 'footprint') else '',
                          tstamp=find1(c, 'tstamps')[1], sheet_tstamps=find1(sp, 'tstamps')[1], fields=fields, props=props))
    pads = {}
    for n in find(find1(net, 'nets'), 'net'):
        name = find1(n, 'name')[1]
        for nd in find(n, 'node'):
            pads[(find1(nd, 'ref')[1], find1(nd, 'pin')[1])] = name
    return comps, pads


def mm(v):
    return pcbnew.FromMM(v)
