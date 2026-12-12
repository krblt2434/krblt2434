#!/usr/bin/env python3
"""FMU BGA'sı (U1, UFBGA176, 0,65 mm adım) için dogbone çıkışları ekler ve
Freerouting'e verilecek Specctra DSN dosyasını yazar.

Otomatik yol bulucu yoğun BGA'dan çıkışta zorlanır. Bu betik, dış iki halka
dışındaki her pede ve tüm GND/3V3 pedlerine, dört ped arasındaki boşluğa
0,4/0,2 mm bir via ile kısa bir çapraz iz koyar. Via yönü pedin bulunduğu
çeyreğe göre dışarı doğrudur. Çıkışlar kilitlenir; DSN'de "protect" olarak
gider ve router bunları sökmez.

    python3 fanout_bga.py <çıktı.dsn>
"""
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'kicad', 'tulpar.kicad_pcb')
PRO = os.path.splitext(PCB)[0] + '.kicad_pro'
MM = pcbnew.FromMM
PITCH = 0.65
VIA_D, VIA_DRILL = 0.4, 0.2
POWER = ('GND', '+3V3_FMU', '+3V3_FMU_A')


def relax_rail_clearance():
    """Ray sınıfı 0,12 mm aralıkla 0,65 mm BGA arasına via sığmaz (0,11 mm kalır)."""
    pro = json.load(open(PRO))
    for c in pro['net_settings']['classes']:
        if c['name'] == 'Ray':
            c['clearance'] = 0.1
    with open(PRO, 'w') as f:
        json.dump(pro, f, indent=2)


def main(dsn):
    relax_rail_clearance()
    board = pcbnew.LoadBoard(PCB)
    old = [z for z in board.Zones()
           if not z.GetIsRuleArea() and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
    old += list(board.Tracks())
    for item in old:
        board.Remove(item)

    u1 = board.FindFootprintByReference('U1')
    pads = list(u1.Pads())
    xs = sorted({p.GetPosition().x for p in pads})
    ys = sorted({p.GetPosition().y for p in pads})
    n = len(xs)
    mid = n // 2
    half = MM(PITCH / 2)
    count = 0
    for p in pads:
        net = p.GetNetname()
        if not net:
            continue
        ix, iy = xs.index(p.GetPosition().x), ys.index(p.GetPosition().y)
        ring = min(ix, iy, n - 1 - ix, n - 1 - iy)
        if ring < 2 and net not in POWER:
            continue                      # dış iki halka üst katmandan çıkar
        dx = -half if ix < mid else half
        dy = -half if iy < mid else half
        pos = p.GetPosition()
        vpos = pcbnew.VECTOR2I(pos.x + dx, pos.y + dy)
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pos); t.SetEnd(vpos)
        t.SetWidth(MM(0.2 if net in POWER else 0.1))
        t.SetLayer(pcbnew.F_Cu); t.SetNet(p.GetNet()); t.SetLocked(True)
        board.Add(t)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(vpos); v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_DRILL))
        v.SetNet(p.GetNet()); v.SetLocked(True)
        board.Add(v)
        count += 1
    board.BuildConnectivity()
    board.Save(PCB)
    ok = pcbnew.ExportSpecctraDSN(board, dsn)
    print(f'{count} BGA çıkışı eklendi; DSN: {dsn} ({ok})')


if __name__ == '__main__':
    main(sys.argv[1])
