#!/usr/bin/env python3
"""Applies the Freerouting session (.ses) to the board, adds the outer-layer GND
pours, fills the zones and writes the DRC report.

KiCad 7's pcbnew.ImportSpecctraSES() only works with an open PCB editor frame,
so the SES file is parsed directly here.

    python3 finish_pcb.py tulpar.ses
    python3 finish_pcb.py -          # final steps on the existing tracks, without reading a SES
"""
import os
import re
import sys

import pcbnew

# KiCad 7 Python: if the wrapper of an item removed from the board is garbage collected,
# the SWIG type table gets corrupted (later Tracks()/Zones() calls return SwigPyObject).
# Keeping references to removed items prevents this.
_REMOVED = []


def _remove(board, item):
    board.Remove(item)
    _REMOVED.append(item)

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'kicad', 'tulpar.kicad_pcb')
REPORT = os.path.join(HERE, '..', 'kicad', 'drc_report.txt')


def tokenize(text):
    return re.findall(r'"[^"]*"|\(|\)|[^\s()]+', text)


def parse(tokens):
    stack, cur = [], []
    for t in tokens:
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t.strip('"'))
    return cur[0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def import_ses(board, path):
    ses = parse(tokenize(open(path).read()))
    routes = find(ses, 'routes')[0]
    res = find(routes, 'resolution')[0]          # (resolution um 10)
    assert res[1] == 'um', res
    scale = 1000 / float(res[2])                 # SES unit -> nm

    def pt(x, y):                                # DSN y axis is inverted
        return pcbnew.VECTOR2I(int(round(float(x) * scale)), int(round(-float(y) * scale)))

    layer_id = {board.GetLayerName(l): l for l in board.GetEnabledLayers().CuStack()}
    stats = {'tracks': 0, 'vias': 0}
    # Locked items (e.g. BGA escapes) stay on the board; their copies in the SES are skipped.
    fixed_vias = {(t.GetPosition().x, t.GetPosition().y) for t in board.Tracks()
                  if t.GetClass() == 'PCB_VIA'}
    fixed_segs = set()
    for t in board.Tracks():
        if t.GetClass() != 'PCB_VIA':
            a, b = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
            fixed_segs |= {(t.GetLayer(), a, b), (t.GetLayer(), b, a)}
    for net in find(find(routes, 'network_out')[0], 'net'):
        ni = board.FindNet(net[1])
        if ni is None:
            sys.exit(f'SES net not on the board: {net[1]}')
        for w in find(net, 'wire'):
            p = find(w, 'path')[0]
            layer, width = layer_id[p[1]], int(round(float(p[2]) * scale))
            xy = p[3:]
            pts = [pt(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]
            for a, b in zip(pts, pts[1:]):
                if (layer, (a.x, a.y), (b.x, b.y)) in fixed_segs:
                    continue
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(a); t.SetEnd(b); t.SetWidth(width)
                t.SetLayer(layer); t.SetNet(ni)
                board.Add(t); stats['tracks'] += 1
        for v in find(net, 'via'):
            m = re.match(r'Via\[0-\d+\]_(\d+):(\d+)_um', v[1])
            pos = pt(v[2], v[3])
            if (pos.x, pos.y) in fixed_vias:
                continue
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pos)
            via.SetWidth(int(m.group(1)) * 1000)
            via.SetDrill(int(m.group(2)) * 1000)
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetNet(ni)
            board.Add(via); stats['vias'] += 1
    return stats


def outer_gnd(board):
    bb = board.GetBoardEdgesBoundingBox()
    gnd = board.FindNet('GND')
    for lid in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(lid); z.SetNet(gnd)
        z.SetLocalClearance(pcbnew.FromMM(0.2))
        z.SetMinThickness(pcbnew.FromMM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.2))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.25))
        z.SetAssignedPriority(0)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)   # leave no isolated copper islands
        ol = z.Outline(); ol.NewOutline()
        m = pcbnew.FromMM(0.3)
        for x, y in ((bb.GetLeft() + m, bb.GetTop() + m), (bb.GetRight() - m, bb.GetTop() + m),
                     (bb.GetRight() - m, bb.GetBottom() - m), (bb.GetLeft() + m, bb.GetBottom() - m)):
            ol.Append(x, y)
        board.Add(z)


