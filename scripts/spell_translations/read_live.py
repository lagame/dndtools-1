"""Read existing production data without installing the workflow or writing cache."""
import ast
import json
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]


def read_program(ids=None, note_ids=None):
    # Reuse the exact snapshot implementation without importing its write services.
    path = ROOT / 'dndtools/spell_workflow/service.py'
    source = path.read_text(encoding='utf8')
    tree = ast.parse(source)
    helpers = '\n\n'.join(ast.get_source_segment(source, n) for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name in ('source_snapshot', 'translation_snapshot', 'eligible'))
    return ('PILOT_IDS=' + repr(ids or [2007, 3523, 3535]) + '\nNOTE_IDS=' + repr(note_ids or []) + '\n') + '''import os,json,collections,datetime
os.environ.setdefault('DJANGO_SETTINGS_MODULE','dndproject.settings')
import django
django.setup()
from django.db import connection,transaction
from dnd.models import Spell,Monster,PublishedTranslation,EditorialProposal
from dnd.editorial import translatable_fields,source_digest
from dnd.translation_progress import translation_state
assert connection.vendor == 'mysql'
with connection.cursor() as cursor:
 cursor.execute('SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ')
 cursor.execute('SET SESSION TRANSACTION READ ONLY')
''' + helpers + '''
with transaction.atomic():
 rows=[];books={};packets=[]
 prior={r.target_pk:r for r in PublishedTranslation.objects.filter(resource='Spell',locale='pt-br')}
 for s in Spell.objects.select_related('rulebook__dnd_edition','school').prefetch_related('class_levels').order_by('pk'):
  b=s.rulebook;e=b.dnd_edition;state=translation_state(s,prior.get(s.pk));scope=eligible(s)
  row=dict(id=s.pk,name=s.name,book=b.pk,page=s.page,state=state,eligible=scope,chars=sum(map(len,translatable_fields(s).values())),path=s.get_absolute_url())
  rows.append(row)
  book=books.setdefault(b.pk,dict(id=b.pk,name=b.name,edition=e.name,system=e.system,counts=collections.Counter(),excluded=0))
  if scope:book['counts'][state]+=1
  else:book['excluded']+=1
  if s.pk in PILOT_IDS:
   packets.append(dict(row,source=translatable_fields(s),snapshot=dict(source=source_snapshot(s),translation=translation_snapshot(s))))
 note_sources=[dict(resource='Monster',id=m.pk,name=m.name,source=translatable_fields(m),source_digest=source_digest(m),translations=list(PublishedTranslation.objects.filter(resource='Monster',target_pk=m.pk,locale='pt-br').values('payload','source_digest'))) for m in Monster.objects.filter(pk__in=NOTE_IDS)]
 print('SPELL_READ='+json.dumps(dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(),rows=rows,books=sorted(books.values(),key=lambda b:(sum(v for k,v in b['counts'].items() if k not in ['current','empty']),b['name'])),pilot=packets,note_sources=note_sources,pending_proposals=list(EditorialProposal.objects.filter(resource='Spell',status='pending').values('id','target_pk','action'))),ensure_ascii=False))
'''


def fetch(ids=None, note_ids=None):
    config = json.loads((Path(os.environ['LOCALAPPDATA']) / 'dndtools-catalog-translations/config.json').read_text(encoding='utf8'))
    program = read_program(ids, note_ids)
    host = "import subprocess,sys\nr=subprocess.run(['docker','compose','exec','-T','app','python','-B','-'],cwd='/opt/dndtools',input=" + repr(program) + ",text=True,encoding='utf8',capture_output=True,timeout=180)\nif r.returncode:sys.exit(1)\nprint(r.stdout)"
    result = subprocess.run(['ssh', '-i', config['ssh_identity'], '-o', 'BatchMode=yes',
        '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=8', config['ssh_target'], 'python3 -B -'],
        input=host, text=True, encoding='utf8', capture_output=True, timeout=210)
    if result.returncode or 'SPELL_READ=' not in result.stdout:
        raise RuntimeError('Read-only snapshot failed; no remote mutation requested.')
    return json.loads(result.stdout.split('SPELL_READ=', 1)[1])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--ids', type=int, nargs='+')
    parser.add_argument('--note-ids', type=int, nargs='+')
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit('Refusing to overwrite an existing snapshot.')
    result = fetch(args.ids, args.note_ids)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print('Read-only export saved:', len(result['rows']), 'records;', len(result['pilot']), 'pilot candidates.')
