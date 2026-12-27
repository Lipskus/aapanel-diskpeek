"""Resolve aaPanel language locally, without consulting the visitor's browser."""
import json
import os

CODES = frozenset('en de fra spa pt vie ind ru kor uk it tur zh cht fa ar lo'.split())
ALIASES = {'fr':'fra', 'es':'spa', 'vi':'vie', 'id':'ind', 'tr':'tur',
           'ko':'kor', 'zh-tw':'cht', 'zh-hk':'cht', 'zh-hant':'cht', 'zh-cn':'zh'}

def language(directory='/www/server/panel/BTPanel/languages'):
    try:
        with open(os.path.join(directory, 'language.pl'), encoding='utf-8-sig') as source:
            code = source.read(64).strip()
    except (OSError, UnicodeError):
        code = ''
    if not code:
        try:
            with open(os.path.join(directory, 'settings.json'), encoding='utf-8-sig') as source:
                code = json.loads(source.read(65536)).get('default')
        except (OSError, ValueError, AttributeError):
            return 'en'
    code = str(code).strip().lower().replace('_','-')
    code = ALIASES.get(code, code.split('-')[0])
    code = ALIASES.get(code, code)
    return code if code in CODES else 'en'