def stitch_gnd(board, pitch_mm=2.0, via_d=0.6, via_drill=0.3):
    """Stitches the outer GND pours to the inner GND planes with vias.

    Pass 1: vias on a regular grid at points inside both the F.Cu and B.Cu fills,
       away from inner signal tracks, vias, holes and keepouts.
    Pass 2: fine-grid search for small pour fragments that still have no via;
       clearance to tracks/pads on the opposite outer layer is checked as well."""
    gnd = board.FindNet('GND')
    fills, keepouts = {}, []
    fp_zones = [z for fp in board.GetFootprints() for z in fp.Zones()]
    for z in list(board.Zones()) + fp_zones:
        if z.GetIsRuleArea():
            if z.GetDoNotAllowVias():
                keepouts.append(z.Outline())
        elif z.GetNetname() == 'GND' and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu):
            fills[z.GetLayer()] = z.GetFilledPolysList(z.GetLayer())
    if len(fills) < 2:
        return 0
    r = pcbnew.FromMM(via_d / 2)
    probe = pcbnew.FromMM(via_d / 2 + 0.15)
    gap = pcbnew.FromMM(0.2)
    inner_sig = [l for l in board.GetEnabledLayers().CuStack()
                 if l not in (pcbnew.F_Cu, pcbnew.B_Cu) and board.GetLayerType(l) != pcbnew.LT_POWER]
    inner, outer = [], {pcbnew.F_Cu: [], pcbnew.B_Cu: []}   # (x1,y1,x2,y2,radius)
    circles, gnd_vias = [], []
    for t in board.Tracks():
        if t.GetClass() == 'PCB_VIA':
            c = (t.GetPosition().x, t.GetPosition().y, t.GetWidth() // 2)
            circles.append(c)
            if t.GetNetname() == 'GND':
                gnd_vias.append(c)
            continue
        seg = (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetWidth() // 2)
        if t.GetLayer() in outer:
            if t.GetNetname() != 'GND':
                outer[t.GetLayer()].append(seg)
        elif t.GetLayer() in inner_sig:
            inner.append(seg)
    for pad in board.GetPads():
        pos, sz = pad.GetPosition(), pad.GetSize()
        rad = int(((sz.x / 2) ** 2 + (sz.y / 2) ** 2) ** 0.5)
        if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            circles.append((pos.x, pos.y, rad))
        elif pad.GetNetname() != 'GND':
            for lid in outer:
                if pad.IsOnLayer(lid):
                    outer[lid].append((pos.x, pos.y, pos.x, pos.y, rad))

    def seg_d2(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        L = dx * dx + dy * dy
        u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
        qx, qy = x1 + u * dx - px, y1 + u * dy - py
        return qx * qx + qy * qy

    def far_from(x, y, segs):
        for x1, y1, x2, y2, w in segs:
            lim = w + r + gap
            if min(x1, x2) - lim < x < max(x1, x2) + lim and min(y1, y2) - lim < y < max(y1, y2) + lim \
                    and seg_d2(x, y, x1, y1, x2, y2) < lim * lim:
                return False
        return True

    def clear(x, y):
        for cx, cy, cr in circles:
            lim = cr + r + gap
            if abs(cx - x) < lim and abs(cy - y) < lim and (cx - x) ** 2 + (cy - y) ** 2 < lim * lim:
                return False
        if any(k.Contains(p) for k in keepouts for p in probes(x, y, diag=True)):
            return False
        return far_from(x, y, inner)

    def probes(x, y, diag=False):
        pts = [(x, y), (x + probe, y), (x - probe, y), (x, y + probe), (x, y - probe)]
        if diag:
            d = int(probe * 0.7072)
            pts += [(x + d, y + d), (x - d, y + d), (x + d, y - d), (x - d, y - d)]
        return [pcbnew.VECTOR2I(px, py) for px, py in pts]

    def add(x, y):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(x, y))
        v.SetWidth(pcbnew.FromMM(via_d)); v.SetDrill(pcbnew.FromMM(via_drill))
        v.SetNet(gnd)
        board.Add(v)
        circles.append((x, y, r)); gnd_vias.append((x, y, r))

    n = 0
    bb = board.GetBoardEdgesBoundingBox()
    step = pcbnew.FromMM(pitch_mm)
    for y in range(bb.GetTop() + step, bb.GetBottom(), step):
        for x in range(bb.GetLeft() + step, bb.GetRight(), step):
            pts = probes(x, y)
            if all(f.Contains(p) for f in fills.values() for p in pts) and clear(x, y):
                add(x, y); n += 1

    fine = pcbnew.FromMM(0.25)
    for lid, f in fills.items():
        other = pcbnew.B_Cu if lid == pcbnew.F_Cu else pcbnew.F_Cu
        for idx in range(f.OutlineCount()):
            if any(f.Contains(pcbnew.VECTOR2I(cx, cy), idx) for cx, cy, _ in gnd_vias):
                continue
            obb = f.Outline(idx).BBox()
            done = False
            for y in range(obb.GetTop(), obb.GetBottom(), fine):
                for x in range(obb.GetLeft(), obb.GetRight(), fine):
                    if all(f.Contains(p, idx) for p in probes(x, y)) and clear(x, y) \
                            and far_from(x, y, outer[other]):
                        add(x, y); n += 1; done = True
                        break
                if done:
                    break
    return n

def prune_leaf_vias(board):
    """Removes non-GND vias connected to a single item only (usually their own short
    escape track) and the tracks left dangling by them (locked ones included)."""
    removed = 0
    for _ in range(10):
        board.BuildConnectivity()
        c = board.GetConnectivity()
        dead = [t for t in board.Tracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() != 'GND'
                and len(list(c.GetConnectedTracks(t))) + len(list(c.GetConnectedPads(t))) <= 1]
        dead += [t for t in board.Tracks() if t.GetClass() != 'PCB_VIA'
                 and c.TestTrackEndpointDangling(t, False)]
        if not dead:
            break
        for t in dead:
            _remove(board, t)
        removed += len(dead)
    return removed


MM_TINY = pcbnew.FromMM(0.002)


def prune_single_layer_vias(board):
    """Removes (redundant) vias whose connections are all on one copper layer;
    puts the via back if connectivity would break."""
    removed = 0
    board.BuildConnectivity()
    base = board.GetConnectivity().GetUnconnectedCount(False)
    for v in [t for t in board.Tracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() != 'GND']:
        c = board.GetConnectivity()
        lays = set()
        for t in c.GetConnectedTracks(v):
            lays.add(t.GetLayer())
        for p in c.GetConnectedPads(v):
            lays |= {l for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)} if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else {-1, -2}
        if len(lays) != 1:
            continue
        _remove(board, v)
        board.BuildConnectivity()
        if board.GetConnectivity().GetUnconnectedCount(False) > base:
            board.Add(v)
            board.BuildConnectivity()
        else:
            removed += 1
    for t in [t for t in board.Tracks() if t.GetClass() != 'PCB_VIA' and t.GetLength() < MM_TINY]:
        _remove(board, t)                          # zero-length leftovers
    import maze_route
    removed += maze_route.cleanup_dangling(board)  # dangling track ends
    return removed


def solid_gnd_pads(board):
    """Thermal pad vias (U23 pad 25) and BGA GND balls: solid connection to the fill
    (so thermal reliefs with too few spokes do not raise 'starved_thermal')."""
    n = 0
    for p in board.GetPads():
        if p.GetNetname() != 'GND':
            continue
        ref = p.GetParentAsString()
        if ref == 'U1' or (p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and ref.startswith('U')):
            p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            n += 1
    return n


# Placement fixes (ECO): parts to move by hand after automatic placement,
# {reference: (x, y) mm}. The moved part's nets are removed and the maze router redraws them.
# (Side-by-side placement of the USB D+/D- series resistors is now done in build_pcb.py.)
ECO_MOVES = {}


def eco_moves(board):
    for fp in board.GetFootprints():
        pos = ECO_MOVES.get(fp.GetReference())
        if not pos:
            continue
        nets = {p.GetNetname() for p in fp.Pads() if p.GetNetname()}
        for t in [t for t in board.Tracks() if t.GetNetname() in nets]:
            _remove(board, t)
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(pos[0]), pcbnew.FromMM(pos[1])))
        print(f'ECO: {fp.GetReference()} -> {pos}, to be rerouted: {", ".join(sorted(nets))}')


