#!/usr/bin/env python3
"""A* maze router for the last connections Freerouting could not complete.

Searches on a fine grid on all signal layers of the board (inner GND planes
excluded). Every copper item of another net is an obstacle, inflated by the
netclass clearance + half the new track width (+ a grid margin). A via position
needs via-radius clearance on all signal layers. Finds the shortest path between
two disconnected parts of the same net, adds the tracks and vias, and repeats
until the net is connected.

    python3 maze_route.py         # works in place on the board
"""
import heapq
import math
import os
import sys

import numpy as np
import pcbnew

# KiCad 7 Python: if the wrapper of an item removed from the board is garbage collected,
# the SWIG type table gets corrupted (later Tracks()/Zones() calls return SwigPyObject).
# Keeping references to removed items prevents this.
_REMOVED = []


def _remove(board, item):
    board.Remove(item)
    _REMOVED.append(item)

MM = pcbnew.FromMM
G = 0.05                 # grid (mm); search only within the relevant window
SAFE = 0.015             # extra margin for grid rounding (mm)
VIA_D, VIA_DRILL = 0.3, 0.15
VIA_COST = 12            # one via costs about 1.2 mm of track
WIDTH = {'Power': 0.15, 'Rail': 0.2}           # remaining Power nets are sense lines: low current
CLEAR = {'Power': 0.15}
DEFAULT_W, DEFAULT_C = 0.1, 0.1


class Grid:
    def __init__(self, board, window=None):
        """window: (left, top, right, bottom) mm; whole board if omitted."""
        self.board = board
        bb = board.GetBoardEdgesBoundingBox()
        bl, bt = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
        br, bbm = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
        if window:
            l, t, r, b = window
            l, t, r, b = max(l, bl), max(t, bt), min(r, br), min(b, bbm)
        else:
            l, t, r, b = bl, bt, br, bbm
        self.board_box = (bl, bt, br, bbm)
        self.x0, self.y0 = l, t
        self.nx = int((r - l) / G) + 1
        self.ny = int((b - t) / G) + 1
        self.layers = [ly for ly in board.GetEnabledLayers().CuStack()
                       if board.GetLayerType(ly) != pcbnew.LT_POWER]
        xs = self.x0 + np.arange(self.nx) * G
        ys = self.y0 + np.arange(self.ny) * G
        self.X, self.Y = np.meshgrid(xs, ys)          # [iy, ix]

    def cell(self, x_mm, y_mm):
        return int(round((y_mm - self.y0) / G)), int(round((x_mm - self.x0) / G))

    def xy(self, iy, ix):
        return float(self.x0 + int(ix) * G), float(self.y0 + int(iy) * G)

    def inside(self, iy, ix):
        return 0 <= iy < self.ny and 0 <= ix < self.nx

    def window(self, x1, y1, x2, y2, r):
        iy1, ix1 = self.cell(min(x1, x2) - r, min(y1, y2) - r)
        iy2, ix2 = self.cell(max(x1, x2) + r, max(y1, y2) + r)
        iy1, ix1 = max(iy1, 0), max(ix1, 0)
        iy2, ix2 = min(iy2 + 1, self.ny), min(ix2 + 1, self.nx)
        return slice(iy1, iy2), slice(ix1, ix2)

    def seg_mask(self, x1, y1, x2, y2, r):
        """Cells inside a capsule of radius r: returns window and mask."""
        sl = self.window(x1, y1, x2, y2, r)
        X, Y = self.X[sl], self.Y[sl]
        dx, dy = x2 - x1, y2 - y1
        L = dx * dx + dy * dy
        if L == 0:
            d2 = (X - x1) ** 2 + (Y - y1) ** 2
        else:
            u = np.clip(((X - x1) * dx + (Y - y1) * dy) / L, 0, 1)
            d2 = (X - x1 - u * dx) ** 2 + (Y - y1 - u * dy) ** 2
        return sl, d2 <= r * r

    def rect_mask(self, l, t, r_, b, infl):
        sl = self.window(l, t, r_, b, infl)
        X, Y = self.X[sl], self.Y[sl]
        dx = np.maximum(np.maximum(l - X, 0), X - r_)
        dy = np.maximum(np.maximum(t - Y, 0), Y - b)
        return sl, dx * dx + dy * dy <= infl * infl


