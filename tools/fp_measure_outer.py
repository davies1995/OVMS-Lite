import sys, numpy as np
from PIL import Image
img = np.array(Image.open(sys.argv[1]).convert('L'))
d = img < 100
CX, CY, S = 318.0, 425.5, 15.04

def runs(v):
    out, start = [], None
    for i, b in enumerate(v):
        if b and start is None: start = i
        if not b and start is not None: out.append((start, i - 1)); start = None
    if start is not None: out.append((start, len(v) - 1))
    return out

# find band extents: profile perpendicular at a few sample lines
print('vertical runs at x=300 (top/bottom bands):', [r for r in runs(d[:, 300]) if r[1]-r[0] > 5])
print('horizontal runs at y=420 (left/right bands):', [r for r in runs(d[420, :]) if r[1]-r[0] > 5])

def scan(axis, pos):
    v = d[pos, :] if axis == 'row' else d[:, pos]
    rs = [r for r in runs(v) if 4 <= r[1]-r[0] <= 14]
    c0 = CX if axis == 'row' else CY
    return [round(((a+b)/2 - c0)/S, 2) for a, b in rs], [b-a+1 for a, b in rs]

for name, axis, pos in [('top', 'row', int(sys.argv[2])), ('bottom', 'row', int(sys.argv[3])),
                        ('left', 'col', int(sys.argv[4])), ('right', 'col', int(sys.argv[5]))]:
    c, w = scan(axis, pos)
    print(name, len(c), 'centres mm:', c)
    print('   widths px:', w)
