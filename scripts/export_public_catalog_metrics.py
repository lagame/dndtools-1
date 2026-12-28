"""Read-only aggregate export for checking the public overview before deployment."""
import ast
import json
import os
from pathlib import Path
import subprocess
import argparse

ROOT = Path(__file__).resolve().parents[1]


def export():
    source = (ROOT / 'dndtools/catalog_metrics/service.py').read_text(encoding='utf8')
    function = next(ast.get_source_segment(source, node) for node in ast.parse(source).body
                    if isinstance(node, ast.FunctionDef) and node.name == 'measure')
    program = """import os,json
from datetime import datetime,timezone as datetime_timezone
os.environ.setdefault('DJANGO_SETTINGS_MODULE','dndproject.settings')
import django
django.setup()
from django.apps import apps
from django.db import connection,transaction
with connection.cursor() as cursor:
 cursor.execute('SET SESSION TRANSACTION READ ONLY')
SCOPE='primary-catalog-v2'
CATEGORIES=('Spell','Feat','CharacterClass','Race','Monster','Item','Skill')
""" + function + "\nwith transaction.atomic():\n print('METRICS='+json.dumps(measure()))\n"
    config = json.loads((Path(os.environ['LOCALAPPDATA']) /
                        'dndtools-catalog-translations/config.json').read_text(encoding='utf8'))
    host = ("import subprocess,sys\nr=subprocess.run(['docker','compose','exec','-T','app','python','-B','-'],"
            "cwd='/opt/dndtools',input=" + repr(program) +
            ",text=True,encoding='utf8',capture_output=True,timeout=90)\n"
            "if r.returncode:sys.exit(1)\nprint(r.stdout)")
    result = subprocess.run(['ssh', '-i', config['ssh_identity'], '-o', 'BatchMode=yes',
        '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=8', config['ssh_target'], 'python3 -B -'],
        input=host, text=True, encoding='utf8', capture_output=True, timeout=110)
    if result.returncode or 'METRICS=' not in result.stdout:
        raise RuntimeError('Read-only aggregate export failed. No remote changes requested.')
    return json.loads(result.stdout.split('METRICS=', 1)[1])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit('Output already exists; keep the previous evidence.')
    data = export()
    with args.output.open('x', encoding='utf8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
    print(f"Read-only observation: {data['total']} entries; {data['portuguese']} with PT content.")
