"""DiskPeek · shared sanitised export model."""
import json,csv,io,os,re,time
PREFIXES=sorted(('/var/lib/apt/lists','/var/cache/apt/archives','/var/lib/docker','/var/lib/containerd','/var/lib/mysql','/var/lib/postgresql','/var/lib/systemd/coredump','/var/log/journal','/var/log/nginx','/var/log','/var/tmp','/var/cache/nginx','/var/cache','/var/crash','/var/lib','/www/server/panel/data','/www/server/panel/logs','/www/server/panel','/www/server/php','/www/server/nginx','/www/server/data','/www/server','/www/wwwlogs','/www/wwwroot','/www/backup/site','/www/backup','/www','/usr/lib/modules','/usr/src','/var','/usr','/tmp','/lib','/etc','/boot','/opt','/home','/root','/swapfile','/swap.img','/swap'),key=len,reverse=True)
def stamp(t):return time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime(t))
def size(n):
    if n is None:return 'no data'
    for u in ['B','KiB','MiB','GiB','TiB']:
        if abs(n)<1024 or u=='TiB':return ('%.2f '%n if u!='B' else '%d '%n)+u
        n/=1024
def make(e,j,a):
    with open(os.path.join(e.HERE,'..','info.json'), encoding='utf-8') as source:release=json.load(source)['versions']
    policy=e.wizard.retention(a)
    mode=a('privacy','smart')
    if mode not in ('anon','smart','full') or (mode=='full' and a('consent')!='LOCAL'):raise ValueError('Confirm full path export.')
    tokens={}
    def mask(path,i):
        if mode=='anon':return 'Object '+str(i)
        if mode=='full':return re.sub(r'[\x00-\x1f\x7f]','?',path)
        if path=='/':return '/'
        prefix=next((x for x in PREFIXES if path==x or path.startswith(x+'/')),'')
        rest=path[len(prefix):].strip('/')
        if not rest:return prefix
        parts=[]
        for part in rest.split('/'):
            if part in ('wp-content','cache','upgrade','uploads','src','logs','journal','system.db','.npm','.cache','pip','composer','node_modules','docker','buildkit','overlay2','_cacache','_logs','volumes','.Recycle_bin'):
                parts.append(part)
            else:
                v=tokens.setdefault(part,'object-%03d'%(len(tokens)+1))
                ext=os.path.splitext(part)[1].lower()
                parts.append(v+(ext if ext in ('.gz','.log','.deb','.zip','.journal','.xz','.tar','.zst','.sql','.img','.whl','.part','.db','.ibd','.bin','.bak','.pyc') else ''))
        return prefix+'/'+ '/'.join(parts)
    data=dict(version=release,utc=stamp(j['created']),privacy=mode,root=mask(j['root'],1),mode=j['mode'],state=j['state'],count=j['count'],dirs=j['dirs'],skipped=j['skipped'],errors=j['errors'],bytes=j['bytes'],free=j['disk']['free'],categories=j['categories'],areas=[],directories=[],files=[],changes={},notes=[],exclusions=len(j.get('exclusions',[])))
    notes=data['notes']
    with e.c.database(e.p(j['id']+'.db')) as db:
        def entry(r):
            path=e.fullpath(db,j,r);match=e.areas.locate(path) if not r['dir'] else None
            return dict(id=r['id'],path=mask(path,r['id']),bytes=r['size'],kind=r['kind'],detail=match[1] if match else '')
        for folder,target in [(1,'directories'),(0,'files')]:
            data[target]=[entry(r) for r in db.execute('select * from items where dir=? '+('and parent=1 ' if folder else '')+'order by size desc limit 15',(folder,))]
        if j.get('survey'):
            for group in e.areas.describe(j):
                group['top']=[entry(db.execute('select * from items where id=?',(i,)).fetchone()) for _,i in group['top']]
                data['areas'].append(group)
            data['sameSize']=j['survey']['sameSize']
        else:notes.append('Missing full index. Run a full scan.')
    prior=e.previous(j,e.jobs())
    if prior:
        data['since']=stamp(prior['created']);data['delta']=j['bytes']-prior['bytes']
        data['changes']={k:j['categories'].get(k,0)-prior['categories'].get(k,0) for k in sorted(set(j['categories'])|set(prior['categories']))}
        if (prior.get('survey') or {}).get('revision')!=14:notes.append('Previous scan used different categories. Compare total size.')
    clean=dict(safe=None,advanced=None,hold=None,blocked={},docker={},groups=[],checked=stamp(time.time()))
    data['cleanup']=clean
    if (j.get('survey') or {}).get('revision')==14 and (e.usable(e.jobs()) or {}).get('id')==j['id'] and j.get('exclusions',[])==e.ops.cfg(e)['exclude'] and not e.ops.busy(e) and not e.emergency():
        opts=e.ops.cfg(e)
        files,n,warnings=e.wizard.files(e,j,opts,clean['blocked'],policy)
        imgs,b,info=e.wizard.images(e,j,opts,clean['docker'])
        raw=clean['docker'].pop('inventory',[])
        if mode=='full':clean['localImages']=raw
        clean['docker'].pop('blockedImages',None)
        clean['blocked'].update(clean['docker'].pop('reasons',{}))
        clean['summary']=e.wizard.measures(j,files+imgs)
        clean['patterns']=j['survey'].get('patterns',{})
        notes.extend(warnings+info)
        clean['policy']=policy
        notes.append('Log archives {days} days, site backups {backupDays} days, keep {keep}, journal {journalDays} days. No estimates for service actions.'.format(**policy))
        for g in e.health.growth(e,j):notes.append('Fast log growth · '+mask(g['path'],g['id'])+' · +'+size(g['delta'])+' in '+str(g['seconds'])+' s')
        if j['root']=='/':
            actions,details=e.ops.module('maintenance').inspect(e,j,opts,policy['journalDays'])
            notes.extend(details)
            notes.extend(['Available action · '+r['path'] for r in actions])
        clean.update(safe=0,advanced=0,hold=0,skipped=n+b,dockerBlocked=b)
        for k in e.wizard.ORDER:
            rows=[r for r in files+imgs if r['group']==k]
            if not rows:continue
            section='hold' if k=='hold' else 'safe' if k in e.wizard.SAFE else 'advanced'
            amount=sum(r['size'] if section=='hold' else r['estimate'] for r in rows)
            clean[section]+=amount
            clean['groups'].append(dict(name=e.wizard.LABELS[k],mode=section,count=len(rows),bytes=None if any(r.get("otherDisk") or r.get("image") and r.get("unique") is None for r in rows) else amount,examples=[mask(r['path'],r['key']) if not r.get('image') else (r['path'] if mode=='full' else 'Image '+str(num+1)) for num,r in enumerate(rows[:5])]))
        if j['root']=='/':notes.append(e.areas.packages())
        if not files and not imgs:notes.append('No eligible items in scope under current rules.')
    elif (j.get('survey') or {}).get('revision')!=14:notes.append('Run a full scan.')
    else:notes.append('Cleanup checks unavailable for this scan or task in progress.')
    notes.append('Areas and categories overlap. Do not add them. Age and size alone do not prove data is redundant.')
    notes.append('Skips include links, mounts, exclusions and plugin data. Quarantine frees 0 B.')
    if mode=='full':notes.insert(0,'This local report contains names and paths. Review before sharing.')
    title={'smart':'smart','anon':'anonymous','full':'full local'}[mode]
    md=['# DiskPeek '+release+' · report '+title,'',data['utc'],'','Scan: '+j['state']+' · '+j['mode']+' · '+data['root'],'Files: {count} · directories: {dirs} · skipped: {skipped} · errors: {errors}'.format(**j),'Accounted: '+size(j['bytes'])+' · free: '+size(data['free']),'','## Cleanup · '+clean['checked'],'','- Standard · '+size(clean['safe']),'- Requires review · '+size(clean['advanced']),'- Quarantine: '+size(clean['hold'])+' · recovery 0 B']
    if clean.get('summary'):
        m=clean['summary']
        md+=['- Scanned files: '+size(m['detected']),'- Outside direct file deletion: '+size(m['protectedFiles']),'- Separate Docker estimate (included in review): '+size(m['dockerEstimate'])]
        for k,r in clean['patterns'].items():md.append('- Matched before checks · '+e.wizard.LABELS.get(k,k)+' · '+str(r[0])+' · '+size(r[1]))
    for g in clean['groups']:md.append('- %s · %d items · %s · %s'%(g['name'],g['count'],size(g['bytes']),', '.join(g['examples'])))
    if 'images' in clean['docker']:md.append('Docker: {images} images, unreferenced: {unused}, stopped containers: {stopped}, BuildKit entries: {buildCount}, unused size: '.format(**clean['docker'])+size(clean['docker']['buildBytes'])+' · for review')
    for x in clean.get('localImages',[]):
        md.append('- '+x['path']+' · '+x['key']+' · '+(stamp(x['created']) if x.get('created') else 'no date')+' · '+(x.get('hint') or {}).get('app','')+' · '+(x.get('hint') or {}).get('reason',''))
    if clean.get('dockerBlocked'):md.append('Rejected images: '+str(clean['dockerBlocked']))
    for reason,n in clean['blocked'].items():md.append('- Skipped %d · %s'%(n,reason))
    md+=['','## Categories','']+['- '+k+' · '+size(v) for k,v in sorted(j['categories'].items(),key=lambda x:-x[1])]
    if data['areas']:
        md+=['','## Analysis of 16 areas','', 'Equal-size archives to compare: '+str(data['sameSize'])]
        for area in sorted(data['areas'],key=lambda x:-x['size']):
            md+=['','### '+area['name']+' · '+size(area['size'])+' · '+str(area['count'])+' files']
            for name,(n,b,old) in area['parts'].items():md.append('- '+name+' · '+size(b)+' · older than 30 days: '+size(old))
            for x in area['top'][:3]:md.append('- '+x['path']+' · '+size(x['bytes']))
            if area['count']:md.append(area['note'])
            else:md.append('No matches in scope.')
    for section,label in [('directories','Largest top-level directories'),('files','Largest files')]:
        md+=['','## '+label,'']
        for x in data[section]:md.append('- '+x['path']+' · '+(x['detail'] or x['kind'])+' · '+size(x['bytes']))
    if prior:
        md+=['','## Change since '+data['since'],'','Total: '+size(data['delta'])]+['- '+k+' · '+size(v) for k,v in data['changes'].items()]
    md+=['','## Scope and limitations','']+['- '+s for s in notes]
    stream=io.StringIO();csvout=csv.writer(stream,delimiter=';')
    csvout.writerow(['Section','Item','Value','Bytes','Notes'])
    def emit(*values):
        csvout.writerow(["'"+s if isinstance(s,str) and re.match(r'^\s*[+@=-]',s) else s for s in values])
    for key,v in data.items():
        if isinstance(v,(str,int)):emit('Scan',key,v,'','')
    for section in ('categories','changes'):
        for name,value in data[section].items():emit(section,name,'',value,'')
    for area in data['areas']:
        emit('Area',area['name'],area['count'],area['size'],area['note'])
        for name,(n,b,old) in area['parts'].items():emit(area['name'],name,n,b,'Over 30 days: '+str(old))
        for x in area['top']:emit(area['name'],x['path'],x['id'],x['bytes'],x['detail'])
    for section in ('directories','files'):
        for x in data[section]:emit(section,x['path'],x['id'],x['bytes'],x['detail'] or x['kind'])
    for key in ('safe','advanced','hold'):emit('Cleanup',key,'',clean[key],'')
    for k,b in clean.get('summary',{}).items():emit('Scope',k,'',b,'')
    for k,r in clean.get('patterns',{}).items():emit('Before checks',e.wizard.LABELS.get(k,k),r[0],r[1],'')
    for g in clean['groups']:emit('Cleanup',g['name'],g['count'],g['bytes'],', '.join(g['examples']))
    for name,value in clean['blocked'].items():emit('Skipped',name,value,'','')
    for name,value in clean['docker'].items():emit('Docker',name,value,'','')
    for x in clean.get('localImages',[]):emit('Image',x['key'],x['path'],x['size'],str(x.get('created') or '')+' · '+(x.get('hint') or {}).get('app','')+' · '+(x.get('hint') or {}).get('level',''))
    for note in notes:emit('Notes','','','',note)
    return dict(text='\n'.join(md),csv=stream.getvalue(),json=json.dumps(data,ensure_ascii=False,indent=2))
