"""Simulate the TV's USB and adopted-volume topology without a real disk."""
from pathlib import Path
import subprocess
import tempfile
import unittest

LIB = Path(__file__).resolve().parents[1] / 'releases/1.0.4/persist.sh'
UUID = '01234567-89ab-cdef-0123-456789abcdef'


class PersistTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.config = self.root / 'persist-volume'
        self.config.write_text(UUID + '\n')
        self.device = self.root / 'bus/usb/devices/4-3.1'
        self.knob = self.device / 'power/persist'
        self.knob.parent.mkdir(parents=True)
        self.knob.write_text('0\n')
        (self.device / 'idVendor').write_text('0781\n')
        (self.device / 'idProduct').write_text('5588\n')
        partition = self.device / '4-3.1:1.0/host5/target5:0:0/5:0:0:0/block/sdf/sdf2'
        partition.mkdir(parents=True)
        self.slave = self.root / 'block/dm-27/slaves/sdf2'
        self.slave.parent.mkdir(parents=True)
        self.slave.symlink_to(partition)
        self.mount = self.root / 'mountinfo'
        self.mount.write_text(f'123 1 254:27 / /mnt/expand/{UUID} rw shared:3 - f2fs /dev/block/dm-27 rw\n')

    def check(self, expected, value='0\n'):
        script = '. "$1"; STATE=$2; SYS=$2; MOUNTINFO=$2/mountinfo; check_persist; echo "$RESULT"'
        p = subprocess.run(['/bin/sh', '-c', script, 'test', LIB, self.root],
                           text=True, capture_output=True, check=True)
        self.assertEqual(p.stdout.strip(), expected, p.stderr)
        if value is not None:
            self.assertEqual(self.knob.read_text(), value)

    def test_boot_and_repeated_wakes(self):
        for _ in range(3):
            self.knob.write_text('0\n')
            self.check('applied', '1\n')
            stamp = self.knob.stat().st_mtime_ns
            self.check('enabled', '1\n')
            self.assertEqual(stamp, self.knob.stat().st_mtime_ns)

    def test_no_opt_in_or_invalid_config(self):
        self.config.unlink()
        self.check('disabled')
        for bad in ['*', '../dev', 'zzzzzzzz-1234-1234-1234-123456789abc']:
            self.config.write_text(bad + '\n')
            self.check('disabled')

    def test_other_volume_same_model(self):
        self.config.write_text(UUID.replace('0', 'a') + '\n')
        self.check('not_mounted')

    def test_other_usb_ids(self):
        for vid, pid in [('0bda', '8153'), ('0781', '5589'), ('05e3', '0610'), ('1234', '5588')]:
            (self.device / 'idVendor').write_text(vid + '\n')
            (self.device / 'idProduct').write_text(pid + '\n')
            self.check('waiting')

    def test_late_mount(self):
        record = self.mount.read_text()
        self.mount.write_text('')
        self.check('not_mounted')
        self.mount.write_text(record)
        self.check('applied', '1\n')

    def test_same_partition_name_on_unrelated_device(self):
        self.slave.unlink()
        self.slave.mkdir()
        self.check('not_mounted')

    def test_missing_or_unexpected_sysfs_value(self):
        self.knob.write_text('unknown\n')
        self.check('unavailable', 'unknown\n')
        self.knob.unlink()
        self.check('unavailable', None)
        self.assertFalse(self.knob.exists())

    def test_disconnected_device(self):
        self.device.rename(self.root / 'removed')
        self.check('waiting', None)
