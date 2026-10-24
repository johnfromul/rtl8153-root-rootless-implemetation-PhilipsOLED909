#!/usr/bin/env python3
"""Download and verify the official native driver; never execute downloaded code."""
import argparse
from pathlib import Path
import tarfile
import tempfile
import urllib.request

from driver_common import ARCHIVE_URL, SIZE, validate_driver

ROOT = Path(__file__).resolve().parent


def read_driver(archive):
    with tarfile.open(archive, 'r:*') as contents:
        matches = [m for m in contents.getmembers()
                   if m.name in ['./flatten/lib/modules/r8152.ko', 'flatten/lib/modules/r8152.ko']]
        if len(matches) != 1 or not matches[0].isfile() or matches[0].size != SIZE:
            raise ValueError('Expected one exact regular-file driver entry in the official archive.')
        with contents.extractfile(matches[0]) as source:
            data = source.read(SIZE + 1)
    validate_driver(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, help='Use a previously saved official archive offline')
    args = parser.parse_args()
    destination = ROOT / 'modules/r8152.ko'
    if destination.exists():
        validate_driver(destination.read_bytes())
        print('Existing driver matches the verified SHA-256:', destination)
        return
    if args.archive:
        data = read_driver(args.archive)
    else:
        with tempfile.TemporaryDirectory(prefix='rtl8153-gki-') as temp:
            archive = Path(temp) / 'official-gki.tar.gz'
            print('Downloading official Google archive:', ARCHIVE_URL, flush=True)
            with urllib.request.urlopen(ARCHIVE_URL, timeout=60) as source, archive.open('wb') as output:
                total = 0
                while True:
                    block = source.read(1024 * 1024)
                    if not block:
                        break
                    total += len(block)
                    if total > 128 * 1024 * 1024:
                        raise ValueError('Archive exceeds the expected size budget.')
                    output.write(block)
            data = read_driver(archive)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('xb') as output:
        output.write(data)
    print('Verified module saved:', destination)


if __name__ == '__main__':
    main()
