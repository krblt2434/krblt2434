#!/usr/bin/env python3
"""TULPAR H7 otomatik test paketi.

    python3 -m unittest -v tests/test_tulpar.py      (veya tools/run_tests.sh)

Gerekenler: KiCad 7 (kicad-cli + pcbnew Python modülü). ArduPilot gerekmez.
Testler fiziksel kart testinin yerini tutmaz; tasarım dosyalarının kendi
içinde tutarlı, kurallara uygun ve üretime gönderilebilir olduğunu denetler.
Kart geldikten sonraki testler: docs/07-test-ve-dogrulama.md.
"""
import base64
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
HW = os.path.join(ROOT, 'hardware')
KICAD = os.path.join(HW, 'kicad')
PCB = os.path.join(KICAD, 'tulpar.kicad_pcb')
FAB = os.path.join(HW, 'fab')
FW = os.path.join(ROOT, 'firmware', 'ardupilot', 'TulparH7')
sys.path.insert(0, os.path.join(HW, 'pcbgen'))

import pcbnew  # noqa: E402

BOARD_W, BOARD_H = 116.0, 86.0
_board = None


def board():
    global _board
    if _board is None:
        _board = pcbnew.LoadBoard(PCB)
        _board.BuildConnectivity()
    return _board


def fp_by_value(value):
    return [f for f in board().GetFootprints() if f.GetValue() == value]


def dist(a, b):
    return math.hypot(pcbnew.ToMM(a.x - b.x), pcbnew.ToMM(a.y - b.y))


