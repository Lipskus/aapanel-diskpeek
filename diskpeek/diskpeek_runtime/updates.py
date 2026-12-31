"""Stable GitHub releases only. No user-supplied URLs or installer commands."""
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

ROOT = Path('/www/server/panel/plugin/diskpeek')
CRON = Path('/etc/cron.d/diskpeek_updates')
MARKER = '# DiskPeek updates v1'
REPO = 'Lipskus/aapanel-diskpeek'
API = 'https://api.github.com/repos/' + REPO + '/releases/latest'
LIMIT = 8 * 1024 * 1024
BASE = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def version(value):
    require(isinstance(value, str) and re.fullmatch(r'(?:0|[1-9]\d{0,5})(?:\.(?:0|[1-9]\d{0,5})){2}', value, re.ASCII), 'Invalid release version.')
    return (*map(int, value.split('.')), 1, 0)


def installed_version(value):
    # A local release candidate orders before its stable counterpart. The
    # network side still accepts stable X.Y.Z tags exclusively.
    match = re.fullmatch(r'(.+)-rc\.([1-9][0-9]{0,5})', value) if isinstance(value,str) else None
    if match:
        return (*version(match[1])[:3], 0, int(match[2]))
    return version(value)


def installed():
    return json.loads((BASE / 'info.json').read_text())['versions']


def enabled():
    return (not CRON.is_symlink() and CRON.is_file()
            and CRON.read_bytes().startswith((MARKER + '\n').encode()))


def trusted():
    require(BASE == ROOT and os.geteuid() == 0, 'Standard aaPanel installation and root access required.')
    for path in [ROOT, *ROOT.parents, ROOT / 'diskpeek_runtime', *ROOT.glob('diskpeek_runtime/*.py')]:
        st = path.lstat()
        require(st.st_uid == 0 and not st.st_mode & 0o022 and not path.is_symlink(),
                'Untrusted plugin path or permissions. Use manual installation.')


def schedule(on):
    if os.path.lexists(CRON):
        require(enabled(), 'Update timer conflict. No files changed.')
        if not on:
            CRON.unlink()
        return
    if not on:
        return
    trusted()
    exe = next((p for p in ['/www/server/panel/pyenv/bin/python3', '/usr/bin/python3'] if os.access(p, os.X_OK)), None)
    require(exe and CRON.parent.is_dir() and any(os.path.exists(p) for p in ['/usr/sbin/cron', '/usr/sbin/crond']),
            'Cron and Python 3 are required for automatic updates.')
    worker = str(ROOT / 'diskpeek_runtime/engine.py')
    fd, tmp = tempfile.mkstemp(dir=str(CRON.parent), prefix='.dp-updates-')
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(MARKER + '\n17 4 * * * root test -f ' + worker + ' && ' + exe + ' -I -B ' + worker + ' update\n')
        os.chmod(tmp, 0o644)
        os.replace(tmp, CRON)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


class AssetRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlsplit(newurl)
        require(url.scheme == 'https' and url.netloc in ('release-assets.githubusercontent.com', 'objects.githubusercontent.com'),
                'Unexpected release redirect.')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit):
    # This function runs only in the standalone updater. Bound DNS, redirects
    # and streaming together. Never interrupt the directory exchange.
    import signal
    def expired(*_):
        raise TimeoutError('GitHub deadline')
    previous=signal.signal(signal.SIGALRM,expired)
    try:
        signal.alarm(16)
        return download(url,limit)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM,previous)


def download(url, limit):
    req = urllib.request.Request(url, headers={'User-Agent': 'DiskPeek-updater', 'Accept': 'application/json' if url == API else 'application/octet-stream'})
    with urllib.request.build_opener(AssetRedirect()).open(req, timeout=7) as response:
        data = response.read(limit + 1)
    require(0 < len(data) <= limit, 'Invalid release size.')
    return data


def latest():
    release = json.loads(fetch(API, 512 * 1024))
    tag = release['tag_name']
    require(not release['draft'] and not release['prerelease'] and tag.startswith('v'), 'Stable release required.')
    version(tag[1:])
    url = 'https://github.com/' + REPO + '/releases/download/' + tag + '/diskpeek.zip'
    assets = [a for a in release['assets'] if a['name'] == 'diskpeek.zip']
    require(len(assets) == 1 and assets[0]['browser_download_url'] == url and assets[0]['state'] == 'uploaded',
            'Missing or unexpected GitHub asset.')
    digest = assets[0].get('digest') or ''
    require(re.fullmatch('sha256:[0-9a-f]{64}', digest), 'GitHub did not provide a SHA-256 digest.')
    return tag[1:], url, digest[7:]


