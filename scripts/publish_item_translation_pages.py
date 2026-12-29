"""Publish reviewed Portuguese print-page metadata without changing item rules."""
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
from dnd.editorial import approve,owner,serialize_form,source_digest,translation_form
from dnd.models import Item,EditorialProposal,PublishedTranslation,ItemCreationRequirements

raw=base64.b64decode('__DATA__')
assert hashlib.sha256(raw).hexdigest()=='__SHA__'
packet=json.loads(raw)
assert packet['schema']=='dndtools.item-translation-pages.v1'
entries=packet['entries'];ids=[row['item_id'] for row in entries]
assert entries and len(entries)<=250 and len(set(ids))==len(ids)
actor=User.objects.get(username=settings.ADMINS[0][0]);assert owner(actor)

def state():
 data={'items':list(Item.objects.filter(pk__in=ids).order_by('pk').values()),
       'requirements':list(ItemCreationRequirements.objects.filter(item_id__in=ids).order_by('pk').values())}
 for field in Item._meta.many_to_many:
  data[field.name]=list(getattr(Item,field.name).through.objects.filter(item_id__in=ids).order_by('pk').values())
 return hashlib.sha256(json.dumps(data,sort_keys=True,default=str).encode()).hexdigest()

with transaction.atomic():
 items=Item.objects.select_for_update().in_bulk(ids)
 translations={row.target_pk:row for row in PublishedTranslation.objects.select_for_update().filter(resource='Item',target_pk__in=ids,locale='pt-br')}
 before=state();plans=[]
 for entry in entries:
  item=items[entry['item_id']];published=translations[item.pk]
  assert (item.name,item.rulebook_id)==(entry['expected_name'],entry['rulebook_id'])
  assert published.payload==entry['expected_payload'],('Translation changed',item.pk)
  assert published.source_digest==entry['expected_source_digest']==source_digest(item,translation=True)
  assert type(entry['source_page_pt']) is int and entry['source_page_pt']>0
  expected=dict(published.payload,page=entry['source_page_pt'])
  form=translation_form(item)(expected);assert form.is_valid(),form.errors.as_json()
  assert serialize_form(form)==expected,('Unexpected payload normalization',item.pk)
  plans.append((entry,item,expected))
 result={'package_sha256':'__SHA__','status':'validated','count':len(plans),'item_state_before':before,'entries':[]}
 if __COMMIT__:
  for entry,item,payload in plans:
   proposal=EditorialProposal.objects.create(resource='Item',action='translate',target_pk=item.pk,author=actor,
    source_digest=entry['expected_source_digest'],payload=payload,source_reference=entry['source_reference'],
    review_note='Owner-authorized citation metadata correction; exact rules preserved. Package __SHA__.')
   approve(proposal,actor)
   actual=PublishedTranslation.objects.get(resource='Item',target_pk=item.pk,locale='pt-br')
   assert actual.payload==payload and actual.source_digest==entry['expected_source_digest']
   result['entries'].append({'item_id':item.pk,'en_page':item.page,'pt_page':payload['page'],'proposal_id':proposal.pk})
  result['status']='committed'
 result['item_state_after']=state();assert before==result['item_state_after']
print('PAGE_RECEIPT_JSON_START'+json.dumps(result))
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
        if 'PAGE_RECEIPT_JSON_START' in text:receipt['result']=json.loads(text.split('PAGE_RECEIPT_JSON_START')[-1])
        json.dump(receipt,output,ensure_ascii=False,indent=2)
    print({key:value for key,value in receipt.get('result',receipt).items() if key not in ('entries','stdout','stderr')})
    if run.returncode:raise SystemExit('Read the immutable failure receipt before retrying.')


if __name__=='__main__':
    main()
