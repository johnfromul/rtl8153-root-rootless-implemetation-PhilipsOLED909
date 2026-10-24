import os
from pathlib import Path
import subprocess
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'module'
KERNEL = '5.15.180-android14-11-00042-g766efc243647-dirty'


class PayloadGuards(unittest.TestCase):
    def check(self, uid, kernel, make_file, expected):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, value in [('id', uid), ('uname', kernel)]:
                path = root / name
                path.write_text('#!/bin/sh\nprintf "%s\\n" "' + value + '"\n')
                path.chmod(0o700)
            payload = root / 'r8152.ko'
            if make_file:
                payload.write_bytes(b'not the verified driver')
            script = '. "$1"; validate_payload "$2"'
            result = subprocess.run(['/bin/sh', '-c', script, 'guard-test',
                                     str(MODULE / 'common.sh'), str(payload)],
                                    capture_output=True, text=True,
                                    env={**os.environ, 'PATH': str(root) + os.pathsep + os.environ['PATH']})
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_root_required(self):
        self.check('2000', KERNEL, True, 10)

    def test_different_kernel_stops(self):
        self.check('0', '5.15.180-other-build', True, 11)

    def test_missing_file_stops(self):
        self.check('0', KERNEL, False, 12)

    def test_corrupted_file_stops(self):
        self.check('0', KERNEL, True, 13)


if __name__ == '__main__':
    unittest.main()