def drc_blocks(board):
    """Splits the DRC report into blocks (first line: violation type)."""
    import tempfile
    rep = os.path.join(tempfile.mkdtemp(), 'drc.txt')
    pcbnew.WriteDRCReport(board, rep, pcbnew.EDA_UNITS_MILLIMETRES, True)
    return re.split(r'\n(?=\[)', open(rep, encoding='utf-8').read())


VIA_RE = re.compile(r'@\(([-\d.]+) mm, ([-\d.]+) mm\): Via \[(.+?)\]')
TRACK_RE = re.compile(r'@\(([-\d.]+) mm, ([-\d.]+) mm\): Track \[(.+?)\] on (\S+), length ([\d.]+) mm')


def repair(board, rounds=5):
    """Final DRC repair: on a clearance violation, rips up one of the items and
    redraws it with the maze router; completes connections broken after pouring.
    Each round tries the other side of the violation. To avoid cascading rip-ups,
    no other net is ripped up in the first rounds; in rounds that repair clearance
    the safety margin against grid rounding is raised slightly."""
    import maze_route
    safe0 = maze_route.SAFE
    log = []
    for rnd in range(rounds):
        board.BuildConnectivity()
        clr = [b for b in drc_blocks(board) if b.startswith('[clearance]') and 'Severity: error' in b]
        unconn = board.GetConnectivity().GetUnconnectedCount(False)
        print(f'repair round {rnd + 1}: {len(clr)} clearance violations, {unconn} unconnected', flush=True)
        if not clr and not unconn:
            break
        maze_route.SAFE = safe0 + (0.01 if clr else 0.0)   # only when repairing clearance
        for blk in clr:
            # via too close to a pad/track (e.g. after a footprint change): remove the via, reroute the net
            vias = VIA_RE.findall(blk)
            if vias:
                x, y, net = vias[0]
                pt = pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
                for v in list(board.Tracks()):
                    if (v.GetClass() == 'PCB_VIA' and v.GetNetname() == net
                            and (v.GetPosition() - pt).EuclideanNorm() < 2000):
                        _remove(board, v)
                        log.append(f'round {rnd + 1}: clearance violation, {net} via removed')
                        break
                continue
            items = TRACK_RE.findall(blk)
            if not items:
                continue
            x, y, net, layer, length = items[rnd % len(items)]
            pt = pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
            for t in list(board.Tracks()):
                if (t.GetClass() == 'PCB_TRACK' and not t.IsLocked() and t.GetNetname() == net
                        and t.GetLayerName() == layer
                        and abs(pcbnew.ToMM(t.GetLength()) - float(length)) < 2e-3
                        and min((t.GetStart() - pt).EuclideanNorm(), (t.GetEnd() - pt).EuclideanNorm()) < 2000):
                    _remove(board, t)
                    log.append(f'round {rnd + 1}: clearance violation, {net} ({layer}) track removed')
                    break
        maze_route.cleanup_dangling(board)
        board.BuildConnectivity()
        # the first two rounds rip up no other net; after that a limited rip-up is allowed
        maze_route.route(board, log=log, max_rips=0 if rnd < 2 else 3)
        prune_leaf_vias(board)
        board.BuildConnectivity()
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    maze_route.SAFE = safe0
    # vias left connected on one layer only (DRC via_dangling): removed, connectivity unaffected
    vre = re.compile(r'@\(([-\d.]+) mm, ([-\d.]+) mm\): Via \[(.+?)\]')
    for blk in drc_blocks(board):
        if not blk.startswith('[via_dangling]'):
            continue
        for x, y, net in vre.findall(blk):
            pt = pcbnew.VECTOR2I(pcbnew.FromMM(float(x)), pcbnew.FromMM(float(y)))
            for v in list(board.Tracks()):
                if (v.GetClass() == 'PCB_VIA' and v.GetNetname() == net
                        and (v.GetPosition() - pt).EuclideanNorm() < 2000):
                    _remove(board, v)
                    log.append(f'dangling via removed: {net}')
                    break
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    return log


