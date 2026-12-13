#!/usr/bin/env bash
# Validates the TULPAR H7 hwdef files with ArduPilot's own hwdef processor.
# Usage: tools/validate_hwdef.sh [ardupilot_dir]
# Without a directory, the required part of ArduPilot is cloned (sparse) into a temp dir.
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
# A real build embeds the bootloader binary; placeholder for validation only
BL="$AP/Tools/bootloaders/TulparH7_bl.bin"
if [ ! -f "$BL" ]; then mkdir -p "$(dirname "$BL")"; : > "$BL"; echo "(note: $BL created as a placeholder)"; fi
echo "== Bootloader hwdef =="
python3 "$SCRIPT" --quiet --bootloader -D "$OUT/bl" "$BOARD_DIR/hwdef-bl.dat"
echo "== Application (firmware) hwdef =="
python3 "$SCRIPT" --quiet -D "$OUT/fw" --params "$BOARD_DIR/defaults.parm" "$BOARD_DIR/hwdef.dat"
echo "Generated headers: $OUT/fw/hwdef.h  $OUT/bl/hwdef.h"
echo "OK: both hwdef files processed without errors."
