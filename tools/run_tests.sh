#!/usr/bin/env bash
# TULPAR H7 test suite.
#   tools/run_tests.sh                 # design + manufacturing + firmware file tests (needs KiCad 7)
#   tools/run_tests.sh <ardupilot>     # + default parameter and takeoff test in SITL
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
rc=0
echo "== Design, PCB, manufacturing, 3D and firmware tests"
python3 -m unittest -v tests/test_tulpar.py 2>&1 | grep -v "swig/python detected"
[ "${PIPESTATUS[0]}" -eq 0 ] || rc=1
echo
echo "== Signal integrity report"
python3 hardware/pcbgen/si_report.py 2>/dev/null || rc=1
if [ $# -ge 1 ]; then
  echo
  echo "== ArduPilot SITL"
  python3 tools/sitl_test.py "$1" || rc=1
fi
echo
[ $rc -eq 0 ] && echo "RESULT: ALL TESTS PASSED" || echo "RESULT: SOME TESTS FAILED"
exit $rc
