"""Block incompatible calls before dispatch and give a diagnosis in the UI."""
from fixture_engine import *
from unittest.mock import patch

version=json.loads((base/'info.json').read_text())['versions']
headers=sys.modules['flask'].request.headers
assert api('bootstrap')['backend_version']==version
responses={}
with patch.object(diskpeek_main.importlib.util,'spec_from_file_location',side_effect=AssertionError('unexpected dispatch')):
    for supplied in ('0.9.9',None):
        headers['X-DiskPeek-Version']=supplied
        for method in ('bootstrap','operations','updates','start_scan'):
            result=getattr(plugin,method)(None)
            assert result['code']=='version_mismatch' and result['reason']=='interface'
            responses['interface']=result
    headers['X-DiskPeek-Version']=version
    path=base/'info.json'
    original=path.read_text()
    path.unlink()
    assert plugin.operations(None)['reason']=='manifest'
    for changed in ('{}','{','{"name":"diskpeek","versions":123}','{"name":"diskpeek","versions":"bad"}'):
        path.write_text(changed)
        responses['manifest']=plugin.operations(None)
        assert responses['manifest']['reason']=='manifest'
    path.write_text(original.replace(version,'8.0.0'))
    responses['package']=plugin.operations(None)
    assert responses['package']['reason']=='package'
    path.write_text(original)
    with patch.object(diskpeek_main,'BACKEND_VERSION','0.9.9'):
        responses['runtime']=plugin.bootstrap(None)
        assert responses['runtime']['reason']=='runtime'
assert api('bootstrap')['backend_version']==version

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None,args=['--no-sandbox'])
    cases=[(responses[k],msg) for k,msg in [('manifest','info.json'),('package','Restore a complete'),
                                             ('runtime','Restart Panel'),('interface','Reload the page')]]
    cases.extend([({'ok':True,'data':{}},'Reload the page'),
                  ({'ok':True,'data':{'backend_version':'1.0.0'}},'Reload the page')])
    for response,expected in cases:
        page=browser.new_page(locale='en-US')
        calls=[]
        def route(r):
            if r.request.method=='GET':
                return r.fulfill(content_type='text/html',body=(base/'index.html').read_text())
            calls.append(r.request.url)
            assert r.request.headers['x-diskpeek-version']==version
            r.fulfill(json=response)
        page.route('**/*',route)
        page.goto('https://panel.test/')
        alert=page.get_by_role('alert').filter(has_text=expected)
        alert.wait_for(timeout=5000)
        assert ('Restart Panel' in alert.inner_text()) == (expected=='Restart Panel')
        assert len(calls)==1 and 's=bootstrap' in calls[0],calls
        page.close()
    browser.close()
shutil.rmtree(tmp)
print('DISK_VERSION_GUARD_PASS')
