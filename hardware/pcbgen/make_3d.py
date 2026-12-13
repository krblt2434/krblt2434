#!/usr/bin/env python3
"""TULPAR H7 3D view generator.

1. Exports STEP including component models with kicad-cli.
2. Converts the STEP to GLB with OpenCascade (step2glb.py, OCC_PYTHON interpreter).
3. Generates a copper + solder mask + silkscreen texture for the top/bottom side
   (the STEP has no tracks/copper; the texture is laid over the board).

Outputs: hardware/3d/tulpar.glb, top.png, bottom.png
    OCC_PYTHON=/path/venv/bin/python python3 make_3d.py
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, '..', 'kicad')
OUT = os.path.join(HERE, '..', '3d')
PCB = os.path.join(KICAD, 'tulpar.kicad_pcb')
DPI = 400                       # ~0.064 mm/pixel

MASK = np.array([18, 74, 44])       # dark green solder mask
MASK_CU = np.array([38, 112, 66])   # copper under mask
GOLD = np.array([214, 172, 92])     # exposed ENIG copper
FR4 = np.array([176, 160, 112])     # mask opening, no copper
SILK = np.array([240, 240, 235])
HOLE = np.array([12, 12, 12])


def layer_png(tmp, layers, name, mirror=False):
    pdf = os.path.join(tmp, name + '.pdf')
    cmd = ['kicad-cli', 'pcb', 'export', 'pdf', '--black-and-white',
           '--layers', layers, '-o', pdf, PCB]
    if mirror:
        cmd.insert(4, '--mirror')
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['pdftoppm', '-r', str(DPI), '-gray', '-png', '-singlefile',
                    pdf, os.path.join(tmp, name)], check=True)
    a = np.asarray(Image.open(os.path.join(tmp, name + '.png')).convert('L'))
    return a < 128                    # True = drawn


def side_texture(tmp, s, mirror):
    edge = layer_png(tmp, 'Edge.Cuts', s + 'edge', mirror)
    ys, xs = np.nonzero(edge)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    crop = lambda a: a[y0:y1 + 1, x0:x1 + 1]
    cu = crop(layer_png(tmp, f'{s}.Cu', s + 'cu', mirror))
    # holes: drawn with copper in their real shape; their inside stays white
    opening = crop(layer_png(tmp, f'{s}.Mask', s + 'mask', mirror))
    silk = crop(layer_png(tmp, f'{s}.SilkS', s + 'silk', mirror))
    img = np.empty(cu.shape + (3,), np.uint8)
    img[:] = MASK
    img[cu] = MASK_CU
    img[opening & ~cu] = FR4
    img[opening & cu] = GOLD
    img[silk & ~opening] = SILK
    return Image.fromarray(img)


def main():
    os.makedirs(OUT, exist_ok=True)
    occ = os.environ.get('OCC_PYTHON')
    env = dict(os.environ, KICAD7_3DMODEL_DIR='/usr/share/kicad/3dmodels')
    with tempfile.TemporaryDirectory() as tmp:
        step = os.path.join(tmp, 'tulpar.step')
        subprocess.run(['kicad-cli', 'pcb', 'export', 'step', '--subst-models', '-f',
                        '-o', step, PCB], check=True, env=env, stdout=subprocess.DEVNULL)
        if occ:
            subprocess.run([occ, os.path.join(HERE, 'step2glb.py'), step,
                            os.path.join(OUT, 'tulpar.glb'), '0.05'], check=True)
        else:
            print('no OCC_PYTHON: GLB skipped', file=sys.stderr)
        for s, mirror, fn in (('F', False, 'top.png'), ('B', True, 'bottom.png')):
            im = side_texture(tmp, s, mirror)
            im.save(os.path.join(OUT, fn), optimize=True)
            print(fn, im.size)


if __name__ == '__main__':
    main()
