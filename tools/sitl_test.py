#!/usr/bin/env python3
"""Smoke test of the TULPAR default parameters with ArduPilot SITL.

1. Starts ArduCopter SITL with the TULPAR defaults.parm file.
2. Checks that every default parameter is loaded with the right value
   (a misspelled parameter, or one missing in this version, fails the test).
3. Verifies that pre-arm checks pass with the defaults and that the vehicle arms,
   takes off to 10 m and lands.

The board's hardware-specific parameters (NET_*, CAN_P*, BRD_HEAT_TARG …)
exist in SITL too. Their values are loaded but hardware behaviour is not tested here.

    python3 tools/sitl_test.py <ardupilot root>   (first: ./waf configure --board sitl && ./waf copter)
"""
import os
import subprocess
import sys
import tempfile
import time

from pymavlink import mavutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DEFAULTS = os.path.join(ROOT, 'firmware', 'ardupilot', 'TulparH7', 'defaults.parm')

# Board-specific parameters missing or behaving differently in SITL (per the ArduPilot source)
HW_ONLY = {
    'NET_DHCP': 'AP_NETWORKING_DHCP_AVAILABLE: ChibiOS networking stack only',
    'NET_IPADDR0': 'AP_NETWORKING_CONTROLS_HOST_IP_SETTINGS_ENABLED: ChibiOS only',
    'NET_IPADDR1': 'same', 'NET_IPADDR2': 'same', 'NET_IPADDR3': 'same', 'NET_NETMASK': 'same',
    'BRD_HEAT_TARG': 'HAL_HAVE_IMU_HEATER: 1 in TulparH7 hwdef.h',
}
# The EKF IMU mask is clipped to the number of IMUs present (AP_NavEKF3.cpp): SITL has 2 IMUs
SITL_IMU_MASK = 0b011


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
        for k in want:                       # request each parameter individually
            for _ in range(3):
                m.mav.param_request_read_send(m.target_system, m.target_component, k.encode(), -1)
                msg = m.recv_match(type='PARAM_VALUE', blocking=True, timeout=2,
                                   condition=f'PARAM_VALUE.param_id=="{k}"')
                if msg:
                    got[k] = msg.param_value
                    break
        bad, info = [], []
        for k, v in want.items():
            if k == 'EK3_IMU_MASK' and k in got:
                v = int(v) & SITL_IMU_MASK
            if k not in got:
                (info if k in HW_ONLY else bad).append(f'{k}: not in SITL' +
                                                       (f' ({HW_ONLY[k]})' if k in HW_ONLY else ''))
            elif abs(got[k] - v) > 1e-3:
                bad.append(f'{k}: expected {v}, read {got[k]}')
        loaded = len(want) - len(bad) - len(info)
        results.append(('Default parameters loaded', not bad,
                        f'{loaded}/{len(want)} correct; ' + '; '.join(bad)))
        for line in info:
            print('INFO ', line)

        # Takeoff: GUIDED, arm, 10 m, LAND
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
        results.append(('Pre-arm checks passed, armed', armed, ''))
        if armed:
            m.mav.command_long_send(m.target_system, m.target_component,
                                    mavutil.mavlink.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 0, 10)
            try:
                pos = wait_msg(m, 'GLOBAL_POSITION_INT', lambda p: p.relative_alt > 9000, 60)
                results.append(('10 m takeoff', True, f'{pos.relative_alt / 1000:.1f} m'))
            except TimeoutError:
                results.append(('10 m takeoff', False, 'altitude not reached'))
            m.set_mode('LAND')
            try:
                wait_msg(m, 'HEARTBEAT',
                         lambda h: not h.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED, 120)
                results.append(('Land and disarm', True, ''))
            except TimeoutError:
                results.append(('Land and disarm', False, ''))
    finally:
        proc.terminate()
        proc.wait(timeout=10)

    ok = True
    for name, passed, note in results:
        ok &= passed
        print(f'{"PASS " if passed else "FAIL "} {name}  {note}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
