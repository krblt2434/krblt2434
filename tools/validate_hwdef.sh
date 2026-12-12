#!/usr/bin/env bash
# TULPAR H7 hwdef dosyalarini ArduPilot'un kendi hwdef islemcisiyle dogrular.
# Kullanim: tools/validate_hwdef.sh [ardupilot_dizini]
# Dizin verilmezse ArduPilot'un gerekli kismi gecici bir dizine (sparse) klonlanir.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BOARD_DIR="$ROOT/firmware/ardupilot/TulparH7"
AP="${1:-}"
if [ -z "$AP" ]; then
  AP="$(mktemp -d)/ardupilot"
  git clone --depth 1 --filter=blob:none --sparse https://github.com/ArduPilot/ardupilot.git "$AP"
  git -C "$AP" sparse-checkout set --no-cone \
    /libraries/AP_HAL/hwdef/ /libraries/AP_HAL_ChibiOS/hwdef/scripts/ \
    /libraries/AP_HAL_ChibiOS/hwdef/common/ /Tools/AP_Bootloader/board_types.txt /Tools/IO_Firmware/
fi
SCRIPT="$AP/libraries/AP_HAL_ChibiOS/hwdef/scripts/chibios_hwdef.py"
OUT="$(mktemp -d)"; mkdir -p "$OUT/fw" "$OUT/bl"
# Gercek derlemede bootloader ikilisi gomulur; yalnizca dogrulama icin yer tutucu
BL="$AP/Tools/bootloaders/TulparH7_bl.bin"
if [ ! -f "$BL" ]; then mkdir -p "$(dirname "$BL")"; : > "$BL"; echo "(not: $BL yer tutucu olarak olusturuldu)"; fi
echo "== Bootloader hwdef =="
python3 "$SCRIPT" --quiet --bootloader -D "$OUT/bl" "$BOARD_DIR/hwdef-bl.dat"
echo "== Uygulama (firmware) hwdef =="
python3 "$SCRIPT" --quiet -D "$OUT/fw" --params "$BOARD_DIR/defaults.parm" "$BOARD_DIR/hwdef.dat"
echo "Uretilen basliklar: $OUT/fw/hwdef.h  $OUT/bl/hwdef.h"
echo "TAMAM: her iki hwdef dosyasi da hatasiz islendi."
