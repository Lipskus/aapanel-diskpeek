"""Model a future stable update without changing the distributed RC package."""
import io,json,zipfile

def stable_archive(data):
    out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as original,zipfile.ZipFile(out,'w') as result:
        rc=json.loads(original.read('diskpeek/info.json'))['versions']
        stable=rc.split('-rc.')[0]
        for item in original.infolist():
            content=original.read(item)
            if item.filename in ('diskpeek/index.html','diskpeek/info.json'):
                content=content.replace(rc.encode(),stable.encode())
            result.writestr(item,content)
    return out.getvalue(),stable
