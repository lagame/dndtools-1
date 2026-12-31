"""Create source-reviewed bilingual equipment through the canonical trusted importer.

Only data is supplied to existing Django editorial functions over manage.py shell.
No code files are installed in the VPS or container. Dry-run validates without
inserting items or proposals. Commit requires the exact package hash and a verified
backup receipt. Existing records and translations are never edited by this tool.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
from publication_transport_receipt import json_after, recorded_run


REMOTE = r'''
import base64, hashlib, json
from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from dnd.editorial import approve, owner, serialize_form, source_digest, translation_form, lock_creation_books
from dnd.editorial_import import validated_rows, preview_digest, publish_rows
from dnd.models import Item, EditorialProposal, PublishedTranslation, ItemCreationRequirements
from dnd.item_requirements import CREATION_METHODS, validate_submission, active_row
from dnd.item_requirement_editorial import _snapshot_digest

raw = base64.b64decode('__PACKAGE_B64__')
assert hashlib.sha256(raw).hexdigest() == '__PACKAGE_SHA__', 'Package changed in transport'
package = json.loads(raw)
assert package['schema'] == 'dndtools.equipment-curation.v1'
entries = package['entries']
assert entries and len(entries) <= 500
assert len({entry['key'] for entry in entries}) == len(entries)
for entry in entries:
    if 'creation_method' in entry:
        method = entry['creation_method']
        assert isinstance(method, str) and method in CREATION_METHODS, 'Unsupported creation method'
        assert entry.get('creation_requirements'), 'A creation method needs reviewed prerequisites'
actor = User.objects.get(username=settings.ADMINS[0][0])
assert owner(actor), 'Only the configured owner can perform this direct editorial import'
books = {entry['en']['rulebook'] for entry in entries}
old_ids = list(Item.objects.filter(rulebook_id__in=books).values_list('pk', flat=True))

def existing_state():
    values = {'items': list(Item.objects.filter(pk__in=old_ids).order_by('pk').values()),
              'translations': list(PublishedTranslation.objects.filter(resource='Item', target_pk__in=old_ids).order_by('pk').values()),
              'requirements': list(ItemCreationRequirements.objects.filter(item_id__in=old_ids).order_by('pk').values())}
    for field in Item._meta.many_to_many:
        manager = getattr(Item, field.name).through
        values[field.name] = list(manager.objects.filter(item_id__in=old_ids).order_by('pk').values())
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()

with transaction.atomic():
    lock_creation_books(books)
    expected = sorted((row['id'], row['name'], row['slug']) for row in package['expected_existing'])
    actual = sorted(Item.objects.filter(rulebook_id__in=books).values_list('pk', 'name', 'slug'))
    assert expected == actual, 'Catalog identities changed; refresh and review the package'
    before = existing_state()
    content = json.dumps([dict(entry['en'], source_reference=entry['source_reference']) for entry in entries])
    rows = validated_rows(content, 'Item', None, json_file=True)
    for entry, (number, source, form) in zip(entries, rows):
        translation = translation_form(form.instance)(entry['pt_br'])
        assert translation.is_valid(), (entry['key'], translation.errors.as_json())
        assert set(entry['pt_br']) <= set(translation.fields), 'Translation field would be dropped'
    receipt = {'package_sha256': '__PACKAGE_SHA__', 'status': 'validated', 'count': len(rows),
               'import_preview_digest': preview_digest(rows), 'existing_count': len(old_ids),
               'existing_before_sha256': before, 'operator_user_id': actor.pk,
               'review_mode': 'Owner-authorized direct import using canonical editorial validation', 'entries': []}
    if __COMMIT__:
        publish_rows(content, 'Item', None, actor, json_file=True, expected_digest=preview_digest(rows))
        for entry in entries:
            item = Item.objects.get(name=entry['en']['name'], rulebook_id=entry['en']['rulebook'])
            translation = translation_form(item)(entry['pt_br'])
            assert translation.is_valid(), translation.errors.as_json()
            payload = serialize_form(translation)
            proposal = EditorialProposal.objects.create(resource='Item', action='translate', target_pk=item.pk,
                author=actor, source_digest=source_digest(item, translation=True), payload=payload,
                source_reference=entry['source_reference'],
                review_note='Owner-authorized direct bilingual equipment import; source-reviewed package __PACKAGE_SHA__.')
            approve(proposal, actor)
            item.refresh_from_db()
            published = PublishedTranslation.objects.get(resource='Item', target_pk=item.pk, locale='pt-br')
            assert published.payload == payload
            assert published.source_digest == source_digest(item, translation=True)
            for field, value in entry['en'].items():
                if field == 'resource': continue
                if field in {field.name for field in Item._meta.many_to_many}:
                    assert sorted(getattr(item, field).values_list('pk', flat=True)) == sorted(int(pk) for pk in value), (entry['key'],field)
                    continue
                actual_value = getattr(item, field + '_id') if field in ('rulebook','body_slot','property','aura','activation') else getattr(item, field)
                if field in ('price_gp','weight') and value is not None:
                    assert Decimal(str(actual_value)) == Decimal(str(value)), (entry['key'],field)
                elif field in ('rulebook','body_slot','property','aura','activation'):
                    assert actual_value == (int(value) if value is not None else None), (entry['key'],field)
                else:
                    assert actual_value == value, (entry['key'],field)
            receipt['entries'].append(dict(key=entry['key'], item_id=item.pk, name=item.name,
                rulebook_id=item.rulebook_id, slug=item.slug, url=item.get_absolute_url(),
                source_digest=source_digest(item), translation_digest=published.source_digest,
                translation_proposal_id=proposal.pk))
        requirements = []
        for entry, result in zip(entries, receipt['entries']):
            if entry.get('creation_requirements'):
                source = dict(rulebook_id=entry['en']['rulebook'],pages=entry.get('source_review_pages',[entry['en']['page']]))
                if 'creation_method' in entry:
                    source['creation_method'] = entry['creation_method']
                requirements.append(dict(item_id=result['item_id'],original_name=result['name'],
                    rulebook_id=entry['en']['rulebook'],page=entry['en']['page'],
                    source=source,
                    requirements=entry['creation_requirements']))
        if requirements:
            envelope,snapshots=validate_submission(dict(resource='ItemCreationRequirements',version=1,items=requirements))
            proposal=EditorialProposal.objects.create(resource='Item',action='item_reqs',author=actor,
                payload=envelope,source_digest=_snapshot_digest(snapshots),
                source_reference='Source-reviewed equipment package __PACKAGE_SHA__',
                review_note='Owner-authorized direct import of full prerequisite expressions, preserving alternatives.')
            approve(proposal,actor)
            receipt['requirements_proposal_id']=proposal.pk
            receipt['structured_requirements_count']=len(requirements)
            for row in requirements:
                assert active_row(Item.objects.get(pk=row['item_id'])) is not None
        receipt['status'] = 'committed'
    receipt['existing_after_sha256'] = existing_state()
    assert receipt['existing_after_sha256'] == before, 'An existing record changed'
print('EQUIPMENT_RECEIPT_JSON_START' + json.dumps(receipt, ensure_ascii=True, default=str))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--ssh-target', required=True)
    parser.add_argument('--identity-file', type=Path, default=Path.home() / '.ssh/dndtools_deploy_ed25519')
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
            parser.error('The exact reviewed package hash is required')
        proof = json.loads(args.backup_proof.read_text(encoding='utf-8')) if args.backup_proof else {}
        if proof.get('ssh_target') != args.ssh_target or proof.get('returncode') != 0 or not proof.get('restore_verified'):
            parser.error('A verified backup proof for this target is required')
    code = REMOTE.replace('__PACKAGE_B64__', base64.b64encode(raw).decode()).replace('__PACKAGE_SHA__', sha).replace('__COMMIT__', str(args.commit))
    receipt = recorded_run(['ssh', '-i', str(args.identity_file), '-o', 'BatchMode=yes',
            '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=15', args.ssh_target,
            'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml -f compose.forum.prod.yaml exec -T app python manage.py shell'],
            input=code.encode('utf-8'), receipt_path=args.receipt, timeout=300,
            metadata={'package_sha256':sha,'mode':'commit' if args.commit else 'dry_run'},
            decode_result=lambda text: {'result':json_after(text,'EQUIPMENT_RECEIPT_JSON_START')})
    print(json.dumps({key: value for key, value in receipt.get('result', receipt).items() if key not in ('stdout','stderr','entries')}, ensure_ascii=False))
    if receipt['status'] != 'completed':
        raise SystemExit('Outcome unconfirmed; reconcile the immutable receipt and database before retrying.')


if __name__ == '__main__':
    main()
