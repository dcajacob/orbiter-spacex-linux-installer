#!/usr/bin/env python3
"""Check the native Qt launcher in a private X11 display and record actual child exit codes.

Run on an isolated X11 desktop with a quiet sound sink. Set SPACEX_REQUIRE_DRI=1 for hardware qualification. The checkout's four original
scenario sets, showcase entries and verified flight saves all use the normal Qt launcher.
"""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import time

if 'SPACEX_LAUNCH_OBSERVE' in os.environ:
    receipt = Path(os.environ['SPACEX_LAUNCH_OBSERVE'])
    log = (receipt / 'flight.log').open('w')
    flight = subprocess.Popen([os.environ['SPACEX_FLIGHT_EXECUTABLE'], *sys.argv[1:]], stdout=log, stderr=subprocess.STDOUT)
    (receipt / 'flight.pid').write_text(str(flight.pid))
    def forward(signum, frame):
        if flight.poll() is None:
            flight.send_signal(signum)
    signal.signal(signal.SIGTERM, forward)
    code = flight.wait()
    (receipt / 'flight-exit.json').write_text(json.dumps({'returncode': code}))
    sys.exit(code if code >= 0 else 128 - code)

xlib = c.CDLL("libX11.so.6")
xtst = c.CDLL("libXtst.so.6")
xlib.XOpenDisplay.argtypes = [c.c_char_p]
xlib.XOpenDisplay.restype = c.c_void_p
xlib.XFlush.argtypes = [c.c_void_p]
xlib.XSetInputFocus.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_ulong]
xlib.XKeysymToKeycode.argtypes = [c.c_void_p, c.c_ulong]
xlib.XKeysymToKeycode.restype = c.c_uint
xtst.XTestFakeMotionEvent.argtypes = [c.c_void_p, c.c_int, c.c_int, c.c_int, c.c_ulong]
xtst.XTestFakeButtonEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]
xtst.XTestFakeKeyEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]
class ClientMessage(c.Structure):
    _fields_ = [("type", c.c_int), ("serial", c.c_ulong), ("send_event", c.c_int),
                ("display", c.c_void_p), ("window", c.c_ulong), ("message_type", c.c_ulong),
                ("format", c.c_int), ("data", c.c_long * 5)]

class XEvent(c.Union):
    _fields_ = [("client", ClientMessage), ("padding", c.c_long * 24)]

xlib.XInternAtom.argtypes = [c.c_void_p, c.c_char_p, c.c_int]
xlib.XInternAtom.restype = c.c_ulong
xlib.XSendEvent.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_long, c.POINTER(XEvent)]
xlib.XResizeWindow.argtypes = [c.c_void_p, c.c_ulong, c.c_uint, c.c_uint]
display = xlib.XOpenDisplay(None)

def find_window(title):
    tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
    for row in tree.splitlines():
        if title in row and (matched := re.search(r"0x[0-9a-f]+", row)):
            info = subprocess.check_output(["xwininfo", "-id", matched[0]], text=True)
            if "Map State: IsViewable" in info and int(re.search(r"Width:\s+(\d+)", info)[1]) > 300:
                return int(matched[0], 16), row.strip()
    return None

def wait_window(title, process):
    for _ in range(160):
        found = find_window(title)
        if found is not None:
            return found
        if process.poll() is not None: raise RuntimeError("Launcher exited while waiting for window")
        time.sleep(.25)
    tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
    raise RuntimeError(f"Missing window {title}\n{tree}")

def keys(window, *syms):
    xlib.XSetInputFocus(display, window, 1, 0)
    codes = [xlib.XKeysymToKeycode(display, sym) for sym in syms]
    for key in codes:
        xtst.XTestFakeKeyEvent(display, key, 1, 0)
    xlib.XFlush(display)
    time.sleep(.18)
    for key in codes[::-1]:
        xtst.XTestFakeKeyEvent(display, key, 0, 0)
    xlib.XFlush(display)

def close(window):
    event = XEvent()
    event.client.type = 33
    event.client.display = display
    event.client.window = window
    event.client.message_type = xlib.XInternAtom(display, b"WM_PROTOCOLS", 0)
    event.client.format = 32
    event.client.data[0] = xlib.XInternAtom(display, b"WM_DELETE_WINDOW", 0)
    if not xlib.XSendEvent(display, window, 0, 0, c.byref(event)):
        raise RuntimeError("Could not deliver the window-close request")
    xlib.XFlush(display)


REPLAY_GROUP = 'SpaceX Flight Replays'
GROUPS = ['Falcon9 for Orbiter2016', 'FalconHeavy for Orbiter2016', 'Crew Dragon 2022',
          'Spacex Starship', 'SpaceX Showcase', 'SpaceX Verified Flights', REPLAY_GROUP]


