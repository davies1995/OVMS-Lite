"""Minimal PDF text extractor (stdlib only) for Identity-H fonts with ToUnicode.
Output per page: lines 'x,y<TAB>text' sorted top-to-bottom, left-to-right."""
import re, sys, zlib

data = open(sys.argv[1], 'rb').read()
objs = {}
for m in re.finditer(rb'(\d+) 0 obj(.*?)endobj', data, re.S):
    objs[int(m.group(1))] = m.group(2)

def stream(o):
    body = objs[o]
    m = re.search(rb'stream\r?\n', body)
    if not m:
        return b''
    raw = body[m.end():body.rfind(b'endstream')]
    try:
        return zlib.decompress(raw)
    except Exception:
        return raw

def cmap(o):
    s = stream(o)
    mp = {}
    for blk in re.findall(rb'beginbfchar(.*?)endbfchar', s, re.S):
        for a, b in re.findall(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            mp[int(a, 16)] = bytes.fromhex(b.decode()).decode('utf-16-be', 'replace')
    for blk in re.findall(rb'beginbfrange(.*?)endbfrange', s, re.S):
        for a, b, c in re.findall(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            a, b, c = int(a, 16), int(b, 16), int(c, 16)
            for i in range(a, b + 1):
                mp[i] = chr(c + i - a)
    return mp

def ref(body, key):
    m = re.search(rb'/' + key + rb'\s+(\d+) 0 R', body)
    return int(m.group(1)) if m else None

def resolve_dict(body, key):
    m = re.search(rb'/' + key + rb'\s*(<<.*?>>|\d+ 0 R)', body, re.S)
    if not m:
        return b''
    v = m.group(1)
    if v.endswith(b'R'):
        return objs[int(v.split()[0])]
    return v

pages = [o for o, b in objs.items() if re.search(rb'/Type\s*/Page[^s]', b)]
pages.sort()
want = set(int(p) for p in sys.argv[2].split(',')) if len(sys.argv) > 2 else None
out = []
for pi, po in enumerate(pages, 1):
    if want and pi not in want:
        continue
    pb = objs[po]
    res = resolve_dict(pb, b'Resources')
    fonts = resolve_dict(res, b'Font')
    fmaps = {}
    for name, fo in re.findall(rb'/(\w+)\s+(\d+) 0 R', fonts):
        tu = ref(objs[int(fo)], b'ToUnicode')
        fmaps[name] = cmap(tu) if tu else {}
    cm = re.search(rb'/Contents\s*(\[.*?\]|\d+ 0 R)', pb, re.S).group(1)
    content = b''.join(stream(int(x)) for x in re.findall(rb'(\d+) 0 R', cm))
    items = []
    font = {}
    x = y = 0.0
    for t in re.finditer(rb'/(\w+)\s+[-\d.]+\s+Tf|[-\d.]+ [-\d.]+ [-\d.]+ [-\d.]+ ([-\d.]+) ([-\d.]+) Tm|\[(.*?)\]\s*TJ|<([0-9A-Fa-f]*)>\s*Tj', content, re.S):
        if t.group(1):
            font = fmaps.get(t.group(1), {})
        elif t.group(2):
            x, y = float(t.group(2)), float(t.group(3))
        else:
            hexs = t.group(5) if t.group(5) is not None else b''.join(re.findall(rb'<([0-9A-Fa-f]*)>', t.group(4)))
            h = hexs.decode()
            txt = ''.join(font.get(int(h[i:i + 4], 16), '?') for i in range(0, len(h), 4))
            items.append((round(y), round(x), txt))
    out.append('##### PAGE %d' % pi)
    # Eagle concatenates characters as separate TJ runs at same baseline; merge runs by y then x
    items.sort()
    line = None
    for yy, xx, tx in items:
        out.append('%d,%d\t%s' % (xx, yy, tx))
sys.stdout.buffer.write('\n'.join(out).encode('utf-8'))
