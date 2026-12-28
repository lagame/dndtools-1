"""Record reproducible data and real-engine tests; performs no remote operations."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--django-python',default=sys.executable,help='Interpreter with the project Django dependencies')
args=parser.parse_args()
out=ROOT/'_artefatos-agentes/forge-data';out.mkdir(parents=True,exist_ok=True)
commands=[('data',sys.executable,'scripts/forge_data_tests.py',33),
          ('engine',args.django_python,'scripts/forge_data_integration_tests.py',21),
          ('coverage',sys.executable,'scripts/forge_validate_data.py',None)]
results=[]
for name,python,script,count in commands:
    p=subprocess.run([python,'-X','utf8',script],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
    log=out/f'{name}-tests.log';log.write_text(p.stdout+p.stderr,encoding='utf8')
    results.append({'name':name,'command':[python,'-X','utf8',script],'exit_code':p.returncode,
        'tests':count,'log':log.name,'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest()})
paths=['dndtools/dnd/tools/forge_data/abilities.json','dndtools/dnd/tools/forge_data/sources.json',
       'dndtools/dnd/tools/forge_data/audit.json','dndtools/dnd/tools/forge.py',
       'scripts/forge_build_data.py','scripts/forge_data_tests.py','scripts/forge_data_integration_tests.py','scripts/forge_validate_data.py']
receipt={'accepted':all(r['exit_code']==0 for r in results),'tests_passed':sum(r['tests'] or 0 for r in results if r['exit_code']==0),
    'results':results,'production_writes':False,'deployment_performed':False,
    'independent_editorial_review':False,'hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}
(out/'final-data-check.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(receipt,ensure_ascii=False,indent=2));raise SystemExit(not receipt['accepted'])
