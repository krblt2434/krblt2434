#!/usr/bin/env python3
"""TULPAR varsayılan parametrelerinin ArduPilot SITL ile duman testi.

1. ArduCopter SITL'i TULPAR'ın defaults.parm dosyasıyla başlatır.
2. Her varsayılan parametrenin yüklendiğini ve değerinin doğru olduğunu denetler
   (adı yanlış ya da bu sürümde olmayan parametre testi düşürür).
3. Varsayılanlarla kalkış öncesi denetimlerin geçtiğini, aracın arm olup 10 m'ye
   kalktığını ve indiğini doğrular.

Kartın kendisine özgü donanım parametreleri (NET_*, CAN_P*, BRD_HEAT_TARG …)
SITL'de de vardır. Değerleri yüklenir ama donanım davranışı burada sınanmaz.

    python3 tools/sitl_test.py <ardupilot kökü>   (önce: ./waf configure --board sitl && ./waf copter)
"""
import os
import subprocess
import sys
import tempfile
import time

from pymavlink import mavutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DEFAULTS = os.path.join(ROOT, 'firmware', 'ardupilot', 'TulparH7', 'defaults.parm')


def load_defaults():
    out = {}
    for line in open(DEFAULTS):
        line = line.split('#', 1)[0].strip()
        if line:
            k, v = line.replace(',', ' ').split()[:2]
            out[k] = float(v)
    return out


def wait_msg(m, typ, cond=lambda x: True, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        msg = m.recv_match(type=typ, blocking=True, timeout=1)
        if msg and cond(msg):
            return msg
    raise TimeoutError(typ)


def main(ap):
    exe = os.path.join(ap, 'build', 'sitl', 'bin', 'arducopter')
    copter_parm = os.path.join(ap, 'Tools', 'autotest', 'default_params', 'copter.parm')
    wd = tempfile.mkdtemp()
    proc = subprocess.Popen([exe, '--model', 'quad', '--speedup', '5', '-I0', '--home',
                             '39.9208,32.8541,938,0', '--defaults', f'{copter_parm},{DEFAULTS}'],
                            cwd=wd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    results = []
    try:
        m = None
        for _ in range(30):
            try:
                m = mavutil.mavlink_connection('tcp:127.0.0.1:5760', source_system=255)
                break
            except OSError:
                time.sleep(1)
        m.wait_heartbeat(timeout=60)

        want = load_defaults()
        got = {}
        m.mav.param_request_list_send(m.target_system, m.target_component)
        last = time.time()
        while time.time() - last < 5:
            msg = m.recv_match(type='PARAM_VALUE', blocking=True, timeout=1)
            if msg:
                got[msg.param_id] = msg.param_value
                last = time.time()
        bad = []
        for k, v in want.items():
            if k not in got:
                bad.append(f'{k}: SITL\'de yok')
            elif abs(got[k] - v) > 1e-3:
                bad.append(f'{k}: beklenen {v}, okunan {got[k]}')
        results.append(('Varsayılan parametreler yüklendi', not bad, f'{len(want)} parametre; ' + '; '.join(bad)))

        # Kalkış: GUIDED, arm, 10 m, LAND
        m.mav.request_data_stream_send(m.target_system, m.target_component,
                                       mavutil.mavlink.MAV_DATA_STREAM_ALL, 5, 1)
        armed = False
        end = time.time() + 120
        while time.time() < end and not armed:
            m.set_mode('GUIDED')
            m.arducopter_arm()
            try:
                wait_msg(m, 'HEARTBEAT', lambda h: h.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED, 5)
                armed = True
            except TimeoutError:
                time.sleep(2)
        results.append(('Kalkış öncesi denetimler geçti, arm oldu', armed, ''))
        if armed:
            m.mav.command_long_send(m.target_system, m.target_component,
                                    mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 0, 10)
            try:
                pos = wait_msg(m, 'GLOBAL_POSITION_INT', lambda p: p.relative_alt > 9000, 60)
                results.append(('10 m kalkış', True, f'{pos.relative_alt / 1000:.1f} m'))
            except TimeoutError:
                results.append(('10 m kalkış', False, 'yükseklik ulaşılamadı'))
            m.set_mode('LAND')
            try:
                wait_msg(m, 'HEARTBEAT',
                         lambda h: not h.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED, 120)
                results.append(('İniş ve disarm', True, ''))
            except TimeoutError:
                results.append(('İniş ve disarm', False, ''))
    finally:
        proc.terminate()
        proc.wait(timeout=10)

    ok = True
    for name, passed, note in results:
        ok &= passed
        print(f'{"GEÇTİ " if passed else "KALDI "} {name}  {note}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