def stage(data, digest, target, dest):
    require(hashlib.sha256(data).hexdigest() == digest, 'ZIP checksum mismatch.')
    seen = set()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = archive.infolist()
        require(len(files) <= 128 and sum(f.file_size for f in files) <= 24 * 1024 * 1024, 'Archive exceeds limits.')
        for item in files:
            name = item.filename
            require(name not in seen and re.fullmatch(r'diskpeek/(?:diskpeek_main\.py|info\.json|index\.html|install\.sh|icon\.png|LICENSES\.txt|diskpeek_runtime/[a-z_][a-z_0-9]*\.py)', name)
                    and stat.S_ISREG(item.external_attr >> 16), 'Invalid archive entry.')
            seen.add(name)
            content = archive.read(item)
            if name.endswith('.py'):
                compile(content, name, 'exec')
            path = dest / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(content)
            path.chmod(0o755 if name.endswith('.sh') else 0o644)
    plugin = dest / 'diskpeek'
    for name in ('diskpeek_main.py', 'info.json', 'index.html', 'install.sh', 'icon.png', 'diskpeek_runtime/engine.py', 'diskpeek_runtime/updates.py'):
        require((plugin / name).is_file() and (plugin / name).stat().st_size, 'Incomplete package.')
    verify_versions(plugin, target)
    return plugin


def verify_versions(plugin, target):
    # Check the literal used by the adapter and the actual JS handshake binding.
    version(target)
    info = json.loads((plugin / 'info.json').read_text())
    require(info['name'] == 'diskpeek' and info['versions'] == target, 'Package version mismatch.')
    adapter = (plugin / 'diskpeek_main.py').read_text(encoding='utf-8')
    require(re.findall(r"^BACKEND_VERSION = '([^']+)'$", adapter, re.M) == [target],
            'Python adapter version mismatch.')
    html = (plugin / 'index.html').read_text(encoding='utf-8')
    prefix = '<script>\n(()=>{const __DP_VERSION__="'
    require(html.count(prefix) == 1 and prefix + target + '";\n' in html,
            'Interface version mismatch.')


