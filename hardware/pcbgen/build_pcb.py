#!/usr/bin/env python3
"""TULPAR H7 PCB generator (KiCad 7 pcbnew API).

1. Gets the netlist from the schematic (kicad-cli)
2. Loads the footprints and assigns nets to pads
3. Places main parts from the floor plan and passives by net proximity
4. Board outline, mounting holes, GND planes, design rules
5. Exports a Specctra DSN for Freerouting

Usage: python3 hardware/pcbgen/build_pcb.py
"""
import csv
import json
import math
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.abspath(os.path.join(HERE, '..', 'kicad'))
PCB_PATH = os.path.join(KICAD, 'tulpar.kicad_pcb')
FP_DIR = '/usr/share/kicad/footprints'

BW, BH = 116.0, 86.0          # board size (mm)
# 8 layers: F.Cu | GND | In2 | In3 | In4 | In5 | GND2 | B.Cu
# (with 6 layers, autorouting around the FMU BGA could not be completed)
COPPER_LAYERS = 8
PLANE_LAYERS = (pcbnew.In1_Cu, pcbnew.In6_Cu)
OX, OY = 50.0, 50.0           # board origin on the page
MM = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


# ---------------------------------------------------------------------------
# Floor plan: (value or connector name, instance index, x, y, edge/rotation)
# edge: 'top' 'bottom' 'left' 'right' -> connector mouth faces off the board
# number: rotation in degrees for interior parts
# ---------------------------------------------------------------------------
FLOORPLAN = [
    # top edge
    ('TELEM1', 0, 14, 0, 'top'), ('TELEM2', 0, 28, 0, 'top'), ('TELEM3', 0, 42, 0, 'top'),
    ('GPS1', 0, 59, 0, 'top'), ('GPS2', 0, 77, 0, 'top'), ('SERIAL6', 0, 91, 0, 'top'), ('I2C', 0, 102, 0, 'top'),
    # bottom edge
    ('POWER1', 0, 14, BH, 'bottom'), ('POWER2', 0, 28, BH, 'bottom'), ('POWER3 (XT30)', 0, 44, BH, 'bottom'),
    ('CAN1', 0, 60, BH, 'bottom'), ('CAN2', 0, 71, BH, 'bottom'), ('ADC', 0, 83, BH, 'bottom'),
    ('SPI', 0, 98, BH, 'bottom'),
    # left edge
    ('USB-C', 0, 0, 17, 'left'), ('microSD', 0, 0, 34, 'left'), ('ETH', 0, 0, 57, 'left'),
    ('DEBUG', 0, 0, 69, 'left'),
    # right edge
    ('IO PWM signal/GND', 0, 111, 17, 0), ('IO PWM servo rail', 0, 106.5, 17, 0),
    ('FMU PWM', 0, BW, 46, 'right'), ('DSM', 0, BW, 60.5, 'right'), ('RC IN', 0, BW, 71.5, 'right'),
    # FMU and surroundings
    ('STM32H753IIK6', 0, 45, 36, 0), ('16MHz ±10ppm', 0, 35.6, 35.7, 90), ('FM25V02A-DGTR', 0, 37, 50, 0),
    ('ASMB-MTB1-0A3A2', 0, 54, 50, 0),
    # IO MCU
    ('STM32F103C8T6', 0, 88, 32, 0), ('8MHz', 0, 88, 23, 0), ('IO_SWD', 0, 97, 44, 0),
    # sensors (heated IMU island, away from the power section)
    ('ICM-45686', 0, 64, 18, 0), ('ICM-42688-P', 0, 69, 18, 0), ('BMI088', 0, 74.5, 18, 0),
    ('ICP-20100', 0, 64, 44, 0), ('BMP581', 0, 97, 74, 0), ('ATECC608B-SSHDA', 0, 76, 44, 0),
    ('AO3400A', 0, 69, 25, 0),
    # RM3100: MagI2C + coils (PNI manual fig. 4-4, NED; board forward is +x).
    # Sen-XY-f 0 = X coil: pad 1 (DRVP) at the rear. Sen-XY-f 1 = Y coil, 270 deg: pad 1 on the left (-y).
    ('RM3100', 0, 93, 56, 0), ('Sen-XY-f', 0, 100.5, 52.5, 0), ('Sen-XY-f', 1, 106.5, 57, 270),
    ('Sen-Z-f', 0, 100.5, 57.5, 0),
    # Ethernet
    ('LAN8742AI-CZ', 0, 22, 50, 0), ('25MHz', 0, 24, 42, 0), ('HX1188NL', 0, 14, 60, 90),
    ('AO3401A', 6, 29, 46, 0),
    # power
    ('LTC4417IUF', 0, 24, 68, 0), ('LMR36510ADDA', 0, 40, 63, 0), ('22uH 2A', 0, 51, 63, 0),
    ('TLV75733PDBVR', 0, 54, 56, 0),
    ('TPS7A2033PDBVR', 0, 59, 56, 0), ('TPS7A2033PDBVR', 1, 64, 56, 0),
    ('TPS7A2033PDBVR', 2, 69, 56, 0), ('TPS7A2033PDBVR', 3, 74, 56, 0),
    ('AP22814BW5-7', 0, 82, 64, 0), ('AP22814BW5-7', 1, 88, 64, 0),
    ('TPS22918DBVR', 0, 20, 25, 0), ('TPS22918DBVR', 1, 103, 64, 0),
    ('TPS3808G33DBVR', 0, 33, 57, 0), ('PMEG3050EP', 0, 13, 22, 0),
    # CAN
    ('TCAN1044VDRBRQ1', 0, 60, 71, 0), ('TCAN1044VDRBRQ1', 1, 71, 71, 0),
    ('CMT-8530S-SMT', 0, 12, 46.5, 0),
]
EDGE_INSET = 0.0   # connector front face flush with the board edge

