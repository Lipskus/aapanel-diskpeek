"""Read-only hints. No inference here can enable an operation or change its token."""
import re
from urllib.parse import urlsplit

def text(value):
    return value.strip() if isinstance(value,str) and re.fullmatch(r'[\w .:/+-]{1,160}',value) else ''

def repository(tag):
    return re.sub(r':[^/]+$','',tag.split('@')[0])

def source(labels):
    raw=labels.get('org.opencontainers.image.source') or labels.get('org.label-schema.vcs-url')
    if not isinstance(raw,str):return ''
    try:
        u=urlsplit(raw)
        if u.scheme!='https' or u.username or u.password or u.query or u.fragment:return ''
        return text((u.hostname or '')+'/'+re.sub(r'\.git$','',u.path.strip('/')))
    except ValueError:return ''

def identify(rows,history):
    live=[x for x in rows if x.get('refs') and x.get('name') not in ('Untagged','<none>:<none>') and ', ' not in x['name']]
    for row in rows:
        labels=row.pop('labels',None) or {}
        if row.get('name') not in ('Untagged','<none>:<none>'):continue
        def hint(app,level,reason):
            row['hint']=dict(app=app,level=level,reason=reason)
        prior=text(history.get(row['fullId']))
        names={text(repository(x)) for x in row.get('digest') or [] if isinstance(x,str) and re.fullmatch(r'[^@ ]+@sha256:[0-9a-f]{64}',x)}
        names.discard('')
        title=text(labels.get('org.opencontainers.image.title') or labels.get('org.label-schema.name'))
        project=text(labels.get('com.docker.compose.project'))
        service=text(labels.get('com.docker.compose.service'))
        origin=source(labels)
        if prior:hint(prior,'history','Tag previously observed on this server with this image ID.')
        elif len(names)==1:hint(next(iter(names)),'registry','Repository from RepoDigests. Container use unverified.')
        elif len(names)>1:hint('Unknown','unknown','Image linked to multiple repositories.')
        elif service:hint((project+' / ' if project else '')+service,'metadata','Docker Compose service label.')
        elif title or origin:hint(title or origin,'metadata','Image author metadata · '+('title' if title else 'source repository')+'.')
        else:
            candidates=set()
            for cur in live:
                if not (row.get('size') and cur.get('size') and row.get('created') and cur.get('created') and row['created']<cur['created']):continue
                if row['size']>=1048576 and abs(row['size']-cur['size'])<=row['size']*.01:
                    name=text(repository(cur['name']))
                    if name:candidates.add(name)
            if len(candidates)==1:hint(next(iter(candidates)),'weak','Only a similar size (±1%) and newer active image. This is a guess. Check ID and source before deletion.')
            else:hint('Unknown','unknown','Several similar applications.' if candidates else 'No clear metadata or previous tag.')

def decorate(e,data):
    if data.get('unavailable'):return data
    rows=data.get('images',[])
    path=e.p('image-tags.json')
    try:
        with e.c.lock(e.p('image-tags.lock')):
            previous=e.c.read(path) or {}
            if not isinstance(previous,dict):previous={}
            identify(rows,previous)
            current={}
            for r in rows[:4096]:
                key=r['fullId']
                tag=r['name'] if r['name'] not in ('Untagged','<none>:<none>') else previous.get(key)
                if text(tag) and re.fullmatch('sha256:[a-f0-9]{64}',key):current[key]=tag
            if current!=previous:e.c.write(path,current)
    except (OSError,ValueError):
        identify([x for x in rows if not x.get('hint')],{})
    return data
