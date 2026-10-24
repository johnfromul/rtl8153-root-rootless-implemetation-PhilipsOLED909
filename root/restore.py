#!/usr/bin/env python3
"""Guarded manual restoration of native RTL8153 Ethernet on the tested kernel."""
import argparse
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

from driver_common import validate_driver

ROOT = Path(__file__).resolve().parent
REMOTE = '/data/local/tmp/rtl8153-restore'


def run(adb, *args):
    result = subprocess.run([adb, *args], capture_output=True, text=True, timeout=45)
    print(result.stdout, end='', flush=True)
    if result.stderr:
        print(result.stderr, end='', file=sys.stderr, flush=True)
    if result.returncode:
        raise RuntimeError(f'ADB returned exit status {result.returncode}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', required=True, help='Current reachable ADB address, e.g. TV_WIFI_IP:5555')
    parser.add_argument('--adb', default='adb')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Read-only device preflight; default')
    mode.add_argument('--apply', action='store_true', help='Transfer and load the verified module')
    args = parser.parse_args()
    module = ROOT / 'modules/r8152.ko'
    if args.apply:
        validate_driver(module.read_bytes())
    adb = shutil.which(args.adb)
    if adb is None:
        raise RuntimeError('ADB was not found; use --adb /path/to/adb.')
    run(adb, 'connect', args.target)
    script = (ROOT / 'load-on-tv.sh').read_text()
    run(adb, '-s', args.target, 'shell', 'su -c ' + shlex.quote(script + '\n'))
    if not args.apply:
        return
    run(adb, '-s', args.target, 'shell', 'mkdir -p ' + REMOTE)
    for source in [module, ROOT / 'load-on-tv.sh']:
        run(adb, '-s', args.target, 'push', str(source), REMOTE + '/' + source.name)
    run(adb, '-s', args.target, 'shell', 'su -c ' + shlex.quote('sh ' + REMOTE + '/load-on-tv.sh --apply'))
    print('Manual load completed. Automatic startup was not installed.')
    print('Reconnect ADB using the Ethernet address if the network changes.')


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired) as error:
        print('ERROR:', error, file=sys.stderr)
        sys.exit(1)
