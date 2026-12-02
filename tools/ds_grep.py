"""Print datasheet paragraphs around keywords (page-tagged) for requirement checks."""
import sys, re, pymupdf
PDF = r'C:\home\claude\SIM7600G(-H)_SIM7600NA(-H)_Hardware_Design_V1.08.pdf'
doc = pymupdf.open(PDF)
keys = sys.argv[1:]
for i, p in enumerate(doc):
    t = re.sub(r'\n(?=[a-z(])', ' ', p.get_text())
    for k in keys:
        for m in re.finditer(re.escape(k), t):
            s = max(0, m.start() - 250); e = min(len(t), m.end() + 450)
            print('--- p%d [%s] ...%s...' % (i + 1, k, t[s:e].replace('\n', ' | ')))
