#!/usr/bin/env bash
# Manufacturing files: Gerber + Excellon drill + pick&place + assembly BOM + layer PDFs.
# Output: hardware/fab/ (including the gerber zip)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PCB="$HERE/../kicad/tulpar.kicad_pcb"
FAB="$HERE/../fab"
rm -rf "$FAB"; mkdir -p "$FAB/gerber"

LAYERS="F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
kicad-cli pcb export gerbers --layers "$LAYERS" --subtract-soldermask \
  -o "$FAB/gerber/" "$PCB" >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th \
  --generate-map --map-format pdf -o "$FAB/gerber/" "$PCB" >/dev/null
kicad-cli pcb export pos --format csv --units mm --side both --use-drill-file-origin \
  -o "$FAB/tulpar_pos.csv" "$PCB" >/dev/null
python3 "$HERE/assembly_bom.py" "$PCB" "$FAB/tulpar_bom_assembly.csv" >/dev/null
cp "$HERE/../MANUFACTURING_NOTES.md" "$FAB/gerber/"
(cd "$FAB/gerber" && zip -q -r ../tulpar_gerber.zip .)

# Review PDFs (one per layer)
for L in F.Cu In1.Cu In2.Cu In3.Cu In4.Cu In5.Cu In6.Cu B.Cu; do
  kicad-cli pcb export pdf --layers "$L,Edge.Cuts" -o "$FAB/pdf_${L/./_}.pdf" "$PCB" >/dev/null
done
ls "$FAB" "$FAB/gerber"
