"""Build only distribution files. Leave the last successful ZIP intact on failure."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
PLUGIN = ROOT / 'diskpeek'
DIST = ROOT / 'dist'
FILES = ('diskpeek_main.py', 'info.json', 'install.sh', 'icon.png', 'index.html', 'LICENSES.txt')


def main():
    version = json.loads((PLUGIN / 'info.json').read_text())['versions']
    if f"BACKEND_VERSION = '{version}'" not in (PLUGIN / 'diskpeek_main.py').read_text().splitlines():
        raise ValueError('Adapter version differs from info.json')
    for name in ('package.json', 'package-lock.json'):
        if json.loads((ROOT / name).read_text())['version'] != version:
            raise ValueError(f'Version mismatch in {name}')
    subprocess.run(['node', 'src/build.cjs'], cwd=ROOT, check=True)
    DIST.mkdir(exist_ok=True)
    runtime = PLUGIN / 'diskpeek_runtime'
    if runtime.is_symlink() or not (runtime / 'engine.py').is_file():
        raise ValueError('Missing runtime')
    entries = [PLUGIN / name for name in FILES] + list(runtime.glob('*.py'))
    with tempfile.TemporaryDirectory(dir=DIST) as folder:
        archive = Path(folder) / 'diskpeek.zip'
        with zipfile.ZipFile(archive, 'w') as package:
            for path in sorted(entries):
                if path.is_symlink() or not path.is_file():
                    raise ValueError(f'Unexpected package entry {path.name}')
                data = path.read_bytes()
                if path.suffix == '.py':
                    compile(data, str(path), 'exec')
                info = zipfile.ZipInfo(path.relative_to(ROOT).as_posix())
                info.external_attr = (0o100755 if path.name == 'install.sh' else 0o100644) << 16
                package.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
        os.replace(archive, DIST / 'diskpeek.zip')


if __name__ == '__main__':
    main()
