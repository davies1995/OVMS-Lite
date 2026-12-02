import sys, numpy as np
from PIL import Image
from collections import deque
img = np.array(Image.open(sys.argv[1]).convert('L'))
mask = img < 100
H, W = mask.shape
lab = np.zeros(mask.shape, np.int32)
comps = []
n = 0
for y in range(H):
    for x in range(W):
        if mask[y, x] and not lab[y, x]:
            n += 1
            q = deque([(y, x)]); lab[y, x] = n
            pts = []
            while q:
                cy, cx = q.popleft(); pts.append((cy, cx))
                for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                    ny, nx = cy+dy, cx+dx
                    if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; q.append((ny, nx))
            ys = [p[0] for p in pts]; xs = [p[1] for p in pts]
            y0, y1, x0, x1 = min(ys), max(ys), min(xs), max(xs)
            w, h = x1-x0+1, y1-y0+1
            fill = len(pts)/(w*h)
            if w >= 6 and h >= 6 and fill > 0.6 and w < 120 and h < 120:
                comps.append((x0, y0, x1, y1, w, h, round(fill, 2)))
print(len(comps))
for c in sorted(comps, key=lambda c: (c[1], c[0])):
    print('x %4d-%4d y %4d-%4d  w %3d h %3d fill %.2f  cx %.1f cy %.1f' % (c[0], c[2], c[1], c[3], c[4], c[5], c[6], (c[0]+c[2])/2, (c[1]+c[3])/2))
