exec(open('test.py').read().split('class H(')[0])
def run():
 j=api('start_scan',root=str(f))
 for _ in range(100):
  time.sleep(.1)
  j=api('job_status',job=j['id'])
  if j['state']=='done': return j
 raise Exception(j)
try:
 a=run()
 (f/'logs/next.log').write_bytes(b'x'*131072)
 b=run()
 result=api('browse',view='tree')
 entry=next(r for r in result['rows'] if r['name']=='logs')
 print(entry)
 assert entry['delta']==(f/'logs/next.log').stat().st_blocks*512
 assert len(api('bootstrap')['measurements'])==2
 assert len(api('browse',view='tree',item=entry['id'])['rows'])==2
 print('OK')
finally: shutil.rmtree(tmp)
