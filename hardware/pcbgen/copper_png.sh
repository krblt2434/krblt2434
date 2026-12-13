#!/usr/bin/env bash
# Routing images: coloured SVG of the signal layers -> PNG (via Chromium).
#   copper_png.sh <output folder>
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PCB="$HERE/../kicad/tulpar.kicad_pcb"
OUT="${1:-$HERE/../../docs/img}"; mkdir -p "$OUT"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
# Temporary copy without the outer-layer GND pours, for the routing view
python3 - "$PCB" "$TMP/nozone.kicad_pcb" <<'PY' 2>/dev/null
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for z in [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]:
    b.Remove(z)
b.Save(sys.argv[2])
PY
kicad-cli pcb export svg --page-size-mode 2 --exclude-drawing-sheet \
  -l "B.Cu,In5.Cu,In4.Cu,In3.Cu,In2.Cu,F.Cu,Edge.Cuts" -o "$TMP/signal.svg" "$TMP/nozone.kicad_pcb" >/dev/null
kicad-cli pcb export svg --page-size-mode 2 --exclude-drawing-sheet \
  -l "F.Cu,F.SilkS,Edge.Cuts" -o "$TMP/top.svg" "$PCB" >/dev/null
node - "$TMP" "$OUT" <<'JS'
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [tmp, out] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 2000, height: 1500 }, deviceScaleFactor: 1 });
  for (const [src, dst] of [['signal.svg', 'tulpar_routing.png'], ['top.svg', 'tulpar_top_copper.png']]) {
    const svg = fs.readFileSync(path.join(tmp, src), 'utf8');
    await p.setContent(`<html><body style="margin:0;background:#101418">
      <div style="width:2000px">${svg}</div></body></html>`);
    await p.evaluate(() => { const s = document.querySelector('svg');
      s.setAttribute('width', '2000'); s.removeAttribute('height'); });
    const el = await p.$('svg');
    await el.screenshot({ path: path.join(out, dst) });
    console.log('written', dst);
  }
  await b.close();
})();
JS