def net_class(board, net):
    pro_cls = getattr(board, '_tulpar_cls', None)
    if pro_cls is None:
        import json
        pro = json.load(open(os.path.splitext(board.GetFileName())[0] + '.kicad_pro'))
        pro_cls = {p['pattern']: p['netclass'] for p in pro['net_settings'].get('netclass_patterns', [])}
        board._tulpar_cls = pro_cls
    return pro_cls.get(net, 'Default')


def clear_map(board):
    """Nets that need more than the default clearance (e.g. Power)."""
    out = {}
    for n in board.GetNetsByName().keys():
        n = str(n)
        c = CLEAR.get(net_class(board, n), DEFAULT_C)
        if c > DEFAULT_C:
            out[n] = c
    return out


def items_of(board):
    """Copper items per layer: (net, kind, geometry)."""
    out = []
    for t in board.Tracks():
        net = t.GetNetname()
        if t.GetClass() == 'PCB_VIA':
            p = t.GetPosition()
            out.append((net, 'via', None, (pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), pcbnew.ToMM(t.GetWidth()) / 2), t))
        else:
            s, e = t.GetStart(), t.GetEnd()
            out.append((net, 'seg', t.GetLayer(), (pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x),
                                                  pcbnew.ToMM(e.y), pcbnew.ToMM(t.GetWidth()) / 2), t))
    for p in board.GetPads():
        bb = p.GetBoundingBox()
        rect = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
        layers = [l for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)]
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            layers = 'all'
        round_r = None
        if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
            round_r = pcbnew.ToMM(p.GetSize().x) / 2
        out.append((p.GetNetname(), 'pad', layers, rect, p, round_r))
    return out


def soft(it):
    """Unlocked track/via: can be ripped up and redrawn if needed."""
    return it[1] in ('seg', 'via') and not it[4].IsLocked() and it[0] != 'GND'


def item_mask(grid, it, r):
    """Cells of an item inflated by r: [(layer index, window, mask)]."""
    lidx = {l: i for i, l in enumerate(grid.layers)}
    L = len(grid.layers)
    if it[1] == 'seg':
        if it[2] not in lidx:
            return []
        x1, y1, x2, y2, hw = it[3]
        sl, m = grid.seg_mask(x1, y1, x2, y2, hw + r)
        return [(lidx[it[2]], sl, m)]
    if it[1] == 'via':
        x, y, vr = it[3]
        sl, m = grid.seg_mask(x, y, x, y, vr + r)
        return [(i, sl, m) for i in range(L)]
    return []


