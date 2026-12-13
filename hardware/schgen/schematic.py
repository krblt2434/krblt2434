"""Label-based KiCad 7 schematic writer.

Each part is placed on its sheet; a short wire is drawn outward from every
pin and a net label is put at its end. Unconnected pins get a no-connect
flag. Nets that appear on more than one sheet become global labels.
"""
import math
from sexpr import q, fmt, uid, library_symbol

GRID = 2.54
STUB = 2.54
FONT = '(effects (font (size 1.27 1.27)))'
FONT_HIDE = '(effects (font (size 1.27 1.27)) hide)'
NC = None  # pin left unconnected


def snap(v):
    return round(v / GRID) * GRID


class Part:
    def __init__(self, ref, lib_id, value, conn, footprint=None, fields=None, dnp=False):
        self.ref, self.lib_id, self.value = ref, lib_id, value
        self.conn = conn          # {pin name | '#number': net | NC}
        self.footprint = footprint
        self.fields = fields or {}
        self.dnp = dnp


class Sheet:
    def __init__(self, key, title, paper='A2'):
        self.key, self.title, self.paper = key, title, paper
        self.parts = []
        self.notes = []

    def add(self, *a, **kw):
        p = Part(*a, **kw)
        self.parts.append(p)
        return p

    def note(self, text):
        self.notes.append(text)


