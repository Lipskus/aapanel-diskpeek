from fixture_wizard import file,f

def map_fixture_paths():
    p=file.with_name('areas.py')
    p.write_text(p.read_text().replace('    x=path.lower();',f'    if path.startswith({str(f)!r}+"/"):path=path[{len(str(f))}:]\n    x=path.lower();'))
