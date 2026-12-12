#!/usr/bin/env python3
"""hwdef.dat dosyasından docs/04-pin-haritasi.md tablosunu üretir."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = []
for line in open(os.path.join(ROOT, 'firmware/ardupilot/TulparH7/hwdef.dat')):
    line = line.split('#')[0].strip()
    m = re.match(r'^(P[A-K]\d+)\s+(\S+)\s+(\S+)(.*)$', line)
    if m:
        rows.append((m.group(1), m.group(2), m.group(3), m.group(4).strip()))
rows.sort(key=lambda r: (r[0][1], int(r[0][2:])))
out = ['# 4. STM32H753 Pin Haritası', '',
       'Bu tablo `firmware/ardupilot/TulparH7/hwdef.dat` dosyasından otomatik üretilir (`tools/gen_pinmap.py`). Elle düzenlemeyin.', '',
       f'Toplam atanmış pin: **{len(rows)}**', '',
       '| Pin | Sinyal | Çevre birimi / tip | Ek |', '|---|---|---|---|']
out += [f'| {a} | `{b}` | {c} | {d} |' for a, b, c, d in rows]
open(os.path.join(ROOT, 'docs/04-pin-haritasi.md'), 'w').write('\n'.join(out) + '\n')
print(f'{len(rows)} pin yazıldı')