POWER_NETS_WIDE = ('VDD_5V_IN', 'VDD_BRICK1', 'VDD_BRICK2', 'VDD_BRICK3', 'VBAT3', 'USB_VBUS',
                   '+5V_HIPOWER', '+5V_PERIPH', 'VSERVO', 'BUCK_SW', 'HEATER_D', 'LT_VS1', 'LT_VS2', 'LT_VS3')
RAIL_NETS = {'GND', '+3V3_FMU', 'VDD_5V_IN'}
HOLES = [(4.0, 4.0), (BW - 4.0, 4.0), (4.0, BH - 4.0), (BW - 4.0, BH - 4.0)]


def netlist():
    xml_path = os.path.join(tempfile.mkdtemp(), 'n.xml')
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', xml_path,
                    os.path.join(KICAD, 'tulpar.kicad_sch')], check=True, capture_output=True)
    root = ET.parse(xml_path).getroot()
    comps = []
    for c in root.iter('comp'):
        comps.append(dict(ref=c.get('ref'), value=c.findtext('value'), fp=c.findtext('footprint') or '',
                          sheet=c.find('sheetpath').get('names')))
    pin_net = {}
    for n in root.iter('net'):
        name = n.get('name').split('/')[-1]
        if name.startswith('unconnected-'):
            continue
        for node in n.iter('node'):
            pin_net[(node.get('ref'), node.get('pin'))] = name
    return comps, pin_net


def creation_order():
    """pin_report.csv keeps the creation order of the schematic."""
    order = []
    for row in csv.DictReader(open(os.path.join(KICAD, 'pin_report.csv'), encoding='utf-8')):
        if not order or order[-1] != row['ref']:
            if row['ref'] not in order:
                order.append(row['ref'])
    return order


def load_fp(fpid):
    lib, name = fpid.split(':', 1)
    path = os.path.join(KICAD, 'tulpar.pretty') if lib == 'tulpar' else os.path.join(FP_DIR, lib + '.pretty')
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError(f'footprint not found: {fpid}')
    fp.SetFPID(pcbnew.LIB_ID(lib, name))       # for "update from library" in KiCad
    return fp


def mouth_vector(fp):
    """Connector mouth direction (footprint coordinates): signal pads -> other pads."""
    sig, other = [], []
    for pad in fp.Pads():
        num = pad.GetNumber()
        pos = pad.GetPosition() - fp.GetPosition()
        (sig if num.isdigit() else other).append((pos.x, pos.y))
    if not other or not sig:
        return None
    sx = sum(p[0] for p in sig) / len(sig); sy = sum(p[1] for p in sig) / len(sig)
    ox = sum(p[0] for p in other) / len(other); oy = sum(p[1] for p in other) / len(other)
    return ox - sx, oy - sy


