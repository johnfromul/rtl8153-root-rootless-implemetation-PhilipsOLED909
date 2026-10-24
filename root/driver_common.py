"""Identity of the exact, unmodified module verified on the test television."""
import hashlib

KERNEL = '5.15.180-android14-11-00042-g766efc243647-dirty'
SHA256 = 'ef65d0d9d2d8ad70145ced02fa0b9cdbc9ad12468269c83633e9ccec8eaf9d3c'
SIZE = 313113
ARCHIVE_URL = 'https://ci.android.com/builds/submitted/13512086/kernel_aarch64/latest/raw/system_dlkm_staging_archive.tar.gz'


def validate_driver(data):
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Driver identity mismatch: expected the verified Google build 13512086 r8152.ko.')
    if not data.startswith(b'\x7fELF\x02\x01'):
        raise ValueError('Expected a little-endian ELF64 module.')
