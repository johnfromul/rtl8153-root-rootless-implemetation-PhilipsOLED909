"""Build the persistent Magisk module using the separately verified Google driver."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from driver_common import validate_driver

driver = ROOT.parent / 'modules/r8152.ko'
if not driver.is_file():
    raise SystemExit('First run: python3 root/download_driver.py')
validate_driver(driver.read_bytes())
for source in (ROOT / 'module').glob('*.sh'):
    subprocess.run(['sh', '-n', str(source)], check=True)
subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', str(ROOT / 'tests'), '-v'], check=True)
properties = dict(line.split('=', 1) for line in (ROOT / 'module/module.prop').read_text().splitlines() if '=' in line)
out = ROOT / 'dist'
out.mkdir(exist_ok=True)
archive = out / ('RTL8153-Native-Ethernet-' + properties['version'] + '-Magisk.zip')
with tempfile.TemporaryDirectory(prefix='rtl8153-magisk-') as temp:
    module = Path(temp) / 'module'
    shutil.copytree(ROOT / 'module', module)
    (module / 'modules').mkdir(exist_ok=True)
    shutil.copy2(driver, module / 'modules/r8152.ko')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(module.rglob('*')):
            if path.is_file():
                bundle.write(path, str(path.relative_to(module)))
with zipfile.ZipFile(archive) as bundle:
    assert bundle.testzip() is None
print(archive)
print('SHA256:', hashlib.sha256(archive.read_bytes()).hexdigest())