def check(runtime, output, scenario, profile, executable, index):
    case = output / f'case-{index:03}'
    case.mkdir()
    preferences = case / 'Orbiter/Orbiter Launchpad.conf'
    preferences.parent.mkdir()
    quick = case / 'user/Scenarios/Quicksave.scn'
    quick.parent.mkdir(parents=True)
    save_root = runtime / profile['saves']
    if scenario.is_relative_to(save_root):
        # The launcher's saved-scenario tree follows the per-test writable save root.
        selected = quick.parent / scenario.relative_to(save_root)
        selected.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(scenario, selected)
        scenario = selected
    preferences.write_text('[simulator]\nlastScenario=' + str(scenario) + '\nstartPaused=true\n')
    settings = dict(profile, saves=str(quick.parent), executable=str(Path(__file__).resolve()))
    (case / 'profile.json').write_text(json.dumps(settings))
    env = dict(os.environ, XDG_CONFIG_HOME=str(case), QT_QPA_PLATFORM='xcb',
               SPACEX_FLIGHT_EXECUTABLE=executable, SPACEX_LAUNCH_OBSERVE=str(case))
    launch = subprocess.Popen([runtime / 'engine/orbiter-launchpad', '--profile', case / 'profile.json'], env=env)
    window = None
    try:
        launcher, _ = wait_window('"Orbiter Launchpad"', launch)
        time.sleep(.4)
        info = subprocess.check_output(['xwininfo', '-id', hex(launcher)], text=True)
        x, y, w, h = [int(re.search(key + r'\s+(-?\d+)', info)[1])
                      for key in ('Absolute upper-left X:', 'Absolute upper-left Y:', 'Width:', 'Height:')]
        xlib.XSetInputFocus(display, launcher, 1, 0)
        xtst.XTestFakeMotionEvent(display, -1, x + w - 65, y + h - 22, 0)
        for click in (1, 0):
            xtst.XTestFakeButtonEvent(display, 1, click, 0)
        xlib.XFlush(display)
        window, title = wait_window('"Orbiter |', launch)
        if 'PAUSED' not in title: raise RuntimeError('Expected paused startup')
        pid = int((case / 'flight.pid').read_text())
        cmd = Path(f'/proc/{pid}/cmdline').read_bytes().decode().split(chr(0))
        if cmd[cmd.index('--scenario') + 1] != str(scenario): raise RuntimeError('Wrong scenario loaded')
        maps = Path(f'/proc/{pid}/maps').read_text()
        for module in ['liborbiter_production_vessels.so', 'NativeModules/Graphics/OGLClient.so',
                       'NativeModules/Plugin/CrewDragonMFD.so', 'NativeModules/Plugin/XRSound.so']:
            if str(runtime / 'engine' / module) not in maps: raise RuntimeError(f'Missing {module}')
        render_nodes = sorted({link for fd in Path(f'/proc/{pid}/fd').iterdir()
                               if (link := os.path.realpath(fd)).startswith('/dev/dri/renderD')})
        keys(window, 0x20)
        wait_window('| RUNNING ', launch)
        time.sleep(.6)
        keys(window, 0xffe3, 0x73)
        for _ in range(100):
            if quick.is_file() and b'END_SHIPS' in quick.read_bytes(): break
            time.sleep(.2)
        if not quick.is_file() or b'END_SHIPS' not in quick.read_bytes(): raise RuntimeError('Incomplete quicksave')
        mjd = re.compile(rb'^\s*Date MJD\s+([\d.]+)', re.M)
        elapsed = (float(mjd.search(quick.read_bytes())[1]) - float(mjd.search(scenario.read_bytes())[1])) * 86400
        if elapsed <= 0: raise RuntimeError('Simulation clock failed to advance')
        close(window)
        window = None
        status = case / 'flight-exit.json'
        for _ in range(140):
            if status.is_file(): break
            time.sleep(.15)
        result = json.loads(status.read_text())
        if result['returncode'] != 0: raise RuntimeError(f"Simulator exit {result['returncode']}")
        if os.environ.get('SPACEX_REQUIRE_DRI') == '1':
            log = (case / 'flight.log').read_text(errors='replace')
            match = re.search(r'^Native OpenGL renderer: (.+)$', log, re.M)
            if not match or re.search(r'llvmpipe|softpipe|swrast|software', match[1], re.I):
                raise RuntimeError('Expected a hardware OpenGL renderer in the simulator log')
            if not render_nodes:
                raise RuntimeError('Simulator did not open a GPU render device')
            result.update(renderer=match[1].strip(), render_nodes=render_nodes)
        return dict(quick_saved_seconds=elapsed, **result)
    finally:
        if window and find_window('"Orbiter |'): close(window)
        launch.terminate()
        launch.wait(timeout=15)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path, help='New directory on a local SSD')
    parser.add_argument('--group', choices=GROUPS, action='append', help='Defaults to all installed SpaceX groups')
    args = parser.parse_args()
    if not display:
        parser.error("An X11 display is required. Run this tool under xvfb-run.")
    runtime = args.runtime.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    profile = json.loads((runtime / 'orbiter-profile.json').read_text())
    for field in ('assets', 'data', 'modules', 'planets', 'config', 'keymap', 'help', 'xrsoundAssets'):
        profile[field] = str(runtime / profile[field])
    executable = str(runtime / profile['executable'])
    base = Path(profile['assets']) / 'Scenarios'
    results = []
    save_root = runtime / profile['saves']
    installed_groups = [g for g in GROUPS if g != REPLAY_GROUP or (save_root / g).is_dir()]
    for group in args.group or installed_groups:
        root = save_root if group == REPLAY_GROUP else base
        scenarios = sorted((root / group).rglob('*.scn'))
        if not scenarios: raise SystemExit(f'No scenarios under {group}')
        for scenario in scenarios:
            row = {'scenario': str(scenario.relative_to(root))}
            try:
                row.update(check(runtime, output, scenario, profile, executable, len(results)))
            except Exception as error:
                row['error'] = str(error)
            results.append(row)
            (output / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
            print(row, flush=True)
    return int(any('error' in row for row in results))


if __name__ == '__main__':
    sys.exit(main())
