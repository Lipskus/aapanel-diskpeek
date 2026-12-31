# coding: utf-8
import os
import re
import sys
import json
import importlib.util

BASE = os.path.dirname(os.path.realpath(__file__))

# A literal remains tied to this loaded adapter even after a directory exchange.
BACKEND_VERSION = '1.0.2'


def _version_error(request):
    def fail(reason, message):
        return dict(ok=False, code='version_mismatch', reason=reason,
                    backend_version=BACKEND_VERSION, error=message)

    try:
        with open(os.path.join(BASE, 'info.json'), encoding='utf-8') as stream:
            info = json.load(stream)
        installed = info['versions']
        if (info.get('name') != 'diskpeek' or not isinstance(installed, str)
                or not re.fullmatch(r'[0-9]+[.][0-9]+[.][0-9]+(?:-rc[.][0-9]+)?', installed)):
            raise ValueError()
    except (OSError, ValueError, KeyError, TypeError):
        return fail('manifest', 'Missing or invalid info.json. Verify the installed DiskPeek package.')
    if installed != BACKEND_VERSION:
        # Only recommend a restart if the adapter on disk matches the manifest.
        try:
            with open(os.path.join(BASE, 'diskpeek_main.py'), encoding='utf-8') as stream:
                versions = re.findall(r"^BACKEND_VERSION = '([^']+)'$", stream.read(), re.M)
        except (OSError, UnicodeError):
            versions = []
        if versions != [installed]:
            return fail('package', 'Inconsistent DiskPeek files. Verify the installed package.')
        return fail('runtime', 'Cached Python adapter. Restart aaPanel and reopen DiskPeek.')
    if request.headers.get('X-DiskPeek-Version') != installed:
        return fail('interface', 'Reload the page and reopen DiskPeek.')


def _dispatch(method, args):
    from flask import session, request
    if request.method != 'POST' or str(session.get('uid')) != '1':
        return dict(ok=False,error='Main aaPanel administrator session required (UID 1).')
    if method in ('operations','report','updates') and request.headers.get('X-DiskPeek')!='1':
        return dict(ok=False,error='Refresh the plugin in aaPanel.')
    error = _version_error(request)
    if error:
        return error
    try:
        # Keep the plugin independent of the panel's import path.
        spec = importlib.util.spec_from_file_location('diskpeek_api', os.path.join(BASE,'diskpeek_runtime','engine.py'))
        api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(api)
        result = api.handle(method, args)
        if method == 'bootstrap':
            result['backend_version'] = BACKEND_VERSION
        return dict(ok=True,data=result,backend_version=BACKEND_VERSION)
    except BlockingIOError:
        return dict(ok=False,error='DiskPeek is busy. Refresh status in a moment.',code='busy')
    except ValueError as exc:
        return dict(ok=False,error=str(exc)[:220])
    except Exception as exc:
        return dict(ok=False,error='DiskPeek: '+type(exc).__name__+' · Check SQLite, Python 3.8+, free space and permissions for /var/lib/diskpeek.')

class diskpeek_main:
    def updates(self,args): return _dispatch('updates',args)
    def bootstrap(self,args): return _dispatch('bootstrap',args)
    def start_scan(self,args): return _dispatch('start_scan',args)
    def job_status(self,args): return _dispatch('job_status',args)
    def cancel_job(self,args): return _dispatch('cancel_job',args)
    def browse(self,args): return _dispatch('browse',args)
    def details(self,args): return _dispatch('details',args)
    def report(self,args): return _dispatch('report',args)
    def sites(self,args): return _dispatch('sites',args)
    def docker_stats(self,args): return _dispatch('docker_stats',args)
    def compare(self,args): return _dispatch('compare',args)
    def diagnostics(self,args): return _dispatch('diagnostics',args)
    def operations(self,args): return _dispatch('operations',args)
