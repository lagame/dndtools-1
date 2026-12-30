"""Create reviewed rules and equipment taxonomy through owner proposals.

Only a frozen data package is passed to the existing deployed editorial service.
Dry-run is read-only. Commit requires a restored backup and an exact package hash.
Unknown transport outcomes must be reconciled from the immutable receipt first.
"""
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
from dnd.editorial import approve,editable_form,serialize_form,translation_form,source_digest,owner
from dnd.models import Rule,ItemProperty,ItemActivationType,EditorialProposal,PublishedTranslation
from dnd.equipment_publication import validate_book_scope
raw=base64.b64decode('__PACKAGE_B64__')
assert hashlib.sha256(raw).hexdigest()=='__PACKAGE_SHA__'
package=json.loads(raw)
assert package['schema']=='dndtools.equipment-support.v1'
assert package.get('review',{}).get('decision')=='approved'
assert package['review'].get('evidence') and package['review'].get('mode')=='owner-authorized source curation'
actor=User.objects.get(username=settings.ADMINS[0][0]);assert owner(actor)
entries=package['entries'];assert 1<=len(entries)<=20
assert len({r['key'] for r in entries})==len(entries)
assert all(r['resource'] in ('Rule','ItemProperty','ItemActivationType') for r in entries)
models={'Rule':Rule,'ItemProperty':ItemProperty,'ItemActivationType':ItemActivationType}
includes_activations=any(entry['resource']=='ItemActivationType' for entry in entries)
book_ids=validate_book_scope(package,[55,56])
assert all(entry['en']['rulebook'] in book_ids for entry in entries if entry['resource']=='Rule')
def state():
    result=dict(Rule=list(Rule.objects.filter(rulebook_id__in=book_ids).order_by('pk').values('id','name','slug','body','rulebook_id','page_from','page_to')),
                ItemProperty=list(ItemProperty.objects.order_by('pk').values('id','name','slug')))
    if includes_activations:
        result['ItemActivationType']=list(ItemActivationType.objects.order_by('pk').values('id','name','slug'))
    return result
with transaction.atomic():
    # Lock existing taxonomy rows as well as the creation scope for these books.
    list(ItemProperty.objects.select_for_update().order_by('pk').values_list('pk',flat=True))
    if includes_activations:
        list(ItemActivationType.objects.select_for_update().order_by('pk').values_list('pk',flat=True))
    from dnd.editorial import lock_creation_books
    lock_creation_books(book_ids)
    before=state()
    assert before==package['expected_existing'],'Support records changed; refresh and review the exact package'
    for entry in entries:
        form=editable_form(entry['resource'])(entry['en'])
        assert form.is_valid(),(entry['key'],form.errors.as_json())
        assert set(entry['en'])<=set(form.fields),'Unexpected support field would be dropped'
        assert not models[entry['resource']].objects.filter(slug=entry['expected_slug']).exists(),(entry['key'],'Slug already exists')
        translated=translation_form(form.instance)(entry['pt_br'])
        assert translated.is_valid(),(entry['key'],translated.errors.as_json())
        assert set(entry['pt_br'])<=set(translated.fields)
    receipt=dict(status='validated',package_sha256='__PACKAGE_SHA__',entries=[],count=len(entries))
    if __COMMIT__:
        for entry in entries:
            form=editable_form(entry['resource'])(entry['en']);assert form.is_valid()
            proposal=EditorialProposal.objects.create(resource=entry['resource'],action='create',author=actor,
                payload=serialize_form(form),source_digest='',source_reference=entry['source_reference'],
                review_note='Owner-authorized source-reviewed equipment support package __PACKAGE_SHA__.')
            approve(proposal,actor)
            obj=models[entry['resource']].objects.get(pk=EditorialProposal.objects.get(pk=proposal.pk).target_pk)
            assert obj.slug==entry['expected_slug']
            for field,value in entry['en'].items():assert getattr(obj,field+'_id' if field=='rulebook' else field)==value,(entry['key'],field)
            translated=translation_form(obj)(entry['pt_br']);assert translated.is_valid()
            payload=serialize_form(translated)
            translation=EditorialProposal.objects.create(resource=entry['resource'],action='translate',target_pk=obj.pk,author=actor,
                payload=payload,source_digest=source_digest(obj,translation=True),source_reference=entry['source_reference'],
                review_note='Owner-authorized bilingual equipment support package __PACKAGE_SHA__.')
            approve(translation,actor)
            saved=PublishedTranslation.objects.get(resource=entry['resource'],target_pk=obj.pk,locale='pt-br')
            assert saved.payload==payload and saved.source_digest==source_digest(obj,translation=True)
            receipt['entries'].append(dict(key=entry['key'],resource=entry['resource'],id=obj.pk,
                url=obj.get_absolute_url() if hasattr(obj,'get_absolute_url') else None,
                create_proposal_id=proposal.pk,translation_proposal_id=translation.pk))
        receipt['status']='committed'
        after=state()
        for resource,existing in before.items():
            old_ids={r['id'] for r in existing}
            assert [r for r in after[resource] if r['id'] in old_ids]==existing,'An existing support record changed'
    else:assert state()==before
print('SUPPORT_RECEIPT_JSON_START'+json.dumps(receipt,ensure_ascii=True))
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
        if sha!=args.expected_package_sha256:parser.error('Commit requires the exact reviewed package hash')
        proof=json.loads(args.backup_proof.read_text(encoding='utf-8')) if args.backup_proof else {}
        if proof.get('ssh_target')!=args.ssh_target or proof.get('returncode')!=0 or not proof.get('restore_verified'):parser.error('A verified restored backup for this target is required')
    code=REMOTE.replace('__PACKAGE_B64__',base64.b64encode(raw).decode()).replace('__PACKAGE_SHA__',sha).replace('__COMMIT__',str(args.commit))
    result=recorded_run(['ssh','-i',str(args.identity_file),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=15',args.ssh_target,
        'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml -f compose.forum.prod.yaml exec -T app python manage.py shell'],
        input=code.encode('utf-8'),receipt_path=args.receipt,timeout=180,metadata=dict(package_sha256=sha,mode='commit' if args.commit else 'dry_run'),
        decode_result=lambda text:{'result':json_after(text,'SUPPORT_RECEIPT_JSON_START')})
    print(json.dumps(result.get('result',{}),ensure_ascii=False))
    if result['status']!='completed':raise SystemExit('Unconfirmed outcome; reconcile receipt/database before retrying')


if __name__=='__main__':main()