class Sematik(unittest.TestCase):
    def test_elektriksel_denetim(self):
        r = subprocess.run([sys.executable, os.path.join(HW, 'schgen', 'check.py')],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('TAMAM', r.stdout)


class PcbSematikUyumu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_pcb
        cls.comps, cls.pin_net = build_pcb.netlist()

    def test_tum_parcalar_kartta(self):
        refs_sch = {c['ref'] for c in self.comps if c['fp']}
        refs_pcb = {f.GetReference() for f in board().GetFootprints()}
        self.assertEqual(sorted(refs_sch - refs_pcb), [], 'kartta olmayan parçalar')

    def test_ayak_izleri_ayni(self):
        fp_pcb = {f.GetReference(): f.GetFPIDAsString() for f in board().GetFootprints()}
        bad = [(c['ref'], c['fp'], fp_pcb.get(c['ref'])) for c in self.comps
               if c['fp'] and fp_pcb.get(c['ref']) and fp_pcb[c['ref']] != c['fp']]
        self.assertEqual(bad, [])

    def test_ped_aglari_sematikle_ayni(self):
        bad = []
        for f in board().GetFootprints():
            ref = f.GetReference()
            for p in f.Pads():
                if not p.GetName():
                    continue
                want = self.pin_net.get((ref, p.GetName()), '')
                got = p.GetNetname()
                if ref.startswith('H'):          # montaj delikleri bilerek GND
                    continue
                if ref.startswith('J') and not p.GetName().isdigit() and want == '' and got == 'GND':
                    continue                     # konnektör kalkan/montaj pedleri bilerek GND
                if want != got and not (want == '' and got.startswith('unconnected')):
                    bad.append(f'{ref}.{p.GetName()}: şematik={want!r} kart={got!r}')
        self.assertEqual(bad, [], '\n'.join(bad[:20]))


class PcbKurallari(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rep = os.path.join(tempfile.mkdtemp(), 'drc.txt')
        pcbnew.WriteDRCReport(board(), rep, pcbnew.EDA_UNITS_MILLIMETRES, True)
        cls.drc = open(rep, encoding='utf-8').read()

    def test_drc_hata_yok(self):
        blocks = re.split(r'\n(?=\[)', self.drc)
        errors = [b.splitlines()[0] for b in blocks
                  if 'Severity: error' in b and not b.startswith('[unconnected_items]')]
        self.assertEqual(errors, [], '\n'.join(errors[:15]))

    def test_baglanmamis_yok(self):
        self.assertEqual(board().GetConnectivity().GetUnconnectedCount(False), 0)
        self.assertNotIn('[unconnected_items]', self.drc)

    def test_kart_boyutu_ve_katman(self):
        bb = board().GetBoardEdgesBoundingBox()
        self.assertAlmostEqual(pcbnew.ToMM(bb.GetWidth()), BOARD_W, delta=0.2)
        self.assertAlmostEqual(pcbnew.ToMM(bb.GetHeight()), BOARD_H, delta=0.2)
        self.assertEqual(board().GetCopperLayerCount(), 8)

    def test_gnd_duzlemleri(self):
        planes = [z for z in board().Zones() if z.GetNetname() == 'GND' and not z.GetIsRuleArea()]
        self.assertGreaterEqual(len(planes), 4)     # 2 iç düzlem + 2 dış döküm
        for z in planes:
            self.assertTrue(z.IsFilled(), board().GetLayerName(z.GetLayer()))


class Yerlesim(unittest.TestCase):
    """Bölüm 6.3 yerleşim kuralları."""

    def test_kristal_fmuya_yakin(self):
        y1 = fp_by_value('16MHz ±10ppm')[0]
        u1 = board().FindFootprintByReference('U1')
        osc = [p for p in u1.Pads() if p.GetNetname() == 'FMU_OSC_IN'
               or p.GetNetname().endswith('OSC_IN')]
        self.assertTrue(osc, 'OSC_IN pedi bulunamadı')
        self.assertLess(dist(y1.GetPosition(), osc[0].GetPosition()), 5.0)

    def test_pusula_manyetik_kaynaklardan_uzak(self):
        # RM3100'ün algılayıcıları üç bobindir (Sen-XY-f x2, Sen-Z-f)
        coils = fp_by_value('Sen-XY-f') + fp_by_value('Sen-Z-f')
        self.assertEqual(len(coils), 3)
        heater = [f for f in board().GetFootprints()
                  if any(p.GetNetname() == 'HEATER_D' for p in f.Pads()) and f.GetReference().startswith('Q')]
        self.assertTrue(heater)
        buck = fp_by_value('22uH 2A')
        self.assertEqual(len(buck), 1)
        for c in coils:
            for f in heater + buck:
                self.assertGreaterEqual(dist(c.GetPosition(), f.GetPosition()), 15.0,
                                        f'{c.GetReference()} - {f.GetReference()}')

    def test_pusula_bobin_yonleri(self):
        """RM3100 kılavuzu şekil 4-4 (NED): X bobini kartın x ekseninde, Y bobini y ekseninde;
        her bobinin 1. pedi DRVP (Z'de DRVN, kutup işareti) düğümüne bağlı."""
        xy = sorted(fp_by_value('Sen-XY-f'), key=lambda f: f.GetReference())
        nets = {f.GetReference(): {p.GetNumber(): p.GetNetname() for p in f.Pads() if p.GetNumber()} for f in xy}
        by_axis = {}
        for f in xy:
            n1 = nets[f.GetReference()]['1']
            by_axis[n1[4]] = f
            self.assertTrue(n1.endswith('P') and nets[f.GetReference()]['2'].endswith('N'))
        self.assertEqual(set(by_axis), {'X', 'Y'})

        def pads12(f):
            d = {p.GetNumber(): p.GetPosition() for p in f.Pads() if p.GetNumber()}
            return d['1'], d['2']
        a, b = pads12(by_axis['X'])          # X: 1. ped arkada (-x), 2. ped önde (+x)
        self.assertLess(a.x, b.x)
        self.assertEqual(a.y, b.y)
        a, b = pads12(by_axis['Y'])          # Y: 1. ped solda (kart görünüşünde -y), 2. ped sağda
        self.assertLess(a.y, b.y)
        self.assertEqual(a.x, b.x)
        z = fp_by_value('Sen-Z-f')[0]
        zn = {p.GetNumber(): p.GetNetname() for p in z.Pads() if p.GetNumber()}
        self.assertEqual((zn['1'], zn['2']), ('MAG_ZN', 'MAG_ZP'))

    def test_barometreler_ayri(self):
        a = fp_by_value('ICP-20100')[0].GetPosition()
        b = fp_by_value('BMP581')[0].GetPosition()
        self.assertGreaterEqual(dist(a, b), 30.0)


class SinyalButunlugu(unittest.TestCase):
    def test_cift_ve_grup_uzunluklari(self):
        import si_report
        ok, text = si_report.report(PCB)
        self.assertTrue(ok, '\n' + text)


def gerber_extents(path):
    xs, ys = [], []
    for m in re.finditer(r'^X(-?\d+)Y(-?\d+)D0[123]\*', open(path).read(), re.M):
        xs.append(int(m.group(1)) / 1e6); ys.append(int(m.group(2)) / 1e6)
    return max(xs) - min(xs), max(ys) - min(ys)


class UretimDosyalari(unittest.TestCase):
    LAYERS = ['F_Cu.gtl', 'GND.g2', 'In2_Cu.g3', 'In3_Cu.g4', 'In4_Cu.g5', 'In5_Cu.g6',
              'GND2.g7', 'B_Cu.gbl', 'F_Mask.gts', 'B_Mask.gbs', 'F_Paste.gtp',
              'F_Silkscreen.gto', 'B_Silkscreen.gbo', 'Edge_Cuts.gm1']

    def test_gerberler_tam_ve_gecerli(self):
        for name in self.LAYERS:
            p = os.path.join(FAB, 'gerber', 'tulpar-' + name)
            self.assertTrue(os.path.exists(p), p)
            txt = open(p).read()
            self.assertIn('%FSLAX46Y46*%', txt, name)
            self.assertTrue(txt.rstrip().endswith('M02*'), name)

    def test_kenar_olculeri(self):
        w, h = gerber_extents(os.path.join(FAB, 'gerber', 'tulpar-Edge_Cuts.gm1'))
        self.assertAlmostEqual(w, BOARD_W, delta=0.2)
        self.assertAlmostEqual(h, BOARD_H, delta=0.2)

    def test_gerberler_guncel(self):
        """Gerber'ler mevcut karttan üretilmiş olmalı (tarih satırları hariç)."""
        tmp = tempfile.mkdtemp()
        for layer, name in (('F.Cu', 'F_Cu.gtl'), ('In3.Cu', 'In3_Cu.g4'), ('B.Cu', 'B_Cu.gbl')):
            subprocess.run(['kicad-cli', 'pcb', 'export', 'gerbers', '--layers', layer,
                            '--subtract-soldermask', '-o', tmp + '/', PCB],
                           check=True, capture_output=True)
            clean = lambda t: [l for l in t.splitlines() if 'Date' not in l and 'date' not in l]
            new = clean(open(os.path.join(tmp, 'tulpar-' + name)).read())
            old = clean(open(os.path.join(FAB, 'gerber', 'tulpar-' + name)).read())
            self.assertEqual(new, old, name + ' eski: export_fab.sh çalıştırın')

    def test_delik_sayisi_kartla_ayni(self):
        txt = open(os.path.join(FAB, 'gerber', 'tulpar-PTH.drl')).read()
        body = txt.split('%', 1)[1]
        hits = len(re.findall(r'^X-?[\d.]+Y-?[\d.]+$', body, re.M))
        slots = len(re.findall(r'^X-?[\d.]+Y-?[\d.]+G85', body, re.M))
        vias = sum(1 for t in board().Tracks() if t.GetClass() == 'PCB_VIA')
        pth = sum(1 for p in board().GetPads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH)
        self.assertEqual(hits + slots, vias + pth)

    def test_zip_icerigi(self):
        with zipfile.ZipFile(os.path.join(FAB, 'tulpar_gerber.zip')) as z:
            names = set(z.namelist())
        for n in self.LAYERS + ['PTH.drl', 'NPTH.drl']:
            self.assertIn('tulpar-' + n, names)

    def test_dizgi_dosyasi_ve_bom(self):
        import csv
        pos = {r['Ref']: r for r in csv.DictReader(open(os.path.join(FAB, 'tulpar_pos.csv')))}
        smd = {f.GetReference() for f in board().GetFootprints()
               if f.GetAttributes() & pcbnew.FP_SMD and not f.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES}
        self.assertEqual(sorted(smd - set(pos)), [], 'dizgi dosyasında olmayan SMD parça')
        bom_refs = set()
        for r in csv.DictReader(open(os.path.join(KICAD, 'bom_sematik.csv'), encoding='utf-8')):
            bom_refs |= set(r['Referanslar'].split())
        self.assertEqual(sorted(set(pos) - bom_refs), [], 'BOM dışı parça')
        for ref, r in pos.items():
            self.assertEqual(r['Val'], board().FindFootprintByReference(ref).GetValue(), ref)


    def test_montaj_bom(self):
        """Montaj BOM'u kartı eksiksiz kapsar; kondansatör gerilimleri ağa uygundur."""
        import csv
        rows = list(csv.DictReader(open(os.path.join(FAB, 'tulpar_bom_montaj.csv'), encoding='utf-8')))
        refs = [r for row in rows for r in row['Referanslar'].split()]
        self.assertEqual(len(refs), len(set(refs)), 'BOM\'da tekrar eden referans')
        fps = {f.GetReference() for f in board().GetFootprints()}
        self.assertEqual(sorted(fps ^ set(refs)), [], 'BOM ile kart farklı')
        volt = {r: row['Gerilim_min'] for row in rows for r in row['Referanslar'].split()}

        def v(s):
            return float(s.rstrip('V').replace('k', '')) * (1000 if 'k' in s else 1)
        for f in board().GetFootprints():
            ref = f.GetReference()
            if not ref.startswith('C'):
                continue
            nets = {p.GetNetname() for p in f.Pads()}
            self.assertTrue(volt[ref], ref + ' gerilim değeri yok')
            if 'VBAT3' in nets:
                self.assertGreaterEqual(v(volt[ref]), 100, ref)
            if nets & {'VDD_5V_IN', '+5V_HIPOWER', '+5V_PERIPH'}:
                self.assertGreaterEqual(v(volt[ref]), 10, ref)

    def test_uretim_notlari_pakette(self):
        with zipfile.ZipFile(os.path.join(FAB, 'tulpar_gerber.zip')) as z:
            self.assertIn('URETIM_NOTLARI.md', z.namelist())


class Model3D(unittest.TestCase):
    def test_glb_gecerli(self):
        data = open(os.path.join(HW, '3d', 'tulpar.glb'), 'rb').read()
        self.assertEqual(data[:4], b'glTF')
        self.assertEqual(int.from_bytes(data[8:12], 'little'), len(data))


class Firmware(unittest.TestCase):
    BIN = os.path.join(FW, 'bin')

    def test_ozetler(self):
        for line in open(os.path.join(self.BIN, 'SHA256SUMS')):
            h, name = line.split()
            got = hashlib.sha256(open(os.path.join(self.BIN, name), 'rb').read()).hexdigest()
            self.assertEqual(got, h, name)

    def test_apj_dosyalari(self):
        # ArduPilot ROMFS dosyaları ham deflate ile gömer (Tools/ardupilotwaf/embed.py).
        # Depodaki defaults.parm aynı ayarlarla sıkıştırılınca imajda birebir bulunmalı.
        src = open(os.path.join(FW, 'defaults.parm'), 'rb').read()
        z = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=-15, memLevel=9)
        packed = z.compress(src) + z.flush()
        for v in ('arducopter', 'arduplane', 'ardurover', 'ardusub'):
            d = json.load(open(os.path.join(self.BIN, v + '.apj')))
            self.assertEqual(d['board_id'], 7300, v)
            self.assertEqual(d['summary'], 'TulparH7', v)
            img = zlib.decompress(base64.b64decode(d['image']))
            self.assertEqual(len(img), d['image_size'], v)
            self.assertLessEqual(d['image_size'], d['flash_total'], v)
            # Vektör tablosu: ilk kelime RAM'de yığın, ikincisi flash'ta reset vektörü
            sp, reset = int.from_bytes(img[0:4], 'little'), int.from_bytes(img[4:8], 'little')
            self.assertTrue(0x20000000 <= sp < 0x24100000, hex(sp))
            self.assertTrue(0x08000000 <= reset < 0x08200000, hex(reset))
            self.assertNotEqual(img.find(packed), -1, f'{v}: imajdaki defaults.parm depodakiyle aynı değil')

    def test_bootloader(self):
        bl = open(os.path.join(self.BIN, 'TulparH7_bl.bin'), 'rb').read()
        self.assertLessEqual(len(bl), 128 * 1024)
        reset = int.from_bytes(bl[4:8], 'little')
        self.assertTrue(0x08000000 <= reset < 0x08020000, hex(reset))


if __name__ == '__main__':
    unittest.main(verbosity=2)