def blocked_maps(grid, items, net, half_w, clear, split=False, clear_of=None):
    """Obstacle maps for tracks and vias (per layer).
    split=True: unlocked tracks/vias go to separate 'soft' maps."""
    L = len(grid.layers)
    trk = np.zeros((L, grid.ny, grid.nx), bool)
    via = np.zeros((L, grid.ny, grid.nx), bool)
    strk = np.zeros((L, grid.ny, grid.nx), bool) if split else trk
    svia = np.zeros((L, grid.ny, grid.nx), bool) if split else via
    lidx = {l: i for i, l in enumerate(grid.layers)}
    ri0 = ri = half_w + clear + SAFE
    rv0 = rv = VIA_D / 2 + clear + SAFE
    wl, wt = grid.x0 - 2, grid.y0 - 2
    wr, wb = grid.x0 + grid.nx * G + 2, grid.y0 + grid.ny * G + 2
    for it in items:
        if it[0] == net and net:
            continue
        kind = it[1]
        g3 = it[3]
        if kind == 'seg':
            if max(g3[0], g3[2]) < wl or min(g3[0], g3[2]) > wr or max(g3[1], g3[3]) < wt or min(g3[1], g3[3]) > wb:
                continue
        elif kind == 'via':
            if not (wl < g3[0] < wr and wt < g3[1] < wb):
                continue
        elif g3[2] < wl or g3[0] > wr or g3[3] < wt or g3[1] > wb:
            continue
        if clear_of and clear_of.get(it[0], 0) > clear:
            ce = clear_of[it[0]]                       # the larger clearance of the two classes applies
            ri, rv = half_w + ce + SAFE, VIA_D / 2 + ce + SAFE
        else:
            ri, rv = ri0, rv0
        if kind in ('seg', 'via'):
            ta, va = (strk, svia) if soft(it) else (trk, via)
            for arr, r in ((ta, ri), (va, rv)):
                for i, sl, m in item_mask(grid, it, r):
                    arr[i][sl] |= m
        else:
            l, t, r_, b = it[3]
            lys = range(L) if it[2] == 'all' else [lidx[x] for x in it[2] if x in lidx]
            for arr, r in ((trk, ri), (via, rv)):
                if it[5]:                                  # round pad: full circle
                    cx, cy = (l + r_) / 2, (t + b) / 2
                    sl, m = grid.seg_mask(cx, cy, cx, cy, it[5] + r)
                else:
                    sl, m = grid.rect_mask(l, t, r_, b, r)
                for i in lys:
                    arr[i][sl] |= m
    # board edge and keepouts
    bl, bt, br, bb_ = grid.board_box
    m = 0.35 + half_w
    edge = (grid.X < bl + m) | (grid.X > br - m) | (grid.Y < bt + m) | (grid.Y > bb_ - m)
    trk[:, edge] = True
    via[:, edge] = True
    for z in list(grid.board.Zones()) + [z for fp in grid.board.GetFootprints() for z in fp.Zones()]:
        if not z.GetIsRuleArea():
            continue
        bb = z.Outline().BBox()
        l, t = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
        r_, b = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
        for lid in z.GetLayerSet().Seq():
            if lid in lidx and z.GetDoNotAllowTracks():
                sl, m = grid.rect_mask(l, t, r_, b, half_w + 0.1)
                trk[lidx[lid]][sl] |= m
        if z.GetDoNotAllowVias():
            sl, m = grid.rect_mask(l, t, r_, b, VIA_D / 2 + 0.1)
            via[:, sl[0], sl[1]] |= m
    if split:
        return trk, via, strk, svia
    return trk, via


def clusters(board, net):
    c = board.GetConnectivity()
    code = board.FindNet(net).GetNetCode()
    items = [p for p in board.GetPads() if p.GetNetCode() == code]
    items += [t for t in board.Tracks() if t.GetNetCode() == code]
    by_uuid = {it.m_Uuid.AsString(): it for it in items}
    seen, groups = set(), []
    for it in items:
        k0 = it.m_Uuid.AsString()
        if k0 in seen:
            continue
        stack, grp = [it], []
        seen.add(k0)
        while stack:
            x = stack.pop()
            grp.append(x)
            for y in list(c.GetConnectedTracks(x)) + list(c.GetConnectedPads(x)):
                k = y.m_Uuid.AsString()
                if k in by_uuid and k not in seen:
                    seen.add(k)
                    stack.append(by_uuid[k])
        groups.append(grp)
    return groups


