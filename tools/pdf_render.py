import sys, pymupdf
# usage: render.py pdf page x0 y0 x1 y1 zoom out.png   (page 1-based, clip in PDF points, top-left origin)
pdf, page, x0, y0, x1, y1, zoom, out = sys.argv[1:9]
doc = pymupdf.open(pdf)
p = doc[int(page) - 1]
if x0 == 'full':
    clip = None
    print('page rect', p.rect)
else:
    clip = pymupdf.Rect(float(x0), float(y0), float(x1), float(y1))
p.get_pixmap(matrix=pymupdf.Matrix(float(zoom), float(zoom)), clip=clip).save(out)
print('saved', out)
