#!/usr/bin/env python3
"""Freerouting oturumunu (.ses) karta işler, dış katman GND dökümlerini ekler,
zonları doldurur ve DRC raporu yazar.

KiCad 7'nin pcbnew.ImportSpecctraSES() fonksiyonu yalnızca açık bir PCB editörü
çerçevesiyle çalıştığından SES burada doğrudan ayrıştırılır.

    python3 finish_pcb.py tulpar.ses
"""
import os
import re
import sys

import pcbnew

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
    scale = 1000 / float(res[2])                 # SES birimi -> nm

    def pt(x, y):                                # DSN y ekseni ters
        return pcbnew.VECTOR2I(int(round(float(x) * scale)), int(round(-float(y) * scale)))

    layer_id = {board.GetLayerName(l): l for l in board.GetEnabledLayers().CuStack()}
    stats = {'tracks': 0, 'vias': 0}
    for net in find(find(routes, 'network_out')[0], 'net'):
        ni = board.FindNet(net[1])
        if ni is None:
            sys.exit(f'SES ağı kartta yok: {net[1]}')
        for w in find(net, 'wire'):
            p = find(w, 'path')[0]
            layer, width = layer_id[p[1]], int(round(float(p[2]) * scale))
            xy = p[3:]
            pts = [pt(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]
            for a, b in zip(pts, pts[1:]):
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(a); t.SetEnd(b); t.SetWidth(width)
                t.SetLayer(layer); t.SetNet(ni)
                board.Add(t); stats['tracks'] += 1
        for v in find(net, 'via'):
            m = re.match(r'Via\[0-5\]_(\d+):(\d+)_um', v[1])
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(pt(v[2], v[3]))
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
        ol = z.Outline(); ol.NewOutline()
        m = pcbnew.FromMM(0.3)
        for x, y in ((bb.GetLeft() + m, bb.GetTop() + m), (bb.GetRight() - m, bb.GetTop() + m),
                     (bb.GetRight() - m, bb.GetBottom() - m), (bb.GetLeft() + m, bb.GetBottom() - m)):
            ol.Append(x, y)
        board.Add(z)


def main(ses):
    board = pcbnew.LoadBoard(PCB)
    for t in list(board.GetTracks()):            # yeniden çalıştırılabilir olsun
        board.Remove(t)
    for z in list(board.Zones()):
        if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) and not z.GetIsRuleArea():
            board.Remove(z)
    st = import_ses(board, ses)
    outer_gnd(board)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    board.Save(PCB)
    unrouted = board.GetConnectivity().GetUnconnectedCount(False)
    pcbnew.WriteDRCReport(board, REPORT, pcbnew.EDA_UNITS_MILLIMETRES, True)
    print(f"{st['tracks']} yol parçası, {st['vias']} via; bağlanmamış: {unrouted}")
    print('DRC raporu:', os.path.relpath(REPORT))


if __name__ == '__main__':
    main(sys.argv[1])
