"""Re-run a full scan on a synthetic directory tree with long components."""
from fixture_wizard import *
for i in range(1000):
 directory=f/('dir-'+str(i)+'d'*150)
 directory.mkdir()
 for k in range(12):(directory/('sample-%s'%k+'z'*180)).touch()
first=scan()
size=(tmp/'state'/(first+'.db')).stat().st_size
limits=api('bootstrap')['limits']['full']
assert limits['estimate']>=size and not limits['blocked']
second=scan()
assert first!=second
for jobid in [first,second]:
 assert api('browse',job=jobid,view='files',q='/sample-')['count']>=12000
print('Long name pair',size,limits['estimate'],second!=first)
srv.shutdown()
shutil.rmtree(tmp)