def cells_of(grid, group, half_w):
    """Cells on a group's copper: {(layer, iy, ix)} (target/source)."""
    lidx = {l: i for i, l in enumerate(grid.layers)}
    out = set()
    for it in group:
        if isinstance(it, pcbnew.PAD):
            bb = it.GetBoundingBox()
            l, t = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
            r_, b = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
            lys = [lidx[x] for x in (pcbnew.F_Cu, pcbnew.B_Cu) if it.IsOnLayer(x) and x in lidx]
            if it.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                lys = list(range(len(grid.layers)))
            sl, _ = grid.rect_mask(l, t, r_, b, 0)
            for iy in range(sl[0].start, sl[0].stop):
                for ix in range(sl[1].start, sl[1].stop):
                    x, y = grid.xy(iy, ix)
                    if it.HitTest(pcbnew.VECTOR2I(MM(x), MM(y))):
                        for li in lys:
                            out.add((li, iy, ix))
        elif it.GetClass() == 'PCB_VIA':
            p = it.GetPosition()
            iy, ix = grid.cell(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y))
            if grid.inside(iy, ix):
                for li in range(len(grid.layers)):
                    out.add((li, iy, ix))
        else:
            if it.GetLayer() not in lidx:
                continue
            s, e = it.GetStart(), it.GetEnd()
            hw = pcbnew.ToMM(it.GetWidth()) / 2
            sl, m = grid.seg_mask(pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), pcbnew.ToMM(e.x), pcbnew.ToMM(e.y),
                                  max(hw * 0.5, G * 0.5))
            ys, xs = np.nonzero(m)
            for iy, ix in zip(ys + sl[0].start, xs + sl[1].start):
                out.add((lidx[it.GetLayer()], iy, ix))
    return out


def astar(grid, trk, via, src, dst, max_nodes=3_000_000, strk=None, svia=None, penalty=40.0):
    L = len(grid.layers)
    dst_xy = np.array([(iy, ix) for _, iy, ix in dst])
    dst_set = dst

    # heuristic: distance to the target set's bounding box (cheap)
    y1, x1 = dst_xy.min(0)
    y2, x2 = dst_xy.max(0)

    def hb(iy, ix):
        dy = max(y1 - iy, 0, iy - y2)
        dx = max(x1 - ix, 0, ix - x2)
        return max(dx, dy) + 0.414 * min(dx, dy)

    openq, g, parent = [], {}, {}
    for s in src:
        g[s] = 0.0
        heapq.heappush(openq, (hb(s[1], s[2]), 0.0, s))
        parent[s] = None
    moves = [(0, 1, 1.0), (0, -1, 1.0), (1, 0, 1.0), (-1, 0, 1.0),
             (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    n = 0
    while openq:
        f, gc, cur = heapq.heappop(openq)
        if gc > g.get(cur, 1e18):
            continue
        if cur in dst_set and parent[cur] is not None:
            path = []
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            return path[::-1]
        n += 1
        if n > max_nodes:
            return None
        li, iy, ix = cur
        for dy, dx, c in moves:
            ny_, nx_ = iy + dy, ix + dx
            if not (0 <= ny_ < grid.ny and 0 <= nx_ < grid.nx):
                continue
            nxt = (li, ny_, nx_)
            if trk[nxt] and nxt not in dst_set:
                continue
            if dy and dx and (trk[li, iy, nx_] or trk[li, ny_, ix]) and nxt not in dst_set:
                continue
            ng = gc + c
            if strk is not None and strk[nxt] and nxt not in dst_set:
                ng += penalty
            if ng < g.get(nxt, 1e18):
                g[nxt] = ng; parent[nxt] = cur
                heapq.heappush(openq, (ng + hb(ny_, nx_), ng, nxt))
        if not via[:, iy, ix].any():
            vpen = penalty * 2 if (svia is not None and svia[:, iy, ix].any()) else 0.0
            for lj in range(L):
                if lj == li:
                    continue
                nxt = (lj, iy, ix)
                ng = gc + VIA_COST + vpen
                if ng < g.get(nxt, 1e18):
                    g[nxt] = ng; parent[nxt] = cur
                    heapq.heappush(openq, (ng + hb(iy, ix), ng, nxt))
    return None


def commit(board, grid, path, net, width):
    ni = board.FindNet(net)
    pts = []
    for li, iy, ix in path:
        x, y = grid.xy(iy, ix)
        pts.append((li, x, y))
    n_t = n_v = 0
    i = 0
    while i < len(pts) - 1:
        li = pts[i][0]
        if pts[i + 1][0] != li:                   # via
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(MM(pts[i][1]), MM(pts[i][2])))
            v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_DRILL)); v.SetNet(ni)
            board.Add(v); n_v += 1
            i += 1
            continue
        j = i + 1
        d0 = (round((pts[j][1] - pts[i][1]) / G), round((pts[j][2] - pts[i][2]) / G))
        while j + 1 < len(pts) and pts[j + 1][0] == li and \
                (round((pts[j + 1][1] - pts[j][1]) / G), round((pts[j + 1][2] - pts[j][2]) / G)) == d0:
            j += 1
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(pts[i][1]), MM(pts[i][2])))
        t.SetEnd(pcbnew.VECTOR2I(MM(pts[j][1]), MM(pts[j][2])))
        t.SetWidth(MM(width)); t.SetLayer(grid.layers[li]); t.SetNet(ni)
        board.Add(t); n_t += 1
        i = j
    return n_t, n_v


