"""Simulate a cached adapter after an update, and an old server without a handshake."""
from fixture_engine import *
from unittest.mock import patch

version=json.loads((base/'info.json').read_text())['versions']
headers=sys.modules['flask'].request.headers
assert api('bootstrap')['backend_version']==version
with patch.object(diskpeek_main.importlib.util,'spec_from_file_location',side_effect=AssertionError('unexpected dispatch')):
    for supplied in ('0.9.9',None):
        headers['X-DiskPeek-Version']=supplied
        for method in ('bootstrap','operations','updates','start_scan'):
            assert getattr(plugin,method)(None)['code']=='version_mismatch'
    headers['X-DiskPeek-Version']=version
    original=(base/'info.json').read_text()
    for changed in ('{}','{','{"versions":"8.0.0"}'):
        (base/'info.json').write_text(changed)
        assert plugin.operations(None)['code']=='version_mismatch'
    (base/'info.json').write_text(original)
assert api('bootstrap')['backend_version']==version

with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--no-sandbox'])
    for old in (None,'1.0.0'):
        page=browser.new_page(locale='en-US')
        calls=[]
        def route(r):
            if r.request.method=='GET':
                return r.fulfill(content_type='text/html',body=(base/'index.html').read_text())
            calls.append(r.request.url)
            assert r.request.headers['x-diskpeek-version']==version
            r.fulfill(json={'ok':True,'data':{} if not old else {'backend_version':old}})
        page.route('**/*',route)
        page.goto('https://panel.test/')
        page.get_by_role('alert').filter(has_text='Restart Panel').wait_for(timeout=5000)
        assert len(calls)==1 and 's=bootstrap' in calls[0],calls
        page.close()
    browser.close()
shutil.rmtree(tmp)
print('DISK_VERSION_GUARD_PASS')
