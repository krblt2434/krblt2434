#!/usr/bin/env python3
"""Length and pair mismatch report for high-speed lines.

Limits are chosen for the real speed of each interface. On FR-4, 1 mm of track ≈ 6.5 ps:
  * USB 2.0 Full-Speed (12 Mb/s, edge ≥ 4 ns): pair skew ≤ 5 mm (≈ 33 ps)
  * CAN-FD (≤ 5 Mb/s): pair skew ≤ 10 mm
  * 100BASE-TX line pairs (edge ≈ 3 ns): pair skew ≤ 5 mm
  * RMII (50 MHz, 4 ns setup): in-group difference ≤ 30 mm (≈ 0.2 ns), longest ≤ 100 mm
  * SDMMC (≤ 50 MHz): in-group difference ≤ 30 mm, longest ≤ 100 mm
These are looser than the general ±2 mm rule in section 6.3, but stay far below
the real timing margins on this board.

    python3 si_report.py [board.kicad_pcb]   -> Markdown table; exit code 1 on any violation
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'kicad', 'tulpar.kicad_pcb')

PAIRS = [  # (name, p, n, max difference mm)
    ('USB (FMU side)', 'USB_DP', 'USB_DM', 5),
    ('USB (connector)', 'USB_CONN_DP', 'USB_CONN_DM', 5),
    ('CAN1', 'CAN1_H', 'CAN1_L', 10),
    ('CAN2', 'CAN2_H', 'CAN2_L', 10),
    ('ETH TX', 'ETH_TXP', 'ETH_TXN', 5),
    ('ETH RX', 'ETH_RXP', 'ETH_RXN', 5),
    ('ETH line TX', 'ETH_LINE_TX_P', 'ETH_LINE_TX_N', 5),
    ('ETH line RX', 'ETH_LINE_RX_P', 'ETH_LINE_RX_N', 5),
]
GROUPS = [  # (name, nets, max difference mm, longest mm)
    ('RMII', ['ETH_RMII_REF_CLK', 'ETH_RMII_TXD0', 'ETH_RMII_TXD1', 'ETH_RMII_TX_EN',
              'ETH_RMII_RXD0', 'ETH_RMII_RXD1', 'ETH_RMII_CRS_DV'], 30, 100),
    # SD_CLK becomes SD_CLK_CONN through a series resistor (R100) on the connector side: both pieces are summed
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
    """Names of the form 'A+B' are one line split by a series part: lengths are summed."""
    return sum(L.get(x, 0.0) for x in name.split('+'))


def report(path=PCB):
    board = pcbnew.LoadBoard(path)
    L = net_lengths(board)
    ok = True
    lines = ['| Line | Lengths (mm) | Difference (mm) | Limit | Result |', '|---|---|---|---|---|']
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
        lines.append(f'| {name} ({len(nets)} lines) | {min(vals):.1f} … {max(vals):.1f} | {d:.1f} | '
                     f'≤ {lim}, longest ≤ {longest} | {"✅" if good else "❌"} |')
    return ok, '\n'.join(lines)


if __name__ == '__main__':
    ok, text = report(sys.argv[1] if len(sys.argv) > 1 else PCB)
    print(text)
    sys.exit(0 if ok else 1)
