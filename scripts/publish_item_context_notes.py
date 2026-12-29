"""Publish source-bound bibliographic context through the canonical note service."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess


REMOTE = r'''
import base64,hashlib,json
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from dnd.editorial import owner,source_digest
from dnd.models import Item,PublishedTranslation,ItemCreationRequirements
from expert_notes.models import ExpertNote
from expert_notes.service import save_note,validate_content
raw=base64.b64decode('__DATA__');assert hashlib.sha256(raw).hexdigest()=='__SHA__'
packet=json.loads(raw);assert packet['schema']=='dndtools.equipment-context-notes.v1'
rows=packet['notes'];assert 0<len(rows)<=100
assert len({r['operation_id'] for r in rows})==len(rows)
ids=sorted({r['target_pk'] for r in rows})
actor=User.objects.get(username=settings.ADMINS[0][0]);assert owner(actor)
def state():
 data={'items':list(Item.objects.filter(pk__in=ids).order_by('pk').values()),
  'translations':list(PublishedTranslation.objects.filter(resource='Item',target_pk__in=ids).order_by('pk').values()),
  'requirements':list(ItemCreationRequirements.objects.filter(item_id__in=ids).order_by('pk').values())}
 for field in Item._meta.many_to_many:
  data[field.name]=list(getattr(Item,field.name).through.objects.filter(item_id__in=ids).order_by('pk').values())
 return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()
with transaction.atomic():
 items=Item.objects.select_for_update().in_bulk(ids);assert len(items)==len(ids)
 old=list(ExpertNote.objects.filter(resource='Item',target_pk__in=ids).order_by('pk').values())
 before=state();plans=[]
 for row in rows:
  item=items[row['target_pk']];assert item.name==row['expected_name']
  assert row['source_digest']==source_digest(item)
  assert row['content']['kind']=='context' and row['resource']=='Item' and row['status']=='published'
  assert row['locale'] in ('en','pt-br') and row['expected_revision']==0 and 'id' not in row
  validate_content(row['content'])
  plans.append({k:v for k,v in row.items() if k!='expected_name'})
 result={'package_sha256':'__SHA__','status':'validated','count':len(plans),'item_state_before':before,'notes':[]}
 if __COMMIT__:
  for request in plans:
   saved=save_note(actor,request)
   actual=ExpertNote.objects.get(pk=saved['id'])
   assert actual.content==request['content'] and actual.source_digest==request['source_digest']
   result['notes'].append({'id':actual.pk,'item_id':actual.target_pk,'locale':actual.locale,'revision':actual.revision})
  assert list(ExpertNote.objects.filter(pk__in=[n['id'] for n in old]).order_by('pk').values())==old
  result['status']='committed'
 result['item_state_after']=state();assert before==result['item_state_after']
print('NOTE_RECEIPT_JSON_START'+json.dumps(result))
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package',type=Path)
    parser.add_argument('--ssh-target',required=True)
    parser.add_argument('--identity-file',type=Path,default=Path.home()/'.ssh/dndtools_deploy_ed25519')
    parser.add_argument('--receipt',type=Path,required=True)
    parser.add_argument('--commit',action='store_true')
    parser.add_argument('--expected-package-sha256')
    parser.add_argument('--backup-proof',type=Path)
    args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*',args.ssh_target):parser.error('Invalid target')
    raw=args.package.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    if args.commit:
        if args.expected_package_sha256!=sha:parser.error('Exact package hash required')
        proof=json.loads(args.backup_proof.read_text(encoding='utf-8')) if args.backup_proof else {}
        if proof.get('ssh_target')!=args.ssh_target or proof.get('returncode')!=0 or not proof.get('restore_verified'):
            parser.error('Verified backup proof required')
    code=REMOTE.replace('__DATA__',base64.b64encode(raw).decode()).replace('__SHA__',sha).replace('__COMMIT__',str(args.commit))
    with args.receipt.open('x',encoding='utf-8') as output:
        run=subprocess.run(['ssh','-i',str(args.identity_file),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
            '-o','ConnectTimeout=15',args.ssh_target,
            'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml -f compose.forum.prod.yaml exec -T app python manage.py shell'],
            input=code.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
        text=run.stdout.decode('utf-8','replace');receipt=dict(returncode=run.returncode,package_sha256=sha,stdout=text,stderr=run.stderr.decode('utf-8','replace'))
        if 'NOTE_RECEIPT_JSON_START' in text:receipt['result']=json.loads(text.split('NOTE_RECEIPT_JSON_START')[-1])
        json.dump(receipt,output,ensure_ascii=False,indent=2)
    print({k:v for k,v in receipt.get('result',receipt).items() if k not in ('notes','stdout','stderr')})
    if run.returncode:raise SystemExit('Read the immutable failure receipt before retrying.')


if __name__=='__main__':main()