def dogbone(board, grid, via_map, group, net):
    """Adds a via in the diagonal gap + a short track to an isolated BGA ball."""
    pads = [x for x in group if isinstance(x, pcbnew.PAD)]
    if len(group) != 1 or not pads:
        return False
    p = pads[0]
    if p.GetParentAsString() != 'U1':                 # FMU BGA only
        return False
    x, y = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
    for dx, dy in ((-0.325, -0.325), (0.325, -0.325), (-0.325, 0.325), (0.325, 0.325)):
        iy, ix = grid.cell(x + dx, y + dy)
        if not grid.inside(iy, ix) or via_map[:, iy, ix].any():
            continue
        vx, vy = grid.xy(iy, ix)
        if abs(vx - (x + dx)) > 0.01 or abs(vy - (y + dy)) > 0.01:
            vx, vy = x + dx, y + dy
        ni = board.FindNet(net)
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(p.GetPosition()); t.SetEnd(pcbnew.VECTOR2I(MM(vx), MM(vy)))
        t.SetWidth(MM(0.1)); t.SetLayer(pcbnew.F_Cu); t.SetNet(ni)
        board.Add(t)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(MM(vx), MM(vy)))
        v.SetWidth(MM(VIA_D)); v.SetDrill(MM(VIA_DRILL)); v.SetNet(ni)
        board.Add(v)
        return True
    return False


def unconnected_nets(board):
    board.BuildConnectivity()
    out = []
    for name in board.GetNetsByName().keys():
        name = str(name)
        if not name or name == 'GND':
            continue
        if len(clusters(board, name)) > 1:
            out.append(name)
    return out


def net_window(board, net, margin=8.0):
    code = board.FindNet(net).GetNetCode()
    xs, ys = [], []
    for p in board.GetPads():
        if p.GetNetCode() == code:
            xs.append(pcbnew.ToMM(p.GetPosition().x)); ys.append(pcbnew.ToMM(p.GetPosition().y))
    for t in board.Tracks():
        if t.GetNetCode() == code:
            for q in (t.GetStart(), t.GetEnd()):
                xs.append(pcbnew.ToMM(q.x)); ys.append(pcbnew.ToMM(q.y))
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


def rip_conflicts(board, grid, path, net, w, c):
    """Rips up unlocked tracks/vias of other nets that violate the new path's clearance."""
    items = [it for it in items_of(board) if it[0] != net and soft(it)]
    cells = set(path)
    via_cells = {(iy, ix) for (a, b) in zip(path, path[1:]) if a[0] != b[0] for _, iy, ix in (a,)}
    ripped = set()
    for it in items:
        r = w / 2 + c + SAFE
        hit = False
        for li, sl, m in item_mask(grid, it, r):
            ys, xs = np.nonzero(m)
            for iy, ix in zip(ys + sl[0].start, xs + sl[1].start):
                if (li, iy, ix) in cells:
                    hit = True; break
            if hit:
                break
        if not hit and via_cells:
            rv = VIA_D / 2 + c + SAFE
            for li, sl, m in item_mask(grid, it, rv):
                ys, xs = np.nonzero(m)
                if any((iy, ix) in via_cells for iy, ix in zip(ys + sl[0].start, xs + sl[1].start)):
                    hit = True; break
        if hit:
            _remove(board, it[4])
            ripped.add(it[0])
    return ripped


