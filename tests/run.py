"""Checks CapView before a release: python3 tests/run.py [model offers page report excel]"""
import importlib,os,sys,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from helpers import Br
names=sys.argv[1:] or ['model','offers','page','report','excel'];failed=False
with Br() as B:
    for n in names:
        t=time.time();bad,what=importlib.import_module('check_'+n).run(B);failed|=bool(bad)
        print(('FAIL' if bad else 'ok  '),n+':',what,f'({time.time()-t:.0f} s)',*[f'\n      - {x}' for x in bad[:12]],flush=True)
sys.exit(failed)
