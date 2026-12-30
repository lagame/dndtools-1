"""Fill missing printed spell pages without changing spell rules or translations."""
import argparse,base64,hashlib,json,re
from pathlib import Path
from publication_transport_receipt import recorded_run,json_after


REMOTE=r'''
import base64,hashlib,json
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from dnd.models import Spell,EditorialProposal,PublishedTranslation
from dnd.equipment_publication import validate_book_scope
from dnd.editorial import approve,owner,editable_form,restore_unchanged_text,source_digest
from spell_workflow.service import guard_approval
raw=base64.b64decode('__PACKAGE_B64__');assert hashlib.sha256(raw).hexdigest()=='__PACKAGE_SHA__'
package=json.loads(raw);assert package['schema']=='dndtools.spell-source-pages.v1'
assert package.get('review',{}).get('decision')=='approved' and package['review'].get('evidence')
actor=User.objects.get(username=settings.ADMINS[0][0]);assert owner(actor)
def fields(obj):
 result={}
 for name in editable_form('Spell').base_fields:
  field=Spell._meta.get_field(name);value=field.value_from_object(obj)
  result[name]=[v.pk for v in value] if field.many_to_many else value
 return json.loads(json.dumps(result,default=str))
rows=package['entries'];assert 1<=len(rows)<=100 and len({r['id'] for r in rows})==len(rows)
book_ids=validate_book_scope(package,[56])
receipt=dict(status='validated',package_sha256='__PACKAGE_SHA__',entries=[])
with transaction.atomic():
 objects=Spell.objects.select_for_update().in_bulk([r['id'] for r in rows])
 for row in rows:
  obj=objects[row['id']]
  assert obj.rulebook_id in book_ids and obj.page is None and row['page']>0
  assert source_digest(obj)==row['expected_digest'] and fields(obj)==row['expected_fields']
  before_translation=source_digest(obj,translation=True)
  translations=list(PublishedTranslation.objects.filter(resource='Spell',target_pk=obj.pk).order_by('pk').values())
  payload=dict(row['expected_fields'],page=row['page'])
  draft=EditorialProposal(resource='Spell',action='correct',target_pk=obj.pk,author=actor,
      payload=payload,source_digest=row['expected_digest'],source_reference=row['source_reference'])
  guard_approval(draft,obj,actor)
  form=editable_form('Spell')(payload,instance=obj);assert form.is_valid(),form.errors.as_json()
  restore_unchanged_text(form)
  assert fields(obj)==payload,(obj.pk,'Form normalization would change another spell field')
  if __COMMIT__:
   proposal=EditorialProposal.objects.create(resource='Spell',action='correct',target_pk=obj.pk,author=actor,
       payload=payload,source_digest=row['expected_digest'],source_reference=row['source_reference'],
       review_note='Owner-authorized equipment curation: confirmed missing printed page only, package __PACKAGE_SHA__.')
   approve(proposal,actor);obj.refresh_from_db()
   assert fields(obj)==payload,(obj.pk,'Unexpected change outside the printed page')
   assert source_digest(obj,translation=True)==before_translation
   assert list(PublishedTranslation.objects.filter(resource='Spell',target_pk=obj.pk).order_by('pk').values())==translations
   receipt['entries'].append(dict(id=obj.pk,name=obj.name,page=obj.page,rulebook_id=obj.rulebook_id,proposal_id=proposal.pk))
 if __COMMIT__:receipt['status']='committed'
print('SPELL_PAGE_RECEIPT_JSON_START'+json.dumps(receipt,ensure_ascii=True,default=str))
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('package',type=Path)
    parser.add_argument('--ssh-target',required=True);parser.add_argument('--identity-file',type=Path,default=Path.home()/'.ssh/dndtools_deploy_ed25519')
    parser.add_argument('--receipt',type=Path,required=True);parser.add_argument('--commit',action='store_true')
    parser.add_argument('--expected-package-sha256');parser.add_argument('--backup-proof',type=Path);args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*',args.ssh_target):parser.error('Invalid SSH target')
    raw=args.package.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    if args.commit:
        if args.expected_package_sha256!=sha:parser.error('Exact reviewed package hash required')
        proof=json.loads(args.backup_proof.read_text(encoding='utf-8')) if args.backup_proof else {}
        if proof.get('ssh_target')!=args.ssh_target or proof.get('returncode')!=0 or not proof.get('restore_verified'):parser.error('A verified restored backup for this target is required')
    code=REMOTE.replace('__PACKAGE_B64__',base64.b64encode(raw).decode()).replace('__PACKAGE_SHA__',sha).replace('__COMMIT__',str(args.commit))
    result=recorded_run(['ssh','-i',str(args.identity_file),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=15',args.ssh_target,
        'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml -f compose.forum.prod.yaml exec -T app python manage.py shell'],
        input=code.encode('utf-8'),receipt_path=args.receipt,timeout=180,metadata=dict(package_sha256=sha,mode='commit' if args.commit else 'dry_run'),
        decode_result=lambda text:{'result':json_after(text,'SPELL_PAGE_RECEIPT_JSON_START')})
    print(json.dumps(result.get('result',{}),ensure_ascii=False))
    if result['status']!='completed':raise SystemExit('Unconfirmed outcome; reconcile receipt/database before retrying')


if __name__=='__main__':main()
