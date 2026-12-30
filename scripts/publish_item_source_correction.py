"""Correct one source-reviewed item, its translation, requirements and existing notes atomically."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
from publication_transport_receipt import recorded_run,json_after

REMOTE=r'''
import base64,hashlib,json
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from dnd.models import Item,PublishedTranslation,EditorialProposal
from dnd.editorial import owner,editable_form,translation_form,serialize_form,source_digest,restore_unchanged_text,approve
from dnd.equipment_publication import validate_item_description_source
from dnd.item_requirements import validate_submission,active_row
from dnd.item_requirement_editorial import _snapshot_digest
from expert_notes.models import ExpertNote
from expert_notes.service import validate_content,save_note
raw=base64.b64decode('__DATA__');assert hashlib.sha256(raw).hexdigest()=='__SHA__'
packet=json.loads(raw);assert packet['schema']=='dndtools.item-source-correction.v1'
assert packet['review']['decision']=='approved' and packet['review']['evidence']
actor=User.objects.get(username=settings.ADMINS[0][0]);assert owner(actor)
def fields(obj):
 result={}
 for name in editable_form('Item').base_fields:
  field=Item._meta.get_field(name);value=field.value_from_object(obj)
  result[name]=[v.pk for v in value] if field.many_to_many else value
 return json.loads(json.dumps(result,default=str))
def state(obj):
 requirements=getattr(obj,'creation_requirements',None)
 return json.loads(json.dumps(dict(fields=fields(obj),
  item=Item.objects.filter(pk=obj.pk).values().get(),
  translation=PublishedTranslation.objects.filter(resource='Item',target_pk=obj.pk,locale='pt-br').values().get(),
  requirements=({f.attname:getattr(requirements,f.attname) for f in requirements._meta.concrete_fields} if requirements else None),
  notes=list(ExpertNote.objects.filter(resource='Item',target_pk=obj.pk).order_by('pk').values())),default=str))
with transaction.atomic():
 obj=Item.objects.select_for_update().get(pk=packet['item_id'])
 assert (obj.name,obj.rulebook_id)==(packet['expected_name'],packet['rulebook_id'])
 before=state(obj);assert before==packet['expected_before'],'Item changed after review'
 assert source_digest(obj)==packet['expected_source_digest']
 validate_item_description_source(packet['description_en'])
 payload=dict(before['fields'],description=packet['description_en'])
 form=editable_form('Item')(payload,instance=obj);assert form.is_valid(),form.errors.as_json()
 restore_unchanged_text(form);assert fields(obj)==payload,('Unexpected form normalization',[(k,payload[k],v) for k,v in fields(obj).items() if v!=payload[k]])
 translated=dict(before['translation']['payload'],description=packet['description_pt_br'])
 ptform=translation_form(obj)(translated);assert ptform.is_valid(),ptform.errors.as_json()
 assert serialize_form(ptform)==translated
 requirements=before['requirements']['requirements'] if before['requirements'] else None
 if requirements is not None:
  source=before['requirements']['source']
  reqrow=dict(item_id=obj.pk,original_name=obj.name,rulebook_id=obj.rulebook_id,page=obj.page,source=source,requirements=requirements)
  validate_submission(dict(resource='ItemCreationRequirements',version=1,items=[reqrow]))
 assert len(packet['notes'])==len(before['notes'])
 old_notes={n['id']:n for n in before['notes']}
 assert {n['id'] for n in packet['notes']}==set(old_notes)
 for plan in packet['notes']:
  old=old_notes[plan['id']]
  assert plan['expected_revision']==old['revision'] and plan['locale']==old['locale']
  assert plan['content']['kind']=='context';validate_content(plan['content'])
 result=dict(status='validated',package_sha256='__SHA__',item_id=obj.pk,notes=[])
 if __COMMIT__:
  proposal=EditorialProposal.objects.create(resource='Item',action='correct',target_pk=obj.pk,author=actor,
   payload=payload,source_digest=packet['expected_source_digest'],source_reference=packet['source_reference'],
   review_note='Owner-authorized source divergence correction; exact reviewed packet __SHA__.')
  approve(proposal,actor);obj.refresh_from_db()
  assert fields(obj)==payload,'Canonical save changed the reviewed fields'
  pt=EditorialProposal.objects.create(resource='Item',action='translate',target_pk=obj.pk,author=actor,
   payload=translated,source_digest=source_digest(obj,translation=True),source_reference=packet['source_reference'],
   review_note='Owner-authorized aligned translation; packet __SHA__.')
  approve(pt,actor)
  req=None
  if requirements is not None:
   envelope,snapshots=validate_submission(dict(resource='ItemCreationRequirements',version=1,items=[reqrow]))
   req=EditorialProposal.objects.create(resource='Item',action='item_reqs',author=actor,payload=envelope,
    source_digest=_snapshot_digest(snapshots),source_reference=packet['source_reference'],
    review_note='Rebind the unchanged requirement expression after the source correction; packet __SHA__.')
   approve(req,actor);obj.refresh_from_db()
   assert active_row(obj) is not None and obj.creation_requirements.requirements==requirements
  else:
   obj.refresh_from_db();assert active_row(obj) is None
  for plan in packet['notes']:
   request=dict(plan,actor='Codex: owner-requested source correction',resource='Item',target_pk=obj.pk,
     status='published',source_digest=source_digest(obj))
   saved=save_note(actor,request);result['notes'].append(saved)
  after=state(obj)
  assert after['fields']==payload,'Unexpected change after publishing related records'
  assert after['translation']['payload']==translated
  assert after['translation']['source_digest']==source_digest(obj,translation=True)
  for key,value in before['item'].items():
   if key not in ['description','description_html']:assert after['item'][key]==value,(key,'Unexpected field change')
  for plan in packet['notes']:
   saved=next(n for n in after['notes'] if n['id']==plan['id'])
   assert saved['content']==plan['content'] and saved['revision']==plan['expected_revision']+1
   assert saved['source_digest']==source_digest(obj)
  result.update(status='committed',correction_proposal_id=proposal.pk,translation_proposal_id=pt.pk,
   requirements_proposal_id=req.pk if req else None,source_digest=source_digest(obj),requirements_preserved=True)
print('CORRECTION_JSON_START'+json.dumps(result,ensure_ascii=True,default=str))
'''


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('package',type=Path);parser.add_argument('--ssh-target',required=True)
 parser.add_argument('--identity-file',type=Path,default=Path.home()/'.ssh/dndtools_deploy_ed25519')
 parser.add_argument('--receipt',type=Path,required=True);parser.add_argument('--commit',action='store_true')
 parser.add_argument('--expected-package-sha256');parser.add_argument('--backup-proof',type=Path)
 args=parser.parse_args()
 if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*',args.ssh_target):parser.error('Invalid SSH target')
 raw=args.package.read_bytes();sha=hashlib.sha256(raw).hexdigest()
 if args.commit:
  if sha!=args.expected_package_sha256:parser.error('Exact reviewed packet hash required')
  proof=json.loads(args.backup_proof.read_text(encoding='utf-8')) if args.backup_proof else {}
  if proof.get('ssh_target')!=args.ssh_target or proof.get('returncode')!=0 or not proof.get('restore_verified'):parser.error('Verified restored backup required')
 code=REMOTE.replace('__DATA__',base64.b64encode(raw).decode()).replace('__SHA__',sha).replace('__COMMIT__',str(args.commit))
 result=recorded_run(['ssh','-i',str(args.identity_file),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',args.ssh_target,
  'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml -f compose.forum.prod.yaml exec -T app python manage.py shell'],
  input=code.encode('utf-8'),receipt_path=args.receipt,metadata=dict(package_sha256=sha,mode='commit' if args.commit else 'dry_run'),
  timeout=180,decode_result=lambda stdout:{'result':json_after(stdout,'CORRECTION_JSON_START')})
 print({k:v for k,v in result.get('result',{}).items() if k!='notes'})
 if result['status']!='completed':raise SystemExit('Unconfirmed result; reconcile before retrying.')


if __name__=='__main__':main()
