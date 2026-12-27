import os, json, time, sqlite3, fcntl, tempfile, contextlib

def write(path, data):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(data,f)
            f.flush()
            if os.path.basename(path) in ('wizard.json','execution.json','options.json','cleanup.json'):os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def read(path):
    try:
        with open(path) as f: return json.load(f)
    except FileNotFoundError: return None

@contextlib.contextmanager
def lock(path, wait=True):
    with open(path,'a') as f:
        fcntl.flock(f,fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        yield

@contextlib.contextmanager
def database(path, create=False):
    if not create and not os.path.isfile(path): raise ValueError('No index. Run a scan.')
    conn=sqlite3.connect(path,timeout=4)
    conn.row_factory=sqlite3.Row
    try:
        conn.execute('PRAGMA temp_store=FILE')
        if not create: conn.execute('PRAGMA query_only=ON')
        yield conn
    finally: conn.close()