def main(ses):
    board = pcbnew.LoadBoard(PCB)
    # keep it re-runnable. Lists must be taken before removing: in KiCad 7 the
    # Zones()/Tracks() vector wrappers break after Remove().
    old_zones = [z for z in board.Zones()
                 if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) and not z.GetIsRuleArea()]
    old_tracks = [t for t in board.Tracks() if not t.IsLocked()]   # locked ones stay
    if ses == '-':                               # existing tracks kept, final steps only
        old_tracks = []
    for item in old_zones + old_tracks:
        _remove(board, item)
    if ses == '-':
        st = {'tracks': sum(1 for t in board.Tracks() if t.GetClass() != 'PCB_VIA'),
              'vias': sum(1 for t in board.Tracks() if t.GetClass() == 'PCB_VIA')}
    else:
        st = import_ses(board, ses)
    eco_moves(board)
    print('dangling vias/tracks removed:', prune_leaf_vias(board))
    import maze_route                            # connections left by the router
    for line in maze_route.route(board):
        print('completion:', line)
    print('dangling vias/tracks removed:', prune_leaf_vias(board))
    import tune_lengths                          # length matching (serpentine)
    for line in tune_lengths.tune(board):
        print('length:', line)
    print('single-layer vias removed:', prune_single_layer_vias(board))
    print('solid-connected GND pads:', solid_gnd_pads(board))
    outer_gnd(board)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    n_stitch = stitch_gnd(board)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    print(f"{n_stitch} GND stitching vias added")
    for line in repair(board):
        print('repair:', line)
    # Placement file origin: lower-left board corner (X right, Y up, 0..116 x 0..86 mm)
    # (build_pcb.py: OX=OY=50, BH=86 - not imported, it runs at module level)
    board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(pcbnew.FromMM(50.0), pcbnew.FromMM(50.0 + 86.0)))
    board.Save(PCB)
    unrouted = board.GetConnectivity().GetUnconnectedCount(False)
    pcbnew.WriteDRCReport(board, REPORT, pcbnew.EDA_UNITS_MILLIMETRES, True)
    print(f"{st['tracks']} track segments, {st['vias']} vias; unconnected: {unrouted}")
    print('DRC report:', os.path.relpath(REPORT))


if __name__ == '__main__':
    main(sys.argv[1])
