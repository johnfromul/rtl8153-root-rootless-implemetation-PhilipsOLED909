"""Local-only checks: no network downloads and no TV writes."""
import io
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import download_driver
from driver_common import KERNEL, SHA256, SIZE, validate_driver


class DriverIdentityTests(unittest.TestCase):
    def test_modified_or_missing_module_is_rejected(self):
        for data in [b'', b'\x7fELF\x02\x01' + bytes(SIZE - 6), b'not a module']:
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                validate_driver(data)

    def test_archive_member_must_have_exact_path_and_type(self):
        for name, kind in [('../../r8152.ko', tarfile.REGTYPE),
                           ('./flatten/lib/modules/r8152.ko', tarfile.SYMTYPE)]:
            with self.subTest(name=name, kind=kind), tempfile.TemporaryDirectory() as tmp:
                archive = Path(tmp) / 'input.tar'
                with tarfile.open(archive, 'w') as output:
                    member = tarfile.TarInfo(name)
                    member.type = kind
                    member.size = SIZE if kind == tarfile.REGTYPE else 0
                    output.addfile(member, io.BytesIO(bytes(member.size)))
                with self.assertRaises(ValueError):
                    download_driver.read_driver(archive)

    def test_correct_member_is_verified_before_return(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'input.tar'
            payload = bytes(SIZE)
            with tarfile.open(archive, 'w') as output:
                member = tarfile.TarInfo('./flatten/lib/modules/r8152.ko')
                member.size = SIZE
                output.addfile(member, io.BytesIO(payload))
            with patch.object(download_driver, 'validate_driver', side_effect=ValueError('rejected')) as check:
                with self.assertRaisesRegex(ValueError, 'rejected'):
                    download_driver.read_driver(archive)
                check.assert_called_once_with(payload)

    def test_shell_guard_constants_match_host_identity(self):
        script = (ROOT / 'load-on-tv.sh').read_text()
        self.assertIn("EXPECTED_KERNEL='" + KERNEL + "'", script)
        self.assertIn("EXPECTED_SHA='" + SHA256 + "'", script)


class RefusalGuardTests(unittest.TestCase):
    def exercise(self, uid, kernel, expected_status):
        # Controlled PATH stubs force refusal before Android-specific commands.
        import os
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name, response in [('id', uid), ('uname', kernel)]:
                command = path / name
                command.write_text('#!/bin/sh\nprintf "%s\\n" "' + response + '"\n')
                command.chmod(0o700)
            marker = path / 'insmod-called'
            command = path / 'insmod'
            command.write_text('#!/bin/sh\ntouch "' + str(marker) + '"\n')
            command.chmod(0o700)
            result = subprocess.run(['/bin/sh', str(ROOT / 'load-on-tv.sh'), '--apply'],
                                    env={**os.environ, 'PATH': str(path) + os.pathsep + os.environ['PATH']},
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, expected_status, result.stdout + result.stderr)
            self.assertFalse(marker.exists())

    def test_no_root_refuses_before_insmod(self):
        self.exercise('2000', KERNEL, 10)

    def test_different_kernel_refuses_before_insmod(self):
        self.exercise('0', '5.15.180-unverified', 11)


if __name__ == '__main__':
    unittest.main()
