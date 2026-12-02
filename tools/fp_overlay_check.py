import re, sys
from PIL import Image, ImageDraw
txt = open(r'C:\home\claude\OVMS-Lite\OVMS_Lite.pretty\SIM7600G-H.kicad_mod').read()
im = Image.open(sys.argv[1]).convert('RGB')
im = im.resize((im.width * 2, im.height * 2))
d = ImageDraw.Draw(im)
S = 15.04 * 2; CX = 318 * 2; CY = 425.5 * 2
label = {'1','20','81','21','40','41','60','61','80','84','83','85','82','86','87','88','95','96','103','104','111','112','119','120','135'}
for n, x, y, w, h in re.findall(r'\(pad "(\d+)" smd \w+ \(at ([-\d.]+) ([-\d.]+)\) \(size ([\d.]+) ([\d.]+)\)', txt):
    x, y, w, h = map(float, (x, y, w, h))
    X, Y, W, H = -y, x, h, w   # rotate 90 deg CW into Fig 4 orientation
    px, py = CX + X * S, CY + Y * S
    d.rectangle([px - W*S/2, py - H*S/2, px + W*S/2, py + H*S/2], outline=(255, 0, 0), width=2)
    if n in label:
        d.text((px - 8, py - 6), n, fill=(0, 0, 255))
kx, ky = -12.6, -9.5
X, Y = -ky, kx
d.rectangle([CX + (X-1.2)*S, CY + (Y-1.2)*S, CX + (X+1.2)*S, CY + (Y+1.2)*S], outline=(0, 160, 0), width=3)
im.save(sys.argv[2])
w, h = im.size
im.crop((0, int(h*0.15), w//2 + 60, int(h*0.55))).save(sys.argv[2].replace('.png', '_tl.png'))
im.crop((w//2 - 60, int(h*0.15), w, int(h*0.55))).save(sys.argv[2].replace('.png', '_tr.png'))
im.crop((0, int(h*0.5), w//2 + 60, int(h*0.9))).save(sys.argv[2].replace('.png', '_bl.png'))