class Design:
    PAPER = {'A4': (297, 210), 'A3': (420, 297), 'A2': (594, 420), 'A1': (841, 594), 'A0': (1189, 841)}

    def __init__(self, project, title, custom_lib_text):
        self.project, self.title = project, title
        self.custom = custom_lib_text
        self.sheets = []
        self.root_uuid = uid(project, 'root')
        self._symcache = {}
        self.pin_report = []   # (sheet, ref, pin no, pin name, net)
        self.nc_pins = set()   # (ref, pin no)
        self.power_flags = []  # nets marked with PWR_FLAG

    def sheet(self, *a, **kw):
        s = Sheet(*a, **kw)
        self.sheets.append(s)
        return s

    def sym(self, lib_id):
        if lib_id not in self._symcache:
            self._symcache[lib_id] = library_symbol(lib_id, self.custom)
        return self._symcache[lib_id]

    # ------------------------------------------------------------------
    def _resolve(self, part):
        """Resolves the net of every pin; missing/extra mappings are errors."""
        _emb, pins, blk = self.sym(part.lib_id)
        used = set()
        out = []
        for p in pins:
            key_num = '#' + p['number']
            if key_num in part.conn:
                net = part.conn[key_num]
                used.add(key_num)
            elif p['name'] in part.conn:
                net = part.conn[p['name']]
                used.add(p['name'])
            elif p['type'] == 'no_connect':
                net = NC
            else:
                raise ValueError(f'{part.ref} ({part.lib_id}): pin {p["number"]} "{p["name"]}" has no connection')
            out.append((p, net))
        extra = set(part.conn) - used
        if extra:
            raise ValueError(f'{part.ref}: pin keys not in the symbol: {sorted(extra)}')
        return out, blk

    @staticmethod
    def _bbox(pins):
        xs = [p['x'] for p in pins] or [0]
        ys = [p['y'] for p in pins] or [0]
        return min(xs), max(xs), min(ys), max(ys)

    def build(self, outdir):
        import os
        os.makedirs(outdir, exist_ok=True)
        # which net is on which sheets?
        net_sheets = {}
        resolved = {}
        for s in self.sheets:
            for p in s.parts:
                r, blk = self._resolve(p)
                resolved[(s.key, p.ref)] = (r, blk)
                for _pin, net in r:
                    if net is not None:
                        net_sheets.setdefault(net, set()).add(s.key)
        self.global_nets = {n for n, ss in net_sheets.items() if len(ss) > 1}
        for page, s in enumerate(self.sheets, start=2):
            text = self._sheet_text(s, resolved, page)
            open(os.path.join(outdir, f'{s.key}.kicad_sch'), 'w', encoding='utf-8').write(text)
        open(os.path.join(outdir, f'{self.project}.kicad_sch'), 'w', encoding='utf-8').write(self._root_text())

    # ------------------------------------------------------------------
    def _sheet_text(self, s, resolved, page):
        sheet_uuid = uid(self.project, 'sheet', s.key)
        path = f'/{self.root_uuid}/{sheet_uuid}'
        W, H = self.PAPER[s.paper]
        items = []
        lib_ids = []
        x0, y0 = 20.32, 30.48
        cx, cy, row_h = x0, y0, 0
        maxw = W - 25
        for p in s.parts:
            r, blk = resolved[(s.key, p.ref)]
            if p.lib_id not in lib_ids:
                lib_ids.append(p.lib_id)
            pins = [pp for pp, _ in r]
            xmin, xmax, ymin, ymax = self._bbox(pins)
            # label spacing: from the longest net name
            longest = max([len(n) for _, n in r if n] + [4])
            margin = snap(longest * 1.1 + 8)
            w = (xmax - xmin) + 2 * margin
            h = (ymax - ymin) + 2 * 12.7
            if cx + w > maxw and cx > x0:
                cx, cy, row_h = x0, cy + row_h, 0
            X = snap(cx + margin - xmin)
            Y = snap(cy + 12.7 + ymax)
            items.append(self._symbol_inst(p, X, Y, r, blk, path))
            for pin, net in r:
                px, py = X + pin['x'], Y - pin['y']
                a = math.radians((pin['angle'] + 180) % 360)
                dx, dy = round(math.cos(a)), -round(math.sin(a))
                self.pin_report.append((s.key, p.ref, pin['number'], pin['name'], net))
                if net is None:
                    self.nc_pins.add((p.ref, pin['number']))
                    items.append(f'  (no_connect (at {fmt(px)} {fmt(py)}) (uuid {uid(path, p.ref, pin["number"], "nc")}))')
                    continue
                ex, ey = px + dx * STUB, py + dy * STUB
                items.append(f'  (wire (pts (xy {fmt(px)} {fmt(py)}) (xy {fmt(ex)} {fmt(ey)}))'
                             f' (stroke (width 0) (type default)) (uuid {uid(path, p.ref, pin["number"], "w")}))')
                items.append(self._label(net, ex, ey, dx, dy, uid(path, p.ref, pin['number'], 'l')))
            cx += w
            row_h = max(row_h, h)
        # notes
        ny = H - 15 - 5 * len(s.notes)
        for i, t in enumerate(s.notes):
            items.append(f'  (text {q(t)} (at 20.32 {fmt(ny + 5 * i)} 0) {FONT[:-1]} (justify left bottom)) (uuid {uid(path, "note", i)}))')
        lib = '\n'.join(self.sym(l)[0] for l in lib_ids)
        if cy + row_h > H - 20:
            raise ValueError(f'{s.key}: sheet ({s.paper}) overflowed, choose a larger paper size')
        return (f'(kicad_sch (version 20230121) (generator eeschema)\n'
                f'  (uuid {sheet_uuid})\n  (paper {q(s.paper)})\n'
                f'  (title_block (title {q(self.title + " — " + s.title)}) (date "2026-12-12") (rev "A")'
                f' (company "KARABULUT") (comment 1 "Generated by hardware/schgen/gen.py - do not edit by hand"))\n'
                f'  (lib_symbols\n{lib}\n  )\n' + '\n'.join(items) + '\n)\n')

    def _label(self, net, x, y, dx, dy, u):
        # text extends outward from the wire
        if dx == 1:
            ang, just = 0, 'left'
        elif dx == -1:
            ang, just = 180, 'right'
        elif dy == -1:
            ang, just = 90, 'left'
        else:
            ang, just = 270, 'right'
        if net in self.global_nets:
            return (f'  (global_label {q(net)} (shape passive) (at {fmt(x)} {fmt(y)} {ang}) (fields_autoplaced)'
                    f' (effects (font (size 1.27 1.27)) (justify {just})) (uuid {u})'
                    f' (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {fmt(x)} {fmt(y)} 0) {FONT_HIDE}))')
        return (f'  (label {q(net)} (at {fmt(x)} {fmt(y)} {ang}) (fields_autoplaced)'
                f' (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {u}))')

    def _symbol_inst(self, p, X, Y, r, blk, path):
        from sexpr import prop_value
        fp = p.footprint if p.footprint is not None else prop_value(blk, 'Footprint')
        ds = prop_value(blk, 'Datasheet')
        is_power = p.ref.startswith('#')
        u = uid(path, p.ref)
        xmin, xmax, ymin, ymax = self._bbox([pp for pp, _ in r])
        if xmax - xmin <= 5.08:
            # narrow (vertical) part: texts right of the symbol, clear of labels
            ref_at = f'{fmt(X + xmax + 2.54)} {fmt(Y - 1.27)} 0'
            val_at = f'{fmt(X + xmax + 2.54)} {fmt(Y + 1.27)} 0'
            font = '(effects (font (size 1.27 1.27)) (justify left))'
        else:
            ref_at = f'{fmt(X)} {fmt(Y - ymax - 3.81)} 0'
            val_at = f'{fmt(X)} {fmt(Y - ymin + 3.81)} 0'
            font = FONT
            if any(pp['angle'] == 90 for pp, _ in r):
                # with bottom pins the value goes to the lower right (clear of GND labels)
                val_at = f'{fmt(X + xmax + 1.27)} {fmt(Y - ymin + 1.27)} 0'
                L_val_font = '(effects (font (size 1.27 1.27)) (justify left))'
                font_val = L_val_font
        font_val = locals().get('font_val', font)
        L = [f'  (symbol (lib_id {q(p.lib_id)}) (at {fmt(X)} {fmt(Y)} 0) (unit 1)',
             f'    (in_bom {"no" if is_power else "yes"}) (on_board {"no" if is_power else "yes"})'
             f' (dnp {"yes" if p.dnp else "no"})',
             f'    (uuid {u})',
             f'    (property "Reference" {q(p.ref)} (at {ref_at})'
             f' {FONT_HIDE if is_power else font})',
             f'    (property "Value" {q(p.value)} (at {val_at}) {font_val})',
             f'    (property "Footprint" {q(fp)} (at {fmt(X)} {fmt(Y)} 0) {FONT_HIDE})',
             f'    (property "Datasheet" {q(ds)} (at {fmt(X)} {fmt(Y)} 0) {FONT_HIDE})']
        for k, v in p.fields.items():
            L.append(f'    (property {q(k)} {q(v)} (at {fmt(X)} {fmt(Y)} 0) {FONT_HIDE})')
        for pin, _ in r:
            L.append(f'    (pin {q(pin["number"])} (uuid {uid(u, "pin", pin["number"])}))')
        L.append(f'    (instances (project {q(self.project)} (path {q(path)} (reference {q(p.ref)}) (unit 1))))')
        L.append('  )')
        return '\n'.join(L)

    def _root_text(self):
        items = []
        x, y = 25.4, 38.1
        for page, s in enumerate(self.sheets, start=2):
            su = uid(self.project, 'sheet', s.key)
            items.append(
                f'  (sheet (at {fmt(x)} {fmt(y)}) (size 50.8 20.32) (fields_autoplaced)\n'
                f'    (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000))\n'
                f'    (uuid {su})\n'
                f'    (property "Sheetname" {q(s.title)} (at {fmt(x)} {fmt(y - 0.7116)} 0)'
                f' (effects (font (size 1.27 1.27)) (justify left bottom)))\n'
                f'    (property "Sheetfile" {q(s.key + ".kicad_sch")} (at {fmt(x)} {fmt(y + 20.9046)} 0)'
                f' (effects (font (size 1.27 1.27)) (justify left top)))\n'
                f'    (instances (project {q(self.project)} (path "/{self.root_uuid}" (page "{page}"))))\n'
                f'  )')
            x += 63.5
            if x > 330:
                x, y = 25.4, y + 38.1
        return (f'(kicad_sch (version 20230121) (generator eeschema)\n'
                f'  (uuid {self.root_uuid})\n  (paper "A3")\n'
                f'  (title_block (title {q(self.title)}) (date "2026-12-12") (rev "A") (company "KARABULUT")'
                f' (comment 1 "Generated by hardware/schgen/gen.py - do not edit by hand"))\n'
                f'  (lib_symbols)\n' + '\n'.join(items) +
                f'\n  (sheet_instances (path "/" (page "1")))\n)\n')
