#!/usr/bin/env python3
"""Yüksek hızlı hatlar için uzunluk ve çift uyumsuzluğu raporu.

Sınırlar arayüzlerin gerçek hızına göre seçilmiştir. FR-4'te 1 mm iz ≈ 6,5 ps:
  * USB 2.0 Full-Speed (12 Mb/s, kenar ≥ 4 ns): çift farkı ≤ 5 mm (≈ 33 ps)
  * CAN-FD (≤ 5 Mb/s): çift farkı ≤ 10 mm
  * 100BASE-TX hat çiftleri (kenar ≈ 3 ns): çift farkı ≤ 5 mm
  * RMII (50 MHz, kurulum 4 ns): grup içi fark ≤ 30 mm (≈ 0,2 ns), en uzun ≤ 100 mm
  * SDMMC (≤ 50 MHz): grup içi fark ≤ 30 mm, en uzun ≤ 100 mm
Bu değerler, bölüm 6.3'teki ±2 mm genel kuralından gevşektir ama bu kart
üzerindeki gerçek zamanlama paylarının çok altında kalır.

    python3 si_report.py [kart.kicad_pcb]   -> Markdown tablo; ihlal varsa çıkış kodu 1
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'kicad', 'tulpar.kicad_pcb')

PAIRS = [  # (ad, p, n, en fazla fark mm)
    ('USB (FMU tarafı)', 'USB_DP', 'USB_DM', 5),
    ('USB (konnektör)', 'USB_CONN_DP', 'USB_CONN_DM', 5),
    ('CAN1', 'CAN1_H', 'CAN1_L', 10),
    ('CAN2', 'CAN2_H', 'CAN2_L', 10),
    ('ETH TX', 'ETH_TXP', 'ETH_TXN', 5),
    ('ETH RX', 'ETH_RXP', 'ETH_RXN', 5),
    ('ETH hat TX', 'ETH_LINE_TX_P', 'ETH_LINE_TX_N', 5),
    ('ETH hat RX', 'ETH_LINE_RX_P', 'ETH_LINE_RX_N', 5),
]
GROUPS = [  # (ad, ağlar, en fazla fark mm, en uzun mm)
    ('RMII', ['ETH_RMII_REF_CLK', 'ETH_RMII_TXD0', 'ETH_RMII_TXD1', 'ETH_RMII_TX_EN',
              'ETH_RMII_RXD0', 'ETH_RMII_RXD1', 'ETH_RMII_CRS_DV'], 30, 100),
    # SD_CLK konnektör tarafında seri dirençle (R100) SD_CLK_CONN'a geçer: iki parça toplanır
    ('SDMMC', ['SD_CLK+SD_CLK_CONN', 'SD_CMD', 'SD_D0', 'SD_D1', 'SD_D2', 'SD_D3'], 30, 100),
]


def net_lengths(board):
    out = {}
    for t in board.Tracks():
        if t.GetClass() == 'PCB_VIA':
            continue
        out[t.GetNetname()] = out.get(t.GetNetname(), 0.0) + pcbnew.ToMM(t.GetLength())
    return out


def length(L, name):
    """'A+B' biçimindeki adlar seri elemanla bölünmüş tek hattır: uzunluklar toplanır."""
    return sum(L.get(x, 0.0) for x in name.split('+'))


def report(path=PCB):
    board = pcbnew.LoadBoard(path)
    L = net_lengths(board)
    ok = True
    lines = ['| Hat | Uzunluklar (mm) | Fark (mm) | Sınır | Sonuç |', '|---|---|---|---|---|']
    for name, p, n, lim in PAIRS:
        if p not in L and n not in L:
            continue
        a, b = L.get(p, 0.0), L.get(n, 0.0)
        d = abs(a - b)
        good = d <= lim
        ok &= good
        lines.append(f'| {name} | {a:.1f} / {b:.1f} | {d:.1f} | ≤ {lim} | {"✅" if good else "❌"} |')
    for name, nets, lim, longest in GROUPS:
        vals = [length(L, x) for x in nets]
        d = max(vals) - min(vals)
        good = d <= lim and max(vals) <= longest
        ok &= good
        lines.append(f'| {name} ({len(nets)} hat) | {min(vals):.1f} … {max(vals):.1f} | {d:.1f} | '
                     f'≤ {lim}, en uzun ≤ {longest} | {"✅" if good else "❌"} |')
    return ok, '\n'.join(lines)


if __name__ == '__main__':
    ok, text = report(sys.argv[1] if len(sys.argv) > 1 else PCB)
    print(text)
    sys.exit(0 if ok else 1)
