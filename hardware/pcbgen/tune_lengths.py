#!/usr/bin/env python3
"""Length matching after routing: adds serpentines (meanders) to the shorter line.

Computes the target difference for the pairs and groups in si_report.py. Replaces one
of the longest straight segments of the short line with a meandered path on the same
layer. Every new segment is checked against other nets' tracks, pads and vias on that
layer (net class clearance + half track width) and the board edge.
If it does not fit, the line is left untouched and reported.

    python3 tune_lengths.py              # edits the board in place
"""
import math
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import si_report  # noqa: E402

MM = pcbnew.FromMM
TOL = 0.4            # margin left below the target (mm)


def seg_point_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    u = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + u * dx - px, ay + u * dy - py)


def seg_seg_d(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2 = cross(c, d, a), cross(c, d, b)
    d3, d4 = cross(a, b, c), cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return 0.0
    return min(seg_point_d(*a, *c, *d), seg_point_d(*b, *c, *d),
               seg_point_d(*c, *a, *b), seg_point_d(*d, *a, *b))


def rect_seg_d(bb, a, b):
    """Shortest distance between an axis-aligned rectangle and a segment."""
    l, t, r, bo = bb
    if (l <= a[0] <= r and t <= a[1] <= bo) or (l <= b[0] <= r and t <= b[1] <= bo):
        return 0.0
    edges = [((l, t), (r, t)), ((r, t), (r, bo)), ((r, bo), (l, bo)), ((l, bo), (l, t))]
    return min(seg_seg_d(a, b, e0, e1) for e0, e1 in edges)


class Obstacles:
    def __init__(self, board):
        self.board = board
        self.tracks, self.pads, self.vias = [], [], []
        for t in board.Tracks():
            if t.GetClass() == 'PCB_VIA':
                p = t.GetPosition()
                self.vias.append((t, p.x, p.y, t.GetWidth() / 2))
            else:
                s, e = t.GetStart(), t.GetEnd()
                self.tracks.append((t, t.GetLayer(), (s.x, s.y), (e.x, e.y), t.GetWidth() / 2))
        for p in board.GetPads():
            bb = p.GetBoundingBox()
            self.pads.append((p, (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())))
        eb = board.GetBoardEdgesBoundingBox()
        m = MM(0.5)
        self.edge = (eb.GetLeft() + m, eb.GetTop() + m, eb.GetRight() - m, eb.GetBottom() - m)

    def clear(self, layer, net, a, b, half_w, gap, skip=()):
        l, t, r, bo = self.edge
        for x, y in (a, b):
            if not (l < x < r and t < y < bo):
                return False
        need = half_w + gap
        box = (min(a[0], b[0]) - need - MM(1), min(a[1], b[1]) - need - MM(1),
               max(a[0], b[0]) + need + MM(1), max(a[1], b[1]) + need + MM(1))
        for tr, ly, s, e, hw in self.tracks:
            if ly != layer or tr.GetNetname() == net or tr in skip:
                continue
            if max(s[0], e[0]) < box[0] or min(s[0], e[0]) > box[2] or \
               max(s[1], e[1]) < box[1] or min(s[1], e[1]) > box[3]:
                continue
            if seg_seg_d(a, b, s, e) < need + hw:
                return False
        for v, x, y, vr in self.vias:
            if v.GetNetname() == net:
                continue
            if box[0] < x < box[2] and box[1] < y < box[3] and seg_point_d(x, y, *a, *b) < need + vr:
                return False
        for p, bb in self.pads:
            if p.GetNetname() == net or not p.IsOnLayer(layer):
                continue
            if bb[2] < box[0] or bb[0] > box[2] or bb[3] < box[1] or bb[1] > box[3]:
                continue
            if rect_seg_d(bb, a, b) < need:
                return False
        return True


def meander_path(a, b, add, width, gap):
    """Meander points that lengthen the straight segment a->b by `add` in total (for both directions)."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = -uy, ux
    spacing = width + gap * 1.6                  # leg-to-leg (centreline) spacing
    margin = MM(0.4)
    usable = L - 2 * margin
    max_bumps = int(usable // (2 * spacing))
    out = []
    for bumps in range(1, max_bumps + 1):
        amp = add / (2 * bumps)
        if amp < MM(0.25) or amp > MM(1.5):
            continue
        for side in (1, -1):
            pts = [a]
            pos = margin
            for _ in range(bumps):
                for k in (0, 1):
                    x = a[0] + ux * pos
                    y = a[1] + uy * pos
                    if k == 0:
                        pts += [(x, y), (x + side * nx * amp, y + side * ny * amp)]
                    else:
                        pts += [(x + side * nx * amp, y + side * ny * amp), (x, y)]
                    pos += spacing
            pts.append(b)
            out.append(pts)
    return out


def tune_net(board, obs, net, add_mm, log, quiet=False):
    tracks = [x for x in obs.tracks if x[0].GetNetname() == net]
    tracks.sort(key=lambda x: -math.hypot(x[3][0] - x[2][0], x[3][1] - x[2][1]))
    gap = MM(0.15)          # largest clearance of all classes: safe side
    add = MM(add_mm)
    for tr, layer, a, b, hw in tracks[:40]:
        if tr.IsLocked():
            continue
        for pts in meander_path(a, b, add, 2 * hw, gap):
            segs = list(zip(pts, pts[1:]))
            if all(obs.clear(layer, net, p, q, hw, gap + MM(0.02), skip=(tr,)) for p, q in segs):
                _remove(board, tr)
                obs.tracks = [x for x in obs.tracks if x[0] is not tr]
                for p, q in segs:
                    if p == q:
                        continue
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(pcbnew.VECTOR2I(int(p[0]), int(p[1])))
                    t.SetEnd(pcbnew.VECTOR2I(int(q[0]), int(q[1])))
                    t.SetWidth(int(2 * hw)); t.SetLayer(layer); t.SetNet(board.FindNet(net))
                    board.Add(t)
                    obs.tracks.append((t, layer, (t.GetStart().x, t.GetStart().y),
                                       (t.GetEnd().x, t.GetEnd().y), hw))
                log.append(f'{net}: +{add_mm:.1f} mm ({board.GetLayerName(layer)})')
                return True
    if not quiet:
        log.append(f'{net}: no room for +{add_mm:.1f} mm')
    return False


def tune(board, rounds=4):
    log = []
    for _ in range(rounds):
        obs = Obstacles(board)
        L = si_report.net_lengths(board)
        work = []
        for _n, p, n, lim in si_report.PAIRS:
            a, b = L.get(p, 0), L.get(n, 0)
            if a and b and abs(a - b) > lim:
                short = p if a < b else n
                work.append((short, abs(a - b) - lim / 2))
        for _n, nets, lim, _longest in si_report.GROUPS:
            vals = {x: si_report.length(L, x) for x in nets if si_report.length(L, x) > 0}
            if not vals:
                continue
            top = max(vals.values())
            for x, v in vals.items():
                if top - v > lim:
                    work.append((x, top - v - lim + 5))
        if not work:
            break
        for net, add in work:
            net = net.split('+')[0]                 # on a line split by a series part, extend the first piece
            remaining = add
            # Large differences are split over several meanders
            chunk = min(remaining, 12.0)
            while remaining > TOL:
                chunk = min(chunk, remaining)
                if tune_net(board, obs, net, chunk, log, quiet=chunk > 1.0):
                    remaining -= chunk
                elif chunk > 1.0:                   # smaller meanders if it did not fit
                    chunk = max(1.0, chunk / 2)
                else:
                    break
    return log


if __name__ == '__main__':
    pcb = si_report.PCB
    b = pcbnew.LoadBoard(pcb)
    for line in tune(b):
        print(line)
    b.Save(pcb)
