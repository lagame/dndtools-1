"""Apply reviewed equipment fields, complete translations and creation trees atomically.

Uses the existing editorial services; installs no code in the production container.
Dry runs exercise the same approval path and roll back the entire transaction.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re

from publication_transport_receipt import recorded_run, json_after


REMOTE = r'''
import base64,hashlib,json
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from dnd.models import Item,PublishedTranslation,EditorialProposal,ItemCreationRequirements
from dnd.editorial import owner,editable_form,translation_form,serialize_form,source_digest,restore_unchanged_text,approve
from dnd.equipment_publication import (validate_book_scope,validate_item_description_source,
 validate_note_rebindings,rebind_reviewed_notes)
from dnd.item_requirements import validate_submission,active_row
from dnd.item_requirement_editorial import _snapshot_digest
from expert_notes.models import ExpertNote

def plain(value):
 return json.loads(json.dumps(value,default=str))

def fields(obj):
 result={}
 for name in editable_form('Item').base_fields:
  field=Item._meta.get_field(name);value=field.value_from_object(obj)
  result[name]=sorted(v.pk for v in value) if field.many_to_many else value
 return plain(result)

def state(obj):
 result=dict(item=Item.objects.filter(pk=obj.pk).values().get(),fields=fields(obj),
  translation=PublishedTranslation.objects.filter(resource='Item',target_pk=obj.pk,locale='pt-br').values().get(),
  requirements_raw=ItemCreationRequirements.objects.filter(item_id=obj.pk).values().first(),
  notes=list(ExpertNote.objects.filter(resource='Item',target_pk=obj.pk).order_by('pk').values()),digest=source_digest(obj))
 for f in Item._meta.many_to_many:
  result[f.name]=list(getattr(Item,f.name).through.objects.filter(item_id=obj.pk).order_by('pk').values())
 return plain(result)

raw=base64.b64decode('__DATA__');assert hashlib.sha256(raw).hexdigest()=='__SHA__'
packet=json.loads(raw);assert packet['schema']=='dndtools.equipment-source-corrections.v1'
rows=packet['entries'];assert 1<=len(rows)<=100 and len({r['id'] for r in rows})==len(rows)
review=packet['review'];assert review['decision']=='approved' and review['evidence'] and review['reviewer']
assert review['entries_sha256']==hashlib.sha256(json.dumps(rows,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
books=validate_book_scope(packet,[]);assert books
actor=User.objects.get(username=settings.ADMINS[0][0]);assert owner(actor)
allowed={'price_gp','price_bonus','item_level','body_slot','property','caster_level','aura','aura_dc',
 'activation','weight','visual_description','description','cost_to_create','required_extra','synergy_prerequisite',
 'aura_schools','required_feats','required_spells'}
translated_fields={'name','description','visual_description','cost_to_create','required_extra','aura_dc','page'}
result=dict(status='validated',package_sha256='__SHA__',entries=[])
with transaction.atomic():
 objects=Item.objects.select_for_update().in_bulk(sorted(r['id'] for r in rows))
 for row in rows:
  obj=objects[row['id']];assert obj.rulebook_id in books and obj.name==row['expected_name']
  before=state(obj);assert before==row['expected_state'],(obj.pk,'State changed after review')
  note_plans=row.get('note_rebindings',[])
  validate_note_rebindings(before['notes'],note_plans)
  has_requirements='creation_requirements' in row
  assert has_requirements or before['requirements_raw'] is None,'Explicitly review the existing creation tree'
  assert has_requirements or 'requirement_source' not in row,'Source without a creation expression'
  assert set(row['en_updates'])<=allowed and set(row['pt_updates'])<=translated_fields
  payload=dict(before['fields'],**row['en_updates'])
  expected_description_html=validate_item_description_source(payload['description'])
  form=editable_form('Item')(payload,instance=obj);assert form.is_valid(),(obj.pk,form.errors.as_json())
  restore_unchanged_text(form)
  # ModelForm validation populates scalar values but saves M2M only on approval.
  scalar={k:v for k,v in fields(obj).items() if k not in ('aura_schools','required_feats','required_spells')}
  assert scalar=={k:v for k,v in payload.items() if k in scalar},(obj.pk,'Unexpected form normalization')
  translated=dict(before['translation']['payload'],**row['pt_updates'])
  ptform=translation_form(obj)(translated);assert ptform.is_valid(),(obj.pk,ptform.errors.as_json())
  assert serialize_form(ptform)==translated,(obj.pk,'Translation would be normalized or truncated')
  proposal=EditorialProposal.objects.create(resource='Item',action='correct',target_pk=obj.pk,author=actor,
   payload=payload,source_digest=before['digest'],source_reference=row['source_reference'],
   review_note='Owner-authorized complete source correction; exact packet __SHA__.')
  approve(proposal,actor);obj.refresh_from_db();assert fields(obj)==payload,(obj.pk,'Saved fields differ')
  pt=EditorialProposal.objects.create(resource='Item',action='translate',target_pk=obj.pk,author=actor,
   payload=translated,source_digest=source_digest(obj,translation=True),source_reference=row['source_reference'],
   review_note='Aligned complete translation; exact packet __SHA__.')
  approve(pt,actor)
  req=None
  if has_requirements:
   reqrow=dict(item_id=obj.pk,original_name=obj.name,rulebook_id=obj.rulebook_id,page=obj.page,
    source=row['requirement_source'],requirements=row['creation_requirements'])
   envelope,snapshots=validate_submission(dict(resource='ItemCreationRequirements',version=1,items=[reqrow]))
   req=EditorialProposal.objects.create(resource='Item',action='item_reqs',author=actor,payload=envelope,
    source_digest=_snapshot_digest(snapshots),source_reference=row['source_reference'],
    review_note='Full source-reviewed creation expression; exact packet __SHA__.')
   approve(req,actor);obj.refresh_from_db()
  rebound=rebind_reviewed_notes(actor,obj,note_plans)
  after=state(obj)
  assert fields(obj)==payload and after['translation']['payload']==translated
  assert after['item']['description_html']==expected_description_html,'Cache must derive from the exact reviewed source'
  assert after['translation']['source_digest']==source_digest(obj,translation=True)
  if has_requirements:
   assert active_row(obj) is not None and obj.creation_requirements.requirements==envelope['items'][0]['requirements']
  else:assert after['requirements_raw']==before['requirements_raw']
  assert len(after['notes'])==len(before['notes'])
  for old,new in zip(before['notes'],after['notes']):
   for key,value in old.items():
    if key not in ('source_digest','revision','updated_at'):assert new[key]==value,(obj.pk,'Note changed',key)
   assert new['revision']==old['revision']+1 and new['source_digest']==source_digest(obj)
  raw_allowed={'description_html'}
  for key in row['en_updates']:
   field=Item._meta.get_field(key)
   if not field.many_to_many:raw_allowed.add(field.attname)
  if 'description' in raw_allowed:raw_allowed.add('description_html')
  for key,value in before['item'].items():
   if key not in raw_allowed:assert after['item'][key]==value,(obj.pk,key,'Unreviewed scalar change')
  for field in Item._meta.many_to_many:
   if field.name not in row['en_updates']:assert after[field.name]==before[field.name],(obj.pk,field.name)
  result['entries'].append(dict(id=obj.pk,name=obj.name,url=obj.get_absolute_url(),source_digest=source_digest(obj),
   correction_proposal_id=proposal.pk,translation_proposal_id=pt.pk,requirements_proposal_id=req.pk if req else None,
   changed_fields=sorted(row['en_updates']),requirements_active=has_requirements,rebound_notes=len(rebound)))
 if __COMMIT__:result['status']='committed'
 else:transaction.set_rollback(True)
print('SOURCE_CORRECTIONS_JSON_START'+json.dumps(result,ensure_ascii=True,default=str))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--ssh-target', required=True)
    parser.add_argument('--identity-file', type=Path, default=Path.home()/'.ssh/dndtools_deploy_ed25519')
    parser.add_argument('--receipt', type=Path, required=True)
    parser.add_argument('--commit', action='store_true')
    parser.add_argument('--expected-package-sha256')
    parser.add_argument('--backup-proof', type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*', args.ssh_target):
        parser.error('Invalid SSH target')
    raw = args.package.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if args.commit:
        if sha != args.expected_package_sha256:
            parser.error('Exact reviewed package hash required')
        proof = json.loads(args.backup_proof.read_text(encoding='utf-8')) if args.backup_proof else {}
        if proof.get('ssh_target') != args.ssh_target or proof.get('returncode') != 0 or not proof.get('restore_verified'):
            parser.error('Verified restored backup required')
    code = REMOTE.replace('__DATA__', base64.b64encode(raw).decode()).replace('__SHA__', sha).replace('__COMMIT__', str(args.commit))
    receipt = recorded_run(['ssh', '-i', str(args.identity_file), '-o', 'BatchMode=yes',
        '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=15', args.ssh_target,
        'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml -f compose.forum.prod.yaml exec -T app python manage.py shell'],
        input=code.encode('utf-8'), receipt_path=args.receipt, timeout=300,
        metadata=dict(package_sha256=sha, mode='commit' if args.commit else 'dry_run'),
        decode_result=lambda stdout: dict(result=json_after(stdout, 'SOURCE_CORRECTIONS_JSON_START')))
    print({k:v for k,v in receipt.get('result',{}).items() if k!='entries'})
    if receipt['status']!='completed':
        raise SystemExit('Unconfirmed result; reconcile the immutable receipt and current records before retrying.')


if __name__ == '__main__':
    main()
