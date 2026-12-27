"""Optional synthetic scanner benchmark, run independently from the UI tests."""
from fixture_engine import *
import subprocess,resource
count=int(os.environ.get('DISKPEEK_BENCH','10000'))
assert 0<count<=150000
try:
 for group in range((count+999)//1000):
  folder=f/str(group)
  folder.mkdir()
  for i in range(min(count-1000*group,1000)):(folder/('file%d.log'%i)).touch()
 started=time.monotonic()
 workers=[]
 launch=subprocess.Popen
 def track(*args,**kw):
  proc=launch(*args,**kw)
  workers.append(proc)
  return proc
 subprocess.Popen=track
 try:job=api('start_scan',root=str(f))
 finally:subprocess.Popen=launch
 assert len(workers)==1 and workers[0].wait(timeout=120)==0
 elapsed=time.monotonic()-started
 r=resource.getrusage(resource.RUSAGE_CHILDREN)
 j=api('job_status',job=job['id'])
 assert j['state']=='done',j
 print(dict(files=j['count'],seconds=round(elapsed,3),cpuSeconds=round(r.ru_utime+r.ru_stime,3),maxRSSKiB=r.ru_maxrss,indexBytes=(tmp/'state'/(job['id']+'.db')).stat().st_size,outputBlocks=r.ru_oublock))
finally:shutil.rmtree(tmp)
