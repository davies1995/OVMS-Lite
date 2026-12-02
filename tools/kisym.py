"""Tiny KiCad s-expression helpers: load symbols from .kicad_sym libraries (flattening `extends`)
and list their pins with connection-point coordinates."""
import os, re, copy

KICAD_SYM_DIR = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
PROJECT_LIBS = {"OVMS_Lite": os.path.join(os.path.dirname(__file__), "..", "OVMS_Lite.kicad_sym")}

_tok = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)', re.S)


class Sym(str):
    """Unquoted atom."""


def parse(text):
    stack, cur = [], []
    pos = 0
    n = len(text)
    while pos < n:
        m = _tok.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("parse error at %d" % pos)
        t = m.group(1)
        pos = m.end()
        if t == "(":
            stack.append(cur); cur = []
        elif t == ")":
            done = cur; cur = stack.pop(); cur.append(done)
        elif t.startswith('"'):
            cur.append(t[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        else:
            cur.append(Sym(t))
    return cur[0] if len(cur) == 1 else cur


def dump(node, indent=0):
    if isinstance(node, list):
        if not node:
            return "()"
        simple = all(not isinstance(x, list) for x in node)
        if simple:
            return "(" + " ".join(dump(x) for x in node) + ")"
        pad = "\t" * (indent + 1)
        return "(" + dump(node[0]) + "".join(
            ("\n" + pad + dump(x, indent + 1)) if isinstance(x, list) else (" " + dump(x))
            for x in node[1:]) + "\n" + "\t" * indent + ")"
    if isinstance(node, Sym):
        return str(node)
    if isinstance(node, (int, float)):
        return ("%.4f" % node).rstrip("0").rstrip(".")
    s = str(node).replace("\\", "\\\\").replace('"', '\\"')
    return '"' + s + '"'


def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def find1(node, key):
    r = find(node, key)
    return r[0] if r else None


_cache = {}


def _lib(libname):
    if libname not in _cache:
        path = PROJECT_LIBS.get(libname) or os.path.join(KICAD_SYM_DIR, libname + ".kicad_sym")
        _cache[libname] = parse(open(path, encoding="utf-8").read())
    return _cache[libname]


def get_symbol(lib_id):
    """Return flattened symbol s-expr renamed to 'lib:name' (as embedded in schematic lib_symbols)."""
    libname, name = lib_id.split(":", 1)
    lib = _lib(libname)
    syms = {s[1]: s for s in find(lib, "symbol")}
    s = copy.deepcopy(syms[name])
    ext = find1(s, "extends")
    if ext:
        parent = copy.deepcopy(syms[ext[1]])
        pname = ext[1]
        # child props override parent props
        child_props = {p[1]: p for p in find(s, "property")}
        out = [Sym("symbol"), name]
        for item in parent[2:]:
            if isinstance(item, list) and item and item[0] == "property" and item[1] in child_props:
                out.append(child_props.pop(item[1]))
            elif isinstance(item, list) and item and item[0] == "symbol":
                sub = copy.deepcopy(item)
                sub[1] = sub[1].replace(pname, name, 1)
                out.append(sub)
            else:
                out.append(item)
        for p in child_props.values():
            out.append(p)
        s = out
    s[1] = lib_id
    # unit sub-symbols keep the bare name prefix (KiCad convention): "name_U_S"
    for sub in find(s, "symbol"):
        if sub[1].startswith(lib_id + "_"):
            sub[1] = name + sub[1][len(lib_id):]
    return s


def pins(lib_id, unit=1):
    """List of dicts: number, name, type, hidden, x, y (symbol coords, y up), angle."""
    s = get_symbol(lib_id)
    out = []
    for sub in find(s, "symbol"):
        m = re.match(r".*_(\d+)_(\d+)$", sub[1])
        u = int(m.group(1)) if m else 0
        style = int(m.group(2)) if m else 1
        if u not in (0, unit) or style not in (0, 1):
            continue
        for p in find(sub, "pin"):
            at = find1(p, "at")
            nm = find1(p, "name")
            num = find1(p, "number")
            hidden = any(isinstance(x, Sym) and x == "hide" for x in p) or bool(find1(p, "hide") and find1(p, "hide")[1:] in ([], [Sym("yes")]))
            out.append(dict(number=num[1], name=nm[1], type=str(p[1]), hidden=hidden,
                            x=float(at[1]), y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0))
    return out


if __name__ == "__main__":
    import sys
    for lid in sys.argv[1:]:
        ps = pins(lid)
        print("==", lid, len(ps), "pins")
        print("  " + "; ".join("%s=%s%s%s" % (p["number"], p["name"], "" if p["type"] in ("passive",) else "/" + p["type"][:3], "(h)" if p["hidden"] else "") for p in sorted(ps, key=lambda p: (len(p["number"]), p["number"]))))
