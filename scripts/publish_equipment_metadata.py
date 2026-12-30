"""Publish small reviewed field corrections while preserving complete rules and relations."""
import argparse,base64,hashlib,json,re
from pathlib import Path
from publication_transport_receipt import recorded_run,json_after

REMOTE=r'''
import base64,hashlib,json
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from dnd.models import Item,ItemSlot,PublishedTranslation,EditorialProposal,ItemCreationRequirements
from dnd.editorial import owner,editable_form,translation_form,serialize_form,source_digest,restore_unchanged_text,approve
from dnd.equipment_publication import validate_book_scope,validate_item_description_source
from dnd.item_requirements import active_row
from expert_notes.models import ExpertNote
raw=base64.b64decode('__DATA__');assert hashlib.sha256(raw).hexdigest()=='__SHA__'
packet=json.loads(raw);assert packet['schema']=='dndtools.equipment-metadata.v1'
assert packet['review']['decision']=='approved' and packet['review']['evidence']
book_ids=validate_book_scope(packet,[])
actor=User.objects.get(username=settings.ADMINS[0][0]);assert owner(actor)
rows=packet['entries'];assert 1<=len(rows)<=40 and len({r['id'] for r in rows})==len(rows)
assert ItemSlot.objects.filter(pk=packet['slot']['id'],slug=packet['slot']['slug']).exists()
def fields(obj):
 result={}
 for name in editable_form('Item').base_fields:
  field=Item._meta.get_field(name);v=field.value_from_object(obj)
  result[name]=[i.pk for i in v] if field.many_to_many else v
 return json.loads(json.dumps(result,default=str))
def state(obj):
 result=dict(item=Item.objects.filter(pk=obj.pk).values().get(),fields=fields(obj),
   translation=PublishedTranslation.objects.filter(resource='Item',target_pk=obj.pk,locale='pt-br').values().get(),
   requirements=active_row(obj),requirements_raw=ItemCreationRequirements.objects.filter(item_id=obj.pk).values().first(),
   notes=list(ExpertNote.objects.filter(resource='Item',target_pk=obj.pk).order_by('pk').values()))
 for f in Item._meta.many_to_many:result[f.name]=list(getattr(Item,f.name).through.objects.filter(item_id=obj.pk).order_by('pk').values())
 return json.loads(json.dumps(result,default=str))
result=dict(status='validated',package_sha256='__SHA__',entries=[])
with transaction.atomic():
 objects=Item.objects.select_for_update().in_bulk(sorted(r['id'] for r in rows))
 for row in rows:
  obj=objects[row['id']];assert obj.rulebook_id in book_ids and obj.name==row['expected_name']
  before=state(obj);assert before==row['expected_state'] and source_digest(obj)==row['expected_digest']
  assert not before['notes'],'Existing notes need a separate source review before changing metadata'
  assert set(row['en_updates'])<={'body_slot','description'} and set(row['pt_updates'])<={'name','description'}
  assert row['en_updates'] or row['pt_updates']
  if 'body_slot' in row['en_updates']:assert row['en_updates']['body_slot']==str(packet['slot']['id'])
  if 'description' in row['en_updates']:
   assert before['requirements_raw'] is None,'English rule edits with creation trees require the full source-correction publisher'
  payload=dict(before['fields'],**row['en_updates'])
  if 'body_slot' in row['en_updates']:payload['body_slot']=int(row['en_updates']['body_slot'])
  form=editable_form('Item')(payload,instance=obj)
  assert form.is_valid(),form.errors.as_json();restore_unchanged_text(form)
  assert fields(obj)==payload,(obj.pk,'Unexpected form normalization',[(k,v,fields(obj).get(k)) for k,v in payload.items() if fields(obj).get(k)!=v])
  validate_item_description_source(payload['description'])
  translated=dict(before['translation']['payload'],**row['pt_updates']);ptform=translation_form(obj)(translated)
  assert ptform.is_valid(),ptform.errors.as_json();assert serialize_form(ptform)==translated
  if __COMMIT__:
   proposals=[]
   if row['en_updates']:
    proposal=EditorialProposal.objects.create(resource='Item',action='correct',target_pk=obj.pk,author=actor,
       source_digest=row['expected_digest'],payload=payload,source_reference=row['source_reference'],
       review_note='Owner-authorized source metadata correction; packet __SHA__.')
    approve(proposal,actor);proposals.append(proposal.pk);obj.refresh_from_db()
   if row['pt_updates'] or before['translation']['source_digest']!=source_digest(obj,translation=True):
    proposal=EditorialProposal.objects.create(resource='Item',action='translate',target_pk=obj.pk,author=actor,
       source_digest=source_digest(obj,translation=True),payload=translated,source_reference=row['source_reference'],
       review_note='Preserve complete translation and update only the reviewed metadata/name; packet __SHA__.')
    approve(proposal,actor);proposals.append(proposal.pk)
   after=state(obj)
   assert after['fields']==payload and after['translation']['payload']==translated
   assert after['translation']['source_digest']==source_digest(obj,translation=True)
   assert after['requirements']==before['requirements'] and after['requirements_raw']==before['requirements_raw'] and after['notes']==before['notes']
   allowed=({'body_slot_id'} if 'body_slot' in row['en_updates'] else set())|({'description','description_html'} if 'description' in row['en_updates'] else set())
   for key,value in before['item'].items():
    if key not in allowed:assert after['item'][key]==value,(obj.pk,key)
   for f in Item._meta.many_to_many:assert after[f.name]==before[f.name],(obj.pk,f.name)
   result['entries'].append(dict(id=obj.pk,name=obj.name,proposals=proposals,en_updates=row['en_updates'],pt_updates=row['pt_updates']))
 if __COMMIT__:result['status']='committed'
print('METADATA_JSON_START'+json.dumps(result,ensure_ascii=True,default=str))
'''


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('package',type=Path);p.add_argument('--ssh-target',required=True)
    p.add_argument('--identity-file',type=Path,default=Path.home()/'.ssh/dndtools_deploy_ed25519');p.add_argument('--receipt',type=Path,required=True)
    p.add_argument('--commit',action='store_true');p.add_argument('--expected-package-sha256');p.add_argument('--backup-proof',type=Path);args=p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*',args.ssh_target):p.error('Invalid SSH target')
    raw=args.package.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    if args.commit:
        if sha!=args.expected_package_sha256:p.error('Exact reviewed package hash required')
        proof=json.loads(args.backup_proof.read_text(encoding='utf-8')) if args.backup_proof else {}
        if proof.get('ssh_target')!=args.ssh_target or proof.get('returncode')!=0 or not proof.get('restore_verified'):p.error('Verified restored backup required')
    code=REMOTE.replace('__DATA__',base64.b64encode(raw).decode()).replace('__SHA__',sha).replace('__COMMIT__',str(args.commit))
    r=recorded_run(['ssh','-i',str(args.identity_file),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=15',args.ssh_target,
      'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml -f compose.forum.prod.yaml exec -T app python manage.py shell'],
      input=code.encode(),receipt_path=args.receipt,timeout=180,metadata=dict(package_sha256=sha,mode='commit' if args.commit else 'dry_run'),
      decode_result=lambda text:dict(result=json_after(text,'METADATA_JSON_START')))
    print(json.dumps(r.get('result',{}),ensure_ascii=False))
    if r['status']!='completed':raise SystemExit('Unconfirmed result; reconcile current records and immutable receipt before another attempt')


if __name__=='__main__':main()
