"""KiCad 7 symbol library reading and S-expression helpers."""
import re
import uuid as _uuid

KICAD_SYM_DIR = '/usr/share/kicad/symbols'

_NS = _uuid.UUID('6c1b7f0e-3d5a-4a8e-9f8a-2b7d1e0c9a11')


def uid(*parts):
    """Deterministic UUID: the same input always gives the same UUID (clean git diffs)."""
    return str(_uuid.uuid5(_NS, '/'.join(str(p) for p in parts)))


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


def fmt(v):
    v = round(float(v), 4)
    if v == int(v):
        return str(int(v))
    return ('%.4f' % v).rstrip('0').rstrip('.')


def _block_at(text, i):
    """If text[i] is '(', returns the matching parenthesised block (skipping strings)."""
    d = 0
    j = i
    in_str = False
    while j < len(text):
        c = text[j]
        if in_str:
            if c == '\\':
                j += 2
                continue
            if c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                return text[i:j + 1]
        j += 1
    raise ValueError('unbalanced parenthesis')


_lib_cache = {}


def _lib_text(lib):
    if lib not in _lib_cache:
        _lib_cache[lib] = open(f'{KICAD_SYM_DIR}/{lib}.kicad_sym', encoding='utf-8').read()
    return _lib_cache[lib]


def extract_symbol(text, name):
    m = re.search(r'\n  \(symbol ' + re.escape(q(name)) + r'[\s)]', text)
    if not m:
        raise KeyError(name)
    return _block_at(text, m.start() + 3)


def _props(block):
    """Returns the top-level property blocks as {name: block}."""
    out = {}
    for m in re.finditer(r'\(property "([^"]*)"', block):
        out[m.group(1)] = _block_at(block, m.start())
    return out


def flatten(lib, name, text=None):
    """Merges a symbol that uses `extends` with its parent into a standalone block.
    The returned block uses `name` as the symbol name (no library prefix)."""
    text = text if text is not None else _lib_text(lib)
    blk = extract_symbol(text, name)
    m = re.search(r'\(extends "([^"]+)"\)', blk)
    if not m:
        return blk
    parent = m.group(1)
    pblk = flatten(lib, parent, text)
    # rename the sub-symbols
    pblk = pblk.replace(f'(symbol {q(parent)}', f'(symbol {q(name)}', 1)
    pblk = pblk.replace(f'(symbol "{parent}_', f'(symbol "{name}_')
    # property values of the derived symbol override the parent's
    dprops = _props(blk)
    pprops = _props(pblk)
    for k, v in dprops.items():
        if k in pprops:
            pblk = pblk.replace(pprops[k], v, 1)
    return pblk


PIN_RE = re.compile(
    r'\(pin (\w+) (\w+) \(at ([-\d.]+) ([-\d.]+) (\d+)\)(.*?)\(name "((?:[^"\\]|\\.)*)".*?\(number "([^"]*)"',
    re.S)


def parse_pins(block):
    pins = []
    for m in PIN_RE.finditer(block):
        etype, _style, x, y, ang, mid, name, num = m.groups()
        pins.append(dict(type=etype, x=float(x), y=float(y), angle=int(ang),
                         hidden=' hide' in mid, name=name, number=num))
    return pins


def prop_value(block, prop):
    m = re.search(r'\(property ' + re.escape(q(prop)) + r' "((?:[^"\\]|\\.)*)"', block)
    return m.group(1) if m else ''


def library_symbol(lib_id, custom_text=None):
    """Returns the block to embed in the schematic and its pins for 'Lib:Name'."""
    lib, name = lib_id.split(':', 1)
    if custom_text is not None and lib == 'tulpar':
        blk = flatten(lib, name, custom_text)
    else:
        blk = flatten(lib, name)
    pins = parse_pins(blk)
    emb = blk.replace(f'(symbol {q(name)}', f'(symbol {q(lib_id)}', 1)
    return emb, pins, blk
