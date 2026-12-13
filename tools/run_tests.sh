#!/usr/bin/env bash
# TULPAR H7 test paketi.
#   tools/run_tests.sh                 # tasarım + üretim + firmware dosya testleri (KiCad 7 gerekir)
#   tools/run_tests.sh <ardupilot>     # + SITL'de varsayılan parametre ve kalkış testi
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
rc=0
echo "== Tasarım, PCB, üretim, 3D ve firmware testleri"
python3 -m unittest -v tests/test_tulpar.py 2>&1 | grep -v "swig/python detected"
[ "${PIPESTATUS[0]}" -eq 0 ] || rc=1
echo
echo "== Sinyal bütünlüğü raporu"
python3 hardware/pcbgen/si_report.py 2>/dev/null || rc=1
if [ $# -ge 1 ]; then
  echo
  echo "== ArduPilot SITL"
  python3 tools/sitl_test.py "$1" || rc=1
fi
echo
[ $rc -eq 0 ] && echo "SONUÇ: TÜM TESTLER GEÇTİ" || echo "SONUÇ: BAŞARISIZ TEST VAR"
exit $rc
