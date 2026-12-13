#!/usr/bin/env python3
"""Adds dogbone fanouts for the FMU BGA (U1, UFBGA176, 0.65 mm pitch) and
writes the Specctra DSN file for Freerouting.

The autorouter struggles to escape a dense BGA. For every pad except the outer
ring, and for all GND/3V3 pads, this script places a short diagonal track to a
0.3/0.15 mm via in the gap between four pads. The via points outward according
to the pad's quadrant. Fanouts are locked; they go into the DSN as "protect"
and the router does not rip them up.

    python3 fanout_bga.py <output.dsn>
"""
import json
import os
import sys

import pcbnew

# KiCad 7 Python: if the wrapper of an item removed from the board is garbage collected,
# the SWIG type table is corrupted (later Tracks()/Zones() calls return SwigPyObject).
# Keeping references to removed items prevents this.
_REMOVED = []


def _remove(board, item):
    board.Remove(item)
    _REMOVED.append(item)

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'kicad', 'tulpar.kicad_pcb')
PRO = os.path.splitext(PCB)[0] + '.kicad_pro'
MM = pcbnew.FromMM
PITCH = 0.65
VIA_D, VIA_DRILL = 0.3, 0.15     # lets a 0.1 mm track pass between via pairs at 0.65 mm pitch
RING_MIN = int(os.environ.get('TULPAR_FANOUT_RING', '1'))   # rings from this one inward escape through vias
POWER = ('GND', '+3V3_FMU', '+3V3_FMU_A')


def relax_rail_clearance():
    """A Rail-class via with 0.12 mm clearance does not fit between 0.65 mm BGA pads (0.11 mm left)."""
    pro = json.load(open(PRO))
    for c in pro['net_settings']['classes']:
        if c['name'] == 'Rail':
            c['clearance'] = 0.1
    with open(PRO, 'w') as f:
        json.dump(pro, f, indent=2)


def fanout_gnd(board, net='GND', via_d=0.45, via_drill=0.2, gap=0.15):
    """Places a GND via with a short track next to every GND SMD pad (except U1).

    Saves the router from having to reach the inner GND plane. Candidate positions are
    searched in 8 directions from the pad edge, on two rings; the first one with enough
    clearance to other nets' pads, vias, the board edge and keepouts is chosen."""
    gnd = board.FindNet(net)
    r = MM(via_d / 2)
    g = MM(gap)
    edge = board.GetBoardEdgesBoundingBox()
    margin = MM(0.6)
    others = []                                   # (bbox, net)
    for p in board.GetPads():
        others.append((p.GetBoundingBox(), p.GetNetname(), p))
    vias = [(t.GetPosition().x, t.GetPosition().y, t.GetWidth() // 2)
            for t in board.Tracks() if t.GetClass() == 'PCB_VIA']
    keep = [z.Outline() for fp in board.GetFootprints() for z in fp.Zones()
            if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    keep += [z.Outline() for z in board.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]

    def rect_d(px, py, bb):
        dx = max(bb.GetLeft() - px, 0, px - bb.GetRight())
        dy = max(bb.GetTop() - py, 0, py - bb.GetBottom())
        return (dx * dx + dy * dy) ** 0.5

    def ok_point(x, y, own):
        if not (edge.GetLeft() + margin < x < edge.GetRight() - margin and
                edge.GetTop() + margin < y < edge.GetBottom() - margin):
            return False
        for bb, n, p in others:
            if p is own:
                continue
            need = r + g + (0 if n == net else MM(0.05))
            if rect_d(x, y, bb) < need:
                return False
        for vx, vy, vr in vias:
            if (vx - x) ** 2 + (vy - y) ** 2 < (vr + r + MM(0.2)) ** 2:
                return False
        pts = [pcbnew.VECTOR2I(x + dx, y + dy) for dx, dy in
               ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r))]
        return not any(k.Contains(q) for k in keep for q in pts)

    def ok_segment(a, b, own, half_w):
        steps = max(2, int(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 / MM(0.05)))
        for i in range(steps + 1):
            x = a[0] + (b[0] - a[0]) * i / steps
            y = a[1] + (b[1] - a[1]) * i / steps
            for bb, n, p in others:
                if p is own or n == net:
                    continue
                if rect_d(x, y, bb) < half_w + g:
                    return False
        return True

    dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (0.7071, 0.7071), (-0.7071, 0.7071),
            (0.7071, -0.7071), (-0.7071, -0.7071)]
    placed = failed = 0
    for fp in board.GetFootprints():
        if fp.GetReference() == 'U1':
            continue
        for p in fp.Pads():
            if p.GetNetname() != net or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            layer = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            bb = p.GetBoundingBox()
            cx, cy = p.GetPosition().x, p.GetPosition().y
            hw, hh = bb.GetWidth() // 2, bb.GetHeight() // 2
            w = min(MM(0.3), max(MM(0.15), min(hw, hh)))
            done = False
            for extra in (MM(0.0), MM(0.25), MM(0.5)):
                for dx, dy in dirs:
                    reach = abs(dx) * hw + abs(dy) * hh + r + g + extra
                    x, y = int(cx + dx * reach), int(cy + dy * reach)
                    if ok_point(x, y, p) and ok_segment((cx, cy), (x, y), p, w // 2):
                        t = pcbnew.PCB_TRACK(board)
                        t.SetStart(pcbnew.VECTOR2I(cx, cy)); t.SetEnd(pcbnew.VECTOR2I(x, y))
                        t.SetWidth(w); t.SetLayer(layer); t.SetNet(gnd); t.SetLocked(True)
                        board.Add(t)
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(pcbnew.VECTOR2I(x, y)); v.SetWidth(MM(via_d))
                        v.SetDrill(MM(via_drill)); v.SetNet(gnd); v.SetLocked(True)
                        board.Add(v)
                        vias.append((x, y, r))
                        placed += 1; done = True
                        break
                if done:
                    break
            if not done:
                failed += 1
    return placed, failed


def main(dsn):
    relax_rail_clearance()
    board = pcbnew.LoadBoard(PCB)
    old = [z for z in board.Zones()
           if not z.GetIsRuleArea() and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
    old += list(board.Tracks())
    for item in old:
        _remove(board, item)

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
        if ring < RING_MIN and net not in POWER:
            continue                      # outer rings escape on the top layer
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
    placed, failed = fanout_gnd(board)
    print(f'{placed} GND pad vias added (no room at {failed} pads)')
    board.BuildConnectivity()
    board.Save(PCB)
    ok = pcbnew.ExportSpecctraDSN(board, dsn)
    print(f'{count} BGA fanouts added; DSN: {dsn} ({ok})')


if __name__ == '__main__':
    main(sys.argv[1])