def bbox_mm(fp, grow=0.0):
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()) - OX - grow, pcbnew.ToMM(bb.GetTop()) - OY - grow,
            pcbnew.ToMM(bb.GetRight()) - OX + grow, pcbnew.ToMM(bb.GetBottom()) - OY + grow)


def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def main():
    comps, pin_net = netlist()
    order = creation_order()
    board = pcbnew.NewBoard(PCB_PATH)
    board.SetCopperLayerCount(COPPER_LAYERS)
    for lid in PLANE_LAYERS:
        board.SetLayerType(lid, pcbnew.LT_POWER)
        board.SetLayerName(lid, 'GND' if lid == PLANE_LAYERS[0] else 'GND2')

    # nets
    nets = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    # footprints
    fps = {}
    missing_pads = []
    for c in comps:
        if c['ref'].startswith('#'):
            continue
        fp = load_fp(c['fp'])
        fp.SetReference(c['ref'])
        fp.SetValue(c['value'])
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.6), MM(0.6)))
        fp.Reference().SetTextThickness(MM(0.1))
        fp.Value().SetVisible(False)
        board.Add(fp)
        pads_by_num = defaultdict(list)
        for pad in fp.Pads():
            pads_by_num[pad.GetNumber()].append(pad)
        for (ref, pin), net in pin_net.items():
            if ref != c['ref']:
                continue
            if pin not in pads_by_num:
                missing_pads.append(f'{ref}.{pin}')
                continue
            for pad in pads_by_num[pin]:
                pad.SetNet(nets[net])
        # mounting/shield pads: tie the shield to GND on connectors only.
        # (BGA balls also have letter names; balls that are NC in the schematic stay unconnected.)
        for num, pads in pads_by_num.items():
            if c['ref'].startswith('J') and not num.isdigit() and not pads[0].GetNetname():
                if 'GND' in nets and pads[0].GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                    for pad in pads:
                        pad.SetNet(nets['GND'])
        c['fpobj'] = fp
        fps[c['ref']] = c
    if missing_pads:
        sys.exit('pins not found on footprint: ' + ', '.join(missing_pads))

    # --- main parts ----------------------------------------------------------
    by_value = defaultdict(list)
    for ref in order:
        if ref in fps:
            by_value[fps[ref]['value']].append(ref)
    placed = {}
    rects = [(f'H{i}', (x - 3.7, y - 3.7, x + 3.7, y + 3.7)) for i, (x, y) in enumerate(HOLES, 1)]
    clashes = []
    for value, idx, x, y, how in FLOORPLAN:
        ref = by_value[value][idx]
        fp = fps[ref]['fpobj']
        if isinstance(how, str):
            mv = mouth_vector(fp)
            want = {'top': -90, 'bottom': 90, 'left': 180, 'right': 0}[how]   # outward direction angle (screen)
            have = math.degrees(math.atan2(mv[1], mv[0])) if mv else 90
            rot = (have - want) % 360
            rot = round(rot / 90) * 90 % 360
            fp.SetOrientationDegrees(rot)
            fp.SetPosition(P(x, y))
            l, t, r, b = bbox_mm(fp)
            dx = dy = 0
            if how == 'top':
                dy = EDGE_INSET - t
            elif how == 'bottom':
                dy = BH - EDGE_INSET - b
            elif how == 'left':
                dx = EDGE_INSET - l
            else:
                dx = BW - EDGE_INSET - r
            fp.SetPosition(P(x + dx, y + dy))
        else:
            fp.SetOrientationDegrees(how)
            fp.SetPosition(P(x, y))
        placed[ref] = fp
        grow = 1.6 if value == 'STM32H753IIK6' else 0.35
        bb = bbox_mm(fp, 0.0)
        for oref, orect in rects:
            if overlap(bb, orect):
                clashes.append(f'{ref} ({value}) {tuple(round(v, 1) for v in bb)} with {oref} {tuple(round(v, 1) for v in orect)}')
        rects.append((ref, bbox_mm(fp, grow)))

    if clashes:
        sys.exit('floor plan clashes:\n  ' + '\n  '.join(clashes))

    # --- passives: by net proximity ------------------------------------------
    net_members = defaultdict(set)
    for (ref, pin), net in pin_net.items():
        net_members[net].add(ref)
    sheet_of = {c['ref']: c['sheet'] for c in comps}

    def home(ref):
        score = defaultdict(float)
        my_nets = {n for (r, _), n in pin_net.items() if r == ref}
        for n in my_nets:
            w = 0.15 if n in RAIL_NETS else 1.0
            for other in net_members[n]:
                if other in placed and other != ref:
                    score[other] += w / max(1, len(net_members[n]) - 1) ** 0.5
        if score:
            best = max(score.items(), key=lambda kv: kv[1])
            if best[1] >= 0.3:
                return best[0]
        # rail nets only: the last main part created before it in the schematic
        i = order.index(ref)
        for prev in reversed(order[:i]):
            if prev in placed and sheet_of.get(prev) == sheet_of.get(ref):
                return prev
        return max(score.items(), key=lambda kv: kv[1])[0] if score else next(iter(placed))

    rest = [r for r in order if r in fps and r not in placed]
    # large parts first
    rest.sort(key=lambda r: -(lambda b: (b[2] - b[0]) * (b[3] - b[1]))(bbox_mm(fps[r]['fpobj'])))
    margin = 1.0
    for ref in rest:
        fp = fps[ref]['fpobj']
        h = home(ref)
        hb = dict(rects)[h]
        cx, cy = (hb[0] + hb[2]) / 2, (hb[1] + hb[3]) / 2
        fp.SetOrientationDegrees(0)
        fp.SetPosition(P(0, 0))
        l, t, r, b = bbox_mm(fp, 0.3)
        w, hgt = r - l, b - t
        ox, oy = -l, -t   # bbox top-left -> footprint origin offset
        best = None
        step = 0.5
        for ring in range(0, 120):
            cands = []
            rr = ring * step
            n = max(1, int(2 * math.pi * rr / step))
            for k in range(n):
                a = 2 * math.pi * k / n
                px = cx + (hb[2] - hb[0]) / 2 * math.cos(a) + rr * math.cos(a) - w / 2
                py = cy + (hb[3] - hb[1]) / 2 * math.sin(a) + rr * math.sin(a) - hgt / 2
                cands.append((px, py))
            for px, py in cands:
                rect = (px, py, px + w, py + hgt)
                if rect[0] < margin or rect[1] < margin or rect[2] > BW - margin or rect[3] > BH - margin:
                    continue
                if any(overlap(rect, o) for _, o in rects):
                    continue
                best = rect
                break
            if best:
                break
        if not best:
            sys.exit(f'no free spot for {ref}')
        fp.SetPosition(P(best[0] + ox, best[1] + oy))
        rects.append((ref, bbox_mm(fp, 0.3)))
        placed[ref] = fp

    # --- series resistors of the differential pair side by side --------------
    # The USB D+ resistor is placed right next to the D- resistor (keeps both line lengths equal).
    def ref_on_nets(a, b):
        for ref in placed:
            my = {n for (r, _), n in pin_net.items() if r == ref}
            if my == {a, b}:
                return ref
    for pos_nets, neg_nets in ((('USB_DP', 'USB_CONN_DP'), ('USB_DM', 'USB_CONN_DM')),):
        rp, rn = ref_on_nets(*pos_nets), ref_on_nets(*neg_nets)
        if not (rp and rn):
            continue
        fp = fps[rp]['fpobj']
        rects = [(r, b) for r, b in rects if r != rp]
        nb = dict(rects)[rn]
        nfp = fps[rn]['fpobj']
        fp.SetOrientationDegrees(nfp.GetOrientationDegrees())
        cx, cy = pcbnew.ToMM(nfp.GetPosition().x) - OX, pcbnew.ToMM(nfp.GetPosition().y) - OY
        done = False
        cands = sorted(((i * 0.25, j * 0.25) for i in range(-40, 41) for j in range(-40, 41) if i or j),
                       key=lambda d: (math.hypot(*d), abs(d[0])))     # nearest first, vertical neighbour first
        for dx, dy in cands:
            fp.SetPosition(P(cx + dx, cy + dy))
            bb = bbox_mm(fp, 0.3)
            if bb[0] < 1 or bb[1] < 1 or bb[2] > BW - 1 or bb[3] > BH - 1:
                continue
            if not any(overlap(bb, o) for _, o in rects):
                rects.append((rp, bb))
                done = True
                break
        if not done:
            sys.exit(f'{rp} could not be placed next to {rn}')

    # --- board outline, mounting holes ---------------------------------------
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(P(0, 0)); edge.SetEnd(P(BW, BH))
    edge.SetLayer(pcbnew.Edge_Cuts); edge.SetWidth(MM(0.1))
    board.Add(edge)
    holes = HOLES
    for i, (x, y) in enumerate(holes, 1):
        h = load_fp('MountingHole:MountingHole_3.2mm_M3_Pad_Via')
        h.SetReference(f'H{i}'); h.SetValue('M3')
        h.SetPosition(P(x, y))
        for pad in h.Pads():
            pad.SetNet(nets['GND'])
        board.Add(h)

    # --- GND planes (inner layers) -------------------------------------------
    for lid in PLANE_LAYERS:
        z = pcbnew.ZONE(board)
        z.SetLayer(lid)
        z.SetNet(nets['GND'])
        z.SetLocalClearance(MM(0.2))
        z.SetMinThickness(MM(0.15))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIsFilled(False)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((0.3, 0.3), (BW - 0.3, 0.3), (BW - 0.3, BH - 0.3), (0.3, BH - 0.3)):
            ol.Append(MM(OX + x), MM(OY + y))
        board.Add(z)

    # --- rules ---------------------------------------------------------------
    ds = board.GetDesignSettings()
    ds.m_MinClearance = MM(0.1)
    ds.m_TrackMinWidth = MM(0.1)
    ds.m_ViasMinSize = MM(0.3)          # BGA escape via 0.3/0.15 (standard 6+ layer process)
    ds.m_MinThroughDrill = MM(0.15)
    ds.m_ViasMinAnnularWidth = MM(0.075)
    ds.m_HoleClearance = MM(0.15)   # USB-C (J2) library footprint has 0.194 mm
    ds.m_HoleToHoleMin = MM(0.25)
    ds.m_CopperEdgeClearance = MM(0.3)
    ns = ds.m_NetSettings
    dflt = ns.m_DefaultNetClass
    dflt.SetClearance(MM(0.1)); dflt.SetTrackWidth(MM(0.1))
    dflt.SetViaDiameter(MM(0.4)); dflt.SetViaDrill(MM(0.2))
    pwr = pcbnew.NETCLASS('Power')
    pwr.SetClearance(MM(0.15)); pwr.SetTrackWidth(MM(0.4))
    pwr.SetViaDiameter(MM(0.6)); pwr.SetViaDrill(MM(0.3))
    ns.m_NetClasses['Power'] = pwr
    rail = pcbnew.NETCLASS('Rail')
    rail.SetClearance(MM(0.1)); rail.SetTrackWidth(MM(0.25))
    rail.SetViaDiameter(MM(0.45)); rail.SetViaDrill(MM(0.2))
    ns.m_NetClasses['Rail'] = rail
    assign = {}
    for name, ni in nets.items():
        if name in POWER_NETS_WIDE:
            cls = 'Power'
        elif name.startswith('+3V3') or name == 'GND' or name.startswith('FMU_VCAP'):
            cls = 'Rail'
        else:
            continue
        assign[name] = cls
    board.BuildConnectivity()
    board.Save(PCB_PATH)
    # KiCad 7 keeps netclass assignments in .kicad_pro: write the patterns there
    pro_path = os.path.splitext(PCB_PATH)[0] + '.kicad_pro'
    pro = json.load(open(pro_path))
    pro['net_settings']['netclass_patterns'] = [
        {'netclass': c, 'pattern': n} for n, c in sorted(assign.items())]
    with open(pro_path, 'w') as f:
        json.dump(pro, f, indent=2)
    print(f'{len(placed)} parts placed, {len(nets)} nets -> {os.path.relpath(PCB_PATH)}')


if __name__ == '__main__':
    main()
