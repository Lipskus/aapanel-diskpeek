from fixture_engine import *
assert api('bootstrap')['roots'][0]['path']==str(f)
shutil.rmtree(tmp)
