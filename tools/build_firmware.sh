#!/usr/bin/env bash
# Builds the ArduPilot bootloader + Copter/Plane/Rover/Sub for TULPAR H7 and
# copies the outputs to firmware/ardupilot/TulparH7/bin/.
#
# Usage: tools/build_firmware.sh [ardupilot_dir] [vehicle...]
#   Without ardupilot_dir a full clone is made under ./build/ardupilot.
#   vehicle: copter plane rover sub (default: all)
#
# Requires: arm-none-eabi-gcc, python3 + empy pexpect future intelhex pyserial
#           pymavlink lxml (see ArduPilot's Tools/environment_install scripts).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BOARD=TulparH7
SRC="$ROOT/firmware/ardupilot/$BOARD"
AP="${1:-$ROOT/build/ardupilot}"
shift || true
VEHICLES=("$@"); [ ${#VEHICLES[@]} -eq 0 ] && VEHICLES=(copter plane rover sub)

if [ ! -d "$AP/.git" ]; then
  git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git "$AP"
fi
DST="$AP/libraries/AP_HAL_ChibiOS/hwdef/$BOARD"
mkdir -p "$DST"
cp "$SRC/hwdef.dat" "$SRC/hwdef-bl.dat" "$SRC/defaults.parm" "$DST/"

# ArduPilot is officially built with GCC 10. Newer GCC (13+) raises
# -Werror=address in ChibiOS hal_mac_lld.c; relax it only in that case.
WFLAGS=()
GCCMAJ="$(arm-none-eabi-gcc -dumpversion | cut -d. -f1)"
if [ "$GCCMAJ" -gt 10 ]; then
  MK="$AP/libraries/AP_HAL_ChibiOS/hwdef/common/chibios_board.mk"
  grep -q -- '-Wno-error=address' "$MK" || \
    sed -i 's/^\(CWARN *+\?= .*\)$/\1 -Wno-error=address/' "$MK"
  WFLAGS=(--disable-Werror)
  echo "(note: GCC $GCCMAJ detected, using -Wno-error=address and --disable-Werror)"
fi

cd "$AP"
Tools/scripts/build_bootloaders.py "$BOARD"
./waf configure --board "$BOARD" "${WFLAGS[@]}"
./waf "${VEHICLES[@]}"

OUT="$SRC/bin"; mkdir -p "$OUT"
cp "Tools/bootloaders/${BOARD}_bl.bin" "Tools/bootloaders/${BOARD}_bl.hex" "$OUT/"
for v in "${VEHICLES[@]}"; do
  case "$v" in copter) n=arducopter;; plane) n=arduplane;; rover) n=ardurover;; sub) n=ardusub;; *) continue;; esac
  cp "build/$BOARD/bin/$n.apj" "$OUT/"
done
(cd "$OUT" && sha256sum ${BOARD}_bl.bin ${BOARD}_bl.hex ardu*.apj > SHA256SUMS)
echo "OK: outputs in $OUT"
