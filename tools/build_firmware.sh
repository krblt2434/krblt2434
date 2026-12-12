#!/usr/bin/env bash
# TULPAR H7 icin ArduPilot bootloader + Copter/Plane/Rover/Sub derler ve
# ciktilari firmware/ardupilot/TulparH7/bin/ altina kopyalar.
#
# Kullanim: tools/build_firmware.sh [ardupilot_dizini] [arac...]
#   ardupilot_dizini verilmezse ./build/ardupilot altina tam klon yapilir.
#   arac: copter plane rover sub (varsayilan: hepsi)
#
# Gereken: arm-none-eabi-gcc, python3 + empy pexpect future intelhex pyserial
#          pymavlink lxml (ArduPilot'un Tools/environment_install betiklerine bakin).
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

# ArduPilot resmi olarak GCC 10 ile derlenir. Daha yeni GCC (13+) ChibiOS
# hal_mac_lld.c icinde -Werror=address uyarisi verir; yalnizca o durumda gevset.
WFLAGS=()
GCCMAJ="$(arm-none-eabi-gcc -dumpversion | cut -d. -f1)"
if [ "$GCCMAJ" -gt 10 ]; then
  MK="$AP/libraries/AP_HAL_ChibiOS/hwdef/common/chibios_board.mk"
  grep -q -- '-Wno-error=address' "$MK" || \
    sed -i 's/^\(CWARN *+\?= .*\)$/\1 -Wno-error=address/' "$MK"
  WFLAGS=(--disable-Werror)
  echo "(not: GCC $GCCMAJ algilandi, -Wno-error=address ve --disable-Werror kullaniliyor)"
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
echo "TAMAM: ciktilar $OUT"
