# coding: utf-8
import os
import sys
import json
import importlib.util

BASE = os.path.dirname(os.path.realpath(__file__))

# A literal remains tied to this loaded adapter even after a directory exchange.
BACKEND_VERSION = '1.0.1'


def _compatible(request):
    try:
        with open(os.path.join(BASE, 'info.json'), encoding='utf-8') as stream:
            installed = json.load(stream)['versions']
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return installed == BACKEND_VERSION == request.headers.get('X-DiskPeek-Version')


def _dispatch(method, args):
    from flask import session, request
    if request.method != 'POST' or str(session.get('uid')) != '1':
        return dict(ok=False,error='Main aaPanel administrator session required (UID 1).')
    if method in ('operations','report','updates') and request.headers.get('X-DiskPeek')!='1':
        return dict(ok=False,error='Refresh the plugin in aaPanel.')
    if not _compatible(request):
        return dict(ok=False, code='version_mismatch', backend_version=BACKEND_VERSION,
                    error='Version mismatch. Restart aaPanel from Home, then reload the page and reopen DiskPeek.')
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
