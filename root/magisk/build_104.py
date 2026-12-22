"""Build the 228.214 package from tracked scripts and the unchanged GKI driver."""
import hashlib
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'releases/1.0.4'
SHA = '3cbee4f4217b6393297cacf38b6ca3c8a777d414aa07682c5636bc1eca0a22fc'
FILES = ('common.sh', 'customize.sh', 'module.prop', 'persist-worker.sh', 'persist.sh',
         'service.sh', 'skip_mount', 'status.sh', 'uninstall.sh')


def build(driver, out):
    payload = driver.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SHA:
        raise SystemExit('Wrong driver. Expected the unmodified GKI build 16017554 r8152.ko.')
    if f"EXPECTED_SHA='{SHA}'" not in (SRC / 'common.sh').read_text().splitlines():
        raise SystemExit('Driver guard does not match the release.')
    entries = {name: (SRC / name).read_bytes() for name in FILES}
    entries['modules/r8152.ko'] = payload
    for name in FILES:
        if name.endswith('.sh'):
            subprocess.run(['sh', '-n', str(SRC / name)], check=True)
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(ROOT / 'tests'), '-v'], check=True)
    out.mkdir(parents=True, exist_ok=True)
    archive = out / 'RTL8153-Native-Ethernet-1.0.4-Magisk.zip'
    with zipfile.ZipFile(archive, 'w') as bundle:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 22, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name.endswith('.sh') else 0o100644) << 16
            bundle.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip() or any(bundle.read(k) != v for k, v in entries.items()):
            raise SystemExit('Archive verification failed.')
    print(hashlib.sha256(archive.read_bytes()).hexdigest(), archive)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 root/magisk/build_104.py /path/to/r8152-5.15.192.ko')
    build(Path(sys.argv[1]), ROOT / 'dist')
