exec(open('wizard_test.py').read().split('setup();j=scan()')[0])
setup();j=scan()
for priv in ('anon','smart','full'):
 r=api('report',privacy=priv,consent='LOCAL' if priv=='full' else '')
 print(priv, 'nginx:1.24' in r['json'], 'sha256:' in r['json'])
 assert ('nginx:1.24' in r['json'])==(priv=='full') and ('sha256:' in r['json'])==(priv=='full')
srv.shutdown();shutil.rmtree(tmp)