def cleanup_dangling(board):
    """Removes track pieces left dangling after a rip-up."""
    removed = 0
    for _ in range(50):
        board.BuildConnectivity()
        c = board.GetConnectivity()
        dead = [t for t in board.Tracks()
                if not t.IsLocked() and t.GetClass() != 'PCB_VIA' and c.TestTrackEndpointDangling(t, False)]
        dead += [t for t in board.Tracks() if not t.IsLocked() and t.GetClass() == 'PCB_VIA'
                 and len(list(c.GetConnectedTracks(t))) + len(list(c.GetConnectedPads(t))) == 0
                 and t.GetNetname() != 'GND']
        if not dead:
            break
        for t in dead:
            _remove(board, t)
        removed += len(dead)
    return removed


def route(board, nets=None, log=None, max_rips=12):
    log = [] if log is None else log
    queue = list(nets if nets is not None else unconnected_nets(board))
    rips = 0
    tries = {}
    while queue:
        net = queue.pop(0)
        tries[net] = tries.get(net, 0) + 1
        if tries[net] > 6:
            log.append(f'{net}: given up')
            continue
        cls = net_class(board, net)
        w, c = WIDTH.get(cls, DEFAULT_W), CLEAR.get(cls, DEFAULT_C)
        for _ in range(20):
            board.BuildConnectivity()
            groups = clusters(board, net)
            if len(groups) < 2:
                break
            grid = Grid(board, net_window(board, net))
            trk, via, strk, svia = blocked_maps(grid, items_of(board), net, w / 2, c, split=True,
                                                 clear_of=clear_map(board))
            groups.sort(key=len, reverse=True)
            if any(dogbone(board, grid, via | svia, gp, net) for gp in groups):
                continue
            src = cells_of(grid, groups[0], w / 2)
            dst = set()
            for gp in groups[1:]:
                dst |= cells_of(grid, gp, w / 2)
            src = {x for x in src if x not in dst}
            path = astar(grid, trk | strk, via | svia, src, dst)
            if not path and rips < max_rips:
                path = astar(grid, trk, via, src, dst, strk=strk, svia=svia)
                if path:
                    ripped = rip_conflicts(board, grid, path, net, w, c)
                    rips += 1
                    if ripped:
                        log.append(f'{net}: ripped up -> {", ".join(sorted(ripped))}')
                        queue += [r for r in sorted(ripped) if r not in queue and r != 'GND']
            wc = w
            if not path and w > DEFAULT_W:              # if a wide track does not fit, try a thin one
                wc = DEFAULT_W
                trk, via, strk, svia = blocked_maps(grid, items_of(board), net, wc / 2, c, split=True,
                                                     clear_of=clear_map(board))
                src = {x for x in cells_of(grid, groups[0], wc / 2)}
                dst = set()
                for gp in groups[1:]:
                    dst |= cells_of(grid, gp, wc / 2)
                src -= dst
                path = astar(grid, trk | strk, via | svia, src, dst)
                if not path and rips < max_rips:
                    path = astar(grid, trk, via, src, dst, strk=strk, svia=svia)
                    if path:
                        ripped = rip_conflicts(board, grid, path, net, wc, c)
                        rips += 1
                        if ripped:
                            log.append(f'{net}: ripped up -> {", ".join(sorted(ripped))}')
                            queue += [r for r in sorted(ripped) if r not in queue and r != 'GND']
                if path:
                    log.append(f'{net}: routed with a thin {wc} mm track')
            if not path:
                log.append(f'{net}: no path found ({len(groups)} parts)')
                break
            nt, nv = commit(board, grid, path, net, wc)
            log.append(f'{net}: {nt} tracks, {nv} vias added')
        cleanup_dangling(board)
        board.BuildConnectivity()
        # broken parts of ripped-up nets are in the queue
    left = unconnected_nets(board)
    log.append('remaining unconnected nets: ' + (', '.join(left) if left else 'none'))
    return log

if __name__ == '__main__':
    pcb = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kicad', 'tulpar.kicad_pcb')
    b = pcbnew.LoadBoard(pcb)
    for line in route(b, sys.argv[1:] or None):
        print(line)
    b.Save(pcb)
