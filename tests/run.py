"""Run each suite in a separate process so fake panel modules cannot leak."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXCLUDE = {'run.py','screenshots.py','verify_build.py'}
suites = sorted(p.name for p in HERE.glob('*.py') if not p.name.startswith('fixture_') and p.name not in EXCLUDE)
if sys.argv[1:]:
    assert set(sys.argv[1:]) <= set(suites)
    suites = sys.argv[1:]
os.chdir(HERE)
os.environ.setdefault('DISKPEEK_OUT',str(HERE.parent/'dist'))
if {'upgrade27.py','update16.py'}.intersection(suites):
    previous = Path(os.getenv('DISKPEEK_PREVIOUS','previous')) / 'diskpeek.zip'
    if not previous.is_file():
        sys.exit('Set DISKPEEK_PREVIOUS to the directory containing the previous diskpeek.zip')
(HERE/'artifacts').mkdir(exist_ok=True)
failed = []
for name in suites:
    print('Running', name, flush=True)
    try:
        subprocess.run([sys.executable,name],timeout=180,check=True)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
        failed.append(name)
print(f'{len(suites)-len(failed)}/{len(suites)} passed',flush=True)
if failed:
    sys.exit('Failed suites: '+', '.join(failed))