def smoke(plugin):
    exe = sys.executable if os.path.basename(sys.executable).startswith('python') else '/www/server/panel/pyenv/bin/python3'
    subprocess.run([exe, '-I', '-B', '-c', "import runpy;runpy.run_path('diskpeek_main.py');runpy.run_path('diskpeek_runtime/engine.py')"],
                   cwd=str(plugin), timeout=5, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def exchange(a, b):
    rename = getattr(ctypes.CDLL(None, use_errno=True), 'renameat2', None)
    require(rename is not None and rename(-100, os.fsencode(a), -100, os.fsencode(b), 2) == 0,
            'Atomic directory exchange unavailable. Use manual installation.')


def deploy(e, target, url, digest, auto):
    trusted()
    current = installed()
    require(version(target) > installed_version(current), 'Only newer versions can be installed.')
    require(shutil.disk_usage(ROOT.parent).free>=64*1024*1024,'Update requires 64 MiB free on the plugin disk.')
    data = fetch(url, LIMIT)
    work = Path(tempfile.mkdtemp(dir=str(ROOT.parent), prefix='.diskpeek-backup-' + current + '-'))
    cleanup = True
    try:
        new = stage(data, digest, target, work)
        for folder in (new, new / 'diskpeek_runtime'):
            folder.chmod(stat.S_IMODE((ROOT / folder.relative_to(new)).stat().st_mode))
        smoke(new)
        with e.c.lock(e.p('api.lock'), False), e.c.lock(e.p('scan.lock'), False), e.c.lock(e.p('execution.lock'), False):
            require(not auto or enabled(), 'Automatic updates disabled.')
            require(installed() == current, 'Version changed. Check again.')
            require(not any(j['state'] in e.ACTIVE for j in e.jobs()) and
                    (e.c.read(e.p('execution.json')) or {}).get('state') not in ('running', 'queued'),
                    'Scan or cleanup active. Try again later.')
            # Retain the old directory if the reverse exchange itself fails.
            exchange(ROOT, new)
            cleanup = False
            try:
                smoke(ROOT)
                verify_versions(ROOT, target)
            except Exception:
                exchange(ROOT, new)
                cleanup = True
                raise ValueError('Startup check failed. Previous version restored.')
            # Keep the previous installation in the private staging folder.
            return str(new)
    finally:
        if cleanup:
            shutil.rmtree(work, ignore_errors=True)


def snapshot(folder):
    """Fingerprint bounded, private update backups. Never follow links or mounts."""
    if not re.fullmatch(r'\.diskpeek-backup-\d+\.\d+\.\d+(?:-rc\.[1-9][0-9]{0,5})?-[a-z0-9_]{8}', folder.name):
        return None
    if folder.parent != ROOT.parent or not shutil.rmtree.avoids_symlink_attacks:
        return None
    parent=folder.parent.stat()
    if parent.st_uid!=os.geteuid() or parent.st_mode&0o022:return None
    entries=[]
    def visit(path,depth):
        s=path.lstat()
        if (depth>5 or len(entries)>=256 or s.st_dev!=parent.st_dev or s.st_uid!=os.geteuid()
                or s.st_mode&0o022 or os.path.ismount(path)):
            raise ValueError('Unmanaged backup')
        relative=path.relative_to(folder).as_posix()
        if stat.S_ISDIR(s.st_mode):
            if relative not in ('.','diskpeek','diskpeek/diskpeek_runtime','diskpeek/__pycache__','diskpeek/diskpeek_runtime/__pycache__'):
                raise ValueError('Unexpected directory')
        elif not re.fullmatch(r'diskpeek/(?:info\.json|index\.html|install\.sh|icon\.png|LICENSES\.txt)',relative):
            module=re.fullmatch(r'diskpeek/(diskpeek_runtime/)?(?:([a-z_][a-z_0-9]*)\.py|__pycache__/([a-z_][a-z_0-9]*)\.cpython-\d+(?:\.opt-[12])?\.pyc)',relative)
            if not module:raise ValueError('Unexpected file')
            name=module[2] or module[3]
            if (module[1] and not (Path(__file__).parent/(name+'.py')).is_file()) or (not module[1] and name!='diskpeek_main'):
                raise ValueError('Unknown module')
        entries.append((relative,s.st_dev,s.st_ino,s.st_mode,s.st_ctime_ns,s.st_size))
        if stat.S_ISDIR(s.st_mode):
            for item in path.iterdir():visit(item,depth+1)
        elif not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:
            raise ValueError('Unmanaged content')
    try:
        if not stat.S_ISDIR(folder.lstat().st_mode) or folder.lstat().st_mode&0o077:return None
        with open('/proc/self/mountinfo','rb') as mounts:
            for line in mounts:
                mount=re.sub(rb'\\([0-7]{3})',lambda m:bytes([int(m[1],8)]),line.split()[4])
                if mount==os.fsencode(folder) or mount.startswith(os.fsencode(folder)+b'/'):return None
        visit(folder,0)
        if not (folder/'diskpeek'/'info.json').is_file():return None
        return hashlib.sha256(json.dumps(sorted(entries)).encode()).hexdigest()
    except (OSError,ValueError):
        return None


def remember_backup(e,plugin):
    # Run only after successful activation and smoke test, inside update.lock.
    folder=Path(plugin).parent
    signature=snapshot(folder)
    if not signature:return
    ledger=e.p('managed-backups.json')
    records=e.c.read(ledger) or []
    current=dict(name=folder.name,signature=signature)
    records=[current]+[r for r in records if r['name']!=folder.name]
    if (e.c.read(e.p('retention.json')) or {}).get('enabled') is True:
        for record in records[2:]:
            name=record['name']
            if not isinstance(name,str) or not record.get('signature'):continue
            candidate=ROOT.parent/name
            if candidate.parent!=ROOT.parent or candidate.name!=name:continue
            if snapshot(candidate)==record['signature']:
                shutil.rmtree(candidate)
        records=records[:2]
    e.c.write(ledger,records[:32])


def status(e):
    result = e.c.read(e.p('updates.json')) or {}
    preference=e.c.read(e.p('update-mode.json')) or {}
    mode='auto' if enabled() else preference.get('mode','notify')
    result.update(retention=(e.c.read(e.p('retention.json')) or {}).get('enabled') is True,enabled=mode=='auto', mode=mode, current=installed())
    backups=[]
    for folder in ROOT.parent.glob('.diskpeek-backup-*'):
        try:
            if folder.is_symlink() or not folder.is_dir() or folder.stat().st_uid!=os.geteuid():continue
            # Never recursively walk arbitrary backup contents in aaPanel.
            entries=[]
            for base in (folder/'diskpeek',folder/'diskpeek'/'diskpeek_runtime'):
                if base.is_symlink() or not base.is_dir():break
                for item in base.iterdir():
                    if len(entries)>=128:break
                    if not item.is_symlink() and item.is_file():entries.append(item)
            if len(backups)>=32:break
            backups.append(dict(path=str(folder),size=sum(p.lstat().st_blocks*512 for p in entries),ts=folder.stat().st_mtime))
        except OSError:continue
    result.update(backups=sorted(backups,key=lambda x:-x['ts']),backupBytes=sum(r['size'] for r in backups))
    result['available'] = bool(result.get('latest') and version(result['latest']) > installed_version(result['current']))
    return result


def handle(e, action, requested=''):
    if action == 'status':
        return status(e)
    if action == 'startup':
        current=status(e)
        if current['mode']!='notify' or time.time()-current.get('checked',0)<86400:return current
        action='check'
    if action in ('enable', 'disable','notify'):
        with e.c.lock(e.p('api.lock'),False):
            schedule(action == 'enable')
            e.c.write(e.p('update-mode.json'),dict(mode='notify' if action=='notify' else 'manual'))
        return status(e)
    require(action in ('check', 'install', 'daily'), 'Unknown update action.')
    with e.c.lock(e.p('update.lock'), False):
        result = e.c.read(e.p('updates.json')) or {}
        result.update(checked=int(time.time()), error='', latest='')
        if action=='daily':result['lastAutomatic']=result['checked']
        try:
            target, url, digest = latest()
            result['latest'] = target
            if action == 'install':
                require(target == requested, 'Release changed. Review the new version.')
            if action != 'check' and version(target) > installed_version(installed()):
                result['backup'] = deploy(e, target, url, digest, action == 'daily')
                result['updated'] = int(time.time())
                result['backupWarning']=''
                try:remember_backup(e,result['backup'])
                except Exception:result['backupWarning']='Update installed. Review backup retention manually.'
        except TimeoutError:
            result['error']='GitHub timeout. Check DNS and outbound HTTPS.'
        except BlockingIOError:
            result['error'] = 'DiskPeek is busy. Try again later.'
        except ValueError as exc:
            result['error'] = str(exc)[:160]
        except Exception:
            result['error'] = 'Update failed. Check GitHub access, package and permissions.'
        e.c.write(e.p('updates.json'), result)
        return status(e)


def daily(e):
    if enabled() and os.path.isdir(e.DATA):
        st = os.lstat(e.DATA)
        if stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o077:
            handle(e, 'daily')


def public(e, action, requested=''):
    """Only local, bounded work in aaPanel. One slot per server."""
    if action in ('keep_two','keep_all'):
        with e.c.lock(e.p('update.lock'),False):
            e.c.write(e.p('retention.json'),dict(enabled=action=='keep_two'))
        return status(e)
    require(action in ('status','startup','check','install','enable','disable','notify'), 'Unknown update action.')
    path=e.p('update-job.json')
    if action in ('enable','disable','notify'):
        return handle(e,action)
    with e.c.lock(e.p('update-submit.lock'),False):
        task=e.c.read(path) or {}
        current=status(e)
        if task.get('pending'):
            if 0 <= time.time()-task['started'] < 65:
                return dict(current,pending=True,requestId=task['id'],operation=task['action'])
            current['error']='Update worker stopped responding. Check installed version and cron before retrying.'
        elif task.get('failure'):
            current['error']=task['failure']
        if action=='status' or (action=='startup' and (current['mode']!='notify' or time.time()-current.get('checked',0)<86400)):
            return current
        if action=='install':
            require(current['available'] and requested==current['latest'], 'Check for updates again.')
        key=os.urandom(16).hex()
        e.c.write(path,dict(action='check' if action=='startup' else action,id=key,started=time.time(),pending=True,requested=requested if action=='install' else ''))
        try:
            e.ops.launch(e,'update_job',key)
        except Exception:
            e.c.write(path,dict(pending=False,failure='Cannot start the update worker. Check Python permissions.'))
            raise
        return dict(current,pending=True,requestId=key,operation=action)


def worker(e,key):
    path=e.p('update-job.json')
    task=e.c.read(path) or {}
    if task.get('id')!=key or not task.get('pending') or time.time()-task['started']>15:return
    failure=''
    try:
        handle(e,task['action'],task['requested'])
    except BlockingIOError:
        failure='Another update is running. Refresh status later.'
    except Exception:
        failure='Update worker failed. Check permissions and installed version.'
    with e.c.lock(e.p('update-submit.lock'),True):
        if (e.c.read(path) or {}).get('id')==key:
            e.c.write(path,dict(id=key,pending=False,failure=failure))
